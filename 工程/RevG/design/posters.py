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
lines(472,1520,['车宽 2 286 mm，高 1 353 mm','Ø310 mm 橡胶舵轮，圆角金属外罩。'],16,27)
en(839,1480,'HYDROSTATICS',15,orange);lines(839,1520,['520 kg 静水偏载算例','横倾 1.44°，低舷舱顶余量 161 mm。'],16,27)
footer('YEXUN   /   PRODUCT & MECHANISM   /   01','个人方案  ·  鳃耙仿生与扫吸组合');save('Board1')
start()
en(42,53,'Y E X U N    /    PERCEPTION & MOTION',18);t(1158,53,'陆地前视   /   十向测距   /   滚刷防堵',17,gray,align='end')
line(42,77,1158,77);t(36,164,'看路，测距，调间隙。',69,silver,800)
t(42,209,'真实相片的识别输出，与执行机构的动作逐项对应。',23,gray)
en(42,257,'01 / SEMANTIC PATH',16,ice);en(625,257,'02 / STEREO DEPTH',16,orange)
pic(p/'checks/avenue_overlay.jpg',42,275,546,283,True)
pic(p/'checks/depth_map.jpg',625,275,533,283,True)
pic(p/'checks/stereo_left.jpg',638,288,129,80,True)
t(42,599,'路面在哪里？',27,silver,700);t(624,599,'前方有多远？',27,silver,700)
lines(42,633,['青色为连通路面，折线是可通行区中心。','暖色小轮廓是路内叶片候选。'],16,27)
lines(625,633,['公开实拍双目样本。白框区域估计 2.390 m，','参考值 2.392 m；灰黑区表示未取得有效视差。'],16,27)
line(42,694,1158,694)
for x,hd,img,caption in [(42,'叶片轮廓','leaf_detail','中央红叶匹配，也出现额外候选。'),(424,'行人避障','person_overlay','图像检测到行人，测试工况输出停车。'),(805,'岸站路标','tag_overlay','透视测试图读出 ID 7，请求停车对位。')]:
 t(x,738,hd,24,ice,650);pic(p/'checks'/(img+'.jpg'),x,762,350,160,True);t(x,957,caption,15,gray)
path('M0 999L1200 978L1200 985L0 1006Z',orange)
en(42,1046,'03 / TEN RANGES',16,orange);en(643,1046,'04 / JAM RECOVERY',16,orange)
t(42,1092,'八向环视，加上、下测距',28,silver,700);t(643,1092,'湿叶卡住时，喉口让开',28,silver,700)
# Mini map of the ten independent directions. Positions reflect the physical heads.
cx,cy=169,1228
for text_,dx,dy in [('前',0,-1),('左前',-.70,-.70),('左',-1,0),('左后',-.70,.70),('后',0,1),('右后',.70,.70),('右',1,0),('右前',.70,-.70)]:
 x,y=cx+dx*102,cy+dy*100
 line(cx+dx*31,cy+dy*31,cx+dx*71,cy+dy*68,ice,2)
 t(x,y+5,text_,15,silver,500,align='middle')
b.append(f'<circle cx="{cx}" cy="{cy}" r="26" fill="{panel}" stroke="{ice}" stroke-width="2"/>')
t(cx,cy+5,'车体',13,ice,500,align='middle')
pic(a/'crown.png',301,1120,279,136,False,True);lines(296,1291,['上测净空，下看地面落差。','无回波、数据过期均撤销运动请求。'],15,25)
line(602,1109,602,1350)
pic(a/'jaw.png',646,1119,488,179,False,True)
t(645,1333,'滚刷冠顶到导流板',16,gray);en(858,1333,'18 mm  >  42 mm',23,ice)
line(42,1373,1158,1373)
en(42,1420,'05 / COVERAGE',15,ice);t(42,1459,'地图 A* 重规划',22,silver,600)
route=list(csv.DictReader((p/'planning/navigation.csv').open()));xx,yy,ww,hh=42,1476,298,123;rect(xx,yy,ww,hh,panel)
def pos(x,y):return (xx+5+x*(ww-10)/24,yy+hh-4-y*(hh-8)/14)
for x,y,X,Y in [(10,5,13,8),(17,2.5,18,3.5)]:
 u,v=pos(x,Y);U,V=pos(X,y);rect(u,v,U-u,V-v,orange)
pts=[pos(float(r['x_m']),float(r['y_m'])) for r in route[::5]]
path('M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in pts),'none',ice,1.15)
en(376,1420,'06 / LOCAL INTERLOCK',15,orange);t(376,1459,'电流升高、转速下降',23,silver,650)
lines(376,1495,['滚刷停转 → 推杆开大间隙 → 低速试转。','负载恢复后再闭合；持续卡滞、推杆超时或','位置异常会锁止，等待断电排障。'],16,26)
line(820,1400,820,1598);t(848,1459,'验证范围',23,silver,650)
lines(848,1495,['照片推理、双目对照、','软件联锁与机构三位置已核对。','整车制动、水密与湿叶载荷待实测。'],15,26)
footer('YEXUN   /   DEPTH & ADAPTIVE CLEARANCE   /   02','双目 Middlebury 2014；红叶 AmyBautz / CC BY-SA 3.0，已加轮廓');save('Board2')
subprocess.run(['pdfunite',str(p/'design/Board1.pdf'),str(p/'design/Board2.pdf'),str(out/'Yexun_G_A3.pdf')],check=True)
