"""闭孔浮条 1:1 DXF 裁切轮廓（不含刀缝）与双尺寸安装图。"""
from pathlib import Path
import ezdxf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
P=Path(__file__).resolve().parent
CONFIG={'S':(-142,48,15,48,78),'L':(-84,69,40,32,77)}
def main():
    plt.rcParams['font.family']=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
    plt.rcParams['axes.unicode_minus']=False
    fig,axs=plt.subplots(2,2,figsize=(11.69,8.27),layout='constrained');fig.suptitle('舷侧可拆浮条 · 裁切与绑装',fontsize=19)
    for col,(key,(x0,x1,w,z0,z1)) in enumerate(CONFIG.items()):
        length,height=x1-x0,z1-z0
        doc=ezdxf.new('R2010');doc.units=4;m=doc.modelspace()
        doc.layers.new('CUT',dxfattribs={'color':3})
        m.add_lwpolyline([(0,0),(length,0),(length,w),(0,w)],close=True,dxfattribs={'layer':'CUT'})
        doc.saveas(P/f'浮条{key}_单件平面1比1_mm.dxf')
        ax=axs[0,col];ax.set_title(f'{key}型  /  每舷一条  {length} × {w} × {height} mm',loc='left')
        ax.add_patch(Rectangle((-100,76),193,33,fc='#dce8e9',ec='#365863'))
        ax.add_patch(Rectangle((x0,109),length,w,fc='#e5bf75',ec='#755523',lw=1.4))
        for x in (-39,40):ax.axvline(x,color='#678075',ls='--',lw=1);ax.axvspan(x+(7 if x<0 else -11),x+(11 if x<0 else -7),color='#126354',alpha=.8)
        if key=='L':
            ax.axvline(x0-10,ymin=.37,ymax=.82,color='#9c372f',ls=':',lw=1.8)
            ax.text(-145,151,'L初装标记 X−94',fontsize=8,color='#9c372f')
        ax.annotate('闭孔条',(0,109+w/2),(18,153),arrowprops=dict(arrowstyle='->'),fontsize=9)
        ax.text(-99,88,'已有浮舱');ax.set(xlim=(-152,100),ylim=(65,162),aspect='equal',xlabel='车体 X / mm',ylabel='左舷 Y / mm')
        ax=axs[1,col];ax.set_title('沿横杆方向剖视  /  右舷对称',loc='left')
        ax.add_patch(Rectangle((76,21.2),33,59.5,fc='#dce8e9',ec='#365863'))
        ax.add_patch(Rectangle((109,z0),w,height,fc='#e5bf75',ec='#755523'))
        ax.add_patch(Rectangle((68,16),46,5.2,fc='#52747b'))
        loop=[(73,20),(73,83),(109+w+2,83),(109+w+2,z0-2),(110,z0-2),(109,20),(73,20)]
        ax.plot(*zip(*loop),c='#126354',lw=2);ax.text(73,8,f'4条独立绑带  ≥{300 if key=="S" else 350} mm')
        ax.text(74,90,'原浮舱窝带保留；新带沿横杆旁另绕。',fontsize=8)
        ax.set(xlim=(58,164),ylim=(0,103),aspect='equal',xlabel='|Y| / mm',ylabel='Z / mm')
    fig.savefig(P/'舷侧浮条裁切与绑装图.pdf');plt.close(fig)
if __name__=='__main__':main()
