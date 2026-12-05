"""Deterministic geometric adsorption pose sampling on a planar rectangular slab.
No energy ranking, bond formation, or force field assumptions in screening.
"""
import argparse, csv, hashlib, itertools, json, math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
import grs_builder as g

MASS={'H':1.008,'B':10.81,'C':12.011,'N':14.007,'O':15.999,'F':18.998,'P':30.974,'S':32.06,'Cl':35.45,'Br':79.904,'I':126.904}
RAD={'H':.31,'B':.84,'C':.76,'N':.71,'O':.66,'F':.57,'P':1.07,'S':1.05,'Cl':1.02,'Br':1.20,'I':1.39}

def read_xyz(path):
    lines=Path(path).read_text().splitlines(); n=int(lines[0]); rows=[l.split() for l in lines[2:] if l.strip()]
    if n!=len(rows) or not 2<=n<=200 or any(len(l)<4 or l[0] not in MASS for l in rows):raise ValueError('Single-frame XYZ, 2-200 atoms, supported elements H B C N O F P S Cl Br I required.')
    r=np.array([[float(x) for x in l[1:4]] for l in rows]); sy=[l[0] for l in rows]
    if not np.isfinite(r).all():raise ValueError('Nonfinite molecule coordinates.')
    d=np.linalg.norm(r[:,None]-r[None,:],axis=-1); np.fill_diagonal(d,np.inf)
    if d.min()<.5:raise ValueError('Molecule contains overlapping atoms.')
    return sy,r

def sites(xy,L,sy,mode):
    r=xy*L; delta=g.mic(r[None,:,:]-r[:,None,:],L); d=np.linalg.norm(delta,axis=-1)
    adj=[sorted(np.flatnonzero((d[i]>.1)&(d[i]<1.75)),key=lambda j:np.arctan2(delta[i,j,1],delta[i,j,0])) for i in range(len(r))]
    out=[]
    if mode in ('All','Dopants + rings','Atoms'):
        out.extend((f'atom_{i+1}_{e}',p) for i,(e,p) in enumerate(zip(sy,r)) if mode!='Dopants + rings' or e!='C')
    if mode in ('All','Bonds'):
        out.extend((f'bond_{i+1}_{j+1}',(r[i]+delta[i,j]/2)%L) for i in range(len(r)) for j in adj[i] if i<j)
    if mode in ('All','Dopants + rings','Rings'):
        seen=set()
        for i in range(len(r)):
            for j in adj[i]:
                if (i,j) in seen:continue
                start=edge=(i,j); pts=[r[i].copy()]; k=0
                while edge not in seen:
                    seen.add(edge); a,b=edge; pts.append(pts[-1]+delta[a,b]); k+=1; edge=(b,adj[b][(adj[b].index(a)-1)%len(adj[b])])
                if edge!=start or np.linalg.norm(pts[-1]-pts[0])>1e-5:raise ValueError('Periodic ring traversal failed; use atom sites or larger cell.')
                out.append((f'ring{k}_{len(out)+1}',np.mean(pts[:-1],axis=0)%L))
    if not out:raise ValueError('No sites in selection.')
    return out

def generate(xy,L,z,sy,mol,mode='Dopants + rings',azimuths=4,tilts=(0,45,90),height=3.0,min_dist=2.0,image_dist=3.0,remove_duplicates=False):
    L=np.asarray(L,float); xy=np.asarray(xy,float); ms,mr=mol
    if not (1<=azimuths<=24 and 0<height and 0<min_dist and 0<image_dist and np.isfinite([z,height,min_dist,image_dist]).all() and all(np.isfinite(tilts))):raise ValueError('Invalid sampling settings.')
    sr=np.c_[xy*L,np.full(len(xy),z/2)]
    # PCA aligns molecular plane for a planar molecule; reproducible sign convention.
    m=mr-mr.mean(axis=0); _,_,v=np.linalg.svd(m,full_matrices=True)
    for i in range(2):
        if v[i,np.argmax(abs(v[i]))]<0:v[i]*=-1
    v[2]=np.cross(v[0],v[1]); m=m@v.T
    cell=np.r_[L,z]; records=[]; poses=[]; reject={'vacuum':0,'periodic_image':0,'surface_clash':0}
    target=sites(xy,L,sy,mode)
    if len(target)*len(tilts)*azimuths>15000:raise ValueError('Too many poses; reduce sites or angular samples (limit 15000).')
    for tilt in tilts:
        for az in np.arange(azimuths)*360/azimuths:
            p=m@Rotation.from_euler('xz',[tilt,az],degrees=True).as_matrix().T
            p[:,2]+=z/2+height-p[:,2].min()
            if p[:,2].max()>z-image_dist or z/2<image_dist:reject['vacuum']+=len(target);continue
            # Any translated molecule whose bounding box can approach within threshold.
            ext=np.ptp(p,axis=0); bounds=np.ceil((ext+image_dist)/cell).astype(int)
            md=np.inf
            for k in itertools.product(*(range(-n,n+1) for n in bounds)):
                if k==(0,0,0):continue
                shift=np.array(k)*cell
                if np.linalg.norm(np.maximum(abs(shift)-ext,0))>=image_dist:continue
                md=min(md,float(np.min(np.linalg.norm(p[:,None]-p[None,:]+shift,axis=-1))))
            if md<image_dist:reject['periodic_image']+=len(target);continue
            for label,center in target:
                q=p.copy(); q[:,:2]+=center
                diff=q[:,None,:]-sr[None,:,:]; diff-=np.rint(diff/cell)*cell
                near=float(np.linalg.norm(diff,axis=-1).min())
                if near<min_dist:reject['surface_clash']+=1;continue
                rec={'id':f'pose_{len(records)+1:05d}','site':label,'x_A':float(center[0]),'y_A':float(center[1]),'tilt_deg':float(tilt),'azimuth_deg':float(az),'height_A':height,'min_surface_distance_A':near,'status':'GEOMETRIC_UNRELAXED'}
                records.append(rec); poses.append(q)
    duplicates=0
    if remove_duplicates:
        records,poses,duplicates=deduplicate(records,poses,L)
    return sr, records, poses, {'attempted':len(target)*len(tilts)*azimuths,'accepted':len(records),'duplicates_removed':duplicates,'rejected':reject,'settings':{'mode':mode,'azimuths':azimuths,'tilts':list(tilts),'height_A':height,'min_dist_A':min_dist,'image_dist_A':image_dist,'remove_duplicates':remove_duplicates},'energy_ranked':False,'symmetry_reduced':False}

def deduplicate(records,poses,L):
    """Remove repeated indexed coordinates, allowing common in-plane cell translations.

    Six-decimal coordinate keys, not a surface symmetry or atom-permutation search.
    Near the quantization boundary some numerically equivalent poses may remain.
    """
    L=np.asarray(L,float); seen={}; out=[]; coords=[]
    for rec,q in zip(records,poses):
        q=np.asarray(q,float); canonical=q.copy()
        canonical[:,:2]-=np.floor((q[:,:2].mean(axis=0)+1e-8)/L)*L
        key=np.rint(canonical*1e6).astype(np.int64).tobytes()
        if key in seen:
            out[seen[key]]['repeat_count']+=1
            continue
        seen[key]=len(out)
        out.append(dict(rec,id=f'pose_{len(out)+1:05d}',repeat_count=1));coords.append(q)
    return out,coords,len(records)-len(out)

def snapshot(sr,sy,q,ms,L,z,title):
    segments=[]; r=sr.copy(); delta=g.mic(r[None,:,:2]-r[:,None,:2],L); d=np.linalg.norm(delta,axis=-1)
    for i,j in zip(*np.where(np.triu((d>.1)&(d<1.75),1))):
        v=np.r_[delta[i,j],0]; segments.append([r[i].tolist(),(r[i]+v).tolist()]);
        if np.linalg.norm(r[j]-r[i]-v)>1e-6:segments.append([r[j].tolist(),(r[j]-v).tolist()])
    for i,j in itertools.combinations(range(len(ms)),2):
        if np.linalg.norm(q[i]-q[j])<1.2*(RAD[ms[i]]+RAD[ms[j]]):segments.append([q[i].tolist(),q[j].tolist()])
    a,b=L; h=z/2
    return dict(positions=np.vstack([r,q]).tolist(),symbols=sy+ms,segments=segments,corners=[[0,0,h],[a,0,h],[a,b,h],[0,b,h],[0,0,h]],title=title)

def export(folder,sr,sy,ms,L,z,records,poses,summary,provenance,kmesh):
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=False); cell=np.r_[L,z]; symbols=sy+ms; species=list(dict.fromkeys(symbols))
    with (folder/'poses.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]) if records else ['id','site']); w.writeheader(); w.writerows(records)
    (folder/'run_summary.json').write_text(json.dumps(dict(summary,provenance=provenance,cell_A=cell.tolist(),exported=len(records)),indent=2)+'\n')
    for rec,q in zip(records,poses):
        dest=folder/rec['id'];dest.mkdir();r=np.vstack([sr,q]);frac=r/cell
        (dest/'structure.xyz').write_text(f'{len(r)}\nLattice="{L[0]} 0 0 0 {L[1]} 0 0 0 {z}" Properties=species:S:1:pos:R:3 pbc="T T T"\n'+''.join(f'{e} '+ ' '.join(f'{x:.9f}' for x in p)+'\n' for e,p in zip(symbols,r)))
        header=f'GrS adsorption | UNRELAXED\n1.0\n{L[0]} 0 0\n0 {L[1]} 0\n0 0 {z}\n'+ ' '.join(species)+'\n'+' '.join(str(symbols.count(e)) for e in species)+'\nDirect\n'
        (dest/'POSCAR').write_text(header+''.join(' '.join(f'{x:.9f}' for x in p)+'\n' for e in species for s,p in zip(symbols,frac) if s==e))
        cif=f'data_pose\n_cell_length_a {L[0]}\n_cell_length_b {L[1]}\n_cell_length_c {z}\n_cell_angle_alpha 90\n_cell_angle_beta 90\n_cell_angle_gamma 90\n_space_group_name_H-M_alt \'P 1\'\nloop_\n_space_group_symop_operation_xyz\n\'x,y,z\'\nloop_\n_atom_site_label\n_atom_site_type_symbol\n_atom_site_fract_x\n_atom_site_fract_y\n_atom_site_fract_z\n'
        (dest/'structure.cif').write_text(cif+''.join(f'{e}{i+1} {e} '+' '.join(f'{x%1:.9f}' for x in p)+'\n' for i,(e,p) in enumerate(zip(symbols,frac))))
        qe=f"! TEMPLATE ONLY: provide compatible UPFs; converge spin, cutoffs, k mesh, vacuum; neutral molecule assumed.\n&CONTROL\n calculation='relax', prefix='ads', pseudo_dir='./pseudo', outdir='./tmp', tprnfor=.true.,\n/\n&SYSTEM\n ibrav=0, nat={len(r)}, ntyp={len(species)}, ecutwfc=60, ecutrho=480, occupations='smearing', smearing='mv', degauss=0.01, input_dft='PBE', vdw_corr='grimme-d3', nspin=2,\n"+''.join(f' starting_magnetization({i+1})=0.1,\n' for i in range(len(species)))+"/\n&ELECTRONS\n conv_thr=1.0d-8,\n/\n&IONS\n ion_dynamics='bfgs',\n/\nATOMIC_SPECIES\n"+''.join(f'{e} {MASS[e]} REPLACE_{e}_PBE.UPF\n' for e in species)+f'CELL_PARAMETERS angstrom\n{L[0]} 0 0\n0 {L[1]} 0\n0 0 {z}\nATOMIC_POSITIONS angstrom\n'+''.join(f'{e} '+' '.join(f'{x:.9f}' for x in p)+'\n' for e,p in zip(symbols,r))+f'K_POINTS automatic\n{kmesh[0]} {kmesh[1]} 1 0 0 0\n'
        (dest/'qe_relax.in').write_text(qe)
        (dest/'metadata.json').write_text(json.dumps(dict(rec,provenance=provenance),indent=2)+'\n')
