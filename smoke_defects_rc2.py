"""Exercise the actual dialog and the project/export paths under a display."""
import tkinter as tk, time,tempfile,json,zipfile
from pathlib import Path
from unittest.mock import patch
from PIL import ImageGrab
import numpy as np
from studio import Studio
from defect_dialog import open_defects
from studio_extensions import from_smiles

r=tk.Tk();a=Studio(r);r.geometry('1240x800+0+0')
def pump():
    for _ in range(3):r.update();time.sleep(.05)
def mode(c,i):
    c['mode'].current(i);c['mode'].event_generate('<<ComboboxSelected>>');pump()
def shot(p):
    pump();x,y=r.winfo_rootx(),r.winfo_rooty();ImageGrab.grab(bbox=(x,y,x+r.winfo_width(),y+r.winfo_height())).save(p)
try:
    a.material_choice.set('Graphene');a.nx.set('4');a.ny.set('4');a.generate();a.mark_saved();a.camera('1');pump();base=a.signature();n=len(a.editor.sy)
    a.set_area([0]);w=open_defects(a);c=w.defect_test_controls;mode(c,0);c['preview']();pump();assert len(a.selected)==1 and a.signature()==base
    c['cancel']();assert a.selected==[0] and a.signature()==base and not a.dirty()
    w=open_defects(a);c=w.defect_test_controls;mode(c,4);c['fields']['radius'].set('1.8');c['preview']();pump();assert str(c['apply_button'].cget('state'))=='normal';assert len(a.editor.sy)==n
    w.geometry('+30+155');pump();shot('defects_preview_rc2.png')
    c['fields']['radius'].set('1.7');assert str(c['apply_button'].cget('state'))=='disabled';c['fields']['radius'].set('1.8');c['preview']();removed=len(a.selected);c['apply']();pump();assert len(a.editor.sy)==n-removed and a.dirty();sig=a.signature();log=a.editor.log[-1];assert log['operation']=='defect_porosity'
    shot('defects_workspace_rc2.png');a.undo();assert a.signature()==base;a.redo();assert a.signature()==sig
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);f=tmp/'p.grs.json';z=tmp/'defect.zip'
        with patch('studio.filedialog.asksaveasfilename',return_value=str(f)):assert a.save_project()
        a.load_project(f);assert a.editor.log[-1]==log and a.signature()==sig
        with patch('studio.filedialog.asksaveasfilename',return_value=str(z)),patch('studio.messagebox.showinfo'),patch('studio.messagebox.askyesno',return_value=True):a.export()
        with zipfile.ZipFile(z) as ar:
            meta=json.loads(ar.read('metadata.json'));assert meta['defect_history'][-1]==log and meta['surface_atom_count']==n-removed
        # Existing molecule is preserved across new surface editing.
        a.navigate(1);a.accept_mol(from_smiles('O'));coords=a.pose[0].copy();a.navigate(0);a.set_area([0]);w=open_defects(a);c=w.defect_test_controls;mode(c,0);c['preview']();c['apply']();np.testing.assert_array_equal(a.pose[0],coords)
    # Small-screen dialog and English translation.
    r.geometry('1050x650+0+0');a.lang='en';a.build_ui();pump();w=open_defects(a);c=w.defect_test_controls;mode(c,5);c['fields']['count'].set('2');c['preview']();pump();assert w.winfo_height()<650;c['cancel']()
    print('PASS actual dialog preview/cancel, stale preview invalidation, apply, undo/redo, project, export metadata, molecule retention, English compact dialog')
finally:a.close(force=True)
