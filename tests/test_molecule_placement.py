import unittest,tempfile,json
from pathlib import Path
import numpy as np
from scipy.spatial.distance import pdist
from molecule_io import molecule,place,quality,export_bundle
from structure_tools import read_structure
import grs_builder as g
class GeometryTests(unittest.TestCase):
    def test_rigid(self):
        s,r,m=molecule(Path(__file__).resolve().parents[1]/'collum/examples/5_fluorouracil.xyz');q=place(r,[5,7,14],[35,-23,80]);np.testing.assert_allclose(pdist(r),pdist(q),atol=1e-10);np.testing.assert_allclose(q.mean(0),[5,7,14]);self.assertEqual(len(s),12)
    def test_formats(self):
        fixtures={'a.xyz':'2\nH2\nH 0 0 0\nH 0 0 .74\n','a.mol2':'@<TRIPOS>MOLECULE\nH2\n2 1 0 0 0\nSMALL\nNO_CHARGES\n@<TRIPOS>ATOM\n1 H1 0 0 0 H\n2 H2 0 0 .74 H\n@<TRIPOS>BOND\n1 1 2 1\n','a.gjf':'#p hf/sto-3g\n\nH2\n\n0 1\nH 0 0 0\nH 0 0 .74\n\n','a.log':'Charge = 0 Multiplicity = 1\n Standard orientation:\n -----\n Center Atomic Atomic Coordinates\n Number Number Type X Y Z\n -----\n 1 1 0 0 0 0\n 2 1 0 0 0 .74\n -----\n','a.sdf':'H2\n  test\n\n  2  1  0  0  0  0            999 V2000\n    0.0000    0.0000    0.0000 H   0  0  0  0  0  0  0  0  0  0  0  0\n    0.0000    0.0000    0.7400 H   0  0  0  0  0  0  0  0  0  0  0  0\n  1  2  1  0  0  0  0\nM  END\n$$$$\n'}
        with tempfile.TemporaryDirectory() as d:
            for n,t in fixtures.items():
                with self.subTest(n=n):
                    p=Path(d)/n;p.write_text(t);s,r,m=molecule(p);self.assertEqual(s,['H','H']);np.testing.assert_allclose(r,[[0,0,0],[0,0,.74]]);self.assertEqual(len(m['sha256']),64)
    def test_qc(self):
        c=np.diag([10.,10.,20.]);p=np.array([[0.,0.,10.]]);self.assertTrue(quality(p,[[0,0,13]],c)['screen_pass']);self.assertFalse(quality(p,[[9.9,0,10]],c)['screen_pass']);self.assertFalse(quality(p,[[0,0,15],[9.8,0,15]],c)['screen_pass'])
    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'export';s=['C','B','N','H','H'];r=np.array([[1,1,10],[2,1,10],[3,1,10],[2,2,13],[2,2,13.74]]);c=np.diag([10.,10.,20.]);export_bundle(p,s,r,c,{'case':'test'},['xyz','cif','vasp','qe','gaussian','pdb'],0,1);sy,q,cell=read_structure(p/'structure.xyz');self.assertEqual(sy,s);np.testing.assert_allclose(q,r);np.testing.assert_allclose(cell,c);self.assertEqual(len(list(p.iterdir())),7);self.assertIn('FINITE UNRELAXED',(p/'finite_cluster.gjf').read_text());self.assertIn('GEOMETRY FRAGMENT ONLY',(p/'qe_geometry.in').read_text());self.assertEqual(json.loads((p/'metadata.json').read_text())['status'],'GEOMETRY_ONLY_UNRELAXED')
            with self.assertRaises(ValueError):export_bundle(Path(d)/'bad',s,r,c,{},['gaussian'],0,2)
if __name__=='__main__':unittest.main()
