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
    'low_rib_tip': '输送带低筋端部近景.jpg',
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
    local = {'campaign':'多地表整机主视觉.png', 'lakeside':'导叶版步道作业.jpg', 'water':'导叶版水面作业.jpg', 'exploded':'导叶版整机分解.jpg', 'hood':'深色测距护罩.jpg','portrait':'整机棚拍终图.jpg', 'intake':'进料机构.jpg', 'safety':'安全控制板.png', 'coil':'岸站发射线圈.png', 'lid_seal':'配电盒螺钉密封分解.jpg',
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
        (44,'belt_take_up','硬质步道 · 刷扫','浅筋随带绕鼓，滑座调节张力。','#505954'),
        (424,'soil_macro','裸土与草边 · 吹吸','松散叶直接吸取，贴地叶用气流掀边。','#ab532e'),
        (804,'underside','开阔水面 · 打捞','浮叶越过尾堰入仓，水经筛缝排出。','#31675b')]:
        rule(x,531,x+351,531,accent,3)
        if im == 'belt_take_up':
            photo('low_rib_tip',x,542,167,107,'xMidYMid meet')
            photo(im,x+179,541,170,111,'xMidYMid meet')
            txt(x,671,'橡胶浅筋 · 6.5 mm',16,INK,600)
            txt(x+179,671,'张紧轴座与调节螺杆',16,INK,600)
        elif im == 'underside':
            photo(im,x,538,187,138,'xMidYMid meet')
            txt(x+191,596,'集叶仓底视',22,INK,650)
            txt(x+191,630,'侧面与底部排水',17,MID)
        else:
            photo(im,x,542,352,127,'xMidYMid meet' if im=='soil_macro' else 'xMidYMid slice')
        txt(x,705,title,26,INK,700)
        txt(x,737,action,19,MID)
    rule(44,763,1156,763,LINE)
    display(43,820,'设计说明',40)
    txt(45,857,'痛点问题',20,COPPER,650)
    txt(45,885,'落叶高峰时，步道刚扫过又积叶，人工难以全天值守。',19,MID)
    txt(45,910,'风把浮叶推向湖心，岸边的抄网够不到。',19,MID)
    txt(45,935,'干叶容易吹散，湿叶容易贴地，强吸又会卷入砂石。',19,MID)
    txt(45,962,'设计创新点',20,COPPER,650)
    txt(45,994,'机器循环巡扫，按地表切换刷扫、吹吸或浮堰收叶。',19,MID)
    txt(45,1023,'参考破冰船艏线，前罩中线比两侧测点前伸约 130 mm。',19,MID)
    txt(45,1067,'创新方法说明',20,COPPER,650)
    txt(45,1099,'功能组合　硬地刷扫配合输送，裸土按叶况组合吹、吸。',19,MID)
    txt(45,1128,'仿生类比　借鉴鱼鳃分流，浮堰引叶入仓，筛缝排水。',19,MID)
    txt(45,1157,'功能转移　把换仓机构移到岸站，由导轨托住湿叶满仓。',19,MID)
    rule(45,1185,606,1185,LINE,1.5)
    display(43,1234,'前期提出的三个初步问题',32)
    questions=[
        ('落叶持续飘落，怎样减少人工反复清扫？','个人选题　按作业区循环巡扫，满仓后回站换仓。'),
        ('落叶漂到湖心，岸边够不到，怎样打捞？','水面方案　双推进器驱动车体靠近浮叶，浮堰随水面起伏。'),
        ('怎样收起裸土上的干叶和湿叶，又少吸进砂石？','土面方案　松散叶以吸为主，贴地叶再用气刀辅助掀边。'),
    ]
    for i,(question,decision) in enumerate(questions,1):
        yy=1275+65*(i-1)
        txt(44,yy+6,f'0{i}',28,COPPER,500,font='Liberation Serif')
        txt(89,yy,question,20,INK,620)
        txt(89,yy+23,decision,17,MID)

    rect(632,782,568,639,'#e6e6da')
    display(654,828,'清扫头的支承与传动',33)
    txt(655,860,'滚刷向上拨叶，一体模压的橡胶浅筋随带面绕过滚筒。',18,MID)
    mechanism_photo('drive_assembly',646,870,405,
                    [('主滚刷','主滚刷'),('输送带','斜输送带'),('一体浅筋','橡胶浅筋')],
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
    footer('01','个人方案  /  岸线落叶的连续收运')
    txt(339,1671,'设计者',17,MID)
    rule(404,1671,546,1671)
    return save('01_产品与创新')

def shape(path,fill,**attrs):
    return node(svg,'path',d=path,fill=fill,**attrs)

# Copper traces leaves, teal dashes trace water or air, and dark dots trace entrained grit.
FLOW_STYLES = {'leaf':('#bb552b',''), 'fluid':('#137773','8 5'), 'grit':('#464b55','2 5')}


def draw_flow(parent, projected, kind):
    from math import hypot

    if len(projected) < 2:
        raise ValueError('A material path requires at least two projected positions')
    color, dash = FLOW_STYLES[kind]
    path = 'M'+' L'.join(f'{x:.2f} {y:.2f}' for x,y in projected)
    for stroke,width,opacity in ((WHITE,4.5,.82),(color,2.5,1)):
        line=node(parent,'path',d=path,fill='none',stroke=stroke,stroke_width=width,
                  stroke_linecap='round',stroke_linejoin='round',opacity=opacity)
        if dash:
            line.set('stroke-dasharray',dash)
    (x1,y1),(x2,y2)=projected[-2:]
    length=hypot(x2-x1,y2-y1)
    if length < .1:
        raise ValueError('The projected flow arrow has no direction')
    dx,dy=(x2-x1)/length,(y2-y1)/length
    a=(x2-9*dx+4.5*dy,y2-9*dy-4.5*dx)
    b=(x2-9*dx-4.5*dy,y2-9*dy+4.5*dx)
    node(parent,'path',d=f'M{x2:.2f} {y2:.2f} L{a[0]:.2f} {a[1]:.2f} L{b[0]:.2f} {b[1]:.2f} Z',
         fill=color,stroke=WHITE,stroke_width=.9,stroke_linejoin='round')


def flow_key(x, y, name, kind, text_color=MID):
    draw_flow(svg,[(x,y-5),(x+27,y-5)],kind)
    txt(x+34,y,name,16,text_color)


def operating_view(stem, x, y, width, height, marks, accent, paths):
    """Place the whole camera frame and attach numbers to its projected visible surfaces."""
    from PIL import Image

    source = HERE / (stem + '剖视.jpg')
    annotation = json.loads((HERE/(stem + '标注.json')).read_text())
    if annotation['图像'] != source.name:
        raise ValueError(f'{stem}: the annotation refers to another image')
    with Image.open(source) as image:
        iw, ih = image.size
    scale = min(width / iw, height / ih)
    pw, ph = iw * scale, ih * scale
    px, py = x + (width-pw)/2, y + (height-ph)/2
    picture = node(svg,'image',x=px,y=py,width=pw,height=ph,preserveAspectRatio='xMidYMid meet')
    picture.set('{%s}href' % XL,'data:image/jpeg;base64,'+b64encode(source.read_bytes()).decode('ascii'))

    defs = node(svg,'defs')
    clip_id = 'frame-' + stem
    clip = node(defs,'clipPath',id=clip_id)
    node(clip,'rect',x=px,y=py,width=pw,height=ph)
    arrows=node(svg,'g',clip_path=f'url(#{clip_id})')
    routes = annotation.get('示意路径') or annotation['路径示意']
    for name, style in paths:
        points=routes[name]
        if isinstance(points,dict):
            points=points['uv']
        draw_flow(arrows,[(px+pw*u,py+ph*v) for u,v in points],style)

    anchors = annotation['锚点']
    for key, label, offset_x, offset_y in marks:
        u, v = anchors[key]
        if not (0 <= u <= 1 and 0 <= v <= 1):
            raise ValueError(f'{source.name}: {key} outside the camera frame')
        ax, ay = px + pw*u, py + ph*v
        box_width = 45 if label=='水线' else 29
        cx = max(px+box_width/2+4,min(px+pw-box_width/2-4, ax+offset_x))
        cy = max(py+17,min(py+ph-17,ay+offset_y))
        for color, weight in ((WHITE,3.4),(accent,1.7)):
            rule(ax,ay,cx,cy,color,weight)
        node(svg,'circle',cx=ax,cy=ay,r=3.7,fill=accent,stroke=WHITE,stroke_width=1.3)
        node(svg,'rect',x=cx-box_width/2,y=cy-13,width=box_width,height=26,rx=5,
             fill=accent,stroke=WHITE,stroke_width=1.35)
        txt(cx,cy+6,label,16,WHITE,650,font='Noto Sans CJK SC' if label=='水线' else 'Liberation Sans')
        svg[-1].set('text-anchor','middle')


def engineering():
    global svg
    svg=sheet()
    rect(0,0,W,H,PAPER)
    sea, stone, soil = '#255e59', '#355b50', '#91472b'
    rect(0,0,W,478,'#163833')
    latin(43,46,'YEXUN   /   OPEN WATER',16,'#efb184')
    display(38,138,'水面集叶',74,'#fff5de')
    txt(43,183,'尾堰收叶，侧底排水。',26,'#fff4de',600)
    txt(44,225,'双推进器调整航向，使车尾迎向浮叶。',18,'#e4eadf')
    # Pair the complete working vehicle with a smaller mechanism section.
    operating_view('水面浮堰作业',40,244,343,160,[
        ('浮堰','01',-25,19),('侧筛','02',21,-17),('底筛','03',-20,15)],sea,
        [('浮叶入仓','leaf'),('底筛排水','fluid')])
    txt(44,432,'01 浮堰进叶　02 侧筛　03 底筛',18,'#f9f4e4',600)
    txt(44,461,'名义筛缝 5 mm，湿叶覆筛后的流量待测。',16,'#dce8d9')
    photo('lake_mode',418,0,782,418,'xMidYMid slice')
    rect(418,418,782,60,'#234740')
    txt(437,456,'尾部迎叶',22,'#fff2dc',650)
    txt(557,455,'浮叶从两侧浮舱之间越过浮堰，水穿过仓内筛缝。',18,'#e5ecdf')

    # The two land sections use the same scale of illustration and full camera fields.
    for x,title,process,accent in [
            (42,'硬质步道','聚叶、接叶与提升',stone),
            (610,'裸土与草边','松散叶吸取，贴地叶掀边',soil)]:
        display(x,537,title,40)
        txt(x+546,535,process,19,accent,550,True)
        rule(x,556,x+546,556,accent,2.8)
    operating_view('硬地刷扫作业',40,566,550,344,[
        ('侧刷','04',-35,32),('滚刷','05',55,9),('斜输送带','06',38,-34)],stone,
        [('边刷向内归拢','leaf'),('主刷带叶上行','leaf'),('沿带面上送','leaf')])
    operating_view('裸土吹吸作业',608,566,550,344,[
        ('气刀','07',-41,-29),('吸口','08',48,16),('沉砂腔','09',35,28)],soil,
        [('气刀射流','fluid'),('含叶吸气','leaf'),('砂粒沉降','grit')])

    for x,accent,stages in [
            (43,stone,[('04','侧刷聚拢','扫向滚刷入口'),('05','滚刷接力','将整叶拨向斜带'),('06','浅筋带提升','橡胶模压，筋端渐收')]),
            (611,soil,[('07','气刀掀叶','回风朝罩内喷出'),('08','吸口接叶','叶随气流进入升管'),('09','沉砂腔','带入的部分重砂落底')])]:
        for i,(index,label,detail) in enumerate(stages):
            sx=x+182*i
            latin(sx,945,index,16,accent)
            txt(sx+32,946,label,22,INK,650)
            txt(sx,979,detail,17,MID)
    txt(43,1008,'关闭吹气，整叶走刷带通道，碎叶由侧吸口补拾。',17,stone,600)
    txt(43,1032,'平整台面二维算例　60 mm 平叶从地面起步，两档步长均沿带推进超过 1 m。',16,MID)
    txt(611,1008,'先建立负压。松散叶直接吸取，贴地时再开气刀。',17,soil,600)
    txt(611,1032,'名义截面　气刀 66.90 mm²，吸口 2 214.56 mm²。起叶风量待测。',16,MID)
    flow_key(43,1056,'整叶路径示意','leaf')
    txt(218,1056,'筋高 6.5 mm（设计值）。稳定留仓待台架验证。',16,MID)
    txt(611,1053,'路径示意',16,MID)
    flow_key(700,1053,'喷流','fluid')
    flow_key(806,1053,'含叶吸流','leaf')
    flow_key(950,1053,'砂粒沉降','grit')

    # Compact service details retain the joint geometry without competing with the working views.
    rule(43,1071,1156,1071,LINE)
    mechanism_photo('side_coupling',43,1078,247,
                    [('止退螺钉','中心止退螺钉'),('六方刷轴','六方刷轴')],306,1135,23)
    txt(306,1103,'刷盘快换',23,INK,650)
    txt(306,1184,'六方轴传扭，垫圈压住刷盘。',16,MID)
    txt(306,1207,'断能并支稳车体。从盘底用 5 mm',16,MID)
    txt(306,1230,'内六角旋出螺钉，取下垫圈、向下拔盘。',16,MID)
    mechanism_photo('intake_coupling',610,1078,247,
                    [('摆栓手拧螺母','摆栓手拧螺母'),('气路快接滑套','回风快接滑套')],874,1135,23)
    txt(874,1103,'吸头快拆',23,INK,650)
    txt(874,1184,'断能泄压。托台承重，向上松两侧螺母。',16,MID)
    txt(874,1207,'向外翻开摆栓，上提铜色锁套并保持。',16,MID)
    txt(874,1230,'下移托台，吸头与公插一同向下退出。',16,MID)

    rect(0,1243,769,131,'#e7e4d9')
    rect(769,1243,431,131,'#24413b')
    txt(42,1278,'岸站水平换仓',25,INK,700)
    for x,k,caption in ((43,'pull','抽出满仓'),(170,'shift','横移对位'),(297,'insert','送回空仓')):
        photo(k,x,1290,111,51,'xMidYMid slice')
        txt(x,1361,caption,15,MID,550)
    txt(444,1303,'托辊承重，抱爪沿导轨平移集叶仓。',17,INK,600)
    txt(444,1330,'锁定空仓后核对充电条件。',17,MID)
    txt(444,1356,'维护取仓须先隔离驱动。',16,MID)
    photo('hood',789,1261,95,59,'xMidYMid meet')
    txt(898,1284,'贴体式测距承座',22,'#fff4df',650)
    txt(898,1312,'940 nm · 八向水平测距',16,'#e4eadc')
    txt(792,1342,'承座挡住部分后向视线，由后摄像窗复核。',16,'#e4eadc')
    txt(792,1364,'近障距离不明时，停止收集并撤去推力。',16,'#e4eadc')

    display(43,1420,'中控与配电',32)
    rule(44,1437,389,1437,sea,2)
    photo('safety',44,1452,98,60,'xMidYMid meet')
    txt(153,1473,'车载中控',21,INK,650)
    txt(153,1501,'主机规划，安全控制器监测急停。',16,MID)
    photo('pdu',44,1527,98,60,'xMidYMid meet')
    txt(153,1545,'电池与配电',21,INK,650)
    txt(153,1572,'48.1 V / 60 Ah · 预充后合闸',16,MID)
    txt(44,1597,'支路熔断保护，独立安全回路可撤销驱动许可。',16,MID)

    rect(421,1388,738,212,'#e3eae1')
    display(439,1422,'防水与充电',31)
    rule(440,1437,1141,1437,sea,2)
    rule(776,1452,776,1584,'#b5c4b9',1.4)
    photo('lid_seal',441,1447,87,62,'xMidYMid slice')
    txt(542,1470,'配电盒密封',21,INK,650)
    txt(542,1497,'盖板螺钉与密封圈',16,MID)
    txt(441,1531,'盖缘压紧密封垫，四个螺钉孔各设密封圈。',16,INK)
    txt(441,1556,'线缆经密封格兰穿舱，湿侧留滴水弯。',16,INK)
    txt(441,1582,'密封效果待复装后的淋水试验确认。',16,MID)
    photo('coil',793,1447,82,61,'xMidYMid meet')
    txt(884,1470,'岸站无线充电',21,INK,650)
    txt(884,1497,'线圈端面名义间隙 19.50 mm',16,MID)
    txt(793,1531,'驻车锁仓、端面干燥且对位后，',16,INK)
    txt(793,1556,'由电池管理系统许可送电。',16,INK)
    txt(793,1582,'进水、绝缘异常、异物或过温时停充。',16,INK)
    txt(44,1623,'验证范围　装配及局部运动已作几何复核。湿叶输送、土面扬尘、排水能力、舱体密封与充电温升待试验。',16,MID)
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
    with Image.open(HERE/'A3_2.jpg') as sheet_two:
        width,height=sheet_two.size
        box=(round(width*415/W),round(height*1383/H),round(width*1165/W),round(height*1605/H))
        sheet_two.crop(box).save(HERE/'防水与充电局部.jpg',quality=96,subsampling=0)
