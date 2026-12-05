"""Geometry-only helpers for COLLUM; no energy or stability prediction."""
import itertools, json, os, tempfile, zipfile, hashlib
from pathlib import Path
import numpy as np
import grs_builder as g
from molecule_io import quality, place, export_bundle
from structure_tools import validate, ELEMENTS
from symmetry_validation import burnside
from version_info import provenance as release_provenance, GENERAL_ENGINE


def molecule_record(m,pose):
    return dict(symbols=list(m[0]),positions=np.asarray(m[1]).tolist(),metadata=dict(m[2]),placement=list(pose[2]))


def decode_record(record,surface,cell):
    sy=list(record['symbols']);r=np.asarray(record['positions'],float);v=np.asarray(record['placement'],float)
    if not 1<=len(sy)<=500 or any(e not in ELEMENTS for e in sy) or r.shape!=(len(sy),3) or not np.isfinite(r).all() or v.shape!=(6,) or not np.isfinite(v).all():raise ValueError('Invalid molecule record.')
    q=place(r,v[:3],v[3:]);return (sy,r,dict(record['metadata'])),(q,quality(surface,q,cell),v.tolist())


def scene_quality(surface,cell,molecules):
    """Separate per-molecule self-image and inter-molecule minimum distances."""
    L=np.diag(cell); surface=np.asarray(surface,float);d=np.linalg.norm(g.mic(surface[:,None]-surface[None,:],L),axis=-1);np.fill_diagonal(d,np.inf)
    minimum=float(d.min()) if len(surface)>1 else None
    pairs=[];checks=[]
    for i,q in enumerate(molecules):
        q=np.asarray(q,float);checks.append(quality(surface,q,cell))
        for j,r in enumerate(molecules[:i]):
            near=float(np.linalg.norm(g.mic(q[:,None]-np.asarray(r)[None,:],L),axis=-1).min());pairs.append(dict(molecule_a=j+1,molecule_b=i+1,minimum_periodic_distance_A=near,screen_pass=near>=2.0))
    inside=bool(np.all((surface[:,2]>=0)&(surface[:,2]<L[2])))
    return dict(surface_minimum_pair_A=minimum,surface_inside_z=inside,molecules=checks,intermolecular_pairs=pairs,screen_pass=bool(inside and (minimum is None or minimum>=.75) and all(q['screen_pass'] for q in checks) and all(q['screen_pass'] for q in pairs)),note='Geometry screening only; fixed heuristic distances, not validated energies or chemical bonds.')


def alignment_center(points,cell,kind):
    """Unwrap selected surface points relative to the first one; validate a bond/ring."""
    p=np.asarray(points,float);L=np.diag(cell);n=len(p)
    if kind=='atom' and n!=1 or kind=='bond' and n!=2 or kind=='ring' and n<3:raise ValueError('Select 1 atom, 2 bonded atoms, or all atoms of one ring.')
    if kind=='atom':return p[0].copy()
    d=g.mic(p[:,None]-p[None,:],L);dist=np.linalg.norm(d,axis=-1);adj=(dist>.5)&(dist<1.85)
    if kind=='bond' and not adj[0,1]:raise ValueError('Selected atoms are not geometric neighbors.')
    if kind=='ring':
        if not np.all(adj.sum(axis=1)==2):raise ValueError('Select exactly the atoms of a simple ring.')
        order=[0]; prev=-1; cur=0
        while True:
            nxt=next(j for j in np.flatnonzero(adj[cur]) if j!=prev)
            if nxt==0:break
            if nxt in order:raise ValueError('Invalid ring.')
            order.append(nxt);prev,cur=cur,nxt
        if len(order)!=n:raise ValueError('Selected atoms do not form one connected ring.')
        u=[p[order[0]]]
        for a,b in zip(order,order[1:]):u.append(u[-1]+g.mic(p[b]-p[a],L))
        if np.linalg.norm(u[-1]+g.mic(p[0]-p[order[-1]],L)-u[0])>1e-6:raise ValueError('Ring winds around the periodic cell.')
        center=np.mean(u,axis=0)
    else:center=p[0]+.5*g.mic(p[1]-p[0],L)
    center[:2]%=L[:2];return center


def catalog_zip(path,base,models,material,family,formats=('xyz','cif','vasp','qe'),indices=None,overwrite=False,symmetry_tolerance_A=None):
    """Export unedited, unrelaxed catalog representatives, not the active scene."""
    path=Path(path);path=path if path.suffix.lower()=='.zip' else path.with_suffix('.zip')
    if path.exists() and not overwrite:raise FileExistsError(path)
    formats=tuple(formats)
    if not formats or not set(formats)<= {'xyz','cif','vasp','qe','pdb'}:raise ValueError('Catalog export supports periodic geometry formats only.')
    x,L,labels,z,source=base;ids=list(range(len(models))) if indices is None else list(indices)
    if not ids or len(set(ids))!=len(ids) or any(type(i)!=int or not 0<=i<len(models) for i in ids):raise ValueError('Invalid catalog indices.')
    p=np.c_[x*L,np.full(len(x),z/2)];c=np.diag([*L,z]); manifest=[]
    if symmetry_tolerance_A is not None and (not np.isfinite(symmetry_tolerance_A) or symmetry_tolerance_A<=0):raise ValueError('Positive finite symmetry tolerance required.')
    import hashlib
    parent_sha256=hashlib.sha256(np.asarray([*L,z],dtype='<f8').tobytes()+np.asarray(p,dtype='<f8').tobytes()).hexdigest()
    provenance=dict(parent_geometry_sha256=parent_sha256,symmetry_tolerance_A=symmetry_tolerance_A,parent_site_index_base=1,**release_provenance(GENERAL_ENGINE))
    with tempfile.TemporaryDirectory(dir=path.parent,prefix='.carbon-catalog-') as tmp:
        tmp=Path(tmp);stage=tmp/'stage.zip'
        with zipfile.ZipFile(stage,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for i in ids:
                cfg,m=models[i];sy=['C']*len(x)
                for e,j in cfg:sy[j]=e
                name=f'{family}_{i+1:05d}';d=tmp/name;meta=dict(material=material,reference=source,catalog_index=i+1,configuration=[[e,j+1] for e,j in cfg],equivalent_count=m,scope='UNEDITED_CATALOG',noncarbon_atomic_percent=100*len(cfg)/len(x))
                meta.update(provenance)
                export_bundle(d,sy,p,c,meta,formats)
                for f in sorted(d.iterdir()):archive.write(f,f'{name}/{f.name}')
                manifest.append(dict(id=name,**meta))
                import shutil;shutil.rmtree(d)
            archive.writestr('catalog.json',json.dumps(dict(material=material,family=family,count=len(ids),formats=list(formats),models=manifest,**provenance),indent=2,allow_nan=False))
        os.replace(stage,path)
    return path


def independent_permutation_check(x,L,ops,tol=.12):
    """Independent distance-matrix test of returned permutations, not completeness proof."""
    p=x*L;d=np.linalg.norm(g.mic(p[:,None]-p[None,:],L),axis=-1)
    worst=max(float(np.max(np.abs(d[np.ix_(o,o)]-d))) for o in ops)
    if worst>tol:raise ValueError('Symmetry distance consistency failed.')
    return worst
