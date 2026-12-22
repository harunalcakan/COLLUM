"""Dedicated Graphsene workflow; independent preview/export, never changes active model."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import tempfile, zipfile, os
import numpy as np
import graphsene_workflow as gw
from metal_placement import place
from version_info import provenance, GRAPHSENE_ENGINE

def open_graphsene(a):
    t=a.t; w=tk.Toplevel(a.root);w.title('COLLUM | Graphsene');w.transient(a.root);w.geometry('1100x730');w.minsize(850,570)
    outer=ttk.Frame(w,padding=12);outer.pack(fill='both',expand=True)
    ttk.Label(outer,text=t('Graphsene — hücre ve koordinasyon modelleri','Graphsene — cell and coordination models'),font=(a.family_font,14,'bold')).pack(anchor='w')
    ttk.Label(outer,text=t('Bağımsız başlangıç geometrisi önizleme ve dışa aktarım. Açık projeyi değiştirmez.','Independent starting-geometry preview and export. Does not change the active project.')).pack(anchor='w')
    bar=ttk.Frame(outer);bar.pack(fill='x',pady=8)
    rep=tk.StringVar(value='rectangular');nx=tk.StringVar(value='2');ny=tk.StringVar(value='2');h=tk.StringVar(value='20');mode=tk.StringVar(value='N4');m1=tk.StringVar(value='None');m2=tk.StringVar(value='None');manual=tk.StringVar(value='');msg=tk.StringVar();labels=tk.BooleanVar(value=False)
    for title,var,vals in [('Cell',rep,('rectangular','primitive')),('a',nx,None),('b',ny,None),('c (Å)',h,None),('Mode',mode,('pristine','single','adjacent','double','N4','S1b literature','manual double'))]:
        ttk.Label(bar,text=title).pack(side='left',padx=(5,2));(ttk.Combobox(bar,textvariable=var,values=vals,state='readonly',width=17 if title=='Mode' else 11) if vals else ttk.Entry(bar,textvariable=var,width=4)).pack(side='left')
    refbar=ttk.Frame(outer);refbar.pack(fill='x',pady=3)
    reference_kind=tk.StringVar(value='historical')
    ttk.Label(refbar,text=t('Referans','Reference')).pack(side='left')
    ttk.Combobox(refbar,textvariable=reference_kind,values=('historical','projected'),state='readonly',width=15).pack(side='left',padx=5)
    ttk.Label(refbar,text=t('Her ikisi rekonstrüksiyon; optimize değil.','Both are reconstructed, unrelaxed coordinates.')).pack(side='left')
    z1=tk.StringVar(value='0');z2=tk.StringVar(value='0')
    for label,var in [('M1 z (Å)',z1),('M2 z (Å)',z2)]:
        ttk.Label(refbar,text=label).pack(side='left',padx=(8,2));ttk.Entry(refbar,textvariable=var,width=5).pack(side='left')
    area=ttk.Frame(outer);left=ttk.Frame(area);left.pack(side='left',fill='y');right=ttk.Frame(area);right.pack(side='right',fill='both',expand=True,padx=(8,0))
    tree=ttk.Treeview(left,columns=('sites','mult'),show='headings',height=17);tree.heading('sites',text='Model / parent site IDs');tree.heading('mult',text='Orbit');tree.column('sites',width=245);tree.column('mult',width=55,anchor='center');scroll=ttk.Scrollbar(left,command=tree.yview);tree.configure(yscrollcommand=scroll.set);tree.pack(side='left',fill='y',expand=True);scroll.pack(side='right',fill='y')
    canvas=tk.Canvas(right,bg='#ffffff',highlightthickness=0);canvas.pack(fill='both',expand=True)
    controls=ttk.Frame(outer);controls.pack(fill='x',pady=5)
    ttk.Label(controls,text=t('Manuel iki site (1 tabanlı)','Manual two sites (1-based)')).pack(side='left');ttk.Entry(controls,textvariable=manual,width=10).pack(side='left',padx=4)
    for label,var in [('M1',m1),('M2',m2)]:ttk.Label(controls,text=label).pack(side='left',padx=4);ttk.Combobox(controls,textvariable=var,values=('None',*gw.METALS),state='readonly',width=6).pack(side='left')
    ttk.Checkbutton(controls,text='C1/C2/C3 + ID',variable=labels,command=lambda:preview()).pack(side='left',padx=8)
    ttk.Label(outer,textvariable=msg,wraplength=940,justify='left').pack(fill='x',anchor='w');state={}
    def safe(fn):
        try:fn()
        except Exception as e:messagebox.showerror('COLLUM',str(e),parent=w)
    def rebuild():
        r=rep.get();i=int(nx.get());j=int(ny.get());z=float(h.get());m=mode.get();meta={}
        if r=='primitive' and m!='pristine':raise ValueError('Primitive cell: pristine preview/export only. Use rectangular for vacancy catalogs.')
        if m=='S1b literature':
            if (i,j)!=(2,2):raise ValueError('S1b mapping requires rectangular 2×2.')
            parent=gw.reference(i,j,r,z,reference_kind.get());audit=gw.literature_audit(reference_kind.get());rows=[(gw.config(v,n),e['orbit_multiplicity']) for (v,n),e in zip(gw.LITERATURE,audit)];meta={'literature':audit}
        elif m in ('pristine','manual double'):
            parent=gw.reference(i,j,r,z,reference_kind.get());cfg=()
            if m=='manual double':
                ids=[int(k)-1 for k in manual.get().replace(',',' ').split()];
                if len(ids)!=2 or len(set(ids))!=2:raise ValueError('Enter two different parent site IDs.')
                cfg=gw.config(ids);gw.make_model(parent,cfg)
            rows=[(cfg,None)]
        else:parent,rows,meta=gw.catalog(i,j,m,z,reference_kind.get())
        state.clear();state.update(parent=parent,rows=rows,meta=meta,mode=m);tree.delete(*tree.get_children())
        for k,(cfg,mult) in enumerate(rows):
            v=','.join(str(idx+1) for e,idx in cfg if e=='V');n=','.join(str(idx+1) for e,idx in cfg if e=='N');text=f'{k+1:03d}  V:{v or "–"} N:{n or "–"}';
            if m=='S1b literature' and k in (10,11):text+=' ?'
            tree.insert('', 'end',iid=str(k),values=(text,mult if mult is not None else '–'))
        if rows:tree.selection_set('0');tree.focus('0');preview()
        else:msg.set('No configurations satisfy the rule.');canvas.delete('all')
    def current():
        if not state or not tree.selection():raise ValueError('Generate and select a model first.')
        k=int(tree.selection()[0]);cfg,mult=state['rows'][k];metals=None
        if (m1.get(),m2.get())!=('None','None'):metals=(m1.get(),m2.get())
        model=(place(state['parent'],cfg,metals,(float(z1.get()),float(z2.get()))) if metals is not None else gw.make_model(state['parent'],cfg));extra={'mode':state['mode'],'orbit_multiplicity':mult,'catalog':{k:v for k,v in state['meta'].items() if k!='literature'}}
        if state['mode']=='S1b literature':extra['literature']=state['meta']['literature'][k];extra['literature_doi']=gw.DOI
        return model,extra,cfg
    def preview(*_):
        if not state or not tree.selection():return
        try:model,extra,cfg=current()
        except ValueError as e:msg.set(str(e));canvas.delete('all');return
        p,c,l,src=state['parent'];sy,_,_,_=model;vac={i for e,i in cfg if e=='V'};ns={i for e,i in cfg if e=='N'};metal=extra is not None and m1.get()!='None';canvas.delete('all');corners=np.array([[0,0],c[0,:2],c[0,:2]+c[1,:2],c[1,:2]]);allp=np.vstack((corners,p[:,:2]));lo=allp.min(0);hi=allp.max(0);size=np.maximum(hi-lo,1);sc=min(max(canvas.winfo_width()-55,100)/size[0],max(canvas.winfo_height()-55,100)/size[1]);offset=np.array([canvas.winfo_width()/2,canvas.winfo_height()/2]);mid=(lo+hi)/2
        def xy(q):return tuple((np.asarray(q)[:2]-mid)*[sc,-sc]+offset)
        canvas.create_polygon(*[v for q in corners for v in xy(q)],fill='',outline='#b4a16f',dash=(4,3))
        # draw parent bonds only; dashed cell-spanning links omitted to avoid misleading wrap segments
        for i,j,dx,dy,_ in gw.bonds(p,c):
            if (dx,dy)==(0,0) and i<j and i not in vac and j not in vac:canvas.create_line(*xy(p[i]),*xy(p[j]),fill='#9b9b9b',width=2)
        rad=max(3,min(7,sc*.19));
        for i,q in enumerate(p):
            x,y=xy(q);fill='#4477bb' if i in ns else '#555b65';outline=fill
            if i in vac:fill='#d59838' if metal else '';outline='#d59838' if metal else '#b94a48'
            canvas.create_oval(x-rad,y-rad,x+rad,y+rad,fill=fill,outline=outline,width=2,dash=(2,2) if i in vac and not metal else ())
            if labels.get():canvas.create_text(x+rad+2,y-rad,text=f'{l[i]}:{i+1}',anchor='sw',font=('TkDefaultFont',8),fill='#222222')
        from collections import Counter
        msg.set(f"{reference_kind.get()} | {state['mode']} | "+' '.join(f'{e}:{n}' for e,n in sorted(Counter(sy).items()))+f" | {len(state['rows'])} models | unrelaxed; no stability prediction. "+('S1b: '+extra['literature']['status'] if 'literature' in extra else '')+ (f" | WARNING: {len(model[3]['metal_contact_warnings'])} short metal contacts; offsets are not optimized." if model[3].get('metal_contact_warnings') else ''))
    def save():
        model,extra,_=current();path=filedialog.asksaveasfilename(parent=w,defaultextension='.zip',filetypes=[('Model ZIP','*.zip')]);
        if not path:return
        with tempfile.TemporaryDirectory(dir=Path(path).parent) as temp:
            folder=Path(temp)/'model';gw.export_model(folder,model,extra);stage=Path(temp)/'model.zip'
            with zipfile.ZipFile(stage,'w',zipfile.ZIP_DEFLATED) as z:
                for f in folder.iterdir():z.write(f,f.name)
            os.replace(stage,path)
        msg.set('Saved: '+path)
    def save_catalog():
        if not state or not state['rows']:raise ValueError('Generate a catalog first.')
        if (m1.get(),m2.get())!=('None','None'):raise ValueError('Clear metals before bulk export; metal placement is per-model only.')
        if not messagebox.askyesno('COLLUM',f"Export {len(state['rows'])} unrelaxed models (XYZ, CIF, POSCAR, QE geometry and metadata)?",parent=w):return
        path=filedialog.asksaveasfilename(parent=w,defaultextension='.zip',filetypes=[('Catalog ZIP','*.zip')]);
        if not path:return
        import json
        with tempfile.TemporaryDirectory(dir=Path(path).parent) as temp:
            stage=Path(temp)/'catalog.zip';manifest=[]
            with zipfile.ZipFile(stage,'w',zipfile.ZIP_DEFLATED) as z:
                for k,(cfg,mult) in enumerate(state['rows']):
                    name=f'model_{k+1:04d}';folder=Path(temp)/name;extra={'mode':state['mode'],'orbit_multiplicity':mult,'catalog_index_1based':k+1,'catalog':{key:value for key,value in state['meta'].items() if key!='literature'}}
                    if state['mode']=='S1b literature':extra.update(literature=state['meta']['literature'][k],literature_doi=gw.DOI)
                    gw.export_model(folder,gw.make_model(state['parent'],cfg),extra)
                    for f in sorted(folder.iterdir()):z.write(f,name+'/'+f.name);f.unlink()
                    folder.rmdir();manifest.append({'model':name,'vacancy_ids_1based':[i+1 for e,i in cfg if e=='V'],'nitrogen_ids_1based':[i+1 for e,i in cfg if e=='N'],'multiplicity':mult,'literature':extra.get('literature')})
                z.writestr('catalog.json',json.dumps({**provenance(GRAPHSENE_ENGINE),'mode':state['mode'],'summary':state['meta'],'models':manifest},indent=2))
            os.replace(stage,path)
        msg.set('Saved catalog: '+path)
    def figure():
        from figure_render import graphsene_snapshot
        from figure_studio import open_figure_studio
        model,extra,_=current()
        snap=graphsene_snapshot(state['parent'],model,'Graphsene '+extra['mode']+' '+tree.selection()[0])
        return open_figure_studio(a,source_snapshot=snap,parent=w)
    ttk.Button(bar,text=t('Oluştur','Generate'),command=lambda:safe(rebuild),style='Accent.TButton').pack(side='right')
    foot=ttk.Frame(outer);foot.pack(fill='x',pady=(6,0));ttk.Button(foot,text=t('Seçili modeli dışa aktar','Export selected model'),command=lambda:safe(save)).pack(side='right');ttk.Button(foot,text=t('Kataloğu dışa aktar','Export catalog'),command=lambda:safe(save_catalog)).pack(side='right',padx=4);ttk.Button(foot,text=t('Kapat','Close'),command=w.destroy).pack(side='right',padx=4)
    ttk.Button(foot,text='Figure Studio',command=lambda:safe(figure)).pack(side='right',padx=4)
    ttk.Button(foot,text=t('İleri geometrik silme (aktif proje)','Advanced geometric removal (active project)'),command=lambda:(w.destroy(),a.guard(lambda:__import__('defect_dialog').open_defects(a)))).pack(side='left')
    area.pack(fill='both',expand=True)
    def invalidate(*_):state.clear();tree.delete(*tree.get_children());canvas.delete('all');msg.set('Generate required after changing parent or mode.')
    for var in (rep,nx,ny,h,mode,manual,reference_kind):var.trace_add('write',invalidate)
    for var in (m1,m2,z1,z2):var.trace_add('write',preview)
    tree.bind('<<TreeviewSelect>>',preview);canvas.bind('<Configure>',preview);w.update_idletasks();safe(rebuild)
    # test entry points, callbacks identical to user controls
    w.workflow_controls={'reference_kind':reference_kind,'metal_z_offsets':(z1,z2),'representation':rep,'nx':nx,'ny':ny,'mode':mode,'manual':manual,'tree':tree,'generate':rebuild,'current':current,'message':msg,'save':save,'save_catalog':save_catalog,'figure':figure}
    return w
