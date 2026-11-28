from pathlib import Path
from collections import Counter
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap
source=Path('/workspace/RevF/release/Bracket.vtk').read_text().splitlines()
p=next(i for i,s in enumerate(source) if s.startswith('POINTS'));v=next(i for i,s in enumerate(source) if s.startswith('VECTORS'));c=next(i for i,s in enumerate(source) if s.startswith('CELLS'))
points=np.loadtxt(source[p+1:c]);nc=int(source[c].split()[1]);cells=np.loadtxt(source[c+1:c+1+nc],dtype=int)[:,1:];displ=np.loadtxt(source[v+1:])
faces=cells[:,[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]].reshape(-1,4)
_,idx,num=np.unique(np.sort(faces,axis=1),axis=0,return_index=True,return_counts=True);faces=faces[idx[num==1]]
eye=np.array([1.,-2.8,1.45]);eye/=np.linalg.norm(eye);rt=np.cross([0,0,1],eye);rt/=np.linalg.norm(rt);up=np.cross(eye,rt)
xyz=points[faces];norm=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]);visible=norm@eye>.00001
faces=faces[visible];order=np.argsort(points[faces].mean(axis=1)@eye);faces=faces[order]
proj=np.stack([points@rt,points@up],axis=-1);polys=proj[faces];uz=displ[faces,2].mean(axis=1)
scale=['#392039','#8a2e55','#d4423e','#fa812c','#ffd85b']
cmap=LinearSegmentedColormap.from_list('autumn',scale);color=cmap(np.clip(uz/.165,0,1))
fig,ax=plt.subplots(figsize=(4,2.5),dpi=240)
ax.add_collection(PolyCollection(polys,facecolors=color,edgecolors='#51354b',linewidths=.105));ax.autoscale_view();ax.axis('off');ax.set_aspect('equal');ax.margins(.015)
fig.savefig('支臂位移场.png',transparent=True,bbox_inches='tight',pad_inches=0,dpi=240)
print('uz range',displ[:,2].min(),displ[:,2].max(),'tip',displ[np.isclose(points[:,0],322),2].mean())
