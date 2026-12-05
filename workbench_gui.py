"""Small Tk workspaces, preserving the catalog and keeping edits independent."""
import json,shlex,subprocess,sys,tempfile,threading,shutil
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog,messagebox,simpledialog
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.collections import LineCollection
from structure_tools import Editor,ELEMENTS,periodic_segments,read_structure
from qe_workflow import prepare,run
import grs_builder as g
ROOT=Path(__file__).resolve().parent
COLORS={'C':'#69798a','B':'#e08a31','N':'#2474d2','O':'#d64747','H':'#cccccc','S':'#d6b32c','P':'#a65dbe'}

def current_structure(app):
    if app.external is not None:
        a=app.external;return a.get_chemical_symbols(),np.array(a.positions),np.array(a.cell),'Imported structure'
    if app.current is None:raise ValueError('Select a catalog model first.')
    from grs_gui import symbols_for
    sy=symbols_for(app.current,len(app.xy));c=np.diag(app.info['cell_A']);p=np.c_[app.xy*app.info['cell_A'][:2],np.full(len(sy),c[2,2]/2)];return sy,p,c,app.current['id']+' | '+app.info['reference_source']

def new_folder(parent,default):
    d=filedialog.askdirectory(parent=parent,title='Choose parent directory')
    if not d:return None
    n=simpledialog.askstring('New folder','Name of new output folder:',initialvalue=default,parent=parent)
    if not n:return None
    if n in ('.','..') or '/' in n or '\\' in n:raise ValueError('Enter a single folder name.')
    return Path(d)/n

class EditorWindow:
    def __init__(self,app,parent=None):
        self.app=app;self.editor=Editor(*current_structure(app));
        if not np.allclose(self.editor.cell,np.diag(np.diag(self.editor.cell)),atol=1e-6) or len(self.editor.sy)>1000:raise ValueError('Editor currently requires an axis-aligned rectangular cell, <=1000 atoms.')
        self.win=parent if parent is not None else tk.Toplevel(app.root);self.selected=0
        if parent is None:self.win.title('Structure editor | unrelaxed copy');self.win.geometry('1120x720')
        bar=ttk.Frame(self.win,padding=8);bar.pack(fill='x');ttk.Label(bar,text='Structure editor | unrelaxed copy',style='Section.TLabel').pack(side='left');
        if parent is not None:
            ttk.Button(bar,text='Back to catalog',command=lambda:app.go_stage(1)).pack(side='left',padx=8)
            ttk.Button(bar,text='Load selected model',command=app.reload_editor).pack(side='left',padx=8)
        ttk.Label(self.win,text='Click an atom or select its index. Original catalog is unchanged.',wraplength=850).pack(anchor='w',padx=8); ttk.Button(bar,text='Export edited',command=self.export).pack(side='right');ttk.Button(bar,text='Prepare DFT',command=self.dft).pack(side='right',padx=4);ttk.Button(bar,text='3D viewer',command=self.viewer).pack(side='right',padx=4)
        controls=ttk.Frame(self.win,padding=8);controls.pack(fill='x');self.index=tk.StringVar(value='1');self.element=tk.StringVar(value='B');self.info=tk.StringVar();self.spin=ttk.Spinbox(controls,from_=1,to=len(self.editor.sy),textvariable=self.index,width=7,command=self.select_index);self.spin.pack(side='left');self.spin.bind('<Return>',lambda e:self.select_index());ttk.Button(controls,text='Select index',command=self.select_index).pack(side='left');ttk.Combobox(controls,textvariable=self.element,values=ELEMENTS,width=6,state='readonly').pack(side='left',padx=8);ttk.Button(controls,text='Replace atom',command=lambda:self.change(self.element.get())).pack(side='left');ttk.Button(controls,text='Delete (vacancy)',command=lambda:self.change(None)).pack(side='left',padx=5);ttk.Button(controls,text='Undo',command=self.undo).pack(side='left');ttk.Label(self.win,textvariable=self.info,padding=8).pack(fill='x');self.fig=Figure(figsize=(8,5),dpi=100);self.ax=self.fig.add_subplot(111);self.canvas=FigureCanvasTkAgg(self.fig,master=self.win);self.canvas.get_tk_widget().pack(fill='both',expand=True);self.canvas.mpl_connect('button_press_event',self.pick);self.draw()
    def select_index(self):
        try:
            i=int(self.index.get())-1
            if not 0<=i<len(self.editor.sy):raise ValueError('Index out of range.')
            self.selected=i;self.draw()
        except ValueError as e:messagebox.showerror('Selection',str(e),parent=self.win)
    def pick(self,event):
        if event.inaxes!=self.ax or event.xdata is None:return
        p=self.editor.p[:,:2];dist=np.linalg.norm(self.ax.transData.transform(p)-[event.x,event.y],axis=1);i=int(np.argmin(dist))
        if dist[i]<18:self.selected=i;self.index.set(str(i+1));self.draw()
    def draw(self):
        ed=self.editor;p=ed.p;ax=self.ax;ax.clear();seg,ghost=periodic_segments(ed.sy,p,ed.cell);ax.add_collection(LineCollection(np.array(seg)[:,:,:2] if seg else [],colors='#a1adb8',linewidths=1.2));ax.scatter(*p[:,:2].T,c=[COLORS.get(s,'#9568ae') for s in ed.sy],s=35);ax.scatter(*p[self.selected,:2],s=140,facecolors='none',edgecolors='#e4a315',linewidths=2);ax.set_aspect('equal');ax.autoscale();ax.set_xlabel('x (A)');ax.set_ylabel('y (A)');ax.set_title('Unrelaxed structure — top view');self.info.set(f'Atom {self.selected+1} | {ed.sy[self.selected]} | original index {ed.ids[self.selected]} | {len(ed.sy)} atoms | {len(ed.log)} edits');self.spin.configure(to=len(ed.sy));self.canvas.draw_idle()
    def change(self,e):
        try:self.editor.change(self.selected,e);self.selected=min(self.selected,len(self.editor.sy)-1);self.index.set(str(self.selected+1));self.draw()
        except Exception as exc:messagebox.showerror('Edit failed',str(exc),parent=self.win)
    def undo(self):
        if self.editor.undo():self.selected=min(self.selected,len(self.editor.sy)-1);self.index.set(str(self.selected+1));self.draw()
    def export(self):
        try:
            d=new_folder(self.win,'edited_structure')
            if d:self.editor.export(d);messagebox.showinfo('Exported',str(d),parent=self.win)
        except Exception as e:messagebox.showerror('Export failed',str(e),parent=self.win)
    def data(self):return self.editor.sy,self.editor.p,self.editor.cell,self.editor.source+' | edits '+json.dumps(self.editor.log)
    def dft(self):self.app.open_dft(self.data()) if hasattr(self.app,'host') else DFTWindow(self.app,self.data())
    def viewer(self):
        ed=self.editor;seg,ghost=periodic_segments(ed.sy,ed.p,ed.cell);c=ed.cell;z=np.array([0,0,np.mean(ed.p[:,2])]);corners=[z,z+c[0],z+c[0]+c[1],z+c[1],z];path=Path(tempfile.mkdtemp(prefix='grs_edit_'))/'snapshot.json';path.write_text(json.dumps({'positions':ed.p.tolist(),'symbols':ed.sy,'segments':seg,'ghosts':ghost,'corners':np.array(corners).tolist(),'title':'Edited structure (unrelaxed)'}));proc=subprocess.Popen([sys.executable,str(ROOT/'vtk_viewer.py'),str(path)]);threading.Thread(target=lambda:(proc.wait(),shutil.rmtree(path.parent,ignore_errors=True)),daemon=True).start()

class DFTWindow:
    def __init__(self,app,data=None,parent=None):
        self.app=app;self.data=data;self.job=None;self.win=parent if parent is not None else tk.Toplevel(app.root)
        if parent is None:self.win.title('Quantum ESPRESSO | job preparation');self.win.geometry('900x760')
        self.win.columnconfigure(0,weight=3);self.win.columnconfigure(1,weight=2);self.win.rowconfigure(0,weight=1)
        self.form=ttk.Frame(self.win,padding=12,style='Card.TFrame');self.form.grid(row=0,column=0,sticky='nsew',padx=(0,8));self.form.columnconfigure(1,weight=1)
        self.side=ttk.Frame(self.win,padding=14,style='Card.TFrame');self.side.grid(row=0,column=1,sticky='nsew',padx=(8,0));self.advanced_widgets=[]
        self.source=tk.StringVar(value=data[3] if data else 'No structure');self.pp=tk.StringVar();self.wfc=tk.StringVar(value='60');self.rho=tk.StringVar(value='480');self.kx=tk.StringVar(value=str(max(1,round(17*10.07/np.linalg.norm(data[2][0])))) if data else '8');self.ky=tk.StringVar(value=str(max(1,round(25*6.40/np.linalg.norm(data[2][1])))) if data else '8');self.calc=tk.StringVar(value='relax');self.spin=tk.BooleanVar(value=True);self.d3=tk.BooleanVar(value=False);self.center=tk.BooleanVar(value=True);self.iso=tk.StringVar(value='2D');self.exe=tk.StringVar(value='pw.x');self.threads=tk.StringVar(value='4');self.status=tk.StringVar(value='No job prepared. Settings are starting guesses.');self.row=0
        ttk.Label(self.form,text='1  Structure and method',style='Section.TLabel').grid(row=0,column=0,columnspan=3,sticky='w',padx=10,pady=8);self.row=1
        self.entry('Structure',self.source,'Open',self.open_file,readonly=True);
        if parent is not None:
            ttk.Button(self.form,text='Load selected model',command=self.load_selected).grid(row=self.row,column=1,sticky='w',padx=5,pady=3);self.row+=1
        self.entry('PBE UPF folder',self.pp,'Browse',lambda:self.pp.set(filedialog.askdirectory(parent=self.win) or self.pp.get()));self.combo('Calculation',self.calc,('scf','relax','vc-relax'));start=self.row;self.entry('Wavefunction cutoff (Ry)',self.wfc);self.entry('Density cutoff (Ry)',self.rho);self.entry('k points x',self.kx);self.entry('k points y',self.ky);self.combo('Electrostatic isolation',self.iso,('2D','none'));self.advanced_widgets.extend(w for w in self.form.grid_slaves() if start<=int(w.grid_info()['row'])<self.row)
        f=ttk.Frame(self.form,style='Card.TFrame');f.grid(row=self.row,column=0,columnspan=3,sticky='w',padx=8);self.row+=1
        for t,v in [('Spin polarized',self.spin),('D3(BJ)',self.d3),('Center slab in z',self.center)]:ttk.Checkbutton(f,text=t,variable=v,style='Card.TCheckbutton').pack(side='left',padx=4)
        start=self.row;self.entry('QE executable',self.exe);self.entry('OMP threads',self.threads);self.advanced_widgets.extend(w for w in self.form.grid_slaves() if start<=int(w.grid_info()['row'])<self.row);self.method_summary=tk.StringVar()
        ttk.Label(self.side,text='2  Job and review',style='Section.TLabel').pack(anchor='w',pady=(0,12))
        ttk.Label(self.side,textvariable=self.method_summary,wraplength=380,justify='left',style='Card.TLabel').pack(anchor='w',fill='x',pady=(0,12))
        ttk.Separator(self.side).pack(fill='x',pady=10)
        ttk.Button(self.side,text='Prepare new job',command=self.prepare_job,style='Accent.TButton').pack(fill='x',pady=4)
        ttk.Button(self.side,text='Open existing job',command=self.open_job).pack(fill='x',pady=4)
        ttk.Button(self.side,text='Copy run command',command=self.copy_command).pack(fill='x',pady=4)
        ttk.Button(self.side,text='Inspect result',command=self.inspect).pack(fill='x',pady=4)
        ttk.Separator(self.side).pack(fill='x',pady=10)
        ttk.Label(self.side,textvariable=self.status,wraplength=380,justify='left',style='Card.TLabel').pack(anchor='w',fill='x',pady=6)
        ttk.Label(self.side,text='Run the copied command in WSL terminal. No DFT run is started by preparing a job.\nUse exactly one PBE UPF v2 per element; cutoffs and k mesh must be converged.',wraplength=380,style='Muted.TLabel').pack(anchor='w',fill='x',pady=8)
        for var in (self.wfc,self.rho,self.kx,self.ky,self.iso,self.threads,self.exe):var.trace_add('write',lambda *_:self.refresh_ui())
        self.refresh_ui()
    def refresh_ui(self):
        expert=self.app.preferences.get('mode')=='expert' if hasattr(self.app,'preferences') else True
        for w in self.advanced_widgets:
            if expert:w.grid()
            else:w.grid_remove()
        from ux import tr
        self.method_summary.set(f"{tr('Selected structure')}: {len(self.data[0]) if self.data else 0} {tr('Atoms')}\nPBE | {self.wfc.get()}/{self.rho.get()} Ry\nk = {self.kx.get()} × {self.ky.get()} × 1 | {self.iso.get()}\nOMP {self.threads.get()} | {self.exe.get()}")
        if self.status.get() in ('No job prepared. Settings are starting guesses.',tr('No job prepared. Settings are starting guesses.','tr')):self.status.set(tr('No job prepared. Settings are starting guesses.'))
    def set_structure(self,data):
        self.data=data;self.source.set(data[3]);self.job=None
        self.kx.set(str(max(1,round(17*10.07/np.linalg.norm(data[2][0])))));self.ky.set(str(max(1,round(25*6.40/np.linalg.norm(data[2][1])))))
        self.status.set('No job prepared. Settings are starting guesses.');self.refresh_ui()
    def load_selected(self):
        try:self.set_structure(current_structure(self.app))
        except Exception as e:messagebox.showerror('Structure',str(e),parent=self.win)
    def entry(self,label,var,button=None,action=None,readonly=False):
        ttk.Label(self.form,text=label,style='Card.TLabel').grid(row=self.row,column=0,sticky='w',padx=10,pady=3);ttk.Entry(self.form,textvariable=var,state='readonly' if readonly else 'normal').grid(row=self.row,column=1,sticky='ew',padx=5,pady=3)
        if button:ttk.Button(self.form,text=button,command=action).grid(row=self.row,column=2,padx=8)
        self.row+=1
    def combo(self,label,var,values):
        ttk.Label(self.form,text=label,style='Card.TLabel').grid(row=self.row,column=0,sticky='w',padx=10,pady=3);ttk.Combobox(self.form,textvariable=var,values=values,state='readonly').grid(row=self.row,column=1,sticky='ew',padx=5);self.row+=1
    def open_file(self):
        p=filedialog.askopenfilename(parent=self.win,title='Periodic structure: extXYZ, CIF, POSCAR')
        if p:
            try:self.set_structure((*read_structure(p),p))
            except Exception as e:messagebox.showerror('Read failed',str(e),parent=self.win)
    def prepare_job(self):
        try:
            if self.data is None:raise ValueError('Select a periodic structure.')
            if not self.pp.get().strip() or not Path(self.pp.get()).is_dir():raise ValueError('Choose the PBE UPF folder first.')
            d=new_folder(self.win,'qe_job')
            if not d:return
            sy,p,c,src=self.data;p=np.asarray(p).copy()
            if self.center.get():p[:,2]+=c[2,2]/2-(p[:,2].min()+p[:,2].max())/2;src+=' | centered in z'
            prepare(d,sy,p,c,self.pp.get(),float(self.wfc.get()),float(self.rho.get()),(int(self.kx.get()),int(self.ky.get())),self.calc.get(),self.d3.get(),self.spin.get(),src,self.iso.get());self.job=d;self.status.set('PREPARED_NOT_RUN: '+str(d));self.refresh_ui()
        except Exception as e:messagebox.showerror('Preparation failed',str(e),parent=self.win)
    def open_job(self):
        d=filedialog.askdirectory(parent=self.win,title='Choose existing QE job')
        if d:
            if not (Path(d)/'job.json').is_file():messagebox.showerror('Invalid job','Missing job.json',parent=self.win);return
            self.job=Path(d);self.status.set('Opened: '+d)
    def copy_command(self):
        try:
            if not self.job:raise ValueError('Prepare or open a job first.')
            threads=int(self.threads.get());
            if threads<1:raise ValueError('Threads must be positive.')
            cmd=shlex.join([sys.executable,str(ROOT/'qe_workflow.py'),'run',str(self.job.resolve()),'--exe',self.exe.get(),'--threads',str(threads)]);self.win.clipboard_clear();self.win.clipboard_append(cmd);self.status.set('Copied WSL/Linux command: '+cmd)
        except Exception as e:messagebox.showerror('Command',str(e),parent=self.win)
    def inspect(self):
        try:
            if not self.job:raise ValueError('Open a job first.')
            f=self.job/'result.json'
            if not f.exists():raise ValueError('No completed result.json. Check qe.out for progress.')
            r=json.loads(f.read_text());self.status.set(f"{r['status']} | E = {r['energy_Ry']} Ry | total force = {r['total_force_Ry_per_bohr']} Ry/bohr\n{f}")
            if hasattr(self.app,'host'):self.app.open_analysis();self.app.read_analysis(f)
        except Exception as e:messagebox.showerror('Result',str(e),parent=self.win)
