"""Run actual spglib and ICET fixed-cell comparisons; missing dependencies are failures.
ICET enumerates with sizes=[1] on the already expanded supplied parent, not on a
primitive cell with multiple allowed superlattice shapes. Disagreements are retained.
No timing superiority claim is made. Test small cells first.
"""
import argparse,csv,itertools,json,platform,sys,time,traceback,importlib.metadata as im
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'collum'))
import numpy as np
from scipy.optimize import linear_sum_assignment
import grs_builder as g,material_library as ml

def map_positions(a,b,L,tol):
    d=a[:,None]-b[None,:];d-=np.rint(d);cost=np.linalg.norm(d*L,axis=-1)
    i,j=linear_sum_assignment(cost)
    if not np.array_equal(i,np.arange(len(a))) or cost[i,j].max()>tol:raise ValueError(f'Unmatched sites, maximum error {cost[i,j].max():.6g} Å')
    return j

def spg_ops(spglib,x,L,tol):
    cell=np.diag([*L,20.]);f=np.c_[x,np.full(len(x),.5)];sym=spglib.get_symmetry((cell,f,[6]*len(f)),symprec=tol)
    if sym is None:raise ValueError('spglib returned no symmetry')
    ops=set();rejected=0
    for R,t in zip(sym['rotations'],sym['translations']):
        if np.any(R[2,:2]) or np.any(R[:2,2]):continue
        r=R[:2,:2];metric=np.diag(L**2)
        if not np.allclose(r.T@metric@r,metric,atol=1e-7,rtol=0):continue
        try: p=map_positions((f@R.T+t)[:,:2],x,L,tol+1e-8)
        except ValueError:rejected+=1;continue
        ops.add(tuple(p))
    return ops,rejected

def canon(cfg,ops):return min(tuple(sorted((e,int(p[i])) for e,i in cfg)) for p in ops)

def icet_case(Atoms,enumerate_structures,x,L,ops,fam,tol):
    n=len(x);counts={e:fam.count(e) for e in set(fam)};counts['C']=n-len(fam)
    atom=Atoms('C'*n,scaled_positions=np.c_[x,np.full(n,.5)],cell=np.diag([*L,20.]),pbc=[True,True,False])
    restrictions={e:(max(0,(v-.1)/n),min(1,(v+.1)/n)) for e,v in counts.items()}
    expected={cfg:m for cfg,m in g.enumerate_models(n,ops,fam)};seen=set();count=0;start=time.perf_counter()
    for a in enumerate_structures(atom,sizes=[1],chemical_symbols=sorted(counts),concentration_restrictions=restrictions,niggli_reduce=False,symprec=tol,position_tolerance=tol):
        count+=1
        if len(a)!=n or not np.allclose(a.cell.array,atom.cell.array,atol=1e-7,rtol=0):raise ValueError('ICET changed fixed parent cell')
        sy=a.get_chemical_symbols()
        if any(sy.count(e)!=v for e,v in counts.items()):raise ValueError('ICET returned wrong composition')
        mapping=map_positions(a.get_scaled_positions()[:,:2],x,L,1e-5)
        cfg=tuple(sorted((e,int(i)) for e,i in zip(sy,mapping) if e!='C'))
        seen.add(canon(cfg,ops))
    missing=set(expected)-seen;extra=seen-set(expected)
    return dict(collum_count=len(expected),icet_count=count,distinct_collum_orbits_hit=len(seen),duplicate_representatives=count-len(seen),missing=len(missing),extra=len(extra),icet_seconds=time.perf_counter()-start,match=count==len(expected) and not missing and not extra and count==len(seen))

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    env={'python':sys.version,'platform':platform.platform(),'versions':{}}
    for name in ['numpy','scipy','ase','spglib','icet']:
        try:env['versions'][name]=im.version(name)
        except im.PackageNotFoundError:env['versions'][name]=None
    (out/'environment.json').write_text(json.dumps(env,indent=2))
    try:
        import spglib
        from ase import Atoms
        from icet.tools import enumerate_structures
    except ImportError:
        (out/'error.log').write_text(traceback.format_exc());print('Incomplete: dependency unavailable',file=sys.stderr);return 2
    rows=[];ic=[]
    for name in ml.MATERIALS:
        for nx,ny in [(1,1),(2,2),(2,3)]:
            x,L,_=g.supercell(*ml.reference(name)[:3],nx,ny)
            for tol in [.005,.02,.06,.1]:
                row=dict(lattice=name,nx=nx,ny=ny,N=len(x),tolerance_A=tol);ops=None
                try:
                    ops=set(map(tuple,g.operations(x,L,tol)));other,rejected=spg_ops(spglib,x,L,tol)
                    row.update(collum_ops=len(ops),spglib_ops=len(other),spglib_mapping_rejected=rejected,collum_only=len(ops-other),spglib_only=len(other-ops),match=ops==other and rejected==0,status='measured')
                except Exception as e:row.update(status='error',error=repr(e),match=False)
                rows.append(row)
                if (nx,ny)==(1,1) and tol in (.005,.06):
                    for fam in ['B','N','BB','NN','BN']:
                        r=dict(lattice=name,N=len(x),family=fam,tolerance_A=tol)
                        try:
                            if ops is None:raise ValueError('COLLUM operations unavailable')
                            r.update(icet_case(Atoms,enumerate_structures,x,L,ops,fam,tol),status='measured')
                        except Exception as e:r.update(status='error',error=repr(e),match=False)
                        ic.append(r)
    for name,data in [('spglib_comparison.csv',rows),('icet_comparison.csv',ic)]:
        keys=list(dict.fromkeys(k for r in data for k in r))
        with (out/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(data)
    summary={'spglib_cases':len(rows),'spglib_matches':sum(bool(r['match']) for r in rows),'icet_cases':len(ic),'icet_matches':sum(bool(r['match']) for r in ic),'note':'Mismatches require interpretation; spglib and fitted minimax tolerances are not interchangeable.'}
    (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2));return int(any(not r['match'] for r in rows+ic))
if __name__=='__main__':sys.exit(main())
