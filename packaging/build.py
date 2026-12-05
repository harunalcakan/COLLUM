"""Build only on the target platform, with PyInstaller installed."""
from pathlib import Path
import subprocess,sys,os
root=Path(__file__).resolve().parents[1]
for script in ('notice_inventory.py','build_identity.py'):
    subprocess.run([sys.executable,'packaging/'+script],cwd=root,check=True)
args=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--windowed','--name','COLLUM','--paths',str(root),'--add-data','examples:examples','--add-data','build/collum_build_identity.json:.','--collect-all','rdkit','--collect-data','ase','--collect-submodules','ase.io','--collect-submodules','vtkmodules','--hidden-import','validation.native_smoke','--hidden-import','PIL._tkinter_finder','--hidden-import','PIL._imagingtk','packaging/launch_frozen.py']
subprocess.run(args,cwd=root,check=True)

if sys.platform in ('win32','linux'):
    subprocess.run([sys.executable,'packaging/stage_distribution.py'],cwd=root,check=True)
