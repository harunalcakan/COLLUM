"""Geometry-only helpers: finite edge termination, molecular sources, portable paths."""
import hashlib, json, re, os, itertools, urllib.request, urllib.parse
from pathlib import Path
import numpy as np
from structure_tools import ELEMENTS
BOHR_A=0.529177210903

def default_directory():
    # In WSL show mounted Windows drives, not a guessed user account.
    if os.name!='nt' and Path('/mnt/c/Users').is_dir(): return str(Path('/mnt/c/Users'))
    return str(Path.home())

def resize_height(p,cell,height,pose=None):
    height=float(height); p=np.asarray(p,float).copy(); c=np.asarray(cell,float).copy()
    if not np.isfinite(height) or height<10: raise ValueError('Cell height must be at least 10 Å.')
    dz=(height-c[2,2])/2; p[:,2]+=dz; c[2,2]=height
    if pose is not None:
        q=np.asarray(pose,float).copy();q[:,2]+=dz
        if np.any(q[:,2]<0) or np.any(q[:,2]>=height):raise ValueError('Molecule would be outside the resized cell.')
    return p,c,dz

def cap_edges(sy,p,cell,base_xy,ids, length=1.09):
    """Cap only cut periodic C bonds, never vacancies or pore rims.
    Reject non-carbon boundary sites instead of guessing their chemistry.
    base_xy = original supercell Cartesian xy; ids = 1-based original indices.
    """
    p=np.asarray(p,float); xy=np.asarray(base_xy,float); L=np.diag(cell)[:2]; hs=[]; origins=[]
    for idx,(e,r,orig) in enumerate(zip(sy,p,ids)):
        d=xy-xy[orig-1]; shifts=-np.rint(d/L); mic=d+shifts*L
        cut=(np.linalg.norm(mic,axis=1)>0.5)&(np.linalg.norm(mic,axis=1)<1.85)&np.any(shifts!=0,axis=1)
        if not np.any(cut):continue
        if e!='C':raise ValueError(f'Non-carbon cut-edge site {orig} ({e}); automatic H termination is not defined. Move dopant or review manually.')
        for v in mic[cut]:
            h=r+np.r_[length*v/np.linalg.norm(v),0.]; hs.append(h); origins.append(orig)
    if hs:
        h=np.asarray(hs); d=np.linalg.norm(h[:,None]-p[None,:],axis=-1)
        if d.min()<.75:raise ValueError('Proposed edge hydrogen clashes with another atom.')
        if len(h)>1:
            dh=np.linalg.norm(h[:,None]-h[None,:],axis=-1);np.fill_diagonal(dh,np.inf)
            if dh.min()<.75:raise ValueError('Proposed edge hydrogens overlap.')
        p=np.vstack([p,h])
    return list(sy)+['H']*len(hs),p,origins

def fchk_geometry(text):
    lines=text.splitlines()
    def field(name,array=False):
        pattern=r'^'+re.escape(name)+r'\s+[IR]\s+'+(r'N=\s*(\d+)\s*$' if array else r'([-+]?\d+)\s*$')
        for i,line in enumerate(lines):
            m=re.match(pattern,line)
            if m:
                n=int(m.group(1))
                if not array:return n
                v=[]
                for l in lines[i+1:]:
                    try: nums=[float(x.replace('D','E').replace('d','e')) for x in l.split()]
                    except ValueError:break
                    v.extend(nums)
                    if len(v)>=n:break
                if len(v)!=n:raise ValueError('Incomplete FCHK array: '+name)
                return np.asarray(v)
        raise ValueError('Missing FCHK field: '+name)
    n=field('Number of atoms');a=field('Atomic numbers',True);r=field('Current cartesian coordinates',True)
    if len(a)!=n or len(r)!=3*n or np.any(a!=np.round(a)) or np.any((a<1)|(a>len(ELEMENTS))):raise ValueError('Invalid FCHK atom/coordinate arrays.')
    return [ELEMENTS[int(i)-1] for i in a],r.reshape(n,3)*BOHR_A,field('Charge'),field('Multiplicity')

def rdkit_geometry(m,meta):
    if m is None or m.GetNumConformers()!=1 or not m.GetConformer().Is3D():raise ValueError('A single 3D conformer is required.')
    sy=[a.GetSymbol() for a in m.GetAtoms()];p=np.asarray(m.GetConformer().GetPositions(),float)
    if not 1<=len(sy)<=500 or not np.isfinite(p).all():raise ValueError('Invalid or oversized molecule (maximum 500 atoms).')
    if len(p)>1:
        d=np.linalg.norm(p[:,None]-p[None,:],axis=-1);np.fill_diagonal(d,np.inf)
        if d.min()<.35:raise ValueError('Overlapping molecule atoms.')
    return sy,p,dict(meta,charge_from_source=sum(a.GetFormalCharge() for a in m.GetAtoms()),multiplicity_from_source=None)

def from_smiles(smiles):
    from rdkit import Chem, rdBase
    from rdkit.Chem import AllChem
    m=Chem.MolFromSmiles(smiles.strip())
    if m is None or len(Chem.GetMolFrags(m))!=1:raise ValueError('Enter valid single-component SMILES.')
    m=Chem.AddHs(m)
    if m.GetNumAtoms()>500:raise ValueError('Maximum 500 atoms.')
    params=AllChem.ETKDGv3();params.randomSeed=20261202
    if AllChem.EmbedMolecule(m,params)!=0:raise ValueError('3D conformer generation failed.')
    canonical=Chem.MolToSmiles(Chem.RemoveHs(m));method='ETKDGv3; no energy minimization'
    return rdkit_geometry(m,{'filename':canonical,'format':'SMILES','smiles':smiles,'canonical_smiles':canonical,'seed':20261202,'rdkit_version':rdBase.rdkitVersion,'note':method,'sha256':hashlib.sha256(smiles.encode()).hexdigest()})

def pubchem(query,fetch=None):
    from rdkit import Chem
    def get(url):
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CarbonStudio/0.15'}),timeout=15) as resp:
            b=resp.read(4_000_001)
            if len(b)>4_000_000:raise ValueError('Response too large.')
            return b
    get=fetch or get;root='https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/'
    q=query.strip()
    if not q:raise ValueError('Enter a compound name or CID.')
    if q.isdecimal():cid=int(q)
    else:
        ids=json.loads(get(root+'name/'+urllib.parse.quote(q,safe='')+'/cids/JSON'))['IdentifierList']['CID']
        if len(ids)!=1:raise ValueError('Ambiguous name. Use an explicit PubChem CID: '+', '.join(map(str,ids[:12])))
        cid=ids[0]
    url=root+f'cid/{cid}/record/SDF?record_type=3d';raw=get(url);m=Chem.MolFromMolBlock(raw.decode().split('$$$$')[0],removeHs=False)
    return rdkit_geometry(m,{'filename':f'PubChem CID {cid}','format':'PubChem 3D SDF','cid':cid,'url':url,'sha256':hashlib.sha256(raw).hexdigest(),'note':'PubChem computed 3D conformer; not a DFT optimization.'})
