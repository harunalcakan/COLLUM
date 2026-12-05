import tkinter as tk,time,tempfile
from pathlib import Path
from PIL import ImageGrab
from studio import Studio
from material_library import MATERIALS,pore_indices
from project_tools import write_project,camera_state
from viewer_tools import project_points
from export_tools import save_outputs
from studio_extensions import from_smiles
import numpy as np, zipfile
r=tk.Tk();a=Studio(r);r.geometry('1360x850')
def pump():
 for _ in range(3):r.update();time.sleep(.04)
try:
 pump()
 with tempfile.TemporaryDirectory() as d:
  d=Path(d)
  for name in MATERIALS:
   a.material_choice.set(name);a.nx.set('2');a.ny.set('2');a.family.set('BN');a.generate();pump();assert a.editor.sy.count('B')==1 and a.editor.sy.count('N')==1
   assert a.material==name and name in a.details.get()
   a.navigate(1);a.accept_mol(from_smiles('O'));pump();assert a.pose is not None
   sy,p,c=a.active();f=d/(name+'.zip');save_outputs(f,sy,p,c,{'material':name},['xyz','cif','vasp','qe']);assert zipfile.is_zipfile(f)
   project=d/(name+'.grs.json');write_project(project,a.project_data());before=a.editor.p.copy();a.load_project(project);assert a.material==name;np.testing.assert_allclose(a.editor.p,before);assert a.pose is not None
   a.navigate(0);pump()
  a.material_choice.set('Biphenylene');a.family.set('pristine');a.nx.set('4');a.ny.set('3');a.generate();a.camera('1');pump()
  # Verify the real Shift-click picker can collect four ordered points.
  p=project_points(a.scene.ren,a.scene.r,a.canvas.winfo_height());ids=[]
  for i,(x,y) in enumerate(p):
   if a.scene.pick_display(int(x),a.canvas.winfo_height()-1-int(y))==i:ids.append(i)
   if len(ids)==4:break
  a.clear_selection()
  for i in ids:
   x,y=p[i];a.canvas.event_generate('<ButtonPress-1>',x=int(x),y=int(y),state=1);a.canvas.event_generate('<ButtonRelease-1>',x=int(x),y=int(y),state=1);pump()
  assert len(a.selected)==4 and 'Dihedral' in a.measure.get(),a.measure.get()
  a.clear_selection();p=a.editor.p.copy();ids=pore_indices(p,a.editor.cell,np.diag(a.editor.cell)[:2]/2,2.0);assert ids;a.set_area(ids);a.edit(None);assert len(a.editor.p)==len(p)-len(ids);a.undo();np.testing.assert_allclose(a.editor.p,p)
  a.lang='en';a.build_ui();pump();a.camera('1');pump();x,y=r.winfo_rootx(),r.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+r.winfo_width(),y+r.winfo_height())).save('v015_workspace.png')
 print('PASS four material catalogs, water placement, ZIP export, project round trip, actual Shift-click angle/torsion selection, pore and undo, GUI screenshot')
finally:a.close(force=True)
