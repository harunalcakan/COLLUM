"""Independently parse all four export formats for every 80-site N4 orbit and 17 examples."""
import argparse,csv,json,sys,tempfile,re,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'collum'))
import numpy as np
import gemmi
from scipy.optimize import linear_sum_assignment
from collections import Counter
import graphsene_workflow as w


def compare(s,p,c,t,f,metric):
    if Counter(s)!=Counter(t):raise ValueError('Composition mismatch')
    e=float(np.max(np.abs(c@c.T-metric)))
    d=f[:,None]-p[None]@np.linalg.inv(c);d-=np.rint(d)
    cost=np.linalg.norm(d@c,axis=-1);cost[np.array(t)[:,None]!=np.array(s)[None,:]]=1e9
    i,j=linear_sum_assignment(cost);err=float(cost[i,j].max())
    if err>1e-7 or e>1e-7:raise ValueError(f'Geometry mismatch {err}, metric {e}')
    return err,e


def parse(folder,s,p,c):
    x=(folder/'structure.xyz').read_text().splitlines();cx=np.array(re.search(r'Lattice="([^"]+)"',x[1])[1].split(),float).reshape(3,3);r=[l.split() for l in x[2:]];assert int(x[0])==len(r)
    yield 'XYZ',compare(s,p,c,[v[0] for v in r],np.array([v[1:] for v in r],float)@np.linalg.inv(cx),cx@cx.T)
    x=(folder/'POSCAR').read_text().splitlines();cv=np.array([v.split() for v in x[2:5]],float)*float(x[1]);sy=[e for e,k in zip(x[5].split(),map(int,x[6].split())) for _ in range(k)];assert x[7].strip().lower()=='direct'
    yield 'POSCAR',compare(s,p,c,sy,np.array([v.split() for v in x[8:]],float),cv@cv.T)
    b=gemmi.cif.read_file(str(folder/'structure.cif')).sole_block();u=gemmi.UnitCell(*[float(b.find_value('_cell_'+k)) for k in ('length_a','length_b','length_c','angle_alpha','angle_beta','angle_gamma')]);cm=np.array(u.orth.mat).T;rows=list(b.find(['_atom_site_type_symbol','_atom_site_fract_x','_atom_site_fract_y','_atom_site_fract_z']));
    yield 'CIF',compare(s,p,c,[r[0] for r in rows],np.array([[float(r[k]) for k in (1,2,3)] for r in rows]),cm@cm.T)
    x=(folder/'qe_geometry.in').read_text().splitlines();i=x.index('CELL_PARAMETERS angstrom');j=x.index('ATOMIC_POSITIONS angstrom');cq=np.array([v.split() for v in x[i+1:i+4]],float);r=[v.split() for v in x[j+1:] if v.strip()];assert 'nat='+str(len(s))+' ' in x[1]
    yield 'QE',compare(s,p,c,[v[0] for v in r],np.array([v[1:] for v in r],float)@np.linalg.inv(cq),cq@cq.T)


def main():
    a=argparse.ArgumentParser();a.add_argument('--out',required=True);a.add_argument('--archived-models',type=Path);a=a.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=False);rows=[]
    def audit(name,folder,model):
        s,p,c,meta=model;md=json.loads((folder/'metadata.json').read_text());assert md['symbols']==s and np.allclose(md['positions_A'],p) and np.allclose(md['cell_A'],c) and md['parent_sha256']==meta['parent_sha256'] and md['vacancy_ids_1based']==meta['vacancy_ids_1based'] and md['nitrogen_ids_1based']==meta['nitrogen_ids_1based']
        for fmt,(err,metric) in parse(folder,s,p,c):rows.append(dict(model=name,format=fmt,atom_count=len(s),max_position_error_A=err,max_metric_error_A2=metric,match=True))
    parent,cat,_=w.catalog(2,2,'N4')
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        for i,(cfg,_) in enumerate(cat,1):
            model=w.make_model(parent,cfg);f=d/'model';w.export_model(f,model);audit(f'N4_{i:04d}',f,model)
            for z in f.iterdir():z.unlink()
            f.rmdir()
        examples=[(rep,w.make_model(w.reference(1,1,rep))) for rep in ('primitive','rectangular')]+[(f'S1b_{i:02d}',w.make_model(parent,w.config(v,n))) for i,(v,n) in enumerate(w.LITERATURE,1)]+[('S1b_14_CuCu',w.make_model(parent,w.config(*w.LITERATURE[13]),('Cu','Cu')))]
        for name,model in examples:
            f=a.archived_models/name if a.archived_models else d/name
            if not a.archived_models:w.export_model(f,model)
            audit(name,f,model)
    with (out/'format_comparison.csv').open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
    result={'models':len(rows)//4,'format_cases':len(rows),'matches':sum(r['match'] for r in rows),'max_position_error_A':max(r['max_position_error_A'] for r in rows),'max_metric_error_A2':max(r['max_metric_error_A2'] for r in rows),'archived_examples':bool(a.archived_models),'scope':'Geometry serialization only; CIF metric and fractional sites, species-resolved periodic matching; QE geometry cards only.'}
    (out/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
