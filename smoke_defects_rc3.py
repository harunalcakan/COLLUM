"""Exercise user-facing guidance and explicit seed changes without mutating the surface."""
import tkinter as tk
from studio import Studio
from defect_dialog import open_defects,error_message
from unittest.mock import patch
import defect_tools as dt
import numpy as np
r=tk.Tk();a=Studio(r);r.geometry('1050x650+0+0');r.update()
try:
    a.material_choice.set('Graphsene');a.nx.set('2');a.ny.set('3');a.generate();a.set_area([]);a.lang='tr';a.build_ui();r.update()
    w=open_defects(a);c=w.defect_test_controls;fields=c['fields'];ed=a.editor;sig=a.signature();q=np.array([float(fields[k].get()) for k in ('x','y')]);L=np.diag(ed.cell)[:2];assert np.min(np.linalg.norm(dt.mic(ed.p[:,:2]-q,L),axis=1))<1e-4
    c['preview']();assert a.selected and a.signature()==sig;c['cancel']()
    a.material_choice.set('Graphene');a.nx.set('4');a.ny.set('4');a.generate();a.set_area([]);sig=a.signature();w=open_defects(a);c=w.defect_test_controls
    def setmode(i):
        c['mode'].current(i);c['mode'].event_generate('<<ComboboxSelected>>');r.update()
    setmode(5);assert 'holey' in c['mode'].get();c['preview']();c['next_seed']();assert c['fields']['seed'].get()=='43';ids,rec=dt.plan(a.editor,'random_pores',count=2,radius=1.5,seed=43);assert a.selected==ids and a.signature()==sig
    setmode(0)
    try:c['preview']()
    except ValueError as e:assert 'Önce' in error_message(str(e),'tr')
    else:raise AssertionError('Missing anchor not rejected')
    setmode(4);c['fields']['radius'].set('5')
    try:c['preview']()
    except ValueError as e:assert 'çakışıyor' in error_message(str(e),'tr')
    else:raise AssertionError('Overlapping pores accepted')
    assert str(c['apply_button'].cget('state'))=='disabled';c['cancel']();assert a.signature()==sig
    print('PASS default centre on occupied site, graphene labels, explicit seed+1, input rejection and unchanged structure')
finally:a.close(force=True)
