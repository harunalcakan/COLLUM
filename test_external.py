"""Independent ASE reader / spglib checks. Skipped when optional validators are unavailable."""
import unittest, tempfile
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
import material_library as ml
import grs_builder as g
from structure_tools import write_structure
try:
 from ase.io import read
except ImportError:read=None
try:
 import spglib
except ImportError:spglib=None
class ExternalTests(unittest.TestCase):
 @unittest.skipIf(read is None,'ASE unavailable')
 def test_file_roundtrip(self):
    for name in ml.MATERIALS:
        x,L,labels,src=ml.reference(name);p=np.c_[x*L,np.full(len(x),10.)];c=np.diag([*L,20.]);sy=['C']*len(x);sy[0]='B';sy[-1]='N'
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);write_structure(d,sy,p,c)
            for path,fmt in [(d/'structure.xyz','extxyz'),(d/'structure.cif','cif'),(d/'POSCAR','vasp')]:
                a=read(str(path),format=fmt);self.assertEqual(len(a),len(sy));np.testing.assert_allclose(a.cell,c,atol=1e-8)
                for e in set(sy):
                    q=a.positions[np.array(a.get_chemical_symbols())==e];r=p[np.array(sy)==e];dist=np.linalg.norm(g.mic(q[:,None]-r[None,:],np.diag(c)),axis=-1);i,j=linear_sum_assignment(dist);self.assertLess(float(dist[i,j].max()),1e-7)
 @unittest.skipIf(spglib is None,'spglib unavailable')
 def test_spglib_operations(self):
    for name in ml.MATERIALS:
        x,L,labels,src=ml.reference(name);c=np.diag([*L,20.]);f=np.c_[x,np.full(len(x),.5)];ours={tuple(p) for p in g.operations(x,L,.06)};sym=spglib.get_symmetry((c,f,[6]*len(x)),symprec=.06);theirs=set()
        for R,t in zip(sym['rotations'],sym['translations']):
            if np.any(R[2,:2]) or np.any(R[:2,2]):continue
            q=f@R.T+t;d=np.linalg.norm(g.mic((q[:,None,:]-f[None,:,:])*np.diag(c),np.diag(c)),axis=-1);idx=d.argmin(axis=1)
            if np.max(d[np.arange(len(f)),idx])<=.06 and len(set(idx))==len(f):theirs.add(tuple(idx))
        # Our engine intentionally limits itself to rectangular-cell-compatible operations.
        self.assertTrue(ours<=theirs,(name,len(ours),len(theirs)))
