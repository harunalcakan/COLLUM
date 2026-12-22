"""Reproducible independent-path audit of geometry generation (not DFT validation).
Run: python validation/geometry_audit.py --out audit_results
Gemmi is an optional independent CIF/PDB reader; ASE/spglib tested separately.
"""
import argparse, csv, itertools, json, platform, sys, tempfile, time
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist, pdist
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'collum'))
import grs_builder as g
import material_library as ml
from molecule_io import export_bundle, place
from studio_extensions import cap_edges, from_smiles
try:
    import gemmi
except ImportError:
    gemmi=None


def reference_ops(x,L,tol=.06):
    """Independent explicit-image Euclidean matching; no production MIC/tree.
    Enumerates metric-preserving integer maps of the rectangular cell and all
    anchor translations. Scope: rectangular supercell-compatible isometries.
    """
    shifts=np.array(list(itertools.product((-1,0,1),repeat=2)))*L
    r=x*L; n=len(r); images=np.concatenate([r+s for s in shifts]); found=set()
    G=np.diag(L**2)
    for v in itertools.product((-1,0,1),repeat=4):
        A=np.array(v).reshape(2,2)
        if abs(round(np.linalg.det(A)))!=1 or not np.allclose(A.T@G@A,G,rtol=0,atol=1e-7): continue
        t=x@A.T
        for anchor in x:
            p=((t+anchor-t[0])%1)*L
            d=cdist(p,images).reshape(n,9,n).min(axis=1)
            if np.max(d.min(axis=1))>tol:continue
            i,j=linear_sum_assignment(d)
            if np.max(d[i,j])<=tol: found.add(tuple(j))
    return found


def candidates(n,fam):
    if fam=='pristine':return {()}
    if fam in ('B','N'):return {((fam,i),) for i in range(n)}
    pairs=itertools.permutations(range(n),2) if fam=='BN' else itertools.combinations(range(n),2)
    return {tuple(sorted(((fam[0],i),(fam[1],j)))) for i,j in pairs}


def check_catalog(n,ops,fam):
    remaining=candidates(n,fam); raw=len(remaining); count=0
    for cfg,m in g.enumerate_models(n,np.array(sorted(ops)),fam):
        orbit={tuple(sorted((e,p[i]) for e,i in cfg)) for p in ops}
        assert cfg==min(orbit) and len(orbit)==m and orbit<=remaining,(fam,cfg)
        remaining.difference_update(orbit);count+=1
    assert not remaining,(fam,len(remaining))
    return raw,count


def explicit_coordination(x,L):
    r=x*L; shifts=np.array(list(itertools.product((-1,0,1),repeat=2)))*L
    d=cdist(r,np.concatenate([r+s for s in shifts])); bonds=(d>.1)&(d<1.75)
    assert np.all(bonds.sum(axis=1)==3)
    return float(d[bonds].min()),float(d[bonds].max())


def compare(s,p,c,t,q,b,periodic=True):
    assert Counter(s)==Counter(t)
    np.testing.assert_allclose(c,b,rtol=0,atol=5e-8)
    errors=[]
    for e in set(s):
        a=p[np.array(s)==e];z=q[np.array(t)==e];delta=a[:,None]-z[None,:]
        if periodic:delta-=np.round(delta/np.diag(c))*np.diag(c)
        d=np.linalg.norm(delta,axis=-1);i,j=linear_sum_assignment(d);errors.extend(d[i,j])
    return max(errors,default=0.)


def audit_formats(out,s,p,c):
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp)/'files';export_bundle(d,s,p,c,{'source':'audit'},['xyz','cif','vasp','qe','pdb'])
        x=(d/'structure.xyz').read_text().splitlines(); assert int(x[0])==len(x)-2
        cx=np.array(x[1].split('"')[1].split(),float).reshape(3,3); rows=[l.split() for l in x[2:]]
        ans={'XYZ_custom_parser':compare(s,p,c,[r[0] for r in rows],np.array([r[1:] for r in rows],float),cx)}
        v=(d/'POSCAR').read_text().splitlines();cv=np.array([l.split() for l in v[2:5]],float)*float(v[1]);symbols=[e for e,n in zip(v[5].split(),map(int,v[6].split())) for _ in range(n)];assert v[7].lower()=='direct'
        ans['POSCAR_custom_parser']=compare(s,p,c,symbols,np.array([l.split() for l in v[8:]],float)@cv,cv)
        k=(d/'qe_geometry.in').read_text().splitlines();i=k.index('CELL_PARAMETERS angstrom');j=k.index('ATOMIC_POSITIONS angstrom');rows=[l.split() for l in k[j+1:]]
        ans['QE_cards_custom_parser']=compare(s,p,c,[r[0] for r in rows],np.array([r[1:] for r in rows],float),np.array([l.split() for l in k[i+1:i+4]],float))
        if gemmi is not None:
            a=gemmi.read_small_structure(str(d/'structure.cif'));cb=np.array(a.cell.orth.mat.tolist()).T
            ans['CIF_Gemmi']=compare(s,p,c,[v.element.name for v in a.sites],np.array([list(a.cell.orthogonalize(v.fract)) for v in a.sites]),cb)
            st=gemmi.read_structure(str(d/'structure.pdb')); atoms=[a for ch in st[0] for res in ch for a in res];pb=np.array([list(a.pos) for a in atoms]);assert Counter(a.element.name for a in atoms)==Counter(s)
            # PDB retains ordering but cell/coordinates have only 3 decimal places.
            np.testing.assert_allclose([st.cell.a,st.cell.b,st.cell.c],np.diag(c),atol=.00051,rtol=0)
            ans['PDB_Gemmi']=float(np.max(np.linalg.norm(pb-p,axis=1)))
        for k,v in ans.items():assert v<(.0009 if k=='PDB_Gemmi' else 1e-7),(k,v)
        return ans


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=Path('audit_results'));a=ap.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=True)
    catalog=[];formats=[];caps=[];failures=[]
    for name in ml.MATERIALS:
        ref=ml.reference(name)
        for nx,ny in [(1,1),(2,2),(2,3)]:
            x,L,labels=g.supercell(*ref[:3],nx,ny);n=len(x);lo,hi=explicit_coordination(x,L)
            o=reference_ops(x,L);prod={tuple(p) for p in g.operations(x,L,.06)};assert o==prod,(name,nx,ny,len(o),len(prod))
            for fam in ('pristine','B','N','BB','NN','BN'):
                raw,count=check_catalog(n,o,fam);catalog.append(dict(material=name,nx=nx,ny=ny,atoms=n,family=fam,operations=len(o),raw=raw,unique=count,exact_partition=True,bond_min_A=lo,bond_max_A=hi))
            p=np.c_[x*L,np.full(n,10.)];c=np.diag([*L,20.]);s=['C']*n;s[0]='B';s[-1]='N'
            # Exercise off-cell XY positions and mixed elements / rigid adsorbate.
            p=p+np.array([-.37,.22,0.]);ms,mr,_=from_smiles('O');p=np.vstack([p,place(mr,[L[0]/2,L[1]/2,14.],[20,30,40])]);s+=ms
            results=audit_formats(out,s,p,c)
            for fmt,err in results.items():formats.append(dict(material=name,nx=nx,ny=ny,format=fmt,atoms=len(s),max_error_A=err))
            p=np.c_[x*L,np.full(n,10.)];s=['C']*n
            fs,fp,orig=cap_edges(s,p,c,x*L,list(range(1,n+1)))
            d=cdist(p,p);cc=((d>.5)&(d<1.75)).sum(axis=1);h=cdist(p,fp[n:]);ch=((h>.5)&(h<1.25)).sum(axis=1)
            assert np.all(cc+ch==3) and np.all((h<1.25).sum(axis=0)==1)
            np.testing.assert_allclose(h.min(axis=0),1.09,atol=1e-9)
            caps.append(dict(material=name,nx=nx,ny=ny,carbon=n,edge_H=len(orig),all_C_three_neighbors=True,max_CH_error_A=float(np.max(np.abs(h.min(axis=0)-1.09)))))
            print('PASS',name,nx,ny,'symmetry, six families, formats, edge caps',flush=True)
    for filename,rows in [('catalog_audit.csv',catalog),('format_audit.csv',formats),('finite_edge_audit.csv',caps)]:
        with (out/filename).open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    result=dict(python=sys.version,platform=platform.platform(),numpy=np.__version__,gemmi=None if gemmi is None else gemmi.__version__,catalog_cases=len(catalog),format_cases=len(formats),edge_cases=len(caps),scope='Independent implementation with same supplied coordinates, 0.06 A tolerance and rectangular metric; not independent original coordinates or spglib. No DFT.',max_errors_A={k:max(r['max_error_A'] for r in formats if r['format']==k) for k in {r['format'] for r in formats}})
    (out/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
