import unittest,tempfile
from pathlib import Path
import numpy as np
import vtk
from project_tools import *
from structure_tools import Editor
from scipy.spatial.distance import pdist
from vtk_viewer import StructureScene
class ProjectTests(unittest.TestCase):
 def test_screen_translation(self):
    c=vtk.vtkCamera();c.SetPosition(0,0,10);c.SetFocalPoint(0,0,0);c.SetViewUp(0,1,0);c.ParallelProjectionOn();c.SetParallelScale(5)
    np.testing.assert_allclose(screen_delta(c,20,40,200),[1,-2,0]);c.Azimuth(30);v=screen_delta(c,20,40,200);self.assertAlmostEqual(np.dot(v,c.GetDirectionOfProjection()),0)
 def test_bound(self):
    np.testing.assert_allclose(bounded_delta([[1,1,3],[2,2,5]],np.diag([10,10,20]),[2,3,-9]),[2,3,-3]);self.assertAlmostEqual(bounded_delta([[1,1,3],[2,2,5]],np.diag([10,10,20]),[0,0,30])[2],14.999999)
 def test_snapshot(self):
    e=Editor(['C','N'],[[1,2,5],[2,2,5]],np.diag([10,10,20]),'ref');e.change(0,'B');m=(['O','H','H'],np.array([[0,0,0],[1,0,0],[0,1,0]]),{'filename':'test'});vals=[2,2,10,15,30,45];q=place(m[1],vals[:3],vals[3:]);pose=(q,quality(e.p,q,e.cell),vals)
    with tempfile.TemporaryDirectory() as d:
        f=Path(d)/'a.grs.json';write_project(f,{'state':snapshot(e,m,pose)});a,b,c=decode_snapshot(read_project(f)['state'],2);self.assertEqual(a.sy,['B','N']);np.testing.assert_allclose(c[0],q);np.testing.assert_allclose(pdist(c[0]),pdist(m[1]));self.assertEqual(b[2],m[2]);self.assertEqual(a.log,e.log)
 def test_bad_ids(self):
    ed=Editor(['C'],[[0,0,1]],np.diag([10,10,20]),'ref');s=snapshot(ed,None,None);s['ids']=[2]
    with self.assertRaises(ValueError):decode_snapshot(s,1)
 def test_independent_actors(self):
    a=StructureScene(dict(symbols=['C','C','C','H'],positions=[[0,0,0],[1.4,0,0],[0,0,3],[1,0,3]],segments=[[[0,0,0],[1.4,0,0]],[[0,0,3],[1,0,3]]],surface_count=2,surface_segment_count=1));a.preview_translation('molecule',[1,2,3]);self.assertTrue(all(tuple(x.GetPosition())==(0.,0.,0.) for x in a.group_actors['surface']));self.assertTrue(all(tuple(x.GetPosition())==(1.,2.,3.) for x in a.group_actors['molecule']));a.set_mode('v');self.assertTrue(all(not x.GetVisibility() for x in a.bond_actors))
if __name__=='__main__':unittest.main()
