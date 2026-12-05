import unittest,tempfile,json,os
from pathlib import Path
import numpy as np
import grs_builder as g
from structure_tools import Editor,read_structure
from qe_workflow import prepare,run,summarize
from vtk_viewer import StructureScene
# These fixtures are intentionally fake, only for file/runner plumbing tests.
FIXTURE="<UPF version=\"2.0.1\"><PP_HEADER element=\"C\" functional=\"PBE\"/></UPF>"
OUT='convergence has been achieved\n!    total energy = -100.123 Ry\nTotal force = 0.00012\nbfgs converged in 10 scf cycles\nJOB DONE.\n'
class TestV06(unittest.TestCase):
    def setUp(self):
        x,L,_,src=g.reference();self.p=np.c_[x*L,np.full(len(x),10.)];self.c=np.diag([*L,20]);self.sy=['C']*len(x);self.src=src
    def test_edit_undo_export(self):
        e=Editor(self.sy,self.p,self.c,self.src);e.change(0,'P');e.change(1,None);self.assertEqual(len(e.sy),19);self.assertEqual(e.sy[0],'P');self.assertEqual(e.ids[1],3);e.undo();self.assertEqual(len(e.sy),20);self.assertEqual(e.sy[0],'P');e.undo();self.assertEqual(e.sy,self.sy);np.testing.assert_array_equal(e.p,self.p)
        e.change(0,'B');
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/'export';e.export(dest);s,p,c=read_structure(dest/'structure.xyz');self.assertEqual(s,e.sy);np.testing.assert_allclose(p,e.p,atol=1e-9);np.testing.assert_allclose(c,self.c);self.assertTrue((dest/'POSCAR').is_file());self.assertTrue((dest/'structure.cif').is_file())
    def test_prepare_and_guard(self):
        with tempfile.TemporaryDirectory() as t:
            t=Path(t);pp=t/'pp';pp.mkdir();(pp/'C.UPF').write_text(FIXTURE);d=t/'job';r=prepare(d,self.sy,self.p,self.c,pp,60,480,(8,12),'vc-relax');self.assertEqual(r['status'],'PREPARED_NOT_RUN');s=(d/'qe.in').read_text();self.assertIn("cell_dofree='2Dxy'",s);self.assertIn("assume_isolated='2D'",s);self.assertNotIn('REPLACE_',s);(pp/'C2.UPF').write_text(FIXTURE)
            with self.assertRaises(ValueError):prepare(t/'bad',self.sy,self.p,self.c,pp,60,480,(8,12))
    def test_parser(self):
        self.assertEqual(summarize(OUT,'relax',0)['status'],'COMPLETE_CONVERGENCE_REPORTED');self.assertEqual(summarize(OUT.replace('bfgs converged in','End of BFGS Geometry Optimization'),'relax',0)['status'],'FAILED_OR_UNCONFIRMED');self.assertEqual(summarize(OUT,'relax',1)['status'],'FAILED_OR_UNCONFIRMED');self.assertEqual(summarize('! total energy = -1.2 Ry\nJOB DONE.','scf',0)['status'],'FAILED_OR_UNCONFIRMED')
    @unittest.skipIf(os.name=='nt','POSIX mock executable')
    def test_mock_runner(self):
        with tempfile.TemporaryDirectory() as t:
            t=Path(t);pp=t/'pp';pp.mkdir();(pp/'C.UPF').write_text(FIXTURE);d=t/'job';prepare(d,self.sy,self.p,self.c,pp,60,480,(8,12));exe=t/'mock_pw';exe.write_text('#!/bin/sh\nprintf \'%s\\n\' '+repr(OUT)+'\n');exe.chmod(0o755);r=run(d,str(exe));self.assertEqual(r['status'],'COMPLETE_CONVERGENCE_REPORTED');self.assertTrue((d/'result.json').exists());self.assertEqual(json.loads((d/'execution.json').read_text())['returncode'],0)
            with self.assertRaises(FileExistsError):run(d,str(exe))
    def test_viewer_controls(self):
        data=json.loads((Path(__file__).parent/'viewer_demo.json').read_text());data['ghosts']=[([1.,2.,3.],'C')];v=StructureScene(data);v.toggle_theme();self.assertTrue(v.light);v.resize(1.15);self.assertAlmostEqual(v.scale,1.15);v.toggle_ghosts();self.assertFalse(v.ghost_actors[0].GetVisibility())
if __name__=='__main__':unittest.main()
