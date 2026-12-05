"""Small, provenance-aware library of planar three-coordinated carbon sheets.
All geometries are starting models, not independently validated DFT structures.
The rectangular graphene reference is doubled along a to avoid multiple-image
neighbor ambiguities in the current minimum-image graph implementation.
"""
from collections import Counter
import itertools
import numpy as np
import grs_builder as g

MATERIALS = {
 'Graphsene': dict(rings={4:2,5:2,12:1}, atoms=10, doi='10.1038/s41598-024-59756-3', status='theoretical', geometry='Figure 1b reconstruction, unrelaxed'),
 'Graphene': dict(rings={6:1}, atoms=2, doi='10.1080/14686996.2018.1494493', status='experimental', geometry='Ideal honeycomb, C–C = 1.42 Å; rectangular doubled reference'),
 'Biphenylene': dict(rings={4:1,6:1,8:1}, atoms=6, doi='10.3390/molecules28104178', experimental_doi='10.1126/science.abg4509', status='experimental', geometry='Reconstructed from rectangular cell, mirror symmetry and Table 1 bond lengths; rounded parameters'),
 'Popgraphene': dict(rings={5:2,8:1}, atoms=6, doi='10.1039/C8TA90070A', original_doi='10.1039/C8TA00438B', status='theoretical', geometry='Expanded from corrected rounded fractional Wyckoff positions and lattice parameters'),
}

def reference(name):
    if name=='Graphsene':
        x,L,s,src=g.reference()
    elif name=='Graphene':
        b=1.42; L=np.array([np.sqrt(3)*b,3*b]); x=np.array([[0,0],[0,b],[L[0]/2,1.5*b],[L[0]/2,2.5*b]])/L
        x,L,s=g.supercell(x,L,['C1']*4,2,1);x=(x+[0,.2])%1;src='IDEAL_HONEYCOMB_UNRELAXED'
    elif name=='Biphenylene':
        L=np.array([3.761,4.519]); rows=[(i*.728,j*.728) for i,j in itertools.product([-1,1],repeat=2)]+[(L[0]/2,L[1]/2+d*.724) for d in (-1,1)]
        x=(np.asarray(rows)/L)%1;s=['C2']*4+['C1']*2;src='TABLE1_GEOMETRIC_RECONSTRUCTION_UNRELAXED'
    elif name=='Popgraphene':
        L=np.array([3.6833,9.1124]);points={}
        for a,b,label in ((.5,.077,'C1'),(.690,.326,'C2')):
            for i,j in itertools.product((-1,1),repeat=2):
                for k in (0,.5):points[tuple(np.round((np.array([i*a,j*b])+[k,k])%1,8))]=label
        x=np.array(sorted(points));s=[points[tuple(v)] for v in x];src='CORRECTED_WYCKOFF_ROUNDED_COORDINATES_UNRELAXED'
    else:raise ValueError('Unknown material')
    src=f'{name}|{src}|DOI:{MATERIALS[name]["doi"]}'
    validate_reference(x,L,s,name)
    return x,L,s,src

def ring_counts(x,L,name):
    if name not in MATERIALS:return g.ring_qc(x,L,expected=None)
    m=MATERIALS[name];n=len(x)
    if n%m['atoms']:raise ValueError('Unexpected reference atom count for '+name)
    return g.ring_qc(x,L,expected={k:v*n//m['atoms'] for k,v in m['rings'].items()})

def validate_reference(x,L,s,name):
    x=np.asarray(x);L=np.asarray(L)
    if x.ndim!=2 or x.shape[1]!=2 or not 4<=len(x)<=320 or L.shape!=(2,) or len(s)!=len(x) or not np.isfinite(x).all() or not np.isfinite(L).all() or np.any(L<=3.5):raise ValueError('A finite rectangular planar carbon reference with a,b > 3.5 Å is required.')
    if np.any(x<0) or np.any(x>=1):raise ValueError('Fractional coordinates must lie in [0,1).')
    return g.qc(x,L),ring_counts(x,L,name)

def build_catalog(ref,name,nx,ny,family):
    x,L,s,src=ref;validate_reference(x,L,s,name)
    x,L,s=g.supercell(x,L,s,nx,ny)
    if len(x)>320:raise ValueError('Maximum 320 surface atoms in this release.')
    qc=g.qc(x,L);rings=ring_counts(x,L,name)
    ops=g.operations(x,L,.06);
    from release_tools import independent_permutation_check
    qc["symmetry_distance_residual_A"]=independent_permutation_check(x,L,ops);models=list(g.enumerate_models(len(x),ops,family))
    from symmetry_validation import burnside
    if len(models)!=burnside(ops)[family]:raise ValueError('Orbit count verification failed.')
    return x,L,s,src,qc,rings,models

def name_from_source(src):
    prefix=str(src).split('|')[0]
    if prefix in MATERIALS:return prefix
    return 'Graphsene' # legacy v0.14 projects contain only Graphsene references

def pore_indices(p,cell,center,radius):
    p=np.asarray(p,float);L=np.diag(cell)[:2];radius=float(radius);center=np.asarray(center,float)
    if not np.isfinite(radius) or not 0<radius<min(L)/2:raise ValueError('Radius must be positive and smaller than half the shorter in-plane cell dimension.')
    if center.shape!=(2,) or not np.isfinite(center).all():raise ValueError('Invalid XY centre.')
    d=g.mic(p[:,:2]-center,L);return np.flatnonzero(np.linalg.norm(d,axis=1)<=radius+1e-10).tolist()

def geometric_measure(points):
    """Direct Cartesian angle (3 points) or signed torsion (4 points), degrees."""
    p=np.asarray(points,float)
    if p.shape==(3,3):
        u,v=p[0]-p[1],p[2]-p[1];den=np.linalg.norm(u)*np.linalg.norm(v)
        if den<1e-12:raise ValueError('Coincident atoms: angle undefined.')
        return float(np.degrees(np.arccos(np.clip(u@v/den,-1,1))))
    if p.shape==(4,3):
        b0=p[0]-p[1]; b1=p[2]-p[1]; b2=p[3]-p[2];norm=np.linalg.norm(b1)
        if norm<1e-12:raise ValueError('Coincident atoms: torsion undefined.')
        b1=b1/norm;v=b0-(b0@b1)*b1;w=b2-(b2@b1)*b1
        if min(np.linalg.norm(v),np.linalg.norm(w))<1e-12:raise ValueError('Collinear atoms: torsion undefined.')
        return float(np.degrees(np.arctan2(np.cross(b1,v)@w,v@w)))
    raise ValueError('Select three or four atoms in order.')
