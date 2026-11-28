"""Two A3 print plates. Rendered views are embedded for portable, editable SVG."""
from pathlib import Path
from xml.sax.saxutils import escape
import base64,json,subprocess,fitz,re
from PIL import Image
M=Path(__file__).resolve().parents[1];D=M/'展板';D.mkdir(exist_ok=True);R=M/'终图'
W,H=1200,1697;paper='#f8f3e9';ink='#25262d';secondary='#57565a';rust='#ad4e2b';teal='#275d65';dim='#cbbfb0';pale='#ece4d7'
def rect(x,y,w,h,c):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')
def txt(x,y,t,px,col=ink,weight=400,font='Noto Sans CJK SC',anchor='start',spacing=0):
    s.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{font}" font-size="{px}" font-weight="{weight}" letter-spacing="{spacing}" fill="{col}">{escape(str(t))}</text>')
def mono(x,y,t,z=15,c=secondary):txt(x,y,t,z,c,500,'DejaVu Sans Mono')
def line(x,y,X,Y,c=ink,w=1.8):s.append(f'<path d="M{x} {y}L{X} {Y}" fill="none" stroke="{c}" stroke-width="{w}"/>')
def photo(n,x,y,w,h,fit='xMidYMid slice'):
    data=base64.b64encode((R/(n+'.jpg')).read_bytes()).decode()
    s.append(f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" overflow="hidden"><image width="{w}" height="{h}" preserveAspectRatio="{fit}" xlink:href="data:image/jpeg;base64,{data}"/></svg>')
def nested(path,x,y,w,h):
    a=path.read_text();a=re.sub(r'<svg[^>]*>',lambda m: '<svg x="%s" y="%s" width="%s" height="%s" viewBox="%s">'%(x,y,w,h,re.search(r'viewBox="([^"]+)"',m.group()).group(1)),a,count=1);s.append(a)
def head(no,subject):
    rect(0,0,W,H,paper);line(43,57,1157,57);rect(43,30,27,8,rust)
    mono(82,39,'YEXUN  /  AMPHIBIOUS SWEEPER',16,ink);txt(1157,39,subject+'     /     REV M',15,secondary,500,anchor='end')
def footer(no,scope):
    line(43,1626,1157,1626);txt(43,1654,scope,15,secondary);mono(1023,1654,'M   /   '+no,15,ink)
def band(x,y,t,eng):
    rect(x,y-20,5,22,rust);txt(x+16,y,t,23,ink,700);mono(x+17,y+23,eng,13,teal)
def save(n):
    file=D/(n+'.svg');file.write_text(''.join(s)+'</svg>')
    subprocess.run(['inkscape',str(file),'--export-filename='+str(M/'_cache'/(n+'.pdf'))],check=True)
pref='<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="297mm" height="420mm" viewBox="0 0 1200 1697">'
s=[pref];head('01','滨水公共设施设计')
txt(41,175,'叶巡',115,ink,700,'Noto Serif CJK SC');line(334,90,334,169,dim)
txt(365,125,'水陆两栖落叶清扫机',43,ink,700);txt(368,165,'滨水步道、开阔水面与自主卸料岸站',23,secondary)
mono(1005,115,'FIELD',24,rust);mono(1005,146,'SERVICE',24,rust)
photo('hero',0,203,1200,639)
rect(0,842,1200,104,ink)
for xx,key,sub in [(43,'湿叶抱团','隐藏滚刷调隙，解除持续失速。'),(429,'漂叶贴水','尾堰迎叶，侧底筛缝排水。'),(817,'满箱回收','导轨抽箱，岸站独立翻转。')]:
    txt(xx,883,key,25,'#f8efe1',650);txt(xx,919,sub,19,'#d6cbbb')
band(43,999,'水面作业','SURFACE SKIMMING');band(719,999,'内置储备浮力','RESERVE BUOYANCY')
photo('water',43,1042,641,300)
nested(M/'制造接口/浮舱实际纵剖.svg',716,1042,436,157)
txt(719,1226,'闭孔浮材沿两舷分格安装。',21,ink,650)
txt(719,1269,'461.75 L',41,teal,600,'DejaVu Sans');txt(719,1302,'【计算】储备块总几何体积',16,secondary)
txt(719,1333,'完整水密舱的排水体积保持基线。',16,secondary)
band(43,1394,'岸站对接','DOCKING SEQUENCE');txt(1156,1391,'靠镜侧围护隐去，显示实际机构动作。',16,secondary,anchor='end')
for i,(n,title,v) in enumerate([('lock','驻车对位','面隙 19.50 mm'),('withdraw','导轨抽箱','行程 1 050 mm'),('tip','托架翻转','转角 120°')]):
    x=43+i*378;photo(n,x,1432,356,132,'xMidYMid meet');txt(x,1599,title,22,ink,700);txt(x+111,1598,v,18,teal)
footer('01','水面图采用完整浮舱的静水水位。湿叶载荷、波浪与上岸附着仍需实测。');save('01_岸水之间')
s=[pref];head('02','机电系统与设计验证')
txt(43,154,'从进叶口到岸站',68,ink,700,'Noto Serif CJK SC');mono(46,194,'ASSEMBLY   /   SENSING   /   POWER',19,teal)
rect(821,86,335,102,ink);txt(846,127,'湿区与干舱分设',26,paper,650);txt(846,164,'承力、浮力与动力分别校核。',17,'#dcd1bf')
photo('exploded',43,212,752,453,'xMidYMid meet');line(814,223,814,695,dim)
band(841,256,'分层总装','ASSEMBLY STUDY')
for i,(a,b) in enumerate([('金属外罩','前唇、检修带、尾罩分件成形。'),('独立浮舱','进排水夹层与密封隔舱分开。'),('作业链','滚刷、挡板带与筛箱连续输送。'),('承力车架','轮端载荷经横臂传回纵梁。')]):
    y=332+i*89;rect(841,y-17,10,10,(rust,teal,secondary,ink)[i]);txt(865,y,a,23,ink,650);txt(864,y+31,b,17,secondary)
txt(43,681,'同一总装沿装配方向展开，零件保留原始安装坐标。',18,secondary)
line(43,712,1157,712,dim)
for i,(n,title,sub,v) in enumerate([('pdu','配电与冷板','驱动器经冷板向外壳传热。','【选型】冷板厚 6 mm'),('frame','车架与支臂','双腹板分散横臂根部弯曲载荷。','【计算】端部位移 0.121 mm'),('wheel','浸没麦轮','独立驱动轮设泥唇和双列支承。','基线轮径 Ø310 mm')]):
    x=43+i*378;photo(n,x,737,356,199,'xMidYMid meet');txt(x,976,title,26,ink,700);txt(x,1010,sub,18,secondary);txt(x,1045,v,18,teal,550)
line(43,1072,1157,1072,dim)
band(43,1120,'陆水感知','PERCEPTION ENVELOPE');band(620,1120,'动力与安全回路','POWER DISTRIBUTION')
photo('fov',43,1163,320,264,'xMidYMid meet')
import math
cx,cy=463,1286
for j in range(8):
    angle=j*math.pi/4
    edge=[(cx+85*math.cos(angle+d),cy+85*math.sin(angle+d)) for d in (-.166,0,.166)]
    points=' '.join(f'{x:.1f},{y:.1f}' for x,y in [(cx,cy)]+edge)
    s.append('<polygon points="'+points+'" fill="#d4ded4" stroke="#497777" stroke-width="1.5"/>')
s.append(f'<circle cx="{cx}" cy="{cy}" r="15" fill="#33484e"/>')
txt(cx,1406,'八向水平投影',15,teal,500,anchor='middle')
txt(cx,1434,'上下探头独立安装',14,secondary,400,anchor='middle')
txt(43,1477,'十向测距与前向双目协同。',24,ink,650);txt(43,1511,'基线 10 向　/　前视下缘受外罩与支架遮挡。',17,secondary)
def node(x,y,w,text):
    rect(x,y,w,40,pale);txt(x+w/2,y+27,text,16,ink,550,anchor='middle')
node(619,1171,133,'电池 / BMS');node(777,1171,154,'总熔断 / 断开');node(958,1171,199,'主接触器 / 预充')
line(752,1191,777,1191);line(931,1191,958,1191);line(1057,1211,1057,1243);line(670,1243,1057,1243)
for x,width,nm in [(621,142,'牵引 / 作业'),(789,146,'降压 / 推进'),(964,193,'隔离控制 / PoE')]:
    line(x+width/2,1243,x+width/2,1272);node(x,1272,width,nm)
txt(620,1362,'独立硬线撤销驱动许可。',23,ink,650);txt(620,1399,'48 V 级母线　/　急停、进水、绝缘与门锁反馈。',17,secondary)
line(620,1434,1156,1434,dim)
txt(620,1477,'表面净距逐姿态检查。',24,ink,650)
import csv
rows=list(csv.DictReader((M/'工程验证/名义装配间隙.csv').open(encoding='utf-8-sig')))
txt(620,1511,'【计算】'+str(len(rows))+' 组测对　/　刚体名义几何与离散姿态。',17,secondary)
rect(43,1544,1114,59,ink);txt(60,1582,'验证范围',20,paper,650);txt(183,1581,'单臂线弹性、静水力、机构采样与软件回放；整机耐浸、制动及带载卸料待试验。',18,'#ded4c6')
footer('02','工程图、计算边界、原始参数与试制选型记录随 RevM 工程交付。');save('02_机电与感知')
book=fitz.open()
for n in ('01_岸水之间','02_机电与感知'):
    p=fitz.open(M/'_cache'/(n+'.pdf'));book.insert_pdf(p);p.close()
book.set_metadata({'title':'叶巡｜水陆两栖落叶清扫机 · Rev M','author':'叶巡项目'})
book.save(D/'叶巡_RevM_A3.pdf',garbage=4,deflate=True)
for i,p in enumerate(book):
    pix=p.get_pixmap(matrix=fitz.Matrix(1,1));pix.save(str(D/f'A3_{i+1}.jpg'))
