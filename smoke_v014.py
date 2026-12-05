import tkinter as tk,time,tempfile
from pathlib import Path
from PIL import ImageGrab,Image
from studio import Studio
from viewer_tools import project_points
from project_tools import camera_state,write_project
from scipy.spatial.distance import pdist
import numpy as np
r=tk.Tk();a=Studio(r);r.geometry('1360x850')
def pump():
 for _ in range(3):r.update();time.sleep(.04)
def shot(path):
 pump();x,y=r.winfo_rootx(),r.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+r.winfo_width(),y+r.winfo_height())).save(path)
def points():return project_points(a.scene.ren,a.scene.r,a.canvas.winfo_height())
def event(kind,x,y):a.canvas.event_generate(kind,x=int(x),y=int(y));pump()
def region(path):
 event('<ButtonPress-3>',*path[0]);
 for p in path[1:]:event('<B3-Motion>',*p)
 event('<ButtonRelease-3>',*path[-1])
pump();a.nx.set('2');a.ny.set('2');a.generate();a.camera('1');pump();p=points();lo=p.min(0)-8;hi=p.max(0)+8
region([lo,hi]);assert len(a.selected)==80, len(a.selected)
a.edit('N');assert a.editor.sy.count('N')==80;a.undo();assert a.editor.sy.count('C')==80
p=points();a.set_selection_mode('lasso');lo=p.min(0)-8;hi=p.max(0)+8;region([lo,[hi[0],lo[1]],hi,[lo[0],hi[1]],lo]);assert len(a.selected)==80
# camera remains fixed during selected geometry movement.
cam=camera_state(a.scene.ren.GetActiveCamera());old=a.editor.p.copy();x,y=points()[20];event('<ButtonPress-2>',x,y);assert a.middle_group=='surface';event('<B2-Motion>',x+15,y+8);event('<ButtonRelease-2>',x+15,y+8);assert np.linalg.norm(a.editor.p-old)>.01;np.testing.assert_allclose(pdist(a.editor.p),pdist(old));assert camera_state(a.scene.ren.GetActiveCamera())==cam;a.undo()
a.navigate(1);a.load_mol(Path('examples/5_fluorouracil.xyz'));a.camera('2');pump();a.select_group('molecule');q=a.pose[0].copy();cam=camera_state(a.scene.ren.GetActiveCamera());p=points();n=len(a.editor.sy)
for i in range(n,len(p)):
 x,y=p[i];k=a.scene.pick_display(int(x),a.canvas.winfo_height()-1-int(y));
 if k is not None and k>=n:break
else:raise AssertionError('no molecule atom')
event('<ButtonPress-2>',x,y);assert a.middle_group=='molecule';event('<B2-Motion>',x+20,y+6);event('<ButtonRelease-2>',x+20,y+6);assert np.linalg.norm(a.pose[0]-q)>.01;np.testing.assert_allclose(pdist(a.pose[0]),pdist(q));assert camera_state(a.scene.ren.GetActiveCamera())==cam
a.grid_choice.current(4);a.choose_grid();pump();assert len(a.grid_actors)==2;assert camera_state(a.scene.ren.GetActiveCamera())==cam
for j in range(5):a.style_choice.current(j);a.choose_style();pump()
a.style_choice.current(0);a.choose_style();a.set_selection_mode('rect');a.select_group('molecule');shot('v014_workspace.png');
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'p.grs.json';write_project(f,a.project_data());a.load_project(f);assert a.grid_mode=='xyz' and a.selection_mode=='rect';a.save_figure(Path(d)/'with.png',1800);a.grid_mode='off';a.update_grid();a.save_figure(Path(d)/'without.png',1800);assert np.array_equal(np.asarray(Image.open(Path(d)/'with.png')),np.asarray(Image.open(Path(d)/'without.png')))
a.close(force=True);print('PASS actual rectangle/lasso gestures, bulk edit/undo, surface and molecule middle drag, camera, five styles, grid and project roundtrip, clean publication render')
