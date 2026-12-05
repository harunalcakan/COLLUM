"""Native VTK structure viewer; display geometry only, no force field inference."""
import argparse,json
from pathlib import Path
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk
# Okabe–Ito inspired palette for common atoms; symbols remain available for identification.
HEX_COLORS={'C':'#88939B','B':'#E69F00','N':'#0072B2','O':'#D55E00','H':'#F5F5F5','F':'#009E73','S':'#F0E442','Cl':'#56B4E9','P':'#CC79A7','Br':'#986541','I':'#8064A2'}
FALLBACK_COLOR='#A6A6A6'
def element_hex(e):return HEX_COLORS.get(e,FALLBACK_COLOR)
def rgb(h):return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))
COLORS={e:rgb(h) for e,h in HEX_COLORS.items()}

RADII={'C':.30,'B':.42,'N':.39,'O':.34,'H':.19,'F':.3,'S':.42,'Cl':.42,'P':.42,'Br':.44,'I':.46}
VDW={'C':1.70,'B':1.92,'N':1.55,'O':1.52,'H':1.20,'F':1.47,'S':1.80,'Cl':1.75,'P':1.80,'Br':1.85,'I':1.98}
STYLES={'b':'Ball and stick','v':'Space filling','w':'Stick','l':'Wireframe','p':'Point atoms'}
def radius(e,mode):
    return VDW.get(e,1.7) if mode=='v' else .105 if mode=='w' else .065 if mode=='l' else .12 if mode=='p' else RADII.get(e,.34)

def ray_pick(positions,radii,origin,direction):
    """First sphere intersection along a ray; returns original atom index or None."""
    d=np.asarray(direction,float);norm=np.linalg.norm(d)
    if not norm:return None
    d=d/norm;v=np.asarray(positions)-origin;t=v@d;disc=np.asarray(radii)**2-(np.einsum('ij,ij->i',v,v)-t*t)
    root=np.sqrt(np.maximum(disc,0));entry=t-root;exit=t+root
    entry=np.where((disc>=0)&(exit>=0),np.maximum(entry,0),np.inf)
    i=int(np.argmin(entry));return i if np.isfinite(entry[i]) else None

def distance(positions,i,j):return float(np.linalg.norm(np.asarray(positions)[i]-np.asarray(positions)[j]))

class StructureScene:
    def __init__(self,data):
        self.data=data;self.r=np.asarray(data['positions'],float);self.sy=list(data['symbols']);self.mode='b';self.selected=[];self.markers=[];self.scale=1.;self.light=False;self.ghost_actors=[];self.ghost_visible=True
        if self.r.shape!=(len(self.sy),3) or not len(self.sy) or not np.isfinite(self.r).all():raise ValueError('Invalid positions.')
        self.ren=ren=vtk.vtkRenderer();ren.SetBackground(.075,.105,.15)
        sphere=vtk.vtkSphereSource();sphere.SetRadius(1);sphere.SetThetaResolution(28);sphere.SetPhiResolution(24);self.sphere=sphere;self.mappers={};self.group_actors={"surface":[],"molecule":[]};self.bond_actors=[]
        n=int(data.get("surface_count",len(self.sy)));groups=np.where(np.arange(len(self.sy))<n,"surface","molecule")
        for group,e in sorted(set(zip(groups,self.sy))):
            a=self.r[(np.asarray(self.sy)==e)&(groups==group)];pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(np.ascontiguousarray(a),deep=True));pd=vtk.vtkPolyData();pd.SetPoints(pts)
            m=vtk.vtkGlyph3DMapper();m.SetInputData(pd);m.SetSourceConnection(sphere.GetOutputPort());m.SetScaleFactor(radius(e,'b'));m.ScalingOn();m.SetScaleModeToNoDataScaling();m.ScalarVisibilityOff();self.mappers[(group,e)]=m
            actor=vtk.vtkActor();actor.SetMapper(m);actor.GetProperty().SetColor(*rgb(element_hex(e)));actor.GetProperty().SetSpecular(.35);actor.GetProperty().SetSpecularPower(25);ren.AddActor(actor);self.group_actors[group].append(actor)
        seg=data.get("segments",[]);cut=data.get("surface_segment_count",len(seg));self.bonds=self.tubes(seg[:cut],.105,(.50,.58,.67));self.bond_actors=[self.bonds];self.group_actors["surface"].append(self.bonds)
        if cut<len(seg):
            a=self.tubes(seg[cut:],.105,(.50,.58,.67));self.bond_actors.append(a);self.group_actors["molecule"].append(a)
        for pos,e in data.get('ghosts',[]):
            sp=vtk.vtkSphereSource();sp.SetCenter(*pos);sp.SetRadius(radius(e,'b'));m=vtk.vtkPolyDataMapper();m.SetInputConnection(sp.GetOutputPort());ac=vtk.vtkActor();ac.SetMapper(m);ac.GetProperty().SetColor(*rgb(element_hex(e)));ac.GetProperty().SetOpacity(.35);ren.AddActor(ac);self.ghost_actors.append(ac);self.group_actors["surface"].append(ac)
        corners=data.get('corners') or []
        self.cell=self.tubes(list(zip(corners[:-1],corners[1:])),.035,(.43,.70,.79),.65) if corners else None
        self.help=self.text(14,14,15);self.status=self.text(14,83,16);self.status.GetTextProperty().SetColor(1,.83,.44)
        self.update_text();self.fit('2')
    def text(self,x,y,size):
        t=vtk.vtkTextActor();t.SetPosition(x,y);t.GetTextProperty().SetFontSize(size);t.GetTextProperty().SetColor(.85,.9,.96);self.ren.AddViewProp(t);return t
    def tubes(self,segments,r,color,opacity=1):
        pts=vtk.vtkPoints();lines=vtk.vtkCellArray()
        for a,b in segments:
            i=pts.InsertNextPoint(*a);j=pts.InsertNextPoint(*b);lines.InsertNextCell(2);lines.InsertCellPoint(i);lines.InsertCellPoint(j)
        pd=vtk.vtkPolyData();pd.SetPoints(pts);pd.SetLines(lines);t=vtk.vtkTubeFilter();t.SetInputData(pd);t.SetRadius(r);t.SetNumberOfSides(12);t.CappingOn();m=vtk.vtkPolyDataMapper();m.SetInputConnection(t.GetOutputPort());ac=vtk.vtkActor();ac.SetMapper(m);ac.GetProperty().SetColor(*color);ac.GetProperty().SetOpacity(opacity);self.ren.AddActor(ac);ac._tube=t;return ac
    def fit(self,view=None):
        cam=self.ren.GetActiveCamera();cam.ParallelProjectionOn()
        if view:
            self.ren.ResetCamera();c=np.asarray(cam.GetFocalPoint());d=max(cam.GetDistance(),1);cam.SetPosition(*(c+[0,0,d]));cam.SetViewUp(0,1,0)
            if view=='2':cam.Azimuth(15);cam.Elevation(25)
            elif view=='3':cam.Azimuth(90)
        self.ren.ResetCamera();self.ren.ResetCameraClippingRange()
    def update_text(self):
        self.help.SetInput(f"{self.data.get('title','Structure')} | {len(self.sy)} atoms | {STYLES[self.mode]}\nDrag: rotate   Wheel: zoom   Middle: pan   R: fit   1/2/3: views\nB/V/W: styles   C: cell   G: ghosts   T: theme   +/-: size\nShift+click: measure   X: clear   S: PNG")
        if not self.selected:self.status.SetInput('Shift+click an atom to inspect its displayed coordinates.')
        elif len(self.selected)==1:
            i=self.selected[0];p=self.r[i];self.status.SetInput(f'Atom {i+1} ({self.sy[i]}) | x={p[0]:.3f}  y={p[1]:.3f}  z={p[2]:.3f} A')
        elif len(self.selected)==2:
            i,j=self.selected;self.status.SetInput(f'{self.sy[i]}{i+1} - {self.sy[j]}{j+1}: {distance(self.r,i,j):.3f} A (direct, not minimum image)')
    def update_selection(self):
        for actor in self.markers:self.ren.RemoveActor(actor)
        self.markers=[]
        if len(self.selected)>2 or getattr(self,'area_selected',False):
            pts=vtk.vtkPoints();scales=vtk.vtkDoubleArray();scales.SetName('radius')
            for i in self.selected:pts.InsertNextPoint(*self.r[i]);scales.InsertNextValue(radius(self.sy[i],self.mode)*self.scale*1.22)
            pd=vtk.vtkPolyData();pd.SetPoints(pts);pd.GetPointData().AddArray(scales);sp=vtk.vtkSphereSource();sp.SetThetaResolution(12);sp.SetPhiResolution(10);mp=vtk.vtkGlyph3DMapper();mp.SetInputData(pd);mp.SetSourceConnection(sp.GetOutputPort());mp.SetScaleArray('radius');mp.SetScaleModeToScaleByMagnitude();mp.SetScaleFactor(2);ac=vtk.vtkActor();ac.SetMapper(mp);ac.GetProperty().SetRepresentationToWireframe();ac.GetProperty().SetColor(1,.75,.18);ac.PickableOff();ac.UseBoundsOff();self.ren.AddActor(ac);self.markers.append(ac);return
        for i in self.selected:
            sp=vtk.vtkSphereSource();sp.SetCenter(*self.r[i]);sp.SetRadius(radius(self.sy[i],self.mode)*self.scale*1.13);sp.SetThetaResolution(20);sp.SetPhiResolution(18);m=vtk.vtkPolyDataMapper();m.SetInputConnection(sp.GetOutputPort());ac=vtk.vtkActor();ac.SetMapper(m);ac.GetProperty().SetRepresentationToWireframe();ac.GetProperty().SetColor(1,.84,.25);ac.GetProperty().SetLineWidth(1.5);self.ren.AddActor(ac);self.markers.append(ac)
        if len(self.selected)==2:
            i,j=self.selected;self.markers.append(self.tubes([(self.r[i],self.r[j])],.045,(1,.84,.25)))
        self.update_text()
    def select(self,i):
        if i is None:return
        if len(self.selected)>=4 or i in self.selected or getattr(self,'area_selected',False):self.selected=[]
        self.area_selected=False
        self.selected.append(i);self.update_selection()
    def clear(self):self.selected=[];self.area_selected=False;self.update_selection()
    def select_area(self,indices):
        self.selected=list(indices);self.area_selected=True;self.update_selection()
    def set_mode(self,mode):
        self.mode=mode
        for (_,e),m in self.mappers.items():m.SetScaleFactor(radius(e,mode)*self.scale)
        for a in self.bond_actors:
            a.SetVisibility(mode not in ('v','p'));a._tube.SetRadius((.025 if mode=='l' else .105)*self.scale)
        self.update_selection();self.ren.ResetCameraClippingRange()
    def toggle_theme(self):
        self.light=not self.light;self.ren.SetBackground(*((.98,.98,.98) if self.light else (.075,.105,.15)));self.help.GetTextProperty().SetColor(*((.15,.20,.25) if self.light else (.85,.9,.96)));self.status.GetTextProperty().SetColor(*((.55,.31,.05) if self.light else (1,.83,.44)))
    def resize(self,factor):
        self.scale=float(np.clip(self.scale*factor,.45,2.5));
        for a in self.bond_actors:a._tube.SetRadius(.105*self.scale)
        self.set_mode(self.mode)
    def preview_translation(self,group,delta):
        for a in self.group_actors[group]:a.SetPosition(*delta)
    def toggle_ghosts(self):
        self.ghost_visible=not self.ghost_visible
        for a in self.ghost_actors:a.SetVisibility(self.ghost_visible)
    def pick_display(self,x,y):
        points=[]
        for z in (0,1):
            self.ren.SetDisplayPoint(x,y,z);self.ren.DisplayToWorld();p=np.array(self.ren.GetWorldPoint());points.append(p[:3]/p[3])
        return ray_pick(self.r,[radius(e,self.mode)*self.scale for e in self.sy],points[0],points[1]-points[0])

def scene(data):return StructureScene(data).ren

def capture(win,path,scale=2):
    win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetScale(scale);f.ReadFrontBufferOff();f.Update();w=vtk.vtkPNGWriter();w.SetFileName(str(path));w.SetInputConnection(f.GetOutputPort());w.Write()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('snapshot',type=Path);ap.add_argument('--png',type=Path);a=ap.parse_args();obj=StructureScene(json.loads(a.snapshot.read_text()));win=vtk.vtkRenderWindow();win.AddRenderer(obj.ren);win.SetSize(1050,780);win.SetWindowName('Graphsene Studio 0.7 | Interactive 3D');win.SetMultiSamples(4)
    if a.png:win.SetOffScreenRendering(1);capture(win,a.png);win.Finalize();return
    ir=vtk.vtkRenderWindowInteractor();ir.SetRenderWindow(win);style=vtk.vtkInteractorStyleTrackballCamera();ir.SetInteractorStyle(style)
    axes=vtk.vtkAxesActor();marker=vtk.vtkOrientationMarkerWidget();marker.SetOrientationMarker(axes);marker.SetInteractor(ir);marker.SetViewport(.85,0,1,.15)
    def click(o,e):
        if ir.GetShiftKey():obj.select(obj.pick_display(*ir.GetEventPosition()));win.Render()
        else:o.OnLeftButtonDown()
    def key(o,e):
        k=ir.GetKeySym().lower()
        if k in ('1','2','3'):obj.fit(k)
        elif k=='r':obj.fit()
        elif k in STYLES:obj.set_mode(k)
        elif k=='x':obj.clear()
        elif k=='t':obj.toggle_theme()
        elif k=='g':obj.toggle_ghosts()
        elif k in ('plus','equal','kp_add'):obj.resize(1.15)
        elif k in ('minus','kp_subtract'):obj.resize(1/1.15)
        elif k=='c' and obj.cell:obj.cell.SetVisibility(not obj.cell.GetVisibility())
        elif k=='s':
            from tkinter import Tk,filedialog
            root=Tk();root.withdraw();p=filedialog.asksaveasfilename(defaultextension='.png',filetypes=[('PNG','*.png')]);root.destroy()
            if p:capture(win,p)
        win.Render()
    # Override VTK's default key shortcuts (e.g. W/S representation) for our controls.
    style.AddObserver('LeftButtonPressEvent',click);style.AddObserver('KeyPressEvent',key);style.AddObserver('CharEvent',lambda o,e:None)
    ir.Initialize();marker.SetEnabled(1);marker.InteractiveOff();win.Render();ir.Start();marker.SetEnabled(0);win.Finalize()
if __name__=='__main__':main()
