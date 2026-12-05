import unittest,tempfile,zipfile,json
from pathlib import Path
import numpy as np
from scipy.spatial.distance import pdist
import release_tools as rt
import material_library as ml
import grs_builder as g
from studio_extensions import from_smiles
from molecule_io import place,quality

class ReleaseTests(unittest.TestCase):
 def test_alignment(self):
    c=np.diag([10.,10.,20.]);np.testing.assert_allclose(rt.alignment_center([[9.4,5,10],[.8,5,10]],c,'bond'),[.1,5,10]);self.assertRaises(ValueError,rt.alignment_center,[[1,1,10],[5,5,10]],c,'bond')
    p=np.array([[np.cos(t)*1.4,np.sin(t)*1.4,10] for t in np.arange(6)*np.pi/3]);p[:,:2]=(p[:,:2]+[.5,5])%10;np.testing.assert_allclose(rt.alignment_center(p,c,'ring'),[.5,5,10],atol=1e-8)
 def test_multi_quality(self):
    c=np.diag([20.,20.,20.]);surface=np.array([[0,0,10],[1.4,0,10]]);a=np.array([[5,5,13]]);b=a+[3,0,0]
    self.assertTrue(rt.scene_quality(surface,c,[a,b])['screen_pass']);self.assertFalse(rt.scene_quality(surface,c,[a,a+[19.9,0,0]])['screen_pass']);self.assertFalse(rt.scene_quality([[0,0,10],[0,0,10]],c,[])['screen_pass'])
 def test_record(self):
    m=from_smiles('O');c=np.diag([20.,20.,20.]);p=np.array([[5,5,10]]);v=[5,5,14,30,60,90];q=place(m[1],v[:3],v[3:]);mm,pp=rt.decode_record(rt.molecule_record(m,(q,quality(p,q,c),v)),p,c);np.testing.assert_allclose(q,pp[0]);np.testing.assert_allclose(pdist(mm[1]),pdist(pp[0]));self.assertEqual(mm[2],m[2])
 def test_zip(self):
    x,L,labels,src,qc,rings,models=ml.build_catalog(ml.reference('Graphene'),'Graphene',1,1,'BN')
    with tempfile.TemporaryDirectory() as tmp:
      p=Path(tmp)/'models.zip';rt.catalog_zip(p,(x,L,labels,20,src),models,'Graphene','BN');self.assertRaises(FileExistsError,rt.catalog_zip,p,(x,L,labels,20,src),models,'Graphene','BN')
      with zipfile.ZipFile(p) as z:
        d=json.loads(z.read('catalog.json'));self.assertEqual(d['count'],len(models));self.assertEqual(z.testzip(),None)
        for m in d['models']:
          meta=json.loads(z.read(m['id']+'/metadata.json'));self.assertEqual(meta['symbols'].count('B'),1);self.assertEqual(meta['symbols'].count('N'),1);self.assertEqual(meta['scope'],'UNEDITED_CATALOG')
 def test_symmetry_distance(self):
    for name in ml.MATERIALS:
        x,L,s,src=ml.reference(name);ops=g.operations(x,L,.06);self.assertLessEqual(rt.independent_permutation_check(x,L,ops),.12)
