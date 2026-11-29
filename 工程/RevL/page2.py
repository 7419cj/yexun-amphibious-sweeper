# Plate 2: housing-independent structural and electrical installation drawings.
newpage();rect(0,0,1200,206,'url(#field)')
lab(54,45,'YEXUN   /   MECHANICAL & ELECTRICAL SYSTEMS',14,'#f5cdb1')
head(49,130,'承载车架与机电系统',60,cream)
text(55,177,'双侧分舱浮体由横向支臂支承，48 V 电池布置于纵梁之间，配电盒固定在侧置安装板上。',18,'#efddcf')
maple(1086,145,1.12,28);leaf(1121,138,.58,81,'#ff8a37','#b85232')
tag(54,248,'A   /   LOAD-BEARING FRAME');tag(647,248,'B   /   POWER DISTRIBUTION')
head(52,295,'浮舱支承车架与全向轮组',29);head(646,295,'48 V 动力配电盒',29)
line(610,239,610,744,sep,.65)
fx,fy,fk=16,294,.493
vp('axleframe',fx,fy,1190*fk,785*fk)
for n,key,kx,nx,ny in [('01','float_crossarm_1_550',125,72,401),('02','rail_0',477,555,432),('03','battery_48V',470,552,582),('04','L.Wheel.FR.hub',268,223,645)]:
 stamp(0,0,anchor('axleframe',key,fx,fy,fk),n,nx,ny,kx)
ex,ey,ek=616,318,.62
vp_ink('electric',ex,ey,ek)
for n,key,kx,nx,ny in [('05','power_current_sensor',777,710,580),('06','power_contactor_envelope',835,778,350),('07','power_fuse_envelope',965,985,350),('08','power_driver_fin_72',1046,1099,585),('09','power_terminal_strip',1024,1114,392)]:
 stamp(0,0,anchor('electric',key,ex,ey,ek),n,nx,ny,kx)
for i,t in enumerate(['双腹板浮舱支臂','车架纵梁','低置动力电池组','麦克纳姆驱动轮']):
 x=54+(i%2)*270;y=696+(i//2)*32;lab(x,y,'0'+str(i+1),14,rust);text(x+29,y,t,17)
for i,t in enumerate(['电流传感器','直流主接触器','熔断器','驱动器散热片','接线端子排']):
 x=647+(i%2)*249;y=640+(i//2)*33;lab(x,y,'0'+str(i+5),14,rust);text(x+29,y,t,17)
text(647,739,'配电安装图  /  器件按外形包络定位。',15,sage)
rule(53,768,1148)
head(53,811,'带肋支臂静力分析',26);head(648,811,'动力回路与转速反馈',26)
lr(55,847,['净跨 322 mm，根部固支。','端面均布载荷 2.115 kN，网格 5 760 单元。'],16,26)
pic(W/'RevJ/支臂位移场.png',368,792,199,97,True)
for i,c in enumerate(['#392039','#8a2e55','#d4423e','#fa812c','#ffd85b']):rect(359+i*22,912,22,5,c)
lab(353,906,'0',11);lab(448,906,'0.165',11);text(481,919,'竖向位移 / mm',13,sage)
text(55,916,'端面加权平均位移 0.121 mm',16,rust,600)
lr(648,850,['电池组 → 熔断器 → 主接触器 → 电机驱动器','电流采样与编码器转速共同用于滚刷堵转判定。'],16,28)
text(648,917,'整机动力母线 48 V   /   调隙推杆试装电压 6 V',15,sage)
rect(0,946,1200,215,plum);rect(52,970,49,3,orange)
head(52,1020,'滚刷喂入口调隙机构',29,cream)
lr(54,1058,['电流升高且转速下降时停刷。确认停稳后，','直线推杆抬升导流板，扩大滚刷喂入间隙。','低速试转仍堵塞时锁止驱动。'],16,27,'#f5e2d3')
# Paper inset under the true mechanism drawing to retain its section lines.
pic(A/'jaw.png',417,971,285,151,True);text(442,1143,'直线推杆 · 导流板 · 滚刷',14,'#ffdab0')
text(726,991,'调隙程序回放',17,cream,600)
log=json.loads((C/'around.json').read_text())['gap_simulation']['recover']
co=[(728+409*t/8000,1093-(v-18)*2.4) for t,_,v in log]
line(719,1093,1144,1093,'#937987',.85)
for q in (0,2,4,6,8):
 x=728+409*q/8;line(x,1090,x,1097,'#937987',.85)
d('M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in co),'none',orange,2.5)
for idx,t in [(0,'18'),(3,'41'),(6,'19')]:
 x,y=co[idx];circ(x,y,3.7,yellow);txt(x,y-10,t,14,cream,500,mono,'middle')
lab(721,1125,'0 s',13,'#e8c5b0');txt(1142,1125,'8 s   /   反馈间隙 mm',14,'#efd4c0',400,sans,'end')
text(54,1141,'设计间隙 18–42 mm',17,yellow,600)
tag(54,1203,'SENSING & NAVIGATION')
head(52,1247,'近障检测与覆盖路径规划',32)
# Hardware montage, no photographic recognition outputs. 
vp('headset',46,1263,198,124,True)
vp('neck',248,1269,149,110,True)
text(54,1400,'前视双目相机',18,ink,600);text(54,1427,'OAK-D Pro PoE',15,sage)
text(246,1400,'十向 ToF 测距',18,ink,600);text(246,1427,'车顶九向 + 车底下视',15,sage)
# Eight optical axes, diagram of the horizontal directions only.
cx,cy=475,1321
for j in range(8):
 a=j*math.tau/8-math.pi/2;dx,dy=math.cos(a),math.sin(a)
 line(cx+13*dx,cy+13*dy,cx+36*dx,cy+36*dy,rust,1.15);arrowhead(cx+36*dx,cy+36*dy,a,rust,4)
circ(cx,cy,10,'none',rust,1);text(448,1384,'八向方位',12,sage)
line(566,1270,566,1453,sep,.9)
# Read the recorded path in metres. Scale is identical on x and y, event markers originate in the simulation.
route=list(csv.DictReader((G/'planning/navigation.csv').open()))
def xy(a,b):return 607+a*16.4,1450-b*16.4
for z in range(0,24,3):
 x,_=xy(z,0);line(x,1254,x,1449,'#dfd4c5',.6)
for z in range(0,13,3):
 _,y=xy(0,z);line(607,y,1002,y,'#dfd4c5',.6)
for a,b1,c,e in [(10,5,13,8),(17,2.5,18,3.5)]:
 x,y=xy(a,e);xe,ye=xy(c,b1);rect(x,y,xe-x,ye-y,'#c4a891')
pts=[xy(float(r['x_m']),float(r['y_m'])) for r in route[::3]]
d('M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in pts),'none','#67334e',1.65)
for j,(n,xm,ym) in enumerate(json.loads((W/'RevC/navigation.json').read_text())['events']):
 x,y=xy(xm,ym);marker(x,y,str(j+1),rust)
for j,(t,s1) in enumerate([('停车让行','行人接近'),('路径重规划','新增障碍物')]):
 y=1303+58*j;marker(1025,y-4,str(j+1));text(1044,y,t,16,ink,550);text(1044,y+24,s1,14,sage)
line(1020,1421,1102,1421,ink,2);line(1020,1417,1020,1424,ink,1);line(1102,1417,1102,1424,ink,1);lab(1047,1444,'5 m',13)
text(641,1475,'A* 路径规划  /  已知地图与新增障碍物仿真',15,sage)
rule(54,1492,1147)
head(53,1533,'陆用感知联锁',22);head(646,1533,'验证范围',22)
lr(54,1565,['双目提供前向深度，路面分割与叶片轮廓生成清扫候选区。','侧向超声补盲。近障或测距超时，控制器撤销移动请求。'],15,28)
lr(647,1565,['车架支臂经局部线弹性计算，调隙与路径为程序仿真。','整机水密、满载制动及湿叶连续清扫待样机试验。'],15,28)
folio('02 / 02','机械结构 · 配电 · 感知与控制');save('叶巡_02_车架配电与控制')
