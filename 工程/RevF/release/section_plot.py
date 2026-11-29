"""Section of the CAD tessellation at X=0. Axes are transverse position and height in mm."""
from pathlib import Path
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon
p=Path(__file__).parent
fig,ax=plt.subplots(figsize=(7.9,3.1),dpi=180);fig.patch.set_facecolor('#f7f5ee');ax.set_facecolor('#f7f5ee')
ax.axhspan(110,621.58,color='#e1eae5')
for sign in (-1,1):
 outline=[]
 for u,h,st in [(138,271,0),(-138,271,90),(-138,-271,180),(138,-271,270)]:
  for ang in np.linspace(st,st+90,23):
   outline.append((934*sign+u+28*np.cos(np.deg2rad(ang)),511+h+28*np.sin(np.deg2rad(ang))))
 ax.add_patch(Polygon(outline,fc='#b3c8b7',ec='none'))
dt=np.dtype([('n','<f4',(3,)),('v','<f4',(3,3)),('att','<u2')])
for n in ['internal_tank_1','internal_tank_-1','continuous_body_skin','bonnet_front','flush_service_panel_-1','flush_service_panel_1','incline_belt','conveyor_cheek_0','conveyor_cheek_1']:
 files=list((p/'stl').glob('*_'+n+'_*.stl')) or list(Path('/workspace/RevD/checked/stl').glob('*_'+n+'_*.stl'))
 tri=np.frombuffer(files[0].read_bytes(),dtype=dt,offset=84)['v'].astype('float64')
 tri=tri[(tri[:,:,0].min(axis=1)<.017)&(tri[:,:,0].max(axis=1)>.017)]
 segments=[]
 for t in tri:
  pts=[]
  for a,b in zip(t,t[[1,2,0]]):
   if (a[0]>.017)!=(b[0]>.017):
    pts.append((a+(.017-a[0])/(b[0]-a[0])*(b-a))[1:])
  if len(pts)==2:segments.append(pts)
 ax.add_collection(LineCollection(segments,colors='#446257' if 'tank' in n else '#253d34',linewidths=.92))
ax.axhline(621.58,color='#47778c',lw=1.15,ls='--');ax.text(-1120,639,'WL 622',fontsize=8,color='#306278')
for k,txt in [(-1,'L'),(1,'R')]:ax.text(934*k,438,txt,fontsize=14,ha='center',color='#365948')
ax.set(xlim=(-1230,1230),ylim=(110,1110),aspect='equal');ax.axis('off');fig.tight_layout(pad=0)
fig.savefig(p/'section.png',facecolor=fig.get_facecolor(),bbox_inches='tight',pad_inches=.03);plt.close(fig)
