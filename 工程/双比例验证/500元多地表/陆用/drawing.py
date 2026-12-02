"""Two-view drawing and native 1:1 DXF flat sheet templates."""
from pathlib import Path
import math
import ezdxf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Rectangle,Polygon,Arc
from matplotlib import font_manager
R=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
plt.rcParams['axes.unicode_minus']=False
teal='#0c7b76';navy='#233f54';brown='#af591a';grey='#82939c'
fig,(a,b)=plt.subplots(1,2,figsize=(14.5,7.7),gridspec_kw={'width_ratios':[1.05,.95]})
def label(ax,t,x,z,dx,dy):
    ax.annotate(t,(x,z),xytext=(x+dx,z+dy),fontsize=8.5,color=navy,ha='center',arrowprops={'arrowstyle':'-','color':grey,'linewidth':.8})
for ax in (a,b):
    ax.set_aspect('equal');ax.grid(lw=.3,color='#c9d4d6');ax.spines[['right','top']].set_visible(False)
a.set_xlim(-233,-114);a.set_ylim(-9,78)
a.add_patch(Rectangle((-124,40),4,23,fill=False,lw=2,ec=navy));a.add_patch(Rectangle((-165,44.5),41,17.5,fill=False,ec=navy))
for x in (-159,-140):
    for z in (49,53,57):a.add_patch(Circle((x,z),1.34,fc='none',ec=navy))
a.add_patch(Circle((-206,18),18,fill=False,lw=1.6,ls='--',ec=teal));a.add_patch(Circle((-206,18),7.2,fc='#c7e9e2',ec=teal))
for deg in (0,90,180,270):
    t=math.radians(deg);a.plot([-206+7*math.cos(t),-206+18*math.cos(t)],[18+7*math.sin(t),18+18*math.sin(t)],lw=2,color=teal)
a.add_patch(Polygon([(-204,.34),(-187.6,6.08),(-187.6,6.56),(-204,.82)],color=brown))
a.plot([-211.5,-204,-199.5],[2.85,.82,2.395],ls=':',color=brown,lw=2)
a.add_patch(Polygon([(-187,2.1),(-126,2.1),(-126,36),(-127.4,36),(-127.4,3.12),(-185.7,3.12),(-185.7,4.6),(-187,4.6)],color=teal,alpha=.65))
for q,style in ((8,'-'),(65,'--')):
    r=math.radians(q);a.plot([-182,-182+24*math.sin(r)],[29,29-24*math.cos(r)],style,color=navy,lw=2)
a.plot([-197.75,-191.2],[26.25,32.8],color=brown,lw=3)
a.plot([-230,-114],[0,0],color=grey)
a.annotate('',(-158,74),(-158,39),arrowprops={'arrowstyle':'->','color':teal,'linewidth':1.5})
label(a,'抽仓 +Z（复核 65 mm）',-158,64,18,5);label(a,'止回门 8° / 65°',-170,23,9,10)
label(a,'刷轴 (−206,18)',-206,18,-8,22);label(a,'11 齿返回梳',-194,30,0,15)
label(a,'薄铲 / 可换柔梳',-201,2,-16,-6);label(a,'销固定面 X=−120',-120,52,-5,17)
a.set_xlabel('车体纵向 X（mm），向右为尾部');a.set_ylabel('Z（mm）');a.set_title('侧视 · 硬地档，局部外侧支架省略')
b.set_xlim(-85,99);b.set_ylim(-231,-107)
# Horizontal axis is Y, vertical axis is X, so +X is toward the interface.
b.add_patch(Rectangle((-65,-124),130,4,fc=navy,alpha=.8))
b.add_patch(Rectangle((-46.6,-224),93.2,36,fill=False,lw=1.6,ls='--',ec=teal))
b.plot([-69.05,64],[-206,-206],color=navy,lw=1.5);b.add_patch(Rectangle((64,-212),24.5,12,fc='#d9e4ec',ec=navy))
b.add_patch(Rectangle((-52.5,-187),105,61,fc='#d6eee7',ec=teal));b.plot([-50,50],[-182,-182],color=navy,lw=2)
b.add_patch(Rectangle((-54,-204),108,16.4,ec=brown,fc='none'));b.plot([-53.5,53.5],[-191.1,-191.1],color=brown,lw=2)
for x in (-45,45):b.plot([x,x],[-126,-117],lw=3,color=brown)
b.annotate('2×Ø3.4，孔距 90\n孔轴沿 X，孔心 Z=48',(45,-120),xytext=(40,-113),ha='center',fontsize=8.5,color=brown)
label(b,'Ø36 刷尖扫幅',0,-223,-11,-5);label(b,'刷电机',78,-206,2,11)
b.set_xlabel('Y（mm）');b.set_ylabel('X（mm）');b.set_title('俯视 · 车头朝下')
fig.suptitle('陆用换头 L 系列｜双销快拆、可调进料与抽仓',x=.054,ha='left',fontsize=19,fontweight='bold',color=navy)
fig.text(.054,.068,'工作高差 0 / +4 / +8 mm；四枚 M2.5 横向紧固。装配、孔径、柔性片展平样板以毫米 STEP 与 DXF 为准。',fontsize=10,color=navy)
fig.subplots_adjust(left=.060,right=.985,top=.86,bottom=.15,wspace=.16)
fig.savefig(R/'陆头装配图.pdf');plt.close(fig)
def sheet(file,loops,holes=(),folds=()):
    d=ezdxf.new('R2010');d.units=4;m=d.modelspace()
    for name,color in [('CUT',7),('FORM',1)]:
        d.layers.new(name,dxfattribs={'color':color})
    for pts in loops:m.add_lwpolyline(pts,close=True,dxfattribs={'layer':'CUT'})
    for x,y,r in holes:m.add_circle((x,y),r,dxfattribs={'layer':'CUT'})
    for pair in folds:m.add_line(*pair,dxfattribs={'layer':'FORM'})
    d.saveas(R/'CAD'/(file+'.dxf'))
slope=math.sqrt(1+.35**2)
# Dimensions in true surface length of flat sheet. Part datum in template is the leading end, y=0 centreline.
sheet('L11_薄铲_true_mm',[[(0,-54),(16.4*slope,-54),(16.4*slope,54),(0,54)]],
      [(14*slope,y,1.08) for y in (-51,51)])
# Grass neutral line approximation. The tip turns upward; line in FORM layer is the fold station.
front=math.hypot(7.5,2.03); shoulder=front+4.4*slope;end=front+16.4*slope
cont=[(shoulder,-54)]
for i in range(13):
    y=-45+i*7.5;cont.extend([(shoulder,y-1.7),(0,y-1.7),(0,y+1.7),(shoulder,y+1.7)])
cont.extend([(shoulder,54),(end,54),(end,-54)])
sheet('L12_柔梳展平试样_mm',[cont],[(front+14*slope,y,1.08) for y in (-51,51)],
      [((front,-46.7),(front,46.7))])
sheet('L17_七片止回膜_mm', [[(0,j*16),(20.5,j*16),(20.5,j*16+13.6),(0,j*16+13.6)] for j in range(7)])
