"""Third-party ASE readback and spglib fixed-supercell audit.
QE input is a syntax-only wrapper around the literal exported geometry fragment;
it is not a runnable physics protocol, uses placeholder UPF names, and is never executed.
"""
import argparse,csv,json,sys,itertools,platform
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from scipy.optimize import linear_sum_assignment
import ase,spglib
from ase.io import read
from ase.data import atomic_masses,atomic_numbers
import grs_builder as g
import graphsene_workflow as w

def permutations(p,c):
    f=(p@np.linalg.inv(c))%1
    data=spglib.get_symmetry((c,f,[6]*len(p)),symprec=.005)
    if data is None:raise ValueError('spglib did not recover symmetry')
    ops=set()
    for rot,t in zip(data['rotations'],data['translations']):
        v=f@rot.T+t;d=v[:,None]-f[None];d-=np.rint(d)
        cost=np.linalg.norm(d@c,axis=-1)
        i,j=linear_sum_assignment(cost)
        assert np.max(cost[i,j])<.005
        ops.add(tuple(map(int,j)))
    return sorted(ops)

def check_readbacks(model,folder):
    sy,p,c,_=model;w.export_model(folder,model)
    fragment=(folder/'qe_geometry.in').read_text()
    species=list(dict.fromkeys(sy))
    wrapper="&CONTROL\n calculation='scf'\n/\n&SYSTEM\n ibrav=0, nat=%d, ntyp=%d\n/\n&ELECTRONS\n/\nATOMIC_SPECIES\n"%(len(sy),len(species))
    wrapper+=''.join(f'{s} {atomic_masses[atomic_numbers[s]]} {s}.placeholder.UPF\n' for s in species)
    wrapper+=fragment+'\nK_POINTS gamma\n'
    (folder/'syntax_only.in').write_text(wrapper)
    row={}
    for name,fmt in [('structure.xyz','extxyz'),('POSCAR','vasp'),('syntax_only.in','espresso-in')]:
        a=read(folder/name,format=fmt)
        assert len(a)==len(sy)
        np.testing.assert_allclose(np.asarray(a.cell),c,rtol=0,atol=2e-8)
        d=a.positions[:,None]-p[None];f=d@np.linalg.inv(c);f-=np.rint(f)
        cost=np.linalg.norm(f@c,axis=-1)
        cost[np.asarray(a.get_chemical_symbols())[:,None]!=np.asarray(sy)[None,:]]=1e6
        ii,jj=linear_sum_assignment(cost)
        error=float(cost[ii,jj].max());assert error<2e-8,(name,error)
        row[name]=error
    return row

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True,type=Path);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    p,c,l,src=w.reference(2,3,reference_kind='projected')
    ops=permutations(p,c)
    # Independent partition by spglib maps of ordered B/N sites.
    counts={}
    for i,j in itertools.permutations(range(len(p)),2):
        key=min((q[i],q[j]) for q in ops);counts[key]=counts.get(key,0)+1
    ref={tuple(i for e,i in cfg):m for cfg,m in g.enumerate_models(len(p),g.operations(p[:,:2]/np.diag(c)[:2],np.diag(c)[:2],.005),'BN')}
    assert counts==ref,(len(counts),len(ref))
    parent,rows,meta=w.catalog(2,2,'N4',reference_kind='projected')
    results=[]
    with TemporaryDirectory() as td:
        for k,(cfg,mult) in enumerate(rows,1):
            folder=Path(td)/'model'
            data=check_readbacks(w.make_model(parent,cfg),folder)
            results.append(dict(model=k,multiplicity=mult,**data))
            for f in folder.iterdir():f.unlink()
            folder.rmdir()
    with (a.out/'ASE_N4_readback.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(results[0]));writer.writeheader();writer.writerows(results)
    summary=dict(ASE=ase.__version__,spglib=spglib.__version__,platform=platform.platform(),BN_representatives=len(counts),BN_assignments=sum(counts.values()),spglib_permutations=len(ops),N4_models=len(results),ASE_checks=len(results)*3,max_site_error_A=max(row[name] for row in results for name in ('structure.xyz','POSCAR','syntax_only.in')),QE_note='syntax-only ASE readback, not an electronic structure calculation')
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2));print(summary)
if __name__=='__main__':main()
