import unittest,tempfile,json,itertools
from pathlib import Path
import numpy as np
import graphsene_workflow as w
import grs_builder as g
from structure_tools import read_structure
class GraphseneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogs={m:w.catalog(2,2,m) for m in ('single','adjacent','double','N4')}
    def test_primitive(self):
        p,c,l,_=w.reference(1,1,'primitive');r,C,L,_=w.reference();self.assertEqual(len(p),10);self.assertAlmostEqual(np.linalg.det(c)*2,np.linalg.det(C),places=8)
        self.assertAlmostEqual(np.degrees(np.arccos(c[0]@c[1]/np.linalg.norm(c[0])/np.linalg.norm(c[1]))),115.12391,places=4)
        f=np.vstack((p,p+c[0]))@np.linalg.inv(C)%1;rr=r@np.linalg.inv(C)%1
        delta=f[:,None,:]-rr[None,:,:];d=np.linalg.norm((delta-np.rint(delta))@C,axis=-1);self.assertLess(d.min(1).max(),1e-8);self.assertEqual(len(set(d.argmin(1))),20)
        self.assertEqual([l.count(k)*2 for k in ('C1','C2','C3')],[L.count(k) for k in ('C1','C2','C3')])
    def test_periodic_neighbors(self):
        for rep in ('primitive','rectangular'):
            for nx,ny in ((1,1),(2,2),(2,3)):
                p,c,l,_=w.reference(nx,ny,rep);edges=w.bonds(p,c);self.assertEqual(len(edges),3*len(p));self.assertTrue(all(sum(e[0]==i for e in edges)==3 for i in range(len(p))))
    def test_catalog_counts(self):
        for mode,count,reps in [('single',80,3),('adjacent',120,5),('double',3160,124),('N4',25784,872)]:
            _,rows,a=self.catalogs[mode];self.assertEqual((a['assignments'],a['orbits']),(count,reps));self.assertEqual(sum(m for _,m in rows),count);self.assertEqual(a['burnside_fixed_sum'],a['operations']*reps)
    def test_literature(self):
        a=w.literature_audit();self.assertEqual([r['figure_S1b_model'] for r in a if not r['N4_catalog_match']],[11,12]);self.assertTrue(all(r['N_neighbors_per_vacancy']==[2,2] for r in a));ops=w.rectangular_parent(2,2)[4];self.assertEqual(len({min(g.orbit(w.config(v,n),ops)) for v,n in w.LITERATURE}),14)
    def test_metals_and_exports(self):
        parent,rows,a=self.catalogs['N4'];cfg=rows[0][0];model=w.make_model(parent,cfg,('Ti','Cu'));self.assertEqual(model[0].count('C'),74);self.assertEqual(model[0].count('N'),4);self.assertEqual(len(model[0]),80)
        with tempfile.TemporaryDirectory() as tmp:
            for i,m in enumerate((model,w.make_model(w.reference(1,1,'primitive')))):
                folder=Path(tmp)/str(i);w.export_model(folder,m);s,p,c=read_structure(folder/'structure.xyz');self.assertEqual(s,m[0]);np.testing.assert_allclose(p,m[1],atol=1e-9);np.testing.assert_allclose(c,m[2],atol=1e-9);self.assertTrue((folder/'POSCAR').exists());self.assertTrue((folder/'structure.cif').exists());self.assertIn('GEOMETRY FRAGMENT ONLY',(folder/'qe_geometry.in').read_text());self.assertEqual(json.loads((folder/'metadata.json').read_text())['status'],'GEOMETRY_ONLY_UNRELAXED')
    def test_reject(self):
        parent=self.catalogs['N4'][0]
        with self.assertRaises(ValueError):w.make_model(parent,w.config([0,0]))
        with self.assertRaises(ValueError):w.make_model(parent,w.config([-1,0]))
        with self.assertRaises(ValueError):w.make_model(parent,w.config(*w.LITERATURE[10]),('Cu','Cu'))
        with self.assertRaises(ValueError):w.catalog(3,2,'N4')
    def test_manual_pair(self):
        p=self.catalogs['N4'][0];sy,r,c,m=w.make_model(p,w.config([0,79]));self.assertEqual(len(sy),78);self.assertEqual(m['vacancy_ids_1based'],[1,80])
if __name__=='__main__':unittest.main()
