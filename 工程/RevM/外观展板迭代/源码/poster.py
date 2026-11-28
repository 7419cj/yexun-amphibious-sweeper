"""Editable A3 plates using embedded Cycles photos and master-derived vector projections."""
from pathlib import Path
import base64,json,re,subprocess,math
from xml.sax.saxutils import escape
import fitz
R=Path(__file__).resolve().parents[1];M=R.parent;D=R/'展板';D.mkdir(exist_ok=True);C=R/'_cache';C.mkdir(exist_ok=True)
import sys
proof='--proof' in sys.argv
paper='#f6f0e4';ink='#182828';dark='#102020';rust='#aa542f';orange='#ff9c60';teal='#336e6b';hair='#c4b7a5';muted='#536261'
def rect(x,y,w,h,col):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{col}"/>')
def path(d,fill='none',stroke='none',size=1.6):s.append(f'<path d="{d}" stroke="{stroke}" fill="{fill}" stroke-width="{size}" stroke-linejoin="round"/>')
def txt(x,y,t,fs,co=ink,weight=400,font='Noto Sans CJK SC',anchor='start',ls=0):
    s.append(f'<text x="{x}" y="{y}" fill="{co}" font-family="{font}" font-size="{fs}" font-weight="{weight}" text-anchor="{anchor}" letter-spacing="{ls}">{escape(str(t))}</text>')
def mono(x,y,t,sz=15,col=muted):txt(x,y,t,sz,col,500,'DejaVu Sans Mono')
def rule(x,y,X,Y,color=hair):path(f'M{x} {y}L{X} {Y}',stroke=color,size=1.5)
def dot(x,y,c):s.append(f'<circle cx="{x}" cy="{y}" r="4.1" fill="{c}" stroke="{paper}" stroke-width="1.2"/>')
def jpg(n):
    a=R/'渲染'/(n+'.jpg')
    if proof and not a.exists():
        a=R/'预览'/(n+'.jpg')
        if not a.exists():a=M/'终图'/(n+'.jpg')
    return a
def photo(n,x,y,w,h,fit='xMidYMid slice',clip=None):
    data=base64.b64encode(jpg(n).read_bytes()).decode()
    if clip:s.append(f'<g clip-path="url(#{clip})">')
    s.append(f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" overflow="hidden"><image width="{w}" height="{h}" preserveAspectRatio="{fit}" xlink:href="data:image/jpeg;base64,{data}"/></svg>')
    if clip:s.append('</g>')
def source(path_,x,y,w,h):
    a=path_.read_text();a=re.sub(r'<svg[^>]*>',lambda m:'<svg x="%s" y="%s" width="%s" height="%s" viewBox="%s">'%(x,y,w,h,re.search(r'viewBox="([^"]+)"',m.group()).group(1)),a,count=1);s.append(a)
def label(x,y,n,t):mono(x,y,n,15,rust);txt(x+43,y,t,22,ink,700)
def foot(no,body):
    rule(45,1638,1155,1638);mono(45,1670,'YEXUN   M.2',15,ink);txt(225,1670,body,15,muted);mono(1100,1670,no+'/02',15,ink)
def save(name):
    file=D/(name+'.svg');file.write_text(''.join(s)+'</svg>')
    subprocess.run(['inkscape',str(file),'--export-filename='+str(C/(name+'.pdf'))],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
def defs():
    return ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="297mm" height="420mm" viewBox="0 0 1200 1697"><defs><linearGradient id="metal" x1="0%" y1="80%" x2="100%" y2="10%"><stop offset="0" stop-color="#725447"/><stop offset=".33" stop-color="#e1c6a4"/><stop offset=".47" stop-color="#fcf2df"/><stop offset=".57" stop-color="#9f806a"/><stop offset=".8" stop-color="#dad1bd"/><stop offset="1" stop-color="#704930"/></linearGradient><clipPath id="work"><path d="M40 1024H613L558 1261H40Z"/></clipPath><clipPath id="lake"><path d="M628 1024H1160V1261H573Z"/></clipPath></defs>']
s=defs();rect(0,0,1200,1697,paper);rect(0,0,1200,855,dark)
mono(50,42,'YEXUN   /   AMPHIBIOUS LEAF SWEEPER',17,'#d1d5c9')
txt(1150,42,'水陆清扫系统  /  外观设计',16,'#dadfd5',500,anchor='end')
rule(49,57,1153,57,'#4c5a55')
txt(41,187,'叶巡',133,'#fff3e2',850,'Noto Sans CJK SC',ls=-7)
txt(361,135,'水陆两栖落叶清扫机',52,'#fff3df',700);txt(364,183,'隐藏滚刷　／　尾部浮堰　／　自主岸站',24,'#ccd4c7')
mono(1044,154,'M.2',40,orange)
photo('studio',0,207,1200,613,fit='xMidYMid slice')
# A folded sheet edge echoes the product guard; a single directional cut links the image to the facts.
path('M0 812L802 812L1018 755L1200 755V768H1020L802 827H0Z','url(#metal)')
path('M0 827L804 827L1023 769L1200 769V855H0Z',dark)
txt(1152,820,'铝合金外罩 · 暖瓷白粉末涂层',18,'#f3e8d6',500,anchor='end')
for idx,(x,number,tag,caption) in enumerate([(46,'18—42','mm','导流板调隙，缓解湿叶团堵刷。'),(442,'5','mm','侧底筛缝排水，整叶留在箱内。'),(817,'120','°','湿叶箱由岸站翻转倾卸。')]):
    txt(x,933,number,63,ink,650,'DejaVu Sans');offset=[242,49,135][idx];mono(x+offset,931,tag,22,rust)
    txt(x+2,973,caption,19,muted)
for x in (409,783):rule(x,882,x,971)
photo('lakeside',40,1024,573,237,clip='work');photo('water',573,1024,587,237,clip='lake')
txt(45,1297,'岸线步道',26,ink,700);txt(174,1295,'整叶由滚刷提升，碎叶由侧吸补拾。',18,muted)
txt(611,1297,'水面迎叶',26,ink,700);txt(741,1295,'尾部进料，浮堰随水面起伏。',18,muted)
rule(45,1324,1155,1324)
source(R/'图解/外罩形态线稿.svg',13,1333,434,280)
txt(455,1380,'前罩与侧舷',30,ink,700)
txt(455,1422,'左右护片沿前罩折回，',20,muted)
txt(455,1454,'在传感器窗口上方收边。',20,muted)
mono(456,1501,'CMF   /   SURFACE FINISH',14,teal)
photo('deck_detail',805,1349,350,154)
txt(805,1526,'顶部检修罩 · 铜橙嵌件',15,muted)
for i,(c,t,process) in enumerate([('#e6dbca','暖瓷白','粉末涂层'),('#363b3c','石墨灰','防擦护面'),('#bd683d','铜橙','边缘识别')]):
    x=455+i*246;rect(x,1546,202,13,c);txt(x,1596,t,21,ink,650);txt(x+81,1596,process,16,muted)
foot('01','外罩线稿来自总装轮廓与表面法线。展板数字沿用项目设计基线。')
save('01_岸水与形态')
s=defs();rect(0,0,1200,1697,paper)
rect(0,0,1200,165,dark);mono(48,39,'YEXUN   /   MECHANICAL SYSTEM',16,'#c0c9c1')
txt(44,124,'分舱底盘与自主岸站',60,'#fff4e3',750)
txt(1148,119,'装配 · 感知 · 卸料',22,'#edc6a9',500,anchor='end');path('M833 159H944L1035 140H1200V148H1036L947 165H833Z','url(#metal)')
# Keep native raster aspect, so the projected part centres are also the correct leader origins.
bx,by,bw=47,236,726;bh=bw*(int(1840*.86)/1840);photo('exploded',bx,by,bw,bh)
label(45,214,'01','总装分层')
points=json.loads((C/'爆炸图引线.json').read_text())
targets={'测距冠':(555,270),'检修中罩':(67,393),'湿叶筛箱':(614,533),'内置浮舱':(616,765),'滚刷轴':(64,718)}
for name,(x,y) in targets.items():
    uv=points[name];ax=bx+bw*uv[0];ay=by+bh*uv[1]
    right=x>ax;tip=x-7 if right else x+len(name)*18+6
    # A small paper-backed tag sits off its part to keep the real component visible.
    path(f'M{ax} {ay}L{(ax+tip)/2:.1f} {y-6}H{tip}',stroke='#765b46',size=1.6);dot(ax,ay,rust)
    rect(x-4,y-23,len(name)*18+10,28,'#f5efe3');txt(x,y-2,name,17,ink,600)
txt(49,885,'可排水外罩与密封浮舱分层布置。',20,ink,550)
rule(799,193,799,888)
label(825,214,'02','轮端与配电')
photo('wheel',827,242,323,194,'xMidYMid meet');txt(829,474,'浸没麦轮',24,ink,700);txt(829,505,'Ø310 mm 包胶滚子独立驱动。',16,muted)
rule(828,533,1151,533)
photo('pdu',827,548,324,181,'xMidYMid meet');txt(829,766,'配电盒与冷板',24,ink,700);txt(829,798,'48 V 级母线保护分支供电。',16,muted)
txt(829,841,'强弱电分槽，功率级贴冷板。',16,muted)
rule(46,913,1155,913);label(46,955,'03','车架与感知')
photo('frame',44,978,255,174,'xMidYMid meet')
source(R/'图解/感知俯视图.svg',300,976,352,179)
txt(47,1177,'双腹板横臂',18,ink,650);txt(323,1177,'名义视场俯视图',18,ink,650)
txt(674,995,'母线与硬线急停',22,ink,650)
for x,w,t in [(676,78,'电池'),(782,114,'近端熔断'),(926,98,'主触点'),(1054,98,'驱动器')]:
    rect(x,1014,w,35,'#e4e4d9');txt(x+w/2,1038,t,16,ink,500,anchor='middle')
for a,z in [(754,782),(896,926),(1024,1054)]:rule(a,1031,z,1031,teal)
path('M910 1031V1066H1039V1031',stroke=rust);rect(930,1053,90,24,paper);txt(975,1070,'继电器＋预充',13,rust,500,anchor='middle')
txt(675,1104,'急停与进水信号可撤销驱动许可。',17,muted)
rule(676,1121,1150,1121)
txt(676,1156,'光学下缘有遮挡，反光水面需降级。',17,muted)
rect(0,1211,1200,392,dark);mono(47,1250,'04    DOCKING SEQUENCE',17,orange);txt(45,1301,'驻车、抽箱、翻转',38,'#f7efdf',700)
txt(1151,1295,'靠镜侧围护在动作视图中隐去。',17,'#d5d9c9',500,anchor='end')
motion=json.loads((C/'dock_projection.json').read_text())
for i,(n,t,q) in enumerate([('lock','驻车对位','面隙 19.50 mm'),('withdraw','水平抽箱','行程 1 050 mm'),('tip','转轴倾卸','转角 120°')]):
    x=46+i*377;photo(n,x,1322,353,163,'xMidYMid meet')
    sc=163/.47;origin=x+(353-sc)/2
    trail=[(origin+u*sc,1322+v*163) for u,v in motion[n]]
    trail=[v for j,v in enumerate(trail) if j==0 or math.dist(trail[j-1],v)>.05]
    if len(trail)>1:
        pathdata='M'+'L'.join(f'{xx:.1f} {yy:.1f}' for xx,yy in trail);path(pathdata,stroke='#f8eddd',size=5);path(pathdata,stroke=rust,size=2.4)
        ex,ey=trail[-1];px,py=trail[-2];angle=math.atan2(ey-py,ex-px)
        path('M'+'L'.join(f'{xx:.1f} {yy:.1f}' for xx,yy in [(ex,ey),(ex-8*math.cos(angle-.49),ey-8*math.sin(angle-.49)),(ex-8*math.cos(angle+.49),ey-8*math.sin(angle+.49))])+'Z',rust)
    else:dot(*trail[0],rust)
    txt(x,1528,t,22,'#faf0de',680);txt(x,1566,q,18,'#efad7a')
foot('02','设计评审用图。浮稳、吊装、水密、湿坡制动与满载卸料的使用边界见工程记录。')
save('02_装配与岸站')
book=fitz.open()
for n in ('01_岸水与形态','02_装配与岸站'):
    with fitz.open(C/(n+'.pdf')) as p:book.insert_pdf(p)
book.set_metadata({'title':'叶巡｜岸水与形态 · 装配与岸站','author':'叶巡项目'})
book.save(D/'Yexun_M2_A3.pdf',garbage=4,deflate=True)
for i,p in enumerate(book):
    p.get_pixmap(matrix=fitz.Matrix(1.18,1.18)).save(str(D/f'A3_{i+1}.jpg'))
