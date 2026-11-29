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
PAPER, INK, MID = '#f7f3ea', '#24312f', '#414947'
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
    local = {'portrait':'整机棚拍终图.jpg', 'intake':'进料机构.jpg', 'safety':'安全控制板.png', 'coil':'岸站发射线圈.png',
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
    rect(0,0,1200,513,'#203735')
    photo('portrait',426,0,774,513)
    shape('M0 0H572L390 513H0Z','#203735')
    shape('M564 0h8L390 513h-8Z','#c67e54')
    latin(44,55,'YEXUN   /   FIELD EQUIPMENT',16,'#dfb18c')
    display(32,221,'叶巡',146,'#fbf6e9')
    display(43,271,'适应多种地表与水面的',29,'#fbf6e9')
    display(43,315,'落叶综合清扫系统及基站',34,'#fbf6e9')
    rule(45,350,103,350,'#e3ab79',3)
    txt(44,394,'个人选题  /  岸线落叶的持续清扫',21,'#efece0')
    txt(44,430,'以同一集叶仓衔接地面清扫与水面打捞。',18,'#c9d4c8')
    latin(44,474,'LEAF COLLECTION SYSTEM',14,'#c9d4c8')
    # Put each pickup principle directly under the corresponding operating view.
    rect(0,513,1200,250,'#304a45')
    photo('lakeside',0,513,412,158)
    rect(402,513,395,158,'#adaca7')
    photo('soil',402,513,395,158,'xMidYMid meet')
    photo('water',793,513,407,158)
    for x,title,action in [
        (40,'硬质步道 · 刷扫','滚刷提起整叶，侧吸口补拾路缘碎叶。'),
        (419,'裸土与草边 · 吹吸','气流掀起叶缘，上方吸口接住落叶。'),
        (816,'开阔水面 · 打捞','尾部浮堰迎叶，湖水经侧筛和底筛排出。')]:
        txt(x,707,title,24,WHITE,650)
        txt(x,742,action,17,'#e1e7d9')
    display(43,815,'设计说明',37)
    txt(45,857,'痛点问题',20,COPPER,650)
    txt(45,889,'落叶高峰期，刚扫过的步道很快又会积叶，人工难以全天值守。',19,MID)
    txt(45,918,'风把落叶吹向湖心后，岸边的抄网够不到，打捞更费力。',19,MID)
    txt(45,962,'设计创新点',20,COPPER,650)
    txt(45,994,'机器循环巡扫，按地表切换刷扫、吹吸或浮堰收叶。',19,MID)
    txt(45,1023,'土面模式停刷，较重砂石可落入沉砂盒，叶片随气流入仓。',19,MID)
    txt(45,1067,'创新方法说明',20,COPPER,650)
    txt(45,1099,'功能组合：硬地用刷与吸，土面用气流掀叶、负压接叶。',19,MID)
    txt(45,1128,'仿生类比：借鉴鱼鳃分流，浮堰引叶入仓，湖水经筛缝排出。',19,MID)
    txt(45,1157,'功能转移：由岸站水平抽出满仓、送回空仓，减少人工搬抬。',19,MID)
    rule(45,1185,606,1185,LINE,1.5)
    display(43,1234,'前期提出的三个初步问题',32)
    questions=[
        ('落叶持续飘落，怎样减少人工反复清扫？','个人选题　按作业区循环巡扫，满仓后回站换仓。'),
        ('落叶漂到湖心，岸边够不到，怎样打捞？','水面方案　双推进器驱动车体靠近浮叶，浮堰随水面起伏。'),
        ('湿叶满仓后，怎样搬运并尽快恢复清扫？','回收方案　拉钩沿轨抽出满仓，横移台将空仓送到车尾。'),
    ]
    for i,(question,decision) in enumerate(questions,1):
        yy=1275+65*(i-1)
        latin(45,yy,f'0{i}',20,COPPER)
        txt(89,yy,question,20,INK,620)
        txt(89,yy+23,decision,17,MID)

    # One large section and an independent underside view expose both drainage surfaces.
    rect(641,779,515,634,'#e9e5da')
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
    for label,u,v,tx,ty in [('浮舱',.75,.79,242,1555),('集叶仓',.75,.46,242,1507)]:
        panel_leader(37+202*u,1444+(181-202*605.29/704)/2+202*605.29/704*v,tx-5,ty-5,COPPER)
        txt(tx,ty,label,16,MID)
    txt(43,1618,'整机分解',16,MID,600)
    display(333,1484,'尺寸与材料',31)
    txt(333,1520,'长 × 宽 × 高    2 226 × 2 286 × 1 351 mm',21,INK,550)
    for i,(col,title,finish) in enumerate([('#e6dbca','暖瓷白铝合金外罩','5754-H22 铝板，粉末涂层'),('#363b3c','石墨灰防擦条','EPDM 橡胶，沿两侧布置'),('#bd683d','铜橙检修盖嵌条','颜色标出检修盖的边缘')]):
        xx=333+i*280
        rect(xx,1545,38,12,col)
        txt(xx,1586,title,20,INK,700)
        txt(xx,1611,finish,17,MID)
    footer('01','个人方案  /  岸线湿叶的连续收运')
    txt(339,1671,'设计者',17,MID)
    rule(404,1671,546,1671)
    return save('01_产品与创新')

def shape(path,fill,**attrs):
    return node(svg,'path',d=path,fill=fill,**attrs)

def atlas():
    data=json.loads((HERE/'测距投影.json').read_text())
    x,y,w,h=7,157,672,672*805/1250
    def P(pt):return (x+w*pt[0],y+h*pt[1])
    photo('atlas',x,y,w,h,'xMidYMid meet')
    # Ends of leaders are placed by camera projection of the real windows.
    for name,(tx,ty) in {'左舷':(423,574),'右舷':(436,174),'底部':(47,238),'顶部':(506,355)}.items():
        ax,ay=P(data[name]);edge=tx-5 if tx>ax else tx+53
        node(svg,'path',d=f'M{ax:.1f} {ay:.1f} L{edge:.1f} {ty-5}',fill='none',stroke='#ede4ce',stroke_width=1.3)
        node(svg,'circle',cx=ax,cy=ay,r=4,fill='#213b36',stroke='#fff1cc',stroke_width=1.4)
        txt(tx,ty,name,16,WHITE,500)
    rule(714,174,714,558,'#658076',1)
    for yy,t,l1,l2 in [(194,'八向水平测距','顶部测距环朝前后、左右及四个斜向。','上下独立测头补充垂直方向。'),
                        (331,'步道避障','前视双目估算障碍距离，侧舷超声波','补测近障，主机据此调整行驶路线。'),
                        (463,'水面避障','反光、水波会降低双目与光学测距的','可信度；近障无法确认时减推、停收。')]:
        txt(746,yy,t,25,'#f2dcc0',650)
        txt(746,yy+39,l1,19,'#e1ece3');txt(746,yy+69,l2,19,'#e1ece3')
    rule(746,556,782,556,'#86d9c5',2)
    txt(791,562,'测距环',16,WHITE)
    rule(902,556,938,556,'#ffac70',2)
    txt(947,562,'前向双目',16,WHITE)
    txt(44,601,'车头朝左。光域表示名义朝向；前视相机与颈部测头的下缘受车身局部遮挡。',16,'#d9e6da')

def engineering():
    global svg
    svg=sheet()
    rect(0,0,W,H,PAPER)
    rect(0,0,1200,615,'#173331')
    latin(43,46,'YEXUN   /   PERCEPTION & RECOVERY',16,'#dfb18c')
    display(40,121,'车身周围的感知范围',57,WHITE)
    txt(1155,109,'传感器安装位与名义视场',20,'#d9e6da',400,True)
    atlas()
    # Equipment photography takes the full left column. The right-hand notes
    # align with the station service interface, independently of the header.
    photo('station',0,615,693,390)
    shape('M651 615H1200V1005H608Z',PAPER)
    display(691,685,'岸边集叶回收站',38)
    txt(694,728,'操作员划定作业区、选定工况，车辆开始巡扫。',19,MID)
    txt(694,760,'满仓后倒入基站，沿低位导轨对正换仓工位。',19,MID)
    photo('rear',683,785,218,166,'xMidYMid meet')
    txt(915,819,'后侧取仓口',22,COPPER,700)
    txt(915,854,'驱动隔离后，维护人员',17,MID)
    txt(915,882,'打开检修盖，从后侧',17,MID)
    txt(915,910,'水平取走满仓。',17,MID)
    txt(685,969,'换仓前须确认入口光幕、站内无人及后盖锁止。',16,MID)
    display(43,1289,'中控、配电与充电',33)
    txt(1151,1286,'几何复核　两仓水平换位，仓口最小平面间距 258 mm。',17,MID,400,True)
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
        txt(x,1335,title,23,INK,680)
        photo(im,x,1346,335,113,'xMidYMid meet')
        txt(x,1491,' → '.join(lines[0]),17,COPPER,550)
        for j,line in enumerate(lines[1:]):txt(x,1522+j*26,line,17,MID)
    rect(0,1000,1200,243,'#e4dfd3')
    for i,(im,title,caption) in enumerate([
        ('pull','抽出满仓','拉钩沿纵轨抽出 1 050 mm。'),
        ('shift','横移换位','双工位托架横移，空仓对正车尾。'),
        ('insert','送回空仓','推仓入车，确认箱锁后才可充电。')]):
        x=20+i*396
        photo(im,x,1004,370,147)
        latin(x+12,1188,'0'+str(i+1),17,COPPER)
        txt(x+56,1188,title,25,INK,700)
        txt(x+12,1222,caption,17,MID)
    txt(45,1616,'验证范围　模型已检查水平换位与名义视场。湿叶负载、光幕停机距离、充电功率及温升待样机试验。',16,MID)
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
