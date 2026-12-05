"""Build only on the target platform, with PyInstaller installed."""
from pathlib import Path
import subprocess,sys,os
root=Path(__file__).resolve().parents[1]
args=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--windowed','--name','COLLUM','--paths',str(root),'--add-data','examples:examples','--collect-all','rdkit','--collect-data','ase','--collect-submodules','ase.io','--collect-submodules','vtkmodules','--hidden-import','validation.native_smoke','packaging/launch_frozen.py']
subprocess.run(args,cwd=root,check=True)
