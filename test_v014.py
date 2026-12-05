import unittest
import numpy as np
from viewer_tools import area_indices,grid_geometry
from vtk_viewer import StructureScene
class ViewerTests(unittest.TestCase):
 def test_rect(self):
    self.assertEqual(area_indices([[0,0],[2,2],[3,3],[2,2]],[(3,3),(1,1)],'rect'),[1,2,3])
 def test_lasso(self):
    self.assertEqual(area_indices([[1,1],[4,4],[0,0],[3,1]],[(0,0),(4,0),(0,4)],'lasso'),[0,2,3])
 def test_grid(self):
    for mode in ('xy','xz','yz','xyz'):
      seg,tick,step=grid_geometry(np.diag([10,12,100]),mode);self.assertTrue(seg);self.assertGreater(step,0)
      for p,q in seg:self.assertEqual(np.count_nonzero(p!=q),1);self.assertTrue(np.all(p>=0) and np.all(q<=np.array([10,12,100])))
    self.assertFalse(grid_geometry(np.diag([10,12,20]),'off')[0])
 def test_area_styles(self):
    a=StructureScene(dict(symbols=['C']*4,positions=[[0,0,0],[1,0,0],[1,1,0],[0,1,0]],segments=[[[0,0,0],[1,0,0]]]))
    a.select_area([0,1,2,3]);self.assertEqual(len(a.markers),1)
    for mode in ('b','w','v','l','p'):
      a.set_mode(mode);self.assertEqual(a.bonds.GetVisibility(),mode not in ('v','p'));self.assertEqual(a.selected,[0,1,2,3])
    a.clear();self.assertFalse(a.markers)
