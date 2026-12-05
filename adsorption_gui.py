"""Adsorption workspace; called from the existing catalog GUI."""
import hashlib,json,shutil,sys,tempfile,threading,subprocess,queue
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from mpl_toolkits.mplot3d.art3d import Line3DCollection
import adsorption as a
import grs_gui as base

class AdsorptionWindow:
    def __init__(self,app,parent=None):
        self.app=app; self.win=parent if parent is not None else tk.Toplevel(app.root)
        if parent is None:self.win.title('Graphsene Studio | Adsorption workspace');self.win.geometry('1200x760');self.win.minsize(950,600)
        self.timer=None;self.advanced_widgets=[]
        self.xy=app.xy.copy(); self.info=dict(app.info); self.L=np.array(self.info['cell_A'][:2]);self.row=dict(app.current);self.sy=base.symbols_for(self.row,len(self.xy));self.jobs=queue.Queue();self.result=None;self.busy=False
        self.path=tk.StringVar(value=str(base.ROOT/'examples'/'5_fluorouracil.xyz')); self.mode=tk.StringVar(value='Dopants + rings');self.height=tk.StringVar(value='3.0');self.z=tk.StringVar(value=str(max(25,self.info['cell_A'][2])));self.az=tk.StringVar(value='4');self.min_dist=tk.StringVar(value='2.0');self.image_dist=tk.StringVar(value='3.0');self.tilts=tk.StringVar(value='0,45,90');self.dedup=tk.BooleanVar(value=True);self.status=tk.StringVar(value='Load molecule and generate geometrical candidates.');self.selection=tk.StringVar(value='No pose selected')
        top=ttk.Frame(self.win,padding=10);top.pack(fill='x');ttk.Label(top,text='ADSORPTION WORKSPACE',style='Section.TLabel').pack(side='left');
        if parent is not None:ttk.Button(top,text='Load selected model',command=app.reload_adsorption).pack(side='left',padx=10)
        ttk.Label(top,text=f"Surface: {self.row['id']} | {len(self.sy)} atoms | Unrelaxed").pack(side='right')
        main=ttk.Panedwindow(self.win,orient='horizontal');main.pack(fill='both',expand=True,padx=10,pady=6);left=ttk.Frame(main,padding=5);right=ttk.Frame(main,padding=5);main.add(left,weight=1);main.add(right,weight=3)
        settings=ttk.Labelframe(left,text='Molecule and sampling',padding=8);settings.pack(fill='x');ttk.Entry(settings,textvariable=self.path,width=28).pack(fill='x');ttk.Button(settings,text='Browse XYZ',command=self.browse).pack(fill='x',pady=3)
        ttk.Label(settings,text='Site family').pack(anchor='w');ttk.Combobox(settings,textvariable=self.mode,values=['Dopants + rings','All','Atoms','Bonds','Rings'],state='readonly').pack(fill='x')
        for name,var in [('Cell height (A)',self.z),('Lowest atom height (A)',self.height),('Azimuth samples',self.az),('Tilts (degrees)',self.tilts),('Min surface distance (A)',self.min_dist),('Min image distance (A)',self.image_dist)]:
            line=ttk.Frame(settings);line.pack(fill='x',pady=2);ttk.Label(line,text=name).pack(side='left');ttk.Entry(line,textvariable=var,width=8).pack(side='right')
            if var in (self.z,self.az,self.min_dist,self.image_dist,self.tilts):self.advanced_widgets.append(line)
        self.dedup_check=ttk.Checkbutton(settings,text='Remove repeated coordinates',variable=self.dedup);self.dedup_check.pack(anchor='w',pady=2)
        self.settings_summary=tk.StringVar();ttk.Label(settings,textvariable=self.settings_summary,wraplength=330,justify='left').pack(anchor='w',pady=4)
        self.btn=ttk.Button(settings,text='Generate adsorption poses',style='Accent.TButton',command=self.generate);self.btn.pack(fill='x',pady=5)
        cat=ttk.Labelframe(left,text='Accepted poses (not energy ranked)',padding=5);cat.pack(fill='both',expand=True,pady=7);self.tree=ttk.Treeview(cat,columns=('site','tilt','az'),show='headings',selectmode='extended',height=6)
        for key,label,width in [('site','Site',130),('tilt','Tilt',55),('az','Azimuth',65)]:self.tree.heading(key,text=label);self.tree.column(key,width=width)
        sc=ttk.Scrollbar(cat,command=self.tree.yview);self.tree.configure(yscrollcommand=sc.set);sc.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True);self.tree.bind('<<TreeviewSelect>>',self.preview)
        bar=ttk.Frame(right);bar.pack(fill='x');ttk.Button(bar,text='Native 3D (VTK)',command=self.vtk).pack(side='left');ttk.Button(bar,text='Use pose for DFT',command=self.use_dft,style='Accent.TButton').pack(side='left',padx=5);ttk.Button(bar,text='Export selected',command=lambda:self.export(False)).pack(side='right');ttk.Button(bar,text='Export all',command=lambda:self.export(True)).pack(side='right');ttk.Label(right,textvariable=self.selection).pack(anchor='w',pady=4)
        self.fig=Figure(figsize=(7,5),dpi=95);self.ax=self.fig.add_subplot(111,projection='3d');self.canvas=FigureCanvasTkAgg(self.fig,master=right);self.canvas.get_tk_widget().pack(fill='both',expand=True);self.ax.set_axis_off();self.embedded=None
        if parent is not None:
            try:
                from embedded_viewer import EmbeddedViewer
                self.embedded=EmbeddedViewer(right);self.embedded.theme.set(app.preferences['theme']=='light');self.canvas.get_tk_widget().pack_forget();self.embedded.pack(fill='both',expand=True)
            except Exception:self.embedded=None;self.canvas.get_tk_widget().pack(fill='both',expand=True)
        self.fig.subplots_adjust(left=0,right=1,bottom=0,top=1)
        ttk.Label(self.win,textvariable=self.status,wraplength=1100,padding=8,style='Card.TLabel').pack(side='bottom',fill='x',before=main);self.timer=self.win.after(100,self.poll)
    def refresh_ui(self):
        from ux import tr
        self.settings_summary.set(f"{tr('Active sampling settings')}: z={self.z.get()} Å | az={self.az.get()} | tilt={self.tilts.get()}°\nmin. {self.min_dist.get()} / {self.image_dist.get()} Å")
        expert=self.app.preferences.get('mode')=='expert' if hasattr(self.app,'preferences') else True
        for w in self.advanced_widgets:
            if expert:w.pack(fill='x',pady=2,before=self.dedup_check)
            else:w.pack_forget()
        import modern_theme as mt
        self.fig.set_facecolor(mt.WHITE);self.ax.set_facecolor(mt.WHITE);self.canvas.draw_idle()
        if self.embedded is not None:
            self.embedded.localize();light=self.app.preferences['theme']=='light'
            if self.embedded.theme.get()!=light:self.embedded.toggle_theme()
    def dispose(self):
        if self.timer:self.win.after_cancel(self.timer);self.timer=None
    def use_dft(self):
        item=self.data()
        if item is None:messagebox.showinfo('DFT','Select an adsorption pose first.',parent=self.win);return
        d,r=item;self.app.open_dft((d['symbols'],np.asarray(d['positions']),np.diag([*self.L,self.actual_z]),self.row['id']+' | '+r['id']+' | '+self.prov['molecule_name']))
    def browse(self):
        p=filedialog.askopenfilename(parent=self.win,filetypes=[('XYZ','*.xyz'),('All','*')]);
        if p:self.path.set(p)
    def generate(self):
        if self.busy:return
        self.refresh_ui()
        try:
            p=Path(self.path.get());mol=a.read_xyz(p);z=float(self.z.get());settings=dict(mode=self.mode.get(),azimuths=int(self.az.get()),tilts=tuple(map(float,self.tilts.get().split(','))),height=float(self.height.get()),min_dist=float(self.min_dist.get()),image_dist=float(self.image_dist.get()),remove_duplicates=self.dedup.get());
            if z<15:raise ValueError('Cell height must be at least 15 A.')
            prov={'surface_model':self.row,'surface_reference':self.info['reference_source'],'molecule_name':p.name,'molecule_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'assumed_charge':0,'status':'UNRELAXED'}
        except Exception as e:messagebox.showerror('Input error',str(e),parent=self.win);return
        self.busy=True;self.btn.state(['disabled']);self.status.set('Generating candidates...');self.result=None;self.tree.delete(*self.tree.get_children())
        def job():
            try:self.jobs.put((a.generate(self.xy,self.L,z,self.sy,mol,**settings),mol[0],z,prov))
            except Exception as e:self.jobs.put(e)
        threading.Thread(target=job,daemon=True).start()
    def poll(self):
        try:
            res=self.jobs.get_nowait();self.busy=False;self.btn.state(['!disabled'])
            if isinstance(res,Exception):self.status.set(str(res));messagebox.showerror('Sampling failed',str(res),parent=self.win)
            else:
                self.result,self.ms,self.actual_z,self.prov=res;sr,records,poses,summary=self.result
                for r in records:self.tree.insert('','end',iid=r['id'],values=(r['site'],r['tilt_deg'],r['azimuth_deg']))
                from ux import tr
                self.status.set(f"{tr('Attempted')} {summary['attempted']} | {tr('Accepted')} {summary['accepted']} | {tr('Repeated')} {summary['duplicates_removed']} | {tr('Rejected')} {sum(summary['rejected'].values())} | {tr('Geometry only')}")
                if records:self.tree.selection_set(records[0]['id']);self.tree.focus(records[0]['id']);self.preview()
                else:self.ax.clear();self.ax.set_axis_off();self.canvas.draw_idle();self.selection.set('No accepted pose');self.embedded.clear_scene() if self.embedded else None
        except queue.Empty:pass
        self.timer=self.win.after(100,self.poll)
    def data(self):
        if not self.result or not self.tree.selection():return None
        sr,records,poses,_=self.result;idx=int(self.tree.selection()[0].split('_')[-1])-1;r=records[idx];q=poses[idx];return a.snapshot(sr,self.sy,q,self.ms,self.L,self.actual_z,r['id']),r
    def preview(self,event=None):
        item=self.data();
        if item is None:return
        d,r=item
        if self.embedded is not None:
            self.embedded.load(d);self.selection.set(f"{r['id']} | {r['site']} | {r['min_surface_distance_A']:.2f} Å");return
        pos=np.array(d['positions']);ax=self.ax;ax.clear();
        import modern_theme as mt
        ax.set_facecolor(mt.WHITE);ax.set_axis_off();ax.set_proj_type('ortho');ax.add_collection3d(Line3DCollection(d['segments'],colors='#8b98a8',linewidths=1.1));colors=[base.COLORS.get(s,'#59a783') for s in d['symbols']];ax.scatter(*pos.T,c=colors,s=[25 if i<len(self.sy) else 65 for i in range(len(pos))],depthshade=True,edgecolors='white',linewidths=.35);corners=np.array(d['corners']);ax.plot(*corners.T,color='#a5b5c6',linestyle='--');p=np.vstack([pos,corners]);mid=(p.max(0)+p.min(0))/2;span=np.maximum(np.ptp(p,axis=0),2);ax.set_xlim(mid[0]-span[0]*.58,mid[0]+span[0]*.58);ax.set_ylim(mid[1]-span[1]*.58,mid[1]+span[1]*.58);ax.set_zlim(mid[2]-span[2]*.58,mid[2]+span[2]*.58);ax.set_box_aspect(span,zoom=1.18);ax.view_init(35,-60);self.canvas.draw_idle();self.selection.set(f"{r['id']} | {r['site']} | nearest surface atom: {r['min_surface_distance_A']:.2f} A")
    def vtk(self):
        item=self.data();
        if item is None:return
        folder=Path(tempfile.mkdtemp(prefix='grs_ads_'));p=folder/'snapshot.json';p.write_text(json.dumps(item[0]));proc=subprocess.Popen([sys.executable,str(base.ROOT/'vtk_viewer.py'),str(p)]);threading.Thread(target=lambda:(proc.wait(),shutil.rmtree(folder,ignore_errors=True)),daemon=True).start()
    def export(self,all_):
        if not self.result:return
        sr,records,poses,summary=self.result;ids=set(self.tree.selection());idx=[i for i,r in enumerate(records) if all_ or r['id'] in ids]
        if not idx:return
        from tkinter.simpledialog import askstring
        parent=filedialog.askdirectory(parent=self.win)
        if not parent:return
        name=askstring('Export','New folder name',initialvalue='adsorption_'+self.row['id'],parent=self.win)
        if not name or name in ('.','..') or '/' in name or '\\' in name:return
        try:a.export(Path(parent)/name,sr,self.sy,self.ms,self.L,self.actual_z,[records[i] for i in idx],[poses[i] for i in idx],summary,self.prov,self.info['qe_kmesh_initial_guess']);messagebox.showinfo('Export',f'{len(idx)} poses exported.',parent=self.win)
        except Exception as e:messagebox.showerror('Export error',str(e),parent=self.win)
