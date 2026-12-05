import tkinter as tk,time,tempfile
from types import SimpleNamespace
from pathlib import Path
from PIL import ImageGrab
from studio import Studio
from project_tools import camera_state, write_project
from scipy.spatial.distance import pdist
import numpy as np
r=tk.Tk();a=Studio(r)
def pump():
 for _ in range(4):r.update();time.sleep(.04)
def shot(path):
 pump();x,y=r.winfo_rootx(),r.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+r.winfo_width(),y+r.winfo_height())).save(path)
def cam():
 c=a.scene.ren.GetActiveCamera();return np.r_[c.GetPosition(),c.GetFocalPoint(),c.GetViewUp(),c.GetParallelScale()]
def drag(group):
 a.move_mode=group;a.move_choice.current(('view','molecule','surface').index(group));pump();i=len(a.editor.sy) if group=='molecule' else 0
 # Find visible atom with correct group using actual display coordinates.
 n=len(a.editor.sy);candidates=range(n,len(a.scene.r)) if group=='molecule' else range(n)
 for j in candidates:
    a.scene.ren.SetWorldPoint(*a.scene.r[j],1);a.scene.ren.WorldToDisplay();x,y,_=a.scene.ren.GetDisplayPoint();x=int(round(x));y=int(round(a.canvas.winfo_height()-1-y));k=a.scene.pick_display(x,a.canvas.winfo_height()-1-y)
    if k is not None and (k>=n)==(group=='molecule') and 0<x<a.canvas.winfo_width()-35 and 0<y<a.canvas.winfo_height()-35:break
 else:raise AssertionError('no visible atom')
 a.canvas.event_generate('<ButtonPress-1>',x=x,y=y);pump();assert a.drag_group==group
 a.canvas.event_generate('<B1-Motion>',x=x+24,y=y+12,state=256);pump();assert np.linalg.norm(a.drag_delta)>0
 a.canvas.event_generate('<ButtonRelease-1>',x=x+24,y=y+12);pump();assert a.drag_group is None
pump();a.nx.set('2');a.ny.set('2');a.generate();a.navigate(1);a.load_mol(Path('examples/5_fluorouracil.xyz'));a.camera('2');a.scene.ren.GetActiveCamera().Azimuth(30);a.scene.ren.GetActiveCamera().Elevation(17);a.zoom(1.1);pump();before=cam();q=a.pose[0].copy();s=a.editor.p.copy();a.coords[0].set(str(float(a.coords[0].get())+.7));a.apply_pose();np.testing.assert_allclose(cam(),before);np.testing.assert_allclose(pdist(a.pose[0]),pdist(q));q=a.pose[0].copy()
drag('molecule');assert np.linalg.norm(a.pose[0]-q)>.01;np.testing.assert_allclose(pdist(a.pose[0]),pdist(q));np.testing.assert_allclose(a.editor.p,s);np.testing.assert_allclose(cam(),before);q2=a.pose[0].copy();a.undo();np.testing.assert_allclose(a.pose[0],q);a.redo();np.testing.assert_allclose(a.pose[0],q2)
drag('surface');assert np.linalg.norm(a.editor.p-s)>.01;np.testing.assert_allclose(pdist(a.editor.p),pdist(s));np.testing.assert_allclose(a.pose[0],q2);np.testing.assert_allclose(cam(),before);a.undo();np.testing.assert_allclose(a.editor.p,s);a.redo();s2=a.editor.p.copy()
with tempfile.TemporaryDirectory() as d:
 path=Path(d)/'saved.grs.json';write_project(path,a.project_data());a.generate();assert a.pose is None;a.load_project(path);np.testing.assert_allclose(a.editor.p,s2);np.testing.assert_allclose(a.pose[0],q2);np.testing.assert_allclose(cam(),before)
a.reset_placement();np.testing.assert_allclose(cam(),before);a.undo();np.testing.assert_allclose(a.pose[0],q2);a.move_mode='molecule';a.move_choice.current(1);shot('v013_workspace.png');a.navigate(2);a.preview_caps();pump();a.close(force=True);print('PASS actual mouse group drag, geometry and camera preservation, coordinate update, undo/redo, project roundtrip, reset placement and finite cluster preview')
