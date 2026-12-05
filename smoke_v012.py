import tkinter as tk,time,tempfile,zipfile
from pathlib import Path
from PIL import Image,ImageGrab
from unittest.mock import patch
from studio import Studio
r=tk.Tk();a=Studio(r)
def pump():
 for _ in range(5):r.update();time.sleep(.04)
def shot(p):
 pump();x,y=r.winfo_rootx(),r.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+r.winfo_width(),y+r.winfo_height())).save(p)
pump();a.nx.set('1');a.ny.set('1');a.family.set('pristine');a.generate();a.selected=[6];a.edit('O');a.ghosts.set(False);a.refresh();a.label_var.set('all');a.apply_label_mode();a.navigate(2);a.switch_lang();pump();shot('v012_export_en.png')
a.label_var.set('key');a.apply_label_mode();pump();a.save_figure('v012_figure.png',1800,True,False)
with Image.open('v012_figure.png') as im:assert im.width==1800;assert abs(im.info['dpi'][0]-600)<1
# Real export call with only file dialog and success notification mocked.
a.family.set('pristine');a.generate();a.select_formats(False);a.output['gaussian'].set(True);a.update_export_hint()
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.gjf'
 with patch('studio.filedialog.asksaveasfilename',return_value=str(p)) as dlg,patch('studio.messagebox.showinfo'):
    a.export();assert dlg.call_args.kwargs['defaultextension']=='.gjf';assert p.is_file()
 a.select_formats(True)
 p=Path(d)/'test.zip'
 with patch('studio.filedialog.asksaveasfilename',return_value=str(p)) as dlg,patch('studio.messagebox.showinfo'):
    a.export();assert dlg.call_args.kwargs['defaultextension']=='.zip';assert zipfile.is_zipfile(p)
 a.select_formats(False);assert not any(v.get() for v in a.output.values())
a.navigate(0);a.nx.set('2');a.ny.set('2');a.family.set('BN');a.generate();a.navigate(1);a.load_mol(Path('examples/5_fluorouracil.xyz'));a.label_var.set('key');a.apply_label_mode();a.camera('2');pump();a.save_figure('v012_publication.tiff',2400,True,False)
with Image.open('v012_publication.tiff') as im:
 assert im.width==2400 and im.info['dpi']==(600.,600.);im.thumbnail((1200,800));im.save('v012_publication_preview.png')
a.close(force=True);print('PASS UI labels, PNG publication render, single GJF and multi ZIP export, select/clear all')
