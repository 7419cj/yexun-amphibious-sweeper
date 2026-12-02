"""Re-read both installed Blender scenes, produce an A3 vector assembly drawing set.
Requires Blender, Inkscape, PyMuPDF and Noto Sans CJK SC. Run with python make_sheets.py.
"""
import html
import json
import math
import struct
import subprocess
from collections import defaultdict
import tempfile
from pathlib import Path

import fitz

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
FIT = ROOT/'装配与对位'
BLACK, GREY, LINE, LIGHT = '#152e3b','#465c68','#a3b2b7','#e8edef'
TEAL, BLUE, GOLD, RED = '#0b7668','#1b648f','#a35710','#a34143'
TINT, ICE, SAND, PINK = '#dcefe9','#deedf5','#f7e8cf','#f6e5e4'


def number(v): return f'{v:g}'


class Page:
    def __init__(self,code,title,sub,page):
        self.content=['<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">']
        self.box(0,0,420,297,'white','none')
        self.box(9,9,402,279,'none',BLACK,.45)
        self.word(16,20,code,4.2,TEAL,True)
        self.word(61,21,title,6.8,BLACK,True)
        self.word(403,19,'叶巡  /  水陆清扫平台',3.8,BLACK,True,'end')
        self.line(9,27,411,27,BLACK,.5)
        self.word(16,34,sub,3.15,GREY)
        self.line(9,274,411,274,BLACK,.45)
        self.word(16,282,'A1  装配评审用图',3.75,TEAL,True)
        self.word(74,282,'坐标沿用 RevM    +X 向车尾    +Y 向左舷    +Z 向上',3.15,GREY)
        self.word(292,282,'单位 mm  /  A3 原幅打印',3.15,GREY)
        self.word(403,282,f'{page} / 5',3.5,BLACK,True,'end')
    def word(self,x,y,value,size=3.35,color=BLACK,bold=False,align='start'):
        self.content.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, Noto Sans CJK SC" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{align}">{html.escape(str(value))}</text>')
    def box(self,x,y,w,h,fill='none',stroke=LINE,lw=.26):
        self.content.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{lw}"/>')
    def line(self,x,y,xx,yy,c=BLACK,w=.32,dash=''):
        self.content.append(f'<path d="M{x},{y}L{xx},{yy}" fill="none" stroke="{c}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
    def poly(self,coords,fill='none',edge=BLACK,w=.32,closed=True,dash=''):
        pts=' '.join(f'{x:.3f},{y:.3f}' for x,y in coords)
        tag='polygon' if closed else 'polyline'
        self.content.append(f'<{tag} points="{pts}" stroke-linejoin="round" fill="{fill}" stroke="{edge}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
    def title(self,x,y,title,w):
        self.word(x,y,title,4.35,TEAL,True)
        self.line(x,y+2,x+w,y+2,LINE)
    def lines(self,x,y,lines):
        for k,line in enumerate(lines): self.word(x,y+6*k,line,3.25,GREY)
    def dim(self,view,p1,p2,offset,label=None):
        a,b=view(*p1),view(*p2)
        vertical=abs(a[0]-b[0])<1e-6
        dx,dy=(offset,0) if vertical else (0,offset)
        ends=[(x+dx,y+dy) for x,y in (a,b)]
        for (x,y),(u,v) in zip((a,b),ends):
            self.line(x,y,u+math.copysign(1,dx) if dx else u,v+math.copysign(1,dy) if dy else v,GREY,.2)
            self.line(u-1,v+1,u+1,v-1,GREY,.3)
        self.line(*ends[0],*ends[1],GREY,.25)
        x,y=(ends[0][0]+ends[1][0])/2,(ends[0][1]+ends[1][1])/2
        if label is None: label=number(math.dist(p1,p2))
        self.word(x+1.5 if vertical else x,y-.9,label,3.1,GREY,False,'start' if vertical else 'middle')
    def label(self,view,part,xy,text,color=BLACK):
        a,b=view(*part);x,y=xy
        self.line(a,b,x,y-1.5,color,.28)
        self.box(a-.55,b-.55,1.1,1.1,color,color,.1)
        self.word(x+(1 if x>a else -1),y-1,text,3.0,color,True,'start' if x>a else 'end')
    def table(self,x,y,widths,rows,gap=8):
        for i,row in enumerate(rows):
            start=x
            if i==0:self.box(x,y-4,sum(widths),gap,LIGHT,'none')
            for width,cell in zip(widths,row):
                self.word(start+2,y+1.4,cell,3.22,BLACK,i==0);start+=width
            self.line(x,y+gap-4,x+sum(widths),y+gap-4,LINE,.18)
            y+=gap
    def dump(self,path):path.write_text('\n'.join(self.content+['</svg>']))


def transform(x,y,ratio): return lambda u,v:(x+u/ratio,y-v/ratio)

def rect(page,view,x0,y0,x1,y1,fill='none',edge=BLACK,w=.38,dash=''):
    page.poly([view(x0,y0),view(x1,y0),view(x1,y1),view(x0,y1)],fill,edge,w,True,dash)

def center(page,view,x0,y0,x1,y1):page.line(*view(x0,y0),*view(x1,y1),GREY,.24,'4,1.2,0.7,1.2')

def plotted(page,data,view,axes,styles,skip=None):
    for cat,fill,edge,w in styles:
        for obj in data['objects']:
            if obj['category']==cat and (not skip or not skip(obj)):
                page.poly([view(*p) for p in obj[axes]],fill,edge,w)

def bound(data,prefix):
    return next(o['bounds'] for o in data['objects'] if o['name'].startswith(prefix))

def get_cur(data,prefix):return next(p for n,p in data['curves'] if n.startswith(prefix))


def full_layout(data):
    p=Page('F-A1-01','全尺寸总布置与车架横梁','整机 1∶1  /  隐去清扫机构及上盖。浅灰轮廓为各罩片正投影的外包络，绿色为改版横梁。',1)
    p.title(16,45,'底架俯视  XY     1∶14',193)
    f=transform(117,149,14)
    plotted(p,data,f,'XY',[('skin','none','#c9d0d2',.16),('frame',LIGHT,GREY,.30),('saddle',SAND,GOLD,.31)])
    for x in (-780,40,770):rect(p,f,x-29,-356.5,x+29,356.5,TINT,TEAL,.55)
    center(p,f,-1285,0,1130,0)
    p.dim(f,(-780,-356.5),(40,-356.5),13,'820')
    p.dim(f,(40,-356.5),(770,-356.5),13,'730')
    p.dim(f,(-390,-1267),(550,-1267),7,'940  /  M09 两排')
    p.label(f,(-780,290),(49,116),'F1',TEAL);p.label(f,(40,290),(126,118),'F2',TEAL);p.label(f,(770,290),(192,119),'F3',TEAL)
    p.word(17,259,'壳体前端在图左  ·  橙色为跨肩支座与气囊盒包络',3.3,GREY)
    p.title(219,45,'A5 横梁断面  XZ     1∶2',183)
    for x,depth,t,txt in ((245,45,4,'F1'),(307,64,3,'F2'),(370,40,4,'F3')):
        g=transform(x,99,2);rect(p,g,-29,0,29,depth,TINT,TEAL,.45);rect(p,g,-29+t,t,29-t,depth-t,'white',TEAL,.36)
        p.word(x,108,txt,3.65,TEAL,True,'middle')
    p.table(219,125,[19,32,54,29,45],[['测点','X 中心','宽 × 高 × 壁厚','顶面 Z','底面 Z'],['F1','−780','58 × 45 × 4','349','304'],['F2','40','58 × 64 × 3','349','285'],['F3','770','58 × 40 × 4','287','247']])
    p.title(219,172,'安装与复测',183)
    p.lines(219,183,['三梁横跨 Y = −356.5 至 +356.5，总长均为 713。','车架纵梁保留原端头搭接。量顶面高程后核横梁底面，','再与电池、输送带及浮体支撑的实际装配核对。','实件端部压溃、焊缝尺寸和刀具净空仍需在装夹中核准。'])
    p.word(219,237,'几何来源',3.4,TEAL,True);p.lines(219,245,['整机_A1候选.blend 的车架、外罩与 M09；','车架_A5_三根横梁候选.step。'])
    for x,top,depth in ((-780,349,45),(40,349,64),(770,287,40)):
        assert any(abs((o['bounds'][0][0]+o['bounds'][1][0])/2-x)<.02 and abs(o['bounds'][0][2]-(top-depth))<.02 for o in data['objects'] if o['name'].startswith('crossmember_'))
    return p


def full_detail():
    p=Page('F-A1-02','跨肩气囊支座与可抽侧筛','整机 1∶1  /  M09 的穿越面为外罩。独立浮舱的水密壁作为另一界面单独检漏。',2)
    p.title(16,45,'M09 左舷支座正投影  YZ     1∶4',173)
    f=transform(-154,291,4)
    for bounds in [(738,734,760,897),(702,897,1267,937),(1243,825,1267,897)]:rect(p,f,*bounds,TINT,TEAL)
    rect(p,f,1147,740,1267,825,SAND,GOLD)
    p.dim(f,(702,937),(1267,937),-6,'565');p.dim(f,(738,734),(738,897),-7,'163')
    p.label(f,(749,820),(42,102),'F4 立柱',TEAL);p.label(f,(1255,860),(148,88),'F5 外脚',TEAL)
    p.word(16,125,'断面尺寸（X 宽 × 厚或高 × 壁厚）',3.4,BLACK,True)
    p.lines(16,133,['立柱 70 × 22 × 4    横管 44 × 40 × 3    外脚 44 × 24 × 2','立柱中心 |Y| = 749，Z = 734 … 897；横管顶面 Z = 937。','安装在 X = −390 和 +550，左右镜像，共四组。'])
    p.title(16,165,'F4 立柱穿壳避让  XY     1∶1',173)
    g=transform(70,199,1)
    rect(p,g,-36,-12,36,12,SAND,GOLD);rect(p,g,-35,-11,35,11,TINT,TEAL);rect(p,g,-31,-7,31,7,'white',TEAL)
    p.dim(g,(-36,-12),(36,-12),6,'72');p.dim(g,(36,-12),(36,12),6,'24')
    p.lines(16,231,['切削包络截面 72 × 24，单侧放量 1。曲面开口轮廓以罩片 STL 为准。','整机替换 F01-212、242、412-2、442-2，共 4 口。','装入后支腿与改口罩片的表面网格相交为零；密封边、护口和擦碰待验。'])
    p.title(200,45,'M06 侧筛（+Y 侧）正视  XZ     1∶3',201)
    q=transform(202-487.5/3,198+393/3,3)
    rect(p,q,487.5,393,869.5,765,ICE,BLUE,.45)
    for x in (534,621,708,795,842):
        for j in (-2,-1,0,1,2):rect(p,q,x+9*j-2.5,405,x+9*j+2.5,753,'white',BLUE,.20)
    for z in (521,637):rect(p,q,496,z-5,863,z+5,TINT,TEAL,.30)
    p.dim(q,(487.5,765),(869.5,765),-7,'382');p.dim(q,(869.5,393),(869.5,765),6,'372')
    p.label(q,(708,637),(360,115),'F6 横条',TEAL)
    p.lines(199,214,['板厚 3；5 组各 5 槽。每槽 5 × 348，同组中心距 9。','五组中心 X = 534、621、708、795、842；槽自 Z405 至 753。','横条中心 Z = 521、637；每条由 4 个固定止块承托，检查接触。','沿 +Z 抽出 460，对 8 类临近件做 93 个离散位置的表面核对。','湿叶堵塞后的水头、导向件偏摆和操作者手部空间需在湿态试验观察。'])
    return p


def draw_drive_section(page, view):
    # Intersect exported triangular surfaces using a 0.01 mm offset from the centre
    # plane to avoid vertices coinciding with the cut. Use both inner and outer loops.
    pieces = [('front-cap',LIGHT,GREY),('bush-in',TINT,TEAL),('bush-out',TINT,TEAL),
              ('spindle',ICE,BLUE),('wheel-hub',SAND,GOLD),('motor-D','#e2c0b0',RED),
              ('hub-washer',LIGHT,GREY),('hub-M2',LIGHT,GREY)]
    page.content.append('<defs><clipPath id="shaft-cut"><rect x="228" y="186" width="109" height="60"/></clipPath></defs><g clip-path="url(#shaft-cut)">')
    for part,fill,edge in pieces:
        mesh = (ROOT/'作业机构/CAD/M03'/(part+'.stl')).read_bytes()
        count = struct.unpack_from('<I',mesh,80)[0]
        assert len(mesh)==84+50*count
        paths=defaultdict(set)
        for triangle in struct.iter_unpack('<12fH',mesh[84:]):
            points = [triangle[i:i+3] for i in [3,6,9]]
            hits=[]
            for a,b in zip(points,points[1:]+points[:1]):
                if (a[0] < .01) == (b[0] < .01):continue
                f=(.01-a[0])/(b[0]-a[0]); hits.append(tuple(round(a[k]+f*(b[k]-a[k]),5) for k in (1,2)))
            if len(hits)==2 and hits[0]!=hits[1]:
                a,b=hits; paths[a].add(b); paths[b].add(a)
        commands=[]
        while paths:
            first=next(iter(paths));current=first;loop=[]
            while True:
                loop.append(current); peer=next(iter(paths[current]))
                paths[current].remove(peer);paths[peer].remove(current)
                for key in [peer,current]:
                    if not paths[key]:del paths[key]
                current=peer
                if current==first:break
            commands.append('M'+'L'.join(f'{x:.3f},{z:.3f}' for x,z in (view(y,z-15.5) for y,z in loop))+'Z')
        assert commands,part
        page.content.append(f'<path d="{" ".join(commands)}" fill="{fill}" stroke="{edge}" fill-rule="evenodd" stroke-width=".25"/>')
    page.content.append('</g>')


def model_drive(data):
    p=Page('M-A1-01','模型机电池托盘与四轮驱动','模型机 1∶10  /  图中的坐标及尺寸为模型实长。外壳和相邻总成按单件投影包络示位。',3)
    p.title(16,45,'托盘与轮驱俯视  XY     1∶1.25',207)
    f=transform(126,150,1.25)
    plotted(p,data,f,'XY',[('skin','none','#ccd4d4',.21),('frame','none','#b4c0c4',.23),('float','none','#84a9ae',.24)],None)
    for x in (-28.2,66.4):
        for k in (-1,1):
            rect(p,f,x-8,k*4,x+8,k*43.7,TINT,TEAL,.45)
            rect(p,f,x-5,k*10,x+5,k*42,ICE,BLUE,.34)
    rect(p,f,-44,-22.5,6,22.5,'none',RED,.34,'2,1')
    rect(p,f,-19,-22.5,31,22.5,SAND,GOLD,.48)
    rect(p,f,-15.5,-17,28.5,17,'none',GOLD,.3)
    p.dim(f,(-44,-22.5),(-19,-22.5),10,'+25');p.dim(f,(-28.2,-43.7),(66.4,-43.7),11,'94.6  轴距')
    p.label(f,(-19,20),(135,112),'M1 托盘前缘',GOLD)
    p.label(f,(-28.2,35),(78,104),'M2 前驱壳',TEAL)
    p.word(16,259,'红虚线为原托盘；橙色为后移件；蓝色为电机本体，绿色为干盒。',3.25,GREY)
    p.title(228,45,'前左干盒及原轮毂接口  YZ     2∶1',174)
    g=transform(244,112,0.5)
    rect(p,g,4,6.5,43.7,24.5,TINT,TEAL);rect(p,g,4,7.7,43.7,23.3,'white',TEAL)
    for y in (4,42.5):rect(p,g,y,7.7,y+1.2,23.3,LIGHT,GREY)
    rect(p,g,10,9.5,42,21.5,ICE,BLUE);rect(p,g,42,14,52,17,SAND,GOLD)
    rect(p,g,49.4,9.9,59.6,21.1,'none',GREY,.3,'2,1');center(p,g,0,15.5,62,15.5)
    p.dim(g,(4,6.5),(43.7,6.5),7,'39.7 壳长');p.label(g,(50.5,15.5),(369,99),'M3 旧配合',GOLD)
    p.table(228,126,[52,118],[['测点 / 接口','模型实长或位置'],['M1 托盘','X −19 … 31；Y ±22.5；Z 12 … 28'],['M2 前驱壳','X −36.2 … −20.2；距托盘前缘 1.2'],['轮驱壳 / 本体','壳截面 16 × 18、壁 1.2；本体 10 × 12 × 32'],['M3 轴线','Z 15.5；轴 Ø3，外伸 9 … 10'],['原轮毂入口','|Y| 49.4；原方案名义啮合 1.6 … 2.6']])
    p.title(228,183,'M3 改版轮轴与独立衬套局部剖面  YZ     5∶1',174)
    h=transform(233-42*5,215,1/5)  # Local vertical origin at the shaft centre.
    draw_drive_section(p,h)
    center(p,h,41,0,62.2,0)
    p.lines(340,196,['D 轴 Ø3，咬合 7.05 … 8.05。','双衬套内孔 Ø5.06，外径 Ø7。','承载段 |Y| 44.55 … 46.30、','46.80 … 48.70。','内外止推间隙 0.09 / 0.18。','输出端通孔 Ø3.70，轴封待配。'])
    p.lines(228,253,['内挡肩 Ø6.6，外止推颈 Ø6.5。双向游隙合计 0.27；检查同轴度、拉脱力和堵转扭矩。','含线尾与输出轴的干盒须做漏水与温升试验。几何来源为作业机构 CAD/M03。'])
    assert abs(bound(data,'托盘底板')[0][0]+19)<.02
    return p


def model_float(data,metrics):
    p=Page('M-A1-02','三格浮舱、闭孔泡材与侧筛接口','模型机 1∶10  /  两舷镜像，纵剖取左舷 Y = +92.5；截面尺寸均为打印件名义值。',4)
    p.title(16,45,'左舷浮舱纵剖  XZ     1.5∶1',290)
    f=transform(171,204,1/1.5)
    rect(p,f,-100,21.2,93,80.7,ICE,BLUE,.42)
    rect(p,f,-99,22.2,92,79.7,'white',BLUE,.20)
    for i,(x1,x2) in enumerate(zip((-100,-39,31),(-39,31,93))):
        rect(p,f,x1+1,22.4,x2-1,78.2,SAND,GOLD,.27)
        p.word(*f((x1+x2)/2,49),f'泡材 {i+1}   L{number(x2-x1-2)}',3.4,GOLD,True,'middle')
    for x in (-39,31):rect(p,f,x-.4,22.2,x+.4,79.7,TINT,TEAL,.35)
    for a,b in ((-100,-39),(-39,31),(31,93)):p.dim(f,(a,21.2),(b,21.2),7)
    p.dim(f,(-100,80.7),(93,80.7),-10,'193');p.dim(f,(-100,21.2),(-100,80.7),-6,'59.5')
    p.title(319,45,'舱内横剖  YZ     1.5∶1',83)
    g=transform(341-76*1.5,204,1/1.5)
    rect(p,g,76,21.2,109,80.7,ICE,BLUE,.43);rect(p,g,77,22.2,108,79.7,'white',BLUE,.22)
    rect(p,g,77.2,22.4,106.7,78.2,SAND,GOLD,.28);p.dim(g,(76,21.2),(109,21.2),7,'33')
    p.label(g,(108.5,80.2),(393,72),'M4 盖缝',BLUE)
    p.title(16,196,'M4 胶封和配合',188)
    p.lines(16,206,['壁、底、盖均厚 1.0；单舷 2 片隔板厚 0.8，高 57.5、宽 31。','隔板中心 X = −39、31。隔板四边及盖周边需连续胶封。','独立浮舱整舷可换。检修开盖后需重封并复做三格独立检漏。','泡材横截面 29.5 × 55.8；至底 0.2、至盖 1.5、至隔板最小 0.6。',f'六块泡材总体积 {metrics["六块泡材合计_mL"]:.1f} mL；吸水后的质量、粘接强度待测。'])
    p.title(218,196,'模型外罩和 M06 可抽侧筛',184)
    p.lines(218,206,['模型两侧共 6 片外罩按浮舱外包络单侧避空 0.60。','M09 两片中罩的 4 个穿柱口单侧放量 0.35。','承力贴片胶层 0.25；推进盒至浮舱面净距 0.50。','侧筛 38.2 × 37.2 × 0.30；5 组各 3 槽，每槽 0.8 × 34.8，距 1.35。','承托横条中心 Z52.1 / 63.7；抽出行程 46，导轨公差及湿叶工况待测。'])
    assert metrics['壳_盖_隔板_泡材数量']==[2,2,4,6]
    return p


def routing(datasets,fitinfo):
    p=Page('FM-A1-03','线束、水平换仓轨与浮动充电接口','整机 1∶1 与模型机 1∶10  /  左图叠绘独立路径在车体中的投影；轨线和线束分色显示。',5)
    p.title(16,45,'模型固定干线与车端承托轨  XY     1∶1',197)
    f=transform(84,131,1)
    rect(p,f,-19,-22.5,31,22.5,'none',GOLD,.35)
    rect(p,f,-22,37,19,66,'none',GREY,.3)
    for y0,y1 in ((24.8,28.6),(-28.6,-24.8)):
        rect(p,f,26.15,y0,95.85,y1,TINT,TEAL,.36)
    colors={'battery_loom':RED,'power_trunk':GOLD,'control_trunk':BLUE,'charge_rx':'#804483'}
    for prefix,c in colors.items():
        pts=get_cur(datasets[1],prefix);p.poly([f(*v[:2]) for v in pts],'none',c,.75,False)
    center(p,f,-42,0,118,0)
    p.label(f,(82,26.7),(183,94),'M5 托轨',TEAL)
    p.word(65,67,'控制盒',2.9,GREY)
    p.word(68,137,'托盘',2.9,GOLD)
    p.word(16,201,'红色 J01 电池跳线  /  橙色动力干线  /  蓝色控制干线  /  紫色充电接收线',3.0,GREY)
    p.title(16,215,'模型 J01 跳线端点与弯曲',197)
    steps=get_cur(datasets[1],'battery_loom')
    assert max(abs(a-b) for a,b in zip(steps[0],(-10,16,25.5)))<.02
    assert max(abs(a-b) for a,b in zip(steps[-1],(-14.6,47,61.5)))<.02
    p.lines(16,225,['电池端 (−10, 16, 25.5)  →  控制盒端 (−14.6, 47, 61.5)。',f'中心线长 {fitinfo["模型电池线束"]["中心线长_mm"]:g}，设计弯半径 2.5；路径以半径 1.0 做静止网面抽样。','端子压接、包体引出和插拔余量需拿实物线材及接插件复测。','换仓时沿车尾 +X 水平移出料箱；台面过渡和牵引行程另见原总装。'])
    p.title(221,45,'总装测点 / 车体坐标',181)
    p.table(221,57,[67,56,56],[['接口','全尺寸机','模型机'],['M5 车端托轨 X 范围','261.5 … 958.5','26.15 … 95.85'],['车端托轨 |Y| 范围','248 … 286','24.8 … 28.6'],['车端托轨顶面 Z','304','30.4'],['岸站双导向基准 |Y|','1540','154'],['动力固定干线起点 X/Y','−146 / 470','−14.6 / 47'],['动力固定干线起点 Z','655','65.5'],['控制干线起点 X/Y','−270 / −554','−27 / −55.4'],['控制干线起点 Z','660','66'],['车 / 岸端面名义距离','19.5','3.0'],['既有外包络 / 双轴目标','±2 / 各 ±1.5°','±0.5 / 各 ±1.5°'],['该外包络端角隙','10.98 … 28.02','1.77 … 4.23']],gap=8)
    p.title(221,169,'托轨与岸站接口对准',181)
    p.lines(221,180,['现场分别测左右两条托轨的顶面高程、直线度与平行度，','与岸站托辊过渡高差、箱体偏航和拉销定位一并记录。','站口导向线是靠站基准，与实际双托轨的轨距分别测量。','上表角隙按早期姿态外包络计算；实物止叉边界见 M10-J01 工装图。','耦合、温升、异物检测、密封接头和通电联锁仍需端到端验证。'])
    p.word(221,236,'实物复测时保留装配坐标系及测量方向。',3.3,TEAL,True)
    return p


def main():
    with tempfile.TemporaryDirectory() as cache:
        tmp=Path(cache); datasets=[]
        for name in ('整机','模型'):
            dest = tmp/(name+'.json')
            subprocess.run(['blender','-t','1','-b',str(FIT/'装配'/(name+'_A1候选.blend')),'-P',str(BASE/'read_scene.py'),'--',str(dest)],check=True,stdout=subprocess.DEVNULL)
            datasets.append(json.loads(dest.read_text()))
        metrics=json.loads((ROOT/'浮稳/模型浮舱装配几何复核.json').read_text())
        fitinfo=json.loads((FIT/'模型装配适配.json').read_text())
        pages=[full_layout(datasets[0]),full_detail(),model_drive(datasets[1]),model_float(datasets[1],metrics),routing(datasets,fitinfo)]
        compiled=fitz.open()
        for i,p in enumerate(pages):
            svg=tmp/f'page{i}.svg'; pdf=svg.with_suffix('.pdf')
            p.dump(svg)
            subprocess.run(['inkscape',str(svg),'--export-type=pdf',f'--export-filename={pdf}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            with fitz.open(pdf) as one:compiled.insert_pdf(one)
        destination=ROOT/'汇总/A1_双比例改版装配图.pdf'
        compiled.set_metadata({'title':'叶巡 A1 双比例改版装配图','author':'叶巡项目 / 装配核对','subject':'A1 试制评审 · 5 张 A3 图纸'})
        compiled.save(destination,garbage=4,deflate=True);compiled.close()
        with fitz.open(destination) as out:
            assert len(out)==5 and all(len(page.get_text())>200 for page in out)
        print(destination)


if __name__=='__main__':main()
