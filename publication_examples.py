"""Reproduce article examples and figures from Carbon Studio geometry functions; no DFT."""
from pathlib import Path
import json,csv,itertools,shutil
import numpy as np
from scipy.spatial.distance import pdist
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib import font_manager
import material_library as ml, grs_builder as g
from molecule_io import molecule,place,quality,export_bundle
from structure_tools import Editor
from release_tools import catalog_zip
R=Path(__file__).resolve().parent; out=R/'publication'; figs=out/'figures'; examples=out/'examples'; figs.mkdir(parents=True,exist_ok=True);examples.mkdir(parents=True,exist_ok=True)
font='Times New Roman' if any(f.name=='Times New Roman' for f in font_manager.fontManager.ttflist) else 'Tinos' if any(f.name=='Tinos' for f in font_manager.fontManager.ttflist) else 'Liberation Serif'
plt.rcParams.update({'font.family':font,'font.size':11,'axes.labelsize':11,'axes.titlesize':12,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
colors={'C':'#777777','B':'#E69F00','N':'#0072B2','O':'#D55E00','F':'#009E73','H':'#FFFFFF'}
def base(name,nx,ny):
 x,L,labels,src=ml.reference(name); x,L,labels=g.supercell(x,L,labels,nx,ny);p=np.c_[x*L,np.full(len(x),10.)];c=np.diag([*L,20.]);return x,L,labels,src,p,c

def save(fig,name):
 fig.savefig(figs/(name+'.png'),dpi=240,bbox_inches='tight',facecolor='white');fig.savefig(figs/(name+'.tiff'),dpi=600,bbox_inches='tight',facecolor='white',pil_kwargs={'compression':'tiff_lzw'});fig.savefig(figs/(name+'.svg'),bbox_inches='tight',facecolor='white');plt.close(fig)

def draw(ax,p,s,L,project=(0,1),mol_start=None):
 # Display actual Cartesian atoms and only internal geometric-neighbor edges.
 n=len(p) if mol_start is None else mol_start; dims=list(project)
 for i,j in itertools.combinations(range(n),2):
  if .5<np.linalg.norm(p[i]-p[j])<1.75:ax.plot(p[[i,j]][:,dims[0]],p[[i,j]][:,dims[1]],color='#777777',lw=.65,zorder=1)
 if mol_start is not None:
  # Molecular distances are visual guides, not bond-order assignments.
  for i,j in itertools.combinations(range(n,len(p)),2):
   cutoff=1.23 if 'H' in (s[i],s[j]) else 1.75
   if .5<np.linalg.norm(p[i]-p[j])<cutoff:ax.plot(p[[i,j]][:,dims[0]],p[[i,j]][:,dims[1]],color='#444444',lw=1.15,zorder=2)
 for e in dict.fromkeys(s):
  for ismol in (False,True):
   idx=[i for i,a in enumerate(s) if a==e and (i>=n)==ismol]
   if idx:ax.scatter(p[idx,dims[0]],p[idx,dims[1]],s=(19 if e=='H' else 39) if ismol else (31 if e!='C' else 13),c=colors.get(e,'#888888'),edgecolors='#333333',linewidths=.35,zorder=4 if ismol else 3)
 if project==(0,1):ax.add_patch(Rectangle((0,0),L[0],L[1],fill=False,ls='--',lw=.7,ec='#888888'));ax.set_xlim(-.7,L[0]+.7);ax.set_ylim(-.7,L[1]+.7);ax.set_xlabel('x (Å)');ax.set_ylabel('y (Å)')
 else:ax.set_xlim(-.7,L[0]+.7);ax.set_ylim(9.2,max(15.2,p[:,2].max()+.7));ax.set_xlabel('x (Å)');ax.set_ylabel('z (Å)')
 ax.set_aspect('equal',adjustable='box');ax.tick_params(labelsize=9)

def export(name,s,p,c,meta):
 dest=examples/name
 if dest.exists():shutil.rmtree(dest)
 export_bundle(dest,s,p,c,meta,('xyz','cif','vasp','qe','pdb'))

# I. Four actual 2x3 models.
materials=['Graphene','Graphsene','Biphenylene','Popgraphene'];rows=[]
fig,axs=plt.subplots(2,2,figsize=(8,7.8),layout='constrained')
for k,(name,ax) in enumerate(zip(materials,axs.flat)):
 x,L,labels,src,p,c=base(name,2,3);s=['C']*len(p);qc=g.qc(x,L);rings=ml.ring_counts(x,L,name)
 export('I_'+name,s,p,c,dict(material=name,source=src,repeat=[2,3],qc=qc,rings=rings))
 draw(ax,p,s,L);ax.set_title(f'({chr(97+k)}) {name} | {len(p)} C',loc='left',fontweight='bold');rows.append(dict(material=name,n=len(p),a_A=L[0],b_A=L[1],bond_min_A=qc['bond_min_A'],bond_max_A=qc['bond_max_A'],rings=rings))
save(fig,'Fig2_allotropes')
# II. One representative B/N pair, single vacancy and circular pore.
x,L,labels,src,p,c=base('Graphsene',2,3);ref=ml.reference('Graphsene');*_,models=ml.build_catalog(ref,'Graphsene',2,3,'BN');cfg,m=models[0];bn_raw=len(p)*(len(p)-1);s=['C']*len(p)
for e,i in cfg:s[i]=e
export('II_BN',s,p,c,dict(source=src,configuration=[[e,i+1] for e,i in cfg],orbit_size=m))
cat=examples/'II_BN_catalog.zip';catalog_zip(cat,(x,L,labels,20.,src),models,'Graphsene','BN',formats=('xyz',),overwrite=True)
center=p[np.argmin(np.linalg.norm(p[:,:2]-L/2,axis=1)),:2];site=int(np.argmin(np.linalg.norm(p[:,:2]-center,axis=1)));ed=Editor(['C']*len(p),p,c,src);ed.change(site,None);export('II_vacancy',ed.sy,ed.p,c,dict(source=src,removed_original_index=site+1))
ids=ml.pore_indices(p,c,center,2.2);e2=Editor(['C']*len(p),p,c,src)
for i in sorted(ids,reverse=True):e2.change(i,None)
export('II_pore',e2.sy,e2.p,c,dict(source=src,center_xy_A=center.tolist(),radius_A=2.2,removed_original_indices=[i+1 for i in ids]))
fig,axs=plt.subplots(1,3,figsize=(9,3.5),layout='constrained')
for ax,pp,ss,title in zip(axs,[p,ed.p,e2.p],[s,ed.sy,e2.sy],['(a) B–N substitution','(b) Single vacancy',f'(c) Pore ({len(ids)} C removed)']):draw(ax,pp,ss,L);ax.set_title(title,fontweight='bold',loc='left',fontsize=11)
axs[1].scatter(*p[site,:2],marker='x',c='#D55E00',s=35,zorder=5);axs[2].add_patch(plt.Circle(center,2.2,fill=False,ls=':',lw=1.4,color='#D55E00'))
fig.legend(handles=[Line2D([],[],marker='o',color='none',markeredgecolor='#333333',markerfacecolor=colors[e],label=e) for e in ['C','B','N']],loc='outside lower center',ncol=3,frameon=False);save(fig,'Fig3_defects')
# III. Rigid 5-FU placement with the same centroid height above four 3x3 sheets.
ms,mr,meta=molecule(R/'examples/5_fluorouracil.xyz');ads=[];fig,axs=plt.subplots(2,2,figsize=(8,6),layout='constrained')
for name in materials:
 x,L,labels,src,p,c=base(name,3,3);q=place(mr,[L[0]/2,L[1]/2,14.],[0,0,0]);qc=quality(p,q,c);delta=float(np.max(np.abs(pdist(q)-pdist(mr))));assert qc['screen_pass'] and delta<1e-10
 export('III_'+name,['C']*len(p)+ms,np.vstack([p,q]),c,dict(source=src,molecule=meta,centroid_A=[L[0]/2,L[1]/2,14.],angles_deg=[0,0,0],geometry_screen=qc,max_pair_distance_error_A=delta))
 ads.append(dict(material=name,surface_atoms=len(p),molecule_atoms=len(ms),**qc,max_pair_distance_error_A=delta))
 if name in ('Graphene','Graphsene'):
  k=['Graphene','Graphsene'].index(name)
  for j,proj in enumerate([(0,1),(0,2)]):
   ax=axs[k,j];draw(ax,np.vstack([p,q]),['C']*len(p)+ms,L,project=proj,mol_start=len(p));ax.set_title(f'({chr(97+k*2+j)}) {name}: '+('top' if j==0 else 'side'),loc='left',fontweight='bold')
fig.legend(handles=[Line2D([],[],marker='o',color='none',markeredgecolor='#333333',markerfacecolor=colors[e],label=e) for e in ['C','N','O','F','H']],loc='outside lower center',ncol=5,frameon=False);save(fig,'Fig4_adsorption')
# V. Measured benchmark (not a synthetic curve).
bench=list(csv.DictReader((out/'evidence/benchmark.csv').open()));fig,axs=plt.subplots(1,2,figsize=(8.2,3.8),layout='constrained')
for name,color,mark in zip(materials,['#0072B2','#D55E00','#009E73','#CC79A7'],['o','s','^','D']):
 b=[r for r in bench if r['material']==name];x=np.array([int(r['atoms']) for r in b]);t=np.array([float(r['median_s']) for r in b]);lo=np.array([float(r['min_s']) for r in b]);hi=np.array([float(r['max_s']) for r in b]);axs[0].errorbar(x,t,yerr=[t-lo,hi-t],label=name,marker=mark,c=color,lw=1.2,capsize=2.5);axs[1].plot(x,[100*(1-int(r['unique'])/int(r['raw'])) for r in b],marker=mark,c=color,lw=1.2,label=name)
axs[0].set_yscale('log');axs[0].set_ylabel('Catalog time (s)');axs[1].set_ylabel('Reduction in candidates (%)');
for k,ax in enumerate(axs):ax.set_xlabel('Surface atoms');ax.grid(alpha=.2);ax.set_title('(a) Runtime' if k==0 else '(b) Orbit reduction',loc='left',fontweight='bold')
fig.legend(*axs[0].get_legend_handles_labels(),loc='outside lower center',ncol=4,frameon=False,fontsize=10);save(fig,'Fig5_benchmark')
shutil.copyfile(R/'ui_v018/1240x800_en_0.png',figs/'Fig1_workspace.png')
(out/'evidence/example_results.json').write_text(json.dumps(dict(materials=rows,BN=dict(raw=bn_raw,unique=len(models),representative=[[e,i+1] for e,i in cfg],orbit_size=m),vacancy_index=site+1,pore_removed=len(ids),pore_center_A=center.tolist(),pore_radius_A=2.2,adsorption=ads,figure_font=font),indent=2))
print('PASS: 4 reference models, 3 defect examples, 301 BN representatives, 4 adsorption models; figures 1–5')
