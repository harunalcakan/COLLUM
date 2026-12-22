"""Independent orbit count via Burnside's lemma; validates counts under supplied permutations, not physical symmetry."""
import argparse,csv,json,time
from pathlib import Path
import numpy as np
import grs_builder as g

def burnside(ops):
    fixed=[]
    for p in ops:
        p=np.asarray(p); i=np.arange(len(p)); f=int(np.sum(p==i)); two=int(np.sum((p[p]==i)&(p!=i)))//2
        fixed.append((1,f,f,f*(f-1)//2+two,f*(f-1)//2+two,f*(f-1)))
    sums=np.sum(fixed,axis=0)
    if np.any(sums%len(ops)): raise ValueError('Noninteger Burnside count: invalid group')
    return dict(zip(('pristine','B','N','BB','NN','BN'),map(int,sums//len(ops))))

def benchmark():
    rows=[]
    for nx,ny in [(1,1),(2,2),(2,3),(3,3)]:
        x,L,s,_=g.reference(); x,L,s=g.supercell(x,L,s,nx,ny)
        t=time.perf_counter(); ops=g.operations(x,L,.06); sym=time.perf_counter()-t
        independent=burnside(ops); t=time.perf_counter(); observed={}; raw=0
        for fam in independent:
            models=list(g.enumerate_models(len(x),ops,fam)); observed[fam]=len(models); raw+=sum(v for _,v in models)
        elapsed=time.perf_counter()-t
        expected=1+2*len(x)**2
        if independent!=observed or raw!=expected: raise AssertionError((independent,observed,raw,expected))
        rows.append(dict(nx=nx,ny=ny,atoms=len(x),operations=len(ops),raw=raw,unique=sum(observed.values()),reduction_percent=100*(1-sum(observed.values())/raw),symmetry_seconds=round(sym,6),enumeration_seconds=round(elapsed,6),burnside_match=True,**observed))
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,default=Path('benchmark.csv')); a=p.parse_args(); rows=benchmark()
    with a.out.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps(rows,indent=2))
