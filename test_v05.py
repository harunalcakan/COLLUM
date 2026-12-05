import unittest,json
from pathlib import Path
import numpy as np
import adsorption as a
import grs_builder as g
from vtk_viewer import ray_pick,distance,StructureScene
import vtk
class V05(unittest.TestCase):
    def test_periodic_repeat(self):
        p=np.array([[.2,1.,3.],[1.2,1.,3.]])
        rec=[{'id':'pose_00001'},{'id':'pose_00002'},{'id':'pose_00003'}]
        r,q,n=a.deduplicate(rec,[p,p+[10,0,0],p+[.1,0,0]],[10,10]);self.assertEqual(n,1);self.assertEqual(r[0]['repeat_count'],2);self.assertEqual(r[1]['id'],'pose_00002');np.testing.assert_array_equal(q[0],p)
    def test_sampling_duplicate_angles(self):
        x,L,s,_=g.reference();x,L,_=g.supercell(x,L,s,2,3);sy=['C']*len(x);sy[0]='B';sy[1]='N';m=a.read_xyz(Path(__file__).parent/'examples/5_fluorouracil.xyz')
        _,r,p,summary=a.generate(x,L,25,sy,m,azimuths=1,tilts=(0,360),remove_duplicates=True)
        self.assertEqual(len(r),62);self.assertEqual(summary['duplicates_removed'],62);self.assertEqual(summary['attempted'],summary['accepted']+summary['duplicates_removed']+sum(summary['rejected'].values()))
    def test_ray_and_distance(self):
        p=np.array([[0,0,2],[0,0,1],[3,0,0]],float);self.assertEqual(ray_pick(p,[.3]*3,np.array([0,0,5]),[0,0,-1]),0);self.assertIsNone(ray_pick(p,[.3]*3,np.array([2,0,5]),[0,0,-1]));self.assertAlmostEqual(distance(p,0,1),1)
    def test_scene(self):
        d=json.loads((Path(__file__).parent/'adsorption_demo.json').read_text());obj=StructureScene(d);obj.select(0);obj.select(1);self.assertEqual(obj.selected,[0,1]);self.assertIn('direct',obj.status.GetInput());obj.set_mode('v');self.assertFalse(obj.bonds.GetVisibility());obj.set_mode('w');self.assertTrue(obj.bonds.GetVisibility());obj.clear();self.assertFalse(obj.selected)
if __name__=='__main__':unittest.main()
