"""External published fractional coordinates and declared symmetry groups.
Ke et al. Materials 15 (2022) 5675, DOI 10.3390/ma15165675, section 3.1.
Wang et al. correction DOI 10.1039/C8TA90070A (same coordinate source as COLLUM).
No electronic-structure optimization is performed. Pmmm and Cmmm are planar
embeddings of the published symmetry (normal reflection duplicates removed).
"""
import argparse,csv,itertools,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'collum'))
import numpy as np
from scipy.optimize import linear_sum_assignment
import gemmi
import grs_builder as g,material_library as ml

def expand(sg,sites):
    ops=gemmi.SpaceGroup(sg).operations(); result=[]
    for xyz in sites:
        for op in ops:
            p=np.mod(op.apply_to_xyz(xyz),1)
            if not any(np.linalg.norm((p-q)-np.rint(p-q))<1e-9 for q in result):result.append(p)
    return np.asarray(result)[:,:2]

def distances(a,b,L):
    d=a[:,None]-b[None,:];d-=np.rint(d);return np.linalg.norm(d*L,axis=-1)

def external_ops(x,L,nx,ny,sg):
    # Apply known published conventional-cell group to all parent sites, plus integer translations.
    n=len(x); rep=np.array([nx,ny]); parent=x*rep; maps=set()
    for op in gemmi.SpaceGroup(sg).operations():
        transformed=np.array([op.apply_to_xyz([*v,.5])[:2] for v in parent])
        for i,j in itertools.product(range(nx),range(ny)):
            y=(transformed+[i,j])/rep
            cost=distances(y,x,L);a,b=linear_sum_assignment(cost)
            assert np.array_equal(a,np.arange(n)) and cost[a,b].max()<1e-7
            maps.add(tuple(b))
    return maps

def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    specs=[('Biphenylene','P m m m',[[.199,.659,.5],[.5,.160,.5]],[3.763,4.512],[0,.5],'10.3390/ma15165675','independent published rounded coordinates'),('Popgraphene','C m m m',[[.5,.077,.5],[.690,.326,.5]],[3.6833,9.1124],[0,0],'10.1039/C8TA90070A','same source; independent group expansion')]
    summary=[];rows=[];sites=[]
    for name,sg,asym,extL,shift,doi,scope in specs:
        x,L,labels,_=ml.reference(name); extL=np.asarray(extL);y=expand(sg,asym);assert len(y)==len(x)
        shifted=(y+shift)%1;d=distances(x,shifted,extL);a,b=linear_sum_assignment(d)
        # Fractional-coordinate comparison in literature metric, with published origin shift only.
        vals=d[a,b];summary.append(dict(lattice=name,doi=doi,scope=scope,N=len(x),collum_a=L[0],collum_b=L[1],reference_a=extL[0],reference_b=extL[1],a_relative_percent=100*(L[0]/extL[0]-1),b_relative_percent=100*(L[1]/extL[1]-1),origin_shift_x=shift[0],origin_shift_y=shift[1],rmsd_reference_metric_A=float(np.sqrt(np.mean(vals**2))),max_displacement_A=float(vals.max())))
        for i,j in zip(a,b):sites.append(dict(lattice=name,collum_site=i+1,reference_site=j+1,collum_fx=x[i,0],collum_fy=x[i,1],published_fx=y[j,0],published_fy=y[j,1],displacement_A=d[i,j]))
        # Reorder exact reference to COLLUM rows; use external origin for applying group.
        y=y[b];
        for nx,ny in [(1,1),(2,2),(2,3),(4,4)]:
            ex,LL,_=g.supercell(y,extL,labels,nx,ny);xx,CL,_=g.supercell(x,L,labels,nx,ny)
            # The origin shift wraps sites between primitive cells. Match entire expanded parent.
            cost=distances(xx,ex+np.array(shift)/[nx,ny],extL*[nx,ny]);a,b=linear_sum_assignment(cost);inv=np.argsort(b)
            external={tuple(inv[np.asarray(p)[b]]) for p in external_ops(ex,LL,nx,ny,sg)}
            for tol in [.005,.02,.06,.1]:
                ours=set(map(tuple,g.operations(xx,CL,tol)))
                # independent known group check; equality of complete permutation sets, not just counts
                rows.append(dict(lattice=name,nx=nx,ny=ny,N=len(xx),tolerance_A=tol,external_operations=len(external),collum_operations=len(ours),missing=len(external-ours),extra=len(ours-external),match=ours==external))
    for fn,data in [('coordinate_comparison.csv',summary),('site_comparison.csv',sites),('published_group_comparison.csv',rows)]:
        with (out/fn).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
    report={'coordinate_cases':summary,'group_cases':len(rows),'group_matches':sum(r['match'] for r in rows),'gemmi_version':gemmi.__version__,'limitations':'Biphenylene: rounded external literature coordinates; Popgraphene: same-source expansion; no independent optimized Graphsene coordinates or energy calculation.'}
    (out/'literature_summary.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();run(a.out)
