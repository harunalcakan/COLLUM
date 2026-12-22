import unittest,tempfile,zipfile,json
from pathlib import Path
import numpy as np
from export_tools import save_outputs, normalized_path, FORMATS
from studio_extensions import cap_edges
import grs_builder as g
class OutputTests(unittest.TestCase):
 def setUp(self):
    x,L,_,_=g.reference();self.r=np.c_[x*L,np.full(len(x),10)];self.c=np.diag([*L,20]);self.s=['C']*len(x);self.f=cap_edges(self.s,self.r,self.c,x*L,list(range(1,len(x)+1)))
 def save(self,path,formats,**kwargs):return save_outputs(path,self.s,self.r,self.c,{'test':True},formats,0 if 'gaussian' in formats else None,1 if 'gaussian' in formats else None,self.f if 'gaussian' in formats else None,**kwargs)
 def test_single_all_formats(self):
    with tempfile.TemporaryDirectory() as d:
        for k,(_,ext,_) in FORMATS.items():
            p,m=self.save(Path(d)/k,[k]);self.assertEqual(p.suffix,ext);self.assertTrue(p.is_file());self.assertEqual(json.loads(m.read_text())['formats'],[k]);
            if k=='gaussian':self.assertIn('FINITE UNRELAXED',p.read_text());self.assertEqual(len(json.loads(m.read_text())['finite_cluster']['symbols']),30)
 def test_zip(self):
    with tempfile.TemporaryDirectory() as d:
        p,=self.save(Path(d)/'batch.gjf',['xyz','gaussian','cif']);self.assertEqual(p.suffix,'.zip')
        with zipfile.ZipFile(p) as z:self.assertIsNone(z.testzip());self.assertEqual(set(z.namelist()),{'structure.xyz','structure.cif','finite_cluster.gjf','finite_cluster.xyz','metadata.json'})
 def test_overwrite(self):
    with tempfile.TemporaryDirectory() as d:
        p,m=self.save(Path(d)/'safe',['xyz']);p.write_text('original')
        with self.assertRaises(FileExistsError):self.save(p,['xyz'])
        self.assertEqual(p.read_text(),'original');self.save(p,['xyz'],overwrite=True);self.assertNotEqual(p.read_text(),'original')
 def test_extension_and_empty(self):
    self.assertEqual(normalized_path('sample.com',['gaussian']),Path('sample.com'));self.assertEqual(normalized_path('POSCAR',['vasp']),Path('POSCAR'))
    with self.assertRaises(ValueError):normalized_path('sample',[])
 def test_failed_export_no_files(self):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'bad.gjf'
        with self.assertRaises(ValueError):save_outputs(p,self.s,self.r,self.c,{},['gaussian'],0,2,self.f)
        self.assertFalse(p.exists());self.assertFalse(list(Path(d).iterdir()))
class ViewTests(unittest.TestCase):
 def test_periodic_table_complete(self):
    from periodic_table import ROWS
    from structure_tools import ELEMENTS
    sy=[e for row in ROWS for e in row if e];self.assertEqual(len(sy),118);self.assertEqual(set(sy),set(ELEMENTS))
 def test_axis_projection(self):
    import vtk
    from figure_tools import axis_vectors, draw_axes
    from PIL import Image
    cam=vtk.vtkCamera();cam.SetPosition(0,0,10);cam.SetFocalPoint(0,0,0);cam.SetViewUp(0,1,0)
    np.testing.assert_allclose(axis_vectors(cam),[[1,0],[0,-1],[0,0]])
    im=Image.new('RGB',(300,300),'white');draw_axes(im,cam,False);self.assertGreater(np.count_nonzero(np.array(im)!=255),0)
if __name__=='__main__':unittest.main()
