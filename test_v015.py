import unittest
import numpy as np
from collections import Counter
from material_library import MATERIALS, reference, build_catalog, pore_indices, geometric_measure
from structure_tools import Editor
from studio_extensions import cap_edges,from_smiles
from symmetry_validation import burnside
import grs_builder as g

class MaterialsTests(unittest.TestCase):
 def test_references(self):
    expected={'Graphsene':(20,{4:4,5:4,12:2}),'Graphene':(8,{6:4}),'Biphenylene':(6,{4:1,6:1,8:1}),'Popgraphene':(12,{5:4,8:2})}
    for name,(n,rings) in expected.items():
        with self.subTest(name=name):
            ref=reference(name); x,L,s,src,qc,r,models=build_catalog(ref,name,1,1,'pristine');self.assertEqual(len(x),n);self.assertEqual(r,rings);self.assertEqual(qc['bond_count'],3*n//2);self.assertIn(MATERIALS[name]['doi'],src)
 def test_catalogs(self):
    for name in MATERIALS:
        for nx,ny in ((1,1),(2,2),(2,3)):
            ref=reference(name);x,L,s=g.supercell(*ref[:3],nx,ny);ops=g.operations(x,L,.06);n=len(x);counts=burnside(ops)
            for family,raw in [('pristine',1),('B',n),('N',n),('BB',n*(n-1)//2),('NN',n*(n-1)//2),('BN',n*(n-1))]:
                models=list(g.enumerate_models(n,ops,family));self.assertEqual(len(models),counts[family]);self.assertEqual(sum(mult for _,mult in models),raw)
 def test_pore(self):
    cell=np.diag([10,10,20]);p=np.array([[.1,5,10],[9.9,5,10],[5,5,10]])
    self.assertEqual(pore_indices(p,cell,[0,5],.2),[0,1]);self.assertRaises(ValueError,pore_indices,p,cell,[0,5],5)
 def test_measurements(self):
    self.assertAlmostEqual(geometric_measure([[1,0,0],[0,0,0],[0,1,0]]),90)
    self.assertAlmostEqual(abs(geometric_measure([[1,0,0],[0,0,0],[0,1,0],[0,1,1]])),90)
    self.assertRaises(ValueError,geometric_measure,[[0,0,0],[0,0,0],[0,1,0]])
 def test_caps(self):
    for name in MATERIALS:
        x,L,s,src=reference(name);p=np.c_[x*L,np.full(len(x),10.)];sy,coords,ids=cap_edges(['C']*len(x),p,np.diag([*L,20.]),x*L,list(range(1,len(x)+1)));self.assertEqual(len(sy),len(p)+len(ids));self.assertGreater(len(ids),0)
 def test_examples(self):
    for sm,n in [('O',3),('O=C=O',3),('c1ccccc1',12),('n1ccccc1',11)]:
        sy,p,meta=from_smiles(sm);self.assertEqual(len(sy),n);self.assertEqual(p.shape,(n,3))
