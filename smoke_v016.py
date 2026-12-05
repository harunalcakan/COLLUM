import tkinter as tk, time, tempfile, zipfile
from pathlib import Path
from PIL import ImageGrab
from scipy.spatial.distance import pdist
import numpy as np
from studio import Studio
from studio_extensions import from_smiles
from project_tools import write_project,camera_state
from export_tools import save_outputs
from release_tools import catalog_zip
r=tk.Tk();a=Studio(r);r.geometry('1460x880')
def pump():
 for _ in range(3):r.update();time.sleep(.04)
try:
 pump();a.navigate(1);a.accept_mol(from_smiles('O'));a.accept_mol(from_smiles('c1ccccc1'));pump();assert len(a.molecules())==2
 n=len(a.editor.sy);assert len(a.active()[0])==n+15
 before=[(m[2]['filename'],p[0].copy()) for m,p in a.molecules()];cam=camera_state(a.scene.ren.GetActiveCamera());a.mol_choice.current(0);a.switch_molecule();assert a.mol[2]['filename']=='O';assert len(a.extras)==1
 a.translate_group('molecule',[.5,0,0]);np.testing.assert_allclose(a.extras[0][1][0],before[1][1]);np.testing.assert_allclose(pdist(a.pose[0]),pdist(a.mol[1]));assert cam==camera_state(a.scene.ren.GetActiveCamera())
 a.undo();assert len(a.molecules())==2;a.redo();assert len(a.molecules())==2
 a.set_area([0]);a.align();np.testing.assert_allclose(a.pose[2][:2],a.editor.p[0,:2],atol=1e-6)
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);p=tmp/'project.grs.json';write_project(p,a.project_data());coords=a.active()[1].copy();a.remove_all_molecules();assert len(a.active()[0])==n;a.load_project(p);np.testing.assert_allclose(a.active()[1],coords);assert len(a.molecules())==2
  f=tmp/'active.zip';sy,p,c=a.active();save_outputs(f,sy,p,c,{'geometry_screen':a.scene_qc},['xyz','cif','vasp','qe']);assert zipfile.is_zipfile(f)
  catalog_zip(tmp/'catalog.zip',a.base,a.models,a.material,a.catalog_family);assert zipfile.is_zipfile(tmp/'catalog.zip')
  a.z.set('30');a.apply_height();assert a.editor.cell[2,2]==30;assert len(a.molecules())==2
 a.lang='en';a.build_ui();a.camera('2');pump();x,y=r.winfo_rootx(),r.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+r.winfo_width(),y+r.winfo_height())).save('v016_workspace.png')
 print('PASS GUI: two molecules, independent translation, selection, camera, undo/redo, alignment, project round trip, active and catalog ZIP, height adjustment')
finally:a.close(force=True)
