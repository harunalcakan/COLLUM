import unittest
from collections import Counter
import numpy as np
import grs_builder as g

class Tests(unittest.TestCase):
    def test_geometry(self):
        x,L,s,_=g.reference(); q=g.qc(x,L)
        self.assertEqual(q['bond_count'],30)
        self.assertTrue(1.38<=q['bond_min_A']<=1.40)
        self.assertTrue(1.46<=q['bond_max_A']<=1.49)
        self.assertEqual(Counter(s),{'C1':4,'C2':8,'C3':8})
        x,L,s=g.supercell(x,L,s,2,3)
        self.assertEqual(g.ring_qc(x,L),{4:24,5:24,12:12})
        ops=g.operations(x,L,.06)
        self.assertEqual(len(ops),48)
        self.assertTrue(all(s[i]==s[j] for p in ops for i,j in enumerate(p)))
        for f,n,raw in [('B',3,120),('N',3,120),('BB',179,7140),('NN',179,7140),('BN',301,14280)]:
            models=list(g.enumerate_models(len(x),ops,f)); self.assertEqual(len(models),n); self.assertEqual(sum(d for _,d in models),raw)
    def test_smaller_cell(self):
        x,L,s,_=g.reference(); ops=g.operations(x,L,.06)
        self.assertEqual(len(list(g.enumerate_models(len(x),ops,'B'))),3)
        self.assertEqual(sum(d for _,d in g.enumerate_models(len(x),ops,'BN')),20*19)

if __name__=='__main__': unittest.main()
