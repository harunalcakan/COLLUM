"""Record measured development benchmark, not a DFT or viewer benchmark."""
import csv, time, tracemalloc, platform, sys
import material_library as ml
from pathlib import Path
rows=[]
for name in ml.MATERIALS:
 for nx,ny in ((1,1),(2,2),(2,3)):
    ref=ml.reference(name);tracemalloc.start();t=time.perf_counter();x,L,sites,src,qc,rings,models=ml.build_catalog(ref,name,nx,ny,'BN');dt=time.perf_counter()-t;_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();rows.append(dict(material=name,repeat_a=nx,repeat_b=ny,atoms=len(x),raw=len(x)*(len(x)-1),unique=len(models),orbit_total=sum(m for _,m in models),seconds=round(dt,6),python_traced_peak_MiB=round(peak/1048576,4),symmetry_distance_residual_A=qc['symmetry_distance_residual_A'],rings=str(rings),bond_min_A=qc['bond_min_A'],bond_max_A=qc['bond_max_A']))
with open('benchmark_v016.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
Path('benchmark_environment.txt').write_text(platform.platform()+'\n'+sys.version+'\n'+platform.machine()+'\ntracemalloc is Python allocations only, not total RSS or GPU memory. Timing includes tracing overhead. One measured run per case.\n')
print('PASS',len(rows),'benchmark cases')
