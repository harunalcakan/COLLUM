"""COLLUM 1.0-rc7: geometry-first desktop workbench."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font, simpledialog
from pathlib import Path
import json, hashlib, sys, tempfile, threading, queue, uuid
from collections import Counter
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from PIL import Image, ImageTk
import grs_builder as g
import material_library as ml
import release_tools as rt
import defect_tools as dt
from defect_dialog import open_defects
from graphsene_dialog import open_graphsene
from ui_theme import font_report
from structure_tools import Editor, ELEMENTS, periodic_segments
from molecule_io import molecule, place, quality, export_bundle
from vtk_viewer import StructureScene, capture, element_hex
from symmetry_validation import burnside
from export_tools import FORMATS, destinations, save_outputs
from figure_tools import symbol_actor, publication_figure, draw_axes
from periodic_table import open_table
from project_tools import camera_state, restore_camera, screen_delta, bounded_delta, snapshot, decode_snapshot, write_project, read_project
from viewer_tools import GRID_MODES, area_indices, project_points, draw_selection, add_grid
from studio_extensions import default_directory, resize_height, cap_edges, from_smiles, pubchem

# Explicit paired strings; no automatic translation or escaped unicode.
class Studio:
    def __init__(self,root,load_default=True):
        self.root=root; self.lang='en'; self.dark=True; self.page=0;self.material='Graphsene';self.ref=ml.reference(self.material);self.material_choice=tk.StringVar(value=self.material);self.editor=None;self.mol=None;self.pose=None;self.extras=[];self.models=[];self.idx=0;self.selected=[];self.pending=None;self.scene=None;self.photo=None;self.drag=None
        self.nx=tk.StringVar(value='2');self.ny=tk.StringVar(value='3');self.z=tk.StringVar(value='20');self.family=tk.StringVar(value='pristine');self.element=tk.StringVar(value='B');self.coords=[tk.StringVar(value='0') for _ in range(6)];self.output={k:tk.BooleanVar(value=k in ('xyz','cif','vasp')) for k in ('xyz','cif','vasp','qe','gaussian','pdb')};self.charge=tk.StringVar(value='0');self.mult=tk.StringVar(value='1');self.status=tk.StringVar();self.details=tk.StringVar();self.measure=tk.StringVar();self.mode='b';self.label_mode="none";self.full_cell=tk.BooleanVar(value=False);self.ghosts=tk.BooleanVar(value=True);self.cap=tk.BooleanVar(value=True);self.io_dir=default_directory();self.fetch_queue=queue.Queue();self.fetch_busy=False
        self.project_path=None;self.disk_signature=None;self.saved_signature=None;self.panel_hidden=False;self.panel_width=350;self.pointer_mode='rotate';self.section_states={};self._tip=None;self._tip_job=None;self._initializing=True
        root.title('COLLUM');root.geometry('1240x800');root.minsize(1000,620)
        self.win=vtk.vtkRenderWindow();self.win.SetOffScreenRendering(1);self.win.SetMultiSamples(4)
        self.undo_stack=[];self.redo_stack=[];self.drag_group=None;self.drag_delta=None;self.move_mode="view";self.selection_mode="rect";self.selection_path=[];self.grid_mode="off";self.grid_actors=[];self.frame_image=None;self.preview_window=None;self.build_ui();load_default and self.generate();self._initializing=False;self.mark_saved();self.bind_shortcuts();root.protocol('WM_DELETE_WINDOW',lambda:self.guard(self.close));
        self.measure.trace_add('write',self.update_measure_layout)
        for v in (self.material_choice,self.nx,self.ny,self.z,self.family,*self.coords,*self.output.values(),self.charge,self.mult,self.cap):v.trace_add('write',self.update_document_status)
    def t(self,tr,en):return tr if self.lang=='tr' else en
    def palette(self):
        self.bg,self.card,self.fg,self.muted,self.accent,self.line=('#171e29','#222c39','#edf2f7','#b5c3d1','#80d3b3','#425467') if self.dark else ('#edf1f5','#ffffff','#253549','#52677c','#176b54','#c3cfdb')
        self.font_info=font_report(self.root);self.family_font=self.font_info['family']
        f=(self.family_font,11);self.root.configure(bg=self.bg)
        for name in ('TkDefaultFont','TkTextFont','TkMenuFont','TkHeadingFont','TkCaptionFont'):font.nametofont(name).configure(family=self.family_font,size=11)
        s=ttk.Style(self.root);s.theme_use('clam');s.configure('.',font=f,background=self.bg,foreground=self.fg,bordercolor=self.line,lightcolor=self.line,darkcolor=self.line,troughcolor=self.bg)
        s.configure('Card.TFrame',background=self.card);s.configure('Card.TLabel',background=self.card,foreground=self.fg);s.configure('Muted.TLabel',background=self.card,foreground=self.muted,font=(self.family_font,10));s.configure('Title.TLabel',background=self.card,foreground=self.fg,font=(self.family_font,13,'bold'));s.configure('Brand.TLabel',background=self.bg,foreground=self.accent,font=(self.family_font,17,'bold'));s.configure('TButton',padding=(8,5),background=self.card,foreground=self.fg,relief='flat');s.map('TButton',background=[('active',self.line),('pressed',self.line)],foreground=[('disabled',self.muted)]);s.configure('Accent.TButton',background=self.accent,foreground='#142820' if self.dark else '#ffffff',font=(self.family_font,11,'bold'));s.map('Accent.TButton',background=[('active',self.accent)])
        s.configure('Tool.TButton',padding=(5,3),font=(self.family_font,10),background=self.card,foreground=self.fg);s.configure('TEntry',fieldbackground=('#141e2a' if self.dark else '#f4f7fa'),foreground=self.fg,insertcolor=self.fg,padding=4);s.configure('TCombobox',fieldbackground=('#141e2a' if self.dark else '#f4f7fa'),foreground=self.fg,arrowcolor=self.fg,padding=4);s.map('TCombobox',fieldbackground=[('readonly','#141e2a' if self.dark else '#f4f7fa')],selectbackground=[('readonly','#141e2a' if self.dark else '#f4f7fa')],selectforeground=[('readonly',self.fg)]);s.configure('TCheckbutton',background=self.card,foreground=self.fg);s.map('TCheckbutton',background=[('active',self.card)]);s.configure('Treeview',rowheight=29,background=self.card,fieldbackground=('#141e2a' if self.dark else '#f4f7fa'),foreground=self.fg,font=f);s.configure('Treeview.Heading',background=self.bg,foreground=self.fg,font=(self.family_font,10,'bold'));s.map('Treeview',background=[('selected',self.line)],foreground=[('selected',self.fg)])
        field='#141e2a' if self.dark else '#f4f7fa';hover='#35485b' if self.dark else '#e0eaf0';ink='#102a23' if self.dark else '#ffffff';selection='#355c54' if self.dark else '#d4e9e0'
        s.configure('Status.TLabel',background=self.bg,foreground=self.muted,font=(self.family_font,10))
        s.configure('Section.TLabel',background=self.card,foreground=self.muted,font=(self.family_font,10,'bold'))
        s.configure('Section.TButton',padding=(8,5),font=(self.family_font,10,'bold'),background=field)
        s.configure('Nav.TButton',padding=(8,4),font=(self.family_font,11),background=self.card)
        s.configure('NavActive.TButton',padding=(8,4),font=(self.family_font,11,'bold'),background=self.accent,foreground=ink)
        s.map('NavActive.TButton',background=[('active',self.accent)],foreground=[('active',ink)])
        s.map('TButton',background=[('active',hover),('pressed',selection)],foreground=[('disabled',self.muted)])
        s.map('Accent.TButton',background=[('active',self.accent),('pressed',self.accent)],foreground=[('active',ink)])
        s.configure('Treeview',rowheight=max(28,font.nametofont('TkDefaultFont').metrics('linespace')+9));s.map('Treeview',background=[('selected',selection)],foreground=[('selected',self.fg)])
        s.configure('Vertical.TScrollbar',background=self.line,troughcolor=self.card,arrowsize=12,borderwidth=0)
        s.configure('TMenubutton',padding=(5,3),background=self.card,foreground=self.fg);s.map('TMenubutton',background=[('disabled',self.card)],foreground=[('disabled',self.muted)])
        for pattern,val in {'*Menu.background':self.card,'*Menu.foreground':self.fg,'*Menu.activeBackground':hover,'*Menu.activeForeground':self.fg,'*TCombobox*Listbox.font':'TkDefaultFont','*TCombobox*Listbox.background':field,'*TCombobox*Listbox.foreground':self.fg,'*TCombobox*Listbox.selectBackground':selection,'*TCombobox*Listbox.selectForeground':self.fg}.items():self.root.option_add(pattern,val)
    def btn(self,parent,tr,en,cmd,primary=False):return ttk.Button(parent,text=self.t(tr,en),command=lambda:self.guard(cmd),style='Accent.TButton' if primary else 'TButton',width=0)
    def guard(self,cmd):
        try:cmd()
        except Exception as e:
            if self.editor is None and isinstance(e,(AttributeError,TypeError)):messagebox.showinfo('COLLUM',self.t('Önce bir yapı oluşturun.','Generate a structure first.'),parent=self.root)
            else:messagebox.showerror(self.t('İşlem tamamlanamadı','Action failed'),self.t('Girdileri ve dosyayı kontrol edin. Teknik ayrıntı:\n','Check inputs and file. Technical detail:\n')+str(e),parent=self.root)
    def label(self,parent,tr,en,style='Card.TLabel',**kw):return ttk.Label(parent,text=self.t(tr,en),style=style,**kw)
    def tip(self,widget,tr,en):
        def hide(e=None):
            if self._tip_job is not None:self.root.after_cancel(self._tip_job);self._tip_job=None
            if self._tip is not None:self._tip.destroy();self._tip=None
        def show():
            self._tip_job=None
            if not widget.winfo_exists():return
            self._tip=tk.Toplevel(self.root);self._tip.wm_overrideredirect(True);self._tip.wm_geometry(f'+{widget.winfo_rootx()}+{widget.winfo_rooty()+widget.winfo_height()+5}');tk.Label(self._tip,text=self.t(tr,en),bg=self.card,fg=self.fg,padx=7,pady=5,relief='solid',bd=1).pack()
        def enter(e):
            hide();self._tip_job=self.root.after(550,show)
        widget.bind('<Enter>',enter,add='+');widget.bind('<Leave>',hide,add='+');widget.bind('<Destroy>',hide,add='+')
    def tool(self,parent,tr,en,cmd,tip_tr=None,tip_en=None):
        b=ttk.Button(parent,text=self.t(tr,en),command=lambda:self.guard(cmd),style='Tool.TButton',width=0);b.pack(side='left',padx=(0,2));self.tip(b,tip_tr or tr,tip_en or en);return b
    def build_ui(self):
        selection=self.selected.copy();measurement=self.measure.get()
        if self.pending:self.root.after_cancel(self.pending);self.pending=None
        for w in self.root.winfo_children():w.destroy()
        self.palette();r=self.root
        header=ttk.Frame(r,padding=(12,4));header.pack(fill='x');ttk.Label(header,text='COLLUM',style='Brand.TLabel').pack(side='left');ttk.Label(header,text='v1.0',style='Status.TLabel').pack(side='left',padx=8)
        self.btn(header,'Aç','Open',self.open_project).pack(side='right',padx=2);self.btn(header,'Kaydet','Save',self.save_project).pack(side='right',padx=2);b=self.btn(header,'Farklı kaydet','Save as',lambda:self.save_project(save_as=True));b.pack(side='right',padx=2);self.btn(header,'EN','TR',self.switch_lang).pack(side='right');self.btn(header,'Açık' if self.dark else 'Koyu','Light' if self.dark else 'Dark',self.switch_theme).pack(side='right',padx=2)
        self.project_hint=ttk.Label(header,text='',width=16,style='Status.TLabel');self.project_hint.pack(side='left',padx=5)
        nav=ttk.Frame(r,padding=(12,0));nav.pack(fill='x')
        for i,(a,b) in enumerate([('01  Yapı','01  Build'),('02  Adsorpsiyon','02  Adsorption'),('03  Dışa aktar','03  Export')]):ttk.Button(nav,text=self.t(a,b),command=lambda j=i:self.guard(lambda:self.navigate(j)),style='NavActive.TButton' if i==self.page else 'Nav.TButton').pack(side='left',padx=(0,5),fill='x',expand=True)
        # Reserve footer before the expandable body; image never dictates the viewport request.
        status=ttk.Frame(r,padding=(12,4));status.pack(side='bottom',fill='x');self.status_label=ttk.Label(status,textvariable=self.status,wraplength=950,style='Status.TLabel');self.status_label.pack(fill='x');status.bind('<Configure>',lambda e:self.status_label.configure(wraplength=max(100,e.width-20)))
        body=ttk.Frame(r,padding=(12,6));body.pack(fill='both',expand=True);self.body=body;body.bind('<Configure>',self.clamp_panel)
        self.leftwrap=leftwrap=ttk.Frame(body,style='Card.TFrame',width=self.panel_width);leftwrap.pack(side='left',fill='y',padx=(0,8));leftwrap.pack_propagate(False);self.left_footer=ttk.Frame(leftwrap,style='Card.TFrame',padding=(8,4,8,6));self.left_footer.pack(side='bottom',fill='x')
        self.scroll=scroll=tk.Canvas(leftwrap,bg=self.card,highlightthickness=0);sb=ttk.Scrollbar(leftwrap,orient='vertical',command=scroll.yview);sb.pack(side='right',fill='y');scroll.pack(side='left',fill='both',expand=True);scroll.configure(yscrollcommand=sb.set);self.left=ttk.Frame(scroll,style='Card.TFrame',padding=12);winid=scroll.create_window((0,0),window=self.left,anchor='nw');self.left.bind('<Configure>',lambda e:scroll.configure(scrollregion=scroll.bbox('all')));scroll.bind('<Configure>',lambda e:self.resize_scroll_content(e,scroll,winid));self.sash=tk.Frame(body,width=5,bg=self.line,cursor='sb_h_double_arrow');self.sash.pack(side='left',fill='y',padx=(0,4));self.sash.bind('<B1-Motion>',self.resize_panel);self.right=right=ttk.Frame(body,style='Card.TFrame',padding=8);right.pack(side='left',fill='both',expand=True)
        top=ttk.Frame(right,style='Card.TFrame');top.pack(fill='x');self.tool(top,'Panel','Panel',self.toggle_panel,'Ayar panelini göster/gizle','Show/hide settings panel');self.label(top,'3B çalışma alanı','3D workspace','Title.TLabel').pack(side='left');self.btn(top,'Görsel','Figure',self.png).pack(side='right');self.btn(top,'Bilgi','Info',self.structure_info).pack(side='right',padx=2)
        controls=ttk.Frame(right,style='Card.TFrame');controls.pack(fill='x',pady=(3,2));
        for a,b,v in [('Üst','Top','1'),('3B','3D','2'),('Yan','Side','3'),('Sığdır','Fit',None)]:self.tool(controls,a,b,lambda v=v:self.camera(v))
        self.style_choice=ttk.Combobox(controls,state='readonly',width=15,values=[self.t(a,b) for a,b in [('Küre ve çubuk','Ball and stick'),('Çubuk','Stick'),('Uzay doldurma','Space filling'),('İnce bağlar','Wireframe'),('Atom noktaları','Point atoms')]]);self.style_choice.current(('b','w','v','l','p').index(self.mode));self.style_choice.pack(side='right');self.style_choice.bind('<<ComboboxSelected>>',self.choose_style);self.tip(self.style_choice,'Model gösterimi','Model representation')
        opts=ttk.Menubutton(controls,text=self.t('Görünüm','View'),width=9);opts.pack(side='left',padx=2);menu=tk.Menu(opts,tearoff=False);opts.configure(menu=menu);menu.add_checkbutton(label=self.t('3B hücre sınırları','3D cell bounds'),variable=self.full_cell,command=self.toggle_cell);menu.add_checkbutton(label=self.t('Periyodik komşular','Periodic neighbors'),variable=self.ghosts,command=self.refresh);labels=tk.Menu(menu,tearoff=False);menu.add_cascade(label=self.t('Atom etiketleri','Atom labels'),menu=labels);self.label_var=tk.StringVar(value=self.label_mode)
        for key,a,b in [('none','Kapalı','Off'),('key','Heteroatomlar','Heteroatoms'),('all','Tüm atomlar','All atoms')]:labels.add_radiobutton(label=self.t(a,b),value=key,variable=self.label_var,command=self.apply_label_mode)
        menu.add_separator();menu.add_command(label=self.t('Kontroller / yardım','Controls / help'),command=self.show_help)
        tools=ttk.Frame(right,style='Card.TFrame');tools.pack(fill='x',pady=(0,3));self.selection_buttons={};self.selection_icons=[]
        for key in ('rect','lasso'):
            icon=Image.new('RGBA',(24,19),(0,0,0,0));draw_selection(icon,[(3,3),(20,16)] if key=='rect' else [(4,3),(19,2),(21,10),(14,16),(3,13)],key,self.dark);photo=ImageTk.PhotoImage(icon);self.selection_icons.append(photo)
            b=ttk.Button(tools,image=photo,command=lambda k=key:self.set_selection_mode(k),style='Accent.TButton' if self.selection_mode==key else 'Tool.TButton',width=3);b.pack(side='left',padx=1);self.selection_buttons[key]=b;self.tip(b,'Dikdörtgen seçim' if key=='rect' else 'Serbest seçim','Rectangle selection' if key=='rect' else 'Lasso selection')
        self.tool(tools,'Temizle','Clear',self.clear_selection,'Seçimi temizle (Esc)','Clear selection (Esc)');self.tool(tools,'Geri','Undo',self.undo,'Geri al','Undo');self.tool(tools,'İleri','Redo',self.redo,'Yinele','Redo')
        self.pointer_choice=ttk.Combobox(tools,state='readonly',width=10,values=[self.t('Döndür','Rotate'),self.t('Seç','Select'),self.t('Taşı','Pan/move')]);self.pointer_choice.current(('rotate','select','pan').index(self.pointer_mode));self.pointer_choice.pack(side='left',padx=2);self.pointer_choice.bind('<<ComboboxSelected>>',lambda e:setattr(self,'pointer_mode',('rotate','select','pan')[self.pointer_choice.current()]));self.tip(self.pointer_choice,'Sol tuş / touchpad işlevi','Left button / touchpad mode')
        self.grid_choice=ttk.Combobox(tools,state='readonly',width=8,values=(self.t('Kapalı','Off'),'XY','XZ','YZ','XYZ'));self.grid_choice.current(GRID_MODES.index(self.grid_mode));self.grid_choice.pack(side='right');self.grid_choice.bind('<<ComboboxSelected>>',self.choose_grid);self.label(tools,'Izgara','Grid').pack(side='right',padx=3);self.grid_hint=ttk.Label(tools,style='Muted.TLabel') # text shown in tool help, not extra toolbar row
        self.legend=ttk.Frame(right,style='Card.TFrame');self.legend.pack(fill='x',pady=(0,2))
        foot=ttk.Frame(right,style='Card.TFrame');foot.pack(side='bottom',fill='x');self.measure_label=ttk.Label(foot,textvariable=self.measure,style='Card.TLabel',wraplength=600,font=(self.family_font,10));self.details_label=ttk.Label(foot,textvariable=self.details,style='Muted.TLabel',wraplength=600);self.details_label.pack(fill='x');self.update_measure_layout();foot.bind('<Configure>',lambda e:[w.configure(wraplength=max(100,e.width-4)) for w in (self.measure_label,self.details_label)])
        viewport=tk.Frame(right,bg=self.bg,width=1,height=1);viewport.pack(fill='both',expand=True);viewport.pack_propagate(False);self.canvas=tk.Label(viewport,bg=self.bg,bd=0);self.canvas.place(x=0,y=0,relwidth=1,relheight=1);self.canvas.bind('<Configure>',lambda e:self.schedule());self.canvas.bind('<ButtonPress-1>',self.left_press);self.canvas.bind('<B1-Motion>',self.left_move);self.canvas.bind('<ButtonRelease-1>',self.left_release);self.canvas.bind('<ButtonPress-3>',self.right_press);self.canvas.bind('<B3-Motion>',self.right_drag);self.canvas.bind('<ButtonRelease-3>',self.right_release);self.canvas.bind('<ButtonPress-2>',self.pan_start);self.canvas.bind('<B2-Motion>',self.pan_move);self.canvas.bind('<ButtonRelease-2>',self.pan_end);self.canvas.bind('<MouseWheel>',lambda e:self.zoom(1.12 if e.delta>0 else 1/1.12));self.canvas.bind('<Button-4>',lambda e:self.zoom(1.12));self.canvas.bind('<Button-5>',lambda e:self.zoom(1/1.12));
        self.panel();self.refresh();self.update_document_status()
        if self.editor is None:self.lock_empty(header,nav,right)
        if self.scene and selection and all(0<=i<len(self.scene.sy) for i in selection):self.set_area(selection);self.measure.set(measurement)
        if self.panel_hidden:leftwrap.pack_forget();self.sash.pack_forget()
    def lock_empty(self,header,nav,right):
        """No structure yet: show a hint and disable controls that need one."""
        self.canvas.configure(text=self.t('Boş çalışma alanı\nSoldan bir malzeme seçip “Model oluştur”a basın.','Empty workspace\nChoose a material on the left and click Generate.'),fg=self.muted,font=(self.family_font,13))
        for seq in self.canvas.bind():
            if seq!='<Configure>':self.canvas.unbind(seq)
        locked=list(nav.winfo_children())[1:]+[w for w in header.winfo_children() if isinstance(w,ttk.Button) and w.cget('text') in ('Kaydet','Save','Farklı kaydet','Save as')]
        def walk(w):
            for child in w.winfo_children():locked.append(child);walk(child)
        walk(right)
        for w in locked:
            if isinstance(w,(ttk.Button,ttk.Combobox,ttk.Menubutton)) and str(w.cget('text') if not isinstance(w,ttk.Combobox) else '')!='Panel':w.state(['disabled'])
    def update_measure_layout(self,*_):

        if not hasattr(self,'measure_label') or not self.measure_label.winfo_exists():return
        if self.measure.get():self.measure_label.pack(fill='x',before=self.details_label)
        else:self.measure_label.pack_forget()
    def toggle_panel(self):
        self.panel_hidden=not self.panel_hidden
        if self.panel_hidden:self.leftwrap.pack_forget();self.sash.pack_forget()
        else:self.leftwrap.pack(side='left',fill='y',padx=(0,8),before=self.right);self.sash.pack(side='left',fill='y',padx=(0,4),before=self.right)
    def resize_scroll_content(self,e,scroll,winid):
        scroll.itemconfigure(winid,width=e.width)
        def visit(w):
            for child in w.winfo_children():
                if isinstance(child,ttk.Label) and int(child.cget('wraplength') or 0)>0:child.configure(wraplength=max(150,e.width-22))
                visit(child)
        visit(self.left)
    def clamp_panel(self,e):
        if hasattr(self,'leftwrap') and self.leftwrap.winfo_exists():self.leftwrap.configure(width=max(300,min(self.panel_width,e.width-570)))
    def resize_panel(self,e):
        limit=max(300,min(450,self.body.winfo_width()-570));self.panel_width=max(300,min(limit,e.x_root-self.leftwrap.winfo_rootx()));self.leftwrap.configure(width=self.panel_width)
    def apply_label_mode(self):
        self.label_mode=self.label_var.get()
        if self.scene:self.scene.ren.RemoveViewProp(self.symbol_actor);self.make_symbols(self.scene.sy,self.scene.r);self.schedule()
    def show_help(self):
        messagebox.showinfo(self.t('Kontroller','Controls'),self.t('Sol: döndür; sağ: düzenle / alan seç; orta: kaydır / seçili atomları taşı. Shift+tık: ölç. Touchpad: sol tuş işlevini Döndür / Seç / Taşı menüsünden değiştirin. Seç modunda tıklama atom menüsünü açar. Esc: temizle. Ctrl/Cmd+S: kaydet, +O: aç, +Z: geri al, +Shift+Z: yinele. Delete: seçili yüzey atomlarını sil.','Left: rotate; right: edit / area select; middle: pan / move selected atoms. Shift+click: measure. Touchpad: choose Rotate / Select / Pan/move for left-button gestures. A click in Select mode opens atom menu. Esc: clear. Ctrl/Cmd+S: save, +O: open, +Z: undo, +Shift+Z: redo. Delete: delete selected surface atoms.'),parent=self.root)
    def left_press(self,e):
        self._left_gesture='rotate' if e.state&1 else self.pointer_mode
        {'rotate':self.press,'select':self.right_press,'pan':self.pan_start}[self._left_gesture](e)
    def left_move(self,e):
        {'rotate':self.move,'select':self.right_drag,'pan':self.pan_move}[getattr(self,'_left_gesture','rotate')](e)
    def left_release(self,e):
        {'rotate':self.release,'select':self.right_release,'pan':self.pan_end}[getattr(self,'_left_gesture','rotate')](e)
    def bind_shortcuts(self):
        def shortcut(cmd,editing=False):
            def invoke(e):
                if editing and isinstance(self.root.focus_get(),(tk.Entry,ttk.Entry,ttk.Combobox,tk.Text,tk.Spinbox,ttk.Spinbox)):return
                if self.editor is not None or cmd in (self.open_project,self.show_help):self.guard(cmd)
                return 'break'
            return invoke
        modifiers=['Control']+(['Command'] if self.root.tk.call('tk','windowingsystem')=='aqua' else [])
        for m in modifiers:
            for k,cmd,editing in [('s',self.save_project,False),('Shift-S',lambda:self.save_project(save_as=True),False),('o',self.open_project,False),('z',self.undo,True),('Shift-Z',self.redo,True),('y',self.redo,True)]:self.root.bind(f'<{m}-{k}>',shortcut(cmd,editing))
        self.root.bind('<Escape>',shortcut(self.clear_selection,True));self.root.bind('<Delete>',shortcut(self.delete_selected,True));self.root.bind('<F1>',shortcut(self.show_help));self.root.bind_all('<MouseWheel>',self.scroll_panel,add='+');self.root.bind_all('<Button-4>',self.scroll_panel,add='+');self.root.bind_all('<Button-5>',self.scroll_panel,add='+')
    def scroll_panel(self,e):
        w=e.widget
        if isinstance(w,(ttk.Treeview,ttk.Combobox,tk.Listbox,tk.Text)):return
        while w is not None:
            if w==self.leftwrap:
                n=-1 if getattr(e,'num',None)==4 or getattr(e,'delta',0)>0 else 1;self.scroll.yview_scroll(n*3,'units');return 'break'
            w=getattr(w,'master',None)
    def delete_selected(self):
        if self.selected and messagebox.askyesno(self.t('Atom sil','Delete atoms'),self.t(f'{len(self.selected)} seçili atom silinsin mi?',f'Delete {len(self.selected)} selected atoms?'),parent=self.root):self.edit(None)
    def switch_lang(self):self.lang='en' if self.lang=='tr' else 'tr';self.build_ui()
    def switch_theme(self):self.dark=not self.dark;self.build_ui()
    def navigate(self,j):self.page=j;self.build_ui()
    def row(self,parent):f=ttk.Frame(parent,style='Card.TFrame');f.pack(fill='x',pady=4);return f
    def field(self,parent,a,b,var,width=10):f=self.row(parent);self.label(f,a,b).pack(side='left');ttk.Entry(f,textvariable=var,width=width).pack(side='right');return f
    def vector_fields(self,parent,values):
        f=self.row(parent)
        for a,v in zip('XYZ',values):
            col=ttk.Frame(f,style='Card.TFrame');col.pack(side='left',fill='x',expand=True,padx=(0,4));self.label(col,a,a).pack(anchor='w');ttk.Entry(col,textvariable=v,width=8).pack(fill='x')
    def section(self,parent,key,tr,en,expanded=True):
        shell=ttk.Frame(parent,style='Card.TFrame');shell.pack(fill='x',pady=(4,0));inner=ttk.Frame(shell,style='Card.TFrame')
        def toggle():
            self.section_states[key]=not bool(inner.winfo_manager());apply()
        def apply():
            shown=self.section_states.get(key,expanded);b.configure(text=('-  ' if shown else '+  ')+self.t(tr,en))
            if shown:inner.pack(fill='x')
            else:inner.pack_forget()
        b=ttk.Button(shell,command=toggle,style='Section.TButton');b.pack(fill='x');apply();return inner
    def panel(self):
        p=self.left
        if self.page==0:
            self.label(p,'Yapı oluştur','Build structure','Title.TLabel').pack(anchor='w');self.label(p,'Malzeme kütüphanesi','Material library').pack(anchor='w',pady=(4,2));ttk.Combobox(p,textvariable=self.material_choice,values=tuple(ml.MATERIALS),state='readonly').pack(fill='x');f=self.row(p);self.btn(f,'Kaynak','Reference',self.material_info).pack(side='left',expand=True,fill='x');self.btn(f,'GrS CIF aç','Import GrS CIF',self.import_ref).pack(side='right',expand=True,fill='x');self.material_label=ttk.Label(p,style='Muted.TLabel',wraplength=315);self.material_label.pack(anchor='w');self.update_material_label();f=self.row(p);self.label(f,'Tekrar a','Repeat a').pack(side='left');ttk.Entry(f,textvariable=self.nx,width=4).pack(side='left',padx=5);self.label(f,'b','b').pack(side='left');ttk.Entry(f,textvariable=self.ny,width=4).pack(side='left',padx=5);f=self.row(p);self.label(f,'Hücre c (Å)','Cell c (Å)').pack(side='left');ttk.Entry(f,textvariable=self.z,width=6).pack(side='left',padx=5);self.btn(f,'Uygula','Apply',self.apply_height).pack(side='right');self.label(p,'c: hücre yüksekliği, tabaka kalınlığı değil.','c: cell height, not sheet thickness.','Muted.TLabel',wraplength=315).pack(anchor='w');f=self.row(p);self.label(f,'Katkı türü','Doping mode').pack(side='left');ttk.Combobox(f,textvariable=self.family,values=('pristine','B','N','BB','NN','BN'),state='readonly',width=12).pack(side='right');f=self.row(p);self.btn(self.left_footer,'Model oluştur','Generate',self.generate_confirmed,True).pack(fill='x');self.btn(f,'GrS / Kusur araçları','GrS / Defect tools',lambda:open_graphsene(self) if self.material_choice.get()=='Graphsene' else open_defects(self)).pack(side='right',fill='x',expand=True,padx=(4,0));self.label(p,'B/N: tek, BB/NN/BN: çift katkı. Simetri indirgemesi, enerji sıralaması değildir.','B/N: single; BB/NN/BN: double doping. Symmetry reduction, not energy ranking.','Muted.TLabel',wraplength=315).pack(anchor='w')
            p=self.section(p,'catalog','Model kataloğu','Model catalog');f=self.row(p);self.label(f,'Oluşturulan modeller','Generated models','Section.TLabel').pack(side='left');self.count=ttk.Label(f,style='Muted.TLabel');self.count.pack(side='right');self.tree=ttk.Treeview(p,columns=('site','orbit'),show='headings',height=4,selectmode='browse');self.tree.heading('site',text=self.t('Katkı / konum','Dopant / site'));self.tree.heading('orbit',text=self.t('Eşdeğer','Equivalent'));self.tree.column('site',width=200);self.tree.column('orbit',width=65,anchor='center');self.tree.pack(fill='both',expand=True);self.tree.bind('<<TreeviewSelect>>',self.choose);self.populate();self.btn(p,'Kataloğu ZIP olarak aktar','Export catalog ZIP',self.export_catalog).pack(fill='x',pady=3)
            self.label(p,'Atom düzenlemek için sağ tıklayın. Yeni model seçimi düzenlemeleri ve yerleşimi sıfırlar.','Right-click an atom in the viewer to edit. Selecting a new model clears edits and placement.','Muted.TLabel',wraplength=315).pack(anchor='w',pady=3)
        elif self.page==1:
            self.label(p,'Adsorpsiyon modeli','Adsorption model','Title.TLabel').pack(anchor='w');self.label(p,'Bu aşama isteğe bağlıdır.','This step is optional.','Muted.TLabel').pack(anchor='w',pady=(4,6));main=p;p=self.section(main,'mol_import','Molekül ekle','Add molecule');self.btn(p,'Molekül dosyası aç…','Open molecule file…',self.open_mol,True).pack(fill='x');self.btn(p,'SMILES ile oluştur','Build from SMILES',self.open_smiles).pack(fill='x');self.btn(p,'PubChem’den getir','Fetch from PubChem',self.open_pubchem).pack(fill='x');self.btn(p,'Hazır molekül örnekleri…','Molecule examples…',self.molecule_examples).pack(fill='x',pady=4);self.label(p,'XYZ · MOL2 · MOL/SDF · PDB · LOG/FCHK/GJF','XYZ · MOL2 · MOL/SDF · PDB · LOG/FCHK/GJF','Muted.TLabel',wraplength=310).pack(anchor='w');p=main;self.mol_info=ttk.Label(p,text=self.mol[2].get('filename','Molecule') if self.mol else self.t('Molekül yüklenmedi','No molecule loaded'),style='Card.TLabel',wraplength=315);self.mol_info.pack(anchor='w',pady=3);self.mol_choice=ttk.Combobox(p,state='readonly');self.mol_choice.pack(fill='x');self.mol_choice.bind('<<ComboboxSelected>>',lambda e:self.guard(self.switch_molecule));self.update_mol_list();f=self.row(p);self.btn(f,'Çoğalt','Duplicate',self.duplicate_molecule).pack(side='left',expand=True,fill='x');self.btn(f,'Tümünü kaldır','Remove all',self.remove_all_molecules).pack(side='right',expand=True,fill='x')
            self.label(p,'Geometrik merkez (Å)','Geometric centre (Å)').pack(anchor='w');
            self.vector_fields(p,self.coords[:3])
            self.label(p,'Dönme açıları (°), X → Y → Z','Rotation angles (°), X → Y → Z').pack(anchor='w',pady=(5,0))
            self.vector_fields(p,self.coords[3:])
            self.btn(p,'Seçime hizala','Align to selection',self.align).pack(fill='x',pady=4);self.btn(self.left_footer,'Yerleşimi uygula','Apply placement',self.apply_pose,True).pack(fill='x');f=self.row(p);self.btn(f,'Başlangıca dön','Reset placement',self.reset_placement).pack(side='left',fill='x',expand=True);self.btn(f,'Molekülü kaldır','Remove molecule',self.remove_mol).pack(side='right',fill='x',expand=True)
            self.label(p,'Geometri korunur; enerji hesaplanmaz. SMILES ve PubChem başlangıç konformerleridir.','Geometry is preserved; no energy calculation. SMILES and PubChem provide starting conformers.','Muted.TLabel',wraplength=315).pack(anchor='w')
        else:
            self.label(p,'Yapıyı dışa aktar','Export structure','Title.TLabel').pack(anchor='w');self.label(p,'Aktif yapı, molekül varsa kompleks.','Active structure, including molecule if placed.','Muted.TLabel',wraplength=315).pack(anchor='w',pady=7)
            f=self.row(p);self.btn(f,'Tümünü seç','Select all',lambda:self.select_formats(True)).pack(side='left',expand=True,fill='x');self.btn(f,'Seçimi temizle','Clear all',lambda:self.select_formats(False)).pack(side='left',expand=True,fill='x');
            for k,a,b in [('xyz','Extended XYZ','Extended XYZ'),('cif','CIF (periyodik)','CIF (periodic)'),('vasp','VASP POSCAR','VASP POSCAR'),('qe','Quantum ESPRESSO geometri kartları','Quantum ESPRESSO geometry cards'),('pdb','PDB (koordinatlar)','PDB (coordinates)'),('gaussian','Gaussian GJF (sonlu küme)','Gaussian GJF (finite cluster)')]:ttk.Checkbutton(p,text=self.t(a,b),variable=self.output[k],command=self.update_export_hint).pack(anchor='w',pady=3)
            self.gauss_panel=ttk.Frame(p,style='Card.TFrame');self.gauss_panel.pack(fill='x');gp=self.gauss_panel;self.field(gp,'Toplam yük (Gaussian)','Total charge (Gaussian)',self.charge);self.field(gp,'Spin çokluğu','Spin multiplicity',self.mult);ttk.Checkbutton(gp,text=self.t('Karbon kenarlarına H ekle','Cap carbon edges with H'),variable=self.cap).pack(anchor='w');self.btn(gp,'Sonlu kümeyi önizle','Preview finite cluster',self.preview_caps).pack(fill='x');self.label(gp,'Gaussian sonlu kümedir. H eklenmezse kesilen bağları kontrol edin.','Gaussian is a finite cluster. Review cut bonds if H caps are disabled.','Muted.TLabel',wraplength=315).pack(anchor='w',pady=7);self.export_hint=ttk.Label(self.left_footer,style='Muted.TLabel',wraplength=315);self.export_hint.pack(anchor='w');self.update_export_hint();self.btn(self.left_footer,'Dosyaları kaydet…','Export files…',self.export,True).pack(fill='x',pady=(4,0))
    def update_material_label(self):
        if self.page==0 and hasattr(self,'material_label') and self.material_label.winfo_exists():
            m=ml.MATERIALS[self.material];pending=self.build_pending();self.material_label.configure(text=self.t('Henüz yapı yok','No structure yet') if self.editor is None else self.t('Etkin: ','Active: ')+f'{self.material} · {len(self.editor.sy) if self.editor else len(self.ref[0])} '+self.t('atom','atoms')+(self.t(' | Ayarlar bekliyor',' | Settings pending') if pending else ''))
    def material_info(self):
        name=self.material_choice.get();m=ml.MATERIALS[name];ref=self.ref if name==self.material else ml.reference(name)
        text=f'{name}\n'+self.t('Halka türleri: ','Ring sizes: ')+', '.join(map(str,m['rings']))+'\n'+self.t('Durum: ','Status: ')+(self.t('Deneysel olarak elde edilmiş malzeme','Experimentally realized material') if m['status']=='experimental' else self.t('Teorik olarak önerilmiş malzeme','Theoretically proposed material'))+'\n'+self.t('Geometri kaynağı: ','Geometry source: ')+ref[3]+'\nDOI: '+m['doi']+'\n'+self.t('Bu model enerji veya kararlılık açısından doğrulanmamıştır.','This model is not energy or stability validated.')
        messagebox.showinfo(self.t('Malzeme kaynağı','Material provenance'),text,parent=self.root)
    def import_ref(self):
        f=filedialog.askopenfilename(parent=self.root,initialdir=self.io_dir,filetypes=[('CIF / POSCAR / XYZ','*.cif *.vasp *.xyz POSCAR'),(self.t('Tüm dosyalar','All files'),'*')]);
        if f and self.confirm_discard():
            ref=g.read_reference(f);ml.validate_reference(*ref[:3],'Graphsene');candidate=(*ref[:3],'Graphsene|'+ref[3]+':'+Path(f).name+':sha256='+hashlib.sha256(Path(f).read_bytes()).hexdigest());self.generate(candidate,'Graphsene');self.project_path=None;self.update_document_status();self.io_dir=str(Path(f).parent)
    def generate(self,ref_override=None,name_override=None):
        nx,ny=int(self.nx.get()),int(self.ny.get());z=float(self.z.get())
        if not (1<=nx<=4 and 1<=ny<=4 and np.isfinite(z) and z>=10):raise ValueError('1–4 repeats; cell height ≥ 10 Å.')
        name=name_override or self.material_choice.get();ref=ref_override if ref_override is not None else (self.ref if name==self.material else ml.reference(name));family=self.family.get()
        x,L,labels,source,qc,rings,models=ml.build_catalog(ref,name,nx,ny,family);was_empty=self.editor is None
        self.material=name;self.material_choice.set(name);self.ref=ref;self.qc=qc;self.rings=rings;self.catalog_family=family;self.base=(x,L,labels,z,source);self.models=models;self.idx=0;self.set_model(0);self.populate();self.update_material_label()
        if was_empty and not self._initializing:self.build_ui()
    def apply_defect_plan(self,indices,record):
        # One undo step; validate against a temporary copy before any live mutation.
        import copy
        candidate=copy.deepcopy(self.editor)
        dt.apply_plan(candidate,indices,record)
        self.remember();self.editor=candidate;self.selected=[];self.recheck_pose();self.refresh()
        self.status.set(self.status.get()+self.t(' | Silinen atom: ',' | Removed atoms: ')+str(record['removed_count']))
    def make_pore(self):
        if not self.editor:return
        c=self.editor.cell;L=np.diag(c)[:2];i=self.selected[-1] if self.selected else None;default=self.editor.p[i,:2] if i is not None and i<len(self.editor.sy) else L/2
        text=simpledialog.askstring(self.t('Dairesel kusur','Circular defect'),self.t('Merkez X, Y ve yarıçap (Å), boşlukla ayırın. Sınırlar periyodiktir.','Centre X, Y and radius (Å), separated by spaces. Periodic boundaries apply.'),initialvalue=f'{default[0]:.4f} {default[1]:.4f} 1.5',parent=self.root)
        if text is None:return
        x,y,r=map(float,text.split());ids=ml.pore_indices(self.editor.p,c,[x,y],r)
        if not ids or len(ids)==len(self.editor.sy):raise ValueError(self.t('Geçerli bir atom alt kümesi seçilmedi.','No valid subset of atoms selected.'))
        self.set_area(ids)
        if messagebox.askyesno(self.t('Kusur oluştur','Create defect'),self.t(f'{len(ids)} atom silinecek. Kenar yeniden yapılanması veya pasivasyon uygulanmaz. Devam edilsin mi?',f'{len(ids)} atoms will be removed. No edge reconstruction or passivation is applied. Continue?'),parent=self.root):self.edit(None)
    def molecule_examples(self):
        w=tk.Toplevel(self.root);w.title(self.t('Molekül örnekleri','Molecule examples'));w.transient(self.root);f=ttk.Frame(w,padding=12);f.pack(fill='both',expand=True)
        examples=[(self.t('Su','Water'),'O'),('CO₂','O=C=O'),(self.t('Benzen','Benzene'),'c1ccccc1'),(self.t('Piridin','Pyridine'),'n1ccccc1')]
        def choose(sm):
            m=from_smiles(sm);self.accept_mol(m);w.destroy()
        for label,sm in examples:self.btn(f,label,label,lambda sm=sm:choose(sm)).pack(fill='x',pady=2)
        def drug():self.load_mol(Path(__file__).parent/'examples/5_fluorouracil.xyz');w.destroy()
        self.btn(f,'5-fluorourasil','5-fluorouracil',drug).pack(fill='x');ttk.Label(f,text=self.t('Başlangıç geometrileri; DFT sonucu değildir.','Starting geometries; not DFT results.'),wraplength=260).pack(pady=5)
    def populate(self):
        if self.page!=0 or not hasattr(self,'tree'):return
        self.tree.delete(*self.tree.get_children());
        if not self.models:return
        for i,(cfg,m) in enumerate(self.models):self.tree.insert('', 'end',iid=str(i),values=(' + '.join(f'{e}:{self.base[2][j]} #{j+1}' for e,j in cfg) or self.t('Saf','Pristine'),m))
        self.tree.selection_set(str(self.idx));self.tree.see(str(self.idx));self.count.configure(text=f'{len(self.models)}')
    def choose(self,e):
        s=self.tree.selection();
        if s and int(s[0])!=self.idx:
            if (not self.editor.log and self.pose is None and self.project_path is None) or self.confirm_discard(include_build_draft=False):self.guard(lambda:self.set_model(int(s[0])))
            else:self.tree.selection_set(str(self.idx))
    def set_model(self,i):
        self.idx=i;x,L,labels,z,source=self.base;cfg,m=self.models[i];sy=['C']*len(x)
        for e,j in cfg:sy[j]=e
        self.editor=Editor(sy,np.c_[x*L,np.full(len(x),z/2)],np.diag([*L,z]),source);self.pose=None;self.mol=None;self.extras=[];self.selected=[];self.undo_stack.clear();self.redo_stack.clear();self.sync_placement();self.refresh(preserve_camera=False)
    def edit(self,e):
        indices=sorted(set(self.selected),reverse=True)
        if not indices or any(i>=len(self.editor.sy) for i in indices):raise ValueError(self.t('Yalnızca yüzey atomlarını seçin.','Select surface atoms only.'))
        if e is None and len(indices)==len(self.editor.sy):raise ValueError(self.t('Bütün yüzey silinemez.','Cannot delete the entire surface.'))
        if e is not None and e not in ELEMENTS:raise ValueError('Invalid element.')
        self.remember()
        for i in indices:self.editor.change(i,e)
        self.recheck_pose();self.selected=[];self.refresh()
    def remember(self):
        self.undo_stack.append(self.snapshot());self.undo_stack=self.undo_stack[-40:];self.redo_stack.clear()
    def restore_geometry(self,state):
        self.editor,self.mol,self.pose=decode_snapshot(state,len(self.base[0]));self.extras=self.decode_extras(state,self.editor);x,L,labels,_,src=self.base;self.base=(x,L,labels,float(self.editor.cell[2,2]),src);self.z.set(str(self.editor.cell[2,2]));self.sync_placement();self.refresh()
    def undo(self):
        if self.undo_stack:
            self.redo_stack.append(self.snapshot());self.restore_geometry(self.undo_stack.pop())
    def redo(self):
        if self.redo_stack:
            self.undo_stack.append(self.snapshot());self.restore_geometry(self.redo_stack.pop())
    def sync_placement(self):
        vals=self.pose[2] if self.pose else [0]*6
        for v,x in zip(self.coords,vals):v.set(f'{float(x):.6f}')
        if self.page==1 and hasattr(self,'mol_info') and self.mol_info.winfo_exists():self.mol_info.configure(text=self.mol[2].get('filename','Molecule') if self.mol else self.t('Molekül yüklenmedi','No molecule loaded'));self.update_mol_list()
    def initial_placement(self):
        L=np.diag(self.editor.cell);r=self.mol[1];center=self.editor.p.mean(axis=0);z=float(self.editor.p[:,2].max()+3+r.mean(axis=0)[2]-r[:,2].min());return [L[0]/2,L[1]/2,z,0,0,0]
    def reset_placement(self):
        if not self.mol:raise ValueError(self.t('Önce molekül yükleyin.','Load a molecule first.'))
        for v,x in zip(self.coords,self.initial_placement()):v.set(repr(float(x)))
        self.apply_pose()
    def recheck_pose(self):
        if self.pose is not None:
            q,_,vals=self.pose;self.pose=(q,quality(self.editor.p,q,self.editor.cell),vals)
        self.extras=[(m,(p[0],quality(self.editor.p,p[0],self.editor.cell),p[2])) for m,p in self.extras]
    def open_mol(self):
        f=filedialog.askopenfilename(parent=self.root,initialdir=self.io_dir,filetypes=[('Molecule','*.xyz *.mol2 *.mol *.sdf *.pdb *.log *.out *.gjf *.com *.fchk *.fch *.chk'),(self.t('Tüm dosyalar','All files'),'*')]);
        if f:self.io_dir=str(Path(f).parent);self.load_mol(f)
    def load_mol(self,f):
        self.accept_mol(molecule(f))
    def accept_mol(self,m):
        if self.pose_pending():raise ValueError(self.t('Önce mevcut molekülün yerleşimini uygulayın.','Apply the current molecule placement first.'))
        m=(list(m[0]),np.asarray(m[1]).copy(),dict(m[2]));m[2]['studio_id']=uuid.uuid4().hex;m[2]['studio_order']=max([int(x[2].get('studio_order',0)) for x,_ in self.molecules()]+[0])+1
        if sum(len(mol[0]) for mol,_ in self.molecules())+len(m[0])+len(self.editor.sy)>1000:raise ValueError('Maximum 1000 atoms in the scene.')
        if len(self.extras)>=15:raise ValueError('Maximum 16 molecules.')
        self.remember()
        if self.pose is not None:self.extras.append((self.mol,self.pose))
        self.mol=m;self.pose=None;
        vals=self.initial_placement()
        if self.extras:
            # Try a lateral offset for newly loaded molecules; screen warns if crowded.
            vals[0]=(vals[0]+len(self.extras)*3.)%self.editor.cell[0,0]
        for v,x in zip(self.coords,vals):v.set(f'{x:.5f}')
        self.apply_pose(record=False);
        if self.page==1:self.mol_info.configure(text=self.mol[2].get('filename','Molecule'))
        if self.mol[2]['format'] in ('.log','.out','.fchk','.fch'):messagebox.showinfo(self.t('Gaussian geometrisi','Gaussian geometry'),self.t('Koordinatlar alındı. Optimizasyonun tamamlandığı doğrulanmadı.','Coordinates imported. Optimization completion is not verified.'),parent=self.root)
    def align(self):
        if not self.selected or any(i>=len(self.editor.sy) for i in self.selected):raise ValueError(self.t('Yüzeyde atom, bağ veya halka seçin.','Select a surface atom, bond or ring.'))
        kind={1:'atom',2:'bond'}.get(len(self.selected),'ring');center=rt.alignment_center(self.editor.p[self.selected],self.editor.cell,kind)
        for v,x in zip(self.coords[:2],center[:2]):v.set(f'{x:.6f}')
        self.apply_pose()
    def apply_pose(self,record=True):
        if not self.mol:raise ValueError(self.t('Önce molekül yükleyin.','Load a molecule first.'))
        vals=[float(v.get()) for v in self.coords];q=place(self.mol[1],vals[:3],vals[3:]);qc=quality(self.editor.p,q,self.editor.cell);
        if record:self.remember()
        self.pose=(q,qc,vals);self.sync_placement();self.refresh()
    def remove_mol(self):
        if self.mol:
            self.remember();self.mol,self.pose=self.extras.pop() if self.extras else (None,None);self.sync_placement();self.refresh()
    def active(self):
        sy=list(self.editor.sy);p=self.editor.p.copy();c=self.editor.cell.copy()
        for mol,pose in self.molecules():sy+=mol[0];p=np.vstack([p,pose[0]])
        return sy,p,c
    def refresh(self,preserve_camera=True):
        if self.editor is None:return
        old_camera=None
        if self.scene and preserve_camera:
            old_camera=vtk.vtkCamera();old_camera.DeepCopy(self.scene.ren.GetActiveCamera())
        sy,p,c=self.active();n=len(self.editor.sy);segments,ghosts=periodic_segments(self.editor.sy,self.editor.p,c)
        if not self.ghosts.get():
            real={tuple(np.round(v,7)) for v in self.editor.p}
            segments=[(a,b) for a,b in segments if tuple(np.round(a,7)) in real and tuple(np.round(b,7)) in real];ghosts=[]
        cut=len(segments)
        # Intramolecular heuristic only; never draw adsorption contacts as covalent bonds.
        for mol,pose in self.molecules():
            q=pose[0];rad={'H':.31,'C':.76,'N':.71,'O':.66,'F':.57,'S':1.05,'P':1.07,'Cl':1.02,'Br':1.2,'I':1.39}
            for i in range(len(q)):
                for j in range(i+1,len(q)):
                    if .35<np.linalg.norm(q[i]-q[j])<1.2*(rad.get(mol[0][i],1)+rad.get(mol[0][j],1)):segments.append([q[i].tolist(),q[j].tolist()])
        L=np.diag(c);z=self.editor.p[:,2].mean();corners=[[0,0,z],[L[0],0,z],[L[0],L[1],z],[0,L[1],z],[0,0,z]];
        if self.scene:self.win.RemoveRenderer(self.scene.ren)
        self.scene=StructureScene(dict(symbols=sy,positions=p.tolist(),segments=segments,ghosts=ghosts,corners=corners,surface_count=n,surface_segment_count=cut));self.scene.help.SetVisibility(False);self.scene.status.SetVisibility(False);self.scene.set_mode(self.mode);self.scene.ren.UseFXAAOff()
        if self.full_cell.get():
            vertices=[np.array([i*L[0],j*L[1],k*L[2]]) for i,j,k in __import__('itertools').product((0,1),repeat=3)];edges=[(a,b) for i,a in enumerate(vertices) for b in vertices[i+1:] if np.count_nonzero(a!=b)==1];self.scene.tubes(edges,.025,(.43,.70,.79),.45);self.scene.fit('2')
        if not self.dark:self.scene.toggle_theme()
        self.win.AddRenderer(self.scene.ren)
        if old_camera is not None:
            self.scene.ren.GetActiveCamera().DeepCopy(old_camera);self.scene.ren.ResetCameraClippingRange()
        else:self.scene.ren.GetActiveCamera().Zoom(1.12)
        self.make_legend(sy);self.make_symbols(sy,p);self.selected=[];self.measure.set('');counts='  '.join(f'{e}: {k}' for e,k in sorted(Counter(sy).items()));self.details.set(f'{self.material} | {len(sy)} '+self.t('atom','atoms')+f'  |  {counts}  |  {L[0]:.2f} × {L[1]:.2f} × {L[2]:.2f} Å');s=''
        if self.pose:
            q=self.pose[1];s+=f"  |  "+self.t('Yüzey / görüntü mesafesi: ','Surface / image distance: ')+f"{q['minimum_surface_distance_A']:.2f} / {q['minimum_molecule_image_distance_A']:.2f} Å  |  "+(self.t('Etkin molekül: tarama geçti','Active molecule: screen passed') if q['screen_pass'] else self.t('Geometrik uyarı — yerleşimi kontrol edin','Geometry warning — review placement'))
        self.scene_qc=rt.scene_quality(self.editor.p,self.editor.cell,[pose[0] for _,pose in self.molecules()]);s+=self.t(f' | Molekül: {len(self.molecules())}',f' | Molecules: {len(self.molecules())}') if self.molecules() else '';
        if not self.scene_qc['screen_pass']:s+=self.t(' | Geometrik uyarı',' | Geometry warning')
        self.defect_qc=None
        if len(self.editor.sy)<len(self.base[0]):
            try:
                self.defect_qc=dt.descriptors(self.editor.p,self.editor.cell);self.defect_qc['screen_pass']=dt.screen_pass(self.defect_qc)
                if not self.defect_qc['screen_pass']:s+=self.t(' | Kusur bağlantı uyarısı',' | Defect connectivity warning')
            except ValueError as exc:
                self.defect_qc={'screen_pass':False,'not_evaluated':str(exc)};s+=self.t(' | Kusur kontrolü değerlendirilemedi',' | Defect screen unavailable')
        self.status.set(s.lstrip(' |'));self.update_grid();self.schedule();self.update_document_status()
    def toggle_cell(self):
        self.refresh()
    def make_legend(self,sy):
        for w in self.legend.winfo_children():w.destroy()
        for j,e in enumerate(sorted(set(sy))):
            f=ttk.Frame(self.legend,style='Card.TFrame');f.grid(row=j//10,column=j%10,sticky='w',padx=(0,8));dot=tk.Canvas(f,width=15,height=15,bg=self.card,highlightthickness=0);dot.create_oval(2,2,13,13,fill=element_hex(e),outline=self.fg);dot.pack(side='left');ttk.Label(f,text=e,style='Card.TLabel').pack(side='left')
    def make_symbols(self,sy,p):
        self.symbol_actor=symbol_actor(self.scene,self.label_mode,len(self.editor.sy),size=12 if self.label_mode=='key' else 11)
    def toggle_symbols(self,event=None):
        self.label_mode=('none','key','all')[self.label_choice.current()] if hasattr(self,'label_choice') else self.label_var.get()
        if self.scene:
            self.scene.ren.RemoveViewProp(self.symbol_actor);self.make_symbols(self.scene.sy,self.scene.r);self.schedule()
    def select_formats(self,value):
        for v in self.output.values():v.set(value)
        self.update_export_hint()
    def update_export_hint(self):
        n=sum(v.get() for v in self.output.values())
        if self.output['gaussian'].get():self.gauss_panel.pack(fill='x')
        else:self.gauss_panel.pack_forget()
        self.export_hint.configure(text=self.t('Bir format seçin.','Select a format.') if not n else self.t('Tek dosya + metadata.json','Single file + metadata.json') if n==1 else self.t(f'{n} format → ZIP arşivi + metadata',f'{n} formats → ZIP archive + metadata'))
    def export(self):
        if self.build_pending() and not messagebox.askyesno(self.t('Bekleyen ayarlar','Pending settings'),self.t('Yeni yapı ayarları uygulanmadı. Etkin model dışa aktarılsın mı?','New build settings are unapplied. Export active model?'),parent=self.root):return
        if self.pose and not np.allclose([float(v.get()) for v in self.coords],self.pose[2],rtol=0,atol=5.1e-7):raise ValueError(self.t('Koordinatlar değişti. Molekül sekmesinde Yerleşimi uygula düğmesine basın.','Coordinates changed. Apply placement in the Molecule tab.'))
        if not self.scene_qc['screen_pass'] and not messagebox.askyesno(self.t('Geometrik uyarı','Geometry warning'),self.t('Yerleşim taramayı geçmedi. Uyarılı geometriyi yine de kaydetmek istiyor musunuz?','Placement failed the geometric screen. Export flagged geometry anyway?')):return
        if self.defect_qc is not None and not self.defect_qc['screen_pass'] and not messagebox.askyesno(self.t('Kusur geometrisi uyarısı','Defect geometry warning'),self.t('Kusur bağlantı kontrolü geçmedi veya değerlendirilemedi. Uyarılı geometriyi yine de kaydet?','Defect screen failed or is unavailable. Export flagged geometry anyway?'),parent=self.root):return
        formats=[k for k,v in self.output.items() if v.get()];gauss='gaussian' in formats
        if not formats:raise ValueError(self.t('En az bir format seçin.','Select at least one format.'))
        sy,r,c=self.active();meta={'material':self.material,'reference_doi':ml.MATERIALS[self.material]['doi'],'reference':self.editor.source,'edits':self.editor.log,'original_indices':self.editor.ids,'catalog_index':self.idx,'catalog_configuration':self.models[self.idx][0],'surface_atom_count':len(self.editor.sy),'reference_ring_counts':self.rings,'molecule_source':self.mol[2] if self.pose else None,'placement':{'centroid_A':self.pose[2][:3],'rotation_xyz_deg':self.pose[2][3:],'quality':self.pose[1]} if self.pose else None}
        if any(e.get('operation')=='defect_porosity' for e in self.editor.log):
            meta['defect_history']=[e for e in self.editor.log if e.get('operation')=='defect_porosity']
            meta['removed_fraction_from_reference']=1-len(self.editor.sy)/len(self.base[0])
        if self.defect_qc is not None:meta['current_defect_graph']=self.defect_qc
        meta['molecules']=[rt.molecule_record(m,p) for m,p in self.molecules()];meta['geometry_screen']=self.scene_qc;finite=self.finite_geometry() if gauss and self.cap.get() else None
        charge,mult=(int(self.charge.get()),int(self.mult.get())) if gauss else (None,None)
        if len(formats)>1:desc,ext='ZIP archive','.zip'
        else:desc,ext,_=FORMATS[formats[0]]
        types=[(desc,'*'+ext)]
        if gauss and len(formats)==1:types.append(('Gaussian COM','*.com'))
        p=filedialog.asksaveasfilename(parent=self.root,initialdir=self.io_dir,title=self.t('Çıktıyı kaydet','Save output'),initialfile=self.material.lower()+ext,defaultextension=ext,filetypes=types)
        if not p:return
        paths=destinations(p,formats);overwrite=any(x.exists() for x in paths)
        if overwrite and not messagebox.askyesno(self.t('Üzerine yaz','Replace existing files'),self.t('Çıktı veya metadata zaten var. Üzerine yazılsın mı?','Output or metadata already exists. Replace?'),parent=self.root):return
        saved=save_outputs(p,sy,r,c,meta,formats,charge,mult,finite_cluster=finite,overwrite=overwrite);self.io_dir=str(saved[0].parent);messagebox.showinfo(self.t('Kaydedildi','Saved'),'\n'.join(map(str,saved)),parent=self.root)
    def schedule(self):
        if self.scene and self.pending is None:self.pending=self.root.after(30,self.draw)
    def draw(self):
        self.pending=None
        if not self.scene:return
        w,h=max(2,self.canvas.winfo_width()),max(2,self.canvas.winfo_height());self.win.SetSize(w,h);self.win.Render();f=vtk.vtkWindowToImageFilter();f.SetInput(self.win);f.ReadFrontBufferOff();f.Update();a=vtk_to_numpy(f.GetOutput().GetPointData().GetScalars()).reshape(h,w,-1)[::-1].copy();im=Image.fromarray(a);draw_axes(im,self.scene.ren.GetActiveCamera(),self.dark);self.frame_image=im;self.show_frame()
    def press(self,e):
        self.drag=(e.x,e.y);self.press_origin=self.drag;self.drag_group=None;self.drag_delta=np.zeros(3)
        if self.scene and self.move_mode!='view' and not e.state&1:
            i=self.scene.pick_display(e.x,self.canvas.winfo_height()-1-e.y)
            group=None if i is None else ('surface' if i<len(self.editor.sy) else 'molecule')
            if group==self.move_mode:
                self.drag_group=group;self.scene.clear();self.symbol_actor.SetVisibility(False)
                self.measure.set(self.t('Grup seçildi — rijit taşıma','Group selected — rigid translation'));self.schedule()
        if self.scene and e.state&1:
            i=self.scene.pick_display(e.x,self.canvas.winfo_height()-1-e.y)
            if i is not None:
                self.scene.select(i);self.selected=list(self.scene.selected);r=self.scene.r[i];s=f'{self.scene.sy[i]} #{i+1}  |  X {r[0]:.3f}  Y {r[1]:.3f}  Z {r[2]:.3f} Å'
                if len(self.selected)==2:
                    delta=self.scene.r[self.selected[0]]-self.scene.r[self.selected[1]];L=np.diag(self.editor.cell);mic=delta-np.rint(delta/L)*L;s+=self.t(' | Doğrudan: ',' | Direct: ')+f'{np.linalg.norm(delta):.3f} Å'+self.t(' | Periyodik (3B): ',' | Periodic (3D): ')+f'{np.linalg.norm(mic):.3f} Å'
                if len(self.selected) in (3,4):
                    try:s+=self.t(' | Açı: ',' | Angle: ') if len(self.selected)==3 else self.t(' | Dihedral: ',' | Dihedral: ');s+=f'{ml.geometric_measure(self.scene.r[self.selected]):.2f}° '+self.t('(doğrudan XYZ)','(direct XYZ)')
                    except ValueError:s+=self.t(' — tanımsız',' — undefined')
                self.measure.set(s);self.schedule()
    def release(self,e):
        if self.drag_group:
            group,d=self.drag_group,self.drag_delta.copy();self.drag_group=None;self.drag=None
            try:
                if np.linalg.norm(d)>1e-8:self.translate_group(group,d)
                else:self.refresh()
            except Exception as exc:
                self.refresh();messagebox.showerror(self.t('Taşıma başarısız','Translation failed'),str(exc),parent=self.root)
            return
        if self.scene and not e.state&1 and getattr(self,'press_origin',None) and np.linalg.norm(np.array([e.x,e.y])-self.press_origin)<5:
            i=self.scene.pick_display(e.x,self.canvas.winfo_height()-1-e.y)
            if i is not None:self.select_single(i)
        self.drag=None
    def select_single(self,i):
        self.scene.clear();self.scene.select(i);self.selected=[i];r=self.scene.r[i];self.measure.set(f'{self.scene.sy[i]} #{i+1} | X {r[0]:.3f} Y {r[1]:.3f} Z {r[2]:.3f} Å');self.schedule()
    def atom_menu(self,e):
        if not self.scene:return
        i=self.scene.pick_display(e.x,self.canvas.winfo_height()-1-e.y)
        if i is None:return
        if i not in self.selected:self.select_single(i)
        if any(j>=len(self.editor.sy) for j in self.selected):
            menu=tk.Menu(self.root,tearoff=False);menu.add_command(label=self.t("Molekülün tamamını seç","Select whole molecule"),command=lambda:self.guard(lambda:self.activate_clicked_molecule(i)));menu.add_command(label=self.t("Seçimi temizle","Clear selection"),command=self.clear_selection);menu.tk_popup(e.x_root,e.y_root);return
        menu=tk.Menu(self.root,tearoff=False,font=(self.family_font,11));menu.add_command(label=f'{len(self.selected)} '+self.t('seçili atom','selected atoms') if len(self.selected)>1 else f'{self.editor.sy[i]} #{self.editor.ids[i]}',state='disabled');menu.add_separator()
        for el in ('C','B','N','P','S','O','Si','F'):menu.add_command(label=self.t('Değiştir: ','Replace: ')+el,command=lambda el=el:self.guard(lambda:self.edit(el)))
        menu.add_command(label=self.t('Periyodik tablo…','Periodic table…'),command=lambda:self.guard(lambda:open_table(self,i)));menu.add_command(label=self.t('Element sembolü…','Element symbol…'),command=lambda:self.guard(self.custom_element));menu.add_command(label=self.t('Atomu sil (vakans)','Delete atom (vacancy)'),command=lambda:self.guard(lambda:self.edit(None)));menu.add_command(label=self.t('XYZ koordinatını düzenle…','Edit XYZ coordinates…'),command=lambda:self.guard(self.edit_xyz),state='normal' if len(self.selected)==1 else 'disabled');menu.add_command(label=self.t('Yüzeyin tamamını seç','Select whole surface'),command=lambda:self.select_group('surface'));menu.add_command(label=self.t('Seçimi temizle','Clear selection'),command=self.clear_selection);menu.add_command(label=self.t('Geri al','Undo'),command=lambda:self.guard(self.undo));menu.tk_popup(e.x_root,e.y_root)
    def edit_xyz(self):
        if len(self.selected)!=1 or self.selected[0]>=len(self.editor.sy):raise ValueError(self.t('Bir yüzey atomu seçin.','Select one surface atom.'))
        i=self.selected[0];w=tk.Toplevel(self.root);w.transient(self.root);w.title(self.t('Atom koordinatları','Atom coordinates'));w.configure(bg=self.bg);p=ttk.Frame(w,style='Card.TFrame',padding=16);p.pack(fill='both',expand=True)
        self.label(p,f'{self.editor.sy[i]} #{self.editor.ids[i]} · Å',f'{self.editor.sy[i]} #{self.editor.ids[i]} · Å','Title.TLabel').pack(anchor='w');v=[tk.StringVar(value=f'{x:.8f}') for x in self.editor.p[i]];self.vector_fields(p,v)
        self.label(p,'Geometri değişir; enerji optimizasyonu yapılmaz.','Changes geometry; no energy optimization.','Muted.TLabel',wraplength=270).pack(anchor='w',pady=5)
        def apply():
            q=np.array([float(x.get()) for x in v]);h=self.editor.cell[2,2]
            if not np.isfinite(q).all() or not 0<=q[2]<h:raise ValueError(self.t('Geçerli XYZ ve 0 ≤ Z < c gerekli.','Finite XYZ and 0 ≤ Z < c required.'))
            self.remember();old=self.editor.p[i].copy();self.editor.p[i]=q;self.editor.log.append({'operation':'coordinate_edit','original_index':self.editor.ids[i],'from_A':old.tolist(),'to_A':q.tolist()});self.recheck_pose();self.refresh();w.destroy()
        self.btn(p,'Uygula','Apply',apply,True).pack(fill='x');w.grab_set()
    def custom_element(self):
        e=simpledialog.askstring(self.t('Element','Element'),self.t('Element sembolü (ör. Al):','Element symbol (e.g. Al):'),parent=self.root)
        if e:self.edit(e.strip().capitalize())
    def apply_height(self):
        old=self.editor;h=float(self.z.get());p,c,dz=resize_height(old.p,old.cell,h,self.pose[0] if self.pose else None)
        if np.any(p[:,2]<0) or np.any(p[:,2]>=h):raise ValueError(self.t('Yüzey yeni hücrenin dışında kalır.','Surface would be outside resized cell.'))
        if any(np.any(q[0][:,2]+dz<0) or np.any(q[0][:,2]+dz>=h) for _,q in self.extras):raise ValueError('A molecule would be outside the resized cell.')
        self.remember();old.p=p;old.cell=c;self.extras=[(m,(q[0]+[0,0,dz],quality(p,q[0]+[0,0,dz],c),(np.asarray(q[2])+[0,0,dz,0,0,0]).tolist())) for m,q in self.extras];x,L,labels,_,source=self.base;self.base=(x,L,labels,h,source)
        if self.pose:
            vals=self.pose[2].copy();vals[2]+=dz
            for v,x in zip(self.coords,vals):v.set(str(x))
            q=self.pose[0].copy();q[:,2]+=dz;self.pose=(q,quality(p,q,c),vals)
        self.refresh()
    def finite_geometry(self):
        x,L,_,_,_=self.base
        # Original cut-bond directions are valid only for an unchanged lattice geometry (rigid translation allowed).
        delta=self.editor.p[:,:2]-x[np.asarray(self.editor.ids)-1]*L
        if np.max(np.abs(delta-delta[0]))>.05 or np.ptp(self.editor.p[:,2])>.05:raise ValueError(self.t('Yüzey koordinatları değişmiş; otomatik kenar H yönleri artık güvenilir değil.','Surface coordinates changed; automatic edge H directions are no longer reliable.'))
        s,p,orig=cap_edges(self.editor.sy,self.editor.p,self.editor.cell,x*L,self.editor.ids)
        for mol,pose in self.molecules():
            q=pose[0];d=np.linalg.norm(q[:,None]-p[None,:],axis=-1)
            if d.min()<.75:raise ValueError('Finite cluster and molecule contain overlapping atoms.')
            s+=mol[0];p=np.vstack([p,q])
        return s,p,orig
    def preview_caps(self):
        sy,p,orig=self.finite_geometry() if self.cap.get() else (*self.active()[:2],[])
        # Nonperiodic distance-based display; do not draw adsorption contacts as bonds.
        n=len(self.editor.sy)+len(orig);segments=[];molsegments=[]
        from scipy.spatial import cKDTree
        groups=[0]*n
        for j,(m,_) in enumerate(self.molecules(),1):groups += [j]*len(m[0])
        for a,b in cKDTree(p).query_pairs(1.85):
            if groups[a]==groups[b] and np.linalg.norm(p[a]-p[b])>.5:(segments if a<n else molsegments).append([p[a].tolist(),p[b].tolist()])
        out=StructureScene(dict(symbols=sy,positions=p.tolist(),segments=segments+molsegments,surface_count=n,surface_segment_count=len(segments)));out.ren.GetActiveCamera().DeepCopy(self.scene.ren.GetActiveCamera())
        w=tk.Toplevel(self.root);w.title(self.t('Sonlu küme önizlemesi','Finite cluster preview'));w.transient(self.root);w.configure(bg=self.bg)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'preview.png';publication_figure(out,path,1800,white=not self.dark,labels='key',surface_count=n);im=Image.open(path).copy();im.thumbnail((800,600));w.photo=ImageTk.PhotoImage(im)
        ttk.Label(w,image=w.photo).pack();ttk.Label(w,text=self.t(f'Kenar H: {len(orig)} · Başlangıç geometrisi; optimizasyon gerekir.',f'Edge H: {len(orig)} · Starting geometry; optimization required.'),wraplength=780).pack(padx=10,pady=8)
    def structure_info(self):
        sy,p,c=self.active();n=len(self.editor.sy);counts=Counter(self.editor.sy);formula=' '.join(f'{e}{v}' for e,v in sorted(counts.items()));pct=100*(n-counts.get('C',0))/n
        messagebox.showinfo(self.t('Yapı özeti','Structure summary'),f'{formula}\n'+self.t('Yüzey atomu','Surface atoms')+f': {n}\n'+self.t('Karbon dışı oran','Non-carbon fraction')+f': {pct:.3f} at.%\n'+self.t('Toplam atom','Total atoms')+f': {len(sy)}\n'+self.t('Hücre (Å)','Cell (Å)')+': '+ ' × '.join(f'{x:.3f}' for x in np.diag(c))+'\n'+self.editor.source,parent=self.root)
    def project_data(self):
        x,L,labels,src=self.ref;bx,bL,bl,bz,bs=self.base
        # Save the actual generated base, independent of uncommitted UI fields.
        nx,ny=np.rint(bL/L).astype(int);family=self.catalog_family
        return dict(reference=dict(x=x.tolist(),L=L.tolist(),labels=labels,source=src,material=self.material),nx=int(nx),ny=int(ny),family=family,index=self.idx,state=self.snapshot(),camera=camera_state(self.scene.ren.GetActiveCamera()),view=dict(page=self.page,mode=self.mode,grid=self.grid_mode,selection=self.selection_mode,labels=self.label_mode,ghosts=self.ghosts.get(),full_cell=self.full_cell.get(),dark=self.dark,language=self.lang),export=dict(formats=[k for k,v in self.output.items() if v.get()],charge=self.charge.get(),mult=self.mult.get(),cap=self.cap.get()))
    def signature(self):
        if not self.editor:return None
        # View/camera changes alone do not trigger save prompts; model, edits and export settings do.
        d=self.project_data();d.pop('camera');d.pop('view');return hashlib.sha256(json.dumps(d,sort_keys=True,allow_nan=False).encode()).hexdigest()
    def build_pending(self):
        if not self.editor:return False
        try:return self.material_choice.get()!=self.material or tuple(map(int,(self.nx.get(),self.ny.get())))!=tuple(np.rint(self.base[1]/self.ref[1]).astype(int)) or self.family.get()!=self.catalog_family or not np.isclose(float(self.z.get()),self.editor.cell[2,2],rtol=0,atol=1e-8)
        except (ValueError,AttributeError):return True
    def pose_pending(self):
        if self.pose is None:return False
        try:return not np.allclose([float(v.get()) for v in self.coords],self.pose[2],rtol=0,atol=5.1e-7)
        except ValueError:return True
    def dirty(self):return self.editor is not None and (self.saved_signature!=self.signature() or self.pose_pending())
    def mark_saved(self):self.saved_signature=self.signature();self.update_document_status()
    def update_document_status(self,*_):
        if not self.editor or self._initializing or not self.scene:return
        self.update_material_label();name=self.project_path.name if self.project_path else '';dirty=bool(name) and self.dirty();self.root.title('COLLUM'+(f' — {name}' if name else '')+(' *' if dirty else ''))
        if hasattr(self,'project_hint') and self.project_hint.winfo_exists():self.project_hint.configure(text=('* ' if dirty else '')+name[:21])
    def save_project(self,save_as=False):
        if self.pose_pending():raise ValueError(self.t('Önce yerleşimi uygulayın.','Apply placement before saving the project.'))
        if self.build_pending() and not messagebox.askyesno(self.t('Bekleyen ayarlar','Pending settings'),self.t('Henüz uygulanmamış yapı ayarları kaydedilmez. Etkin yapı kaydedilsin mi?','Unapplied build settings will not be saved. Save active structure?'),parent=self.root):return False
        p=self.project_path if self.project_path and not save_as else filedialog.asksaveasfilename(parent=self.root,initialdir=self.io_dir,initialfile=self.project_path.name if self.project_path else 'carbon.grs.json',defaultextension='.grs.json',filetypes=[('COLLUM project','*.grs.json'),('JSON','*.json')])
        if not p:return False
        if self.project_path and Path(p)==self.project_path and self.project_path.exists() and self.disk_signature and hashlib.sha256(self.project_path.read_bytes()).hexdigest()!=self.disk_signature:
            if not messagebox.askyesno(self.t('Dosya değişmiş','File changed'),self.t('Dosya başka bir işlem tarafından değiştirilmiş. Üzerine yazılsın mı?','File changed outside the application. Overwrite?'),parent=self.root):return False
        write_project(p,self.project_data());self.project_path=Path(p);self.disk_signature=hashlib.sha256(self.project_path.read_bytes()).hexdigest();self.io_dir=str(self.project_path.parent);self.mark_saved();self.status.set(self.t('Proje kaydedildi: ','Project saved: ')+str(p));return True
    def load_project(self,path):
        d=read_project(path);r=d['reference'];x=np.asarray(r['x'],float);L=np.asarray(r['L'],float);labels=list(r['labels']);nx,ny=d['nx'],d['ny']
        name=r.get('material',ml.name_from_source(r['source']))
        if name not in ml.MATERIALS or type(nx)!=int or type(ny)!=int or not 1<=nx<=4 or not 1<=ny<=4:raise ValueError('Invalid project reference.')
        ref=(x,L,labels,str(r['source']));family=d['family'];bx,bL,bl,src,qc,rings,models=ml.build_catalog(ref,name,nx,ny,family);idx=d['index'];ed,mol,pose=decode_snapshot(d['state'],len(bx));extras=self.decode_extras(d['state'],ed,pose);
        if type(idx)!=int or not 0<=idx<len(models) or not np.allclose(np.diag(ed.cell)[:2],bL):raise ValueError('Invalid project catalog or cell.')
        cam=vtk.vtkCamera();restore_camera(cam,d['camera']);v=d['view'];ex=d['export']
        if v.get('page',0) not in (0,1,2) or v['mode'] not in ('b','w','v','l','p') or v.get('grid','off') not in GRID_MODES or v.get('selection','rect') not in ('rect','lasso') or v['labels'] not in ('none','key','all') or v['language'] not in ('tr','en') or any(k not in self.output for k in ex['formats']):raise ValueError('Invalid project view or export preferences.')
        self.material=name;self.material_choice.set(name);self.ref=ref;self.catalog_family=family;self.base=(bx,bL,bl,float(ed.cell[2,2]),ref[3]);self.qc=qc;self.rings=rings;self.models=models;self.idx=idx;self.editor=ed;self.mol=mol;self.pose=pose;self.extras=extras;self.undo_stack.clear();self.redo_stack.clear();self.nx.set(str(nx));self.ny.set(str(ny));self.z.set(str(ed.cell[2,2]));self.family.set(family);self.mode=v['mode'];self.label_mode=v['labels'];self.ghosts.set(v['ghosts']);self.full_cell.set(v['full_cell']);self.dark=v['dark'];self.lang=v['language'];self.charge.set(ex['charge']);self.mult.set(ex['mult']);self.cap.set(ex['cap']);self.move_mode='view';self.grid_mode=v.get('grid','off');self.selection_mode=v.get('selection','rect');self.page=int(v.get('page',0))
        for k,var in self.output.items():var.set(k in ex['formats'])
        self.selected=[];self.measure.set('');self.ensure_molecule_ids();self.sync_placement();self.build_ui();self.scene.ren.GetActiveCamera().DeepCopy(cam);self.scene.ren.ResetCameraClippingRange();self.schedule();self.project_path=Path(path);self.disk_signature=hashlib.sha256(self.project_path.read_bytes()).hexdigest();self.io_dir=str(self.project_path.parent);self.mark_saved()
    def open_project(self):
        p=filedialog.askopenfilename(parent=self.root,initialdir=self.io_dir,filetypes=[('COLLUM project','*.grs.json *.json')]);
        if p and self.confirm_discard():self.load_project(p)
    def open_smiles(self):
        s=simpledialog.askstring('SMILES',self.t('Molekülün SMILES gösterimi:','Molecule SMILES:'),parent=self.root)
        if s:self.accept_mol(from_smiles(s))
    def open_pubchem(self):
        if self.fetch_busy:return
        s=simpledialog.askstring('PubChem',self.t('Bileşik adı veya CID:','Compound name or CID:'),parent=self.root)
        if not s:return
        self.fetch_busy=True;self.fetch_editor=self.editor;self.status.set(self.t('PubChem sorgulanıyor…','Querying PubChem…'))
        def worker():
            try:self.fetch_queue.put((True,pubchem(s)))
            except Exception as exc:self.fetch_queue.put((False,str(exc)))
        threading.Thread(target=worker,daemon=True).start();self.root.after(100,self.poll_pubchem)
    def poll_pubchem(self):
        try:ok,result=self.fetch_queue.get_nowait()
        except queue.Empty:self.root.after(100,self.poll_pubchem);return
        self.fetch_busy=False
        if ok and self.fetch_editor is self.editor:self.guard(lambda:self.accept_mol(result))
        elif ok:self.status.set(self.t('PubChem sonucu eski modele ait; eklenmedi.','PubChem result belongs to previous model; not added.'))
        else:messagebox.showerror('PubChem',result,parent=self.root)
    def change_move_mode(self,event=None):
        self.move_mode=('view','molecule','surface')[self.move_choice.current()]
    def translate_group(self,group,delta):
        if group not in ('surface','molecule') or group=='molecule' and self.pose is None:raise ValueError('No active group.')
        p=self.editor.p if group=='surface' else self.pose[0];d=bounded_delta(p,self.editor.cell,delta)
        self.remember()
        if group=='surface':
            self.editor.p=self.editor.p+d;self.editor.log.append({'operation':'rigid_surface_translation','delta_A':d.tolist()});self.recheck_pose()
        else:
            vals=self.pose[2].copy();vals[:3]=(np.asarray(vals[:3])+d).tolist();q=place(self.mol[1],vals[:3],vals[3:]);self.pose=(q,quality(self.editor.p,q,self.editor.cell),vals);self.sync_placement()
        self.refresh()
    def move(self,e):
        if self.scene and self.drag and not e.state&1:
            if self.move_mode!='view':
                if self.drag_group:
                    d=screen_delta(self.scene.ren.GetActiveCamera(),e.x-self.press_origin[0],e.y-self.press_origin[1],self.canvas.winfo_height());p=self.editor.p if self.drag_group=='surface' else self.pose[0];self.drag_delta=bounded_delta(p,self.editor.cell,d);self.scene.preview_translation(self.drag_group,self.drag_delta);self.scene.ren.ResetCameraClippingRange();self.schedule()
                return
            x,y=self.drag;cam=self.scene.ren.GetActiveCamera();cam.Azimuth((x-e.x)*.45);cam.Elevation((e.y-y)*.45);cam.OrthogonalizeViewUp();self.scene.ren.ResetCameraClippingRange();self.drag=(e.x,e.y);self.schedule()
    def set_selection_mode(self,mode):
        self.selection_mode=mode
        for k,b in self.selection_buttons.items():b.configure(style='Accent.TButton' if k==mode else 'Tool.TButton')
        self.measure.set(self.t('Sağ tuşla veya Seç modunda sol tuşla sürükleyin.','Right-drag, or left-drag in Select mode.'))
    def clear_selection(self):
        self.selection_path=[];self.selected=[]
        if self.scene:self.scene.clear();self.measure.set('');self.schedule()
    def select_group(self,group):
        n=len(self.editor.sy);self.set_area(list(range(n)) if group=='surface' else list(range(self.active_start(),len(self.scene.sy))))
    def set_area(self,indices):
        self.selected=list(indices);self.scene.select_area(indices);n=len(self.editor.sy);a=sum(i<n for i in indices);b=len(indices)-a;self.measure.set(self.t(f'{len(indices)} atom seçildi: {a} yüzey, {b} molekül (tüm derinlikler).',f'{len(indices)} atoms selected: {a} surface, {b} molecule (all depths).'));self.schedule()
    def show_frame(self):
        if self.frame_image is None:return
        im=self.frame_image.copy()
        if self.selection_path:draw_selection(im,self.selection_path,self.selection_mode,self.dark)
        self.photo=ImageTk.PhotoImage(im);self.canvas.configure(image=self.photo)
    def right_press(self,e):
        self.selection_path=[(e.x,e.y)];self.right_origin=(e.x,e.y)
    def right_drag(self,e):
        if not self.selection_path:return
        p=(e.x,e.y)
        if self.selection_mode=='rect':self.selection_path=[self.selection_path[0],p]
        elif np.linalg.norm(np.asarray(p)-self.selection_path[-1])>=3:self.selection_path.append(p)
        self.show_frame()
    def right_release(self,e):
        path=self.selection_path;self.selection_path=[]
        if not path:return
        p=(e.x,e.y)
        if len(path)<2 and np.linalg.norm(np.asarray(p)-self.right_origin)<5:self.show_frame();self.atom_menu(e);return
        if self.selection_mode=='rect':path=[path[0],p]
        else:path=path+[p]
        points=project_points(self.scene.ren,self.scene.r,self.canvas.winfo_height());self.set_area(area_indices(points,path,self.selection_mode));self.show_frame()
    def choose_grid(self,event=None):
        self.grid_mode=GRID_MODES[self.grid_choice.current()];self.update_grid();self.schedule()
    def update_grid(self):
        if not self.scene:return
        for a in self.grid_actors:self.scene.ren.RemoveViewProp(a)
        self.grid_actors,step=add_grid(self.scene,self.editor.cell,self.grid_mode,self.dark)
        if hasattr(self,'grid_hint') and self.grid_hint.winfo_exists():self.grid_hint.configure(text='' if self.grid_mode=='off' else f'{step:g} Å · '+self.t('Hücre orijini','Cell origin'))
    def choose_style(self,event=None):
        self.mode=('b','w','v','l','p')[self.style_choice.current()];self.scene.set_mode(self.mode);self.schedule()
    def pan_start(self,e):
        self.pan_origin=(e.x,e.y);self.middle_group=None;self.middle_delta=np.zeros(3)
        if not self.scene:return
        i=self.scene.pick_display(e.x,self.canvas.winfo_height()-1-e.y);n=len(self.editor.sy)
        if i is not None and i in self.selected:
            if all(j<n for j in self.selected):
                self.middle_group='surface' if len(self.selected)==n else 'subset'
            elif all(j>=self.active_start() for j in self.selected):
                self.middle_group='molecule';self.select_group('molecule')
            elif all(j>=n for j in self.selected):
                self.measure.set(self.t('Önce listeden etkin molekülü seçin.','Select the active molecule from the list first.'))
            else:self.measure.set(self.t('Karma seçim: önce yalnızca yüzeyi veya molekülü seçin.','Mixed selection: select surface or molecule only.'))
        self.middle_origin=(e.x,e.y)
    def pan_move(self,e):
        if not self.scene or not hasattr(self,'pan_origin'):return
        x,y=self.pan_origin;cam=self.scene.ren.GetActiveCamera()
        if self.middle_group:
            group=self.middle_group;d=screen_delta(cam,e.x-self.middle_origin[0],e.y-self.middle_origin[1],self.canvas.winfo_height());p=self.editor.p if group=='surface' else self.pose[0] if group=='molecule' else self.editor.p[self.selected];self.middle_delta=bounded_delta(p,self.editor.cell,d)
            if group!='subset' and not (group=='molecule' and self.extras):self.scene.preview_translation(group,self.middle_delta);self.symbol_actor.SetVisibility(False)
            for marker in self.scene.markers:marker.SetPosition(*self.middle_delta)
            # Subset drag previews selection markers; commit coordinates on release.
            self.measure.set(self.t('Öteleme','Translation')+f' Δ = {self.middle_delta[0]:.2f}, {self.middle_delta[1]:.2f}, {self.middle_delta[2]:.2f} Å');self.scene.ren.ResetCameraClippingRange();self.schedule();return
        d=screen_delta(cam,x-e.x,y-e.y,self.canvas.winfo_height());cam.SetPosition(*(np.asarray(cam.GetPosition())+d));cam.SetFocalPoint(*(np.asarray(cam.GetFocalPoint())+d));self.pan_origin=(e.x,e.y);self.schedule()
    def pan_end(self,e):
        group=getattr(self,'middle_group',None);self.middle_group=None
        if not group:return
        d=self.middle_delta.copy()
        if np.linalg.norm(d)<1e-8:
            self.refresh();return
        if group=='subset':
            ids=self.selected.copy();self.remember();self.editor.p[ids]+=d;self.editor.log.append({'operation':'selected_surface_translation','original_indices':[self.editor.ids[i] for i in ids],'delta_A':d.tolist()});self.recheck_pose();self.refresh()
        else:self.guard(lambda:self.translate_group(group,d))
    def zoom(self,f):
        if self.scene:self.scene.ren.GetActiveCamera().Zoom(f);self.schedule()
    def camera(self,v):
        if self.scene:self.scene.fit(v);self.schedule()
    def cycle_mode(self):
        self.mode={'b':'w','w':'v','v':'l','l':'p','p':'b'}[self.mode];self.scene.set_mode(self.mode);self.schedule()
    def png(self):
        if not self.scene:return
        w=tk.Toplevel(self.root);w.title(self.t('Bilimsel görsel','Scientific figure'));w.transient(self.root);w.configure(bg=self.bg);w.resizable(False,False)
        p=ttk.Frame(w,style='Card.TFrame',padding=18);p.pack(fill='both',expand=True)
        self.label(p,'Yayın görseli','Publication figure','Title.TLabel').pack(anchor='w',pady=(0,8))
        width=tk.StringVar(value='2400');bg=tk.BooleanVar(value=True);transparent=tk.BooleanVar(value=False);size=tk.StringVar(value='1.0');cell=tk.BooleanVar(value=False);fmt=tk.StringVar(value='PNG');ghost=tk.BooleanVar(value=False)
        f=self.row(p);self.label(f,'Genişlik (piksel)','Width (pixels)').pack(side='left');ttk.Combobox(f,textvariable=width,values=('1800','2400','3600'),state='readonly',width=9).pack(side='right')
        f=self.row(p);self.label(f,'Dosya biçimi','File format').pack(side='left');ttk.Combobox(f,textvariable=fmt,values=('PNG','TIFF'),state='readonly',width=9).pack(side='right')
        f=self.row(p);self.label(f,'Etiketler','Labels').pack(side='left');labelbox=ttk.Combobox(f,state='readonly',width=15,values=(self.t('Kapalı','Off'),self.t('Heteroatomlar','Heteroatoms'),self.t('Tüm atomlar','All atoms')));labelbox.current(('none','key','all').index(self.label_mode));labelbox.pack(side='right')
        ttk.Checkbutton(p,text=self.t('Beyaz arka plan','White background'),variable=bg).pack(anchor='w',pady=4);ttk.Checkbutton(p,text=self.t('Şeffaf arka plan (PNG)','Transparent background (PNG)'),variable=transparent).pack(anchor='w',pady=4);f=self.row(p);self.label(f,'Atom ve bağ boyutu','Atom & bond scale').pack(side='left');ttk.Combobox(f,textvariable=size,values=('0.75','1.0','1.25','1.5'),state='readonly',width=8).pack(side='right');ttk.Checkbutton(p,text=self.t('Hücre sınırlarını göster','Show cell boundaries'),variable=cell).pack(anchor='w',pady=4)
        ttk.Checkbutton(p,text=self.t('Periyodik komşuları göster','Show periodic neighbors'),variable=ghost).pack(anchor='w',pady=4)
        self.label(p,'Açı ve gösterim korunur; yapı görsele sığdırılır. Seçim işaretleri kaydedilmez. 600 dpi; PNG veya TIFF.','Keeps view angle and representation; fits structure to figure. No selection marks. 600 dpi; PNG or TIFF.','Muted.TLabel',wraplength=325).pack(anchor='w',pady=8)
        def save():
            ext='.png' if fmt.get()=='PNG' else '.tiff'
            path=filedialog.asksaveasfilename(parent=w,initialdir=self.io_dir,initialfile=self.material.lower()+ext,defaultextension=ext,filetypes=[(fmt.get(),'*'+ext)]);
            if not path:return
            if Path(path).suffix.lower() not in ('.png','.tif','.tiff'):raise ValueError('PNG or TIFF required.')
            self.save_figure(path,int(width.get()),bg.get(),cell.get(),labels=('none','key','all')[labelbox.current()],ghosts=ghost.get(),transparent=transparent.get(),scale=float(size.get()));self.io_dir=str(Path(path).parent);w.destroy()
        self.btn(p,'Görseli kaydet…','Save figure…',save,True).pack(fill='x');w.grab_set()
    def save_figure(self,p,width=2400,white=True,cell=False,labels=None,ghosts=False,transparent=False,scale=1.):
        edges=None
        if cell and self.full_cell.get():
            L=np.diag(self.editor.cell);vertices=[np.array([i*L[0],j*L[1],k*L[2]]) for i,j,k in __import__('itertools').product((0,1),repeat=3)];edges=[(a,b) for i,a in enumerate(vertices) for b in vertices[i+1:] if np.count_nonzero(a!=b)==1]
        return publication_figure(self.scene,p,width,self.canvas.winfo_width()/max(1,self.canvas.winfo_height()),white,self.label_mode if labels is None else labels,len(self.editor.sy),cell,edges,show_ghosts=ghosts,transparent=transparent,scale=scale)
    def confirm_discard(self,include_build_draft=True):
        if not self.dirty():
            if include_build_draft and self.build_pending():return messagebox.askyesno(self.t('Bekleyen ayarlar','Pending settings'),self.t('Uygulanmamış yapı ayarları kaybolacak. Devam?','Unapplied build settings will be lost. Continue?'),parent=self.root)
            return True
        answer=messagebox.askyesnocancel(self.t('Kaydedilmemiş proje','Unsaved project'),self.t('Değişiklikleri kaydetmek ister misiniz?','Save changes before continuing?'),parent=self.root)
        if answer is None:return False
        return self.save_project() if answer else True
    def generate_confirmed(self):
        if self.confirm_discard(include_build_draft=False):self.generate();self.project_path=None;self.update_document_status()
    def molecules(self):
        return self.extras+([(self.mol,self.pose)] if self.pose is not None else [])
    def active_start(self):
        return len(self.editor.sy)+sum(len(m[0]) for m,_ in self.extras)
    def snapshot(self):
        return dict(snapshot(self.editor,self.mol,self.pose),extra_molecules=[rt.molecule_record(m,p) for m,p in self.extras])
    def decode_extras(self,state,editor,pose=None):
        records=state.get('extra_molecules',[])
        if len(records)>15:raise ValueError('Too many molecules.')
        extras=[rt.decode_record(x,editor.p,editor.cell) for x in records]
        if len(editor.sy)+sum(len(m[0]) for m,_ in extras)+(len(pose[0]) if pose is not None else len(state.get('molecule',{}).get('symbols',[])) if state.get('molecule') else 0)>1000:raise ValueError('Scene exceeds atom limit.')
        return extras
    def ensure_molecule_ids(self):
        mols=self.molecules();used=set();next_order=max([m[2].get('studio_order',0) for m,_ in mols if type(m[2].get('studio_order')) is int]+[0])+1
        for m,_ in mols:
            if not isinstance(m[2].get('studio_id'),str) or not m[2]['studio_id'] or m[2]['studio_id'] in used or type(m[2].get('studio_order')) is not int:m[2]['studio_id']=uuid.uuid4().hex;m[2]['studio_order']=next_order;next_order+=1
            used.add(m[2]['studio_id'])
    def update_mol_list(self):
        if self.page!=1 or not hasattr(self,'mol_choice') or not self.mol_choice.winfo_exists():return
        self.ensure_molecule_ids();mols=self.molecules()
        self.mol_display_indices=sorted(range(len(mols)),key=lambda i:(mols[i][0][2].get('studio_order',0),mols[i][0][2]['studio_id']))
        items=[f"M{mols[i][0][2].get('studio_order',i+1)} · {mols[i][0][2].get('filename','Molecule')}" for i in self.mol_display_indices];self.mol_choice.configure(values=items)
        if items:self.mol_choice.current(self.mol_display_indices.index(len(mols)-1))
        else:self.mol_choice.set('')
    def activate_clicked_molecule(self,i):
        n=len(self.editor.sy)
        for j,(m,_) in enumerate(self.molecules()):
            if n<=i<n+len(m[0]):
                self.activate_molecule(j);self.select_group("molecule");return
            n+=len(m[0])
    def switch_molecule(self):
        i=self.mol_choice.current()
        if i>=0:self.activate_molecule(self.mol_display_indices[i])
    def activate_molecule(self,i):
        if not 0<=i<len(self.extras):return
        if self.pose_pending():self.update_mol_list();raise ValueError(self.t('Önce yerleşimi uygulayın.','Apply placement first.'))
        m,p=self.extras.pop(i);self.extras.append((self.mol,self.pose));self.mol,self.pose=m,p;self.sync_placement();self.refresh()
    def duplicate_molecule(self):
        if not self.mol:raise ValueError(self.t('Önce molekül yükleyin.','Load a molecule first.'))
        self.accept_mol((self.mol[0].copy(),self.mol[1].copy(),dict(self.mol[2])))
    def remove_all_molecules(self):
        if self.mol:self.remember();self.extras=[];self.mol=None;self.pose=None;self.sync_placement();self.refresh()
    def export_catalog(self):
        if not self.models:raise ValueError(self.t('Önce katalog oluşturun.','Generate a catalog first.'))
        if not messagebox.askyesno(self.t('Katalog dışa aktarımı','Catalog export'),self.t(f'{len(self.models)} düzenlenmemiş katalog modeli (XYZ, CIF, POSCAR, QE geometri kartı). Manuel düzenlemeler ve moleküller dahil değildir. Devam edilsin mi?',f'{len(self.models)} unedited catalog models (XYZ, CIF, POSCAR, QE geometry cards). Manual edits and molecules are excluded. Continue?'),parent=self.root):return
        p=filedialog.asksaveasfilename(parent=self.root,initialdir=self.io_dir,initialfile=self.material.lower()+'_catalog.zip',defaultextension='.zip',filetypes=[('ZIP','*.zip')])
        if not p:return
        dest=Path(p).with_suffix('.zip')
        if dest.exists() and not messagebox.askyesno(self.t('Üzerine yaz','Replace'),str(dest),parent=self.root):return
        self.root.configure(cursor='watch');self.root.update_idletasks()
        try:out=rt.catalog_zip(dest,self.base,self.models,self.material,self.catalog_family,overwrite=True,symmetry_tolerance_A=0.06)
        finally:self.root.configure(cursor='')
        self.io_dir=str(out.parent);messagebox.showinfo(self.t('Kaydedildi','Saved'),str(out),parent=self.root)
    def close(self,force=False):
        if not force and not self.confirm_discard():return False
        if self.pending:self.root.after_cancel(self.pending)
        if self._tip_job is not None:self.root.after_cancel(self._tip_job);self._tip_job=None
        self.win.Finalize();self.root.destroy();return True

if __name__=='__main__':
    root=tk.Tk();app=Studio(root,load_default=False);print('COLLUM typography:',app.font_info,flush=True);root.mainloop()
