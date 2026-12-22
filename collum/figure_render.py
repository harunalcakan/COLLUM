"""Isolated publication renderer. Never mutates model coordinates or live VTK state."""
from __future__ import annotations
import json, math, re, tempfile, os
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw, ImageFont

DEFAULTS = dict(atom_scale=1.0, bond_scale=1.0, projection="Orthographic",
                view="Current", lighting="Publication", colors={}, white=True,
                transparent=False, labels="key", cell=False, ghosts=False,
                legend=True, scale_bar=True)
VIEWS = ("Current", "Top", "Front", "Side", "Isometric")
LIGHTS = ("Publication", "Soft", "Glossy")
WIDTHS = (1800, 2400, 3600)
MAX_PANELS = 4

def settings(value=None):
    opts = dict(DEFAULTS, colors={})
    if value is not None:
        if not isinstance(value, dict) or set(value) - set(opts):
            raise ValueError("Unknown figure settings.")
        opts.update(value)
    for key in ("atom_scale", "bond_scale"):
        v = float(opts[key])
        if not math.isfinite(v) or not .5 <= v <= 2:
            raise ValueError("Atom/bond scale must be 0.5–2.0.")
        opts[key] = v
    if opts["projection"] not in ("Orthographic", "Perspective") or opts["view"] not in VIEWS or opts["lighting"] not in LIGHTS or opts["labels"] not in ("none", "key", "all"):
        raise ValueError("Invalid figure option.")
    for key in ("white","transparent","cell","ghosts","legend","scale_bar"):
        if type(opts[key]) is not bool:
            raise ValueError("Invalid boolean figure setting.")
    colors = opts["colors"]
    if not isinstance(colors, dict) or len(colors) > 118 or any(not isinstance(e,str) or not re.fullmatch("[A-Z][a-z]?",e) or not isinstance(c,str) or not re.fullmatch("#[0-9a-fA-F]{6}",c) for e,c in colors.items()):
        raise ValueError("Use element symbols and #RRGGBB colors.")
    opts["colors"] = dict(colors)
    if opts["projection"] == "Perspective" and opts["scale_bar"]:
        raise ValueError("A calibrated scale bar requires orthographic projection.")
    return opts

def snapshot_scene(scene, surface_count=None, extra_edges=None):
    """Plain Python snapshot only; safe to send to another process."""
    from project_tools import camera_state
    def plain(x):
        if isinstance(x, np.ndarray): return x.tolist()
        if isinstance(x, np.generic): return x.item()
        if isinstance(x, dict): return {k:plain(v) for k,v in x.items()}
        if isinstance(x, (tuple,list)): return [plain(v) for v in x]
        return x
    return dict(data=plain(scene.data), mode=scene.mode,
                camera=plain(camera_state(scene.ren.GetActiveCamera())),
                surface_count=surface_count, extra_edges=plain(extra_edges or []))

def graphsene_snapshot(parent,model,title="Graphsene"):
    """Use the actual selected coordinates; display only inherited C/N bonds.
    Metal sites remain visible as atoms, never assigned speculative bonds.
    """
    import graphsene_workflow as gw
    from vtk_viewer import StructureScene
    sy,positions,cell,meta=model
    p,_,_,_=parent
    ids=[i-1 for i in meta["parent_site_ids_1based"]]
    present={i:k for k,i in enumerate(ids) if sy[k] in ("C","N")}
    segments=[];ghosts={}
    for i,j,dx,dy,_ in gw.bonds(p,cell):
        if i not in present or j not in present:continue
        if (dx,dy)==(0,0) and i>=j:continue
        q=positions[present[j]]+dx*cell[0]+dy*cell[1]
        segments.append([positions[present[i]].tolist(),q.tolist()])
        if dx or dy:ghosts[tuple(q)]=sy[present[j]]
    zero=np.array([0.,0.,positions[0,2]])
    corners=[zero,zero+cell[0],zero+cell[0]+cell[1],zero+cell[1],zero]
    data=dict(title=title,symbols=list(sy),positions=positions.tolist(),segments=segments,
              ghosts=[[list(q),e] for q,e in ghosts.items()],corners=[q.tolist() for q in corners],
              surface_count=len(sy),surface_segment_count=len(segments))
    scene=StructureScene(data);scene.fit("1")
    return snapshot_scene(scene,len(sy))


def nice_length(available):
    """Largest 1/2/5-decade length no greater than available."""
    if not math.isfinite(available) or available <= 0: raise ValueError("Invalid scale.")
    base=10**math.floor(math.log10(available))
    return max(v*base for v in (0.5,1,2,5) if v*base <= available*(1+1e-12))

def font(size):
    # Fonts commonly bundled by OS or provided by matplotlib (existing dependency).
    candidates=["DejaVuSans.ttf","arial.ttf",
                str(Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/"arial.ttf"),
                "/System/Library/Fonts/Supplemental/Arial.ttf"]
    try:
        import matplotlib
        candidates.insert(0,str(Path(matplotlib.get_data_path())/"fonts/ttf/DejaVuSans.ttf"))
    except ImportError: pass
    for path in candidates:
        try: return ImageFont.truetype(path,size)
        except OSError: pass
    raise RuntimeError("No scalable font available for figure labels.")

def decorate(im, symbols, opts, pixels_per_A, *, panel_label=""):
    """Footer is outside the calibrated viewport; no resampling."""
    from vtk_viewer import element_hex
    width,height=im.size; fs=max(16,round(width*.025)); f=font(fs); small=font(max(14,round(fs*.84)))
    bg=(255,255,255,255) if opts["white"] else (19,27,38,255)
    ink=(20,29,42,255) if opts["white"] else (245,245,245,255)
    if opts["transparent"]:
        bg=(255,255,255,0); ink=(20,29,42,255)
    legend=sorted(Counter(symbols))
    legend_items=[]
    if opts["legend"]:
        for e in legend:
            label=e; color=opts["colors"].get(e,element_hex(e))
            legend_items.append((label,color,round(small.getlength(label))+fs*2))
    margin=round(width*.035); rows=[]; row=[]; used=0
    for item in legend_items:
        if row and used+item[2] > width-2*margin:
            rows.append(row);row=[];used=0
        row.append(item);used+=item[2]
    if row: rows.append(row)
    scale_rows=int(opts["scale_bar"]); row_h=round(fs*1.55)
    footer=2*margin+row_h*(len(rows)+scale_rows) if rows or scale_rows else 0
    # Use fixed footer height across panels in composition by padding later.
    canvas=Image.new("RGBA",(width,height+footer),bg)
    canvas.paste(im.convert("RGBA"),(0,0))
    draw=ImageDraw.Draw(canvas)
    if panel_label:
        draw.rounded_rectangle((margin//2, margin//2, margin//2+fs*2, margin//2+fs*2),
            radius=fs//5, fill=(255,255,255,245))
        draw.text((margin//2+fs,margin//2+fs),panel_label,fill=(20,29,42),font=f,anchor="mm")
    y=height+margin
    if opts["scale_bar"]:
        length=nice_length(width*.24/pixels_per_A); px=round(length*pixels_per_A)
        if px<1: raise ValueError("Scale bar is too short.")
        yy=y+fs//2;draw.line((margin,yy,margin+px,yy),fill=ink,width=max(2,fs//10))
        for x in (margin,margin+px):draw.line((x,yy-fs//5,x,yy+fs//5),fill=ink,width=max(2,fs//10))
        draw.text((margin+px+fs//2,yy),f"{length:g} Å",fill=ink,font=small,anchor="lm")
        y+=row_h
    for row in rows:
        x=margin
        for e,c,item_w in row:
            r=fs//4;cy=y+fs//2
            draw.ellipse((x,cy-r,x+2*r,cy+r),fill=c,outline=ink,width=max(1,fs//18))
            draw.text((x+2*r+fs//4,cy),e,fill=ink,font=small,anchor="lm")
            x+=item_w
        y+=row_h
    return canvas

def render_panel(snap, opts, width, *, label="", preview=False):
    import vtk
    from vtk_viewer import StructureScene, radius, rgb, element_hex
    from project_tools import restore_camera
    from figure_tools import symbol_actor
    opts=settings(opts)
    if width not in (900,*WIDTHS): raise ValueError("Invalid render width.")
    height=round(width*3/4); aspect=width/height
    data=dict(snap["data"])
    if not opts["cell"]: data["corners"]=[]
    if not opts["ghosts"]:
        real={tuple(np.round(q,7)) for q in data["positions"]}
        seg=data.get("segments",[]);cut=data.get("surface_segment_count",len(seg))
        keep=lambda a,b:tuple(np.round(a,7)) in real and tuple(np.round(b,7)) in real
        surface=[(a,b) for a,b in seg[:cut] if keep(a,b)]
        data["segments"]=surface+[(a,b) for a,b in seg[cut:] if keep(a,b)]
        data["surface_segment_count"]=len(surface);data["ghosts"]=[]
    scene=StructureScene(data);scene.help.SetVisibility(False);scene.status.SetVisibility(False)
    scene.set_mode(snap["mode"])
    scene.sphere.SetThetaResolution(24 if preview else 48);scene.sphere.SetPhiResolution(20 if preview else 40)
    for (_,e), mapper in scene.mappers.items(): mapper.SetScaleFactor(radius(e,scene.mode)*opts["atom_scale"])
    for a in scene.bond_actors:
        a._tube.SetNumberOfSides(10 if preview else 20)
        a._tube.SetRadius((.025 if scene.mode=="l" else .105)*opts["bond_scale"])
    for actor,(_,e) in zip(scene.ghost_actors,data.get("ghosts",[])):
        actor.GetMapper().GetInputConnection(0,0).GetProducer().SetRadius(radius(e,scene.mode)*opts["atom_scale"])
        actor.GetProperty().SetColor(*rgb(opts["colors"].get(e,element_hex(e))))
    mapper_elements={m:e for (_,e),m in scene.mappers.items()}
    actors=scene.ren.GetActors();actors.InitTraversal()
    ambient,diffuse,spec,power={"Publication":(.28,.78,.12,18),"Soft":(.50,.58,.03,12),"Glossy":(.18,.82,.65,42)}[opts["lighting"]]
    for _ in range(actors.GetNumberOfItems()):
        actor=actors.GetNextActor();prop=actor.GetProperty();m=actor.GetMapper()
        if m in mapper_elements:
            e=mapper_elements[m];prop.SetColor(*rgb(opts["colors"].get(e,element_hex(e))))
        prop.SetAmbient(ambient);prop.SetDiffuse(diffuse);prop.SetSpecular(spec);prop.SetSpecularPower(power)
    scene.ren.SetBackground(*( (1,1,1) if opts["white"] else (.075,.105,.15)))
    if opts["transparent"]: scene.ren.SetBackgroundAlpha(0.0)
    extra_edges=snap.get("extra_edges",[]) if opts["cell"] else []
    if extra_edges:scene.tubes(extra_edges,.025,(.43,.70,.79),.45)
    cam=scene.ren.GetActiveCamera();restore_camera(cam,snap["camera"]);cam.ParallelProjectionOn()
    if opts["view"]!="Current":
        c=np.mean(scene.r,axis=0)
        directions={"Top":([0,0,1],[0,1,0]),"Front":([0,-1,0],[0,0,1]),
                    "Side":([1,0,0],[0,0,1]),"Isometric":([1,-1,1],[0,0,1])}
        direction,up=directions[opts["view"]];cam.SetFocalPoint(*c);cam.SetPosition(*(c+np.array(direction)*max(cam.GetDistance(),1)))
        cam.SetViewUp(*up)
    points=list(scene.r);points.extend(q for q,_ in data.get("ghosts",[]));points.extend(data.get("corners",[]));points.extend(q for edge in extra_edges for q in edge)
    pts=np.asarray(points,float);f=np.asarray(cam.GetFocalPoint());d=np.asarray(cam.GetDirectionOfProjection());u=np.asarray(cam.GetViewUp())
    right=np.cross(d,u);right/=np.linalg.norm(right);up=np.cross(right,d);up/=np.linalg.norm(up)
    px=(pts-f)@right;py=(pts-f)@up
    shift=(px.min()+px.max())/2*right+(py.min()+py.max())/2*up
    f=f+shift;cam.SetFocalPoint(*f);cam.SetPosition(*(np.asarray(cam.GetPosition())+shift))
    pad=max(radius(e,scene.mode)*opts["atom_scale"] for e in scene.sy)
    half=1.14*max((np.ptp(py)+2*pad)/2,(np.ptp(px)+2*pad)/(2*aspect),.5)
    cam.SetParallelScale(half)
    if opts["projection"]=="Perspective":
        # Conservative depth-aware fit; 30 degree vertical field of view.
        cam.SetViewAngle(30)
        depth=max(abs((pts-f)@d))+pad
        distance=half/math.tan(math.radians(15))+depth
        cam.SetPosition(*(f-d*distance));cam.ParallelProjectionOff()
    scene.ren.ResetCameraClippingRange()
    lbl=symbol_actor(scene,opts["labels"],snap.get("surface_count"),max(14,round(width/100)))
    if opts["white"] or opts["transparent"]:
        prop=lbl.GetMapper().GetLabelTextProperty();prop.SetColor(.12,.15,.19);prop.SetBackgroundColor(1,1,1);prop.SetBackgroundOpacity(.75);prop.ShadowOff()
    win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetMultiSamples(0 if opts["transparent"] or preview else 4)
    win.SetAlphaBitPlanes(int(opts["transparent"]));win.AddRenderer(scene.ren);win.SetSize(width,height)
    try:
        win.Render();filt=vtk.vtkWindowToImageFilter();filt.SetInput(win)
        if opts["transparent"]:filt.SetInputBufferTypeToRGBA()
        filt.ReadFrontBufferOff();filt.Update()
        from vtk.util.numpy_support import vtk_to_numpy
        scalars=filt.GetOutput().GetPointData().GetScalars()
        arr=vtk_to_numpy(scalars).reshape(height,width,-1)[::-1].copy()
        im=Image.fromarray(arr)
        return decorate(im,scene.sy,opts,height/(2*half),panel_label=label)
    finally:
        win.Finalize()

def compose(images, columns=2, white=True):
    if not 1<=len(images)<=MAX_PANELS or columns not in (1,2):
        raise ValueError("Compose 1–4 panels in one or two columns.")
    if len(images)==1:return images[0]
    columns=min(columns,len(images));rows=math.ceil(len(images)/columns)
    w=max(im.width for im in images);h=max(im.height for im in images);gap=max(12,round(w*.025))
    bg=(255,255,255,255) if white else (19,27,38,255)
    out=Image.new("RGBA",(columns*w+(columns-1)*gap,rows*h+(rows-1)*gap),bg)
    for i,im in enumerate(images):out.paste(im,((i%columns)*(w+gap),(i//columns)*(h+gap)),im if im.mode=="RGBA" else None)
    return out

def save_image(im,path):
    path=Path(path);ext=path.suffix.lower()
    if ext not in (".png",".tif",".tiff"):raise ValueError("PNG or TIFF required.")
    kw={"dpi":(600,600)}
    if ext in (".tif",".tiff"):kw["compression"]="tiff_lzw";im=im.convert("RGB")
    im.save(path,**kw)

def execute(request):
    """Worker entry; only explicit preview/export creates VTK windows."""
    req=Path(request);job=json.loads(req.read_text(encoding="utf-8"))
    panels=job["panels"];preview=bool(job["preview"]);width=900 if preview else int(job["width"])
    if not 1<=len(panels)<=MAX_PANELS or (width not in WIDTHS and not preview):raise ValueError("Invalid panel count or width.")
    # A transparent canvas is only well-defined for a single PNG.
    opts=[settings(p["options"]) for p in panels]
    if any(o["transparent"] for o in opts) and (len(panels)!=1 or Path(job["output"]).suffix.lower()!=".png"):raise ValueError("Transparent background is supported for single PNG panels only.")
    imgs=[render_panel(p["snapshot"],o,width,label=chr(65+i) if len(panels)>1 else "",preview=preview) for i,(p,o) in enumerate(zip(panels,opts))]
    out=compose(imgs,int(job["columns"]),white=opts[0]["white"])
    if not any(o["transparent"] for o in opts):out=out.convert("RGB")
    save_image(out,job["output"])
    if not preview:
        from figure_record import write_record
        write_record(job["output"],panels,width,int(job["columns"]),out.size)

def worker_main(request):
    try:execute(request)
    except Exception:
        import traceback
        Path(request).with_suffix(".error.txt").write_text(traceback.format_exc(),encoding="utf-8")
        raise SystemExit(1)

if __name__=="__main__":
    import sys
    worker_main(sys.argv[1])
