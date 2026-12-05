"""Compact periodic-table element picker; selection only, no chemistry inference."""
import tkinter as tk
from tkinter import ttk
from structure_tools import ELEMENTS

# IUPAC-style detached f-block; La and Ac occupy group 3 here.
ROWS=[
 ('H',None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,None,'He'),
 ('Li','Be',None,None,None,None,None,None,None,None,None,None,'B','C','N','O','F','Ne'),
 ('Na','Mg',None,None,None,None,None,None,None,None,None,None,'Al','Si','P','S','Cl','Ar'),
 tuple('K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr'.split()),
 tuple('Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe'.split()),
 tuple('Cs Ba La Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn'.split()),
 tuple('Fr Ra Ac Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og'.split()),
 (None,None,None,*'Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu'.split(),None),
 (None,None,None,*'Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr'.split(),None),
]

def open_table(studio,index):
    indices=list(studio.selected) if index in studio.selected else [index]; original_ids=[studio.editor.ids[i] for i in indices];atom_id=studio.editor.ids[index]; old=studio.editor.sy[index]; w=tk.Toplevel(studio.root);w.title(studio.t('Periyodik tablo','Periodic table'));w.transient(studio.root);w.configure(bg=studio.bg);w.resizable(False,False)
    f=ttk.Frame(w,style='Card.TFrame',padding=12);f.pack(fill='both',expand=True)
    studio.label(f,'Element seç','Select element','Title.TLabel').pack(anchor='w');studio.label(f,f'Atom #{atom_id}: {old} — yeni element seçin.',f'Atom #{atom_id}: {old} — select a replacement.','Muted.TLabel').pack(anchor='w',pady=(0,8))
    grid=ttk.Frame(f,style='Card.TFrame');grid.pack();chosen=tk.StringVar(value=old);info=tk.StringVar(value=f'{old} · Z = {ELEMENTS.index(old)+1}')
    buttons={}
    def pick(e):
        chosen.set(e);info.set(f'{e} · Z = {ELEMENTS.index(e)+1}')
        for symbol,b in buttons.items():b.configure(relief='sunken' if symbol==e else 'flat',highlightbackground=studio.accent if symbol==e else studio.line)
    for col in range(18):ttk.Label(grid,text=str(col+1),style='Muted.TLabel',anchor='center').grid(row=0,column=col,sticky='ew')
    for row,items in enumerate(ROWS):
        for col,e in enumerate(items):
            if e is None:continue
            b=tk.Button(grid,text=f'{ELEMENTS.index(e)+1}\n{e}',width=3,height=2,font=(studio.family_font,9),bg=studio.card,fg=studio.fg,activebackground=studio.line,activeforeground=studio.fg,relief='flat',bd=1,highlightthickness=1,highlightbackground=studio.line,command=lambda e=e:pick(e),padx=1,pady=1);b.grid(row=row+1+(row>=7),column=col,padx=1,pady=1,sticky='nsew');buttons[e]=b
    pick(old);foot=ttk.Frame(f,style='Card.TFrame');foot.pack(fill='x',pady=(10,0));ttk.Label(foot,textvariable=info,style='Card.TLabel').pack(side='left')
    def apply():
        if index>=len(studio.editor.ids) or studio.editor.ids[index]!=atom_id:raise ValueError('Selected atom changed.')
        if any(i>=len(studio.editor.ids) or studio.editor.ids[i]!=j for i,j in zip(indices,original_ids)):raise ValueError('Selected atoms changed.')
        studio.selected=indices;studio.edit(chosen.get());w.destroy()
    studio.btn(foot,'Uygula','Apply',apply,True).pack(side='right');studio.btn(foot,'İptal','Cancel',w.destroy).pack(side='right',padx=6);w.bind('<Escape>',lambda _:w.destroy());w.grab_set();return w,buttons,chosen
