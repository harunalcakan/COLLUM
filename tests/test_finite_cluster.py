import unittest,tempfile,json
from pathlib import Path
import numpy as np
from scipy.spatial.distance import pdist
import grs_builder as g
from molecule_io import molecule,export_bundle
from studio_extensions import cap_edges,resize_height,from_smiles,pubchem,BOHR_A
class Extensions(unittest.TestCase):
 def slab(self,n=2,m=2):
    x,L,l,_=g.reference();x,L,l=g.supercell(x,L,l,n,m);p=np.c_[x*L,np.full(len(x),10)];return p,np.diag([*L,20]),list(range(1,len(x)+1))
 def test_caps(self):
    for n,m,k in [(1,1,10),(2,2,20),(2,3,22)]:
        p,c,ids=self.slab(n,m);s,r,o=cap_edges(['C']*len(p),p,c,p[:,:2],ids);self.assertEqual(len(o),k);np.testing.assert_allclose(r[:len(p)],p);np.testing.assert_allclose(np.linalg.norm(r[len(p):]-p[np.array(o)-1],axis=1),1.09)
        # Independent non-periodic carbon coordination check: all C reach 3 neighbors.
        d=np.linalg.norm(p[:,None]-p[None,:],axis=-1);counts=((d>.5)&(d<1.85)).sum(axis=1);np.testing.assert_array_equal(counts+np.bincount(np.array(o)-1,minlength=len(p)),3)
 def test_edge_dopant_reject(self):
    p,c,ids=self.slab();_,_,o=cap_edges(['C']*len(p),p,c,p[:,:2],ids);s=['C']*len(p);s[o[0]-1]='N'
    with self.assertRaises(ValueError):cap_edges(s,p,c,p[:,:2],ids)
 def test_height(self):
    p,c,ids=self.slab();q=np.array([[1,2,14.]]);r,new,dz=resize_height(p,c,40,q);self.assertEqual(new[2,2],40);self.assertEqual(dz,10);np.testing.assert_allclose(pdist(p),pdist(r));self.assertEqual(r[0,2],20)
 def test_fchk(self):
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'h.fchk';f.write_text('title\nmethod\nNumber of atoms I 2\nCharge I 0\nMultiplicity I 1\nAtomic numbers I N= 2\n 1 1\nCurrent cartesian coordinates R N= 6\n 0 0 0 0 0 1.4\n');s,p,m=molecule(f);self.assertEqual(s,['H','H']);self.assertAlmostEqual(p[1,2],1.4*BOHR_A);self.assertEqual(m['charge_from_source'],0)
 def test_smiles(self):
    s,r,m=from_smiles('CCO');self.assertEqual(s.count('H'),6);np.testing.assert_allclose(r,from_smiles('CCO')[1]);self.assertEqual(m['seed'],20261202)
 def test_pubchem_mock(self):
    from rdkit import Chem
    from rdkit.Chem import AllChem
    m=Chem.AddHs(Chem.MolFromSmiles('CCO'));AllChem.EmbedMolecule(m,randomSeed=1);raw=(Chem.MolToMolBlock(m)+'\n$$$$\n').encode();s,r,meta=pubchem('702',lambda url:raw);self.assertEqual(meta['cid'],702);self.assertEqual(len(s),9)
 def test_finite_export(self):
    p,c,ids=self.slab(1,1);s=['C']*len(p);finite=cap_edges(s,p,c,p[:,:2],ids)
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'out';export_bundle(out,s,p,c,{},['xyz','gaussian'],0,1,finite_cluster=finite);self.assertEqual(int((out/'structure.xyz').read_text().splitlines()[0]),20);self.assertEqual(int((out/'finite_cluster.xyz').read_text().splitlines()[0]),30);self.assertEqual(len(json.loads((out/'metadata.json').read_text())['finite_cluster']['symbols']),30)
if __name__=='__main__':unittest.main()
