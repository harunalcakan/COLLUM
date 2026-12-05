"""Explicit, auditable Quantum ESPRESSO jobs. No bundled pseudopotentials or engine."""
import argparse,hashlib,json,re,shutil,subprocess,os,sys
from pathlib import Path
import numpy as np
from structure_tools import validate,read_structure,write_structure
RY_EV=13.605693122994
# Standard atomic weights for supported initial screening species (amu).
MASS={'H':1.008,'B':10.81,'C':12.011,'N':14.007,'O':15.999,'F':18.9984,'Si':28.085,'P':30.974,'S':32.06,'Cl':35.45,'Al':26.982,'Br':79.904,'I':126.904,'Ge':72.630}
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def upf_header(path):
    t=Path(path).read_text(errors='replace'); m=re.search(r'<PP_HEADER\b([^>]*)>',t,re.I|re.S)
    if not m:raise ValueError(f'{path.name}: UPF v2 header required.')
    a=dict(re.findall(r'([\w_]+)\s*=\s*["\']([^"\']*)["\']',m.group(1)));e=a.get('element','').strip();fun=a.get('functional','').strip().upper()
    if not e or not ('PBE'==fun or fun.split()==['SLA','PW','PBX','PBC']):raise ValueError(f'{path.name}: expected explicit PBE functional, got {fun!r}.')
    if not re.search(r'</UPF\s*>',t,re.I):raise ValueError(f'{path.name}: incomplete UPF file.')
    return e,fun

def prepare(dest,sy,p,c,pseudo_dir,ecutwfc,ecutrho,kmesh,calculation='relax',dispersion=False,spin=False,source='user',isolation='2D'):
    p,c=validate(sy,p,c);dest=Path(dest);pseudo_dir=Path(pseudo_dir);sp=list(dict.fromkeys(sy));kmesh=tuple(kmesh)
    if calculation not in ('scf','relax','vc-relax') or isolation not in ('2D','none'):raise ValueError('Unsupported calculation or isolation.')
    if not np.isfinite([ecutwfc,ecutrho]).all() or not 0<ecutwfc<=ecutrho or len(kmesh)!=2 or any(not isinstance(k,int) or k<1 for k in kmesh):raise ValueError('Invalid cutoffs or k mesh.')
    if any(e not in MASS for e in sp):raise ValueError('Unsupported QE species: '+', '.join(e for e in sp if e not in MASS))
    if not np.allclose(c[:2,2],0,atol=1e-6) or not np.allclose(c[2,:2],0,atol=1e-6) or c[2,2]<15:raise ValueError('Expected xy slab and z height >=15 A.')
    if isolation=='2D' and (c[2,2]<=2*np.ptp(p[:,2]) or not np.allclose((p[:,2].min()+p[:,2].max())/2,c[2,2]/2,atol=1e-5)):
        raise ValueError('2D cutoff: center slab in z and use cell height > twice thickness.')
    if calculation=='vc-relax' and isolation!='2D':raise ValueError('vc-relax requires 2D isolation in this workflow.')
    files={e:[] for e in sp}
    for path in sorted(pseudo_dir.iterdir()):
        if path.suffix.lower()!='.upf' or not path.is_file():continue
        try:e,fun=upf_header(path)
        except ValueError:continue
        if e in files:files[e].append(path)
    for e,paths in files.items():
        if len(paths)!=1:raise ValueError(f'{e}: expected exactly one PBE UPF in selected directory, found {len(paths)}.')
    dest.mkdir(parents=True,exist_ok=False);(dest/'pseudo').mkdir();(dest/'tmp').mkdir();write_structure(dest,sy,p,c);pseudos={}
    for e in sp:
        path=files[e][0];out=dest/'pseudo'/f'{e}.UPF';shutil.copy2(path,out);pseudos[e]={'original_name':path.name,'file':f'pseudo/{e}.UPF','sha256':digest(out)}
    vec=lambda v:' '.join(f'{x:.10f}' for x in v)
    txt=f"&CONTROL\n calculation='{calculation}', prefix='grs', pseudo_dir='./pseudo', outdir='./tmp', tprnfor=.true., tstress=.true., etot_conv_thr=1.0d-5, forc_conv_thr=1.0d-4, nstep=200,\n/\n&SYSTEM\n ibrav=0, nat={len(sy)}, ntyp={len(sp)}, ecutwfc={ecutwfc}, ecutrho={ecutrho}, input_dft='PBE', occupations='smearing', smearing='mv', degauss=0.01, nosym=.true.,\n"
    if isolation=='2D':txt+=" assume_isolated='2D',\n"
    if dispersion:txt+=" vdw_corr='grimme-d3', dftd3_version=4,\n"
    if spin:txt+=' nspin=2, '+', '.join(f'starting_magnetization({i+1})=0.1' for i in range(len(sp)))+',\n'
    txt+="/\n&ELECTRONS\n conv_thr=1.0d-8, mixing_beta=0.3, electron_maxstep=200,\n/\n"
    if calculation!='scf':txt+="&IONS\n ion_dynamics='bfgs',\n/\n"
    if calculation=='vc-relax':txt+="&CELL\n cell_dynamics='bfgs', cell_dofree='2Dxy', press_conv_thr=0.5,\n/\n"
    txt+='ATOMIC_SPECIES\n'+''.join(f'{e} {MASS[e]} {e}.UPF\n' for e in sp)+'CELL_PARAMETERS angstrom\n'+''.join(vec(v)+'\n' for v in c)+'ATOMIC_POSITIONS angstrom\n'+''.join(e+' '+vec(v)+'\n' for e,v in zip(sy,p))+f'K_POINTS automatic\n{kmesh[0]} {kmesh[1]} 1 0 0 0\n'
    (dest/'qe.in').write_text(txt);meta={'status':'PREPARED_NOT_RUN','source':source,'calculation':calculation,'atom_count':len(sy),'pseudos':pseudos,'input_sha256':digest(dest/'qe.in'),'ecutwfc_Ry':ecutwfc,'ecutrho_Ry':ecutrho,'kmesh':list(kmesh),'dispersion_D3_BJ':dispersion,'spin_polarized':spin,'isolation':isolation,'warning':'Starting settings; convergence, spin and structural stability must be independently verified.'};(dest/'job.json').write_text(json.dumps(meta,indent=2)+'\n');return meta

def summarize(text,calculation,returncode=None):
    energies=[float(v.replace('D','E').replace('d','e')) for v in re.findall(r'!\s+total energy\s*=\s*([-+\d.EeDd]+)\s+Ry',text)]
    forces=[float(v.replace('D','E').replace('d','e')) for v in re.findall(r'Total force\s*=\s*([-+\d.EeDd]+)',text)]
    done='JOB DONE.' in text;bad=bool(re.search(r'convergence NOT achieved|Error in routine|Maximum CPU time exceeded|maximum number of steps',text,re.I));# End of geometry optimization alone does not prove convergence.
    ionic=bool(re.search(r'bfgs converged in',text,re.I))
    electronic=bool(re.search(r'convergence has been achieved',text,re.I))
    status='COMPLETE_CONVERGENCE_REPORTED' if done and not bad and energies and electronic and (calculation=='scf' or ionic) and returncode in (None,0) else 'FAILED_OR_UNCONFIRMED'
    return {'status':status,'job_done':done,'electronic_convergence_reported':electronic,'ionic_convergence_reported':ionic,'energy_Ry':energies[-1] if energies else None,'energy_eV':energies[-1]*RY_EV if energies else None,'total_force_Ry_per_bohr':forces[-1] if forces else None,'energy_history_Ry':energies,'returncode':returncode}

def run(dest,exe='pw.x',threads=1):
    dest=Path(dest).resolve();meta=json.loads((dest/'job.json').read_text());exe=shutil.which(exe) or (str(Path(exe).resolve()) if Path(exe).is_file() else None)
    if not exe:raise ValueError('pw.x not found; install Quantum ESPRESSO first.')
    if threads<1:raise ValueError('Threads must be positive.')
    if digest(dest/'qe.in')!=meta['input_sha256'] or any(digest(dest/v['file'])!=v['sha256'] for v in meta['pseudos'].values()):raise ValueError('Job input or pseudopotential modified; prepare a new job.')
    cmd=[exe,'-in','qe.in'];env=dict(os.environ,OMP_NUM_THREADS=str(threads));
    with (dest/'qe.out').open('x') as out:
        (dest/'execution.json').write_text(json.dumps({'argv':cmd,'OMP_NUM_THREADS':threads,'status':'STARTED'},indent=2)+'\n');p=subprocess.run(cmd,cwd=dest,stdout=out,stderr=subprocess.STDOUT,env=env)
    result=summarize((dest/'qe.out').read_text(errors='replace'),meta['calculation'],p.returncode)
    (dest/'execution.json').write_text(json.dumps({'argv':cmd,'OMP_NUM_THREADS':threads,'status':'EXITED','returncode':p.returncode},indent=2)+'\n')
    if result['status']=='COMPLETE_CONVERGENCE_REPORTED':
        try:
            from ase.io import read,write
            a=read(str(dest/'qe.out'),format='espresso-out',index=-1);write(str(dest/'optimized.xyz'),a,format='extxyz');result['final_geometry']='optimized.xyz'
        except Exception as e:result['final_geometry_error']=str(e)
    (dest/'result.json').write_text(json.dumps(result,indent=2)+'\n');return result

def main():
    ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='action',required=True);p=sub.add_parser('run');p.add_argument('job');p.add_argument('--exe',default='pw.x');p.add_argument('--threads',type=int,default=1);p=sub.add_parser('inspect');p.add_argument('job');p=sub.add_parser('prepare');p.add_argument('structure');p.add_argument('job');p.add_argument('--pseudo-dir',required=True);p.add_argument('--ecutwfc',type=float,required=True);p.add_argument('--ecutrho',type=float,required=True);p.add_argument('--kmesh',nargs=2,type=int,required=True);p.add_argument('--calculation',choices=['scf','relax','vc-relax'],default='relax');p.add_argument('--d3',action='store_true');p.add_argument('--spin',action='store_true');p.add_argument('--isolation',choices=['2D','none'],default='2D');a=ap.parse_args()
    try:
        if a.action=='run':r=run(a.job,a.exe,a.threads)
        elif a.action=='inspect':
            d=Path(a.job);execution=json.loads((d/'execution.json').read_text()) if (d/'execution.json').exists() else {};r=summarize((d/'qe.out').read_text(errors='replace'),json.loads((d/'job.json').read_text())['calculation'],execution.get('returncode'));
            if execution.get('status')!='EXITED':r['status']='FAILED_OR_UNCONFIRMED'
        else:
            sy,p,c=read_structure(a.structure);r=prepare(a.job,sy,p,c,a.pseudo_dir,a.ecutwfc,a.ecutrho,a.kmesh,a.calculation,a.d3,a.spin,str(Path(a.structure).resolve()),a.isolation)
        print(json.dumps(r,indent=2));return 1 if r['status']=='FAILED_OR_UNCONFIRMED' else 0
    except Exception as e:print(f'Error: {e}',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
