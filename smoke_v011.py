import tkinter as tk,time
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from PIL import ImageGrab
from studio import Studio
from studio_extensions import from_smiles
r=tk.Tk();a=Studio(r)
def pump():
 for _ in range(8):r.update();time.sleep(.03)
def shot(n):
 pump();x,y=r.winfo_rootx(),r.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+r.winfo_width(),y+r.winfo_height())).save(n)
pump();assert len(a.active()[0])==120;a.camera('1');pump()
# Project real atom onto screen and exercise actual click-to-pick path.
xyz=a.editor.p[30];ren=a.scene.ren;ren.SetWorldPoint(*xyz,1);ren.WorldToDisplay();x,y,_=ren.GetDisplayPoint();e=SimpleNamespace(x=round(x),y=a.canvas.winfo_height()-1-round(y),state=0);a.press(e);a.release(e);assert a.selected==[30],a.selected;a.edit('N');assert a.editor.sy[30]=='N';a.undo();assert a.editor.sy[30]=='C'
a.z.set('40');a.apply_height();assert a.editor.cell[2,2]==40;a.full_cell.set(True);a.refresh();shot('v011_cell_tr.png');a.full_cell.set(False);a.refresh();a.navigate(1);a.accept_mol(from_smiles('CCO'));assert len(a.active()[0])==129;shot('v011_adsorption_tr.png');a.z.set('30');a.apply_height();assert len(a.active()[0])==129;a.navigate(2);a.switch_lang();a.switch_theme();shot('v011_export_en.png');a.close(force=True);print('PASS Linux UI, real click pick, atom edit/undo, cell height, SMILES, theme/language, export workspace')
