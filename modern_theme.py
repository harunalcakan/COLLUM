"""Shared, dependency-free Tk/ttk visual language for the desktop workbench."""
import tkinter as tk
from tkinter import ttk, font
BG='#eef2f6'; WHITE='#ffffff'; INK='#192b3b'; MUTED='#64748b'; BORDER='#d8e1e9'; ACCENT='#176b70'; DARK='#104f54'
def apply(root, dark=False):
    global BG, WHITE, INK, MUTED, BORDER, ACCENT, DARK
    BG,WHITE,INK,MUTED,BORDER,ACCENT,DARK = ('#101923','#1b2937','#e5edf5','#a9bacb','#35495c','#187e80','#13585c') if dark else ('#eef2f6','#ffffff','#192b3b','#64748b','#d8e1e9','#176b70','#104f54')
    families={f.casefold():f for f in font.families(root)}
    family=next((families[f.casefold()] for f in ('Segoe UI','Inter','Lato','DejaVu Sans','Liberation Sans','Noto Sans','Arial') if f.casefold() in families),font.nametofont('TkDefaultFont').actual('family'))
    root.option_add('*Font',(family,11))
    for name in ('TkDefaultFont','TkTextFont','TkMenuFont','TkHeadingFont','TkCaptionFont'):
        font.nametofont(name).configure(family=family,size=11)
    font.nametofont('TkFixedFont').configure(size=10)
    root.option_add('*Toplevel.background',BG)
    root.option_add('*Menu.font',(family,11));root.option_add('*Menu.background',WHITE);root.option_add('*Menu.foreground',INK)
    root.configure(bg=BG)
    s=ttk.Style(root);s.theme_use('clam')
    s.configure('.',font=(family,11),background=BG,foreground=INK,bordercolor=BORDER,lightcolor=BORDER,darkcolor=BORDER,troughcolor='#e3e9ef')
    s.configure('TFrame',background=BG);s.configure('Card.TFrame',background=WHITE)
    s.configure('TLabel',background=BG,foreground=INK);s.configure('Card.TLabel',background=WHITE,foreground=INK)
    s.configure('Section.TLabel',background=WHITE,font=(family,13,'bold'),foreground=INK)
    s.configure('Muted.TLabel',background=WHITE,foreground=MUTED,font=(family,10))
    s.configure('TLabelframe',background=BG,borderwidth=1,relief='solid');s.configure('TLabelframe.Label',background=BG,foreground=INK,font=(family,10,'bold'))
    s.configure('TCheckbutton',background=BG,foreground=INK);s.configure('Card.TCheckbutton',background=WHITE);s.map('Card.TCheckbutton',background=[('active',WHITE)])
    s.configure('TButton',background=WHITE,foreground=INK,borderwidth=1,padding=(9,6),relief='solid');s.map('TButton',background=[('disabled','#eef2f6'),('pressed','#dce6eb'),('active','#e9f1f3')],foreground=[('disabled','#94a3b8')])
    s.configure('Accent.TButton',background=ACCENT,foreground=WHITE,bordercolor=ACCENT,padding=(12,7));s.map('Accent.TButton',background=[('disabled','#9aafb2'),('pressed',DARK),('active','#208187')],foreground=[('disabled',WHITE)])
    s.configure('Quiet.TButton',background=WHITE,foreground=MUTED,padding=(6,4),borderwidth=0);s.map('Quiet.TButton',background=[('active','#eaf2f3')],foreground=[('active',ACCENT)])
    for name in ('TEntry','TSpinbox','TCombobox'):
        s.configure(name,fieldbackground=WHITE,background=WHITE,padding=4,arrowsize=12)
        s.map(name,fieldbackground=[('readonly',WHITE)],selectbackground=[('readonly',WHITE)],selectforeground=[('readonly',INK)])
    s.configure('Treeview',background=WHITE,fieldbackground=WHITE,foreground=INK,borderwidth=0,rowheight=29,font=(family,11));s.map('Treeview',background=[('selected','#d5e9e8')],foreground=[('selected','#104f54')]);s.configure('Treeview.Heading',background='#f1f5f8',foreground=MUTED,font=(family,9,'bold'),padding=(5,7),relief='flat');s.map('Treeview.Heading',background=[('active','#e4ebf0')])
    s.configure('Horizontal.TProgressbar',background=ACCENT,borderwidth=0,thickness=3)
    s.configure('TMenubutton',background=WHITE,foreground=INK,padding=(8,5));s.configure('TPanedwindow',background=BG);s.configure('Sash',sashthickness=7)
    if dark:
        s.configure('.',troughcolor='#304357',selectbackground='#284a56',selectforeground=INK)
        s.configure('TButton',background=WHITE,foreground=INK);s.map('TButton',background=[('disabled',BG),('pressed','#334b5d'),('active','#2a3d50')],foreground=[('disabled','#8294a5')])
        s.configure('Accent.TButton',foreground='#ffffff');s.map('Accent.TButton',foreground=[('disabled','#ffffff')])
        s.map('Quiet.TButton',background=[('active','#304357')],foreground=[('active','#79d4cc')])
        s.configure('Treeview.Heading',background='#253749');s.map('Treeview.Heading',background=[('active','#304357')]);s.map('Treeview',background=[('selected','#285560')],foreground=[('selected','#ffffff')])
        for name in ('TEntry','TSpinbox','TCombobox'):s.configure(name,insertcolor=INK,arrowcolor=INK)
    return family
