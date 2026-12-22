"""Reproduce rc7 geometric evidence and model bundles; no DFT."""
import argparse,sys,csv,json,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'collum'))
import graphsene_workflow as w

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);a=parser.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    summaries=[]
    for mode in ('single','adjacent','double','N4'):
        parent,rows,meta=w.catalog(2,2,mode);summaries.append(meta)
        with (out/(mode+'_catalog.csv')).open('w',newline='') as f:
            writer=csv.writer(f);writer.writerow(['model','vacancies_1based','nitrogen_1based','multiplicity']);writer.writerows((k+1,';'.join(str(i+1) for e,i in cfg if e=='V'),';'.join(str(i+1) for e,i in cfg if e=='N'),mult) for k,(cfg,mult) in enumerate(rows))
    audit=w.literature_audit();(out/'S1b_mapping.json').write_text(json.dumps(audit,indent=2));(out/'catalog_summary.json').write_text(json.dumps(summaries,indent=2));
    with (out/'S1b_mapping.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(audit[0]));writer.writeheader();writer.writerows(audit)
    models=out/'models';models.mkdir(exist_ok=True)
    for rep in ('primitive','rectangular'):
        w.export_model(models/rep,w.make_model(w.reference(1,1,rep)))
    parent=w.reference(2,2)
    for (v,n),r in zip(w.LITERATURE,audit):
        w.export_model(models/('S1b_%02d'%r['figure_S1b_model']),w.make_model(parent,w.config(v,n)),{'literature':r,'literature_doi':w.DOI})
    w.export_model(models/'S1b_14_CuCu',w.make_model(parent,w.config(*w.LITERATURE[13]),('Cu','Cu')),{'literature_doi':w.DOI,'literature_model':14,'note':'Initial Cu positions at parent vacant C sites; not optimized literature Cu coordinates.'})
    p,c,l,src=w.reference(1,1,'primitive');q,C,L,_=w.reference();edges=w.bonds(p,c)
    (out/'cell_summary.json').write_text(json.dumps({'primitive':{'atoms':len(p),'lengths_A':np.linalg.norm(c,axis=1).tolist(),'gamma_deg':float(np.degrees(np.arccos(c[0]@c[1]/np.linalg.norm(c[0])/np.linalg.norm(c[1])))),'area_A2':float(np.linalg.det(c)/c[2,2]),'site_labels':{k:l.count(k) for k in set(l)},'directed_edges':len(edges)},'rectangular':{'atoms':len(q),'area_A2':float(np.linalg.det(C)/C[2,2])}},indent=2))
    print(json.dumps(summaries,indent=2))
if __name__=='__main__':main()
