"""Compact bilingual defect preview dialog; no structural change until Apply."""
import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import defect_tools as dt


def error_message(message,lang):
    """Explain rejected geometry without changing the requested parameters."""
    if lang!='tr':return message
    reasons=[
        ('Select a surface atom','Önce pencereyi kapatıp 3B yüzeyden bir atom seçin.'),
        ('no remaining atom','Daire hiçbir mevcut atomu kesmiyor. Merkezi değiştirin veya yarıçapı artırın.'),
        ('touch or overlap','Gözenekler periyodik sınırlar dahil çakışıyor. Yarıçapı/dizi sayısını azaltın veya daha büyük hücre oluşturun.'),
        ('Cannot place','Bu hücreye istenen sayıda çakışmayan gözenek yerleştirilemedi. Sayıyı/yarıçapı azaltın veya hücreyi büyütün.'),
        ('Radius must','Yarıçap pozitif ve kısa hücre kenarının yarısından küçük olmalı.'),
        ('nominal pore area','Nominal gözenek alanı hücre alanını aşıyor. Sayıyı veya yarıçapı azaltın.'),
        ('Connectivity screen','Geometrik bağlantı kontrolü geçmedi. Parametreleri değiştirip yeniden önizleyin.'),
        ('Rounded vacancy count','Yuvarlanan vakans sayısı en az bir atom silmeli ve en az iki atom bırakmalı.'),
        ('Vacancy percentage','Vakans yüzdesi 0 ile 100 arasında olmalı (uçlar hariç).'),
        ('Seed:', 'Seed 0–4294967295 arasında tam sayı olmalı.'),
        ('no geometric neighbour','Seçili atomun geometrik komşusu bulunamadı.'),
        ('Defect must remove','En az bir atom silinmeli ve en az iki atom kalmalı.'),
        ('could not convert','Sayısal alanlara geçerli sayı yazın; ondalık ayırıcı olarak nokta kullanın.'),
        ('invalid literal','Tam sayı alanlarına geçerli tam sayı yazın.')]
    return next((tr for key,tr in reasons if key in message),message)


def open_defects(a):
    if a.pose_pending():raise ValueError(a.t('Önce molekül yerleşimini uygulayın.','Apply molecule placement first.'))
    t=a.t;ed=a.editor;orig=list(a.selected);n=len(ed.sy)
    anchor=orig[-1] if orig and 0<=orig[-1]<n else None
    L=np.diag(ed.cell)[:2]
    # A default centre on a remaining atom avoids an empty disk inside intrinsic rings.
    nearest=int(np.argmin(np.linalg.norm(dt.mic(ed.p[:,:2]-L/2,L),axis=1)))
    xy=ed.p[anchor if anchor is not None else nearest,:2]%L
    w=tk.Toplevel(a.root);w.title(t('Kusur ve gözenek','Defect & porosity'));w.transient(a.root);w.configure(bg=a.bg);w.resizable(False,False)
    f=ttk.Frame(w,style='Card.TFrame',padding=14);f.pack(fill='both',expand=True)
    a.label(f,'Kusur ve gözenek tasarımı','Defect & porosity','Title.TLabel').pack(anchor='w')
    a.label(f,'Etkin yüzey · Geometrik atom silme','Active surface · Geometric atom removal','Muted.TLabel').pack(anchor='w',pady=(0,8))
    labels=[t('Tek vakans (seçili atom)','Single vacancy (selected atom)'),t('Komşu çift vakans','Adjacent double vacancy'),t('Rastgele vakans (%)','Random vacancies (%)'),t('Tek dairesel gözenek','Single circular pore'),(t('Düzenli gözenek (nanomesh)','Regular pores (nanomesh)') if a.material=='Graphene' else t('Düzenli gözenek dizisi','Regular pore array')),(t('Rastgele gözenek (holey)','Random pores (holey)') if a.material=='Graphene' else t('Rastgele gözenekler','Random pores'))]
    mode=ttk.Combobox(f,values=labels,state='readonly',width=32);mode.current(3);mode.pack(fill='x',pady=(0,5))
    guidance=tk.StringVar();ttk.Label(f,textvariable=guidance,style='Muted.TLabel',wraplength=350,justify='left').pack(anchor='w',fill='x',pady=(0,5))
    area=ttk.Frame(f,style='Card.TFrame');area.pack(fill='x');fields={};rows={}
    for key,tr,en,val in [('percent','Vakans (%)','Vacancies (%)','5'),('x','Merkez X (Å)','Centre X (Å)',f'{xy[0]:.4f}'),('y','Merkez Y (Å)','Centre Y (Å)',f'{xy[1]:.4f}'),('radius','Yarıçap (Å)','Radius (Å)','1.5'),('nx','Dizi X','Grid X','2'),('ny','Dizi Y','Grid Y','2'),('count','Gözenek sayısı','Pore count','2'),('seed','Rastgelelik tohumu','Random seed','42')]:
        v=tk.StringVar(value=val);fields[key]=v;row=ttk.Frame(area,style='Card.TFrame');rows[key]=row;a.label(row,tr,en).pack(side='left');ttk.Entry(row,textvariable=v,width=12).pack(side='right')
    seed_button=ttk.Button(area,text=t('Sonraki seed','Next seed'),command=lambda:safe(next_seed))
    anchor_text=a.label(area,'Seçili yüzey atomu: '+(str(ed.ids[anchor]) if anchor is not None else 'yok'),'Selected surface atom: '+(str(ed.ids[anchor]) if anchor is not None else 'none'),'Muted.TLabel');connected=tk.BooleanVar(value=True);ttk.Checkbutton(f,text=t('Tek bağlı bileşen şartı','Require one connected component'),variable=connected).pack(anchor='w',pady=(8,3))
    msg=tk.StringVar(value=t('Önizleme ile silinecek atomları görün.','Preview the atoms to be removed.'));ttk.Label(f,textvariable=msg,style='Muted.TLabel',wraplength=350,justify='left').pack(anchor='w',fill='x',pady=5)
    a.label(f,'Geometrik başlangıç modeli. Tüm elementler silinebilir; kenar yeniden yapılanmaz.','Starting geometry. All elements may be removed; no edge reconstruction.','Muted.TLabel',wraplength=350).pack(anchor='w',pady=5)
    footer=ttk.Frame(f,style='Card.TFrame');footer.pack(fill='x',pady=(6,0));state={};applied=False
    def cancel():
        if not applied:a.set_area(orig)
        w.destroy()
    def invalidate(*_):
        state.clear();apply_btn.configure(state='disabled');msg.set(t('Önizleme gerekli.','Preview required.'));a.set_area(orig)
    def change(*_):
        for row in rows.values():row.pack_forget()
        anchor_text.pack_forget();seed_button.pack_forget();m=dt.MODES[mode.current()]
        keys={'single':(), 'adjacent_pair':(), 'random_vacancies':('percent','seed'),'single_pore':('x','y','radius'),'grid_pores':('nx','ny','radius'),'random_pores':('count','radius','seed')}[m]
        if m in ('single','adjacent_pair'):anchor_text.pack(anchor='w')
        for k in keys:rows[k].pack(fill='x',pady=2)
        hints={
            'single':t('Önce yüzeyden bir atom seçin.','Select a surface atom before opening this dialog.'),
            'adjacent_pair':t('Seçili atom ve en yakın geometrik komşusu silinir.','Removes the selected atom and its nearest geometric neighbour.'),
            'random_vacancies':t('Seed, rastgele atom seçimini belirler.','The seed determines random atom selection.'),
            'single_pore':t('Merkez ve yarıçap Å cinsindendir.','Centre and radius are in Å.'),
            'grid_pores':t('Merkezler eşit aralıklı. Yarıçap < min(a/Nx,b/Ny)/2 olmalı.','Equally spaced centres. Radius must be < min(a/Nx,b/Ny)/2.'),
            'random_pores':t('Seed ile rastgele merkezler; daireler çakışmaz.','Seeded random centres; nominal circles cannot overlap.')}
        guidance.set(hints[m])
        if 'seed' in keys:seed_button.pack(anchor='e',pady=(2,0))
        invalidate()
    def preview():
        invalidate();m=dt.MODES[mode.current()];get=lambda k:fields[k].get();kw={'connected':connected.get()}
        if m in ('single','adjacent_pair'):
            if anchor is None:raise ValueError('Select a surface atom first.')
            kw['anchor']=anchor
        if m=='random_vacancies':kw.update(percent=float(get('percent')),seed=int(get('seed')))
        if m.endswith('pore') or m.endswith('pores'):kw['radius']=float(get('radius'))
        if m=='single_pore':kw['center']=(float(get('x')),float(get('y')))
        if m=='grid_pores':kw['grid']=(int(get('nx')),int(get('ny')))
        if m=='random_pores':kw.update(count=int(get('count')),seed=int(get('seed')))
        ids,record=dt.plan(ed,m,**kw);state.update(indices=ids,record=record);a.set_area(ids);r=record['after'];p=record['parameters'];s=t('Silinecek','Remove')+f": {len(ids)}/{n} ({100*record['removed_fraction']:.2f}%)\n"+t('Kalan atom','Remaining atoms')+f": {r['atom_count']} · "+t('Bileşen','Components')+f": {r['graph_components']}\n"+t('Eksik koordinasyonlu site','Undercoordinated sites')+f": {r['undercoordinated_sites']} · "+t('İzole','Isolated')+f": {r['isolated_sites']}"
        if 'nominal_circle_area_fraction' in p:
            s+='\n'+t('Nominal daire alan oranı','Nominal circle area fraction')+f": {100*p['nominal_circle_area_fraction']:.2f}%"
            s+='\n'+t('Nominal gözenek yoğunluğu','Nominal pore density')+f": {p['nominal_pore_density_nm2']:.3f} nm⁻²"
            if p['min_center_distance_A'] is not None:s+='\n'+t('En yakın merkez aralığı','Minimum centre separation')+f": {p['min_center_distance_A']:.2f} Å"
        if not record['screen_pass']:s+='\n'+t('Bağlantı kontrolü geçmedi. Yarıçapı/sayıyı azaltın veya rastgele modda seed değiştirin.','Connectivity screen failed. Reduce radius/count or change seed in random mode.')
        msg.set(s);apply_btn.configure(state='normal' if record['screen_pass'] or not connected.get() else 'disabled')
    def apply():
        nonlocal applied
        if not state:raise ValueError('Preview required.')
        r=state['record'];ids=state['indices']
        if not r['screen_pass'] and not messagebox.askyesno(t('Geometrik uyarı','Geometry warning'),t('Bağlantısız modeli yine de oluştur?','Create disconnected model anyway?'),parent=w):return
        a.apply_defect_plan(ids,r);applied=True;w.destroy()
    def next_seed():
        seed=int(fields['seed'].get())
        if not 0<=seed<=2**32-1:raise ValueError('Seed: integer 0–4294967295 required.')
        fields['seed'].set(str((seed+1)%2**32))
        preview()
    def safe(fn):
        try:fn()
        except (ValueError,TypeError,OverflowError) as exc:
            message=error_message(str(exc),a.lang)
            msg.set(message)
            messagebox.showerror(t('Girdileri kontrol edin','Check inputs'),message,parent=w)
    ttk.Button(footer,text=t('İptal','Cancel'),command=cancel).pack(side='left');ttk.Button(footer,text=t('Önizle','Preview'),command=lambda:safe(preview)).pack(side='left',padx=5);apply_btn=ttk.Button(footer,text=t('Uygula','Apply'),style='Accent.TButton',command=lambda:safe(apply));apply_btn.pack(side='right');mode.bind('<<ComboboxSelected>>',change)
    for v in [*fields.values(),connected]:v.trace_add('write',invalidate)
    w.protocol('WM_DELETE_WINDOW',cancel);w.bind('<Escape>',lambda e:cancel());change();w.update_idletasks();w.geometry(f'+{max(0,a.root.winfo_rootx()+20)}+{max(0,a.root.winfo_rooty()+90)}');w.grab_set();w.focus_set()
    # Named controls for UI regression without bypassing the dialog's callbacks.
    w.defect_test_controls=dict(mode=mode,fields=fields,preview=preview,apply=apply,cancel=cancel,apply_button=apply_btn,message=msg,next_seed=next_seed,guidance=guidance)
    return w
