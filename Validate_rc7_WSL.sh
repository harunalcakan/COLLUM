#!/usr/bin/env bash
# No installations, no DFT, no rerun of prior ICET comparison.
set -u
cd "$(dirname "$0")" || exit 1
stamp=$(date -u +%Y%m%dT%H%M%SZ)
out="$HOME/COLLUM_evidence/COLLUM_rc7_v16_$stamp"
mkdir -p "$out" || exit 1
status=0
step() { local name="$1"; shift; echo "=== $name ==="; "$@" > "$out/$name.log" 2>&1; local r=$?; cat "$out/$name.log"; printf '%s\t%s\n' "$name" "$r" >> "$out/status.tsv"; if [ "$r" -ne 0 ]; then status=1; fi; }
step environment python -m pip freeze
step independent python validation/graphsene_independent.py --out "$out/independent" --require-spglib
step exports python validation/graphsene_export_audit.py --out "$out/exports"
step regression python run_validation.py
if [ -d local_validation ]; then cp -r local_validation "$out/"; fi
if command -v xvfb-run >/dev/null 2>&1; then
 step gui xvfb-run -a -s '-screen 0 1600x1000x24' python validation/native_smoke.py --out "$out/gui"
elif [ -n "${DISPLAY:-}" ]; then
 step gui python validation/native_smoke.py --out "$out/gui"
else
 printf 'gui\tNOT_RUN_NO_DISPLAY\n' >> "$out/status.tsv"
 status=1
fi
python - "$out" <<'PY'
from pathlib import Path
import hashlib, json, sys, zipfile
out=Path(sys.argv[1]); root=Path.cwd()
(out/'source_hashes.json').write_text(json.dumps({p.as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.relative_to(root).glob('**/*.py')) if '__pycache__' not in p.parts},indent=2))
z=out.with_suffix('.zip')
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as f:
    for p in sorted(out.rglob('*')):
        if p.is_file():f.write(p,p.relative_to(out))
print('Evidence:', z)
PY
exit "$status"
