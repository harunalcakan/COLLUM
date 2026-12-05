import tkinter as tk,time
from pathlib import Path
from PIL import ImageGrab
from studio import Studio
from periodic_table import open_table
from unittest.mock import patch
import numpy as np
r=tk.Tk();a=Studio(r)
def pump():
 for _ in range(4):r.update();time.sleep(.05)
def shot(path,window=r):
 pump();x,y=window.winfo_rootx(),window.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+window.winfo_width(),y+window.winfo_height())).save(path)
def camera():
 c=a.scene.ren.GetActiveCamera();return np.r_[c.GetPosition(),c.GetFocalPoint(),c.GetViewUp(),c.GetParallelScale()]
pump();a.nx.set('2');a.ny.set('2');a.generate();a.scene.ren.GetActiveCamera().Azimuth(37);a.scene.ren.GetActiveCamera().Elevation(14);a.zoom(1.27);pump();before=camera();a.selected=[6];w,buttons,choice=open_table(a,6);pump();assert len(buttons)==118;buttons['N'].invoke();assert choice.get()=='N';shot('v012_periodic_table.png',w)
# invoke Apply through actual button
for widget in w.winfo_children()[0].winfo_children()[-1].winfo_children():
 if isinstance(widget,tk.ttk.Button) and widget.cget('text')=='Uygula':widget.invoke();break
pump();assert a.editor.sy[6]=='N';np.testing.assert_allclose(camera(),before,atol=1e-9);a.undo();assert a.editor.sy[6]=='C';np.testing.assert_allclose(camera(),before,atol=1e-9)
a.selected=[6];a.edit(None);assert len(a.editor.sy)==79;np.testing.assert_allclose(camera(),before,atol=1e-9);a.undo();assert len(a.editor.sy)==80
# Camera orientation is retained when navigating or switching theme.
a.navigate(2);a.switch_lang();a.switch_theme();pump();np.testing.assert_allclose(camera(),before,atol=1e-9);a.camera('1');a.ghosts.set(False);a.refresh();a.label_var.set('key');a.apply_label_mode();a.select_formats(False);a.output['gaussian'].set(True);a.update_export_hint();shot('v012_export_en.png')
a.navigate(1);a.load_mol(Path('examples/5_fluorouracil.xyz'));a.camera('2');a.selected=[6];q=a.pose[0].copy();a.edit('B');np.testing.assert_allclose(a.pose[0],q);a.undo();np.testing.assert_allclose(a.pose[0],q);a.ghosts.set(False);a.refresh();shot('v012_workspace.png');a.close(force=True);print('PASS 118-element picker, actual Apply, edit/delete/undo camera preservation, tab/theme camera preservation, placement retention')
