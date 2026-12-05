"""Interactive Tk/VTK regression, run with a graphical display or xvfb-run."""
import tkinter as tk,time,tempfile,json
from pathlib import Path
from unittest.mock import patch
from PIL import ImageGrab
import numpy as np
from scipy.spatial.distance import pdist
from studio import Studio
from studio_extensions import from_smiles
from viewer_tools import project_points
from project_tools import write_project
r=tk.Tk();a=Studio(r);r.geometry('1050x650')
def pump():
 for _ in range(3):r.update();time.sleep(.04)
def event(k,p):
 a.canvas.event_generate(k,x=int(p[0]),y=int(p[1]));pump()
def shot(path):
 pump();x,y=r.winfo_rootx(),r.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+r.winfo_width(),y+r.winfo_height())).save(path)
try:
 pump();assert not a.dirty();base=a.signature();a.material_choice.set('Graphene');assert a.build_pending() and 'bekliyor' in a.material_label.cget('text');a.material_choice.set(a.material);assert not a.build_pending()
 a.selected=[0];a.edit('N');assert a.dirty();a.undo();assert a.signature()==base and not a.dirty();a.redo();assert a.dirty()
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);f=tmp/'project.grs.json';bad=tmp/'bad.json';bad.write_text('{invalid')
  with patch('studio.messagebox.askyesnocancel',return_value=None):assert a.close() is False and r.winfo_exists()
  with patch('studio.messagebox.askyesnocancel',return_value=True),patch('studio.filedialog.asksaveasfilename',return_value=''):assert not a.confirm_discard()
  with patch('studio.filedialog.asksaveasfilename',return_value=str(f)):assert a.save_project()
  assert not a.dirty() and f.exists();a.selected=[1];a.edit('B');assert a.dirty()
  with patch('studio.messagebox.askyesnocancel',return_value=None),patch('studio.filedialog.askopenfilename',return_value=str(bad)):a.open_project()
  assert a.editor.sy[1]=='B';prior=a.signature()
  try:a.load_project(bad)
  except ValueError:pass
  else:raise AssertionError('bad project accepted')
  assert a.signature()==prior
  f.write_text(f.read_text()+'\n')
  with patch('studio.messagebox.askyesno',return_value=False):assert a.save_project() is False and a.dirty()
  with patch('studio.messagebox.askyesno',return_value=True):assert a.save_project() and not a.dirty()
  a.load_project(f);assert not a.dirty() and a.editor.sy[1]=='B'
  a.navigate(1);a.accept_mol(from_smiles('O'));a.accept_mol(from_smiles('c1ccccc1'));pump();labels=list(a.mol_choice['values']);assert len(labels)==2
  ids={m[2]['studio_id'] for m,_ in a.molecules()};a.mol_choice.current(0);a.switch_molecule();assert list(a.mol_choice['values'])==labels and a.mol[2]['filename']=='O';a.mol_choice.current(1);a.switch_molecule();assert list(a.mol_choice['values'])==labels
  a.duplicate_molecule();assert len({m[2]['studio_id'] for m,_ in a.molecules()})==3;assert ids < {m[2]['studio_id'] for m,_ in a.molecules()};a.remove_mol();a.coords[0].set('999');assert a.pose_pending()
  try:a.save_project()
  except ValueError:pass
  else:raise AssertionError('unapplied pose saved')
  a.sync_placement();assert not a.pose_pending();assert a.save_project();a.load_project(f);assert list(a.mol_choice['values'])==labels and {m[2]['studio_id'] for m,_ in a.molecules()}==ids
  a.navigate(0);a.camera('1');pump();n=len(a.editor.sy);p=project_points(a.scene.ren,a.scene.r,a.canvas.winfo_height())[:n];lo=p.min(0)-5;hi=p.max(0)+5
  a.pointer_mode='select';a.set_selection_mode('rect');event('<ButtonPress-1>',lo);event('<B1-Motion>',hi);event('<ButtonRelease-1>',hi);assert len([i for i in a.selected if i<n])==n
  a.select_group('surface');a.pointer_mode='pan';p=project_points(a.scene.ren,a.scene.r,a.canvas.winfo_height());old=a.editor.p.copy();
  for point in p[:n]:
   i=a.scene.pick_display(int(point[0]),a.canvas.winfo_height()-1-int(point[1]));
   if i is not None and i<n:break
  event('<ButtonPress-1>',point);assert a.middle_group=='surface';event('<B1-Motion>',point+[10,5]);event('<ButtonRelease-1>',point+[10,5]);assert np.linalg.norm(a.editor.p-old)>.01;np.testing.assert_allclose(pdist(old),pdist(a.editor.p))
  a.undo();np.testing.assert_allclose(a.editor.p,old)
  a.navigate(1);a.pointer_mode='rotate';a.camera('2');pump();w=a.canvas.winfo_width();a.toggle_panel();pump();assert a.canvas.winfo_width()>w+300;a.toggle_panel();pump();assert a.canvas.winfo_width()==w
  before=a.scroll.yview();a.left.event_generate('<Button-5>');pump();after=a.scroll.yview();assert after[0]>before[0],(before,after)
  a.lang='tr';a.dark=True;a.build_ui();a.camera('2');pump();shot('v017_workspace_small.png');r.geometry('1240x800');pump();shot('v017_workspace.png')
 print('PASS project dirty/undo, close/open cancellation, canceled save, invalid project, external change, saved roundtrip, stable molecule IDs, draft pose protection, touchpad selection and rigid movement, panel hide/show and wheel')
finally:a.close(force=True)
