"""Deterministic removal-only defects in rectangular planar carbon-derived sheets.

All distances are in Å. Graph descriptors are geometric, not bond orders,
physical porosity, relaxed defects, or percolation of the infinite sheet.
"""
import hashlib, json, math, random
from collections import Counter
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

VERSION='1'
MODES=('single','adjacent_pair','random_vacancies','single_pore','grid_pores','random_pores')
CUTOFF=1.75

def geometry(p,cell):
    p=np.asarray(p,float); c=np.asarray(cell,float)
    if p.ndim!=2 or p.shape[1]!=3 or not 2<=len(p)<=320 or not np.isfinite(p).all():
        raise ValueError('A finite surface with 2–320 atoms is required.')
    if c.shape!=(3,3) or not np.isfinite(c).all() or not np.allclose(c,np.diag(np.diag(c))) or np.any(np.diag(c)<=0):
        raise ValueError('Positive rectangular cell required.')
    if np.ptp(p[:,2])>.05 or np.any(np.diag(c)[:2]<=2*CUTOFF):
        raise ValueError('This tool requires a planar sheet and in-plane cell lengths > 3.5 Å.')
    return p,np.diag(c)[:2]

def mic(d,L):return d-np.rint(d/L)*L

def distances(p,L):
    d=p[:,None,:]-p[None,:,:]; d[:,:,:2]=mic(d[:,:,:2],L)
    r=np.linalg.norm(d,axis=-1);np.fill_diagonal(r,np.inf);return r

def fingerprint(editor):
    # Stored in the operation record; identifies the exact input, including atom order.
    data=[editor.sy,editor.ids,np.asarray(editor.p).tolist(),np.asarray(editor.cell).tolist()]
    return hashlib.sha256(json.dumps(data,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def descriptors(p,cell):
    p,L=geometry(p,cell);d=distances(p,L);adj=(d<CUTOFF)&(d>.5);deg=adj.sum(axis=1)
    n,labels=connected_components(csr_matrix(adj),directed=False)
    sizes=sorted(map(int,np.bincount(labels)),reverse=True)
    return dict(atom_count=len(p),cell_area_A2=float(np.prod(L)),bond_cutoff_A=CUTOFF,
        graph_components=int(n),component_sizes=sizes,coordination_counts={str(k):int(v) for k,v in sorted(Counter(deg.tolist()).items())},
        undercoordinated_sites=int((deg<3).sum()),isolated_sites=int((deg==0).sum()),overcoordinated_sites=int((deg>3).sum()),
        min_pair_A=float(d.min()),geometric_edges=int(adj.sum()//2))

def screen_pass(r):
    return bool(r['graph_components']==1 and r['isolated_sites']==0 and r['overcoordinated_sites']==0 and r['min_pair_A']>.5)

def integer(v,name,lo,hi):
    if isinstance(v,bool) or not isinstance(v,(int,np.integer)) or not lo<=v<=hi:raise ValueError(f'{name}: integer {lo}–{hi} required.')
    return int(v)

def plan(editor,mode,*,anchor=None,percent=5.,center=None,radius=1.5,grid=(2,2),count=2,seed=42,connected=True):
    p,L=geometry(editor.p,editor.cell);n=len(p)
    if mode not in MODES:raise ValueError('Unknown defect mode.')
    seed=integer(seed,'Seed',0,2**32-1);rng=random.Random(seed)
    if len(set(editor.ids))!=n or len(editor.sy)!=n:raise ValueError('Invalid atom IDs.')
    before=descriptors(p,editor.cell)
    if before['min_pair_A']<=.5 or before['overcoordinated_sites']:
        raise ValueError('Input has close contacts or >3 geometric neighbours; review the surface first.')
    params={};centers=[];pore_counts=[];removed=[]
    if mode in ('single','adjacent_pair'):
        i=integer(anchor,'Anchor index',0,n-1);removed=[i];params['anchor_original_id']=int(editor.ids[i])
        if mode=='adjacent_pair':
            d=distances(p,L)[i];neigh=np.flatnonzero((d<CUTOFF)&(d>.5))
            if not len(neigh):raise ValueError('Selected atom has no geometric neighbour.')
            j=min(neigh,key=lambda j:(round(float(d[j]),10),editor.ids[j]));removed.append(int(j));params['neighbour_original_id']=int(editor.ids[j])
    elif mode=='random_vacancies':
        percent=float(percent)
        if not math.isfinite(percent) or not 0<percent<100:raise ValueError('Vacancy percentage must be between 0 and 100.')
        k=math.floor(n*percent/100+.5)
        if not 1<=k<=n-2:raise ValueError('Rounded vacancy count must leave at least two atoms and remove at least one.')
        # Sort by stable original IDs so row reordering does not change seeded selection.
        removed=rng.sample(sorted(range(n),key=lambda i:editor.ids[i]),k);params={'target_percent':percent,'seed':seed,'rounding':'nearest integer, half up'}
    else:
        radius=float(radius)
        if not math.isfinite(radius) or not 0<radius<min(L)/2:raise ValueError('Radius must be positive and less than half the shorter cell dimension.')
        if mode=='single_pore':
            q=np.asarray(center,float)
            if q.shape!=(2,) or not np.isfinite(q).all():raise ValueError('Finite XY centre required.')
            centers=[q%L]
        elif mode=='grid_pores':
            nx,ny=grid;nx=integer(nx,'Grid X',1,8);ny=integer(ny,'Grid Y',1,8)
            if nx*ny>16:raise ValueError('Maximum 16 pores.')
            centers=[L*np.array([(i+.5)/nx,(j+.5)/ny]) for i in range(nx) for j in range(ny)];params['grid']=[nx,ny]
        else:
            count=integer(count,'Pore count',1,16);params.update(count=count,seed=seed)
            if count*math.pi*radius**2>=np.prod(L):raise ValueError('Requested nominal pore area exceeds cell area.')
            for _ in range(10000):
                q=L*np.array([rng.random(),rng.random()]);
                if all(np.linalg.norm(mic(q-c,L))>2*radius+1e-9 for c in centers) and np.any(np.linalg.norm(mic(p[:,:2]-q,L),axis=1)<=radius+1e-10):centers.append(q)
                if len(centers)==count:break
            if len(centers)!=count:raise ValueError('Cannot place non-overlapping occupied pores; reduce count/radius or enlarge cell.')
        for i,q in enumerate(centers):
            if any(np.linalg.norm(mic(q-c,L))<=2*radius+1e-9 for c in centers[:i]):raise ValueError('Nominal pores touch or overlap across periodic boundaries; reduce radius or grid count.')
            idx=np.flatnonzero(np.linalg.norm(mic(p[:,:2]-q,L),axis=1)<=radius+1e-10).tolist()
            if not idx:raise ValueError('A nominal pore contains no remaining atom; change its radius or location.')
            pore_counts.append(len(idx));removed.extend(idx)
        params.update(radius_A=radius,centers_A=[q.tolist() for q in centers],nominal_circle_area_A2=float(len(centers)*math.pi*radius**2),nominal_circle_area_fraction=float(len(centers)*math.pi*radius**2/np.prod(L)),nominal_pore_density_nm2=float(100*len(centers)/np.prod(L)),min_center_distance_A=min((float(np.linalg.norm(mic(q-c,L))) for i,q in enumerate(centers) for c in centers[:i]),default=None),atoms_removed_per_circle=pore_counts)
    removed=sorted(set(removed));keep=np.ones(n,dtype=bool);keep[removed]=False
    if not removed or keep.sum()<2:raise ValueError('Defect must remove at least one atom and retain at least two.')
    after=descriptors(p[keep],editor.cell)
    record=dict(operation='defect_porosity',algorithm_version=VERSION,mode=mode,input_sha256=fingerprint(editor),parameters=params,require_connected=bool(connected),removed_original_ids=[int(editor.ids[i]) for i in removed],removed_elements=dict(Counter(editor.sy[i] for i in removed)),removed_count=len(removed),removed_fraction=len(removed)/n,before=before,after=after,geometry_only=True)
    record['screen_pass']=screen_pass(after)
    return removed,record

def apply_plan(editor,indices,record):
    if fingerprint(editor)!=record['input_sha256']:raise ValueError('Surface changed after preview; preview again.')
    if [editor.ids[i] for i in indices]!=record['removed_original_ids']:raise ValueError('Preview atom IDs do not match.')
    if record['require_connected'] and not record['screen_pass']:raise ValueError('Connectivity screen failed; change parameters or explicitly allow disconnected models.')
    keep=np.ones(len(editor.sy),bool);keep[indices]=False
    if keep.sum()<2:raise ValueError('Cannot remove the whole surface.')
    editor.sy=[s for s,k in zip(editor.sy,keep) if k];editor.ids=[i for i,k in zip(editor.ids,keep) if k];editor.p=editor.p[keep].copy();editor.log.append(record)
