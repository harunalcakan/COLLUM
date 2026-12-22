"""Target-native onedir build, for authorized evaluation."""
from pathlib import Path
import subprocess,sys
root=Path(__file__).resolve().parents[1]
for script in ('notice_inventory.py','build_identity.py'):
    subprocess.run([sys.executable,'packaging/'+script],cwd=root,check=True)
args=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--windowed','--name','COLLUM',
      '--paths','collum','--paths','tests','--add-data','collum/examples:examples',
      '--add-data','build/collum_build_identity.json:.','--collect-all','rdkit','--collect-data','ase',
      '--collect-submodules','ase.io','--collect-submodules','vtkmodules','--hidden-import','gui_smoke',
      '--hidden-import','figure_studio_smoke','--hidden-import','PIL._tkinter_finder',
      '--hidden-import','PIL._imagingtk','packaging/launch_frozen.py']
subprocess.run(args,cwd=root,check=True)
subprocess.run([sys.executable,'packaging/stage_distribution.py'],cwd=root,check=True)
