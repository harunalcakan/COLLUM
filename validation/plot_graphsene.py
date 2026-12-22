import sys
from pathlib import Path
import argparse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'collum'))
parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);args=parser.parse_args();out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
import graphsene_workflow as w
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
plt.rcParams.update({'font.family':'Liberation Serif','font.size':11,'axes.titlesize':12})
fig,ax=plt.subplots(2,2,figsize=(8.1,6.4),constrained_layout=True)
for k,(a,rep,cfg,met,title) in enumerate(zip(ax.flat,['primitive','rectangular','rectangular','rectangular'],[(),(),w.config(*w.LITERATURE[13]),w.config(*w.LITERATURE[13])],[None,None,None,('Cu','Cu')],['(a) Primitive cell (10 C)','(b) Rectangular cell (20 C)','(c) S1b model 14 (figure-derived)','(d) Initial Cu–Cu placement'])):
 p,c,l,s=w.reference(1 if k<2 else 2,1 if k<2 else 2,rep);v={i for e,i in cfg if e=='V'};n={i for e,i in cfg if e=='N'};corn=np.array([[0,0],c[0,:2],c[0,:2]+c[1,:2],c[1,:2],[0,0]])
 a.plot(*corn.T,ls='--',c='#ac8542',lw=1)
 for i,j,dx,dy,_ in w.bonds(p,c):
  if dx==dy==0 and i<j and i not in v and j not in v:a.plot([p[i,0],p[j,0]],[p[i,1],p[j,1]],c='#838383',lw=1)
 keep=[i for i in range(len(p)) if i not in v and i not in n];a.scatter(*p[keep,:2].T,s=22 if k>=2 else 30,c='#525b66',zorder=3)
 if n:a.scatter(*p[sorted(n),:2].T,s=30,c='#4477aa',zorder=4)
 if v:a.scatter(*p[sorted(v),:2].T,s=36,facecolors='#dd9933' if met else 'none',edgecolors='#aa5533',linewidth=1.3,zorder=4)
 if k<2:
  for i in range(len(p)):a.annotate(l[i],p[i,:2],xytext=(2,4),textcoords='offset points',fontsize=8)
 a.set_title(title,loc='left');a.set_aspect('equal');a.axis('off');a.margins(.12)
fig.legend(handles=[Line2D([],[],marker='o',color='none',markerfacecolor='#525b66',markeredgecolor='#525b66',label='C'),Line2D([],[],marker='o',color='none',markerfacecolor='#4477aa',markeredgecolor='#4477aa',label='N'),Line2D([],[],marker='o',color='none',markerfacecolor='none',markeredgecolor='#aa5533',label='Vacant site'),Line2D([],[],marker='o',color='none',markerfacecolor='#dd9933',markeredgecolor='#aa5533',label='Cu (initial)')],loc='outside lower center',ncol=4,frameon=False)
for ext in ('png','pdf','svg'):fig.savefig(out/('graphsene_models.'+ext),dpi=600 if ext=='png' else 300)
