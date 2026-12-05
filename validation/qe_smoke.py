"""External Quantum ESPRESSO smoke test of a genuine COLLUM exported model.
Require a real carbon PBE UPF; no downloaded/fabricated pseudopotentials.
One SCF is an interoperability check, not a converged production study.
"""
import argparse,json,sys,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import material_library as ml
from structure_tools import read_structure,write_structure
from qe_workflow import prepare,run

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--pseudo-dir',required=True);p.add_argument('--exe',default='pw.x');p.add_argument('--ecutwfc',type=float,required=True);p.add_argument('--ecutrho',type=float,required=True);p.add_argument('--kmesh',type=int,nargs=2,default=[6,6]);p.add_argument('--threads',type=int,default=1);a=p.parse_args()
    out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=False)
    x,L,_,src=ml.reference('Graphene');d=out/'export';d.mkdir();write_structure(d,['C']*len(x),np.c_[x*L,np.full(len(x),10.)],np.diag([*L,20.]));sy,r,c=read_structure(d/'structure.xyz')
    prepare(out/'job',sy,r,c,a.pseudo_dir,a.ecutwfc,a.ecutrho,a.kmesh,calculation='scf',source=src,isolation='2D')
    result=run(out/'job',a.exe,a.threads);print(json.dumps(result,indent=2));return int(result['status']!='COMPLETE_CONVERGENCE_REPORTED')
if __name__=='__main__':sys.exit(main())
