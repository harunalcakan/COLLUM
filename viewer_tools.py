"""Viewport-only selection and Cartesian grids. Coordinates in angstroms."""
import numpy as np
import vtk
from PIL import ImageDraw

GRID_MODES=('off','xy','xz','yz','xyz')

def area_indices(points, path, mode):
    """Select atom centres in screen space, including occluded atoms; boundary included."""
    q=np.asarray(points,float); p=np.asarray(path,float)
    if len(p)<2 or not len(q):return []
    if mode=='rect':
        lo=np.minimum(p[0],p[-1]);hi=np.maximum(p[0],p[-1]);return np.flatnonzero(np.all((q>=lo)&(q<=hi),axis=1)).tolist()
    if mode!='lasso' or len(p)<3:return []
    inside=np.zeros(len(q),bool);edge=np.zeros(len(q),bool);x,y=q.T
    for a,b in zip(p,np.roll(p,-1,axis=0)):
        d=b-a
        if np.dot(d,d)<1e-12:continue
        t=np.clip((q-a)@d/np.dot(d,d),0,1);edge|=np.linalg.norm(q-a-t[:,None]*d,axis=1)<.5
        if abs(d[1])>1e-12:inside^=((a[1]>y)!=(b[1]>y)) & (x < a[0]+(y-a[1])*d[0]/d[1])
    return np.flatnonzero(inside|edge).tolist()

def project_points(renderer,positions,height):
    out=[]
    for r in positions:
        renderer.SetWorldPoint(*r,1);renderer.WorldToDisplay();x,y,_=renderer.GetDisplayPoint();out.append((x,height-1-y))
    return np.asarray(out)

def dashed(draw,points,color,width=2):
    for a,b in zip(points,points[1:]):
        a,b=np.asarray(a,float),np.asarray(b,float);d=b-a;n=np.linalg.norm(d)
        if n==0:continue
        for j in np.arange(0,n,9):draw.line([tuple(a+d*j/n),tuple(a+d*min(j+5,n)/n)],fill=color,width=width)

def draw_selection(im,path,mode,dark):
    if len(path)<2:return
    if mode=='rect':
        x,y=path[0];u,v=path[-1];path=[(x,y),(u,y),(u,v),(x,v),(x,y)]
    else:path=list(path)+[path[0]]
    dashed(ImageDraw.Draw(im),path,'#E69F00' if dark else '#8B5200')

def nice_step(length):
    target=max(length/10,1e-6);base=10**np.floor(np.log10(target));return float(next((x*base for x in (1,2,5,10) if x*base>=target),10*base))

def grid_geometry(cell,mode):
    L=np.diag(np.asarray(cell,float));step=nice_step(max(L[:2]) if mode=='xy' else max(L[[0,2]]) if mode=='xz' else max(L[[1,2]]) if mode=='yz' else max(L));segments=[];ticks=[]
    planes={'xy':[(0,1)],'xz':[(0,2)],'yz':[(1,2)],'xyz':[(0,1),(0,2),(1,2)],'off':[]}[mode]
    used=set()
    for a,b in planes:
        for i,j in ((a,b),(b,a)):
            vals=np.arange(0,L[i]+1e-8,step)
            for v in vals:
                p=np.zeros(3);p[i]=v;q=p.copy();q[j]=L[j];segments.append((p,q))
                key=(i,round(float(v),8))
                if key not in used and v>1e-8:used.add(key);ticks.append((p.copy(),f'{"XYZ"[i]} {v:g}'))
    return segments,ticks,step

def add_grid(scene,cell,mode,dark):
    segments,ticks,step=grid_geometry(cell,mode);actors=[]
    if not segments:return actors,step
    pts=vtk.vtkPoints();lines=vtk.vtkCellArray()
    for a,b in segments:
        i=pts.InsertNextPoint(*a);j=pts.InsertNextPoint(*b);lines.InsertNextCell(2);lines.InsertCellPoint(i);lines.InsertCellPoint(j)
    data=vtk.vtkPolyData();data.SetPoints(pts);data.SetLines(lines);mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(data);actor=vtk.vtkActor();actor.SetMapper(mapper);actor.GetProperty().SetColor(*((.35,.43,.50) if dark else (.52,.58,.62)));actor.GetProperty().SetOpacity(.42);actor.GetProperty().LightingOff();actor.PickableOff();actor.UseBoundsOff();scene.ren.AddActor(actor);actors.append(actor)
    # Sparse numeric tick labels, on the actual cell axes (Å), not camera coordinates.
    pts=vtk.vtkPoints();labels=vtk.vtkStringArray();labels.SetName('ticks')
    for p,s in ticks:pts.InsertNextPoint(*p);labels.InsertNextValue(s)
    poly=vtk.vtkPolyData();poly.SetPoints(pts);poly.GetPointData().AddArray(labels);mp=vtk.vtkLabeledDataMapper();mp.SetInputData(poly);mp.SetLabelModeToLabelFieldData();mp.SetFieldDataName('ticks');pr=mp.GetLabelTextProperty();pr.SetFontFamilyToArial();pr.SetFontSize(10);pr.SetColor(*((.72,.78,.82) if dark else (.30,.36,.40)));pr.SetBackgroundOpacity(0);lab=vtk.vtkActor2D();lab.SetMapper(mp);lab.PickableOff();scene.ren.AddViewProp(lab);actors.append(lab)
    return actors,step
