"""Unrelaxed structure editing and portable export, independent of ASE for extxyz."""
import json,re,itertools
from pathlib import Path
import numpy as np
ELEMENTS='H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og'.split()

def validate(symbols,positions,cell):
    p=np.asarray(positions,float); c=np.asarray(cell,float)
    if not symbols or any(s not in ELEMENTS for s in symbols) or p.shape!=(len(symbols),3) or not np.isfinite(p).all():raise ValueError('Invalid elements or coordinates.')
    if c.shape!=(3,3) or not np.isfinite(c).all() or np.linalg.det(c)<=1e-8:raise ValueError('A right-handed, nonzero periodic cell is required.')
    return p,c

class Editor:
    def __init__(self,symbols,positions,cell,source):
        self.p,self.cell=validate(symbols,positions,cell); self.p=self.p.copy(); self.cell=self.cell.copy(); self.sy=list(symbols);self.source=source;self.history=[];self.ids=list(range(1,len(self.sy)+1)); self.log=[]
    def change(self,i,e):
        if not 0<=i<len(self.sy) or (e is not None and e not in ELEMENTS):raise ValueError('Invalid atom or element.')
        if e is None and len(self.sy)==1:raise ValueError('Cannot remove the last atom.')
        if e==self.sy[i]:return
        self.history.append((self.sy.copy(),self.p.copy(),self.ids.copy(),self.log.copy()))
        self.log.append({'original_index':self.ids[i],'from':self.sy[i],'to':e})
        if e is None:self.sy.pop(i);self.p=np.delete(self.p,i,axis=0);self.ids.pop(i)
        else:self.sy[i]=e
    def undo(self):
        if self.history:self.sy,self.p,self.ids,self.log=self.history.pop();return True
        return False
    def export(self,dest):
        dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);write_structure(dest,self.sy,self.p,self.cell)
        (dest/'metadata.json').write_text(json.dumps({'source':self.source,'edits':self.log,'original_indices':self.ids,'status':'UNRELAXED_USER_EDITED'},indent=2)+'\n')

def read_structure(path):
    path=Path(path)
    if path.suffix.lower()=='.xyz':
        lines=path.read_text().splitlines();n=int(lines[0]);match=re.search(r'Lattice="([^"]+)"',lines[1]);
        if match and len(lines)==n+2 and 'Properties=species:S:1:pos:R:3' in lines[1]:
            rows=[l.split() for l in lines[2:]];sy=[r[0] for r in rows];p,c=validate(sy,[[float(v) for v in r[1:4]] for r in rows],np.array(match.group(1).split(),float).reshape(3,3));return sy,p,c
    from ase.io import read
    a=read(str(path),index=-1);sy=a.get_chemical_symbols();p,c=validate(sy,a.positions,np.array(a.cell));return sy,p,c

def write_structure(dest,sy,p,c):
    p,c=validate(sy,p,c);dest=Path(dest);f=p@np.linalg.inv(c);sp=list(dict.fromkeys(sy));vec=lambda v:' '.join(f'{x:.10f}' for x in v)
    (dest/'structure.xyz').write_text(f'{len(sy)}\nLattice="{vec(c.ravel())}" Properties=species:S:1:pos:R:3 pbc="T T T"\n'+''.join(e+' '+vec(v)+'\n' for e,v in zip(sy,p)))
    (dest/'POSCAR').write_text('COLLUM | unrelaxed or imported\n1.0\n'+''.join(vec(v)+'\n' for v in c)+' '.join(sp)+'\n'+' '.join(str(sy.count(e)) for e in sp)+'\nDirect\n'+''.join(vec(v)+'\n' for e in sp for s,v in zip(sy,f) if e==s))
    lens=np.linalg.norm(c,axis=1);ang=lambda i,j:np.degrees(np.arccos(np.clip(c[i]@c[j]/(lens[i]*lens[j]),-1,1)))
    (dest/'structure.cif').write_text('data_structure\n'+''.join(f'_cell_length_{k} {v:.10f}\n' for k,v in zip('abc',lens))+''.join(f'_cell_angle_{k} {v:.10f}\n' for k,v in zip(('alpha','beta','gamma'),(ang(1,2),ang(0,2),ang(0,1))))+"_space_group_name_H-M_alt 'P 1'\nloop_\n_space_group_symop_operation_xyz\n'x,y,z'\nloop_\n_atom_site_label\n_atom_site_type_symbol\n_atom_site_fract_x\n_atom_site_fract_y\n_atom_site_fract_z\n"+''.join(f'{e}{i+1} {e} {vec(v%1)}\n' for i,(e,v) in enumerate(zip(sy,f))))

def periodic_segments(sy,p,c):
    # Intended for rectangular planar carbon-derived sheets; heuristic bonds, not chemical validation.
    p=np.asarray(p);c=np.asarray(c);segments=[];ghosts=[]
    if len(p)>1000:raise ValueError('Editor preview limit: 1000 atoms.')
    inv=np.linalg.inv(c)
    for i,j in itertools.combinations(range(len(p)),2):
        delta=p[j]-p[i];f=delta@inv;shift=-np.rint(f[:2]).astype(int);d=delta+shift@c[:2]
        if .5<np.linalg.norm(d)<1.85:
            segments.append([p[i].tolist(),(p[i]+d).tolist()])
            if np.any(shift):segments.append([p[j].tolist(),(p[j]-d).tolist()]);ghosts.extend([((p[i]+d).tolist(),sy[j]),((p[j]-d).tolist(),sy[i])])
    return segments,ghosts
