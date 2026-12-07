"""Graphsene-focused preparation. All outputs are UNRELAXED starting models.
Oblique cells are export/preview only; enumeration uses the validated rectangular metric.
Site IDs are zero-based internally, one-based in the UI/export metadata.
"""
import itertools, math, hashlib, json
from collections import Counter
from pathlib import Path
import numpy as np
import grs_builder as g
from molecule_io import export_bundle
from version_info import provenance, GRAPHSENE_ENGINE

DOI='10.1016/j.ijhydene.2025.03.339'
# S1b projected site mapping on the built-in 2x2 rectangular reference; not author coordinates.
# 11/12 visibly have three distinct blue sites; keep separate, don't infer a fourth.
LITERATURE=[((10,11),(6,7,14,15)),((14,15),(10,11,12,13)),((14,15),(12,13,18,19)),((14,15),(10,11,18,19)),((18,19),(14,15,16,17)),((18,19),(14,15,22,23)),((18,19),(16,17,22,23)),((10,14),(7,11,12,18)),((14,18),(10,12,16,23)),((18,23),(14,16,25,27)),((9,10),(5,7,11)),((9,10),(5,7,14)),((9,10),(5,11,12,14)),((12,14),(9,10,16,18))]
METALS=('Sc','Ti','V','Cr','Mn','Fe','Co','Ni','Cu','Zn')

def reference(nx=1,ny=1,representation='rectangular',height=20.,reference_kind='historical'):
    if not isinstance(nx,int) or not isinstance(ny,int) or min(nx,ny)<1 or not np.isfinite(height) or height<10:raise ValueError('Positive integer repeats and cell height >=10 Å required.')
    x,L,labels,source=g.reference(reference_kind); rect=np.diag([*L,height]); n=20 if representation=='rectangular' else 10
    if nx*ny*n>320:raise ValueError('Maximum 320 parent sites.')
    if representation=='primitive':
        # a=(A+B)/2, b=(-A+B)/2; determinant +1/2, obtuse angle
        T=np.array([[.5,.5,0],[-.5,.5,0],[0,0,1.]])
        cell=T@rect; f=(np.c_[x,np.full(len(x),.5)]@np.linalg.inv(T))%1
        f[np.isclose(f,1,atol=1e-10)]=0
        chosen=[]
        for i,v in enumerate(f):
            matches=[j for j in chosen if np.linalg.norm((v-f[j]-np.rint(v-f[j]))@cell)<1e-8]
            if matches:
                if labels[i]!=labels[matches[0]]:raise ValueError('Inconsistent site labels.')
            else:chosen.append(i)
        if len(chosen)!=10:raise ValueError('Primitive reduction failed.')
        f=f[chosen];labels=[labels[i] for i in chosen]
    elif representation=='rectangular':cell=rect;f=np.c_[x,np.full(len(x),.5)]
    else:raise ValueError('Unknown representation.')
    coords=np.concatenate([(f+[i,j,0])/[nx,ny,1] for i,j in itertools.product(range(nx),range(ny))]); cell=np.diag([nx,ny,1])@cell
    return coords@cell,cell,labels*(nx*ny),source+'|'+representation

def bonds(p,cell,cutoff=1.75):
    """Image-resolved directed neighbor edges; no rectangular MIC assumption."""
    p=np.asarray(p); cell=np.asarray(cell); out=[]
    delta=p[None,:,:]-p[:,None,:]
    for a,b in itertools.product((-1,0,1),repeat=2):
        r=np.linalg.norm(delta+a*cell[0]+b*cell[1],axis=-1)
        for i,j in np.argwhere((r>.1)&(r<cutoff)):out.append((int(i),int(j),a,b,float(r[i,j])))
    return out

def rectangular_parent(nx,ny,height=20.,reference_kind='historical'):
    p,cell,labels,source=reference(nx,ny,'rectangular',height,reference_kind);L=np.diag(cell)[:2];x=p[:,:2]/L
    g.qc(x,L);g.ring_qc(x,L);ops=g.operations(x,L,.06)
    d=np.linalg.norm(g.mic(p[:,None,:2]-p[None,:,:2],L),axis=-1);adj=(d>.1)&(d<1.75)
    if any(not np.array_equal(adj,adj[np.ix_(q,q)]) for q in ops):raise ValueError('Symmetry does not preserve parent adjacency.')
    return p,cell,labels,source,ops,adj,d

def config(v,n=()):return tuple(sorted([('V',int(i)) for i in v]+[('N',int(i)) for i in n]))

def catalog(nx,ny,mode='N4',height=20.,reference_kind='historical'):
    p,c,l,src,ops,adj,d=rectangular_parent(nx,ny,height,reference_kind);n=len(p)
    if mode=='single':candidates={config([i]) for i in range(n)}
    elif mode in ('double','adjacent'):candidates={config([i,j]) for i,j in itertools.combinations(range(n),2) if mode=='double' or adj[i,j]}
    elif mode=='N4':
        if n>80:raise ValueError('N4 catalog limited to 80 parent sites in this release.')
        candidates=set()
        for i,j in itertools.combinations(range(n),2):
            for a in itertools.combinations(set(np.flatnonzero(adj[i]))-{j},2):
                for b in itertools.combinations(set(np.flatnonzero(adj[j]))-{i},2):
                    ns=set(a)|set(b)
                    if len(ns)==4 and sum(adj[i,k] for k in ns)==sum(adj[j,k] for k in ns)==2:candidates.add(config([i,j],ns))
    else:raise ValueError('Unknown catalog mode.')
    seen=set();rows=[]
    for cfg in sorted(candidates):
        if cfg in seen:continue
        orbit=g.orbit(cfg,ops)
        if not orbit<=candidates:raise ValueError('Candidate set is not symmetry invariant.')
        seen.update(orbit);rows.append((min(orbit),len(orbit)))
    assert len(seen)==len(candidates)==sum(m for _,m in rows)
    # Independent Burnside count on the explicit candidate set.
    fixed=sum(sum(tuple(sorted((e,int(q[i])) for e,i in cfg))==cfg for cfg in candidates) for q in ops)
    assert fixed==len(ops)*len(rows)
    return (p,c,l,src),rows,{'assignments':len(candidates),'orbits':len(rows),'operations':len(ops),'burnside_fixed_sum':fixed,'symmetry_tolerance_A':.06,'mode':mode}

def make_model(parent,cfg=(),metals=None):
    p,c,labels,src=parent;v=[i for e,i in cfg if e=='V'];ns=[i for e,i in cfg if e=='N']
    if any(e not in ('V','N') or not 0<=i<len(p) for e,i in cfg) or len(set(v+ns))!=len(cfg):raise ValueError('Invalid or overlapping site selection.')
    if metals is not None and (len(v)!=2 or len(ns)!=4 or len(metals)!=2 or any(e not in METALS for e in metals)):raise ValueError('Two supported metals require a two-vacancy N4 model.')
    # For metals require two N neighbors per vacancy in the parent graph.
    if metals is not None:
        L=np.diag(c)[:2];d=np.linalg.norm(g.mic(p[:,None,:2]-p[None,:,:2],L),axis=-1)
        if not np.allclose(c,np.diag(np.diag(c))) or any(sum(.1<d[i,j]<1.75 for j in ns)!=2 for i in v):raise ValueError('Metal placement requires two distinct N neighbors at each vacant site.')
    keep=[i for i in range(len(p)) if i not in v];sy=['N' if i in ns else 'C' for i in keep];coords=p[keep].copy();ids=keep.copy()
    if metals is not None:sy+=list(metals);coords=np.vstack((coords,p[v]));ids+=v
    meta={**provenance(GRAPHSENE_ENGINE),'source':src,'reference_doi':g.DOI,'parent_site_index_base':1,'parent_hash_format':'little-endian float64 Cartesian parent positions then cell matrix, ordered','parent_sha256':hashlib.sha256(np.asarray(p,dtype='<f8').tobytes()+np.asarray(c,dtype='<f8').tobytes()).hexdigest(),'parent_site_labels':labels,'parent_site_ids_1based':[i+1 for i in ids],'vacancy_ids_1based':[i+1 for i in v],'nitrogen_ids_1based':[i+1 for i in ns],'metal_assignment':dict(zip([str(i+1) for i in v],metals)) if metals else None,'status':'GEOMETRY_ONLY_UNRELAXED','note':'No relaxation, bond-order inference, energetic ranking or stability prediction. Metals at former carbon coordinates, not optimized positions.'}
    return sy,coords,c,meta

def literature_audit(reference_kind='historical'):
    p,c,l,src,ops,adj,d=rectangular_parent(2,2,reference_kind=reference_kind);parent=(p,c,l,src);_,rows,_=catalog(2,2,'N4',reference_kind=reference_kind);keys={cfg:m for cfg,m in rows};out=[]
    for k,(v,n) in enumerate(LITERATURE,1):
        cfg=config(v,n);key=min(g.orbit(cfg,ops));counts=[sum(adj[i,j] for j in n) for i in v]
        out.append({'figure_S1b_model':k,'vacancies_1based':[i+1 for i in v],'N_sites_1based':[i+1 for i in n],'visible_N_count':len(n),'N_neighbors_per_vacancy':list(map(int,counts)),'vacancy_distance_A':float(d[v[0],v[1]]),'orbit_multiplicity':len(g.orbit(cfg,ops)),'N4_catalog_match':key in keys,'status':'figure-derived topological match; not author coordinates' if len(n)==4 and key in keys else 'ambiguous stoichiometry: 3 visible distinct N; excluded from N4 claims'})
    return out

def export_model(dest,model,extra=None):
    sy,p,c,meta=model;meta=dict(meta,**(extra or {}));export_bundle(Path(dest),sy,p,c,meta,['xyz','cif','vasp','qe'])
