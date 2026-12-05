#!/usr/bin/env python3
"""Desktop interface for Graphsene Model Builder. No DFT execution."""
import csv, json, os, queue, shutil, subprocess, sys, tempfile, threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from mpl_toolkits.mplot3d.art3d import Line3DCollection
from matplotlib.lines import Line2D
import grs_builder as g
import ux
from ux import tr

ROOT = Path(__file__).resolve().parent
FAMILIES = ('pristine','B','N','BB','NN','BN')
COLORS = {'C':'#536374','B':'#e08a31','N':'#2474d2','O':'#d64747','H':'#c8cdd4','S':'#d6b32c','P':'#a65dbe'}

def load_catalog(folder):
    with (folder/'catalog.csv').open(newline='', encoding='utf-8') as f: rows=list(csv.DictReader(f))
    with (folder/'atom_index.csv').open(newline='', encoding='utf-8') as f: atoms=list(csv.DictReader(f))
    summary=json.loads((folder/'run_summary.json').read_text())
    xy=np.array([[float(a['fractional_x']),float(a['fractional_y'])] for a in atoms])
    return rows, atoms, summary, xy

def symbols_for(row,n):
    sy=['C']*n
    for item in filter(None,row['indices_1based'].split(';')):
        e,i=item.split(':'); sy[int(i)-1]=e
    return sy

def export_models(cache, dest, ids):
    rows, atoms, info, xy=load_catalog(cache); lookup={r['id']:r for r in rows}
    ids=list(dict.fromkeys(ids))
    if not ids or any(i not in lookup for i in ids): raise ValueError('No valid model selected.')
    dest=Path(dest); dest.mkdir(parents=True,exist_ok=False)
    for file in ('catalog.csv','atom_index.csv'):
        shutil.copy2(cache/file,dest/file)
    L=np.array(info['cell_A'][:2]); z=info['cell_A'][2]
    for mid in ids:
        r=lookup[mid]; sy=symbols_for(r,len(xy)); folder=dest/'models'/mid
        g.write_files(folder,xy,L,z,sy,info['qe_kmesh_initial_guess'],info['reference_source'])
        meta=dict(r); meta.update(atom_count=int(r['atom_count']),dopant_at_percent=float(r['dopant_at_percent']),orbit_size=int(r['orbit_size']))
        (folder/'metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    info.update(exported=len(ids),exported_ids=ids,gui_version='0.9.0')
    (dest/'run_summary.json').write_text(json.dumps(info,indent=2)+'\n')
    return len(ids)

def geometry_for(xy, L, symbols, center=True):
    """Display positions and inferred pristine bond segments; no file mutation."""
    r=xy*L; dop=[i for i,s in enumerate(symbols) if s!='C']
    if center and dop: r=(r+L/2-r[dop[0]])%L
    segments=[]; ghost=[]
    for i in range(len(r)):
        for j in range(i+1,len(r)):
            d=g.mic(r[j]-r[i],L)
            if np.linalg.norm(d)<1.75:
                if np.linalg.norm(r[j]-r[i]-d)<1e-6: segments.append([r[i],r[j]])
                else:
                    segments.extend([[r[i],r[i]+d],[r[j],r[j]-d]])
                    ghost.extend([(r[i]+d,symbols[j]),(r[j]-d,symbols[i])])
    return r,segments,ghost

class App:
    def __init__(self,root):
        self.root=root; root.title('Graphsene Studio  |  v0.9'); root.geometry('1400x850'); root.minsize(1100,720)
        self.cache=None; self.rows=[]; self.lookup={}; self.busy=False; self.jobs=queue.Queue(); self.current=None; self.external=None; self.proc=None; self.view=(80,-90); self.artist_indices={}; self.rendered_pos=None
        self.nx=tk.StringVar(value='2'); self.ny=tk.StringVar(value='3'); self.vac=tk.StringVar(value='20'); self.tol=tk.StringVar(value='0.06'); self.dist=tk.StringVar(); self.source=tk.StringVar(); self.families={f:tk.BooleanVar(value=True) for f in FAMILIES}; self.filt=tk.StringVar(value='All'); self.search=tk.StringVar(); self.center=tk.BooleanVar(value=True); self.bonds=tk.BooleanVar(value=True); self.ghost=tk.BooleanVar(value=True); self.labels=tk.BooleanVar(value=False); self.status=tk.StringVar(value='Ready'); self.detail=tk.StringVar(value='Select a model.'); self.count=tk.StringVar(value='No catalog'); self.atom_info=tk.StringVar(value='Click an atom to inspect it.'); self.size_text=tk.StringVar()
        self.preferences={'language':'en','theme':'light','mode':'basic',**ux.read_prefs()};ux.LANG=self.preferences['language'];ux.install_dialog_translation();self.stage=0;self.generated_settings=None;self.pending_selection=None
        self.make_ui(); self.apply_preferences(); self.nx.trace_add('write',self.update_size); self.ny.trace_add('write',self.update_size); self.update_size(); self.search.trace_add('write',lambda *_:self.filter_rows()); self.root.protocol('WM_DELETE_WINDOW',self.close); self.root.after(100,self.poll); self.root.after(150,self.generate)
    def make_ui(self):
        import modern_theme as mt
        family=mt.apply(self.root,self.preferences['theme']=='dark')
        BG,WHITE,INK,MUTED,ACCENT=mt.BG,mt.WHITE,mt.INK,mt.MUTED,mt.ACCENT
        top=tk.Frame(self.root,bg=WHITE,highlightbackground='#d8e1e9',highlightthickness=1);top.pack(fill='x')
        brand=tk.Frame(top,bg=WHITE);brand.pack(side='left',padx=16,pady=5)
        tk.Label(brand,text='Graphsene Studio  v0.9',font=(family,17,'bold'),fg=INK,bg=WHITE).pack(anchor='w')
        tk.Label(brand,text='Materials & molecular adsorption',font=(family,10),fg=MUTED,bg=WHITE).pack(anchor='w')
        actions=ttk.Frame(top,style='Card.TFrame');actions.pack(side='right',padx=12,pady=5)
        self.lang_button=ttk.Button(actions,text='TR',command=lambda:self.change_pref('language','tr' if self.preferences['language']=='en' else 'en'));self.lang_button.pack(side='left',padx=3)
        self.theme_button=ttk.Button(actions,text='Dark',command=lambda:self.change_pref('theme','dark' if self.preferences['theme']=='light' else 'light'));self.theme_button.pack(side='left',padx=3)
        self.mode_button=ttk.Button(actions,text='Expert',command=lambda:self.change_pref('mode','expert' if self.preferences['mode']=='basic' else 'basic'));self.mode_button.pack(side='left',padx=3)
        ttk.Button(actions,text='Help',command=self.show_help).pack(side='left',padx=3)
        nav=ttk.Frame(self.root,padding=(12,3));nav.pack(fill='x');self.stage_buttons=[]
        for i,text in enumerate(('1 Material','2 Doping','3 Adsorption','4 DFT','5 Analysis')):
            b=ttk.Button(nav,text=text,command=lambda j=i:self.go_stage(j));b.pack(side='left',padx=(0,4));self.stage_buttons.append(b)
        for text,fn in [('Open project',self.open_project),('Save project',self.save_project)]:ttk.Button(nav,text=text,command=fn).pack(side='right',padx=3)
        guide=ttk.Frame(self.root,padding=(16,0,16,4));guide.pack(fill='x');self.guide_text=tk.StringVar();ttk.Label(guide,textvariable=self.guide_text,wraplength=1000).pack(side='left',fill='x',expand=True);self.next_btn=ttk.Button(guide,text='Next stage',style='Accent.TButton',command=self.next_stage);self.next_btn.pack(side='right')
        self.host=ttk.Frame(self.root);self.host.pack(fill='both',expand=True,padx=14,pady=8)
        self.pages={};self.active_panel=None;self.ads_page=None;self.dft_page=None;self.editor_page=None;self.analysis_path=None
        main=ttk.Panedwindow(self.host,orient='horizontal');main.pack(fill='both',expand=True);self.main_panel=main;self.active_panel=main
        left=ttk.Frame(main,width=390);right=ttk.Frame(main,width=850);main.add(left,weight=0);main.add(right,weight=1)
        def card(parent):return ttk.Frame(parent,style='Card.TFrame',padding=8)
        def label(parent,txt,style='Card.TLabel',**kw):return ttk.Label(parent,text=txt,style=style,**kw)
        cfg=card(left);cfg.pack(fill='x')
        self.cfg_title=label(cfg,'Build material','Section.TLabel');self.cfg_title.pack(anchor='w')
        self.material_controls=ttk.Frame(cfg,style='Card.TFrame');self.material_controls.pack(fill='x')
        label(self.material_controls,'Graphsene · rectangular reference cell','Muted.TLabel').pack(anchor='w',pady=(2,9))
        src=ttk.Frame(self.material_controls,style='Card.TFrame');src.pack(fill='x')
        ttk.Entry(src,textvariable=self.source,width=10).pack(side='left',fill='x',expand=True)
        ttk.Button(src,text='Import cell',command=self.choose_reference).pack(side='left',padx=(4,0));ttk.Button(src,text='Reset',command=lambda:self.source.set(''),style='Quiet.TButton').pack(side='left')
        grid=ttk.Frame(self.material_controls,style='Card.TFrame');grid.pack(fill='x',pady=(9,0));grid.columnconfigure(1,weight=1);grid.columnconfigure(3,weight=1)
        for j,(name,var) in enumerate([('a repeat',self.nx),('b repeat',self.ny)]):
            label(grid,name).grid(row=0,column=j*2,sticky='w',padx=(0,5));ttk.Spinbox(grid,from_=1,to=6,textvariable=var,width=4).grid(row=0,column=j*2+1,sticky='ew',padx=(0,10))
        ttk.Label(self.material_controls,textvariable=self.size_text,style='Muted.TLabel').pack(anchor='w',pady=(4,7))
        self.doping_controls=ttk.Frame(cfg,style='Card.TFrame');self.doping_controls.pack(fill='x')
        label(self.doping_controls,'Doping families').pack(anchor='w')
        fam=ttk.Frame(self.doping_controls,style='Card.TFrame');fam.pack(fill='x',pady=(2,6))
        for i,f in enumerate(FAMILIES):
            fam.columnconfigure(i%3,weight=1);ttk.Checkbutton(fam,text={'pristine':'Pristine','BB':'B + B','NN':'N + N','BN':'B + N'}.get(f,f),variable=self.families[f],style='Card.TCheckbutton').grid(row=i//3,column=i%3,sticky='w')
        self.advanced_open=False;self.advanced_window=None
        self.adv_button=ttk.Button(cfg,text='Advanced settings  +',style='Quiet.TButton',command=self.toggle_advanced)
        self.cfg=cfg
        self.gen=ttk.Button(cfg,text='Generate catalog',style='Accent.TButton',command=self.generate);self.gen.pack(fill='x',pady=(4,0));self.progress=ttk.Progressbar(cfg,mode='indeterminate');# Progress is shown only during work.
        cat=card(left);self.catalog_card=cat;cat.pack(fill='both',expand=True,pady=(10,0));label(cat,'Model catalog','Section.TLabel').pack(anchor='w');self.catalog_tip=label(cat,'Choose a row to inspect its structure.','Muted.TLabel',wraplength=340);self.catalog_tip.pack(anchor='w',pady=(3,0))
        filters=ttk.Frame(cat,style='Card.TFrame');filters.pack(fill='x',pady=(8,4));combo=ttk.Combobox(filters,textvariable=self.filt,values=('All',)+FAMILIES,state='readonly',width=9);combo.pack(side='left');combo.bind('<<ComboboxSelected>>',lambda e:self.filter_rows());ttk.Entry(filters,textvariable=self.search,width=12).pack(side='left',fill='x',expand=True,padx=(6,0));label(cat,'Search model ID or site (C1, C2, C3)','Muted.TLabel').pack(anchor='w',pady=(0,5))
        exp=ttk.Frame(cat,style='Card.TFrame');exp.pack(side='bottom',fill='x',pady=(7,0));self.exp_sel=ttk.Button(exp,text='Export selected',command=lambda:self.export(False));self.exp_sel.pack(side='left',fill='x',expand=True);self.exp_all=ttk.Button(exp,text='Export all',command=lambda:self.export(True));self.exp_all.pack(side='left',fill='x',expand=True,padx=(5,0));ttk.Label(cat,textvariable=self.count,style='Muted.TLabel').pack(side='bottom',anchor='w',pady=(6,0))
        tf=ttk.Frame(cat,style='Card.TFrame');tf.pack(fill='both',expand=True);self.tree=ttk.Treeview(tf,columns=('id','site','dist'),show='headings',selectmode='extended',height=5);self.tree.heading('id',text='MODEL');self.tree.heading('site',text='SITE');self.tree.heading('dist',text='Å');self.tree.column('id',width=130,minwidth=85,stretch=False);self.tree.column('site',width=128,minwidth=70);self.tree.column('dist',width=48,minwidth=38,stretch=False,anchor='e');scroll=ttk.Scrollbar(tf,orient='vertical',command=self.tree.yview);self.tree.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True);self.tree.bind('<<TreeviewSelect>>',self.select_model);self.tree.tag_configure('odd',background='#f5f8fa')
        info=card(right);info.pack(side='bottom',fill='x',pady=(10,0));label(info,'Structure details','Section.TLabel').pack(anchor='w');ttk.Label(info,textvariable=self.detail,style='Card.TLabel',justify='left',wraplength=740).pack(anchor='w',pady=(5,2));self.warning_label=label(info,'Unrelaxed structures · geometry QC is not DFT validation.',foreground='#946018',wraplength=740);self.warning_label.pack(anchor='w')
        viewer=card(right);viewer.pack(fill='both',expand=True)
        header=ttk.Frame(viewer,style='Card.TFrame');header.pack(fill='x',pady=(0,7));label(header,'Structure viewer','Section.TLabel').pack(side='left');ttk.Button(header,text='Open structure',command=self.open_external).pack(side='right');ttk.Button(header,text='Edit structure',command=self.open_editor).pack(side='right',padx=4);ttk.Button(header,text='Pop out 3D',command=self.open_vtk,style='Quiet.TButton').pack(side='right',padx=4);self.view_switch=ttk.Button(header,text='3D view',command=self.toggle_embedded,style='Quiet.TButton');self.view_switch.pack(side='right',padx=2)
        options=ttk.Frame(viewer,style='Card.TFrame');options.pack(fill='x',pady=(0,6))
        for name,var in [('Center dopant',self.center),('Bonds',self.bonds),('PBC neighbors',self.ghost),('Atom labels (preview)',self.labels)]:ttk.Checkbutton(options,text=name,variable=var,command=self.redraw,style='Card.TCheckbutton').pack(side='left',padx=(0,10))
        self.embedded=None;self.viewer_parent=ttk.Frame(viewer,style='Card.TFrame');self.viewer_parent.pack(fill='both',expand=True);self.preview_panel=ttk.Frame(self.viewer_parent,style='Card.TFrame');self.preview_panel.pack(fill='both',expand=True)
        bar=ttk.Frame(self.preview_panel,style='Card.TFrame');bar.pack(fill='x',pady=(0,4))
        for name,angles in [('Top',(90,-90)),('Side X',(0,-90)),('Side Y',(0,0)),('Perspective',(35,-60))]:ttk.Button(bar,text=name,command=lambda a=angles:self.set_view(a),style='Quiet.TButton').pack(side='left')
        ttk.Button(bar,text='Save PNG',command=self.save_png).pack(side='right')
        self.fig=Figure(figsize=(7,3),dpi=100,facecolor='white');self.ax=self.fig.add_subplot(111,projection='3d');self.fig.subplots_adjust(left=.02,right=.98,bottom=.02,top=.98);self.ax.set_anchor('C');self.canvas=FigureCanvasTkAgg(self.fig,master=self.preview_panel);self.canvas.mpl_connect('pick_event',self.pick);self.canvas.mpl_connect('button_release_event',self.remember_view);self.toolbar=NavigationToolbar2Tk(self.canvas,self.preview_panel,pack_toolbar=False);self.toolbar.update();ttk.Label(self.preview_panel,textvariable=self.atom_info,style='Muted.TLabel',wraplength=720).pack(side='bottom',anchor='w',pady=3);self.toolbar.pack(side='bottom',fill='x');self.canvas.get_tk_widget().pack(fill='both',expand=True)
        self.status_label=ttk.Label(self.root,textvariable=self.status,padding=(12,4),foreground=MUTED);self.status_label.pack(side='bottom',fill='x',before=self.host)
        self.auto_3d=True
        self.status.trace_add('write',lambda *_:self.translate_dynamic(self.status))
        self.detail.trace_add('write',lambda *_:self.translate_dynamic(self.detail))
        self.count.trace_add('write',lambda *_:self.translate_dynamic(self.count))
        self.atom_info.trace_add('write',lambda *_:self.translate_dynamic(self.atom_info))
    def toggle_advanced(self):
        if self.advanced_open:
            self.advanced_open=False;self.advanced_window.destroy();self.advanced_window=None;return
        w=tk.Toplevel(self.root);self.advanced_window=w;self.advanced_open=True;w.title(tr('Advanced settings  +'));w.geometry('420x235');w.columnconfigure(1,weight=1)
        for i,(name,var) in enumerate([('Cell height (Å)',self.vac),('Symmetry tolerance (Å)',self.tol),('Max pair distance (Å)',self.dist)]):
            ttk.Label(w,text=tr(name)).grid(row=i,column=0,padx=12,pady=8,sticky='w');ttk.Entry(w,textvariable=var,width=10).grid(row=i,column=1,padx=12,pady=8,sticky='ew')
        ttk.Label(w,text='Ayarlar bir sonraki katalog üretiminde uygulanır.' if ux.LANG=='tr' else 'Settings apply at the next catalog generation.',wraplength=380).grid(row=3,column=0,columnspan=2,padx=12,pady=5)
        ttk.Button(w,text=tr('Close'),command=self.toggle_advanced).grid(row=4,column=0,columnspan=2,pady=5);w.protocol('WM_DELETE_WINDOW',self.toggle_advanced);self.localize_window(w)
    def localize_window(self,w):
        ux.localize_tree(w,ux.LANG)
        from modern_theme import BG, INK
        if isinstance(w,tk.Toplevel):w.configure(bg=BG)
        for child in w.winfo_children():
            if isinstance(child,ttk.Label) and child.cget('textvariable'):
                var=child.cget('textvariable');w.setvar(var,tr(w.getvar(var)))
    def translate_dynamic(self,var):
        if getattr(self,'_translating',False):return
        self._translating=True
        try:
            val=var.get();new=tr(val)
            if ux.LANG=='tr':
                for a,b in [('unique candidates','benzersiz aday'),('symmetry operations','simetri işlemi'),('Geometry QC passed','Geometri kontrolü geçti'),('multi-select','çoklu seçim'),('Orbit:','Yörünge:'),('Cell:','Hücre:'),('Pristine C-C:','Saf C-C:'),('3 neighbor QC: OK','3 komşu kontrolü: OK'),('Source:','Kaynak:'),('Original x, y, z:','Özgün x, y, z:'),('models exported:','model aktarıldı:')]:new=new.replace(a,b)
            if new!=val:var.set(new)
        finally:self._translating=False
    def change_pref(self,key,value):
        self.preferences[key]=value;self.apply_preferences()
        try:ux.write_prefs(self.preferences)
        except OSError:self.status.set('Preferences could not be saved.')
    def apply_preferences(self):
        import modern_theme as mt
        ux.LANG=self.preferences['language'];dark=self.preferences['theme']=='dark';mt.apply(self.root,dark)
        # ttk styles update live; recolor classic Tk header widgets and menus as well.
        def paint(w):
            if isinstance(w,(tk.Frame,tk.Label,tk.Menu,tk.Toplevel)) and not (self.embedded is not None and w is self.embedded.view) and not (self.ads_page is not None and self.ads_page.embedded is not None and w is self.ads_page.embedded.view):
                try:
                    w.configure(bg=mt.WHITE if not isinstance(w,tk.Toplevel) else mt.BG)
                    if isinstance(w,(tk.Label,tk.Menu)):w.configure(fg=mt.INK)
                except tk.TclError:pass
            for c in w.winfo_children():paint(c)
        paint(self.root);self.tree.tag_configure('odd',background='#233343' if dark else '#f5f8fa')
        self.fig.set_facecolor(mt.WHITE);self.ax.set_facecolor(mt.WHITE);self.canvas.draw_idle()
        self.status_label.configure(foreground=mt.MUTED);self.warning_label.configure(foreground='#efba72' if dark else '#946018')
        if self.embedded is not None:
            self.embedded.localize()
            if self.embedded.theme.get()==dark:self.embedded.toggle_theme()
        if self.preferences['mode']=='expert':self.adv_button.pack(anchor='w',before=self.gen)
        else:
            self.adv_button.pack_forget()
            if self.advanced_open:self.toggle_advanced()
        ux.localize_tree(self.root,ux.LANG)
        self.lang_button.configure(text=('Dil: TR' if ux.LANG=='tr' else 'Language: EN'));self.theme_button.configure(text=(('Tema: '+tr('Dark' if dark else 'Light')) if ux.LANG=='tr' else ('Theme: '+('Dark' if dark else 'Light'))));self.mode_button.configure(text=(('Mod: '+tr('Expert' if self.preferences['mode']=='expert' else 'Basic')) if ux.LANG=='tr' else ('Mode: '+('Expert' if self.preferences['mode']=='expert' else 'Basic'))))
        if hasattr(self,'size_text'):self.update_size()
        self.refresh_stage()
        if self.cache:
            self.status.set(self.catalog_status()) if not self.busy else None
            if self.external is None and self.active_panel is self.main_panel:self.select_model()
            elif self.external is not None and self.active_panel is self.main_panel:self.redraw()
        for page in (self.ads_page,self.dft_page,self.editor_page):
            if page is not None and hasattr(page,'refresh_ui'):page.refresh_ui()
        if hasattr(self,'analysis_refresh'):self.analysis_refresh()
    def catalog_status(self):
        n=len(self.rows); m=self.info['symmetry_operation_count']
        return f'{n} benzersiz aday  |  {m} simetri işlemi  |  Geometri kontrolü geçti' if ux.LANG=='tr' else f'{n} unique candidates  |  {m} symmetry operations  |  Geometry QC passed'
    def refresh_stage(self):
        en=['Set the reference and cell size. Generate the catalog to apply changes.','Select dopant families and inspect the resulting models.','Sample geometrical molecule–surface poses. Choose a pose to prepare DFT.','Review structure, method and files. Prepare a job before running it.','Open a completed result or inspect the prepared job.']
        tur=['Referans ve hücre boyutunu seçin. Değişiklikler için katalog oluşturun.','Katkı türlerini seçin ve oluşan modelleri inceleyin.','Molekül–yüzey geometrileri üretin. DFT için bir geometri seçin.','Yapı, yöntem ve dosyaları kontrol edin. Hesaplamadan önce işi hazırlayın.','Tamamlanmış sonucu açın veya hazırlanan işi inceleyin.']
        self.guide_text.set((tur if ux.LANG=='tr' else en)[self.stage])
        for i,b in enumerate(self.stage_buttons):b.configure(style='Accent.TButton' if i==self.stage else 'TButton')
        self.next_btn.configure(state='disabled' if self.stage==4 else 'normal')
        if self.stage in (0,1):
            self.cfg_title.configure(text=tr('Build material' if self.stage==0 else 'Doping settings'))
            if self.stage==0:
                self.material_controls.pack(fill='x',before=self.gen);self.doping_controls.pack_forget()
            else:
                self.material_controls.pack_forget();self.doping_controls.pack(fill='x',before=self.gen)
    def next_stage(self):
        if self.active_panel is self.pages.get('editor'):self.go_stage(1);return
        if self.stage==2 and self.ads_page is not None:self.ads_page.use_dft();return
        if self.stage<4:self.go_stage(self.stage+1)
    def show_panel(self,panel):
        if self.active_panel is not panel:
            if self.active_panel is not None:self.active_panel.pack_forget()
            panel.pack(fill='both',expand=True);self.active_panel=panel
        self.root.after_idle(lambda: self.embedded.schedule() if self.embedded is not None else None)
        if self.ads_page is not None and panel is self.ads_page.win and self.ads_page.embedded is not None:self.ads_page.embedded.schedule()
    def make_page(self):
        return ttk.Frame(self.host,padding=10,style='Card.TFrame')
    def go_stage(self,i):
        if i in (2,3) and (self.busy or (self.current is None and self.external is None)) and not (i==3 and self.dft_page):
            messagebox.showinfo(tr('Selection'),tr('Select a catalog model first.'));return
        if i==2 and self.external is not None and self.ads_page is None:messagebox.showinfo(tr('Adsorption'),tr('Select a catalog surface first.'));return
        if i in (0,1):self.stage=i;self.show_panel(self.main_panel)
        elif i==2:self.open_adsorption();return
        elif i==3:self.open_dft();return
        else:self.open_analysis();return
        self.refresh_stage()
    def show_help(self):
        messagebox.showinfo(tr('Help'), '1. Referans hücre ve tekrarları seçin.\n2. Katkı türlerini seçip katalog oluşturun.\n3. Katalogdan yüzey seçip adsorpsiyon geometrileri üretin.\n4. QE girdilerini hazırlayın ve terminalde çalıştırın.\n5. result.json dosyasını analiz edin.\n\nUzman modu gelişmiş katalog ayarlarını açar. Varsayılanlar DFT ile doğrulanmış değildir.' if ux.LANG=='tr' else '1. Select reference cell and repeats.\n2. Select doping families and generate catalog.\n3. Select a surface and generate adsorption poses.\n4. Prepare QE inputs and run in terminal.\n5. Inspect result.json.\n\nExpert mode exposes advanced catalog settings. Defaults are not DFT-validated.')
    def project_settings(self):
        return {**{k:getattr(self,k).get() for k in ('nx','ny','vac','tol','dist','source')},'families':{k:v.get() for k,v in self.families.items()}}
    def save_project(self):
        if self.busy or not self.cache or self.external is not None or self.generated_settings!=self.project_settings():
            messagebox.showinfo(tr('Save project'),'Önce güncel ayarlarla katalog oluşturun ve katalogdan model seçin.' if ux.LANG=='tr' else 'Generate a catalog with the current settings and select a catalog model first.');return
        p=filedialog.asksaveasfilename(defaultextension='.grsproj',filetypes=[('Graphsene project','*.grsproj')]);
        if not p:return
        import hashlib
        settings=self.project_settings();src=settings['source']
        try:
            digest=hashlib.sha256(Path(src).read_bytes()).hexdigest() if src else None
            if digest!=self.generated_digest:raise OSError('Reference changed since catalog generation; regenerate before saving.')
            Path(p).write_text(json.dumps({'schema':1,'settings':settings,'reference_sha256':digest,'selected':list(self.tree.selection()),'stage':self.stage},indent=2),encoding='utf-8')
            self.status.set(('Proje kaydedildi: ' if ux.LANG=='tr' else 'Project saved: ')+p)
        except OSError as e:messagebox.showerror(tr('Error'),str(e))
    def open_project(self):
        if self.busy:return
        p=filedialog.askopenfilename(filetypes=[('Graphsene project','*.grsproj')]);
        if not p:return
        try:self.load_project(p)
        except Exception as e:messagebox.showerror(tr('Open project'),str(e))
    def load_project(self,p):
        import hashlib
        d=json.loads(Path(p).read_text(encoding='utf-8'));s=d['settings']
        if d['schema']!=1 or set(s['families'])!=set(FAMILIES) or not all(type(v) is bool for v in s['families'].values()):raise ValueError('Invalid project schema.')
        nx,ny=int(s['nx']),int(s['ny']);z,tol=float(s['vac']),float(s['tol']);dist=float(s['dist']) if s['dist'] else 1
        if not (1<=nx<=6 and 1<=ny<=6 and nx*ny<=16 and z>=15 and 0<tol<=.15 and dist>0 and np.isfinite([z,tol,dist]).all() and any(s['families'].values())):raise ValueError('Invalid project settings.')
        if s['source'] and hashlib.sha256(Path(s['source']).read_bytes()).hexdigest()!=d['reference_sha256']:raise ValueError('Reference file changed; cannot restore reproducibly.')
        for k in ('nx','ny','vac','tol','dist','source'):getattr(self,k).set(s[k])
        for k,v in s['families'].items():self.families[k].set(v)
        self.pending_selection=d.get('selected',[]);self.stage=min(1,max(0,int(d.get('stage',0))));self.show_panel(self.main_panel);self.refresh_stage();self.generate()
    def restore_selection(self):
        if self.pending_selection is None:return
        ids=[i for i in self.pending_selection if i in self.lookup];self.pending_selection=None
        if ids:self.tree.selection_set(ids);self.tree.focus(ids[0]);self.tree.see(ids[0]);self.select_model()
    def open_analysis(self):
        if 4 not in self.pages:
            w=self.make_page();self.pages[4]=w;self.analysis_value=tk.StringVar(value=tr('No result loaded.'));self.analysis_file=tk.StringVar()
            ttk.Label(w,text='Analysis · QE result',style='Section.TLabel').pack(anchor='w',pady=(6,12))
            ttk.Label(w,text='Read an existing result.json. This is a summary, not a scientific validation.',wraplength=850,style='Muted.TLabel').pack(anchor='w',pady=(0,12))
            bar=ttk.Frame(w,style='Card.TFrame');bar.pack(fill='x');ttk.Button(bar,text='Read result.json',command=self.read_analysis,style='Accent.TButton').pack(side='left');ttk.Button(bar,text='Use prepared job',command=self.analysis_job).pack(side='left',padx=8)
            ttk.Label(w,textvariable=self.analysis_file,wraplength=1000,style='Muted.TLabel').pack(anchor='w',pady=12)
            ttk.Label(w,textvariable=self.analysis_value,justify='left',style='Section.TLabel',wraplength=850).pack(anchor='w',pady=8)
        self.stage=4;self.show_panel(self.pages[4]);self.refresh_stage();ux.localize_tree(self.pages[4],ux.LANG)
    def read_analysis(self,path=None):
        p=path or filedialog.askopenfilename(parent=self.root,filetypes=[('QE JSON','*.json')])
        if not p:return
        try:
            d=json.loads(Path(p).read_text());self.analysis_value.set(f"{d['status']}\nE = {d['energy_Ry']} Ry\n{tr('Total force')} = {d['total_force_Ry_per_bohr']} Ry/bohr");self.analysis_file.set(str(p))
        except Exception as e:messagebox.showerror(tr('Result'),str(e),parent=self.root)
    def analysis_job(self):
        if self.dft_page is None or not self.dft_page.job:messagebox.showinfo(tr('Analysis'),tr('Prepare or open a job first.'));return
        p=self.dft_page.job/'result.json'
        if not p.is_file():self.analysis_file.set(str(self.dft_page.job));self.analysis_value.set(tr('No completed result.json. Check qe.out for progress.'));return
        self.read_analysis(p)
    def update_size(self,*_):
        try: n=int(self.nx.get())*int(self.ny.get()); self.size_text.set((f'{20*n} atom · tek katkı: {100/(20*n):.3f} at.%' if ux.LANG=='tr' else f'{20*n} atoms · single dopant: {100/(20*n):.3f} at.%'))
        except (ValueError,ZeroDivisionError): self.size_text.set(tr('Geçerli tekrar sayısı girin.'))
    def choose_reference(self):
        p=filedialog.askopenfilename(title='Pristine 20-C dikdörtgen hücre seç');
        if p:self.source.set(p)
    def set_busy(self,value):
        self.busy=value; state='disabled' if value else 'normal'
        for b in (self.gen,self.exp_sel,self.exp_all): b.configure(state=state)
        if value:self.progress.pack(fill='x',pady=(4,0));self.progress.start(12)
        else:self.progress.stop();self.progress.pack_forget()
    def generate(self):
        if self.busy:return
        try:
            nx,ny=int(self.nx.get()),int(self.ny.get()); z=float(self.vac.get()); tol=float(self.tol.get()); d=float(self.dist.get()) if self.dist.get().strip() else None; families=[f for f,v in self.families.items() if v.get()]
            if not (1<=nx<=6 and 1<=ny<=6 and nx*ny<=16 and z>=15 and 0<tol<=.15 and (d is None or d>0) and families): raise ValueError('Tekrarlar 1-6, çarpım ≤16; z≥15, 0<tolerans≤0.15; pozitif mesafe ve en az bir aile gerekli.')
            if not np.isfinite([z,tol,d if d is not None else 1]).all(): raise ValueError('Sonlu sayılar girin.')
            source=self.source.get().strip()
            if source and not Path(source).is_file():raise ValueError('Referans dosyası bulunamadı.')
        except ValueError as e: messagebox.showerror('Ayar hatası',str(e)); return
        tmp=Path(tempfile.mkdtemp(prefix='grs_gui_')); out=tmp/'catalog'; args=[sys.executable,str(ROOT/'grs_builder.py'),'--nx',str(nx),'--ny',str(ny),'--vacuum',str(z),'--symtol',str(tol),'--families',','.join(families),'--catalog-only','--out',str(out)]
        if source:args+=['--input',str(Path(source).resolve())]
        if d is not None:args+=['--max-distance',str(d)]
        import hashlib
        self._requested_settings=self.project_settings(); self._requested_digest=hashlib.sha256(Path(source).read_bytes()).hexdigest() if source else None; self.set_busy(True); self.status.set('Generating catalog and checking geometry…')
        def job():
            try:
                p=subprocess.run(args,capture_output=True,text=True,encoding='utf-8',errors='replace',cwd=ROOT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));
                if p.returncode: raise RuntimeError((p.stderr or p.stdout)[-3000:])
                self.jobs.put(('catalog',(tmp,load_catalog(out))))
            except Exception as e:shutil.rmtree(tmp,ignore_errors=True); self.jobs.put(('error',str(e)))
        threading.Thread(target=job,daemon=True).start()
    def poll(self):
        try:
            while True:
                kind,data=self.jobs.get_nowait(); self.set_busy(False)
                if kind=='error': self.pending_selection=None; self.status.set('Operation failed; previous catalog retained.'); messagebox.showerror('İşlem hatası',data)
                elif kind=='catalog':
                    if self.cache:shutil.rmtree(self.cache.parent,ignore_errors=True)
                    tmp,(self.rows,self.atoms,self.info,self.xy)=data; self.cache=tmp/'catalog'; self.lookup={r['id']:r for r in self.rows}; self.filt.set('All'); self.search.set(''); self.filter_rows(); self.generated_settings=self._requested_settings;self.generated_digest=self._requested_digest; self.status.set(self.catalog_status()); self.restore_selection()
                elif kind=='export':self.status.set(f'{data[0]} models exported: {data[1]}'); messagebox.showinfo('Dışa aktarım',self.status.get())
        except queue.Empty:pass
        self.root.after(100,self.poll)
    def filter_rows(self):
        if self.cache is None:return
        old=self.tree.selection(); self.tree.delete(*self.tree.get_children()); f=self.filt.get(); term=self.search.get().lower().strip(); visible=[]
        for r in self.rows:
            if (f=='All' or r['family']==f) and (not term or term in (r['id']+' '+r['site_labels']).lower()):
                d=r['pair_distance_A']; self.tree.insert('','end',iid=r['id'],tags=('odd',) if len(visible)%2 else (),values=(r['id'],r['site_labels'] or '-',f'{float(d):.2f}' if d else '-')); visible.append(r['id'])
        self.count.set(f'{len(visible)} / {len(self.rows)} model  |  Ctrl/Shift: multi-select'); chosen=[i for i in old if i in visible];
        if not chosen and visible:chosen=[visible[0]]
        if chosen:self.tree.selection_set(chosen); self.tree.focus(chosen[0]); self.select_model()
        else:self.current=None; self.external=None; self.detail.set('No matching model.'); self.redraw()
    def select_model(self,event=None):
        sel=self.tree.selection();
        if not sel:return
        mid=self.tree.focus(); mid=mid if mid in sel else sel[0]; self.current=self.lookup[mid]; self.external=None; r=self.current; inf=self.info; q=inf['supercell_qc']; self.detail.set(f'{mid}  |  {r["atom_count"]} atom  |  {float(r["dopant_at_percent"]):.3f} at.%  |  {r["site_labels"] or "Pristine"}  |  Orbit: {r["orbit_size"]}\nCell: {inf["cell_A"][0]:.2f} x {inf["cell_A"][1]:.2f} x {inf["cell_A"][2]:.2f} A  |  Pristine C-C: {q["bond_min_A"]:.3f}-{q["bond_max_A"]:.3f} A  |  3 neighbor QC: OK\nSource: {inf["reference_source"]}'); self.redraw()
    def set_view(self,a):self.view=a; self.ax.view_init(*a); self.canvas.draw_idle()
    def remember_view(self,event):
        if event.inaxes==self.ax:self.view=(self.ax.elev,self.ax.azim)
    def redraw(self):
        ax=self.ax; ax.clear(); ax.set_facecolor('#1b2937' if self.preferences['theme']=='dark' else 'white'); self.artist_indices={}; self.atom_info.set('Click an atom to inspect it.'); ax.set_axis_off(); ax.set_proj_type('ortho');
        if self.external is not None:
            a=self.external; r=np.array(a.positions); sy=a.get_chemical_symbols(); seg=[]; ghosts=[]; cell=np.array(a.cell); corners=np.array([[0,0,0],cell[0],cell[0]+cell[1],cell[1],[0,0,0]]) if np.linalg.norm(cell[0])*np.linalg.norm(cell[1]) else None
            if self.bonds.get():
                from ase.neighborlist import neighbor_list,natural_cutoffs
                ii,jj,ss=neighbor_list('ijS',a,natural_cutoffs(a,mult=1.15));
                for i,j,s in zip(ii,jj,ss):
                    if i<j and not np.any(s):seg.append([r[i],r[j]])
                    elif self.ghost.get() and np.any(s):seg.append([r[i],r[j]+s@cell]); ghosts.append((r[j]+s@cell,sy[j]))
            self.rendered_pos=r; labels=[f'{s}{i+1}' for i,s in enumerate(sy)]
        elif self.current is not None:
            sy=symbols_for(self.current,len(self.xy)); L=np.array(self.info['cell_A'][:2]); p,segments,gh=geometry_for(self.xy,L,sy,self.center.get()); r=np.c_[p,np.zeros(len(p))]; seg=[np.c_[s,[0,0]] for s in segments if self.ghost.get() or np.all((np.array(s)>=0)&(np.array(s)<=L))] if self.bonds.get() else []; ghosts=[(np.r_[p,0],e) for p,e in gh] if self.ghost.get() else []; corners=np.array([[0,0,0],[L[0],0,0],[*L,0],[0,L[1],0],[0,0,0]]); self.rendered_pos=np.c_[self.xy*L,np.full(len(sy),self.info['cell_A'][2]/2)]; labels=[f'{s}{i+1}' for i,s in enumerate(sy)]
        else:
            self.snapshot=None
            if self.embedded is not None:self.embedded.clear_scene()
            self.canvas.draw_idle();return
        if len(r)==0:self.canvas.draw_idle();return
        if seg:ax.add_collection3d(Line3DCollection(seg,colors='#8996a5',linewidths=1.25,alpha=.9))
        if corners is not None:ax.plot(*corners.T,color='#b0bdcb',linestyle='--',linewidth=1)
        if ghosts:
            gp=np.array([p for p,e in ghosts]); ax.scatter(*gp.T,s=14,c=[COLORS.get(e,'#9d789e') for p,e in ghosts],alpha=.3,depthshade=False)
        for e in sorted(set(sy)):
            idx=np.flatnonzero(np.array(sy)==e); art=ax.scatter(*r[idx].T,s=32 if e=='C' else 85,c=COLORS.get(e,'#9d789e'),edgecolors='white',linewidths=.45,depthshade=True,picker=True); self.artist_indices[art]=idx
        if self.labels.get():
            for i,p in enumerate(r):ax.text(*p,labels[i],fontsize=7,color='#263649')
        points=np.concatenate([r]+([corners] if corners is not None else [])+([np.array([p for p,e in ghosts])] if ghosts else [])); lo=points.min(0); hi=points.max(0); spans=np.maximum(hi-lo,2); mid=(hi+lo)/2; pad=spans*.56; ax.set_xlim(mid[0]-pad[0],mid[0]+pad[0]); ax.set_ylim(mid[1]-pad[1],mid[1]+pad[1]); ax.set_zlim(mid[2]-pad[2],mid[2]+pad[2]); ax.set_box_aspect(spans,zoom=1.05); ax.view_init(*self.view); ax.legend(handles=[Line2D([],[],marker='o',linestyle='',color=COLORS.get(e,'#9d789e'),label=e,markersize=8) for e in sorted(set(sy))],loc='upper right',frameon=False,ncol=3); self.display_symbols=sy; self.canvas.draw_idle(); self.snapshot=dict(positions=r.tolist(),symbols=sy,segments=np.asarray(seg).tolist(),corners=corners.tolist() if corners is not None else [],ghosts=[(np.asarray(p).tolist(),e) for p,e in ghosts],title=self.current['id'] if self.external is None else 'External structure');
        if self.embedded is not None and self.embedded.winfo_manager():self.embedded.load(self.snapshot)
        elif self.auto_3d:
            self.auto_3d=False
            self.root.after_idle(self._start_3d)
    def pick(self,event):
        indices=self.artist_indices.get(event.artist)
        if indices is None or not len(event.ind):return
        i=int(indices[event.ind[0]]); p=self.rendered_pos[i]; self.atom_info.set(f'Atom {i+1}  |  {self.display_symbols[i]}  |  '+(f'{self.atoms[i]["site"]}  |  ' if self.external is None else '')+f'Original x, y, z: {p[0]:.3f}, {p[1]:.3f}, {p[2]:.3f} A')
    def open_external(self):
        p=filedialog.askopenfilename(title='CIF / XYZ / POSCAR / ASE uyumlu yapı');
        if not p:return
        try:
            from ase.io import read
            a=read(p,index=-1)
            if not 0<len(a)<=2000:raise ValueError('Viewer tek karede 1-2000 atom destekler.')
            self.external=a; self.detail.set(f'Harici görüntüleme: {Path(p).name}  |  {len(a)} atom  |  {a.get_chemical_formula()}\nKatalogdan bağımsızdır; dışa aktarım yalnızca katalog modelleri içindir.'); self.redraw()
        except Exception as e:messagebox.showerror('Open file failed',str(e))
    def open_vtk(self):
        if self.current is None and self.external is None:return
        if self.external is not None:
            a=self.external; r=np.asarray(a.positions); sy=a.get_chemical_symbols(); seg=[]; corners=[]
            from ase.neighborlist import neighbor_list,natural_cutoffs
            ii,jj,ss=neighbor_list('ijS',a,natural_cutoffs(a,mult=1.15))
            for i,j,shift in zip(ii,jj,ss):
                if i<j and not np.any(shift):seg.append([r[i].tolist(),r[j].tolist()])
            title='External structure'
        else:
            sy=symbols_for(self.current,len(self.xy)); L=np.array(self.info['cell_A'][:2]); p,segments,gh=geometry_for(self.xy,L,sy,self.center.get()); r=np.c_[p,np.zeros(len(p))]; seg=[np.c_[s,[0,0]].tolist() for s in segments if self.ghost.get() or np.all((np.asarray(s)>=0)&(np.asarray(s)<=L))]; corners=[[0,0,0],[float(L[0]),0,0],[*map(float,L),0],[0,float(L[1]),0],[0,0,0]];title=self.current['id']
        if not self.bonds.get():seg=[]
        import importlib.util
        if importlib.util.find_spec('vtk') is None:
            messagebox.showerror('VTK missing','Install vtk in the program virtual environment.');return
        path=Path(tempfile.mkdtemp(prefix='grs_view_'))/'snapshot.json'
        path.write_text(json.dumps(dict(positions=r.tolist(),symbols=sy,segments=seg,corners=corners,title=title,ghosts=[(np.r_[v,0].tolist(),e) for v,e in gh] if self.external is None and self.ghost.get() and self.bonds.get() else [])))
        proc=subprocess.Popen([sys.executable,str(ROOT/'vtk_viewer.py'),str(path)])
        threading.Thread(target=lambda:(proc.wait(),shutil.rmtree(path.parent,ignore_errors=True)),daemon=True).start()
    def _start_3d(self):
        if getattr(self,'snapshot',None) and not (self.embedded is not None and self.embedded.winfo_manager()):
            self.toggle_embedded(auto=True)
    def toggle_embedded(self,auto=False):
        if self.embedded is not None and self.embedded.winfo_manager():
            self.embedded.pack_forget();self.preview_panel.pack(fill='both',expand=True);self.view_switch.configure(text=tr('3D view'));return
        if not getattr(self,'snapshot',None):return
        try:
            from embedded_viewer import EmbeddedViewer
            if self.embedded is None:
                self.embedded=EmbeddedViewer(self.viewer_parent);self.embedded.theme.set(self.preferences['theme']=='light');ux.localize_tree(self.embedded,ux.LANG)
            self.preview_panel.pack_forget();self.embedded.pack(fill='both',expand=True);self.embedded.load(self.snapshot);self.view_switch.configure(text=tr('Plot preview'))
        except Exception as exc:
            if self.embedded is not None:self.embedded.pack_forget()
            self.preview_panel.pack(fill='both',expand=True);self.view_switch.configure(text=tr('3D view'))
            self.status.set('3D initialization failed; preview is available.')
            if not auto:messagebox.showerror('3D viewer',str(exc))
    def open_editor(self):
        from workbench_gui import EditorWindow
        try:
            if self.editor_page is None:
                panel=self.make_page();self.editor_page=EditorWindow(self,parent=panel);self.pages['editor']=panel
            self.show_panel(self.pages['editor']);self.next_btn.configure(state='normal');self.guide_text.set(tr('Edit a copy of the selected structure. The catalog is unchanged.'));self.localize_window(self.editor_page.win)
        except Exception as e:messagebox.showerror('Editor',str(e))
    def open_dft(self,data=None):
        from workbench_gui import DFTWindow,current_structure
        try:
            if self.dft_page is None:
                panel=self.make_page();self.dft_page=DFTWindow(self,data if data is not None else current_structure(self),parent=panel);self.pages[3]=panel
            elif data is not None:self.dft_page.set_structure(data)
            self.stage=3;self.show_panel(self.pages[3]);self.refresh_stage();self.localize_window(self.dft_page.win);self.dft_page.refresh_ui()
        except Exception as e:messagebox.showerror('DFT',str(e))
    def open_adsorption(self):
        if self.ads_page is None and (self.busy or self.current is None or self.external is not None):
            messagebox.showinfo('Adsorption','Select a catalog surface first.');return
        from adsorption_gui import AdsorptionWindow
        if self.ads_page is None:
            panel=self.make_page();self.ads_page=AdsorptionWindow(self,parent=panel);self.pages[2]=panel
        self.stage=2;self.show_panel(self.pages[2]);self.refresh_stage();self.localize_window(self.ads_page.win);self.ads_page.refresh_ui()
    def reload_adsorption(self):
        if self.busy or self.current is None or self.external is not None:messagebox.showinfo('Adsorption','Select a catalog surface first.');return
        if self.ads_page and self.ads_page.busy:messagebox.showinfo('Adsorption',tr('Sampling in progress.'));return
        if self.ads_page and self.ads_page.result and not messagebox.askyesno('Adsorption',tr('Replace the current pose list with a new surface?')):return
        if self.ads_page:self.ads_page.dispose();self.pages[2].destroy();self.ads_page=None
        self.open_adsorption()
    def reload_editor(self):
        if self.editor_page and self.editor_page.editor.log and not messagebox.askyesno('Editor',tr('Discard unsaved edits and load the selected model?')):return
        if self.editor_page:self.pages['editor'].destroy();self.editor_page=None
        self.open_editor()
    def save_png(self):
        p=filedialog.asksaveasfilename(defaultextension='.png',filetypes=[('PNG','*.png')]);
        if p:self.fig.savefig(p,dpi=300,bbox_inches='tight',facecolor=self.fig.get_facecolor()); self.status.set('Görsel kaydedildi: '+p)
    def export(self,all_models):
        if self.busy or not self.cache:return
        ids=list(self.lookup) if all_models else list(self.tree.selection());
        if not ids:messagebox.showinfo('Seçim','Katalogdan model seçin.');return
        if self.external is not None and not messagebox.askyesno('Katalog aktarımı','Harici yapı değil, katalogdaki seçili modeller aktarılacak. Devam?'):return
        parent=filedialog.askdirectory(title='Çıktı üst dizinini seç');
        if not parent:return
        from tkinter.simpledialog import askstring
        name=askstring('Çıktı klasörü',f'{len(ids)} model için yeni klasör adı:',initialvalue='grs_export',parent=self.root)
        if not name:return
        if name in ('.','..') or Path(name).name!=name or '/' in name or '\\' in name:messagebox.showerror('Hata','Tek bir klasör adı girin.');return
        dest=Path(parent)/name
        if dest.exists():messagebox.showerror('Hata','Klasör zaten mevcut; üzerine yazılmayacak.');return
        cache=self.cache; self.set_busy(True); self.status.set(f'{len(ids)} model dışa aktarılıyor…')
        def job():
            try:self.jobs.put(('export',(export_models(cache,dest,ids),dest)))
            except Exception as e:self.jobs.put(('error',str(e)))
        threading.Thread(target=job,daemon=True).start()
    def close(self):
        if self.busy or (self.ads_page is not None and self.ads_page.busy):messagebox.showinfo('İşlem sürüyor','Kapatmadan önce mevcut işlemin tamamlanması gerekir.');return
        if self.cache:shutil.rmtree(self.cache.parent,ignore_errors=True)
        self.root.destroy()

if __name__=='__main__':
    sys.modules['grs_gui']=sys.modules[__name__]
    root=tk.Tk(); App(root); root.mainloop()
