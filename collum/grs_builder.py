#!/usr/bin/env python3
"""Graphsene rectangular-cell substitution enumerator (not a DFT optimizer)."""
import argparse, csv, hashlib, itertools, json, math, sys
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.spatial import cKDTree

VERSION='0.4.0'
DOI='10.1038/s41598-024-59756-3'
# Fig. 1b digitization: symmetrized ball centers, x/y scales calibrated separately.
# x origin = symmetry axis; y origin = top C1-C1 bond. Half-cell centering.
# These are reconstructed, NOT author-supplied relaxed coordinates.
SEED=[(23,0,'C1'),(96.5,19.5,'C3'),(51.5,31,'C2'),(108.5,59,'C2'),(63.5,70.5,'C3')]

def reference(reference_kind='historical'):
    # Preserve historical results and IDs; projected coordinates are opt-in.
    if reference_kind not in ('historical','projected'):
        raise ValueError('Unknown Graphsene reference.')
    seed=list(SEED)
    if reference_kind=='projected':
        for i,j in ((1,4),(2,3)):
            correction=(160.5-seed[i][0]-seed[j][0])/2
            for k in (i,j):
                x,y,t=seed[k]; seed[k]=(x+correction,y,t)
    rows=[(sign*x,y,t) for x,y,t in seed for sign in (-1,1)]
    rows += [(x+160.5,y+90,t) for x,y,t in rows[:10]]
    xy=np.array([[(x/321)%1,(y/180)%1] for x,y,_ in rows])
    return xy, np.array([10.07,6.40]), [t for _,_,t in rows], ('SYMMETRY_PROJECTED_FIGURE_1B_UNRELAXED' if reference_kind=='projected' else 'FIGURE_1B_RECONSTRUCTION_UNRELAXED')

def read_reference(path):
    try:
        from ase.io import read
    except ImportError: raise ValueError('External CIF/POSCAR requires ASE: pip install ase')
    a=read(str(path)); cell=np.asarray(a.cell); lens=np.linalg.norm(cell,axis=1)
    if len(a)!=20 or set(a.get_chemical_symbols())!={'C'}:
        raise ValueError('External input must be a pristine 20-carbon rectangular conventional cell (not primitive).')
    if not np.allclose(cell@cell.T,np.diag(lens**2),atol=1e-5): raise ValueError('Orthogonal cell required.')
    # Match axes to the 10.07 x 6.40 A conventional cell; no silent swap.
    if np.max(np.abs(lens[:2]/[10.07,6.40]-1))>0.12: raise ValueError('Expected a~10.07, b~6.40 A; check cell axes.')
    f=a.get_scaled_positions(wrap=True); z=f[:,2]*lens[2]
    if np.ptp(z)>0.1: raise ValueError('Pristine sheet must be planar and must not cross z boundary.')
    return f[:,:2]%1,lens[:2],['unassigned']*20,'EXTERNAL_USER_SUPPLIED_NOT_INDEPENDENTLY_VERIFIED'

def mic(delta, lengths):
    return delta-np.rint(delta/lengths)*lengths

def qc(xy,L):
    r=xy*L; d=np.linalg.norm(mic(r[:,None,:]-r[None,:,:],L),axis=-1)
    np.fill_diagonal(d,np.inf)
    deg=(d<1.75).sum(axis=1); bonds=d[np.triu(d<1.75,1)]
    if np.min(d)<1.1 or not np.all(deg==3): raise ValueError(f'Pristine connectivity QC failed: degree counts {np.unique(deg,return_counts=True)}')
    return {'atom_count':len(xy),'all_carbon_degree_3':True,'bond_min_A':float(bonds.min()),'bond_max_A':float(bonds.max()),'bond_count':len(bonds),'bond_cutoff_A':1.75,'min_pair_A':float(d.min())}

def ring_qc(xy,L,expected="graphsene"):
    # Half-edge face traversal in the periodic planar embedding.
    r=xy*L; delta=mic(r[None,:,:]-r[:,None,:],L); d=np.linalg.norm(delta,axis=-1)
    adj=[sorted(np.flatnonzero((d[i]>0.1)&(d[i]<1.75)),key=lambda j: np.arctan2(delta[i,j,1],delta[i,j,0])) for i in range(len(r))]
    seen=set(); faces=Counter()
    for i in range(len(r)):
        for j in adj[i]:
            if (i,j) in seen: continue
            start=(i,j); edge=start; k=0; winding=np.zeros(2)
            while edge not in seen:
                seen.add(edge); a,b=edge; k+=1; winding+=delta[a,b]
                edge=(b,adj[b][(adj[b].index(a)-1)%len(adj[b])])
            if edge!=start or np.linalg.norm(winding)>1e-5: raise ValueError('Ring QC: invalid or noncontractible face')
            faces[k]+=1
    if expected=="graphsene":expected={4:len(r)//5,5:len(r)//5,12:len(r)//10}
    if expected is not None and dict(faces)!=expected: raise ValueError(f'Ring QC failed: {dict(faces)} != {expected}')
    return dict(sorted(faces.items()))

def supercell(xy,L,sites,nx,ny):
    rows=[]; labels=[]
    for i,j in itertools.product(range(nx),range(ny)):
        rows.extend((xy+[i,j])/[nx,ny]); labels.extend(sites)
    return np.array(rows),L*[nx,ny],labels

def translation_radius(delta):
    """Smallest enclosing circle radius of Cartesian displacement vectors.
    Candidate centers are supported by at most three convex-hull vertices.
    """
    from scipy.spatial import ConvexHull, QhullError
    p=np.unique(np.round(delta,12),axis=0)
    if len(p)==1:return 0.
    if len(p)>2:
        try:p=p[ConvexHull(p).vertices]
        except QhullError:
            return float(np.linalg.norm(p[:,None]-p[None,:],axis=-1).max()/2)
    best=np.inf
    def check(c):
        nonlocal best
        best=min(best,float(np.linalg.norm(p-c,axis=1).max()))
    for u,v in itertools.combinations(p,2):check((u+v)/2)
    for u,v,w in itertools.combinations(p,3):
        A=2*np.stack([v-u,w-u]);rhs=np.array([v@v-u@u,w@w-u@u])
        if abs(np.linalg.det(A))>1e-14:check(np.linalg.solve(A,rhs))
    return best

def operations(xy,L,tol):
    # Rectangular metric, candidate window 2*tol, then minimax translation.
    # Unambiguous matching requires 4*tol < minimum site separation.
    r=(np.asarray(xy)%1)*L; r=np.where(r>=L,0,r);tree=cKDTree(r,boxsize=L);found=set()
    if not np.isfinite(tol) or tol<=0:raise ValueError('Positive finite symmetry tolerance required.')
    nearest=tree.query(r,k=2)[0][:,1].min()
    if 4*tol>=nearest:raise ValueError('Symmetry tolerance too large for unambiguous matching.')
    anchor=int(np.lexsort((r[:,1],r[:,0]))[0])
    matrices=[np.diag([a,b]) for a,b in itertools.product((-1,1),repeat=2)]
    if abs(L[0]-L[1])<1e-8: matrices += [m@np.array([[0,1],[1,0]]) for m in matrices[:]]
    for m in matrices:
        p=r@m.T
        for target in r:
            v=(p+target-p[anchor])%L;v=np.where(v>=L,0,v)
            distances,idx=tree.query(v)
            if distances.max()>2*tol+1e-9 or len(set(idx))!=len(r):continue
            key=tuple(map(int,idx))
            if key in found:continue
            if distances.max()<=tol+1e-9 or translation_radius(mic(r[idx]-v,L))<=tol+1e-9:found.add(key)
    if not found:raise ValueError('No valid symmetry operations')
    for p in found:
        for q in found:
            if tuple(p[i] for i in q) not in found:raise ValueError('Approximate symmetry not closed: lower --symtol or check coordinates.')
    return np.array(sorted(found),dtype=int)

def orbit(cfg,ops):
    return {tuple(sorted((e,int(p[i])) for e,i in cfg)) for p in ops}

def enumerate_models(n,ops,family):
    if family=='pristine': yield (),1; return
    if family in ('B','N'): candidates=(((family,i),) for i in range(n))
    elif family in ('BB','NN'): candidates=(((family[0],i),(family[0],j)) for i,j in itertools.combinations(range(n),2))
    elif family=='BN': candidates=((('B',i),('N',j)) for i,j in itertools.permutations(range(n),2))
    else: raise ValueError(f'Unknown family {family}')
    seen=set()
    for cfg in candidates:
        if cfg in seen: continue
        o=orbit(cfg,ops); seen.update(o); yield min(o),len(o)

def write_files(folder,xy,L,z,symbols,kmesh,source):
    folder.mkdir(parents=True,exist_ok=False)
    species=[e for e in ('C','B','N') if e in symbols]; n=len(symbols)
    pos=np.c_[xy*L,np.full(n,z/2)]; frac=np.c_[xy,np.full(n,0.5)]
    with (folder/'structure.cif').open('w') as f:
        f.write(f'# {source}; UNRELAXED substitutions\ndata_GrS\n_cell_length_a {L[0]:.9f}\n_cell_length_b {L[1]:.9f}\n_cell_length_c {z:.9f}\n_cell_angle_alpha 90\n_cell_angle_beta 90\n_cell_angle_gamma 90\n_space_group_name_H-M_alt \'P 1\'\nloop_\n_space_group_symop_operation_xyz\n\'x,y,z\'\nloop_\n_atom_site_label\n_atom_site_type_symbol\n_atom_site_fract_x\n_atom_site_fract_y\n_atom_site_fract_z\n')
        for i,(e,p) in enumerate(zip(symbols,frac)): f.write(f'{e}{i+1} {e} '+ ' '.join(f'{v:.9f}' for v in p)+'\n')
    with (folder/'structure.xyz').open('w') as f:
        f.write(f'{n}\nLattice="{L[0]:.9f} 0 0 0 {L[1]:.9f} 0 0 0 {z:.9f}" Properties=species:S:1:pos:R:3 pbc="T T T"\n')
        for e,p in zip(symbols,pos): f.write(e+' '+' '.join(f'{v:.9f}' for v in p)+'\n')
    with (folder/'POSCAR').open('w') as f:
        f.write(f'GrS | {source} | unrelaxed\n1.0\n{L[0]:.9f} 0 0\n0 {L[1]:.9f} 0\n0 0 {z:.9f}\n'+' '.join(species)+'\n'+' '.join(str(symbols.count(e)) for e in species)+'\nDirect\n')
        for e in species:
            for s,p in zip(symbols,frac):
                if s==e: f.write(' '.join(f'{v:.9f}' for v in p)+'\n')
    # Explicit placeholders: not runnable until compatible PBE UPFs are supplied.
    mass={'C':12.011,'B':10.81,'N':14.007}; odd=sum({'C':4,'B':3,'N':5}[s] for s in symbols)%2
    with (folder/'qe_relax.in').open('w') as f:
        f.write("! TEMPLATE: replace UPF names, converge cutoffs, k mesh, vacuum and spin.\n&CONTROL\n calculation='relax', prefix='grs', pseudo_dir='./pseudo', outdir='./tmp', tprnfor=.true., tstress=.true., forc_conv_thr=1.0d-4,\n/\n&SYSTEM\n ibrav=0, nat="+str(n)+', ntyp='+str(len(species))+", ecutwfc=60, ecutrho=480, occupations='smearing', smearing='mv', degauss=0.01, input_dft='PBE', vdw_corr='grimme-d3',\n")
        if odd: f.write(' nspin=2, '+', '.join(f'starting_magnetization({i+1})=0.1' for i in range(len(species)))+',\n')
        f.write('/\n&ELECTRONS\n conv_thr=1.0d-8, mixing_beta=0.3,\n/\n&IONS\n ion_dynamics=\'bfgs\',\n/\nATOMIC_SPECIES\n')
        for e in species: f.write(f'{e} {mass[e]} REPLACE_{e}_PBE.UPF\n')
        f.write(f'CELL_PARAMETERS angstrom\n{L[0]:.9f} 0 0\n0 {L[1]:.9f} 0\n0 0 {z:.9f}\nATOMIC_POSITIONS crystal\n')
        for e,p in zip(symbols,frac): f.write(e+' '+' '.join(f'{v:.9f}' for v in p)+'\n')
        f.write(f'K_POINTS automatic\n{kmesh[0]} {kmesh[1]} 1 0 0 0\n')

def plot(folder,xy,L,rows):
    try:
        import matplotlib; matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.collections import LineCollection
    except ImportError: return
    examples=[]
    for family in ['pristine','B','N','BB','NN','BN']:
        matches=[r for r in rows if r['family']==family];
        if matches: examples.append(matches[0] if family in ['pristine','B','N'] else min(matches,key=lambda x:float(x['pair_distance_A'])))
    fig,axes=plt.subplots(2,3,figsize=(11,7),layout='constrained'); pos=xy*L
    for ax,r in zip(axes.flat,examples):
        # Recenter only the visualization so a nearest pair is not split by PBC.
        cfg=r['_cfg']; shift=L/2-pos[cfg[0][1]] if cfg else np.zeros(2)
        shown=(pos+shift)%L; segments=[]
        for i,j in itertools.combinations(range(len(xy)),2):
            d=mic(shown[j]-shown[i],L)
            if np.linalg.norm(d)<1.75:
                segments.append([shown[i],shown[i]+d]); segments.append([shown[j],shown[j]-d])
        ax.add_collection(LineCollection(segments,colors='#8d939b',linewidths=.8)); ax.scatter(*shown.T,s=13,c='#414b58',zorder=2)
        for e,i in cfg: ax.scatter(*shown[i],s=48,c={'B':'#df7b31','N':'#2671c2'}[e],edgecolor='white',linewidth=.6,zorder=3)
        ax.set(xlim=(0,L[0]),ylim=(0,L[1]),aspect='equal',title=r['family']+' | '+r['id'],xlabel='x (Å)',ylabel='y (Å)')
    for ax in axes.flat[len(examples):]: ax.axis('off')
    fig.suptitle('Graphsene — unrelaxed substitution models (C gray, B orange, N blue)'); fig.savefig(folder/'preview.png',dpi=180); plt.close(fig)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input',type=Path,help='Optional ASE-readable pristine rectangular 20-C file')
    ap.add_argument('--reference',choices=('historical','projected'),default='historical',help='Built-in reconstruction; projected is unrelaxed')
    ap.add_argument('--nx',type=int,default=2); ap.add_argument('--ny',type=int,default=3)
    ap.add_argument('--vacuum',type=float,default=20,help='Cell height in Å for planar sheet')
    ap.add_argument('--symtol',type=float,default=0.06,help='In-plane symmetry mapping tolerance Å')
    ap.add_argument('--families',default='pristine,B,N,BB,NN,BN')
    ap.add_argument('--out',type=Path,default=Path('grs_output')); ap.add_argument('--catalog-only',action='store_true'); ap.add_argument('--max-distance',type=float,default=None,help='Filter pairs by minimum-image distance Å (optional)')
    ap.add_argument('--export-ids',help='Comma-separated catalog IDs to export; catalog still complete')
    a=ap.parse_args()
    if not (1<=a.nx<=6 and 1<=a.ny<=6 and a.nx*a.ny<=16): ap.error('Choose 1–6 repeats per axis, product <=16 (pair enumeration safety limit).')
    if a.vacuum<15 or not (0<a.symtol<=0.15) or (a.max_distance is not None and a.max_distance<=0): ap.error('vacuum >=15 Å, symtol (0,0.15], pair distance >0')
    if a.catalog_only and a.export_ids: ap.error('--catalog-only and --export-ids are mutually exclusive')
    if a.input and a.reference!='historical': ap.error('--input and --reference projected are mutually exclusive')
    xy,L,sites,src=read_reference(a.input) if a.input else reference(a.reference); baseqc=qc(xy,L)
    # Ring test on a 2x3-or-larger cell avoids degenerate minimum-image faces in small cells.
    testxy,testL,_=supercell(xy,L,sites,max(2,a.nx),max(3,a.ny)); ringdata=ring_qc(testxy,testL)
    xy,L,sites=supercell(xy,L,sites,a.nx,a.ny); qcdata=qc(xy,L); ops=operations(xy,L,a.symtol)
    if any(sites[i]!=sites[j] for p in ops for i,j in enumerate(p)): raise ValueError('Site label inconsistent with detected symmetry')
    if a.input:
        # Assign neutral orbit labels for external files: no unsupported C1/C2/C3 mapping.
        sites=['']*len(xy)
        for k,(cfg,_) in enumerate(enumerate_models(len(xy),ops,'B'),1):
            for c in orbit(cfg,ops): sites[c[0][1]]=f'orbit_{k}' 
    from symmetry_validation import burnside
    independent=burnside(ops)
    n=len(xy); kmesh=(max(1,math.ceil(8/a.nx)),max(1,math.ceil(12/a.ny)))
    fams=list(dict.fromkeys(a.families.split(','))); rows=[]; raw={}; counts={}
    for fam in fams:
        total=0; count=0; included=0
        for cfg,deg in enumerate_models(n,ops,fam):
            total+=deg; count+=1
            distance=float(np.linalg.norm(mic((xy[cfg[0][1]]-xy[cfg[1][1]])*L,L))) if len(cfg)==2 else None
            if distance is not None and a.max_distance is not None and distance>a.max_distance: continue
            included+=1; modelid=f'{fam}_{count:04d}'; label='single' if len(cfg)==1 else ('nearest_bond' if distance is not None and distance<1.75 else 'nonbonded_pair' if distance is not None else 'none')
            rows.append({'id':modelid,'family':fam,'atom_count':n,'dopant_at_percent':100*len(cfg)/n,'site_labels':';'.join(f'{e}:{sites[i]}' for e,i in cfg),'indices_1based':';'.join(f'{e}:{i+1}' for e,i in cfg),'pair_distance_A':f'{distance:.6f}' if distance is not None else '', 'pair_class':label,'orbit_size':deg,'source':src,'_cfg':cfg})
        expected={'pristine':1,'B':n,'N':n,'BB':n*(n-1)//2,'NN':n*(n-1)//2,'BN':n*(n-1)}[fam]
        if count!=independent[fam]: raise RuntimeError(f'Burnside count mismatch: {fam}')
        if total!=expected: raise RuntimeError(f'Orbit coverage error {fam}: {total} != {expected}')
        raw[fam]=total; counts[fam]={'unique_before_filter':count,'included':included}
    chosen=set(a.export_ids.split(',')) if a.export_ids else None
    if chosen is not None and chosen-set(r['id'] for r in rows): ap.error('Unknown export IDs: '+str(chosen-set(r['id'] for r in rows)))
    a.out.mkdir(parents=True,exist_ok=False)
    fields=[k for k in rows[0] if k!='_cfg'] if rows else ['id','family']
    with (a.out/'catalog.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    exported=0
    for r in rows:
        if a.catalog_only or (chosen is not None and r['id'] not in chosen): continue
        sy=['C']*n
        for e,i in r['_cfg']: sy[i]=e
        write_files(a.out/'models'/r['id'],xy,L,a.vacuum,sy,kmesh,src); exported+=1
        (a.out/'models'/r['id']/'metadata.json').write_text(json.dumps({k:v for k,v in r.items() if k!='_cfg'},indent=2)+'\n')
    with (a.out/'atom_index.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['index_1based','site','fractional_x','fractional_y']); w.writerows((i+1,sites[i],*p) for i,p in enumerate(xy))
    summary={'version':VERSION,'reference_doi':DOI,'reference_source':src,'external_input_sha256':hashlib.sha256(a.input.read_bytes()).hexdigest() if a.input else None,'status':'UNRELAXED_NOT_DFT_VALIDATED','rectangular_repeats':[a.nx,a.ny],'cell_A':[float(L[0]),float(L[1]),a.vacuum],'base_qc':baseqc,'supercell_qc':qcdata,'ring_qc':{'test_repeats':[max(2,a.nx),max(3,a.ny)],'face_counts':ringdata},'symmetry_operation_count':len(ops),'symmetry_tolerance_A':a.symtol,'burnside_unique_counts':independent,'raw_configuration_counts':raw,'unique_configuration_counts':counts,'exported':exported,'qe_kmesh_initial_guess':[*kmesh,1],'distance_filter_A':a.max_distance,'limitations':['Geometry-only QC, not energetic or dynamical stability','Only supercell-compatible rectangular in-plane symmetries','QE input template requires PBE UPFs, cutoff/k-point/vacuum/spin convergence; even-electron spin tests also needed']}
    (a.out/'run_summary.json').write_text(json.dumps(summary,indent=2)+'\n'); plot(a.out,xy,L,rows)
    print(json.dumps(summary,indent=2)); return 0

if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,FileExistsError) as e: sys.exit('ERROR: '+str(e))
