"""Generate the two A3 course presentation sheets from the released M.2 product views."""
from pathlib import Path
from base64 import b64encode
from tempfile import TemporaryDirectory
import subprocess
import json
import math
from lxml import etree as E
import fitz

HERE = Path(__file__).resolve().parent
MODEL = HERE.parent
W, H = 1200, 1697
NS = 'http://www.w3.org/2000/svg'
XL = 'http://www.w3.org/1999/xlink'
PAPER, INK, MID = '#f8f4eb', '#172b28', '#425954'
LINE, COPPER, LIGHT = '#c7c6b8', '#995031', '#ebaa77'
WHITE = '#fff9e9'

def node(parent, kind, **attrs):
    return E.SubElement(parent, '{%s}%s' % (NS, kind), {k.replace('_', '-'):str(v) for k,v in attrs.items()})

def rect(x,y,w,h,fill):
    node(svg,'rect', x=x,y=y,width=w,height=h,fill=fill)

def rule(x,y,X,Y,color=LINE,width=1.5):
    node(svg,'path',d=f'M{x} {y} L{X} {Y}', fill='none',stroke=color,stroke_width=width)

def txt(x,y,content,size=22,color=INK,bold=400,end=False,font='Noto Sans CJK SC'):
    t=node(svg,'text',x=x,y=y,fill=color,font_family=font,font_size=size,font_weight=bold,
           text_anchor='end' if end else 'start')
    t.text=content

def latin(x,y,content,size=17,color=MID,end=False):
    txt(x,y,content,size,color,600,end,'DejaVu Sans')

def photo(name,x,y,w,h,fit='xMidYMid slice'):
    local = {'intake':'进料机构.jpg', 'safety':'安全控制板.png', 'coil':'岸站发射线圈.png',
             'basket':'集叶箱剖视.png', 'underside':'集叶箱底筛.png'}
    source = HERE/local[name] if name in local else MODEL/'渲染'/(name+'.jpg')
    data=b64encode(source.read_bytes()).decode('ascii')
    image=node(svg,'image',x=x,y=y,width=w,height=h,preserveAspectRatio=fit)
    image.set('{%s}href'%XL,('data:image/png;base64,' if source.suffix=='.png' else 'data:image/jpeg;base64,')+data)

def vector(file,x,y,w,h):
    el=E.parse(str(MODEL/'图解'/file)).getroot()
    for k,v in dict(x=x,y=y,width=w,height=h).items(): el.set(k,str(v))
    svg.append(el)

def sheet():
    return E.Element('{%s}svg'%NS,nsmap={None:NS,'xlink':XL},width='297mm',height='420mm',viewBox=f'0 0 {W} {H}')

def footer(number, note):
    rule(44,1637,1156,1637)
    txt(44,1671,'创新方法论  /  创新设计思维实践',17,MID,500)
    txt(573,1671,note,17,MID)
    latin(1156,1671,number+' / 02',17,INK,True)

def save(name):
    f=HERE/(name+'.svg')
    E.ElementTree(svg).write(str(f),encoding='UTF-8',xml_declaration=True)
    return f

def panel_leader(ax,ay,ex,ey,color):
    node(svg,'path',d=f'M{ax:.1f} {ay:.1f} L{(ex+ax)/2:.1f} {ey:.1f} H{ex}',fill='none',stroke=color,stroke_width=1.8)
    node(svg,'circle',cx=ax,cy=ay,r=3.8,fill=color,stroke=PAPER,stroke_width=1)

def cover():
    global svg
    svg=sheet()
    rect(0,0,W,H,PAPER)
    rect(0,0,W,200,INK)
    latin(43,43,'YEXUN   /   AMPHIBIOUS LEAF SWEEPER',18,'#c6d9cd')
    txt(1154,43,'校园湖岸公共清洁设备',19,'#d8ded1',500,True)
    rule(44,59,1156,59,'#54716a')
    txt(38,170,'叶巡',111,WHITE,800)
    rule(307,89,307,167,LIGHT,3)
    txt(337,124,'水陆两栖落叶清扫机',48,WHITE,750)
    txt(341,164,'两种进料方式共用一个集叶箱，回站后自动卸叶。',22,'#d3dfd5')
    defs=node(svg,'defs')
    for key,shape in [('pave','M0 200H680L594 658H0Z'),('lake','M680 200H1200V658H594Z')]:
        node(node(defs,'clipPath',id=key),'path',d=shape)
    photo('lakeside',0,200,686,458)
    svg[-1].set('clip-path','url(#pave)')
    photo('water',573,200,627,458)
    svg[-1].set('clip-path','url(#lake)')
    node(svg,'path',d='M673 200H684L598 658H587Z',fill='#ddb88c')
    rect(0,655,1200,60,INK)
    rect(43,677,28,5,LIGHT)
    txt(88,694,'步道清扫',25,WHITE,680)
    txt(221,693,'前置滚刷提升整叶，侧吸口补拾碎叶',19,'#d7e2d6')
    rect(632,677,28,5,'#7bc2b5')
    txt(677,694,'水面打捞',25,WHITE,680)
    txt(812,693,'车尾迎叶，双推进器调整航向',19,'#d7e2d6')

    txt(44,775,'从三个清扫难题出发',34,INK,750)
    txt(44,818,'岸线落叶横跨步道与水面。两种作业共用一个集叶箱，',20,MID)
    txt(44,848,'让清扫、打捞和回站卸叶接成一条路线。',20,MID)
    rows=[
        (909,'路缘碎叶漏扫，湿叶容易堵住入口','功能组合与反馈调节',
         ['滚刷把整叶送上输送带，侧吸口收集路缘碎叶。','若电流升高且刷速下降，先停刷，再抬高导流板。','入口从 18 mm 扩至 42 mm 后，滚刷低速试转。']),
        (1095,'捞起浮叶时，湖水也会进入箱内','仿生类比',
         ['借鉴鱼鳃分流的原理，让叶片和水各有去路。','两个浮子支撑入口堰板，随水面升降。浮叶随水','越过堰板，较大的叶片留在箱中，水经筛缝排出。']),
        (1281,'湿叶装满一箱，人工搬卸费力','功能转移',
         ['把抽箱和翻箱动作转移到固定岸站。驻车锁紧后，','托架把集叶箱拉出车尾，再翻转倒入接收斗。','空箱推回并锁好后，系统才检查充电条件。'])
    ]
    for y,problem,method,steps in rows:
        rule(44,y-31,607,y-31)
        txt(45,y,problem,24,INK,680)
        txt(45,y+31,method,19,COPPER,650)
        for j,line in enumerate(steps):
            txt(45,y+67+29*j,line,19,MID)

    # One large section and an independent underside view expose both drainage surfaces.
    rect(641,747,515,666,'#e2eae4')
    txt(666,791,'集叶箱局部剖视',29,INK,750)
    txt(666,823,'浮叶从尾部入口进入，水从两处排出。',19,MID)
    x,y,w,h=679,844,442,442*850/1024
    photo('basket',x,y,w,h,'xMidYMid meet')
    pts=json.loads((HERE/'集叶箱标注.json').read_text())
    def leader(key,tag,tx,ty,right,box):
        bx,by,bw,bh=box
        ax,ay=bx+bw*pts[key][0],by+bh*pts[key][1]
        size=18;end=tx-4 if right else tx+len(tag)*size+4
        panel_leader(ax,ay,end,ty-6,'#874e32')
        rect(tx-4,ty-20,len(tag)*size+9,26,PAPER)
        txt(tx,ty,tag,size,INK,600)
    leader('浮子','入口浮子',659,1013,False,(x,y,w,h))
    leader('侧筛','侧壁筛缝',1069,1106,True,(x,y,w,h))
    rule(665,1214,1130,1214,'#b1c7ba')
    x,y,w,h=656,1227,208,208*850/1024
    photo('underside',x,y,w,h,'xMidYMid meet')
    leader('底筛仰视','底筛',806,1374,True,(x,y,w,h))
    latin(884,1277,'5 mm',39,'#22564b')
    txt(884,1313,'侧筛与底筛的设计缝宽',18,INK,650)
    txt(884,1347,'湿叶贴住筛面时，实际排水量',17,MID)
    txt(884,1374,'还需通过水槽试验测定。',17,MID)

    rule(44,1438,1155,1438)
    vector('外罩形态线稿.svg',38,1441,273,176)
    txt(333,1485,'整机尺寸与材料',29,INK,750)
    txt(333,1520,'长 × 宽 × 高    2 226 × 2 286 × 1 351 mm',21,INK,550)
    for i,(col,title,finish) in enumerate([('#e6dbca','暖瓷白铝合金外罩','5754-H22 铝板，粉末涂层'),('#363b3c','石墨灰防擦条','EPDM 橡胶，沿两侧布置'),('#bd683d','铜橙检修盖嵌条','颜色标出检修盖的边缘')]):
        xx=333+i*280
        rect(xx,1542,249,10,col)
        txt(xx,1584,title,20,INK,650)
        txt(xx,1611,finish,17,MID)
    footer('01','个人方案  /  岸线湿叶的连续收运')
    txt(339,1671,'设计者',17,MID)
    rule(404,1671,546,1671)
    return save('01_产品与创新')

def engineering():
    global svg
    svg=sheet()
    rect(0,0,W,H,PAPER)
    rect(0,0,W,169,INK)
    latin(46,44,'YEXUN   /   PRODUCT ARCHITECTURE',17,'#c4d6c9')
    txt(45,128,'清扫机构、车载控制与充电岸站',53,WHITE,750)
    txt(1156,47,'结构与使用方式',18,LIGHT,500,True)
    layout_start=len(svg)
    photo('exploded',44,204,704,605.29)
    # Normalized component positions projected from the original M.2 explosion camera.
    anchors=[('顶部测距组件',.55985,.07598,521,232),('中央检修盖',.43945,.33673,65,360),
             ('集叶箱',.74829,.45866,599,435),('内置浮舱',.7514,.78509,589,739),
             ('滚刷轴',.38264,.72671,72,693)]
    for name,u,v,x,y in anchors:
        ax,ay=44+704*u,204+605.29*v
        tip=x-3 if x>ax else x+len(name)*19+9
        node(svg,'path',d=f'M{ax:.1f} {ay:.1f} L{(tip+ax)/2:.1f} {y-8} H{tip}',fill='none',stroke='#78543c',stroke_width=2)
        node(svg,'circle',cx=ax,cy=ay,r=4,fill=COPPER)
        rect(x-2,y-23,len(name)*19+8,30,PAPER)
        txt(x+1,y,name,19,INK,650)
    group=node(svg,'g',transform='translate(8 4) scale(.91)')
    for element in list(svg)[layout_start:-1]:
        group.append(element)
    # Inset resolves the small intake drum in the exploded assembly.
    rect(55,650,170,87,PAPER)
    photo('intake',58,653,164,75)
    rect(58,708,164,23,INK)
    txt(64,725,'滚刷与挡板输送带',15,WHITE,600)
    txt(48,771,'整机爆炸图',19,MID,650)
    txt(192,771,'车架采用 6082-T6 铝合金，麦克纳姆轮外径 310 mm。',17,MID)
    rule(713,190,713,770)
    txt(741,227,'车身周围如何测距',29,INK,750)
    vector('感知俯视图.svg',745,248,405,221)
    txt(742,490,'名义视场示意 · 扇区长度不代表探测距离',17,MID)
    rule(743,508,1154,508)
    for y,heading,lines in [
        (550,'步道导航',['前视双目相机估算障碍物距离，侧面超声波探头','补充近处信息。四个麦克纳姆轮可驱动车身横移。']),
        (667,'水面避障',['左右推进器以不同转速转向。反光会干扰双目测距；','近处障碍无法确认时，停止集叶并逐步撤去推力。'])]:
        txt(742,y,heading,23,COPPER,680)
        for j,line in enumerate(lines):
            txt(742,y+33+j*26,line,17.5,MID)
    txt(742,769,'前下方存在局部盲区，实际范围待标定。',17,MID)
    rule(44,792,1156,792)
    txt(45,838,'中控、电源与无线充电',32,INK,750)
    modules=[
        ('safety','车载中控','独立安全控制板 · 安装示意',
         [('测距探头','车载主机','驱动器'),
          '主机规划路线，经 CAN 总线请求速度。',
          '独立安全控制器监测急停和舱内进水。',
          '主机通信中断时，安全控制器可禁止驱动。']),
        ('pdu','电池与配电','动力配电盒 · 内部装配',
         [('电池组','配电盒','用电支路'),
          '电池组为 48.1 V、60 Ah。上电时先',
          '经电阻预充，再闭合主接触器。熔断器保护',
          '各支路，变换器降压给控制和感知设备供电。']),
        ('coil','岸站无线充电','发射线圈与背部隔磁片',
         [('发射线圈','车载接收器','电池组'),
          '车尾接收线圈对准岸站线圈，靠磁场受电。',
          '电池管理系统确认允许充电后才接通回路。',
          '模型两端面相距 19.50 mm，功率待实测。'])
    ]
    for i,(im,title,caption,lines) in enumerate(modules):
        x=45+i*378
        if i:rule(x-13,864,x-13,1211)
        txt(x,881,title,25,INK,680)
        rect(x,898,350,129,('#e2eae4','#ebe8df','#eee2d7')[i])
        photo(im,x,898,350,129,'xMidYMid meet')
        txt(x,1050,caption,16,MID)
        # Signal, operating power, and inductive power are distinct chains.
        accent=('#286257','#59645e','#96562f')[i]
        for k,label in enumerate(lines[0]):
            xx=x+k*120
            rect(xx,1064,101,37,('#e2eae4','#ebe8df','#eee2d7')[i])
            txt(xx+50.5,1089,label,17,accent,620)
            svg[-1].set('text-anchor','middle')
            if k<2:
                node(svg,'path',d=f'M{xx+102} 1083h15m-5 -4l5 4-5 4',fill='none',stroke=accent,stroke_width=1.8)
        for j,line in enumerate(lines[1:]):txt(x,1124+j*28,line,17,MID)
    rect(0,1222,W,379,INK)
    txt(45,1274,'回站卸叶',34,WHITE,750)
    txt(1153,1272,'驻车对准导轨  →  抽箱  →  翻箱卸叶',22,'#e6d1b9',500,True)
    track=json.loads((HERE/'岸站投影轨迹.json').read_text())
    for i,(im,title,lines) in enumerate([
        ('lock','倒车对接',['停车制动后，岸站确认防护门已关、','箱钩已锁紧，才允许托架动作。']),
        ('withdraw','拉出集叶箱',['托架沿导轨把集叶箱拉出 1 050 mm。','限位开关确认托架到位后才允许翻转。']),
        ('tip','翻箱、回位',['托架翻转 120°，把湿叶倒入接收斗。','随后转回水平，将空箱推回车内并锁紧。'])]):
        x=45+i*378
        photo(im,x,1290,353,152,'xMidYMid meet')
        # The images are 1200 x 564, fitted (not stretched) inside each viewport.
        sw=152*1200/564
        origin=x+(353-sw)/2
        trail=[]
        for u,v in track[im]:
            pt=(origin+sw*u,1290+152*v)
            if not trail or math.dist(pt,trail[-1])>.1:
                trail.append(pt)
        if len(trail)>1:
            line='M'+' L'.join(f'{a:.1f} {b:.1f}' for a,b in trail)
            for tone,width in [(PAPER,5.2),('#ad4c2b',2.8)]:
                node(svg,'path',d=line,fill='none',stroke=tone,stroke_width=width)
            (ax,ay),(ex,ey)=trail[-2:]
            angle=math.atan2(ey-ay,ex-ax)
            triangle=[(ex,ey)]+[(ex-10*math.cos(angle+d),ey-10*math.sin(angle+d)) for d in (.5,-.5)]
            node(svg,'polygon',points=' '.join(f'{a:.1f},{b:.1f}' for a,b in triangle),fill='#ad4c2b')
        else:
            node(svg,'circle',cx=trail[0][0],cy=trail[0][1],r=5,stroke='#ad4c2b',stroke_width=2.2,fill='none')
        txt(x,1473,title,23,WHITE,650)
        for j,line in enumerate(lines):txt(x,1505+j*26,line,17.5,'#d4e2d6')
    txt(45,1577,'启动无线充电前，系统还要确认车辆停稳、托架回平、充电区干燥且无异物、线圈温度正常。',18,'#eab387')
    txt(45,1625,'这些图展示设计和模型装配。湿叶回收、满箱倾卸、硬线急停和无线充电性能仍需样机验证。',16,MID)
    footer('02','机电结构  /  水陆作业与回站')
    return save('02_结构与使用')

if __name__ == '__main__':
    book=fitz.open()
    with TemporaryDirectory() as tmp:
        for i,src in enumerate([cover(),engineering()],1):
            pdf=Path(tmp)/(src.stem+'.pdf')
            subprocess.run(['inkscape',str(src),'--export-filename='+str(pdf)],check=True)
            with fitz.open(pdf) as one: book.insert_pdf(one)
            book[-1].get_pixmap(matrix=fitz.Matrix(1.65,1.65)).save(HERE/f'A3_{i}.jpg',jpg_quality=92)
    book.set_metadata({'title':'叶巡｜创新设计思维实践 · 产品展示','subject':'个人方案 / 水陆两栖落叶清扫机'})
    book.save(HERE/'Yexun_Product_A3.pdf',garbage=4,deflate=True)
    book.close()
