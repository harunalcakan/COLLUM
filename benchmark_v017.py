"""Five independent catalog timings; separate Python allocation measurement.
No claims about GPU, physical stability, or end-user hardware performance.
"""
import csv, platform, statistics, sys, time, tracemalloc, json
from pathlib import Path
import numpy as np
import material_library as ml
rows=[]
for name in ml.MATERIALS:
 for nx,ny in ((1,1),(2,2),(2,3),(4,4)):
  ref=ml.reference(name);times=[]
  ml.build_catalog(ref,name,nx,ny,'BN') # one warm-up
  for trial in range(5):
   t=time.perf_counter();x,L,sites,src,qc,rings,models=ml.build_catalog(ref,name,nx,ny,'BN');times.append(time.perf_counter()-t)
  tracemalloc.start();ml.build_catalog(ref,name,nx,ny,'BN');_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
  rows.append(dict(material=name,repeat_a=nx,repeat_b=ny,atoms=len(x),raw=len(x)*(len(x)-1),unique=len(models),orbit_total=sum(m for _,m in models),median_s=statistics.median(times),min_s=min(times),max_s=max(times),samples_s=';'.join(f'{t:.7f}' for t in times),python_peak_MiB=peak/1048576))
with open('benchmark_v017.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
Path('benchmark_v017_environment.json').write_text(json.dumps(dict(python=sys.version,platform=platform.platform(),numpy=np.__version__,processor=platform.processor(),protocol='One warmup + five timed catalog builds without tracemalloc; separate one build for Python allocation. No export or render.'),indent=2))
print('PASS',len(rows),'cases × 5 timed runs; max median seconds',max(r['median_s'] for r in rows))
