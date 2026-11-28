from pathlib import Path
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path as MPath
from matplotlib.patches import Polygon
p=Path(__file__).parent;fig,ax=plt.subplots(figsize=(7.2,3),dpi=160)
fig.patch.set_facecolor('#f7f5ee');ax.set_facecolor('#f7f5ee')
phi=np.deg2rad(.838);co=np.cos(phi);si=np.sin(phi)
def yz(y,z):return co*y+si*z,-si*y+co*z
ax.axhspan(140,542.86,facecolor='#dae8e0');ax.axhline(542.86,color='#4f9187',lw=1.5)
for cy in [-988,988]:
 pts=[]
 for yy,zz,ang in [(138,218,0),(-138,218,90),(-138,-218,180),(138,-218,270)]:
  for a in np.linspace(ang,ang+90,18):
   pts.append(yz(cy+yy+82*np.cos(np.deg2rad(a)),552+zz+82*np.sin(np.deg2rad(a))))
 ax.add_patch(Polygon(pts,closed=True,ec='#254d43',fc='#89a89b',lw=1.2,alpha=.84))
cg=yz(47.115,680);ax.scatter(*cg,s=25,color='#a95f36');ax.text(cg[0]+35,cg[1]+16,'G',fontsize=10)
ax.set(xlim=(-1350,1350),ylim=(145,960),aspect='equal',xlabel='Transverse position  /  mm',ylabel='Height  /  mm');ax.tick_params(labelsize=8);ax.spines[['top','right']].set_visible(False);fig.tight_layout();fig.savefig(p/'waterline.png');plt.close(fig)
