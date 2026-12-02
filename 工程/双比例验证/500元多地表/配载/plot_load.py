"""将实件联解 CSV 绘为可打印的 A4 复核曲线。"""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

P=Path(__file__).resolve().parent
def main():
    rows=list(csv.DictReader((P/'实际水头_整车浮态与唇联解.csv').open(encoding='utf-8-sig')))
    valid=[r for r in rows if r['浮唇状态']!='平衡未解']
    plt.rcParams['font.family']=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc').get_name()
    plt.rcParams['axes.unicode_minus']=False
    fig,axs=plt.subplots(2,2,figsize=(11.69,8.27),layout='constrained')
    fig.suptitle('500 元分支 · 前置水头装上整车后的静水配载',fontsize=19,weight='bold')
    groups=list(dict.fromkeys(r['舱况'] for r in valid))
    titles=('浮舱最先没水的顶角','入口前缘的浅侧','唇板到固定篮坎的最浅水深','电机接线口与两桨尖的静水余量')
    fields=('最低浮舱顶角干舷_mm','浮唇最浅浸深_mm','前唇至篮坎通路最浅水深_mm')
    labels=('顶角干舷 / mm','前唇浅侧浸深 / mm','沿程最浅浸深 / mm')
    colors=['#076b66','#a9472e','#a68918','#465b92']
    for ax,field,title,label in zip(axs.flat,fields,titles,labels):
        for case,color in zip(groups,colors):
            r=[v for v in valid if v['舱况']==case]
            ax.plot([float(v['额外前篮等效湿载_g']) for v in r],[float(v[field]) for v in r],marker='o',ms=3.5,label=case,color=color)
        ax.axhline(0,color='#666',lw=.8);ax.set(title=title,ylabel=label,xlabel='前篮额外湿载 / g')
        if field==fields[1]:ax.axhspan(1,3,alpha=.10,color='green')
        ax.grid(alpha=.16)
    axs[0,0].legend(fontsize=8,ncol=2)
    ax=axs[1,1]
    for field,label,color in [('高置电机底Z85最小净空_mm','电机最低点离水面','#076b66'),
                              ('两桨顶Z49最小浸深_mm','浅侧桨尖在水面下','#465b92')]:
        for case,style in [('完好','-'),('前格破损','--')]:
            r=[v for v in valid if v['舱况']==case]
            ax.plot([float(v['额外前篮等效湿载_g']) for v in r],[float(v[field]) for v in r],marker='o',ms=3.5,ls=style,color=color,label=f'{label}，{case}')
    ax.grid(alpha=.16);ax.legend(fontsize=8);ax.set(title=titles[3],xlabel='前篮额外湿载 / g',ylabel='几何余量 / mm')
    fig.savefig(P/'前置配载曲线.pdf');plt.close(fig)
if __name__=='__main__':main()
