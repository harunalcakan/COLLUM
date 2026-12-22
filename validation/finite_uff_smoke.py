"""Interoperability only: RDKit bond inference and UFF on exported finite C32H16.
No periodic calculation or DFT; UFF is not a validated carbon-allotrope energy model.
"""
import argparse,hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'collum'))
import numpy as np
from rdkit import Chem,rdBase
from rdkit.Chem import rdDetermineBonds,AllChem,rdMolDescriptors
import material_library as ml,grs_builder as g
from studio_extensions import cap_edges
from molecule_io import export_bundle

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    x,L,labels,src=ml.reference('Graphene');x,L,_=g.supercell(x,L,labels,2,2);n=len(x);p=np.c_[x*L,np.full(n,10.)];c=np.diag([*L,20.]);sy=['C']*n
    fs,fp,ids=cap_edges(sy,p,c,x*L,list(range(1,n+1)));d=out/'export';export_bundle(d,sy,p,c,{'source':src},['gaussian'],charge=0,mult=1,finite_cluster=(fs,fp,ids))
    file=d/'finite_cluster.xyz';mol=Chem.MolFromXYZFile(str(file));assert mol is not None and mol.GetNumAtoms()==len(fs)
    readback=np.array(mol.GetConformer().GetPositions());readerr=float(np.max(np.linalg.norm(readback-fp,axis=1)));assert readerr<1e-8
    rdDetermineBonds.DetermineBonds(mol,charge=0);assert len(Chem.GetMolFrags(mol))==1 and AllChem.UFFHasAllMoleculeParams(mol)
    Chem.MolToMolFile(mol,str(out/'initial.mol'));ff=AllChem.UFFGetMoleculeForceField(mol)
    e0=ff.CalcEnergy();grad0=float(np.linalg.norm(np.array(ff.CalcGrad()).reshape(-1,3),axis=1).max());status=ff.Minimize(maxIts=1000,forceTol=1e-4,energyTol=1e-6);e1=ff.CalcEnergy();grad1=float(np.linalg.norm(np.array(ff.CalcGrad()).reshape(-1,3),axis=1).max());Chem.MolToMolFile(mol,str(out/'optimized.mol'));Chem.MolToXYZFile(mol,str(out/'optimized.xyz'))
    report=dict(rdkit=rdBase.rdkitVersion,formula=rdMolDescriptors.CalcMolFormula(mol),atom_count=mol.GetNumAtoms(),bond_count=mol.GetNumBonds(),fragments=len(Chem.GetMolFrags(mol)),initial_readback_max_A=readerr,initial_energy_kcal_mol=e0,final_energy_kcal_mol=e1,initial_max_gradient_kcal_mol_A=grad0,final_max_gradient_kcal_mol_A=grad1,minimizer_returncode=status,xyz_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),scope='Finite unrelaxed H-capped graphene-derived fragment. RDKit-inferred bonds and UFF minimization; not DFT, not periodic relaxation, not allotrope stability.')
    (out/'summary.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));assert status==0 and e1<e0
if __name__=='__main__':main()
