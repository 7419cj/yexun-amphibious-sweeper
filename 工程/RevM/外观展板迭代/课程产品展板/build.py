"""Generate the two A3 course presentation sheets from the released M.2 product views."""
from pathlib import Path
from base64 import b64encode
from tempfile import TemporaryDirectory
import subprocess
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
    source = HERE/'进料机构.jpg' if name == 'intake' else MODEL/'渲染'/(name+'.jpg')
    data=b64encode(source.read_bytes()).decode('ascii')
    image=node(svg,'image',x=x,y=y,width=w,height=h,preserveAspectRatio=fit)
    image.set('{%s}href'%XL,'data:image/jpeg;base64,'+data)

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

def cover():
    global svg
    svg=sheet()
    rect(0,0,W,H,PAPER)
    rect(0,0,W,792,'#1e3331')
    photo('lakeside',0,94,W,674)
    defs=node(svg,'defs')
    grad=node(defs,'linearGradient',id='sky',x1='0',y1='0',x2='0',y2='1')
    for at,color,opacity in [('0%','#182d2a',1),('42%','#20322f',.92),('100%','#253633',0)]:
        node(grad,'stop',offset=at,stop_color=color,stop_opacity=opacity)
    rect(0,0,W,290,'url(#sky)')
    latin(47,47,'YEXUN   /   AMPHIBIOUS LEAF SWEEPER',18,'#cfe1d6')
    txt(1150,47,'校园湖岸公共清洁设备',18,'#f0d8b9',500,True)
    rule(47,65,1150,65,'#779087')
    txt(41,199,'叶巡',115,WHITE,800)
    txt(315,154,'水陆两栖落叶清扫机',55,WHITE,750)
    txt(318,200,'步道扫吸   /   水面集叶   /   岸站卸料',23,'#e1ece3')
    rect(0,767,W,51,INK)
    rect(45,784,36,4,LIGHT)
    txt(95,801,'湖岸步道作业',20,WHITE,650)
    txt(1154,801,'整机名义外廓  ·  长 × 宽 × 高     2 226 × 2 286 × 1 351 mm',21,WHITE,500,True)
    txt(45,884,'选题与设计说明',33,INK,750)
    txt(350,864,'围绕岸线湿叶的连续收运，把路缘、水面和卸料点连成一条作业路线。',21,MID)
    txt(350,899,'同一筛箱接收两条进料路径，满箱后由固定岸站抽出倾卸。',21,MID)
    rule(45,927,1155,927)
    txt(45,979,'前期三个问题与设计推导',35,INK,750)
    entries=[
        ('intake','路缘细叶漏扫，湿叶团堵口','功能组合与反馈调节','滚刷提升整叶，侧吸补拾路缘碎叶。','电流与转速共同判堵，停刷后开喉。','18–42 mm','进料喉口'),
        ('water','浮叶随波起伏，收集时夹水','仿生类比','借鉴鱼鳃分流，双浮子堰随水面升降。','浮叶越堰入箱，水从侧壁和箱底流出。','5 mm','名义筛缝'),
        ('dock','湿叶满箱后，人工搬卸费力','功能转移','车上储叶，抽拉与翻转交给固定岸站。','筛箱回位并锁闭后，再请求无线充电。','120°','岸站翻转角')
    ]
    for i,(im,q,method,line1,line2,value,label) in enumerate(entries):
        x=45+i*378
        photo(im,x,1003,355,184)
        rect(x,1187,355,4,[COPPER,'#387771','#9d7950'][i])
        txt(x,1226,q,22,INK,650)
        txt(x,1260,method,20,COPPER,650)
        txt(x,1295,line1,18,MID)
        txt(x,1324,line2,18,MID)
        latin(x,1371,value,31,INK)
        txt(x+350,1368,label,18,MID,400,True)
    rule(45,1394,1155,1394)
    vector('外罩形态线稿.svg',35,1406,330,211)
    txt(382,1451,'外罩与材料',30,INK,750)
    txt(382,1494,'浮舱藏入两侧，中央留出湿叶箱抽拉通道。',20,MID)
    for i,(col,name,material) in enumerate([('#e6dbca','暖瓷白','5754-H22 铝板 · 粉末涂层'),('#363b3c','石墨灰','EPDM 防擦条 · 包胶轮辊'),('#bd683d','铜橙','检修罩嵌件 · 边缘识别')]):
        x=382+i*260
        rect(x,1528,229,13,col)
        txt(x,1575,name,22,INK,650)
        txt(x,1606,material,16,MID)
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
    txt(45,128,'水陆集叶机构与自主岸站',53,WHITE,750)
    txt(1156,47,'结构与使用方式',18,LIGHT,500,True)
    photo('exploded',44,204,704,605.29)
    # Normalized component positions projected from the original M.2 explosion camera.
    anchors=[('测距冠',.55985,.07598,521,232),('检修中罩',.43945,.33673,65,360),
             ('湿叶筛箱',.74829,.45866,599,435),('内置浮舱',.7514,.78509,589,739),
             ('滚刷轴',.38264,.72671,72,693)]
    for name,u,v,x,y in anchors:
        ax,ay=44+704*u,204+605.29*v
        tip=x-3 if x>ax else x+len(name)*19+9
        node(svg,'path',d=f'M{ax:.1f} {ay:.1f} L{(tip+ax)/2:.1f} {y-8} H{tip}',fill='none',stroke='#78543c',stroke_width=2)
        node(svg,'circle',cx=ax,cy=ay,r=4,fill=COPPER)
        rect(x-2,y-23,len(name)*19+8,30,PAPER)
        txt(x+1,y,name,19,INK,650)
    rule(773,204,773,816)
    txt(803,251,'两条进料路径',31,INK,750)
    for y,title,lines in [
      (309,'步道  /  滚刷与侧吸',['隐藏滚刷把整叶送上挡板带，','侧吸口补拾边缘碎叶。']),
      (456,'水面  /  双浮子堰',['整机下水，尾堰朝向浮叶；','双推进器差速调整航向。']),
      (598,'感知  /  双目与近障',['陆地按作业路线清扫并避障。','水面反光可使双目丢失视差；','近障信号失效时撤销推力。'])]:
        txt(803,y,title,23,COPPER,650)
        for j,line in enumerate(lines):txt(803,y+38+31*j,line,20,MID)
        rule(805,y+106+(31 if len(lines)==3 else 0),1155,y+106+(31 if len(lines)==3 else 0))
    txt(804,781,'前下方局部遮挡 · 实机盲区待标定',17,MID)
    txt(46,842,'同一总装爆炸视图',20,MID,600)
    rule(44,870,1156,870)
    txt(45,923,'承载、驱动与配电',32,INK,750)
    details=[('frame','承载车架','6082-T6 纵梁与双腹板支臂'),('wheel','麦克纳姆轮组','轮外径 310 mm，每轮独立驱动'),('pdu','动力配电盒','48 V 级母线；功率级贴合冷板')]
    for i,(im,name,desc) in enumerate(details):
        x=45+i*378
        photo(im,x,943,353,157,'xMidYMid meet')
        txt(x,1133,name,23,INK,650)
        txt(x,1166,desc,18,MID)
    rect(0,1203,W,397,INK)
    txt(45,1263,'自主岸站',36,WHITE,750)
    txt(1153,1261,'导向驻车  →  抽出湿叶箱  →  倾卸与回位',23,'#e6d1b9',500,True)
    for i,(im,title,desc) in enumerate([('lock','驻车并锁钩','确认制动、门锁和箱钩反馈。'),('withdraw','沿导轨水平抽箱','行程 1 050 mm，端位确认后翻转。'),('tip','向接收斗倾卸','翻转 120°，回平推箱并复锁。')]):
        x=45+i*378
        photo(im,x,1293,353,169,'xMidYMid meet')
        txt(x,1503,title,24,WHITE,650)
        txt(x,1541,desc,18,'#d4e2d6')
    txt(45,1583,'回位、驻车、干燥及异物检测等联锁均满足后，允许无线充电。',18,'#eab387')
    txt(45,1625,'图示为模型设计与动作顺序。湿叶收净率、水面排水量、满箱倾卸及充电性能待样机试验。',16,MID)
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
