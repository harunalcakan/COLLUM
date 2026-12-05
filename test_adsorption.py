import unittest,tempfile,json
from pathlib import Path
import numpy as np
import adsorption as a
import grs_builder as g
class AdsorptionTests(unittest.TestCase):
    def setUp(self):
        x,L,s,_=g.reference();self.x,self.L,_=g.supercell(x,L,s,2,3);self.sy=['C']*len(self.x);self.sy[0]='B';self.sy[1]='N';self.m=a.read_xyz(Path(__file__).parent/'examples/5_fluorouracil.xyz')
    def test_site_counts(self):
        self.assertEqual(len(a.sites(self.x,self.L,self.sy,'All')),360)
        self.assertEqual(len(a.sites(self.x,self.L,self.sy,'Dopants + rings')),62)
    def test_pose_invariants(self):
        sr,r,p,s=a.generate(self.x,self.L,25,self.sy,self.m)
        self.assertEqual(s['attempted'],744);self.assertEqual(s['accepted'],744);self.assertEqual(s['attempted'],s['accepted']+sum(s['rejected'].values()))
        d=lambda x:np.linalg.norm(x[:,None]-x[None,:],axis=-1)
        for q in p[::31]:
            np.testing.assert_allclose(d(q),d(self.m[1]),atol=1e-9);self.assertAlmostEqual(q[:,2].min()-12.5,3.)
        _,rr,pp,ss=a.generate(self.x,self.L,25,self.sy,self.m);self.assertEqual(r,rr);np.testing.assert_array_equal(p,pp)
    def test_rejections(self):
        for kw,reason in [({'height':.2,'min_dist':8},'surface_clash'),({'height':20},'vacuum'),({'image_dist':13,'height':1},'vacuum')]:
            _,r,_,s=a.generate(self.x,self.L,25,self.sy,self.m,mode='Atoms',azimuths=1,tilts=(0,),**kw);self.assertEqual(len(r),0);self.assertGreater(s['rejected'][reason],0)
        # Long molecule in lateral direction overlaps its periodic image.
        m=(['C','C'],np.array([[0.,0.,0.],[20.14,0.,0.]]));_,r,_,s=a.generate(self.x,self.L,25,self.sy,m,mode='Atoms',azimuths=1,tilts=(0,));self.assertEqual(len(r),0);self.assertEqual(s['rejected']['periodic_image'],120)
    def test_export(self):
        sr,r,p,s=a.generate(self.x,self.L,25,self.sy,self.m,azimuths=1,tilts=(0,))
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)/'export';a.export(folder,sr,self.sy,self.m[0],self.L,25,r[:1],p[:1],s,{'test':True},[4,4,1]);d=folder/r[0]['id'];self.assertEqual(len(list(d.iterdir())),5);xyz=(d/'structure.xyz').read_text().splitlines();self.assertEqual(int(xyz[0]),len(self.sy)+len(self.m[0]));np.testing.assert_allclose(np.array([list(map(float,l.split()[1:])) for l in xyz[2:]]),np.vstack([sr,p[0]]),atol=1e-8);self.assertIn('REPLACE_F_PBE.UPF',(d/'qe_relax.in').read_text());self.assertEqual(json.loads((folder/'run_summary.json').read_text())['exported'],1)
if __name__=='__main__':unittest.main()
