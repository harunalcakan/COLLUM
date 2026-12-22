"""Independent fixed-parent audit: Gemmi Cmmm projected operations, image distances,
constraint enumeration and union-find connected components. Cmmm is a tested
hypothesis for the reconstructed template, not an author-reported space group.
No production symmetry or orbit routine is used to obtain the reference result.
"""
import argparse,csv,itertools,json,sys,platform,hashlib,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'collum'))
import numpy as np
import gemmi
from scipy.optimize import linear_sum_assignment
import graphsene_workflow as w


def reference_ops(p,cell,nx,ny):
    f=p@np.linalg.inv(cell); N=len(p); ops={}; worst=0.
    for op in gemmi.SpaceGroup('C m m m').operations():
        base=f*np.array([nx,ny,1]); transformed=np.array([op.apply_to_xyz(v.tolist()) for v in base]);
        for i,j in itertools.product(range(nx),range(ny)):
            a=(transformed+[i,j,0])/[nx,ny,1]
            d=a[:,None,:]-f[None,:,:]; d-=np.rint(d); cost=np.linalg.norm(d@cell,axis=-1)
            ix,iy=linear_sum_assignment(cost); err=float(cost[ix,iy].max());worst=max(worst,err)
            if err>0.06:raise ValueError(f'Gemmi hypothesis exceeds default tolerance: {err}')
            key=tuple(int(k) for k in iy);ops[key]=min(ops.get(key,float('inf')),err)
    return ops,worst


def graph(p,c):
    d=np.full((len(p),len(p)),np.inf)
    for i,j in itertools.product((-1,0,1),repeat=2):
        d=np.minimum(d,np.linalg.norm(p[None]-p[:,None]+i*c[0]+j*c[1],axis=-1))
    adj=(d>0.1)&(d<1.75)
    if not np.all(adj.sum(0)==3):raise ValueError('parent degree mismatch')
    return [set(np.flatnonzero(a).tolist()) for a in adj]


def independent_candidates(neigh,mode):
    n=len(neigh)
    if mode=='single':return {((i,),()) for i in range(n)}
    out=set()
    for i,j in itertools.combinations(range(n),2):
        if mode=='double' or (mode=='adjacent' and j in neigh[i]):out.add(((i,j),()))
        elif mode=='N4':
            # Enumerate four-subsets of the union, independently of production's 2+2 loops.
            for N in itertools.combinations(sorted((neigh[i]|neigh[j])-{i,j}),4):
                if len(neigh[i].intersection(N))==len(neigh[j].intersection(N))==2:out.add(((i,j),N))
    return out


def components(candidates,ops):
    ordered=sorted(candidates); idx={k:i for i,k in enumerate(ordered)}; parent=list(range(len(ordered)))
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,(V,N) in enumerate(ordered):
        for p in ops:
            key=(tuple(sorted(p[k] for k in V)),tuple(sorted(p[k] for k in N)))
            a,b=root(i),root(idx[key]);
            if a!=b:parent[max(a,b)]=min(a,b)
    groups={}
    for i,k in enumerate(ordered):groups.setdefault(root(i),set()).add(k)
    return list(groups.values())


def prodkey(cfg):return (tuple(i for e,i in cfg if e=='V'),tuple(i for e,i in cfg if e=='N'))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);ap.add_argument('--require-spglib',action='store_true');a=ap.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    try:import spglib
    except ImportError:spglib=None
    env={'python':sys.version,'platform':platform.platform(),'gemmi':gemmi.__version__,'numpy':np.__version__,'spglib':getattr(spglib,'__version__',None),'scope':__doc__,'source_hashes':{str(f.relative_to(Path(__file__).resolve().parents[1])):hashlib.sha256(f.read_bytes()).hexdigest() for f in (Path(__file__).resolve(),Path(w.__file__),Path(w.g.__file__))}}
    (out/'environment.json').write_text(json.dumps(env,indent=2))
    rows=[];symrows=[];orbits=[];sensitivity=[]
    for nx,ny in [(1,1),(1,2),(2,1),(2,2)]:
        p,c,labels,_=w.reference(nx,ny);n=len(p);ops,worst=reference_ops(p,c,nx,ny);neigh=graph(p,c);prod_ops=set(map(tuple,w.rectangular_parent(nx,ny)[4])); gemmi_match=set(ops)==prod_ops
        for tol in (.005,.02,.06,.10):
            prod=set(map(tuple,w.g.operations(p[:,:2]/np.diag(c)[:2],np.diag(c)[:2],tol)))
            row=dict(nx=nx,ny=ny,N=n,tolerance_A=tol,gemmi_ops=sum(e<=tol+1e-9 for e in ops.values()),production_ops=len(prod),gemmi_max_mapping_A=worst,gemmi_match=prod=={k for k,e in ops.items() if e<=tol+1e-9},spglib_status='NOT_RUN_DEPENDENCY_MISSING',spglib_match=None)
            if spglib is not None:
                from external_comparison import spg_ops
                other,rejected=spg_ops(spglib,p[:,:2]/np.diag(c)[:2],np.diag(c)[:2],tol)
                row.update(spglib_status='MEASURED',spglib_match=other==prod and rejected==0,spglib_ops=len(other),spglib_rejected=rejected)
            symrows.append(row)
        for mode in ('single','adjacent','double','N4'):
            candidates=independent_candidates(neigh,mode);groups=components(candidates,ops);_,production,meta=w.catalog(nx,ny,mode)
            # Compare every member of every orbit, not just the number of orbits.
            independent={min(g):g for g in groups}; expected={}
            for cfg,mult in production:
                key=prodkey(cfg);V,N=key;members={(tuple(sorted(q[i] for i in V)),tuple(sorted(q[i] for i in N))) for q in prod_ops}
                if len(members)!=mult:raise ValueError('production multiplicity mismatch')
                canonical=min(members)
                if canonical in expected:raise ValueError('duplicate representative')
                expected[canonical]=members
            bad=sum(independent.get(k)!=v for k,v in expected.items());missing=len(independent.keys()-expected.keys());extra=len(expected.keys()-independent.keys());match=gemmi_match and independent==expected and meta['assignments']==len(candidates)
            rows.append(dict(nx=nx,ny=ny,N=n,mode=mode,assignments=len(candidates),independent_orbits=len(groups),production_orbits=len(production),different_orbits=bad,missing=missing,extra=extra,match=match))
            if (nx,ny)==(2,2):
                for tol in (.005,.02,.06,.1):
                    sub=[k for k,e in ops.items() if e<=tol+1e-9]
                    sensitivity.append(dict(tolerance_A=tol,mode=mode,operations=len(sub),orbits=len(components(candidates,sub))))
                for k,group in sorted(independent.items()):orbits.append(dict(mode=mode,vacancies_1based=';'.join(str(i+1) for i in k[0]),nitrogen_1based=';'.join(str(i+1) for i in k[1]),multiplicity=len(group)))
            print(rows[-1],flush=True)
    for name,data in [('catalog_comparison',rows),('symmetry_comparison',symrows),('independent_80site_orbits',orbits),('tolerance_sensitivity',sensitivity)]:
        with (out/(name+'.csv')).open('w',newline='') as f:
            wr=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)));wr.writeheader();wr.writerows(data)
    summary={'catalog_cases':len(rows),'catalog_matches':sum(r['match'] for r in rows),'assignments_checked':sum(r['assignments'] for r in rows),'orbits_checked':sum(r['independent_orbits'] for r in rows),'gemmi_cases':len(symrows),'gemmi_matches':sum(r['gemmi_match'] for r in symrows),'spglib_cases':sum(r['spglib_status']=='MEASURED' for r in symrows),'spglib_matches':sum(r['spglib_match'] is True for r in symrows),'scope':'Reconstructed parent only; no physical stability or author coordinate validation. Independent algorithm with external Gemmi symmetry operators, not ICET enumeration.'}
    (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2));return int(summary['catalog_matches']!=len(rows) or summary['gemmi_matches']!=len(symrows) or (spglib is not None and summary['spglib_matches']!=len(symrows)) or (a.require_spglib and spglib is None))
if __name__=='__main__':sys.exit(main())
