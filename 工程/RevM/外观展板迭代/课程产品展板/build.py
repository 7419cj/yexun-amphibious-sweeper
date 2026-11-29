"""Generate the two A3 course presentation sheets from the released M.2 product views."""
from pathlib import Path
from base64 import b64encode
from tempfile import TemporaryDirectory
import subprocess
import json
from lxml import etree as E
import fitz

HERE = Path(__file__).resolve().parent
MODEL = HERE.parent
W, H = 1200, 1697
NS = 'http://www.w3.org/2000/svg'
XL = 'http://www.w3.org/1999/xlink'
PAPER, INK, MID = '#f8f4eb', '#172f2d', '#434a44'
LINE, COPPER, LIGHT = '#c8c1b4', '#91472b', '#e2a675'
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
    txt(x,y,content,size,color,400,end,'Liberation Sans')
    svg[-1].set('letter-spacing','1.3')

def display(x,y,content,size,color=INK):
    txt(x,y,content,size,color,700,font='Noto Serif CJK SC')
    svg[-1].set('letter-spacing', '-1' if size >= 40 else '.3')

def photo(name,x,y,w,h,fit='xMidYMid slice'):
    local = {'campaign':'多地表整机主视觉.png', 'lakeside':'导叶版步道作业.jpg', 'water':'导叶版水面作业.jpg', 'exploded':'导叶版整机分解.jpg', 'hood':'深色测距护罩.jpg','portrait':'整机棚拍终图.jpg', 'intake':'进料机构.jpg', 'safety':'安全控制板.png', 'coil':'岸站发射线圈.png',
             'soil':'土面吹吸头剖视.jpg','atlas':'感知光域.jpg','rear':'满仓取仓口.jpg','station':'封闭换仓站.jpg','pull':'满仓抽出.jpg','shift':'双仓横移.jpg','insert':'空仓入车.jpg','basket':'集叶箱剖视.png', 'underside':'集叶箱底筛.png'}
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
    # A single product image crosses the colour boundary between shore and water.
    shape('M740 0H1200V516H387C551 430 581 158 740 0Z','#204640')
    shape('M694 0H733C577 167 553 401 413 516H385C526 401 562 150 694 0Z','#ba5c37')
    latin(43,48,'YEXUN   /   FIELD EQUIPMENT',16,COPPER)
    display(34,220,'叶巡',157,INK)
    display(44,278,'适应多种地表与水面的',29)
    display(43,324,'落叶综合清扫系统及基站',35)
    rule(46,355,116,355,COPPER,3)
    txt(45,396,'个人选题  /  岸线落叶的持续清扫',21,INK,550)
    txt(45,427,'用同一个集叶仓，接起步道和湖面两段工作。',17,MID)
    # Soft contact patch under the photographed machine.
    defs=node(svg,'defs')
    gradient=node(defs,'radialGradient',id='vehicle-shadow')
    node(gradient,'stop',offset='0',stop_color='#142620',stop_opacity='.58')
    node(gradient,'stop',offset='1',stop_color='#142620',stop_opacity='0')
    node(svg,'ellipse',cx=820,cy=427,rx=336,ry=60,fill='url(#vehicle-shadow)')
    photo('campaign',352,-40,901,592,'xMidYMid meet')
    latin(1156,48,'AMPHIBIOUS LEAF COLLECTION',15,'#e5eade',True)
    # The same three material colours identify the terrain under each photograph.
    rect(0,514,1200,250,PAPER)
    for x,im,title,action,accent in [
        (44,'lakeside','硬质步道 · 刷扫','滚刷提起整叶，侧吸口补拾碎叶。','#505954'),
        (424,'soil','裸土与草边 · 吹吸','气流掀起叶缘，上方吸口接叶。','#ab532e'),
        (804,'water','开阔水面 · 打捞','车尾浮堰迎叶，水经侧筛和底筛排出。','#31675b')]:
        rule(x,531,x+351,531,accent,3)
        photo(im,x,542,352,127,'xMidYMid meet' if im=='soil' else 'xMidYMid slice')
        txt(x,705,title,26,INK,700)
        txt(x,737,action,19,MID)
    rule(44,763,1156,763,LINE)
    display(43,820,'设计说明',40)
    txt(45,857,'痛点问题',20,COPPER,650)
    txt(45,889,'落叶高峰期，刚扫过的步道很快又会积叶，人工难以全天值守。',19,MID)
    txt(45,918,'风把落叶吹向湖心后，岸边的抄网够不到，打捞更费力。',19,MID)
    txt(45,962,'设计创新点',20,COPPER,650)
    txt(45,994,'机器循环巡扫，按地表切换刷扫、吹吸或浮堰收叶。',19,MID)
    txt(45,1023,'借鉴破冰船艏线，浅 V 形前罩中线比外肩前伸约 91 mm。',19,MID)
    txt(45,1067,'创新方法说明',20,COPPER,650)
    txt(45,1099,'功能组合　硬地刷吸配合；土面先掀叶，再由负压接叶。',19,MID)
    txt(45,1128,'仿生类比　借鉴鱼鳃分流，浮堰引叶入仓，筛缝排水。',19,MID)
    txt(45,1157,'功能转移　把换仓机构移到岸站，由导轨托住湿叶满仓。',19,MID)
    rule(45,1185,606,1185,LINE,1.5)
    display(43,1234,'前期提出的三个初步问题',32)
    questions=[
        ('落叶持续飘落，怎样减少人工反复清扫？','个人选题　按作业区循环巡扫，满仓后回站换仓。'),
        ('落叶漂到湖心，岸边够不到，怎样打捞？','水面方案　双推进器驱动车体靠近浮叶，浮堰随水面起伏。'),
        ('湿叶满仓后，怎样搬运并尽快恢复清扫？','回收方案　拉钩沿轨抽出满仓，横移台将空仓送到车尾。'),
    ]
    for i,(question,decision) in enumerate(questions,1):
        yy=1275+65*(i-1)
        txt(44,yy+6,f'0{i}',28,COPPER,500,font='Liberation Serif')
        txt(89,yy,question,20,INK,620)
        txt(89,yy+23,decision,17,MID)

    # One large section and an independent underside view expose both drainage surfaces.
    shape('M641 787H1200V1418H641Z','#e5e7dc')
    rule(665,795,730,795,'#54776b',3)
    display(665,828,'集叶箱局部剖视',32)
    txt(666,859,'浮叶从尾部入口进入，水从两处排出。',19,MID)
    x,y,w,h=679,851,442,442*850/1024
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
    photo('exploded',37,1444,202,181,'xMidYMid meet')
    explode=json.loads((HERE/'导叶版分解标注.json').read_text())
    for label,key,tx,ty in [('浮舱','internal_tank_-1',242,1555),('集叶仓','bin',242,1507)]:
        u,v=explode[key]
        visible_h=202*900/1060
        panel_leader(37+202*u,1444+(181-visible_h)/2+visible_h*v,tx-5,ty-5,COPPER)
        txt(tx,ty,label,16,MID)
    txt(43,1618,'整机分解',16,MID,600)
    display(333,1484,'尺寸与材料',31)
    txt(333,1520,'长 × 宽 × 高    2 226 × 2 286 × 1 351 mm',21,INK,550)
    for i,(col,title,finish) in enumerate([('#e6dbca','暖瓷白铝合金外罩','5754-H22 铝板，粉末涂层'),('#363b3c','石墨灰防擦条','EPDM 橡胶，沿两侧布置'),('#bd683d','铜橙检修盖嵌条','颜色标出检修盖的边缘')]):
        xx=333+i*280
        rect(xx,1547,244,10,col)
        txt(xx,1586,title,20,INK,700)
        txt(xx,1611,finish,17,MID)
    footer('01','个人方案  /  岸线湿叶的连续收运')
    txt(339,1671,'设计者',17,MID)
    rule(404,1671,546,1671)
    return save('01_产品与创新')

def shape(path,fill,**attrs):
    return node(svg,'path',d=path,fill=fill,**attrs)

def atlas(x,y,w):
    data=json.loads((HERE/'测距投影.json').read_text())
    h=w*805/1250
    photo('atlas',x,y,w,h,'xMidYMid meet')
    for name,(u,v) in {'左舷':(.66,.98),'右舷':(.69,.08),'底部':(.035,.205),'顶部':(.845,.46)}.items():
        ax,ay=x+w*data[name][0],y+h*data[name][1]
        tx,ty=x+w*u,y+h*v
        edge=tx-4 if tx>ax else tx+34
        node(svg,'path',d=f'M{ax:.1f} {ay:.1f} L{edge:.1f} {ty-5}',fill='none',stroke='#e4e3d4',stroke_width=1.4)
        node(svg,'circle',cx=ax,cy=ay,r=3.5,fill='#213b36',stroke='#fff1cc',stroke_width=1.3)
        txt(tx,ty,name,16,WHITE,500)

def swap_plan(x,y,step):
    """Top view of the vehicle on the left and a two-seat shuttle on the right."""
    full='#9b492d';empty='#2f695c'
    def bin_at(cx,cy,loaded):
        node(svg,'rect',x=x+cx-12,y=y+cy-10,width=24,height=20,rx=2,
             fill=full if loaded else PAPER,stroke=full if loaded else empty,stroke_width=2.2)
    # Vehicle outline, docking interface, and the lateral shuttle guide.
    shape(f'M{x+5} {y+42}q0 -9 10 -9h37v48h-37q-10 0 -10 -9Z','none',stroke='#6f7970',stroke_width=1.5)
    rule(x+88,y+12,x+88,y+103,'#a3a79a',1.5)
    for cy in (24,57,90):rule(x+72,y+cy,x+104,y+cy,'#a3a79a',1)
    bin_at(88,57 if step==0 else 90,True)
    bin_at(32 if step==2 else 88,24 if step==0 else 57,False)
    ax,ay,bx,by=[(34,57,68,57),(110,30,110,75),(71,57,50,57)][step]
    col=full if step<2 else empty
    rule(x+ax,y+ay,x+bx,y+by,col,2)
    dx=(bx>ax)-(bx<ax);dy=(by>ay)-(by<ay)
    shape(f'M{x+bx} {y+by}l{-dx*7-dy*3.5} {-dy*7+dx*3.5}l{dy*7} {-dx*7}Z',col)

def engineering():
    global svg
    svg=sheet()
    rect(0,0,W,H,PAPER)
    # Curved boundary carries the cover identity into the optical plan.
    shape('M631 0H1200V487H513C536 383 490 129 631 0Z','#173331')
    latin(44,47,'YEXUN   /   SYSTEM DESIGN',16,COPPER)
    display(40,112,'巡扫感知与岸边换仓',48)
    photo('hood',45,136,188,105)
    txt(250,166,'深色近红外光窗',22,INK,650)
    txt(250,197,'环窗对准 940 nm 测距光路。',17,MID)
    txt(250,222,'压盖护住窗沿，内部独立隔光。',17,MID)
    txt(45,274,'步道导航',23,COPPER,650)
    txt(45,305,'前视双目估算距离，侧舷超声波补测近障。',20,MID)
    txt(45,349,'水面避障',23,COPPER,650)
    txt(45,380,'反光、水波干扰光学测距。近障无法确认时，',20,MID)
    txt(45,408,'停止集叶并逐步撤去推力。',20,MID)
    txt(773,28,'八向水平测距与上下测头',18,'#d3e1d6',600)
    atlas(601,37,583)
    rule(623,438,663,438,'#86d9c5',3);txt(675,444,'环向测距',17,WHITE)
    rule(817,438,857,438,'#ffac70',3);txt(869,444,'前向双目',17,WHITE)
    txt(45,459,'光域表示设计朝向。相机支脚遮挡部分下缘，实窗透光率待测。',16,MID)
    photo('station',0,487,776,462)
    shape('M748 487H1200V949H688C681 849 757 685 748 487Z',PAPER)
    latin(779,539,'RECOVERY STATION',15,COPPER)
    display(777,600,'岸边集叶回收站',37)
    txt(779,645,'操作员划定作业区、选定工况。',20,MID)
    txt(779,677,'车辆满仓回站，沿导轨倒入对接位置。',19,MID)
    photo('rear',774,709,165,121,'xMidYMid meet')
    txt(949,742,'后侧取仓口',21,INK,650)
    txt(949,778,'隔离驱动后开盖，',17,MID)
    txt(949,805,'水平取走满仓。',17,MID)
    rule(777,850,1154,850,LINE)
    txt(777,885,'换仓前确认光幕有效、站内无人、后盖锁止。',17,MID)
    # The three positions share one track, with the direction read from left to right.
    rect(0,949,1200,310,'#e7e4d9')
    display(43,993,'水平换仓',31)
    rect(281,969,16,13,'#9b492d');txt(305,983,'满仓',17,MID)
    node(svg,'rect',x=371,y=969,width=16,height=13,fill=PAPER,stroke='#2f695c',stroke_width=2)
    txt(396,983,'空仓',17,MID)
    txt(1154,987,'换位俯视示意  /  仓口最小平面间距 258 mm（计算）',18,MID,400,True)
    for i,(im,title,caption) in enumerate([
        ('pull','抽出满仓','拉钩沿纵轨抽出 1 050 mm。'),
        ('shift','横移换位','横移台把空仓送到车尾。'),
        ('insert','送回空仓','推仓锁紧后，检查充电条件。')]):
        x=45+378*i
        photo(im,x,1009,226,149)
        swap_plan(x+234,1024,i)
        rule(x,1170,x+352,1170,'#9c5a3b',1.6)
        node(svg,'circle',cx=x+5,cy=1170,r=4.5,fill=COPPER)
        if i<2:shape(f'M{x+354} 1167l7 3-7 3Z',COPPER)
        txt(x,1204,title,24,INK,700)
        txt(x,1235,caption,18,MID)
    display(43,1315,'中控、配电与充电',37)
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
        rule(x,1336,x+347,1336,('#416b61','#616861','#a5512d')[i],2)
        txt(x,1370,title,24,INK,650)
        photo(im,x,1378,343,107,'xMidYMid meet')
        txt(x,1510,' → '.join(lines[0]),18,COPPER,550)
        for j,line in enumerate(lines[1:]):txt(x,1540+j*24,line,17,MID)
    txt(45,1623,'验证范围　已检查名义视场与换仓几何；湿叶负载、土面扬尘、光幕停机距离和充电温升待试验。',16,MID)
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
    book.set_metadata({'title':'叶巡｜适应多种地表与水面的落叶综合清扫系统及基站','subject':'个人方案 / 水陆两栖落叶清扫机'})
    book.save(HERE/'Yexun_Product_A3.pdf',garbage=4,deflate=True)
    book.close()
