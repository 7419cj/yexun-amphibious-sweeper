"""As-installed optical-axis and generic PCB clamp drawing."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle,Rectangle
R=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'pdf.fonttype':42})
fig,(a,b)=plt.subplots(1,2,figsize=(12.2,6.6),gridspec_kw={'width_ratios':[1.8,1]})
ink='#263f4e';teal='#147872';tan='#a8541c'
a.add_patch(Rectangle((-50,-42),129,84,ec=ink,fc='#f0f2ef'))
for y in (-38.8,38.8):
    a.plot([-46,-82,-132.3],[y,40.5*(1 if y>0 else -1),0],lw=2.7,color=teal)
    a.plot([-46,-82],[y,0],lw=2,color=teal)
    for x in (-46,14.5,75):a.add_patch(Circle((x,y),1.7,ec=ink,fc='white'))
a.plot([-82,-82],[-40.5,40.5],lw=2.4,color=teal)
a.plot([75,75],[-38.8,38.8],lw=3,color=teal)
a.add_patch(Rectangle((62.2,-12.7),15.6,25.4,ec=teal,fc='#d7ede4'))
for x,y,dx,dy in [(-137,0,-20,0),(-82,45,0,20),(-82,-45,0,-20)]:
    a.plot(x,y,'o',color=tan,ms=4)
    a.annotate('',xy=(x+dx,y+dy),xytext=(x,y),arrowprops=dict(arrowstyle='->',color=tan,lw=2))
a.plot(-82,0,'+',color=ink,ms=10);a.text(-76,1.8,'陆上轴心',fontsize=8)
a.text(-40,8,'干舱上盖',fontsize=11,color=ink);a.text(69.5,-19,'罗盘',fontsize=8,ha='center')
a.set(xlabel='X（mm），向右为车尾',ylabel='Y（mm）',xlim=(-161,90),ylim=(-73,73),title='顶视 · 车体坐标，三条光轴均在 Z118')
a.set_aspect('equal');a.grid(lw=.3,alpha=.55)
b.add_patch(Rectangle((-5.6,106.6),2.2,19.6,fc=teal));b.add_patch(Rectangle((-5.6,106.4),6.6,1.6,fc=teal))
b.add_patch(Rectangle((-5.6,126.2),9.4,1.8,fc=teal));b.add_patch(Rectangle((-2.9,108),1.6,18,fc='#a5b9b3'))
b.add_patch(Rectangle((-1.3,116.4),1.3,3.2,fc=ink));b.add_patch(Rectangle((-3.4,108),.5,17.5,fc='#e7b280'))
b.plot([-5.9,0],[111,111],lw=2,color='#7d5b40')
for sign in (-1,1): b.plot([.05,18],[118+sign*1.25,118+sign*(1.25+18*.26795)],c=tan,lw=.9,ls='--')
b.annotate('',xy=(17,118),xytext=(0,118),arrowprops=dict(arrowstyle='->',color=tan,lw=1.6))
b.text(4,119,'光窗中心',fontsize=8);b.text(-.4,109.4,'扎带压板区',fontsize=8)
b.text(.2,125,'开口遮檐',fontsize=8)
b.set(xlim=(-8.5,18),ylim=(104.5,130),aspect='equal',xlabel='相对光窗的外向距离（mm）',ylabel='Z（mm）',title='单座中剖 · 三座同规格')
b.grid(lw=.3,alpha=.55)
for ax in (a,b):ax.spines[['right','top']].set_visible(False)
fig.suptitle('三向 VL53L0X 共桥与后置罗盘承座',color=ink,fontsize=18,y=.96)
fig.text(.06,.11,'前、后各用原盖 2 × Ø3.4 孔，孔距 77.6 mm。承座垫厚 3.0 mm，紧固前复测原盖螺母的有效啮合。',fontsize=10,color=ink)
fig.text(.06,.068,'样板 15 × 18 × 1.6 mm；扎带只压芯片下方。上盖开口不封水，新增光学保护窗须单独做串扰、溅水和日照试验。',fontsize=10,color=ink)
fig.subplots_adjust(bottom=.22,top=.83,wspace=.23,left=.07,right=.97)
fig.savefig(R/'感知支架安装与光路图.pdf')
