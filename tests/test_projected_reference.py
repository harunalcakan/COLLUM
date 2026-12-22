import unittest
import tempfile,json
from pathlib import Path
import numpy as np
import grs_builder as g
import graphsene_workflow as w
from metal_placement import place

class ProjectedReference(unittest.TestCase):
    def test_projection(self):
        a,L,l,src=g.reference(); b,Lb,lb,sb=g.reference('projected')
        self.assertEqual(l,lb);np.testing.assert_array_equal(L,Lb);self.assertNotEqual(src,sb)
        np.testing.assert_array_equal(a,g.reference('historical')[0])
        shifts=np.linalg.norm(g.mic((b-a)*L,L),axis=1)
        self.assertAlmostEqual(float(shifts.max()),.007842679,places=8)
        self.assertAlmostEqual(float(np.sqrt(np.mean(shifts**2))),.007014705,places=8)
        self.assertEqual(g.ring_qc(b,L),{4:4,5:4,12:2})
        self.assertEqual(g.qc(b,L)['bond_count'],30)
        p,c,_,_=w.reference(1,1,'primitive',reference_kind='projected')
        self.assertEqual(len(p),10);self.assertAlmostEqual(float(np.linalg.det(c)),10.07*6.4*20/2)
        self.assertEqual(len(w.bonds(p,c)),30)
    def test_bn(self):
        for k,tol,expected in [('historical',.005,595),('projected',.005,301),('historical',.06,301),('projected',.06,301)]:
            x,L,l,_=g.reference(k);x,L,_=g.supercell(x,L,l,2,3)
            ops=g.operations(x,L,tol); models=list(g.enumerate_models(len(x),ops,'BN'))
            self.assertEqual(len(models),expected);self.assertEqual(sum(n for _,n in models),14280)
    def test_n4_and_exports(self):
        old,r,a=w.catalog(2,2,'N4');new,s,b=w.catalog(2,2,'N4',reference_kind='projected')
        self.assertEqual(r,s);self.assertEqual(a['assignments'],25784);self.assertEqual(len(s),872)
        audit=w.literature_audit('projected');self.assertEqual([i['figure_S1b_model'] for i in audit if not i['N4_catalog_match']],[11,12])
        cfg=w.config(*w.LITERATURE[13]);m=w.make_model(new,cfg)
        self.assertEqual(m[0].count('N'),4);self.assertEqual(len(m[0]),78)
        self.assertIn('SYMMETRY_PROJECTED',m[3]['source']);self.assertNotEqual(m[3]['parent_sha256'],w.make_model(old,cfg)[3]['parent_sha256'])
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/'model';w.export_model(folder,m)
            self.assertEqual(json.loads((folder/'metadata.json').read_text())['parent_sha256'],m[3]['parent_sha256'])
    def test_contacts(self):
        p=w.reference(2,2,reference_kind='projected');cfg=w.config(*w.LITERATURE[13])
        a=place(p,cfg,('Cu','Cu'));b=place(p,cfg,('Cu','Cu'),(1.5,-1.5))
        self.assertEqual(len(a[3]['metal_contact_warnings']),5);self.assertEqual(len(b[3]['metal_contact_warnings']),0)
        np.testing.assert_array_equal(a[1][:-2],b[1][:-2]);self.assertAlmostEqual(b[3]['metal_metal_distance_A'],3.340664137,places=8)
        self.assertRaises(ValueError,place,p,cfg,('Cu','Cu'),(100,0))
if __name__=='__main__':unittest.main()
