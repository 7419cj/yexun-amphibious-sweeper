"""Plot simulated 0.1 s controller, trajectories logged every third tick."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Rectangle
from matplotlib import font_manager
import numpy as np
D=Path(__file__).resolve().parent
font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
if font.exists():
    font_manager.fontManager.addfont(str(font))
    plt.rcParams['font.family']=font_manager.FontProperties(fname=str(font)).get_name()
with (D/'导航轨迹.csv').open(encoding='utf-8-sig') as f:r=list(csv.DictReader(f))
fig,axes=plt.subplots(1,2,figsize=(8,3.15),layout='constrained')
for ax,tag,title in zip(axes,['硬地_十一条往返清扫带','限定直径立柱自主重规划'],['硬地 · 11 条往返轨迹','限定直径标柱 · 检出后绕行']):
    g=[x for x in r if x['工况']==tag and x['种子']=='4']
    a=np.array([(float(x['真值X_m']),float(x['真值Y_m'])) for x in g])
    ax.add_patch(Rectangle((0,0),1.6,1.25,fc='#f5faf9',ec='#43645d'))
    if tag.startswith('限定'):
        for radius,face in [(.32,'#f1ddd1'),(.03,'#a8532f')]:
            ax.add_patch(Circle((.85,.35),radius,fc=face))
    ax.plot(a[:,0],a[:,1],color='#148676',lw=1.6)
    ax.scatter(a[0,0],a[0,1],s=22,c='#172f42')
    ax.set(xlim=(-.03,1.63),ylim=(-.04,1.29),aspect='equal',title=title,xlabel='X (m)',ylabel='Y (m)')
    ax.spines[['top','right']].set_visible(False)
fig.savefig(D/'围场导航轨迹.png',dpi=160)
