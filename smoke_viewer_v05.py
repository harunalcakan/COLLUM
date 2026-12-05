import numpy as np
import vtk
from vtk_viewer import StructureScene,capture
from pathlib import Path
import json
obj=StructureScene(json.loads(Path('adsorption_demo.json').read_text()));win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(1050,780);win.AddRenderer(obj.ren);obj.fit('1');win.Render()
# Find an unobscured atom from a real rendered view using its screen coordinates.
chosen=[]
for i,p in enumerate(obj.r):
    obj.ren.SetWorldPoint(*p,1);obj.ren.WorldToDisplay();x,y,z=obj.ren.GetDisplayPoint()
    if obj.pick_display(x,y)==i:chosen.append(i)
    if len(chosen)==2:break
assert len(chosen)==2
for i in chosen:obj.select(i)
assert obj.selected==chosen
assert 'direct' in obj.status.GetInput()
obj.fit('2');capture(win,'viewer_measurement_v05.png');obj.set_mode('v');obj.clear();win.Render();obj.set_mode('w');win.Render();win.Finalize();print('Rendered screen-coordinate picking, measurement and style switching: PASS')
