"""Stage source/rebuild material and notices for the verified v1.0.1 Windows build.
Inventory is evidence, not an independent legal opinion or exhaustive SBOM.
"""
import hashlib
import importlib.metadata as md
import json
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request

src = Path(sys.argv[1]).resolve()
root = src / 'dist' / 'COLLUM'
out = Path('windows-release').resolve()
out.mkdir(exist_ok=False)
red = root / 'redistribution'
red.mkdir()
assert (root / 'COLLUM.exe').is_file()
identity = json.loads((root / 'BUILD_IDENTITY.json').read_text(encoding='utf-8'))
sha = subprocess.check_output(['git', '-C', str(src), 'rev-parse', 'HEAD'], text=True).strip()
assert identity['application_version'] == '1.0.1' and identity['source_commit'] == sha
smoke = json.loads((src / 'packaging_evidence/native_smoke.json').read_text(encoding='utf-8'))
assert smoke['status'] == 'PASS' and smoke['figure_studio']['status'] == 'PASS'
assert not any(p.name.lower() == 'osmesa.dll' for p in root.rglob('*')), 'CI fallback must not be shipped'

# Exact application source and reproducible build inputs (no pseudopotential bundle).
subprocess.run(['git', '-C', str(src), 'archive', '--format=zip',
                '--output='+str(red/'COLLUM-v1.0.1-source.zip'), sha], check=True)
(red/'SOURCE_COMMIT.txt').write_text(sha+'\n', encoding='ascii')
(red/'PYTHON_VERSION.txt').write_text(sys.version+'\n', encoding='utf-8')
dists = sorted(md.distributions(), key=lambda d: (d.metadata.get('Name') or '').lower())
(red/'requirements-build.txt').write_text(''.join(
    f"{d.metadata['Name']}=={d.version}\n" for d in dists
    if d.metadata.get('Name') and d.metadata['Name'].lower() != 'collum'), encoding='utf-8')

# Collect additional license/notice files from installed distributions, including
# files not in dist-info. The inventory from the regular build is kept intact.
notices = red/'additional-notices'
for d in dists:
    name = d.metadata.get('Name') or 'unknown'
    for f in d.files or []:
        if not any(x in f.name.lower() for x in ('license', 'licence', 'copying', 'copyright', 'notice', 'license.terms')):
            continue
        if '..' in f.parts or f.is_absolute():
            continue
        path = Path(d.locate_file(f))
        if path.is_file():
            dest = notices/name/str(f)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)
base = Path(sys.base_prefix)
for path in [*base.glob('LICENSE*'), *base.glob('README*'), *base.glob('tcl/**/license.terms')]:
    if path.is_file():
        dest=notices/'Python-runtime'/path.relative_to(base)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
assert any((notices/'Python-runtime').glob('LICENSE*')), 'Missing runtime license'

# Preserve complete source archives for ASE and other declared copyleft Python
# distributions. Validate downloads against PyPI's published SHA256.
sources = red/'upstream-source'
sources.mkdir()
records = []
for d in dists:
    name=d.metadata.get('Name') or ''
    lower=name.lower()
    license_metadata=' '.join([d.metadata.get('License-Expression') or '',
        *d.metadata.get_all('Classifier', [])]).lower()
    # PyInstaller has an exception for the built executable. Source for the
    # build tooling is included as an extra precaution.
    if lower not in {'ase','gemmi','pyinstaller','pyinstaller-hooks-contrib'} and not any(
            k in license_metadata for k in ('lgpl', 'gpl', 'mpl-', 'general public license', 'mozilla public license')):
        continue
    if lower=='collum':
        continue
    with urllib.request.urlopen(f'https://pypi.org/pypi/{name}/{d.version}/json', timeout=60) as response:
        data=json.load(response)
    sdists=[f for f in data['urls'] if f['packagetype']=='sdist']
    if not sdists:
        raise RuntimeError(f'No exact source archive available for {name} {d.version}')
    f=sdists[0]
    assert Path(f['filename']).name==f['filename']
    target=sources/f['filename']
    with urllib.request.urlopen(f['url'], timeout=120) as response, target.open('wb') as handle:
        shutil.copyfileobj(response, handle)
    digest=hashlib.file_digest(target.open('rb'),'sha256').hexdigest()
    assert digest==f['digests']['sha256']
    records.append({'name':name,'version':d.version,'file':target.name,'sha256':digest,'url':f['url']})
assert any(r['name'].lower()=='ase' for r in records)
(red/'UPSTREAM_SOURCE.json').write_text(json.dumps(records,indent=2),encoding='utf-8')

(root/'README_DIST.md').write_text('''# COLLUM v1.0.1 — native Windows x64

Extract the entire archive to a local folder and double-click COLLUM.exe.
Keep _internal and all companion files alongside it. No Python, pip or WSL
installation is required. The executable is unsigned; Windows may display a
SmartScreen warning. Verify the published SHA256 checksum before use.

This executable was built from the tagged COLLUM v1.0.1 source. The automated
native GUI and Figure Studio smoke tests passed on Windows CI with a CI-only
OpenGL fallback that is not included in this archive. Native rendering on the
user's GPU depends on its drivers. BUILD_IDENTITY.json records the source commit.
The COLLUM source is MIT-licensed; third-party components retain their own terms.
See THIRD_PARTY_NOTICES.md, build_dependency_notices and redistribution/ for
available notices, source archives and rebuild instructions. These records are
not a certification of all third-party binary distribution obligations.
''', encoding='utf-8')
(red/'REBUILD.md').write_text('''# Rebuild and replace dependencies

The exact COLLUM source, installed build-environment versions and relevant
upstream source archives are in this directory. Third-party licenses remain
applicable. In particular, ASE is LGPL; you may modify or replace it and rebuild
COLLUM from source for your own use. Nothing in the COLLUM MIT license restricts
modification or reverse engineering to debug modified library components.

On Windows, install the Python 3.12 x64 version documented in PYTHON_VERSION.txt.
Clone https://github.com/harunalcakan/COLLUM.git and check out SOURCE_COMMIT.txt.
Create a virtual environment, install requirements-build.txt and then run
`python -m pip install --no-deps .` in the source repository. To use a modified
ASE, uninstall ASE and install your modified compatible ASE source instead.
Run `python packaging/build.py` and keep the complete dist/COLLUM folder.
The bundled source archive provides the same application source even without Git.
Use the corresponding upstream-source archives when rebuilding the third-party
packages. The CI-only OSMesa fallback is not needed for normal GPU rendering.
''', encoding='utf-8')
# Exact shipped file manifest (excludes only the manifest itself).
with (red/'SHIPPED_FILES.sha256').open('w',encoding='utf-8') as f:
    for p in sorted(root.rglob('*')):
        if p.is_file() and p.name!='SHIPPED_FILES.sha256':
            with p.open('rb') as inp: digest=hashlib.file_digest(inp,'sha256').hexdigest()
            f.write(f'{digest}  {p.relative_to(root).as_posix()}\n')
archive=Path(shutil.make_archive(str(out/'COLLUM-v1.0.1-windows-x64'),'zip',root_dir=root.parent,base_dir=root.name))
with archive.open('rb') as handle: digest=hashlib.file_digest(handle,'sha256').hexdigest()
(out/'WINDOWS_SHA256SUMS.txt').write_bytes(f'{digest}  {archive.name}\n'.encode('ascii'))
shutil.copy2(root/'BUILD_IDENTITY.json',out/'WINDOWS_BUILD_IDENTITY.json')
shutil.copy2(src/'packaging_evidence/native_smoke.json',out/'WINDOWS_NATIVE_SMOKE.json')
print(f'PASS: Windows archive {archive.name} SHA256 {digest}')
