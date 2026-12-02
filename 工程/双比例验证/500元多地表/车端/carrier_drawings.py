"""Plot dimensioned vehicle installation references from the vehicle CAD and its common datum."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib import font_manager
import numpy as np
ROOT=Path(__file__).resolve().parent
font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
if font.is_file():font_manager.fontManager.addfont(str(font));plt.rcParams['font.family']=font_manager.FontProperties(fname=str(font)).get_name()
plt.rcParams['axes.unicode_minus']=False;plt.rcParams['pdf.fonttype']=42
blue='#17687a';amber='#a95219';grey='#536469';light='#dceff0';green='#4b7842'


def rect(ax,x0,y0,x1,y1,c,**kw):
    ax.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,facecolor=kw.pop('fc',c),edgecolor=c,lw=1.15,**kw))


def panel(ax,xs,ys,xlabel,ylabel):
    ax.set(xlim=xs,ylim=ys,xlabel=xlabel,ylabel=ylabel,aspect='equal')
    ax.tick_params(labelsize=8);ax.grid(lw=.35,alpha=.3);ax.set_axisbelow(True)


def note(ax,s):
    ax.axis('off');ax.text(0,.98,s,va='top',fontsize=11,linespacing=1.65,color='#253b42')


def page(pdf,number,title,draw):
    fig=plt.figure(figsize=(16.535,11.693),layout='constrained')
    fig.get_layout_engine().set(rect=(.025,.02,.95,.89),w_pad=.11,h_pad=.1)
    fig.suptitle(f'单车500元型　{title} ｜ V{number:02}　单位 mm',x=.05,y=.97,ha='left',fontsize=20)
    axes=fig.subplot_mosaic([['a','b'],['c','d']],width_ratios=[1.6,1.05],height_ratios=[1.05,.95])
    draw(axes)
    pdf.savefig(fig);plt.close(fig)


def planpage(a):
    ax=a['a'];panel(ax,(-238,114),(-128,128),'车体 X','车体 Y');ax.set_title('俯视安装基准　绿色为浮舱，虚线为换头作业区域')
    for s in (-1,1):
        yy=lambda y:s*y
        rect(ax,-100,min(yy(76),yy(109)),93,max(yy(76),yy(109)),green,fc='#e4f0df')
        rect(ax,-85,yy(33.2)-5,85,yy(33.2)+5,grey,fc='white')
        rect(ax,-103.5,yy(64.5)-9.5,-60.5,yy(64.5)+9.5,grey)
        rect(ax,-117,yy(33.2)-5,-47,yy(33.2)+5,blue,fc=light)
        for x in (-77,-52):ax.plot(x,yy(33.2),'o',color=blue,ms=3)
        ax.plot(-82,yy(64.5),'o',color=amber)
    for x in (-39,40):rect(ax,x-5,-114,x+5,114,blue,fc='none')
    rect(ax,-120,-53,-116,53,blue,fc=light)
    rect(ax,-224,-74,-120,89.5,amber,fc='none',ls='--')
    rect(ax,-50,-42.3,79,42.3,grey,fc='none',ls=':')
    ax.plot(66,0,'o',color=amber)
    ax.annotate('两驱动轮 X−82 / Y±64.5',xy=(-82,64.5),xytext=(-156,114),fontsize=9,arrowprops={'arrowstyle':'->'})
    ax.annotate('后支点 X66 / Y0',xy=(66,0),xytext=(4,54),fontsize=9,arrowprops={'arrowstyle':'->'})
    ax.text(-216,-68,'硬地头外廓',fontsize=9,color=amber)
    ax=a['c'];panel(ax,(-235,113),(-6,112),'车体 X','车体 Z');ax.set_title('侧视　普通轮与滚珠基线')
    ax.plot([-235,113],[0,0],c=grey,lw=2)
    rect(ax,-85,25,85,39,blue,fc=light);rect(ax,-120,37.2,-116,56,blue,fc=light)
    rect(ax,-100,21.2,93,80.7,green,fc='none',ls='--');rect(ax,-50,39,79,99.2,grey,fc='none',ls=':')
    for x,r in ((-82,21.5),(66,6.35)):ax.add_patch(Circle((x,r),r,edgecolor=amber,fc='none',lw=2))
    ax.add_patch(Circle((66,15),15,edgecolor=amber,fc='none',ls=':'))
    rect(ax,-83,86.321,-71,96.321,grey,fc='none')
    ax.plot([-82,-77],[21.5,91.321],c=grey,ls=':');ax.plot([100,100],[29,37],'+',color=blue,ms=8)
    ax.annotate('桨位 Z29 / 37',xy=(100,37),xytext=(9,47),fontsize=8,arrowprops={'arrowstyle':'->'})
    ax.text(-222,8,'接地点 Z0',fontsize=9);ax.text(26,3,'虚线 Ø30 选装',fontsize=9)
    note(a['b'],'安装基准与尺寸\n\n前向为 −X。硬地整车参考 X−224…+103；\n水面整车 X−201…+103。陆用宽228，水面示例加S条宽248。\n\n前轮 Ø43×19，轴心 (−82, ±64.5, 21.5)。\n三点支承轴距148，驱动轮距129。面对前推进，\n左右轮速度差用于转向，后滚珠随动。\n\n两舷浮舱 X−100…+93、|Y|76…109、Z21.2…80.7。\n承托横杆 X−39、+40，4条绑带绕舱和承托扎紧。\n尾桨两档 Z37 / Z29，桨尖上缘49 / 41，择一试配。')
    note(a['d'],'打印和装车\n\n一体梯架1件 → 浮舱承托2件 → 换头桥1件。\n浮舱承托用 M3×16，共4处；每侧绑带建议≥250长。\n桥前脚 X−77 用M3×25，后脚 X−52 用M3×16。\n两脚均对准 Y±33.2；若联装2.8厚轮驱托盘，\n改M3×35 / ×25贯穿，螺母移到托盘下。\n\n硬地、短草、水面 STEP 均安装同一干舱和车端。\n原 A1 前罩、刷夹和输送件与本桥有几何冲突。\n预算型使用新梯架和新换头，带电器件需试装。')


def interfacepage(a):
    ax=a['a'];panel(ax,(-63,63),(31,63),'车体 Y','车体 Z');ax.set_title('从车头观察安装面 X−120')
    rect(ax,-53,37.2,53,56,blue,fc=light)
    for y in (-45,45):
        rect(ax,y-4,37.2,y+4,40,amber);ax.add_patch(Circle((y,48),1.7,ec=grey,fc='white'))
        ax.annotate('Ø3.4',xy=(y,48),xytext=(y+4,58),fontsize=9,arrowprops={'arrowstyle':'->'})
    ax.text(-15,48,'中心距 90',fontsize=12);ax.text(-15,37.7,'止肩 Z40',fontsize=10)
    ax=a['c'];panel(ax,(-128,-108),(34,57),'车体 X','车体 Z');ax.set_title('右耳示意剖面 Y+45　另一侧对称')
    rect(ax,-124,40,-120,55,amber,fc='#f9e7d4')
    rect(ax,-120,37.2,-116,56,blue,fc=light);rect(ax,-123.8,37.2,-120,40,blue,fc=light)
    rect(ax,-116,43.3,-111.95,53.7,blue,fc=light)
    rect(ax,-116,45.1,-113.31,53.7,blue,fc='white')
    rect(ax,-116,45.25,-113.6,50.75,grey,fc='#aeb9bd')
    ax.plot([-126,-111.5],[48,48],ls='-.',lw=1,c=grey)
    ax.add_patch(Circle((-114.66,51.38),.4,fc=amber));ax.text(-114,54,'Ø0.8捕获丝',fontsize=8)
    note(a['b'],'换头顺序\n\n① 断能，托住作业头；松开左右两枚 M3×12。\n② 从前方沿 −X 拉出，保持刷毛或浮唇离地。\n③ 新头坐上两片 Z40 托唇，再贴到 X−120。\n④ 从 −X 装入钢螺钉并交替拧紧；垫圈压住头耳。\n\n两枚钢 M3 螺母从上方放入六角袋；Ø0.8 不锈丝\n横穿 Ø1 导孔，折住两端。换头期间钢螺母留在\n车端；耳片与托唇结合传递下压力与俯仰反力。')
    note(a['d'],'后支点及选装\n\n基线轻量塑料滚珠按 Pololu #952 尺寸参考：\nØ12.7，球R6.35；孔距14.732，安装平面Z13.462。\nZ25 梯架下装配厚11.538双孔垫桥，建议M2×20。\n量实购耳厚后选择螺长，检查紧固后不碰球。\n\n改装Ø30×6固定滚轮前，连同原滚珠取下垫桥。\n新叉上平面直接贴 Z25，用两枚M2×12。轴Z15；\nM3贯穿夹 Ø4/Ø3.2×7.2管，滚轮在管上转动。\n弯道需实测拖转，不能仅凭轮径判定适地范围。')


if __name__=='__main__':
    with PdfPages(ROOT/'车端换头与底架安装图.pdf') as pdf:
        page(pdf,1,'整车支点与车架',planpage);page(pdf,2,'可换头和尾轮接口',interfacepage)
