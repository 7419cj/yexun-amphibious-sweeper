"""Generate the two A3 course presentation sheets from the released M.2 product views."""
from pathlib import Path
from base64 import b64encode
from tempfile import TemporaryDirectory
import subprocess
import re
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
MECHANISM_PHOTOS = {
    'drive_assembly': '硬地清扫传动总成.jpg',
    'brush_section': '滚刷轴系剖视.jpg',
    'side_coupling': '侧刷驱动与快换.jpg',
    'intake_coupling': '吸头快拆接口.jpg',
    'belt_take_up': '输送尾鼓与张紧座.jpg',
}
MECHANISM_ASPECT = 1400 / 920

def node(parent, kind, **attrs):
    return E.SubElement(parent, '{%s}%s' % (NS, kind), {k.replace('_', '-'):str(v) for k,v in attrs.items()})

def rect(x,y,w,h,fill):
    node(svg,'rect', x=x,y=y,width=w,height=h,fill=fill)

def rule(x,y,X,Y,color=LINE,width=1.5):
    node(svg,'path',d=f'M{x} {y} L{X} {Y}', fill='none',stroke=color,stroke_width=width)

def txt(x,y,content,size=22,color=INK,bold=400,end=False,font='Noto Sans CJK SC'):
    t=node(svg,'text',x=x,y=y,fill=color,font_family=font,font_size=size,font_weight=bold,
           text_anchor='end' if end else 'start')
    if font.startswith('Noto') and any(ch.isascii() and ch.isdigit() for ch in content):
        # Keep digits searchable in the PDF even when Cairo subsets the CJK font.
        t.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
        last=0;span=None
        for match in re.finditer(r'[0-9]+(?:[. ][0-9]+)*(?: (?:mm|nm|Ah|V))?',content):
            if span is None:t.text=content[last:match.start()]
            else:span.tail=content[last:match.start()]
            span=node(t,'tspan',font_family='Liberation Sans')
            span.text=match.group();last=match.end()
        span.tail=content[last:]
    else:
        t.text=content

def latin(x,y,content,size=17,color=MID,end=False):
    txt(x,y,content,size,color,400,end,'Liberation Sans')
    svg[-1].set('letter-spacing','1.3')

def display(x,y,content,size,color=INK):
    txt(x,y,content,size,color,700,font='Noto Serif CJK SC')
    svg[-1].set('letter-spacing', '-1' if size >= 40 else '.3')

def photo(name,x,y,w,h,fit='xMidYMid slice'):
    local = {'campaign':'多地表整机主视觉.png', 'lakeside':'导叶版步道作业.jpg', 'water':'导叶版水面作业.jpg', 'exploded':'导叶版整机分解.jpg', 'hood':'深色测距护罩.jpg','portrait':'整机棚拍终图.jpg', 'intake':'进料机构.jpg', 'safety':'安全控制板.png', 'coil':'岸站发射线圈.png',
             'soil':'土面吹吸头剖视.jpg','atlas':'感知光域.jpg','rear':'满仓取仓口.jpg','station':'封闭换仓站.jpg','carrier':'双工位换仓台主视觉.png','lake_mode':'工况_水面迎叶.jpg','paved_mode':'工况_铺装刷吸.jpg','soil_mode':'工况_裸土吹吸.jpg','soil_macro':'土面气刀与沉砂腔.jpg','jaws':'抱爪与牵引销.jpg','pull':'满仓抽出.jpg','shift':'双仓横移.jpg','insert':'空仓入车.jpg','basket':'集叶箱剖视.png', 'underside':'集叶箱底筛.png'}
    local.update(MECHANISM_PHOTOS)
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

def mechanism_photo(name, x, y, width, legends, label_x, first_label_y, spacing, color=COPPER):
    """Hang labels off the actual mesh projections; keep the full photographed field."""
    height = width / MECHANISM_ASPECT
    photo(name, x, y, width, height, 'xMidYMid meet')
    plate = MECHANISM_PHOTOS[name]
    projections = json.loads((HERE/'硬地机构摄影标注.json').read_text())[plate]
    # A hidden part has no marked surface in this particular photograph.
    visible = [pair for pair in legends if pair[0] in projections]
    if not visible:
        raise ValueError(f'No visible annotation target for {plate}')
    labels = sorted(visible, key=lambda pair: projections[pair[0]][1])
    for index, (key, label) in enumerate(labels):
        u, v = projections[key]
        if not (0 <= u <= 1 and 0 <= v <= 1):
            raise ValueError(f'{plate}: {key} outside the camera frame')
        end_y = first_label_y + spacing * index
        ax, ay = x + u * width, y + v * height
        elbow = label_x - 16
        # Pale under-stroke keeps the leader visible against both anodised and bright metal.
        path = f'M{ax:.2f} {ay:.2f} L{elbow:.2f} {end_y-6:.2f} H{label_x-4:.2f}'
        for fill, weight in ((PAPER, 3.2), (color, 1.45)):
            node(svg,'path',d=path,fill='none',stroke=fill,stroke_width=weight)
        node(svg,'circle',cx=ax,cy=ay,r=3.4,fill=color,stroke=PAPER,stroke_width=1.3)
        txt(label_x, end_y, label, 18, INK, 600)


def cover():
    global svg
    svg=sheet()
    rect(0,0,W,H,PAPER)
    # A lit vehicle on a full-bleed graphite ground echoes the mechanism portrait on sheet two.
    rect(0,0,W,517,'#172725')
    shape('M379 516C568 440 680 213 772 0H1200V516Z','#29463f')
    node(svg,'path',d='M390 515C555 447 679 223 768 0',fill='none',stroke='#dc865c',stroke_width=3.5)
    latin(45,52,'YEXUN  /  AMPHIBIOUS SWEEPER',17,'#e7a781')
    display(34,244,'叶巡',183,'#fff6e7')
    txt(45,310,'水陆两栖落叶清扫系统',33,'#fff4df',650)
    rule(47,346,98,346,'#e5a079',3)
    txt(46,393,'步道上的落叶会再落，湖心的浮叶会漂远。',19,'#e8e7d9')
    txt(46,424,'同一台机器，从岸上巡扫到水面收集。',19,'#e8e7d9')
    txt(46,478,'个人选题  /  岸线落叶的持续清扫',17,'#deae8b',550)
    # Soft contact patch under the photographed machine.
    defs=node(svg,'defs')
    gradient=node(defs,'radialGradient',id='vehicle-shadow')
    node(gradient,'stop',offset='0',stop_color='#142620',stop_opacity='.58')
    node(gradient,'stop',offset='1',stop_color='#142620',stop_opacity='0')
    node(svg,'ellipse',cx=820,cy=427,rx=336,ry=60,fill='url(#vehicle-shadow)')
    photo('campaign',352,-40,901,592,'xMidYMid meet')
    latin(1156,48,'PRODUCT DESIGN     /     01',15,'#e5eade',True)
    # The same three material colours identify the terrain under each photograph.
    rect(0,514,1200,250,PAPER)
    for x,im,title,action,accent in [
        (44,'belt_take_up','硬质步道 · 刷扫','整叶由斜带输送，张紧端支承带辊。','#505954'),
        (424,'soil_macro','裸土与草边 · 吹吸','气流掀起叶缘，上方吸口接叶。','#ab532e'),
        (804,'water','开阔水面 · 打捞','车尾浮堰迎叶，水经侧筛和底筛排出。','#31675b')]:
        rule(x,531,x+351,531,accent,3)
        if im == 'belt_take_up':
            mechanism_photo(im,x,542,193,[('张紧端轴承座','张紧端轴承座'),('调节螺杆','调节螺杆')],
                            x+201,586,43)
        else:
            photo(im,x,542,352,127,'xMidYMid meet' if im=='soil_macro' else 'xMidYMid slice')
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

    rect(632,782,568,639,'#e6e6da')
    display(654,828,'清扫头的支承与传动',33)
    txt(655,860,'减速电机带动刷轴，两端轴承座将载荷传给车架。',18,MID)
    mechanism_photo('drive_assembly',646,870,405,
                    [('主滚刷','主滚刷'),('输送带','斜输送带'),('减速器法兰','减速器法兰')],
                    1067,946,65)
    rule(654,1145,1160,1145,'#aead9e',1.5)
    txt(1067,1188,'驱动端剖视',21,INK,650)
    mechanism_photo('brush_section',646,1152,398,
                    [('轴承滚动体','轴承滚动体'),('滚刷轴','刷轴'),('联轴器','联轴器'),('减速电机','减速电机')],
                    1067,1239,46)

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

def engineering():
    global svg
    svg=sheet()
    rect(0,0,W,H,PAPER)
    # Water is the lead image. A gently sloped crop keeps the collection throat in view.
    rect(0,0,1200,494,'#183732')
    defs=node(svg,'defs');clip=node(defs,'clipPath',id='water-cut')
    node(clip,'path',d='M524 0H1200V494H374C454 390 416 181 524 0Z')
    photo('lake_mode',350,0,850,494,'xMidYMid slice');svg[-1].set('clip-path','url(#water-cut)')
    node(svg,'path',d='M522 0C416 181 454 390 372 494',fill='none',stroke='#c88761',stroke_width=3)
    latin(44,52,'YEXUN   /   OPEN WATER',16,'#e8ac82')
    display(39,163,'水面集叶',82,'#fff5de')
    txt(45,224,'浮堰迎叶，筛缝排水。',29,'#fff2db',600)
    txt(46,280,'车尾朝向漂浮物，双推进器缓速接近。',19,'#e3e8dc')
    txt(46,311,'浮堰随水位起伏，将浮叶引入集叶仓。',19,'#e3e8dc')
    photo('basket',38,324,170,153,'xMidYMid meet')
    latin(213,387,'5 mm',38,'#fff6e3')
    txt(214,422,'侧筛与底筛缝宽',18,'#e1e9dd')
    txt(214,452,'水从侧面与底部排出。',16,'#e1e9dd')
    display(41,553,'陆地清扫',42)
    txt(1154,546,'按作业区或人工指令切换模式，地表不明时停吹。',18,MID,400,True)
    for x,im,title,accent in [
        (43,'paved_mode','硬质步道 · 滚刷与侧吸','#385c52'),
        (610,'soil_mode','裸土与草边 · 罩内吹吸','#a64f2f')
    ]:
        rule(x,572,x+544,572,accent,2.5)
        photo(im,x,586,544,266,'xMidYMid slice')
        txt(x,898,title,30,INK,650)
    mechanism_photo('side_coupling',43,913,277,
                    [('止退螺钉','中心止退螺钉'),('六方刷轴','六方刷轴')], 337,940,27)
    txt(337,993,'电机装在支臂，六方轴驱动刷盘。',17,MID)
    txt(337,1022,'断能卸下螺钉、垫圈即可换盘。',17,MID)
    txt(337,1065,'边刷聚叶，滚刷送叶上斜带。',18,'#385c52')
    txt(337,1094,'关闭吹气，侧吸口补拾碎叶。',18,'#385c52')
    mechanism_photo('intake_coupling',610,913,277,
                    [('摆栓手拧螺母','摆栓手拧螺母'),('气路快接滑套','回风快接滑套')], 904,940,27)
    txt(904,993,'停机泄压，退锁套拔开回风管。',17,MID)
    txt(904,1022,'托稳吸头，松开摆栓后下卸。',17,MID)
    txt(904,1065,'停刷后先吸再吹，掀起叶缘。',18,'#a64f2f')
    txt(904,1094,'气流转弯时，较重砂粒可沉降。',17,'#a64f2f')
    # The dock is a short return step after the three cleaning modes.
    rect(0,1114,782,156,'#e7e4d9')
    rect(782,1114,418,156,'#24413b')
    txt(41,1152,'岸站水平换仓',27,INK,700)
    photo('station',40,1166,133,81)
    for x,k,cap in ((186,'pull','抽出满仓'),(306,'shift','横移对位'),(426,'insert','送回空仓')):
        photo(k,x,1164,109,65);txt(x,1250,cap,15,MID,550)
    txt(552,1184,'托辊承重，抱爪牵引。',17,INK,600)
    txt(552,1211,'空仓锁定后检查充电条件。',16,MID)
    txt(552,1238,'维护取仓须先隔离驱动。',16,MID)
    photo('hood',800,1134,83,56)
    txt(896,1153,'深色近红外光窗',19,'#fff4df',650)
    txt(896,1180,'940 nm · 八向水平测距',16,'#e4eadc')
    txt(800,1217,'陆用双目、侧舷超声波补盲。水面强反光时，',16,'#e4eadc')
    txt(800,1243,'近障无法确认即停止收集、撤去推力。',16,'#e4eadc')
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
    txt(45,1623,'验证范围　名义装配与运动按模型复核。轴承寿命、卡口耐久、湿叶负载、土面扬尘与充电温升待试验。',16,MID)
    footer('02','硬质步道 · 裸土与草边 · 开阔水面')
    return save('02_结构与使用')

if __name__ == '__main__':
    book=fitz.open()
    with TemporaryDirectory() as tmp:
        for i,src in enumerate([cover(),engineering()],1):
            pdf=Path(tmp)/(src.stem+'.pdf')
            subprocess.run(['inkscape',str(src),'--export-filename='+str(pdf)],check=True)
            with fitz.open(pdf) as one: book.insert_pdf(one)
            book[-1].get_pixmap(matrix=fitz.Matrix(1.65,1.65)).save(HERE/f'A3_{i}.jpg',jpg_quality=92)
    book.set_metadata({'title':'叶巡','subject':'个人方案 / 水陆两栖落叶清扫机'})
    book.save(HERE/'Yexun_Product_A3.pdf',garbage=4,deflate=True)
    book.close()
    from PIL import Image
    with Image.open(HERE/'A3_1.jpg') as cover_image:
        band=round(cover_image.height*514/H)
        cover_image.crop((0,0,cover_image.width,band)).save(HERE/'叶巡展览主图.jpg',quality=94,subsampling=0)
