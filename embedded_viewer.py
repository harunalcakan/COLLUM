"""Embedded VTK-rendered viewport in Tk. Rendering stays on the GUI thread."""
import tkinter as tk
from tkinter import ttk,filedialog
import numpy as np
from PIL import Image,ImageTk
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from vtk_viewer import StructureScene,capture
from ux import tr

class EmbeddedViewer(ttk.Frame):
    def __init__(self,parent):
        super().__init__(parent,style='Card.TFrame');self.scene=None;self.pending=None;self.last=None;self.photo=None
        self.win=vtk.vtkRenderWindow();self.win.SetOffScreenRendering(1);self.win.SetMultiSamples(0);self.win.SetSize(640,420)
        bar=ttk.Frame(self,style='Card.TFrame');bar.pack(fill='x',pady=(0,6));self.mode=tk.StringVar(value='b');self.theme=tk.BooleanVar(value=False)
        self.info=tk.StringVar(value='Drag to rotate · Scroll to zoom · Shift-click to measure');ttk.Label(self,textvariable=self.info,style='Muted.TLabel',wraplength=760).pack(side='bottom',fill='x',pady=(5,0))
        for label,fn in [('Top',lambda:self.act('fit','1')),('Perspective',lambda:self.act('fit','2')),('Side',lambda:self.act('fit','3')),('Fit',lambda:self.act('fit'))]:ttk.Button(bar,text=label,command=fn,style='Quiet.TButton').pack(side='left',padx=1)
        self.style_name=tk.StringVar(value='Ball and stick');self.combo=ttk.Combobox(bar,textvariable=self.style_name,values=('Ball and stick','Space filling','Stick'),state='readonly',width=14);self.combo.pack(side='left',padx=(8,4));self.combo.bind('<<ComboboxSelected>>',lambda e:self.set_mode(('b','v','w')[self.combo.current()]));self.localize()
        ttk.Button(bar,text='Save PNG',command=self.save).pack(side='right');more=ttk.Menubutton(bar,text='Display');menu=tk.Menu(more,tearoff=False);more.configure(menu=menu);more.pack(side='right',padx=4)
        for name,fn in [('Light / dark background',self.toggle_theme),('Toggle periodic neighbors',lambda:self.act('toggle_ghosts')),('Toggle cell boundary',self.toggle_cell),('Larger atoms',lambda:self.atom_size(1.15)),('Smaller atoms',lambda:self.atom_size(1/1.15)),('Thicker bonds',lambda:self.bond_size(1.15)),('Thinner bonds',lambda:self.bond_size(1/1.15)),('Clear measurement',lambda:self.act('clear'))]:menu.add_command(label=name,command=fn)
        self.view=tk.Label(self,bg='#131b26',bd=0,highlightthickness=0);self.view.pack(fill='both',expand=True);self.view.bind('<Configure>',lambda e:self.schedule());self.view.bind('<ButtonPress-1>',self.press);self.view.bind('<B1-Motion>',self.drag);self.view.bind('<MouseWheel>',lambda e:self.zoom(1.12 if e.delta>0 else 1/1.12));self.view.bind('<Button-4>',lambda e:self.zoom(1.12));self.view.bind('<Button-5>',lambda e:self.zoom(1/1.12));self.bind('<Destroy>',self.cleanup,add='+')
    def localize(self):
        self.combo.configure(values=tuple(tr(s) for s in ('Ball and stick','Space filling','Stick')));self.combo.current(('b','v','w').index(self.mode.get()))
    def load(self,data):
        if self.scene:self.win.RemoveRenderer(self.scene.ren)
        self.view.configure(text="");self.scene=StructureScene(data);self.win.AddRenderer(self.scene.ren);self.scene.set_mode(self.mode.get());self.scene.help.SetVisibility(False);self.scene.status.SetVisibility(False);self.scene.ren.GetActiveCamera().Zoom(1.15);
        if self.theme.get():self.scene.toggle_theme()
        self.schedule()
    def clear_scene(self):
        if self.scene:self.win.RemoveRenderer(self.scene.ren);self.scene=None
        self.view.configure(image='',text=tr('No structure selected'),fg='white');self.photo=None;self.info.set(tr('Select a model from the catalog.'))
    def cleanup(self,e):
        if e.widget is self:
            if self.pending:self.after_cancel(self.pending);self.pending=None
            self.win.Finalize()
    def schedule(self):
        if self.pending is None and self.scene is not None:self.pending=self.after(25,self.draw)
    def draw(self):
        self.pending=None
        if not self.scene or not self.winfo_ismapped():return
        w,h=max(2,self.view.winfo_width()),max(2,self.view.winfo_height());self.win.SetSize(w,h);self.win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(self.win);f.ReadFrontBufferOff();f.Update();a=vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(h,w,-1)[::-1].copy();self.photo=ImageTk.PhotoImage(Image.fromarray(a));self.view.configure(image=self.photo);self.info.set(tr(self.scene.status.GetInput())+'  ·  '+tr('Drag to rotate')+'  ·  '+tr('Scroll to zoom'))
    def act(self,name,*args):
        if self.scene:
            getattr(self.scene,name)(*args)
            if name=='fit':self.scene.ren.GetActiveCamera().Zoom(1.15)
            self.schedule()
    def toggle_cell(self):
        if self.scene and self.scene.cell:self.scene.cell.SetVisibility(not self.scene.cell.GetVisibility());self.schedule()
    def atom_size(self,f):
        if self.scene:self.scene.scale=float(np.clip(self.scene.scale*f,.45,2.5));self.scene.set_mode(self.scene.mode);self.schedule()
    def bond_size(self,f):
        if self.scene:
            t=self.scene.bonds._tube;t.SetRadius(float(np.clip(t.GetRadius()*f,.025,.3)));self.schedule()
    def set_mode(self,m):self.mode.set(m);self.act('set_mode',m)
    def toggle_theme(self):self.theme.set(not self.theme.get());self.act('toggle_theme')
    def press(self,e):
        self.last=(e.x,e.y)
        if self.scene and e.state&1:self.scene.select(self.scene.pick_display(e.x,self.view.winfo_height()-1-e.y));self.schedule()
    def drag(self,e):
        if not self.scene or not self.last or e.state&1:return
        x,y=self.last;cam=self.scene.ren.GetActiveCamera();cam.Azimuth((x-e.x)*.45);cam.Elevation((e.y-y)*.45);cam.OrthogonalizeViewUp();self.scene.ren.ResetCameraClippingRange();self.last=(e.x,e.y);self.schedule()
    def zoom(self,f):
        if self.scene:self.scene.ren.GetActiveCamera().Zoom(f);self.schedule()
    def save(self):
        if self.scene:
            p=filedialog.asksaveasfilename(parent=self,defaultextension='.png',filetypes=[('PNG','*.png')]);
            if p:capture(self.win,p)
