"""Run the built application and require a real GUI smoke report."""
import json,sys,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'packaging_evidence';out.mkdir(exist_ok=True)
report=out/'native_smoke.json'
if report.exists():report.unlink()
if sys.platform=='darwin':exe=root/'dist/COLLUM.app/Contents/MacOS/COLLUM'
elif sys.platform=='win32':exe=root/'dist/COLLUM/COLLUM.exe'
else:exe=root/'dist/COLLUM/COLLUM'
subprocess.run([str(exe),'--smoke',str(out)],check=True,timeout=300)
data=json.loads(report.read_text())
assert data['status']=='PASS' and data['catalog_members']==301 and data['surface_sites']==120
assert data['graphsene_rc7_workflow']=='PASS'
assert data['figure_rc8_workflow']['status']=='PASS'
print(json.dumps(data,indent=2))
