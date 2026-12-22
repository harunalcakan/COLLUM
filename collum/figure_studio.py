"""Publication figure dialog. Rendering takes place in a bounded child process."""
from __future__ import annotations
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, colorchooser
from PIL import Image, ImageTk
from figure_record import read_record, sidecar, digest
from figure_render import DEFAULTS, VIEWS, LIGHTS, WIDTHS, MAX_PANELS, settings, snapshot_scene

def worker_command(request):
    if getattr(sys, "frozen", False):
        return [sys.executable, "--figure-worker", str(request)]
    return [sys.executable, "-m", "figure_render", str(request)]

def worker_kwargs():
    kw={"cwd":str(Path(__file__).resolve().parent)} if not getattr(sys,"frozen",False) else {}
    if sys.platform=="win32":kw["creationflags"]=subprocess.CREATE_NO_WINDOW
    return kw

def open_figure_studio(app, *, source_snapshot=None, parent=None):
    previous=getattr(app,"_figure_window",None)
    if previous is not None and previous.winfo_exists():
        previous.lift();return previous
    parent=parent or app.root
    win=tk.Toplevel(parent);app._figure_window=win
    win.title("COLLUM — Figure Studio");win.transient(parent)
    win.minsize(720,560)
    shell=ttk.Frame(win,padding=12);shell.pack(fill="both",expand=True)
    controls=ttk.Frame(shell);controls.pack(side="left",fill="y",padx=(0,12))
    right=ttk.Frame(shell);right.pack(side="left",fill="both",expand=True)
    t=app.t
    ttk.Label(controls,text="Figure Studio",font=("TkDefaultFont",16,"bold")).pack(anchor="w")
    ttk.Label(controls,text=t("Yalnızca görseli değiştirir.","Changes appearance only.")).pack(anchor="w",pady=(0,8))
    initial=dict(DEFAULTS,labels=app.label_mode)
    vars={k:(tk.BooleanVar(win,value=v) if type(v) is bool else tk.StringVar(win,value=str(v))) for k,v in initial.items() if k!="colors"}
    colors={}
    def combo(title,key,values):
        row=ttk.Frame(controls);row.pack(fill="x",pady=2)
        ttk.Label(row,text=title).pack(side="left")
        cb=ttk.Combobox(row,textvariable=vars[key],values=values,state="readonly",width=15);cb.pack(side="right")
        return cb
    combo(t("Atom boyutu","Atom size"),"atom_scale",("0.5","0.75","1.0","1.25","1.5","1.75","2.0"))
    combo(t("Bağ boyutu","Bond size"),"bond_scale",("0.5","0.75","1.0","1.25","1.5","1.75","2.0"))
    combo(t("Kamera","Projection"),"projection",("Orthographic","Perspective"))
    combo(t("Görünüş","View"),"view",VIEWS)
    combo(t("Aydınlatma","Lighting"),"lighting",LIGHTS)
    combo(t("Etiketler","Labels"),"labels",("none","key","all"))
    for key,tr,en in (("white","Beyaz arka plan","White background"),("transparent","Şeffaf (tek PNG)","Transparent (single PNG)"),("cell","Hücre sınırları","Cell boundaries"),("ghosts","Periyodik komşular","Periodic neighbors"),("legend","Element lejantı","Element legend"),("scale_bar","Ölçek çubuğu (Å)","Scale bar (Å)")):
        cb=ttk.Checkbutton(controls,text=t(tr,en),variable=vars[key]);cb.pack(anchor="w",pady=1)
        if key=="scale_bar":scale_cb=cb
    def projection_changed(*_):
        perspective=vars["projection"].get()=="Perspective"
        if perspective:vars["scale_bar"].set(False)
        scale_cb.configure(state="disabled" if perspective else "normal")
    vars["projection"].trace_add("write",projection_changed)
    row=ttk.Frame(controls);row.pack(fill="x",pady=4)
    symbols=sorted(set(source_snapshot["data"]["symbols"] if source_snapshot else app.scene.sy));element=tk.StringVar(win,value=symbols[0])
    ttk.Combobox(row,textvariable=element,values=symbols,width=6,state="readonly").pack(side="left")
    def select_color():
        from vtk_viewer import element_hex
        e=element.get();c=colorchooser.askcolor(color=colors.get(e,element_hex(e)),parent=win)[1]
        if c:colors[e]=c;swatch.configure(text=c)
    swatch=ttk.Button(row,text=t("Renk…","Color…"),command=select_color);swatch.pack(side="left",padx=4)
    def sync_color(*_):
        from vtk_viewer import element_hex
        swatch.configure(text=colors.get(element.get(),element_hex(element.get())))
    element.trace_add("write",sync_color);sync_color()
    def reset_color():colors.pop(element.get(),None);sync_color()
    ttk.Button(row,text=t("Sıfırla","Reset"),command=reset_color).pack(side="left")
    def options():return settings(dict({k:v.get() for k,v in vars.items()},colors=colors))
    def apply_options(o):
        o=settings(o)
        for k,v in vars.items():v.set(o[k])
        colors.clear();colors.update(o["colors"]);sync_color();projection_changed()
    def err(exc):messagebox.showerror("Figure Studio",str(exc),parent=win)
    def save_preset():
        try:
            p=filedialog.asksaveasfilename(parent=win,defaultextension=".json",filetypes=[("Figure preset","*.json")])
            if p:Path(p).write_text(json.dumps({"schema":1,"settings":options()},indent=2),encoding="utf-8")
        except Exception as e:err(e)
    def load_preset():
        try:
            p=filedialog.askopenfilename(parent=win,filetypes=[("Figure preset","*.json")])
            if p:
                data=json.loads(Path(p).read_text(encoding="utf-8"))
                if data.get("schema")!=1:raise ValueError("Unsupported preset schema.")
                apply_options(data["settings"])
        except Exception as e:err(e)
    row=ttk.Frame(controls);row.pack(fill="x",pady=4)
    ttk.Button(row,text=t("Ayarı kaydet","Save preset"),command=save_preset).pack(side="left")
    ttk.Button(row,text=t("Ayarı aç","Load preset"),command=load_preset).pack(side="left",padx=4)
    width=tk.StringVar(win,value="2400");columns=tk.StringVar(win,value="2")
    vars["width"]=width;vars["columns"]=columns
    combo(t("Panel genişliği (px)","Panel width (px)"),"width",tuple(map(str,WIDTHS)))
    combo(t("Panel sütunu","Panel columns"),"columns",("1","2"))
    # Output settings are separate from the appearance presets.
    del vars["width"];del vars["columns"]
    panels=getattr(app,"_figure_panels",None)
    if panels is None:panels=app._figure_panels=[]
    def current():
        if source_snapshot is not None:return {"snapshot":source_snapshot,"options":options()}
        edges=[]
        if app.full_cell.get():
            import numpy as np,itertools
            L=np.diag(app.editor.cell);vertices=[np.array([i*L[0],j*L[1],k*L[2]]) for i,j,k in itertools.product((0,1),repeat=3)]
            edges=[(a,b) for i,a in enumerate(vertices) for b in vertices[i+1:] if np.count_nonzero(a!=b)==1]
        return {"snapshot":snapshot_scene(app.scene,len(app.editor.sy),edges),"options":options()}
    ttk.Label(right,text=t("Önizleme / yayın panelleri","Preview / publication panels"),font=("TkDefaultFont",12,"bold")).pack(anchor="w")
    preview=ttk.Label(right,text=t("Önizleme için düğmeye basın.","Click Preview to render."),anchor="center")
    preview.pack(fill="both",expand=True,pady=6)
    listing=tk.Listbox(right,height=4,exportselection=False);listing.pack(fill="x")
    def refresh_list():
        listing.delete(0,"end")
        for i,p in enumerate(panels):
            d=p["snapshot"]["data"];listing.insert("end",f"{chr(65+i)}  {d.get('title','Structure')} | {len(d['symbols'])} atoms | {p['options']['view']}")
    def add_panel():
        try:
            if len(panels)>=MAX_PANELS:raise ValueError("Maximum four panels.")
            p=current()
            if p["options"]["transparent"]:raise ValueError("Disable transparency before adding a panel.")
            panels.append(p);refresh_list()
        except Exception as e:err(e)
    def apply_record(rec):
        panels[:]=rec["panels"];width.set(str(rec["width"]));columns.set(str(rec["columns"]));refresh_list()
        status.set(t("Kayıt yüklendi. Panelleri önizleyin veya kaydedin.","Record loaded. Preview or export panels."))
    def load_record():
        try:
            p=filedialog.askopenfilename(parent=win,filetypes=[("Figure record","*.figure.json")])
            if not p:return
            rec=read_record(p)
            if panels and not messagebox.askyesno("Figure Studio",t("Mevcut panel listesi değiştirilsin mi?","Replace current panel list?"),parent=win):return
            apply_record(rec)
        except Exception as e:err(e)
    def remove():
        if listing.curselection():panels.pop(listing.curselection()[0]);refresh_list()
    def move(delta):
        if listing.curselection():
            i=listing.curselection()[0];j=i+delta
            if 0<=j<len(panels):panels[i],panels[j]=panels[j],panels[i];refresh_list();listing.selection_set(j)
    row=ttk.Frame(right);row.pack(fill="x",pady=4)
    for label,cmd in [(t("Panel ekle","Add panel"),add_panel),(t("Sil","Remove"),remove),("↑",lambda:move(-1)),("↓",lambda:move(1)),(t("Temizle","Clear"),lambda:(panels.clear(),refresh_list()))]:
        ttk.Button(row,text=label,command=cmd).pack(side="left",padx=2)
    ttk.Button(right,text=t("Görsel kaydını aç…","Load figure record…"),command=load_record).pack(anchor="w",pady=2)
    ttk.Label(right,text=t("Başka modeli eklemek için pencereyi kapatıp modeli seçin; paneller korunur.","Close, choose another model and reopen to add it; panels persist during this session."),wraplength=440).pack(anchor="w")
    refresh_list()
    job={};status=tk.StringVar(win,value=t("Hazır","Ready"))
    ttk.Label(right,textvariable=status,wraplength=440).pack(anchor="w",pady=4)
    row=ttk.Frame(right);row.pack(fill="x")
    buttons=[]
    def unlock():
        for b in buttons:b.configure(state="normal")
        cancel.configure(state="disabled")
    def cleanup():
        d=job.get("tmp");job.clear()
        if d:d.cleanup()
        unlock()
    def finish():
        proc=job["proc"]
        if proc.poll() is None:
            if time.monotonic()-job["start"]>180 or job.get("cancelled"):proc.kill();job["cancelled"]=True
            win.after(150,finish);return
        try:
            if job.get("cancelled"):win.figure_result="CANCELLED";status.set(t("Render iptal edildi veya süre doldu.","Render cancelled or timed out."));return
            output=job["output"]
            if proc.returncode or not output.is_file():
                e=job["request"].with_suffix(".error.txt");raise RuntimeError(e.read_text(encoding="utf-8")[-1800:] if e.exists() else f"Renderer failed (exit {proc.returncode}).")
            target=job["target"]
            if target:
                rec=read_record(sidecar(output))
                if rec["image_sha256"]!=digest(output):raise ValueError("Figure image digest mismatch.")
                with tempfile.TemporaryDirectory(prefix=".collum-",dir=target.parent) as folder:
                    stage=Path(folder) / target.name
                    shutil.copyfile(output,stage);shutil.copyfile(sidecar(output),sidecar(stage))
                    os.replace(stage,target);os.replace(sidecar(stage),sidecar(target))
                app.io_dir=str(target.parent);win.figure_result="PASS";status.set(f"Saved: {target.name} + .figure.json")
            else:
                with Image.open(output) as im:
                    im.thumbnail((530,360),Image.Resampling.LANCZOS);photo=ImageTk.PhotoImage(im.copy(),master=win)
                preview.configure(image=photo,text="");preview.image=photo;win.figure_result="PASS";status.set(t("Önizleme hazır.","Preview ready."))
        except Exception as e:win.figure_result="FAIL";status.set(t("Render başarısız: ","Render failed: ")+str(e)[-350:])
        finally:
            closing=job.get("closing");cleanup()
            if closing:win.destroy()
    def launch(composite,export):
        if job:return
        win.figure_result=None
        d=None
        try:
            selected=list(panels) if composite else [current()]
            if not selected:raise ValueError("Add at least one panel first.")
            target=None
            if export:
                p=filedialog.asksaveasfilename(parent=win,initialdir=app.io_dir,initialfile="COLLUM_figure.png",defaultextension=".png",filetypes=[("PNG","*.png"),("TIFF","*.tiff *.tif")])
                if not p:return
                target=Path(p)
                if target.suffix.lower() not in (".png",".tif",".tiff"):raise ValueError("PNG or TIFF required.")
                if sidecar(target).exists() and not messagebox.askyesno("Figure Studio",t("Görsel kaydı zaten var. Üzerine yazılsın mı?","Figure record exists. Replace it?"),parent=win):return
                if target.suffix.lower()!=".png" and any(p["options"]["transparent"] for p in selected):raise ValueError("Transparency requires PNG.")
            d=tempfile.TemporaryDirectory(prefix="collum-figure-")
            request=Path(d.name)/"job.json";output=Path(d.name)/("figure"+(target.suffix if target else ".png"))
            request.write_text(json.dumps(dict(panels=selected,preview=not export,width=int(width.get()),columns=int(columns.get()),output=str(output))),encoding="utf-8")
            proc=subprocess.Popen(worker_command(request),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,**worker_kwargs())
            job.update(proc=proc,tmp=d,request=request,output=output,target=target,start=time.monotonic())
            for b in buttons:b.configure(state="disabled")
            cancel.configure(state="normal");status.set(t("Görsel hazırlanıyor…","Rendering…"));win.after(150,finish)
        except Exception as e:
            if d:d.cleanup()
            err(e)
    for label,composite,export in [(t("Önizle","Preview"),False,False),(t("Kaydet…","Export…"),False,True),(t("Panelleri önizle","Preview panels"),True,False),(t("Panelleri kaydet…","Export panels…"),True,True)]:
        b=ttk.Button(row,text=label,command=lambda c=composite,e=export:launch(c,e));b.pack(side="left",padx=2);buttons.append(b)
    def stop():
        if job:job["cancelled"]=True
    cancel=ttk.Button(right,text=t("Render iptal","Cancel render"),command=stop,state="disabled");cancel.pack(anchor="e",pady=3)
    def close():
        if job:job["closing"]=True;stop()
        else:win.destroy()
    previous_grab=win.grab_current()
    def restore_grab(event):
        if event.widget is win and previous_grab is not None and previous_grab.winfo_exists():previous_grab.grab_set()
    win.bind("<Destroy>",restore_grab,add="+")
    win.protocol("WM_DELETE_WINDOW",close);win.grab_set()
    win.figure_controls={"options":options,"add_panel":add_panel,"launch":launch,"close":close,"apply_record":apply_record}
    return win
