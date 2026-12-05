"""Publication checks for rc4: reindexing, stochastic failures, geometry descriptors,
combined workflow, catalog performance and export. Outputs are not physical predictions.
Run from the source directory: python review_validation_rc4.py --out review_rc4
"""
import argparse, csv, json, itertools, hashlib, sys, platform, time, statistics, tracemalloc, tempfile, resource, zipfile
from pathlib import Path
from collections import Counter
import numpy as np
import grs_builder as g, material_library as ml, defect_tools as dt
from test_defects_rc2 import surface
from release_tools import catalog_zip
from molecule_io import molecule, place, quality, export_bundle

def write(out,name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True,type=Path);a=ap.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=False)
    rows=[]
    x,L,_=g.supercell(*ml.reference('Graphsene')[:3],2,3);n=len(x)
    for tol in (.005,.02,.06):
        base=set(map(tuple,g.operations(x,L,tol)))
        for k in range(n):
            order=np.arange(n);order[0],order[k]=order[k],order[0];inv=np.argsort(order);ops=g.operations(x[order],L,tol);restored={tuple(order[q[inv]]) for q in ops};assert restored==base
            rows.append(dict(tolerance_A=tol,first_site=k+1,operations=len(ops),orbits=len(list(g.enumerate_models(n,ops,'BN'))),same_permutation_set=True))
    write(out,'reindexing.csv',rows);print('Reindexing',len(rows),flush=True)
    rows=[]
    for name in ml.MATERIALS:
        for mode,kw in [('random_vacancies',dict(percent=5)),('random_pores',dict(count=3,radius=1.8))]:
            for seed in range(50):
                ed=surface(name,4,4); row=dict(material=name,mode=mode,seed=seed,initial=len(ed.sy),removed='',components='',isolated='',screen_pass=False,reason='',removed_ids='',centers_A='')
                try:
                    idx,r=dt.plan(ed,mode,seed=seed,**kw);v=r['after'];row.update(removed=len(idx),components=v['graph_components'],isolated=v['isolated_sites'],screen_pass=r['screen_pass'],reason='' if r['screen_pass'] else 'geometric screen',removed_ids=json.dumps(r['removed_original_ids']),centers_A=json.dumps(r['parameters'].get('centers_A',[])))
                    if r['screen_pass']:dt.apply_plan(ed,idx,r)
                    else:
                        old=dt.fingerprint(ed)
                        try:dt.apply_plan(ed,idx,r);raise AssertionError('invalid geometry accepted')
                        except ValueError:assert dt.fingerprint(ed)==old
                except ValueError as e:row['reason']=str(e)
                rows.append(row)
    write(out,'stochastic_trials.csv',rows);print('Stochastic',sum(r['screen_pass'] for r in rows),len(rows),flush=True)
    rows=[]
    for name in ml.MATERIALS:
        x,L,_,src=ml.reference(name);r=x*L;delta=g.mic(r[None,:,:]-r[:,None,:],L);d=np.linalg.norm(delta,axis=-1);adj=(d>.5)&(d<1.75);angles=[]
        for i in range(len(r)):
            for j,k in itertools.combinations(np.flatnonzero(adj[i]),2):
                u,v=delta[i,j],delta[i,k];angles.append(float(np.degrees(np.arccos(np.clip(u@v/(np.linalg.norm(u)*np.linalg.norm(v)),-1,1)))))
        ops=g.operations(x,L,.06);qc=g.qc(x,L);rows.append(dict(material=name,sites=len(x),a_A=L[0],b_A=L[1],density_A2=len(x)/np.prod(L),bond_min_A=qc['bond_min_A'],bond_max_A=qc['bond_max_A'],angle_min_deg=min(angles),angle_max_deg=max(angles),angles_deg=json.dumps(sorted(set(round(v,3) for v in angles))),site_orbits=len(list(g.enumerate_models(len(x),ops,'B'))),faces=json.dumps(ml.ring_counts(x,L,name)),source=src))
    write(out,'reference_geometry.csv',rows);print('Geometry',len(rows),flush=True)
    # Parallel branches, not sequential chemical transformations; same molecule/height within each lattice.
    sy,r,meta=molecule(Path(__file__).parent/'examples/5_fluorouracil.xyz');orig=np.linalg.norm(r[:,None]-r[None,:],axis=-1);rows=[]
    for name in ml.MATERIALS:
        for mode in ('pristine','BN','grid_pores'):
            ed=surface(name,4,4);removed=0;mult=None;cfg=[]
            if mode=='BN':
                x,L,_=g.supercell(*ml.reference(name)[:3],4,4);cfg,mult=next(g.enumerate_models(len(x),g.operations(x,L,.06),'BN'))
                for e,i in cfg:ed.sy[i]=e
            elif mode=='grid_pores':
                i,rec=dt.plan(ed,mode,grid=(2,2),radius=1.8);dt.apply_plan(ed,i,rec);removed=len(i)
            L=np.diag(ed.cell);center=[L[0]/2,L[1]/2,14.];q=place(r,center,[0,0,0]);qc=quality(ed.p,q,ed.cell);assert qc['screen_pass'];error=float(np.max(abs(np.linalg.norm(q[:,None]-q[None,:],axis=-1)-orig)))
            export_bundle(out/'workflow'/name/mode,ed.sy+sy,np.vstack([ed.p,q]),ed.cell,dict(material=name,branch=mode,reference=ed.source,surface_atom_count=len(ed.sy),surface_original_indices=ed.ids,configuration=[[e,j+1] for e,j in cfg],orbit_size=mult,defect_history=ed.log,molecule=meta,centroid_A=center,rotation_deg=[0,0,0],contact_check=qc),['xyz','cif','vasp'])
            rows.append(dict(material=name,branch=mode,surface_atoms=len(ed.sy),removed=removed,BN_orbit_size=mult,contact_A=qc['minimum_surface_distance_A'],image_distance_A=qc['minimum_molecule_image_distance_A'],max_internal_error_A=error,screen_pass=qc['screen_pass']))
    write(out,'workflow.csv',rows);print('Workflow',len(rows),flush=True)
    rows=[]
    for name in ml.MATERIALS:
        for nx,ny in ((1,1),(2,2),(2,3),(4,4)):
            ref=ml.reference(name);ml.build_catalog(ref,name,nx,ny,'BN');times=[]
            for trial in range(5):
                t=time.perf_counter();x,L,sites,src,qc,rings,models=ml.build_catalog(ref,name,nx,ny,'BN');times.append(time.perf_counter()-t)
            tracemalloc.start();ml.build_catalog(ref,name,nx,ny,'BN');_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
            rows.append(dict(material=name,repeat_a=nx,repeat_b=ny,atoms=len(x),raw=len(x)*(len(x)-1),unique=len(models),orbit_total=sum(m for _,m in models),median_s=statistics.median(times),min_s=min(times),max_s=max(times),samples_s=';'.join(f'{t:.9f}' for t in times),python_peak_MiB=peak/1048576))
    write(out,'benchmark.csv',rows);print('Benchmark',len(rows)*5,flush=True)
    rows=[]
    for name,nx,ny in [('Graphsene',2,3),('Graphsene',4,4)]:
        x,L,sites,src,qc,rings,models=ml.build_catalog(ml.reference(name),name,nx,ny,'BN');times=[]
        for trial in range(3):
            with tempfile.TemporaryDirectory() as tmp:
                t=time.perf_counter();z=catalog_zip(Path(tmp)/'catalog.zip',(x,L,sites,20,src),models,name,'BN',formats=('xyz',));times.append(time.perf_counter()-t);size=z.stat().st_size
                with zipfile.ZipFile(z) as ar:assert ar.testzip() is None and json.loads(ar.read('catalog.json'))['count']==len(models)
        rows.append(dict(material=name,nx=nx,ny=ny,sites=len(x),models=len(models),median_s=statistics.median(times),min_s=min(times),max_s=max(times),samples_s=';'.join(map(str,times)),archive_bytes=size,formats='XYZ+JSON',note='Export-only, excludes generation; temporary local storage'))
    write(out,'export_benchmark.csv',rows)
    (out/'environment.json').write_text(json.dumps(dict(python=sys.version,platform=platform.platform(),numpy=np.__version__,peak_process_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,scope='Linux development process high water mark for all checks; not per-case RSS',source_sha256={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ('grs_builder.py','material_library.py','defect_tools.py')}),indent=2));print('DONE',flush=True)
if __name__=='__main__':main()
