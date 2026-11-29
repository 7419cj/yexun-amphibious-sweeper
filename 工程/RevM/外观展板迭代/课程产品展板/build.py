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
    local = {'intake':'进料机构.jpg', 'safety':'安全控制板.png', 'coil':'岸站发射线圈.png'}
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
    txt(318,200,'清扫步道   /   打捞浮叶   /   回站卸叶',23,'#e1ece3')
    rect(0,767,W,51,INK)
    rect(45,784,36,4,LIGHT)
    txt(95,801,'湖岸步道作业',20,WHITE,650)
    txt(1154,801,'整机设计尺寸  ·  长 × 宽 × 高     2 226 × 2 286 × 1 351 mm',21,WHITE,500,True)
    txt(45,884,'选题与设计说明',33,INK,750)
    txt(350,864,'湖边步道上的落叶会被风吹入水中，保洁人员往往要先扫地，再下网打捞。',21,MID)
    txt(350,899,'叶巡在岸上用滚刷扫叶，下水后从车尾收叶。两种作业共用一个集叶箱。',21,MID)
    rule(45,927,1155,927)
    txt(45,979,'三个清扫难题与设计方法',35,INK,750)
    entries=[
        ('intake','路边碎叶难扫，湿叶容易堵住入口','功能组合与反馈调节',
         ['滚刷把整叶送上输送带，侧吸口吸走碎叶。','湿叶卡住时，刷速下降、电机电流升高。','控制器先停刷，再让推杆抬高导流板，','扩大入口后低速试转。'],'18–42 mm','进料口调节范围'),
        ('water','捞起浮叶时，湖水也会进入集叶箱','仿生类比',
         ['借鉴鱼鳃分流的原理，在箱壁和箱底开缝。','两个浮子托住车尾入口的堰板，让入口','随水面升降。浮叶随水越过堰板进箱，','水从筛缝流出，较大的叶片留在箱内。'],'5 mm','筛缝设计宽度'),
        ('dock','湿叶装满后，整箱太重，搬卸费力','功能转移',
         ['把抽箱和翻箱机构布置在固定岸站。','机器倒车对准导轨，岸站托架锁住集叶箱，','将箱体水平拉出，再翻转倒入接收斗。','空箱送回车内锁好后，才进入充电检查。'],'120°','集叶箱翻转角度')
    ]
    for i,(im,q,method,lines,value,label) in enumerate(entries):
        x=45+i*378
        photo(im,x,993,355,156)
        rect(x,1149,355,4,[COPPER,'#387771','#9d7950'][i])
        txt(x,1187,q,20,INK,680)
        txt(x,1219,method,19,COPPER,650)
        for j,line in enumerate(lines):
            txt(x,1253+j*26,line,17.5,MID)
        latin(x,1380,value,29,INK)
        txt(x+350,1378,label,17,MID,400,True)
    rule(45,1394,1155,1394)
    vector('外罩形态线稿.svg',35,1406,330,211)
    txt(382,1451,'外罩与材料',30,INK,750)
    txt(382,1494,'两侧浮舱提供浮力，车身中央留出通道，方便岸站从车尾抽出集叶箱。',20,MID)
    for i,(col,name,material) in enumerate([('#e6dbca','暖瓷白','5754-H22 铝板 · 粉末涂层'),('#363b3c','石墨灰','EPDM 防擦条 · 包胶轮辊'),('#bd683d','铜橙','铜橙嵌条标出检修盖边缘')]):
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
    txt(48,771,'整机爆炸图',19,MID,650)
    txt(192,771,'车架采用 6082-T6 铝合金，麦克纳姆轮外径 310 mm。',17,MID)
    rule(713,190,713,770)
    txt(742,226,'从步道到开阔水面',31,INK,750)
    for y,title,lines in [
        (276,'步道清扫',['四个麦克纳姆轮独立驱动，车身可沿路缘横移。','前置滚刷扫起整叶，带挡板的输送带把叶片','向上送入集叶箱。']),
        (435,'水面打捞',['下水后，两侧密封浮舱支撑机身。机器将车尾','的浮动入口朝向落叶，通过改变左右推进器','的转速调整航向。']),
        (594,'避障与停车',['双目相机估算障碍物距离，侧面超声波探头','补充近处信息。反光可能让相机测不准距离；','近处障碍无法确认时，停止集叶，逐步撤去推力。'])]:
        txt(742,y,title,23,COPPER,650)
        for j,line in enumerate(lines):
            txt(742,y+33+j*26,line,18,MID)
        rule(742,y+104,1156,y+104)
    txt(742,742,'前下方有局部盲区，范围需用实机标定。',17,MID)
    rule(44,792,1156,792)
    txt(45,838,'中控、电源与无线充电',32,INK,750)
    modules=[
        ('safety','车载中控','独立安全控制板 · 安装示意',
         ['相机、测距探头 → 主机 → 驱动器',
          '主机规划路线，经 CAN 总线请求速度。',
          '独立安全控制器监测急停和舱内进水。',
          '主机通信中断时，安全控制器可禁止驱动。']),
        ('pdu','电池与配电','动力配电盒 · 内部装配',
         ['48 V 级电池组 → 配电盒 → 各用电支路',
          '电池组为 48.1 V、60 Ah。上电时先',
          '经电阻预充，再闭合主接触器。熔断器保护',
          '各支路，变换器降压给控制和感知设备供电。']),
        ('coil','岸站无线充电','发射线圈与背部隔磁片',
         ['岸站发射线圈 → 车载接收器 → 电池组',
          '车尾接收线圈对准岸站线圈，靠磁场受电。',
          '电池管理系统确认允许充电后才接通回路。',
          '模型两端面相距 19.50 mm，功率待实测。'])
    ]
    for i,(im,title,caption,lines) in enumerate(modules):
        x=45+i*378
        if i:rule(x-13,864,x-13,1211)
        txt(x,881,title,25,INK,680)
        rect(x,898,350,129,'#ebe9e0')
        photo(im,x,898,350,129,'xMidYMid meet')
        txt(x,1050,caption,16,MID)
        rect(x,1065,350,33,'#e0e7dc')
        txt(x+6,1088,lines[0],16,INK,600)
        for j,line in enumerate(lines[1:]):txt(x,1124+j*28,line,17,MID)
    rect(0,1222,W,379,INK)
    txt(45,1274,'回站卸叶',34,WHITE,750)
    txt(1153,1272,'驻车对准导轨  →  抽箱  →  翻箱卸叶',22,'#e6d1b9',500,True)
    for i,(im,title,lines) in enumerate([
        ('lock','倒车对接',['停车制动后，岸站确认防护门已关、','箱钩已锁紧，才允许托架动作。']),
        ('withdraw','拉出集叶箱',['托架沿导轨把集叶箱拉出 1 050 mm。','限位开关确认托架到位后才允许翻转。']),
        ('tip','翻箱、回位',['托架翻转 120°，把湿叶倒入接收斗。','随后转回水平，将空箱推回车内并锁紧。'])]):
        x=45+i*378
        photo(im,x,1290,353,152,'xMidYMid meet')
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
