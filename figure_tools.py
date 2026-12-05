"""Lightweight interactive labels and independent high-resolution figure renderer."""
import vtk
import numpy as np
from vtk_viewer import StructureScene, capture, radius
from pathlib import Path
from PIL import Image
import tempfile

def symbol_actor(scene, mode='all', surface_count=None, size=12):
    pts=vtk.vtkPoints();names=vtk.vtkStringArray();names.SetName('element')
    for i,(e,r) in enumerate(zip(scene.sy,scene.r)):
        if mode=='none' or (mode=='key' and (e=='C' or (e=='H' and surface_count is not None and i>=surface_count))):continue
        pts.InsertNextPoint(*r);names.InsertNextValue(e)
    poly=vtk.vtkPolyData();poly.SetPoints(pts);poly.GetPointData().AddArray(names)
    mapper=vtk.vtkLabeledDataMapper();mapper.SetInputData(poly);mapper.SetLabelModeToLabelFieldData();mapper.SetFieldDataName('element')
    prop=mapper.GetLabelTextProperty();prop.SetFontFamilyToArial();prop.SetFontSize(size);prop.SetBold(True);prop.SetItalic(False);prop.SetColor(1,1,1);prop.SetBackgroundOpacity(0);prop.SetJustificationToCentered();prop.SetVerticalJustificationToCentered();prop.ShadowOn();prop.SetShadowOffset(1,-1)
    actor=vtk.vtkActor2D();actor.SetMapper(mapper);scene.ren.AddViewProp(actor);actor.SetVisibility(mode!='none' and pts.GetNumberOfPoints()>0);return actor

def publication_figure(scene,path,width=2400,aspect=1.5,white=True,labels='key',surface_count=None,show_cell=False,extra_edges=None,show_ghosts=False,transparent=False,scale=1.):
    """Separate renderer; no GUI overlays, selections or edits to live camera."""
    if transparent and Path(path).suffix.lower()!='.png':raise ValueError('Transparent background requires PNG.')
    if not .5<=float(scale)<=2:raise ValueError('Invalid atom scale.')
    if width not in (1800,2400,3600):raise ValueError('Unsupported figure width.')
    # Standard compact composition, independent of the live window aspect.
    aspect=4/3
    height=round(width/aspect)
    data=dict(scene.data)
    if not show_cell:data['corners']=[]
    if not show_ghosts:
        real={tuple(np.round(q,7)) for q in scene.r}
        segments=data.get('segments',[]);cut=data.get('surface_segment_count',len(segments));keep=lambda a,b:tuple(np.round(a,7)) in real and tuple(np.round(b,7)) in real;surface=[(a,b) for a,b in segments[:cut] if keep(a,b)];data['segments']=surface+[(a,b) for a,b in segments[cut:] if keep(a,b)];data['surface_segment_count']=len(surface);data['ghosts']=[]
    out=StructureScene(data);out.help.SetVisibility(False);out.status.SetVisibility(False);out.set_mode(scene.mode);out.sphere.SetThetaResolution(48);out.sphere.SetPhiResolution(40);
    for actor in out.bond_actors:actor._tube.SetNumberOfSides(20)
    out.resize(float(scale))
    if white:out.toggle_theme();out.ren.SetBackground(1,1,1)
    if transparent:out.ren.SetBackgroundAlpha(0.)
    if show_cell and extra_edges:out.tubes(extra_edges,.025,(.43,.70,.79),.45)
    cam=out.ren.GetActiveCamera();cam.DeepCopy(scene.ren.GetActiveCamera());cam.ParallelProjectionOn()
    # Fit geometry in the current view orientation, excluding GUI annotations.
    points=list(out.r);points.extend(np.asarray(q) for q,_ in data.get('ghosts',[]));points.extend(np.asarray(q) for q in data.get('corners',[]))
    if show_cell and extra_edges:points.extend(np.asarray(q) for edge in extra_edges for q in edge)
    pts=np.asarray(points);f=np.asarray(cam.GetFocalPoint());direction=np.asarray(cam.GetDirectionOfProjection());up=np.asarray(cam.GetViewUp());right=np.cross(direction,up);right/=np.linalg.norm(right);up=np.cross(right,direction);up/=np.linalg.norm(up)
    px=(pts-f)@right;py=(pts-f)@up;shift=(px.min()+px.max())/2*right+(py.min()+py.max())/2*up
    cam.SetFocalPoint(*(f+shift));cam.SetPosition(*(np.asarray(cam.GetPosition())+shift));pad=max(radius(e,out.mode)*out.scale for e in out.sy)
    cam.SetParallelScale(1.12*max((np.ptp(py)+2*pad)/2,(np.ptp(px)+2*pad)/(2*aspect),.5));out.ren.ResetCameraClippingRange()
    symbol_actor(out,labels,surface_count,max(18,round(width/100)))
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetMultiSamples(0 if transparent else 4);win.SetAlphaBitPlanes(int(transparent));win.AddRenderer(out.ren);win.SetSize(width,height)
    try:
        with tempfile.TemporaryDirectory() as d:
            tmp=Path(d)/'render.png'
            if transparent:
                win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(win);f.SetInputBufferTypeToRGBA();f.ReadFrontBufferOff();f.Update();w=vtk.vtkPNGWriter();w.SetFileName(str(tmp));w.SetInputConnection(f.GetOutputPort());w.Write()
            else:capture(win,tmp,scale=1)
            with Image.open(tmp) as im:
                kw={'dpi':(600,600)}
                if Path(path).suffix.lower() in ('.tiff','.tif'):kw['compression']='tiff_lzw'
                im.save(path,**kw)
    finally:win.Finalize()
    return width,height


def axis_vectors(camera):
    """Projection of fixed world axes into the current camera's screen plane."""
    direction=np.asarray(camera.GetDirectionOfProjection(),float)
    up=np.asarray(camera.GetViewUp(),float)
    right=np.cross(direction,up);right/=np.linalg.norm(right)
    up=np.cross(right,direction);up/=np.linalg.norm(up)
    return np.column_stack([right,-up])

def draw_axes(im,camera,dark=True):
    """Small raster overlay in the interactive viewport only; never in publication renderer."""
    from PIL import ImageDraw, ImageFont
    draw=ImageDraw.Draw(im);w,h=im.size
    if min(w,h)<120:return
    center=np.array([46,h-45],float);scale=27
    try:f=ImageFont.truetype('DejaVuSans-Bold.ttf',12)
    except OSError:f=ImageFont.load_default()
    colors=['#E69F00','#009E73','#56B4E9'] if dark else ['#A05B00','#00784F','#0072B2']
    for label,v,color in zip('XYZ',axis_vectors(camera),colors):
        tip=center+v*scale;norm=np.linalg.norm(v)
        if norm<.10:
            x,y=center;draw.ellipse((x-3,y-3,x+3,y+3),outline=color,width=2);draw.text((x+5,y+4),label,fill=color,font=f)
            continue
        u=v/norm;perp=np.array([-u[1],u[0]]);base=tip-u*6
        draw.line([tuple(center),tuple(tip)],fill=color,width=2);draw.polygon([tuple(tip),tuple(base+perp*3),tuple(base-perp*3)],fill=color)
        lp=tip+u*5;draw.text(tuple(lp),label,fill=color,font=f,anchor='mm')
