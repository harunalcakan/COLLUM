"""Embed a clean checkout identity; never label a dirty build as a commit."""
from pathlib import Path
import json, sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'collum'))
from version_info import provenance
out=root/'build';out.mkdir(exist_ok=True)
(out/'collum_build_identity.json').write_text(json.dumps(provenance(),indent=2),encoding='utf-8')
