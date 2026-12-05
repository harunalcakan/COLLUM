"""Portable geometry project and rigid viewer transformations (Å)."""
import json, os, tempfile
from pathlib import Path
import numpy as np
from structure_tools import validate, ELEMENTS
from molecule_io import place, quality
import grs_builder as g

SCHEMA='carbon-studio/project-2'
LEGACY_SCHEMA='graphsene-studio/project-1'
def camera_state(cam):
    return dict(position=list(cam.GetPosition()), focal=list(cam.GetFocalPoint()), up=list(cam.GetViewUp()), scale=cam.GetParallelScale(), parallel=bool(cam.GetParallelProjection()))
def restore_camera(cam,state):
    v=[np.asarray(state[k],float) for k in ('position','focal','up')];s=float(state['scale'])
    if any(x.shape!=(3,) or not np.isfinite(x).all() for x in v) or not np.isfinite(s) or s<=0 or np.linalg.norm(v[0]-v[1])<1e-8 or np.linalg.norm(np.cross(v[0]-v[1],v[2]))<1e-8:raise ValueError('Invalid camera state.')
    cam.SetPosition(*v[0]);cam.SetFocalPoint(*v[1]);cam.SetViewUp(*v[2]);cam.SetParallelScale(s);cam.SetParallelProjection(bool(state['parallel']))
def screen_delta(camera,dx,dy,height):
    """Orthographic screen-plane displacement; camera stays fixed."""
    if not camera.GetParallelProjection():raise ValueError('Orthographic view required.')
    d=np.asarray(camera.GetDirectionOfProjection());u=np.asarray(camera.GetViewUp());right=np.cross(d,u);right/=np.linalg.norm(right);up=np.cross(right,d)
    return (float(dx)*right-float(dy)*up)*2*camera.GetParallelScale()/max(1,height)
def bounded_delta(p,cell,delta):
    d=np.asarray(delta,float).copy();p=np.asarray(p,float);h=float(cell[2,2]);lo=-p[:,2].min();hi=h-p[:,2].max()-1e-6
    if lo>hi:raise ValueError('Object taller than cell.')
    d[2]=np.clip(d[2],lo,hi);return d

def snapshot(editor,mol,pose):
    return dict(symbols=editor.sy.copy(),positions=editor.p.tolist(),cell=editor.cell.tolist(),ids=editor.ids.copy(),edits=editor.log.copy(),source=editor.source,molecule=None if mol is None else dict(symbols=list(mol[0]),positions=mol[1].tolist(),metadata=mol[2]),placement=None if pose is None else list(pose[2]))
def decode_snapshot(state,nbase):
    from structure_tools import Editor
    sy=state['symbols'];p,c=validate(sy,state['positions'],state['cell']);ids=state['ids']
    if len(sy)>nbase or len(ids)!=len(sy) or any(type(i)!=int or not 1<=i<=nbase for i in ids) or len(set(ids))!=len(ids):raise ValueError('Invalid original atom indices.')
    if not np.allclose(c,np.diag(np.diag(c))) or np.any(np.diag(c)<=0):raise ValueError('Rectangular cell required.')
    ed=Editor(sy,p,c,str(state['source']));ed.ids=list(ids);ed.log=list(state['edits']);m=state.get('molecule');mol=None;pose=None
    if m is not None:
        r=np.asarray(m['positions'],float);symbols=m['symbols']
        if not 1<=len(symbols)<=500 or r.shape!=(len(symbols),3) or not np.isfinite(r).all() or any(e not in ELEMENTS for e in symbols):raise ValueError('Invalid molecular geometry.')
        mol=(list(symbols),r,dict(m['metadata']))
    if state.get('placement') is not None:
        if mol is None:raise ValueError('Placement has no molecule.')
        vals=list(map(float,state['placement']));q=place(mol[1],vals[:3],vals[3:]);pose=(q,quality(p,q,c),vals)
    return ed,mol,pose

def write_project(path,data):
    p=Path(path);payload=json.dumps(dict(data,schema=SCHEMA),ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=p.parent,delete=False) as f:
        tmp=Path(f.name);f.write(payload)
    try:os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)
def read_project(path):
    p=Path(path)
    if p.stat().st_size>12_000_000:raise ValueError('Project exceeds size limit.')
    d=json.loads(p.read_text(encoding='utf-8'))
    if d.get('schema') not in (SCHEMA,LEGACY_SCHEMA):raise ValueError('Unsupported project schema.')
    return d
