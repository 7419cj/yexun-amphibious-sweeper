from pathlib import Path
import base64,io,math,random,json,subprocess
from html import escape
from PIL import Image
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
import numpy as np
P=Path(__file__).resolve().parent;G=P.parent/'RevG';A=G/'assets';C=G/'checks';F=P.parent/'RevF/release';out=P.parent/'shared/downloads'
ink='#223d37';dark='#173a34';sage='#537269';soft='#77877a';rust='#aa4d2b';deep='#1e5149';light='#e9edda';hair='#9aa89b';paper='#f4f0e4';serif='Noto Serif CJK SC';sans='Noto Sans CJK SC';mono='DejaVu Sans Mono';ital='Baskerville, Liberation Serif'
font=TTFont(P/'research/brush.ttf');cmap=font.getBestCmap();glyph=font.getGlyphSet();units=font['head'].unitsPerEm
def txt(x,y,v,sz=18,c=ink,wt=400,f=sans,end='start',it=False):
 b.append(f'<text x="{x}" y="{y}" font-family="{f}" font-size="{sz}" font-weight="{wt}" text-anchor="{end}" fill="{c}"'+(' font-style="italic"' if it else '')+'>'+escape(str(v))+'</text>')
def note(x,y,v,sz=28,c=rust,angle=0):
 b.append(f'<g transform="translate({x} {y}) rotate({angle}) scale({sz/units} {-sz/units})" fill="{c}">')
 px=0
 for ch in v:
  g=cmap.get(ord(ch)); 
  if not g:raise KeyError(ch)
  pen=SVGPathPen(glyph);glyph[g].draw(pen);b.append(f'<path transform="translate({px} 0)" d="{pen.getCommands()}"/>');px+=font['hmtx'][g][0]
 b.append('</g>')
def line(x,y,X,Y,col=hair,w=.8):b.append(f'<path d="M{x},{y}L{X},{Y}" stroke="{col}" stroke-width="{w}" fill="none"/>')
def d(st,fill='none',col='none',w=1,attr=''):b.append(f'<path d="{st}" fill="{fill}" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {attr}/>')
def rect(x,y,w,h,fill):b.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>')
def circ(x,y,r,fill,col='none',w=1):b.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{col}" stroke-width="{w}"/>')
def lr(x,y,ls,sz=17,dy=27,col=ink):
 for i,s in enumerate(ls):txt(x,y+i*dy,s,sz,col)
def pic(src,x,y,w,h,trim=False,fill=False):
 im=Image.open(src)
 if trim and 'A'in im.getbands():im=im.crop(im.getchannel('A').getbbox())
 bb=io.BytesIO();fm='png' if 'A' in im.getbands() else 'jpeg';im.save(bb,fm,quality=93)
 dat=base64.b64encode(bb.getvalue()).decode();b.append(f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" overflow="hidden"><image width="{w}" height="{h}" preserveAspectRatio="xMidYMid {"slice" if fill else "meet"}" xlink:href="data:image/{fm};base64,{dat}"/></svg>')
def gp(s):b.append('<g '+s+'>')
def eg():b.append('</g>')
def arrow(st,col=rust,w=1.6):
 d(st,'none',col,w,f'marker-end="url(#{("bluearr" if col==deep else "arr")})"')
def small(x,y,v,c=sage):txt(x,y,v,14,c,400,mono)
def leaf(x,y,sc=1,ang=0,fill='#c28046',col='#86522d'):
 gp(f'transform="translate({x} {y}) rotate({ang}) scale({sc})"')
 d('M0 0 C-6 -3 -12 -2 -15 -7 Q-16 -9 -12 -10 C-11 -13 -21 -15 -21 -22 Q-22 -26 -16 -24 C-11 -23 -17 -32 -18 -37 Q-19 -42 -14 -40 C-7 -37 -12 -47 -10 -52 Q-8 -55 -5 -50 Q-2 -53 1 -65 Q7 -57 7 -50 Q12 -52 13 -48 Q14 -42 10 -37 Q21 -42 19 -34 Q19 -28 14 -23 Q25 -26 21 -17 Q17 -12 11 -10 Q18 -8 13 -5 Q8 0 0 0Z',fill,col,1.15)
 d('M-4 15 Q0 5 0 -4 Q3 -31 1 -61','none',col,1.55)
 for i in range(4):
  y1=-8-i*11;sg=(1-i*.12);d(f'M1 {y1+3} Q{-6*sg} {y1-1} {-15*sg} {y1-9} M2 {y1-1} Q{11*sg} {y1-5} {15*sg} {y1-13}','none',col,.8)
 eg()
def start(stk):
 global b
 b=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="297mm" height="420mm" viewBox="0 0 1200 1697"><defs><marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M1 1Q5 3 8 5L1 9" fill="none" stroke="#aa4d2b" stroke-width="1.4"/></marker><marker id="bluearr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1L8 5L1 9" fill="none" stroke="#1e5149" stroke-width="1.4"/></marker><radialGradient id="shade"><stop offset="0" stop-color="#3e483d" stop-opacity=".42"/><stop offset=".57" stop-color="#49564a" stop-opacity=".18"/><stop offset="1" stop-color="#536053" stop-opacity="0"/></radialGradient><linearGradient id="lake" x1="0" y1="1" x2="1" y2="0"><stop stop-color="#cbdbcf"/><stop offset=".54" stop-color="#accbbd"/><stop offset="1" stop-color="#94beb0"/></linearGradient></defs>']
 pic(P/(stk+'.jpg'),0,0,1200,1697,False,True)
def save(n):
 path=P/(n+'.svg');path.write_text(''.join(b)+'</svg>')
 subprocess.run(['inkscape',str(path),'--export-type=pdf','--export-filename='+str(P/(n+'.pdf'))],check=True,stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
def footer(no,a):
 line(52,1636,1149,1636,'#9ba99c')
 txt(54,1670,'叶巡   /   水陆两栖落叶清扫机',15,sage,450)
 txt(600,1670,a,14,sage,400,serif,'middle');small(1072,1670,no)
def topo():
 # Survey lines for the lakeshore, independently stroked rather than a panel surround.
 sh='M 980 -50 C 1003 44 1000 109 924 169 S 815 264 875 314 S 1036 377 1027 457 S 942 548 978 615 S 1092 672 1207 706'
 d(sh+' L1275 729 L1275 -55Z','url(#lake)')
 for i in range(9):
  gp(f'transform="translate({-6*i} {i*2})" opacity="{.57-i*.043}"');d(sh,'none','#6d9488',1.2 if i==0 else .75);eg()
 rng=random.Random(280)
 for i in range(125):
  y=rng.uniform(2,696);x=rng.uniform(1000,1240)
  if y>540 and x<1120:continue
  if 340<y<526 and x<1060:continue
  l=rng.uniform(5,39);d(f'M{x:.1f} {y:.1f} q{l*.48:.1f} -1.6 {l:.1f} -1.2','none','#709c90',.65,'opacity=".52"')
def tree(x,y,r,seed):
 # Plan-view ink canopy on the site drawing.
 rr=random.Random(seed);gp(f'transform="translate({x},{y})"')
 points=[]
 for i in range(84):
  t=i*math.tau/84;rad=r*(.93+.044*math.sin(13*t)+.048*math.sin(5*t)+rr.uniform(-.038,.038))
  points.append((math.cos(t)*rad,math.sin(t)*rad*.84))
 v='M'+' L'.join(f'{u:.1f},{a:.1f}' for u,a in points)+'Z';d(v,'#d9dfc9','#8a9c83',.8)
 for j in range(12):
  t=rr.random()*6.28;u,v=math.cos(t)*r,math.sin(t)*r*.8
  d(f'M{u*.16} {v*.14} Q{u*.46+2} {v*.44-2} {u*.79} {v*.83} m{-u*.24} {-v*.21} l{u*.20-v*.13} {v*.19+u*.11}','none','#8c9f87',.65,'opacity=".7"')
 eg()
start('stock');topo()
for i,(x,y,r) in enumerate([(899,78,29),(860,99,26),(841,65,21),(798,115,16),(827,127,19),(968,332,16),(946,348,14)]):tree(x,y,r,i+10)
small(54,52,'YEXUN   /   AMPHIBIOUS LEAF SWEEPER');txt(1145,52,'创新方法论  ·  工业设计',16,ink,500,sans,'end')
note(45,240,'叶巡',184,ink,-4)
txt(483,147,'水陆两栖',30,sage,500,serif);txt(477,216,'落叶清扫机',57,ink,650,serif)
d('M55 287 Q214 283 336 288','none',rust,2.6)
lr(57,330,['路沿的干叶，湖面的湿叶，满箱后的回收。','让同一台机器从步道驶入湖面，再回到岸站。'],20,34)
# Grounding in the site plan with light survey paving lines.
for xx,yy,X,Y in [(587,477,1240,744),(308,521,1001,823),(88,618,752,898),(271,769,675,552),(475,856,961,598),(831,801,1176,622)]:
 line(xx,yy,X,Y,'#d3d0bb',1)
b.append('<ellipse transform="rotate(-8 748 734)" cx="748" cy="734" rx="427" ry="105" fill="url(#shade)"/>')
pic(A/'shell.png',284,348,871,535,True)
note(58,473,'把浮舱收进壳里',28,rust,-5)
pic(P/'earlier_ink.png',50,505,254,160,True)
txt(63,689,'早期方案  /  两舷浮舱外置',14,sage);arrow('M247 682 Q306 688 338 657')
lr(58,755,['现在从平齐盖板检修。','左右各三格，外壳包住横梁。'],16,27)
small(52,855,'2 226 × 2 286 × 1 353 mm');txt(52,881,'金属外壳  ·  Ø310 mm 橡胶舵轮',15,sage)
leaf(1109,836,.52,66);leaf(1026,869,.34,-68,'#d5a766');leaf(1152,802,.30,106,'#c2ae72')
# A long hand-plotted line carries the eye from the intake to the next diagram.
d('M1190 908 Q1060 894 915 919 T552 928 Q292 906 47 932','none','#8eaa98',1.1)
txt(53,1006,'一片叶子的去向',49,ink,650,serif)
txt(1097,1002,'收集原理',16,sage,500,sans,'end')
pic(P/'open_ink.png',35,1037,543,290,True)
note(61,1072,'扫入车底',23,rust,-5)
arrow('M103 1082 Q55 1185 116 1242')
txt(64,1340,'岸上  /  隐藏边刷汇叶，挡板带把大叶送进箱内。',16,ink)
# A deliberately simplified, authored cross-sectional diagram of the gill screen.
gp('transform="translate(670 1084) rotate(-4)"')
d('M7 56 Q50 57 88 61 L143 101 L242 100 L242 18 L263 15 L265 118 Q264 124 257 124 L139 125 L76 84 L6 79Z','#d8dcd0','#60776b',1.6)
for j in range(7):
 x=211+j*6;d(f'M{x} 52l-4 44','none','#344f46',1.6)
for j in range(3):
 st=43+j*12;d(f'M-25 {st} Q8 {st-3} 38 {st+1} T97 {st+8} Q147 {st+29} 200 {st+19}','none','#7eaba0',1.5)
for j in range(3):arrow(f'M229 {51+j*16} Q277 {48+j*13} {315+j*8} {62+j*18}',deep,1)
leaf(147,74,.45,66);leaf(186,85,.32,108,'#d6a56e');eg()
note(759,1091,'水从鳃缝流走',27,rust,2)
lr(666,1293,['水上  /  湿叶越过浮堰，留在集污箱。','仿鱼鳃分流，水穿过 5 mm 侧筛和底筛。'],17,30)
line(52,1373,1147,1373,'#a2b2a5')
pic(P/'water.png',54,1401,304,178,False,True)
txt(54,1605,'尾部迎叶，浮堰随水摆动。',16,ink)
pic(P/'dock_ink.png',408,1406,260,156,True)
txt(414,1605,'抽箱 1 050 mm，翻倒 120°。',16,ink)
d('M365 1496 Q384 1486 402 1491','none',rust,1.2,'marker-end="url(#arr)"')
txt(741,1443,'回岸以后',32,ink,650,serif)
lr(742,1484,['车体锁定，岸站沿导轨抽出集污箱。','翻倒、复位、沥水，对位确认后无线充电。'],17,30)
txt(744,1581,'水上场景为 CAD 渲染。',14,sage)
footer('01 / 02','产品形态与水陆作业');save('Leaf01')
start('stock2')
small(54,52,'YEXUN   /   PERCEPTION & MECHANISM');txt(1145,52,'创新方法论  ·  工业设计',16,ink,500,sans,'end')
txt(48,173,'卡住时，先停刷。',74,ink,700,serif)
lr(56,232,['湿叶缠进滚刷，电流会上升，转速会下降。','把这两个信号放在一起，才知道什么时候该松开喉口。'],19,31)
# Illustration of a lobed autumn leaf, inspired by drawing a physical observation at the margin.
gp('transform="translate(1002 150) rotate(58)"')
leaf(0,0,1.29,-8,'#e3d1ae','#a68d66');eg()
# Marker underlay traced below the roller's swept body. The assembly ink drawing provides the geometry.
d('M23 528 Q110 456 219 455 Q324 411 465 420 Q587 432 714 503 L665 551 Q711 585 583 615 Q444 667 252 661 Q151 666 37 610 Q11 586 34 566Z','#d4e1d4')
d('M9 553 Q204 425 365 449 Q560 415 699 482','none','#b3cbb8',1.4)
pic(P/'jaw_wash.png',42,327,652,375,True)
note(55,316,'滚刷先停稳',26,rust,-5)
arrow('M131 328 Q65 377 125 517')
txt(55,747,'滚刷与升降导流板  /  依装配模型绘制',15,sage)
# Side section, only the working throat drawn. Scale maintained for the 18/42 gap.
sx,sy,rad=905,657,79
d('M721 609 Q795 623 827 658 M1029 658Q1098 658 1153 634','none','#a7b7a9',1)
d(f'M{sx-rad} {sy} A{rad} {rad} 0 0 1 {sx+rad} {sy} L{sx+rad-8} {sy+8} Q{sx} {sy+19} {sx-rad+8} {sy+8}Z','#c9d6cb','#566e62',1.6)
for j in range(10):
 ang=math.pi*(j+.5)/10;u,v=math.cos(ang),-math.sin(ang);line(sx+u*(rad-11),sy+v*(rad-11),sx+u*(rad-2),sy+v*(rad-2),'#748a7a',2)
# Vertical dimensions drawn at deliberately enlarged scale; the diagram is explicitly schematic.
low,high=546,503
d(f'M809 {low-8} Q905 {low-10} 1007 {low-8} l-2 9 Q903 {low-2} 810 {low+1}Z','#d9ddca','#47695a',1.8)
d(f'M810 {high-8} Q905 {high-10} 1007 {high-8} L1006 {high} Q909 {high-2} 810 {high}Z','#dbaa79',rust,1.8)
for x in [853,965]:
 d(f'M{x} 478 Q{x+1} 501 {x} 540','none','#8c9f90',1,'stroke-dasharray="4 4"')
arrow('M823 540 Q818 520 823 503')
for xx2,y2 in [(1032,low),(1090,high)]:d(f'M1008 {y2}H{xx2}', 'none','#9aa89b',.8,'stroke-dasharray="2 4"')
for xx,yy,name,co in [(1032,low,'18 mm',sage),(1090,high,'42 mm',rust)]:
 line(xx,yy,xx,sy-rad,co,1);line(xx-5,yy,xx+5,yy,co,1);line(xx-5,sy-rad,xx+5,sy-rad,co,1)
 txt(xx-2,yy-13,name,19,co,600,ital)
note(804,361,'给湿叶让出一点空隙',30,rust,3)
lr(788,419,['推杆抬起导流板，滚刷轴心不动。','正常留 18 mm，解堵时开到 42 mm。'],17,30)
txt(843,711,'喉口侧剖示意，尺寸为设计目标。',14,sage)
# Live state transition represented by the recorded, recoverable engineering replay.
b.append('<g>')
d('M0 791 Q285 773 569 787 T1200 774 L1200 975 Q909 994 621 978 T0 992Z','#21473f')
txt(55,850,'一次解堵',31,'#f4efdf',600,serif)
txt(55,886,'程序工况回放',15,'#c1d2be')
txt(55,936,'反馈间隙 / mm',15,'#d6ddc9')
log=json.loads((C/'around.json').read_text())['gap_simulation']['recover'];baseX=253;wid=861
coords=[(baseX+wid*(t/8000),936-(mm-18)*2.1) for t,_,mm in log]
line(baseX,938,1127,938,'#648578',1)
for ay,lab in [(936,'18'),(887.7,'41')]:txt(242,ay+4,lab,13,'#d6ddc9',400,mono,'end')
d('M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in coords)+f' L1127 {coords[-1][1]:.1f}','none','#edb179',2.7)
for j,lab,dy in [(1,'停刷',-17),(3,'低速试转',-24),(5,'收回导流板',37),(6,'恢复清扫',-21)]:
 x,y=coords[j];circ(x,y,3.8,'#f3c094');txt(x,y+dy,lab,16,'#f5efdb',500,sans,'middle')
txt(255,963,'0 s',14,'#c6d8c6',400,mono);txt(1127,963,'8 s',14,'#c6d8c6',400,mono,'end')
eg()
txt(54,1078,'从看见路面，到决定停车',39,ink,650,serif)
txt(55,1119,'行人进入前方区域先停车；已知地图上出现新障碍，A* 重新规划清扫路线。',17,sage)
# Two real images at an intentional optical scale, paired with a compact top-view direction study.
pic(C/'avenue_overlay.jpg',54,1152,402,214,False,True)
pic(C/'depth_map.jpg',476,1152,344,214,False,True)
pic(C/'stereo_left.jpg',489,1165,89,60,False,True)
txt(55,1402,'路面 / 连通区域和中心线，橙线为叶片候选。',15,ink)
txt(477,1402,'深度 / 白框实算 2.390 m，参考 2.392 m。',15,ink)
# Same top view as the CAD, with fore direction oriented to the top. Blender looks roughly along X.
gp('transform="translate(994 1250)"')
for j in range(8):
 ang=j*math.tau/8-math.pi/2;u=math.cos(ang);v=math.sin(ang)
 d(f'M{u*85} {v*83} L{u*116} {v*107}','none','#557d69',1.7)
 px,py=u*118,v*109
 d(f'M{px-u*8-v*3.4} {py-v*8+u*3.4} L{px} {py} L{px-u*8+v*3.4} {py-v*8-u*3.4}','none','#557d69',1.4)
eg()
# Plan orientation read from CAD: -X (bow) at lower centre in this studio view, so rotate 180 degrees.
gp('transform="translate(0 0)"');pic(P/'plan_ink.png',927,1183,134,134,True);eg()
txt(994,1119,'前',15,sage,500,sans,'middle')
txt(994,1402,'水平八向，每隔 45° 一只测头。',15,ink,400,sans,'middle')
line(54,1432,1145,1432,'#b1bfb0')
pic(C/'leaf_detail.jpg',54,1460,164,110,False,True);pic(C/'tag_overlay.jpg',231,1460,163,110,False,True)
txt(55,1598,'落叶候选与 7 号岸站标记  /  照片回放',14,sage)
lr(425,1490,['向上看净空，向下看落差。十向测距中出现近障、掉线或超时，台架撤销运动请求。','开口后低速试转；湿叶仍卡住、推杆超时或位置异常，滚刷锁止，等待断电排障。'],16,31)
txt(425,1573,'双目样本 Middlebury 2014；红叶近景 AmyBautz / CC BY-SA 3.0（加轮廓）。',13,sage)
txt(425,1601,'图示为 CAD 与软件验证，整机水试、湿叶负载和实际制动距离待实测。',14,sage)
footer('02 / 02','感知、反馈与机械让位');save('Leaf02')
subprocess.run(['pdfunite',str(P/'Leaf01.pdf'),str(P/'Leaf02.pdf'),str(out/'Yexun_H_A3.pdf')],check=True)
