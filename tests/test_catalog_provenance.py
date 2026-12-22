import unittest,tempfile,zipfile,json,hashlib
from pathlib import Path
import numpy as np
import material_library as ml, release_tools as rt
class CatalogProvenance(unittest.TestCase):
 def test_provenance(self):
  x,L,labels,source,qc,rings,models=ml.build_catalog(ml.reference('Graphene'),'Graphene',1,1,'BN')
  with tempfile.TemporaryDirectory() as tmp:
   path=rt.catalog_zip(Path(tmp)/'test.zip',(x,L,labels,20,source),models,'Graphene','BN',formats=('xyz',),indices=[0],symmetry_tolerance_A=.06)
   with zipfile.ZipFile(path) as z:
    d=json.loads(z.read('catalog.json')); m=json.loads(z.read('BN_00001/metadata.json'))
    expected=hashlib.sha256(np.asarray([*L,20],dtype='<f8').tobytes()+np.asarray(np.c_[x*L,np.full(len(x),10.)],dtype='<f8').tobytes()).hexdigest()
    for key,value in [('parent_geometry_sha256',expected),('symmetry_tolerance_A',.06),('parent_site_index_base',1),('software',__import__('version_info').APP_LABEL),('geometry_engine_version','1.0-rc6')]:
     self.assertEqual(d[key],value);self.assertEqual(d['models'][0][key],value);self.assertEqual(m[key],value)
