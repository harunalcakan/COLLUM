"""Inventory of installed build dependencies, not a legal clearance or exact binary SBOM."""
from importlib.metadata import distributions
from pathlib import Path
import json,shutil
out=Path('packaging_evidence');out.mkdir(exist_ok=True);items=[]
for d in sorted(distributions(),key=lambda d:(d.metadata.get('Name') or '').lower()):
    name=d.metadata.get('Name') or 'unknown'
    item={'name':name,'version':d.version,'license_expression':d.metadata.get('License-Expression'),'license':d.metadata.get('License'),'notice_files':[]}
    for f in d.files or []:
        if any(v in f.name.lower() for v in ('license','licence','notice','copying','copyright')) and '.dist-info' in str(f):
            src=d.locate_file(f)
            if src.is_file():
                dest=out/'notices'/name/str(f);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest);item['notice_files'].append(str(dest.relative_to(out)))
    items.append(item)
(out/'build_dependency_inventory.json').write_text(json.dumps(items,indent=2),encoding='utf-8')
