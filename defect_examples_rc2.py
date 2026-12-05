"""Generate reproducible examples and raw data (fresh output directory)."""
import argparse,csv,json
from pathlib import Path
import numpy as np
from test_defects_rc2 import surface
import defect_tools as dt
from molecule_io import export_bundle
import material_library as ml

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',default='defect_examples_rc2');args=ap.parse_args();out=Path(args.out);out.mkdir(parents=True,exist_ok=False);rows=[]
    for name in ml.MATERIALS:
        for mode in dt.MODES:
            a=surface(name,4,4);kw={'single':dict(anchor=0),'adjacent_pair':dict(anchor=0),'random_vacancies':dict(percent=5,seed=17),'single_pore':dict(center=a.p[0,:2],radius=1.7),'grid_pores':dict(grid=(2,2),radius=1.8),'random_pores':dict(count=3,radius=1.8,seed=42)}[mode];i,r=dt.plan(a,mode,**kw);dt.apply_plan(a,i,r)
            export_bundle(out/name/mode,a.sy,a.p,a.cell,dict(material=name,reference=a.source,original_indices=a.ids,defect_history=a.log,current_defect_graph=dict(r['after'],screen_pass=r['screen_pass'])),['xyz','cif','vasp']);p=r['parameters'];b=r['after'];rows.append(dict(material=name,mode=mode,initial_atoms=r['before']['atom_count'],removed=r['removed_count'],remaining=b['atom_count'],removed_percent=100*r['removed_fraction'],nominal_pore_radius_A=p.get('radius_A',''),nominal_pore_count=len(p.get('centers_A',[])),nominal_circle_area_percent=100*p['nominal_circle_area_fraction'] if 'nominal_circle_area_fraction' in p else '',components=b['graph_components'],undercoordinated=b['undercoordinated_sites'],isolated=b['isolated_sites'],screen_pass=r['screen_pass']))
    with (out/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(f'{len(rows)} examples; {sum(r["screen_pass"] for r in rows)} passed connectivity screen')
if __name__=='__main__':main()
