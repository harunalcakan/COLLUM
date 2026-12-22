"""Regression tests for the revised fitted-translation criterion."""
import unittest
import numpy as np
import grs_builder as g, material_library as ml
class FittedSymmetryTests(unittest.TestCase):
    def test_circle(self):
        self.assertAlmostEqual(g.translation_radius(np.array([[0.,0.],[2.,0.],[1.,0.]])),1.)
        self.assertAlmostEqual(g.translation_radius(np.array([[0.,0.],[2.,0.],[1.,np.sqrt(3)]])),2/np.sqrt(3))
    def test_reindex(self):
        x,L,_=g.supercell(*ml.reference('Graphsene')[:3],2,3);n=len(x)
        for tol,count in [(.005,595),(.02,301),(.06,301)]:
            base=set(map(tuple,g.operations(x,L,tol)))
            self.assertEqual(len(list(g.enumerate_models(n,base,'BN'))),count)
            for k in (1,6,99,119):
                order=np.arange(n);order[0],order[k]=order[k],order[0];inv=np.argsort(order)
                ops=g.operations(x[order],L,tol);self.assertEqual({tuple(order[q[inv]]) for q in ops},base)
    def test_ambiguous_tolerance(self):
        x,L,_,_=ml.reference('Graphene')
        with self.assertRaises(ValueError):g.operations(x,L,.5)
if __name__=='__main__':unittest.main()
