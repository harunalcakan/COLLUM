"""Portable, bounded render records. Records are visualization inputs, not DFT models."""
import hashlib, json, math, platform, re
from pathlib import Path
import numpy as np

SCHEMA = "collum/figure-record-1"
MAX_BYTES = 20 * 1024 * 1024

def sidecar(path):
    p = Path(path)
    return p.with_name(p.name + ".figure.json")

def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            h.update(block)
    return h.hexdigest()

def validate_panels(panels, width, columns):
    from figure_render import settings, WIDTHS, MAX_PANELS
    if type(width) is not int or width not in WIDTHS or type(columns) is not int or columns not in (1, 2):
        raise ValueError("Invalid panel width or column count.")
    if not isinstance(panels, list) or not 1 <= len(panels) <= MAX_PANELS:
        raise ValueError("Invalid panel count.")
    def vector_array(values, shape):
        a = np.asarray(values, dtype=float)
        if a.shape != shape or not np.isfinite(a).all() or np.any(np.abs(a) > 1e7):
            raise ValueError("Invalid figure coordinates.")
        return a
    def array_list(values, cap, tail):
        if not isinstance(values, list) or len(values) > cap:
            raise ValueError("Figure record exceeds geometry limit.")
        if values:
            vector_array(values, (len(values), *tail))
    def element(s):
        return isinstance(s,str) and bool(re.fullmatch(r"[A-Z][a-z]?", s))
    clean = []
    for panel in panels:
        s = panel["snapshot"]
        d = s["data"]
        sy = d["symbols"]
        if not isinstance(sy,list) or not 1 <= len(sy) <= 10000 or not all(map(element,sy)):
            raise ValueError("Invalid figure symbols.")
        vector_array(d["positions"], (len(sy),3))
        for key,cap,tail in (("segments",30000,(2,3)), ("corners",24,(3,))):
            array_list(d.get(key,[]),cap,tail)
        array_list(s.get("extra_edges",[]),24,(2,3))
        ghosts = d.get("ghosts",[])
        if not isinstance(ghosts,list) or len(ghosts)>10000:
            raise ValueError("Invalid periodic neighbors.")
        for q,e in ghosts:
            vector_array(q,(3,))
            if not element(e): raise ValueError("Invalid ghost element.")
        for count,limit in ((s.get("surface_count"),len(sy)), (d.get("surface_count"),len(sy)), (d.get("surface_segment_count"),len(d.get("segments",[])))):
            if count is not None and (type(count) is not int or not 0 <= count <= limit):
                raise ValueError("Invalid figure counts.")
        if s["mode"] not in ("b","v","w","l","p"): raise ValueError("Invalid display mode.")
        c=s["camera"]; p,f,u=[vector_array(c[k],(3,)) for k in ("position","focal","up")]
        scale=float(c["scale"])
        if not math.isfinite(scale) or not 0<scale<=1e7 or type(c["parallel"]) is not bool or np.linalg.norm(p-f)<1e-8 or np.linalg.norm(np.cross(p-f,u))<1e-8:
            raise ValueError("Invalid camera.")
        data={k:d[k] for k in ("symbols","positions","segments","corners","ghosts","surface_count","surface_segment_count","title") if k in d}
        if "title" in data and (not isinstance(data["title"],str) or len(data["title"])>1000):
            raise ValueError("Invalid figure title.")
        snap=dict(data=data,mode=s["mode"],camera={k:c[k] for k in ("position","focal","up","scale","parallel")},surface_count=s.get("surface_count"),extra_edges=s.get("extra_edges",[]))
        clean.append(dict(snapshot=snap,options=settings(panel["options"])))
    if len(clean)>1 and any(p["options"]["transparent"] for p in clean):
        raise ValueError("Transparency requires a single panel.")
    return clean

def write_record(image, panels, width, columns, pixel_size):
    from version_info import provenance
    import vtk, PIL
    image=Path(image)
    record=dict(schema=SCHEMA, **provenance(), panels=validate_panels(panels,width,columns),
                width=width, columns=columns, output_format=image.suffix.lower(),
                image_sha256=digest(image), pixel_size=list(pixel_size), dpi=600,
                environment=dict(python=platform.python_version(), platform=platform.platform(), vtk=vtk.vtkVersion.GetVTKVersion(), pillow=PIL.__version__),
                scope="Display snapshot and input camera/settings; renderer fits the camera to the viewport. Not a simulation geometry file. Pixel identity across render backends is not guaranteed.")
    raw=json.dumps(record,indent=2,allow_nan=False).encode("utf-8")
    if len(raw)>MAX_BYTES: raise ValueError("Figure record exceeds size limit.")
    sidecar(image).write_bytes(raw)
    return record

def read_record(path):
    with Path(path).open("rb") as f: raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise ValueError("Figure record exceeds size limit.")
    record=json.loads(raw)
    if record.get("schema")!=SCHEMA: raise ValueError("Unsupported figure record.")
    record["panels"]=validate_panels(record["panels"],record["width"],record["columns"])
    if record.get("output_format") not in (".png",".tif",".tiff"): raise ValueError("Invalid format.")
    if not isinstance(record.get("image_sha256"),str) or not re.fullmatch(r"[0-9a-f]{64}",record["image_sha256"]):
        raise ValueError("Invalid image digest.")
    return record
