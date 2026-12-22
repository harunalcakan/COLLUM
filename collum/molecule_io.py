"""Geometry-only molecule import and auditable rigid placement/export.
No geometry optimization, bond orders or electronic wavefunctions are transferred.
"""
from pathlib import Path
import hashlib, json, re, itertools, math
import numpy as np
from scipy.spatial.transform import Rotation
from structure_tools import ELEMENTS, validate, write_structure, periodic_segments

NUM=r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[EeDd][-+]?\d+)?'
def fl(s): return float(s.replace('D','E').replace('d','e'))

def molecule(path):
    p=Path(path); raw=p.read_bytes(); text=raw.decode('utf-8',errors='replace'); lines=text.splitlines(); ext=p.suffix.lower(); sy=[]; coords=[]; charge=None; mult=None; note='Geometry only; input bond orders/charges are not carried into exports.'
    if ext in ('.fchk','.fch'):
        from studio_extensions import fchk_geometry
        sy,coords,charge,mult=fchk_geometry(text);note='FCHK current coordinates converted from bohr; optimization status not verified.'
    elif ext=='.chk':raise ValueError('Binary Gaussian CHK: convert with Gaussian formchk, then import FCHK.')
    elif ext=='.pdb' or (ext in ('.mol','.sdf') and len(lines)>3 and 'V3000' in lines[3]):
        from rdkit import Chem
        from studio_extensions import rdkit_geometry
        if ext=='.pdb':
            if sum(l.startswith('MODEL') for l in lines)>1:raise ValueError('Use single-model PDB.')
            m=Chem.MolFromPDBBlock(text,removeHs=False,sanitize=False)
        else:
            if len([x for x in text.split('$$$$') if x.strip()])!=1:raise ValueError('Use single-record SDF.')
            m=Chem.MolFromMolBlock(text.split('$$$$')[0],removeHs=False,sanitize=False)
        return rdkit_geometry(m,{'filename':p.name,'format':ext,'sha256':hashlib.sha256(raw).hexdigest(),'note':note})
    elif ext=='.xyz':
        n=int(lines[0]); rows=lines[2:2+n]; assert len(rows)==n
        if any(x.strip() for x in lines[2+n:]):raise ValueError('Use single-frame XYZ.')
        for row in rows:
            a=row.split(); sy.append(a[0]); coords.append([fl(v) for v in a[1:4]])
    elif ext=='.mol2':
        if text.count('@<TRIPOS>MOLECULE')!=1:raise ValueError('Use a single-molecule MOL2 file.')
        block=text.split('@<TRIPOS>ATOM',1)[1].split('@<TRIPOS>',1)[0]
        n=int(text.split('@<TRIPOS>MOLECULE',1)[1].strip().splitlines()[1].split()[0])
        for row in block.splitlines():
            if not row.strip():continue
            a=row.split(); sy.append(a[5].split('.')[0]); coords.append([fl(v) for v in a[2:5]])
        if len(sy)!=n:raise ValueError('MOL2 atom count mismatch.')
    elif ext in ('.mol','.sdf'):
        if len([x for x in text.split('$$$$') if x.strip()])!=1:raise ValueError('Use single-record SDF.')
        if 'V2000' not in lines[3]:raise ValueError('Only MDL V2000 MOL/SDF supported.')
        n=int(lines[3][:3]); rows=lines[4:4+n]
        if len(rows)!=n:raise ValueError('Incomplete MOL/SDF.')
        for row in rows:sy.append(row[31:34].strip());coords.append([fl(row[i:i+10]) for i in (0,10,20)])
    elif ext in ('.log','.out'):
        # Last complete Gaussian orientation table (not proof of optimization).
        tables=[]; last_cm=(None,None); last_cm_line=-1
        for i,line in enumerate(lines):
            cm=re.search(r'Charge\s*=\s*(-?\d+)\s+Multiplicity\s*=\s*(\d+)',line)
            if cm:last_cm=tuple(map(int,cm.groups()));last_cm_line=i
            if not re.search(r'(Standard|Input|Z-Matrix) orientation:',line):continue
            sep=[j for j in range(i+1,min(i+10,len(lines))) if re.match(r'\s*-{5,}\s*$',lines[j])]
            if len(sep)<2:continue
            s=[];r=[];j=sep[1]+1
            while j<len(lines) and not re.match(r'\s*-{5,}\s*$',lines[j]):
                a=lines[j].split()
                try:
                    if len(a)!=6 or int(a[0])!=len(s)+1 or not 1<=int(a[1])<=len(ELEMENTS):raise ValueError()
                    s.append(ELEMENTS[int(a[1])-1]);r.append([fl(v) for v in a[3:6]])
                except (ValueError,IndexError):s=[];break
                j+=1
            if s and j<len(lines):tables.append((s,r,last_cm,i,last_cm_line))
        if not tables:raise ValueError('No complete Gaussian orientation table in file.')
        sy,coords,(charge,mult),i,_=tables[-1]
        note='Last complete Gaussian orientation table; optimization and termination are not verified. Electronic data are not imported.'
    elif ext in ('.gjf','.com'):
        # Explicit Cartesian Gaussian input only; reject Z-matrix, connectivity-only and multi-job ambiguity.
        if '--link1--' in text.lower():raise ValueError('Use single-job Gaussian Cartesian input.')
        route=next((i for i,l in enumerate(lines) if l.lstrip().startswith('#')),None)
        if route is None:raise ValueError('Gaussian route section missing.')
        j=route
        while j<len(lines) and lines[j].strip():j+=1
        while j<len(lines) and not lines[j].strip():j+=1
        while j<len(lines) and lines[j].strip():j+=1
        while j<len(lines) and not lines[j].strip():j+=1
        cm=lines[j].split();charge,mult=map(int,cm);j+=1
        while j<len(lines) and lines[j].strip():
            a=lines[j].split();
            if len(a)!=4:raise ValueError('Only plain Cartesian Gaussian coordinates supported.')
            e=ELEMENTS[int(a[0])-1] if a[0].isdigit() and 1<=int(a[0])<=len(ELEMENTS) else a[0];sy.append(e);coords.append([fl(v) for v in a[1:4]]);j+=1
        if re.search(r'\bunits\s*=\s*(bohr|au)\b',text[:text.find(lines[route])+len(' '.join(lines[route:j]))],re.I):raise ValueError('Only Angstrom Gaussian input supported.')
    else:raise ValueError('Supported: XYZ, MOL2, MOL/SDF V2000, Gaussian LOG/OUT/GJF/COM.')
    r=np.asarray(coords,float)
    if not 1<=len(sy)<=500 or any(e not in ELEMENTS for e in sy) or r.shape!=(len(sy),3) or not np.isfinite(r).all():raise ValueError('Invalid molecule elements, coordinates or size (1–500 atoms).')
    if len(r)>1:
        d=np.linalg.norm(r[:,None]-r[None,:],axis=-1);np.fill_diagonal(d,np.inf)
        if d.min()<0.35:raise ValueError('Molecule contains overlapping atoms.')
    return sy,r,{'filename':p.name,'sha256':hashlib.sha256(raw).hexdigest(),'format':ext,'charge_from_source':charge,'multiplicity_from_source':mult,'note':note}

def place(r,xyz,angles):
    r=np.asarray(r,float);xyz=np.asarray(xyz,float);angles=np.asarray(angles,float)
    if xyz.shape!=(3,) or angles.shape!=(3,) or not np.isfinite(np.r_[xyz,angles]).all():raise ValueError('Finite XYZ and rotation angles required.')
    return Rotation.from_euler('xyz',angles,degrees=True).apply(r-r.mean(axis=0))+xyz

def quality(sr,q,c):
    # Scope: orthogonal Cartesian xy slab; exact minimum-image for rectangular cells.
    L=np.diag(c); sr=np.asarray(sr,float);q=np.asarray(q,float)
    if not np.allclose(c,np.diag(L)) or np.any(L<=0):raise ValueError('Manual placement requires an axis-aligned rectangular cell.')
    d=q[:,None]-sr[None,:];d-=np.rint(d/L)*L;near=float(np.linalg.norm(d,axis=-1).min())
    # For distinct atoms, nearest *nonzero* image (including self image).
    raw=q[:,None]-q[None,:];n=np.rint(raw/L).astype(int);md=float(min(L))
    for k in itertools.product((-1,0,1),repeat=3):
        shifts=n+np.array(k);mask=np.any(shifts!=0,axis=-1);ds=np.linalg.norm(raw-shifts*L,axis=-1)
        if mask.any():md=min(md,float(ds[mask].min()))
    return {'minimum_surface_distance_A':near,'minimum_molecule_image_distance_A':md,'molecule_inside_z':bool(np.all((q[:,2]>=0)&(q[:,2]<L[2]))),'screen_pass':bool(near>=2 and md>=3 and np.all((q[:,2]>=0)&(q[:,2]<L[2]))),'screen_thresholds_A':{'surface':2,'image':3}}

def export_bundle(dest,sy,p,c,meta,formats,charge=None,mult=None,finite_cluster=None):
    p,c=validate(sy,p,c);dest=Path(dest);formats=set(formats)
    if not formats or not formats<= {'xyz','cif','vasp','qe','gaussian','pdb'}:raise ValueError('Select valid formats.')
    if 'gaussian' in formats:
        if charge is None or mult is None:raise ValueError('Explicit total charge and multiplicity required for finite Gaussian model.')
        fs,fp=(finite_cluster[:2] if finite_cluster is not None else (sy,p))
        ne=sum(ELEMENTS.index(s)+1 for s in fs)-charge
        if mult<1 or ne<mult-1 or (ne-(mult-1))%2:raise ValueError('Charge/multiplicity inconsistent with electron count.')
    if 'pdb' in formats and (len(sy)>99999 or np.max(np.abs(p))>=999.9):raise ValueError('Coordinates outside supported PDB field range.')
    dest.mkdir(parents=True,exist_ok=False);write_structure(dest,sy,p,c)
    for key,name in [('xyz','structure.xyz'),('cif','structure.cif'),('vasp','POSCAR')]:
        if key not in formats:(dest/name).unlink()
    vec=lambda v:' '.join(f'{x:.10f}' for x in v)
    if 'qe' in formats:
        sp=list(dict.fromkeys(sy));(dest/'qe_geometry.in').write_text('! GEOMETRY FRAGMENT ONLY: add CONTROL/SYSTEM/ELECTRONS, masses, UPFs, k-points, spin/charge and converged cutoffs.\n! nat='+str(len(sy))+' ntyp='+str(len(sp))+'\nCELL_PARAMETERS angstrom\n'+''.join(vec(v)+'\n' for v in c)+'ATOMIC_POSITIONS angstrom\n'+''.join(e+' '+vec(v)+'\n' for e,v in zip(sy,p)))
    if 'gaussian' in formats:
        (dest/'finite_cluster.gjf').write_text('#p PBE1PBE/6-31G(d) SP\n\nFINITE UNRELAXED CLUSTER - REVIEW EDGE TERMINATION AND METHOD\n\n'+f'{charge} {mult}\n'+''.join(e+' '+vec(v)+'\n' for e,v in zip(fs,fp))+'\n')
        if finite_cluster is not None:
            (dest/'finite_cluster.xyz').write_text(f'{len(fs)}\nFinite H-terminated starting geometry\n'+''.join(e+' '+vec(v)+'\n' for e,v in zip(fs,fp)))
    if 'pdb' in formats:
        lens=np.linalg.norm(c,axis=1);ang=lambda i,j:np.degrees(np.arccos(np.clip(c[i]@c[j]/(lens[i]*lens[j]),-1,1)))
        txt=f'CRYST1{lens[0]:9.3f}{lens[1]:9.3f}{lens[2]:9.3f}{ang(1,2):7.2f}{ang(0,2):7.2f}{ang(0,1):7.2f} P 1           1\n'
        txt+=''.join(f'HETATM{i:5d} {e:>4s} GRS A   1    {v[0]:8.3f}{v[1]:8.3f}{v[2]:8.3f}{1.:6.2f}{0.:6.2f}          {e:>2s}\n' for i,(e,v) in enumerate(zip(sy,p),1));(dest/'structure.pdb').write_text(txt+'END\n')
    # Keep exact indexed coordinates independently of CIF wrapping or POSCAR ordering.
    (dest/'metadata.json').write_text(json.dumps(dict(meta,formats=sorted(formats),symbols=list(sy),positions_A=p.tolist(),cell_A=c.tolist(),status='GEOMETRY_ONLY_UNRELAXED',gaussian_finite_charge=charge,gaussian_finite_multiplicity=mult,finite_cluster=({'symbols':fs,'positions_A':np.asarray(fp).tolist(),'capped_original_indices':finite_cluster[2]} if finite_cluster is not None and 'gaussian' in formats else None)),indent=2,allow_nan=False)+'\n')
