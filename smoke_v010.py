import tkinter as tk,time
from pathlib import Path
from PIL import ImageGrab
from studio import Studio
r=tk.Tk();a=Studio(r)
def pump():
 for _ in range(12):r.update();time.sleep(.04)
def shot(n):
 pump();x,y=r.winfo_rootx(),r.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+r.winfo_width(),y+r.winfo_height())).save(n)
pump();assert len(a.active()[0])==120;shot('v010_build_tr.png');a.family.set('BN');a.generate();assert len(a.models)==301;a.navigate(1);a.load_mol(Path('examples/5_fluorouracil.xyz'));assert len(a.active()[0])==132;shot('v010_molecule_tr.png');a.switch_lang();a.switch_theme();a.navigate(2);assert len(a.active()[0])==132;shot('v010_export_en.png');a.navigate(1);a.remove_mol();assert len(a.active()[0])==120;a.close(force=True);print('PASS: actual Linux UI, build, BN, molecule, theme, language, export workspace, remove molecule')
