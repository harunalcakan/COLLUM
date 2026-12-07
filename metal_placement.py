"""Geometry-only metal contact screening for proposed COLLUM rc10 integration.
Heuristic thresholds are warnings, not chemistry or optimization.
"""
import numpy as np
import grs_builder as g
import graphsene_workflow as gw

def place(parent,cfg,metals,z_offsets=(0.,0.),min_metal_metal=2.,min_metal_surface=1.6):
    sy,p,c,meta=gw.make_model(parent,cfg,metals)
    z=np.asarray(z_offsets,float)
    if z.shape!=(2,) or not np.isfinite(z).all():raise ValueError('Two finite axial offsets required')
    if not np.isfinite([min_metal_metal,min_metal_surface]).all() or min(min_metal_metal,min_metal_surface)<=0:raise ValueError('Positive contact thresholds required')
    p=p.copy();p[-2:,2]+=z
    if np.any(p[-2:,2]<=0) or np.any(p[-2:,2]>=c[2,2]):raise ValueError('Metal positions must remain inside the cell height')
    L=np.diag(c);d=p[None,:,:]-p[:,None,:];d-=np.rint(d/L)*L
    r=np.linalg.norm(d,axis=-1);n=len(sy);contacts=[]
    for i in (n-2,n-1):
        for j in range(i):
            threshold=min_metal_metal if j>=n-2 else min_metal_surface
            if r[i,j]<threshold:contacts.append(dict(atom_i=i+1,atom_j=j+1,element_i=sy[i],element_j=sy[j],distance_A=float(r[i,j]),threshold_A=threshold))
    meta.update(metal_z_offsets_A=z.tolist(),metal_contact_warnings=contacts,metal_contact_thresholds_A={'metal_metal':min_metal_metal,'metal_surface':min_metal_surface},metal_metal_distance_A=float(r[-2,-1]),min_metal_surface_distance_A=float(r[-2:,:-2].min()),note='Heuristic contact warnings only; unrelaxed geometry. Offsets are not optimized or recommended metal coordination distances.')
    return sy,p,c,meta

