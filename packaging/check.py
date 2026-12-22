"""Require a fresh real GUI report from the frozen binary."""
import json,sys,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'packaging_evidence';out.mkdir(exist_ok=True)
report=out/'native_smoke.json'
report.unlink(missing_ok=True)
exe=root/'dist/COLLUM'/('COLLUM.exe' if sys.platform=='win32' else 'COLLUM')
subprocess.run([str(exe),'--smoke',str(out)],check=True,timeout=360)
data=json.loads(report.read_text(encoding='utf-8'))
assert data['status']=='PASS' and data['catalog_members']==301 and data['surface_sites']==120
assert data['figure_studio']['status']=='PASS' and data['figure_studio']['figure_record']=='PASS'
identity=json.loads((root/'build/collum_build_identity.json').read_text(encoding='utf-8'))
figure=json.loads((out/'figure_rc8_panels.tiff.figure.json').read_text(encoding='utf-8'))
assert figure['application_version']==identity['application_version']
assert identity['source_commit'] and figure['source_commit']==identity['source_commit']
assert figure['source_commit_status']=='embedded_clean_build'
print(json.dumps(data,indent=2))
