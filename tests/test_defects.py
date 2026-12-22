import unittest,copy,json,tempfile
from pathlib import Path
import numpy as np
from structure_tools import Editor
from project_tools import snapshot,decode_snapshot
from export_tools import save_outputs
import material_library as ml
import grs_builder as g
import defect_tools as d


def surface(name='Graphsene',nx=3,ny=3):
    x,L,s,src=ml.reference(name);x,L,s=g.supercell(x,L,s,nx,ny)
    return Editor(['C']*len(x),np.c_[x*L,np.full(len(x),10.)],np.diag([*L,20]),src)

class Defects(unittest.TestCase):
    def test_all_modes_all_materials(self):
        for name in ml.MATERIALS:
            ed=surface(name,4,4);L=np.diag(ed.cell)[:2]
            for mode,kw in [('single',dict(anchor=0)),('adjacent_pair',dict(anchor=0)),('random_vacancies',dict(percent=5,seed=17)),('single_pore',dict(center=ed.p[0,:2],radius=1.7)),('grid_pores',dict(grid=(2,2),radius=1.8)),('random_pores',dict(count=3,radius=1.8,seed=42))]:
                with self.subTest(name=name,mode=mode):
                    i,r=d.plan(ed,mode,connected=False,**kw);a=copy.deepcopy(ed);d.apply_plan(a,i,r)
                    self.assertEqual(len(a.sy),len(ed.sy)-len(i));self.assertEqual(a.ids,[x for j,x in enumerate(ed.ids) if j not in i]);np.testing.assert_array_equal(a.p,np.delete(ed.p,i,axis=0));np.testing.assert_array_equal(a.cell,ed.cell);self.assertEqual(r['after'],d.descriptors(a.p,a.cell));self.assertEqual(a.log[-1],r)
                    if 'centers_A' in r['parameters']:
                        pp=r['parameters'];mask=np.zeros(len(ed.sy),bool)
                        # Independent explicit 9-image construction.
                        for c in pp['centers_A']:
                            for dx in [-1,0,1]:
                                for dy in [-1,0,1]:mask|=np.linalg.norm(ed.p[:,:2]-(np.asarray(c)+[dx*L[0],dy*L[1]]),axis=1)<=pp['radius_A']+1e-10
                        self.assertEqual(i,np.flatnonzero(mask).tolist());self.assertEqual(len(i),sum(pp['atoms_removed_per_circle']))
    def test_seed_and_order(self):
        a=surface();i,r=d.plan(a,'random_vacancies',percent=5,seed=42,connected=False);j,s=d.plan(a,'random_vacancies',percent=5,seed=42,connected=False);self.assertEqual(r,s);self.assertEqual(i,j)
        b=copy.deepcopy(a);b.ids=b.ids[::-1];b.sy=b.sy[::-1];b.p=b.p[::-1];_,q=d.plan(b,'random_vacancies',percent=5,seed=42,connected=False);self.assertEqual(set(q['removed_original_ids']),set(r['removed_original_ids']))
        for mode in ['random_pores']:
            _,r=d.plan(a,mode,count=3,radius=1.5,seed=42,connected=False);_,s=d.plan(a,mode,count=3,radius=1.5,seed=42,connected=False);self.assertEqual(r,s)
    def test_periodic_translation(self):
        a=surface();L=np.diag(a.cell)[:2];i,r=d.plan(a,'single_pore',center=[0,0],radius=1.8);j,s=d.plan(a,'single_pore',center=L,radius=1.8);self.assertEqual(i,j);self.assertEqual(r,s)
    def test_invalid_inputs(self):
        a=surface();cases=[('single',dict(anchor=None)),('random_vacancies',dict(percent=0)),('random_vacancies',dict(percent=100)),('random_pores',dict(count=0)),('random_pores',dict(count=4,radius=9)),('grid_pores',dict(grid=(4,4),radius=4)),('single_pore',dict(center=[0,0],radius=float('nan'))),('random_vacancies',dict(seed=-1))]
        for m,k in cases:
            with self.subTest(m=m,k=k),self.assertRaises(ValueError):d.plan(a,m,**k)
        self.assertFalse(a.log)
    def test_stale_and_connection_guard(self):
        a=surface('Graphene',4,4);i,r=d.plan(a,'random_vacancies',percent=5,seed=42,connected=False);a.p[0,0]+=.001
        with self.assertRaises(ValueError):d.apply_plan(a,i,r)
        for seed in range(50):
            i,r=d.plan(a,'random_vacancies',percent=60,seed=seed)
            if not r['screen_pass']:break
        self.assertFalse(r['screen_pass']);before=d.fingerprint(a)
        with self.assertRaises(ValueError):d.apply_plan(a,i,r)
        self.assertEqual(before,d.fingerprint(a))
    def test_roundtrip_and_export(self):
        a=surface();i,r=d.plan(a,'random_pores',count=2,radius=1.6,seed=11,connected=False);d.apply_plan(a,i,r);b,_,_=decode_snapshot(json.loads(json.dumps(snapshot(a,None,None))),180);self.assertEqual(a.log,b.log);np.testing.assert_array_equal(a.p,b.p)
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'model.zip';save_outputs(out,a.sy,a.p,a.cell,{'defect_history':a.log},['xyz','cif']);import zipfile
            with zipfile.ZipFile(out) as z:self.assertEqual(json.loads(z.read('metadata.json'))['defect_history'],a.log)
    def test_dopant_deletion_record(self):
        a=surface();a.sy[0]='B';i,r=d.plan(a,'single',anchor=0);self.assertEqual(r['removed_elements'],{'B':1});d.apply_plan(a,i,r);self.assertNotIn('B',a.sy)

if __name__=='__main__':unittest.main()
