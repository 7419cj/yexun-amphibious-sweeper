from pathlib import Path
from html import escape
from PIL import Image
import json,csv,io,base64,subprocess,math
p=Path(__file__).resolve().parents[1];f=p.parent/'RevF/release';a=p/'assets';out=p.parent/'shared/downloads'
black='#0b1016';panel='#141d25';silver='#e2ebea';gray='#aebdc4';orange='#ff743c';ice='#83e7e5';grid='#354653'
def t(x,y,v,size=18,fill=silver,weight=400,font='Noto Sans CJK SC',align='start'):
 b.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-family="{font}" font-weight="{weight}" font-size="{size}" fill="{fill}">{escape(str(v))}</text>')
def en(x,y,v,size=16,col=ice):t(x,y,v,size,col,500,'DejaVu Sans Mono')
def line(x,y,X,Y,c=grid,sw=1):
 b.append(f'<path d="M{x} {y}L{X} {Y}" fill="none" stroke="{c}" stroke-width="{sw}"/>')
def rect(x,y,w,h,col):b.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{col}"/>')
def path(d,fill,stroke='none',sw=1):b.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def lines(x,y,arr,size=18,dy=28,col=gray):
 for i,st in enumerate(arr):t(x,y+i*dy,st,size,col)
def pic(file,x,y,w,h,cover=False,trim=False):
 im=Image.open(file)
 if trim and 'A'in im.getbands(): im=im.crop(im.getchannel('A').getbbox())
 bb=io.BytesIO();fmt='png' if 'A'in im.getbands() else 'jpeg'; im.save(bb,fmt,quality=91)
 asp='slice' if cover else 'meet'
 b.append(f'<svg x="{x}" y="{y}" width="{w}" height="{h}" overflow="hidden"><image width="{w}" height="{h}" preserveAspectRatio="xMidYMid {asp}" xlink:href="data:image/{fmt};base64,{base64.b64encode(bb.getvalue()).decode()}"/></svg>')
def start():
 global b
 b=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="297mm" height="420mm" viewBox="0 0 1200 1697"><defs><linearGradient id="metal" x1="0" y1="1" x2="1" y2="0"><stop stop-color="#303c45"/><stop offset=".35" stop-color="#8f9da3"/><stop offset=".46" stop-color="#eaf1ec"/><stop offset=".55" stop-color="#5e737e"/><stop offset=".8" stop-color="#b3c2c4"/><stop offset="1" stop-color="#3c4b57"/></linearGradient><linearGradient id="stage" x1="0" x2="1" y1="1" y2="0"><stop stop-color="#192a33"/><stop offset=".54" stop-color="#35434e"/><stop offset="1" stop-color="#0d171f"/></linearGradient><pattern id="weave" width="15" height="15" patternUnits="userSpaceOnUse"><path d="M0 15L15 0" stroke="#adc9d5" opacity=".14" stroke-width=".7"/></pattern></defs>']
 rect(0,0,1200,1697,black)
def save(name):
 file=p/'design'/(name+'.svg');file.write_text(''.join(b)+'</svg>')
 subprocess.run(['inkscape',str(file),'--export-type=pdf','--export-filename='+str(file.with_suffix('.pdf'))],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
def footer(l,r):
 line(42,1636,1158,1636);en(42,1670,l,14,gray);t(1158,1670,r,15,gray,450,align='end')
start()
en(42,54,'Y E X U N    /    AMPHIBIOUS ROBOTICS',19);t(1156,54,'南京农业大学工学院  ·  创新方法论课程设计',17,gray,450,align='end')
line(42,78,1157,78)
t(34,215,'叶巡',138,silver,900)
t(358,145,'水陆两栖',34,orange,700);t(355,211,'落叶清扫机器人',59,silver,750)
en(920,137,'LAND  /  WATER',17);en(920,170,'VISION GUIDED',17);en(920,203,'REVISION  G',17,gray)
path('M0 338 L1200 228 L1200 785 L0 904Z','url(#stage)');path('M0 338 L1200 228 L1200 785 L0 904Z','url(#weave)')
# Complementary clips use one camera transform. The exposed section really is underneath.
tear='693,229 636,369 644,397 594,464 608,485 552,549 560,580 492,674 507,682 436,826 397,896'
b.append('<defs><clipPath id="left"><polygon points="0,226 '+tear+' 0,908"/></clipPath><clipPath id="right"><polygon points="'+tear+' 1200,903 1200,226"/></clipPath></defs>')
for img,clip in [('shell','left'),('reveal','right')]:
 b.append(f'<g clip-path="url(#{clip})">');pic(a/(img+'.png'),-1,224,1192,662);b.append('</g>')
path('M693 229L636 369L644 397L594 464L608 485L552 549L560 580L492 674L507 682L436 826L397 896L452 822L517 680L504 672L570 579L563 552L622 483L606 464L657 395L647 367Z','url(#metal)')
path('M693 229L636 369L644 397L594 464L608 485L552 549L560 580L492 674L507 682L436 826','none',orange,2)
en(43,345,'SHELL  /  01',15,silver);t(43,378,'连续金属外壳',20,silver,650)
en(959,704,'SECTION  /  02',15,ice);t(959,738,'双舷六格水密舱',19,silver,600)
path('M950 709L888 709L840 674','none',ice,1.4)
path('M0 903L1200 784L1200 793L0 913Z',orange)
en(42,956,'01    COLLECTION',17,orange);t(42,1003,'同一台车，怎样把叶子送回岸上？',37,silver,700)
cards=[(42,'路缘碎叶','双边刷藏于底部，向中间汇叶。','大叶随挡板带上行，碎叶由侧吸口补收。'),(441,'水面湿叶','车尾浮堰随水位摆动。仿鱼鳃分流，','叶留在箱内，水经 5 mm 侧筛和底筛流出。'),(833,'满箱回站','岸站锁车后抽箱 1 050 mm、翻倒 120°。','集污箱回位、沥水和对位确认后无线充电。')]
for x,hd,tx1,tx2 in cards:
 line(x,1040,min(x+348,1158),1040,grid,2);t(x,1087,hd,25,ice,650);lines(x,1121,[tx1,tx2],15,25)
pic(f/'internal.png',36,1188,371,216,False,True);pic(f/'water.png',430,1186,362,214,True);pic(f/'dump.png',817,1203,341,185,False,True)
line(42,1428,1158,1428);pic(a/'side.png',44,1466,181,103,False,True);pic(a/'front.png',244,1466,171,103,False,True)
t(43,1600,'车身侧视',14,gray);t(248,1600,'正视',14,gray)
en(472,1480,'CHASSIS  /  CMF',15,orange)
lines(472,1520,['2 226 × 2 286 × 1 310 mm','Ø310 mm 橡胶舵轮，圆角金属外罩。'],16,27)
en(839,1480,'HYDROSTATICS',15,orange);lines(839,1520,['520 kg 静水偏载算例','横倾 1.44°，低舷舱顶余量 161 mm。'],16,27)
footer('YEXUN   /   PRODUCT & MECHANISM   /   01','个人方案  ·  鳃耙仿生与扫吸组合');save('Board1')
start()
en(42,54,'Y E X U N    /    MACHINE VISION',19);t(1158,54,'陆地前视  ·  岸站路标  ·  台架执行',17,gray,align='end');line(42,78,1158,78)
t(38,165,'它看见了什么？',73,silver,850);t(43,212,'同一条感知链里，识别结果决定清扫请求能否下发。',24,gray,450)
# Wide actual output and original inset; all overlays originate in app.
pic(p/'checks/avenue_overlay.jpg',42,249,760,432,True)
rect(58,263,180,35,black);en(68,287,'01  /  PATH MASK',15,ice)
pic(a/'avenue.jpg',830,249,329,181,True);en(831,463,'RGB    /    RAW FRAME',15,gray)
t(829,514,'从像素找路',29,silver,700);lines(830,551,['青色为与近端连通的道路，','折线取自各行可通行区中点。','橙色为路内暖色叶片候选。'],17,29)
en(830,659,'8  CENTER SAMPLES',19,ice)
line(42,709,1157,709)
for x,number,title,img,cap in [(42,'02','落叶近景','leaf_detail','颜色与轮廓筛选。中央红叶有匹配，'),(424,'03','前方有人','person_overlay','实拍人物触发语义障碍判断。'),(805,'04','岸站路标','tag_overlay','透视测试图读出 36h11 / ID 7。')]:
 en(x,748,number+'  /  VISION',15,orange);t(x,791,title,30,silver,700)
 if img=='person_overlay':
  rect(x,817,350,174,panel);pic(p/'checks'/(img+'.jpg'),x,817,350,174,True)
 else:pic(p/'checks'/(img+'.jpg'),x,817,350,174,True)
 t(x,1027,cap,15,gray)
for x,l in [(42,'仍有额外候选，不能逐片计数。'),(424,'测试测距输入下，输出停车。'),(805,'输出停靠请求，等待岸站互锁。')]:t(x,1052,l,15,gray)
path('M0 1090L1200 1069L1200 1076L0 1097Z',orange)
en(42,1141,'05  /  CONTROL',15,orange);t(42,1186,'看路、绕行、停机',32,silver,720)
route=list(csv.DictReader((p/'planning/navigation.csv').open()))
xx=52;yy=1216;ww=510;hh=232;rect(xx,yy,ww,hh,panel)
def pos(x,y):return (xx+13+x*(ww-26)/24,yy+hh-9-y*(hh-20)/14)
for x in range(0,25,2):
 u,v=pos(x,0);U,V=pos(x,14);line(u,v,U,V,'#243541')
for y in range(0,15,2):
 u,v=pos(0,y);U,V=pos(24,y);line(u,v,U,V,'#243541')
for x,y,X,Y in [(10,5,13,8),(17,2.5,18,3.5)]:
 u,v=pos(x,Y);U,V=pos(X,y);rect(u,v,U-u,V-v,orange)
pts=[pos(float(r['x_m']),float(r['y_m'])) for r in route[::4]]
path('M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in pts),'none',ice,1.5)
t(49,1481,'理想地图回放  /  平行清扫线遇新增障碍后用 A* 重规划',15,gray)
pic(a/'camera.png',590,1184,237,183,False,True)
en(842,1220,'OAK-D PRO PoE',19,ice);lines(842,1254,['厂家壳体 STEP，75 mm 双 M4 孔距。','双目生成深度，彩色帧送入分割模型。'],15,27)
line(592,1374,1158,1374);lines(591,1415,['超声距离与双目深度共同参与停车判断。','数据失效就撤销台架使能，按住使能键才允许运转。'],17,28)
rect(42,1520,1116,91,'#1f303a')
en(62,1553,'RGB + DEPTH',18,ice);en(295,1553,'LAND / TAG',18,ice);en(537,1553,'RANGE GATE',18,ice);en(852,1553,'PICO / PWM',18,orange)
for x in [240,487,794]:path(f'M{x} 1548h24m-6 -4l6 4l-6 4','none',gray,1.4)
t(62,1588,'照片回放与串口测试已运行。520 kg 整机的制动距离、水面识别和实地导航待样机验证。',17,silver)
footer('YEXUN   /   PERCEPTION & CONTROL   /   02','近景图 AmyBautz / CC BY-SA 3.0，已加识别轮廓');save('Board2')
subprocess.run(['pdfunite',str(p/'design/Board1.pdf'),str(p/'design/Board2.pdf'),str(out/'Yexun_G_A3.pdf')],check=True)
