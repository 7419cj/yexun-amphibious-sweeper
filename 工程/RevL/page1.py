newpage();rect(0,0,1200,451,'url(#field)')
b.append('<defs><clipPath id="heroClip"><rect width="1200" height="451"/></clipPath></defs>')
gp('clip-path="url(#heroClip)"');fan(1020,350,3.1,27);maple(1095,400,.88,30);leaf(1166,421,.41,70,'#f78827','#ad4526');eg()
lab(53,41,'YEXUN   /   AMPHIBIOUS LEAF SWEEPER',14,'#f4dcbf')
note(47,168,'叶巡',128,cream,-4);head(57,218,'水陆两栖落叶清扫机',36,cream)
text(58,260,'前期问题',18,yellow,600);line(150,254,300,254,'#99675e',.85)
for j,t in enumerate(['路缘散叶难扫净，成团湿叶易卡喂入口。','浮叶随水面起伏，收集时夹带大量水。','湿叶满箱后重量增加，人工搬卸费力。']):
 lab(57,290+j*25,'0'+str(j+1),13,'#ffb559');text(87,290+j*25,t,16,'#f8e8d8')
txt(56,383,'设计课题',15,'#ffce73',520);text(143,384,'岸线湿叶的连续收集与转运',19,cream,620)
lab(57,422,'2 226 × 2 286 × 1 351 mm',17,'#e8d6c2')
vp('front3q',460,25,696,381,True)
maple(537,386,.55,-49);leaf(572,398,.36,73,'#f5a32c','#a75230')
for i,(c,t) in enumerate([('#ded3be','暖瓷白'),('#333039','石墨灰'),('#b85a31','铜橙')]):
 x=745+i*133;circ(x,420,8,c,'#bca799',.9);text(x+16,425,t,15,'#f6ecde')
# Three individually drawn mechanism vignettes refer to the original questions by number.
tag(54,486,'CONCEPT DEVELOPMENT');head(272,491,'设计推导与创新点',28)
for x in [416,790]:line(x,515,x,716,sep,.8)
for i,(lab1,title,desc1,desc2) in enumerate([
 ('01  /  功能组合 · 反馈调节','滚刷喂入口可变间隙','侧吸口补收路缘细叶。湿叶堵转时停刷，','推杆抬升导流板，低速试转后复位。'),
 ('02  /  仿生类比','浮堰随动与侧底分流','浮堰随水面起伏，湿叶越堰入箱，','侧筛与底筛形成两条排水通路。'),
 ('03  /  功能转移','岸站抽箱翻转卸料','车载集污箱仅储存湿叶。岸站承担抽拉','与翻转动作，卸料后推箱复位并补能。')]):
 x=54+i*374;text(x,531,lab1,16,rust,600);head(x,568,title,24);lr(x,681,[desc1,desc2],16,25)
# Left: two working positions, derived 18 to 42 design gap. Lines are an explanatory side section.
gp('transform="translate(73 583)"')
d('M17 66a36 36 0 0 1 72 0Z','#504453',plum,1)
for j in range(7):
 a=math.pi*(j+.5)/7;u=math.cos(a);v=-math.sin(a);line(53+u*28,66+v*28,53+u*34,66+v*34,'#c1b5aa',1.1)
d('M17 22h78','none',ink,3);d('M17 8h78','none',rust,2,'stroke-dasharray="5 3"')
line(102,22,102,30,ink,1);line(117,8,117,30,rust,1);line(113,8,122,8,rust,1);line(113,30,122,30,rust,1)
line(103,22,148,22,sep,.8);text(155,29,'18 mm   作业',16,ink);text(155,57,'42 mm   解堵',16,rust,600)
eg()
# Topological side section of weir, slotted basket and outflow. Leaf route and water are distinct.
gp('transform="translate(438 585)"')
d('M9 35Q30 31 42 36T80 35M11 42Q32 38 47 43T82 42','none','#647d86',1.15)
d('M50 27L79 52H177V7','none',plum,2);d('M76 54h105v-47','none','#9c8c84',1)
for j in range(6):line(146+j*4,22,143+j*4,44,'#ad7058',1.2)
leaf(102,35,.25,75,'#e59231','#ad562b');leaf(124,40,.20,116,'#bf5141','#8e3e42')
for j in [0,1]:
 v=29+10*j;line(165,v,196,v,'#637f89',1.4);arrowhead(196,v,0,'#637f89',4)
line(124,47,124,67,'#637f89',1.4);arrowhead(124,67,math.pi/2,'#637f89',4)
text(216,27,'叶片截留',16,rust,600);text(216,56,'5 mm 筛缝',16,ink)
eg()
# Translation and rotation indicated at the same hinge; dashed box is the preceding station.
gp('transform="translate(826 581)"')
d('M2 15h54v40H2Z','none','#c2b2a6',1.3,'stroke-dasharray="4 3"')
line(59,40,83,40,rust,1.3);arrowhead(83,40,0,rust,4)
d('M91 15h58v40H91Z','#d8c7b0',ink,1.5)
gp('transform="rotate(120 147 53)"');d('M91 15h58v40H91Z','none',rust,1.5,'stroke-dasharray="4 3"');eg()
circ(147,53,3,rust);d('M160 11Q181 26 167 47','none',rust,1.1);arrowhead(167,47,2.02,rust,5)
text(213,31,'1 050 mm',16,ink);text(213,58,'120° 翻转',16,rust,600)
eg()
rule(54,728,1147)
# Product view strip, a common orthographic display scale for the three engineering views.
tag(54,760,'ASSEMBLY VIEWS');head(238,763,'外形与材料',21);txt(1145,760,'2.2 mm 金属外罩    /    Ø310 mm 麦克纳姆轮',15,sage,400,sans,'end')
for i,(n,t) in enumerate([('front','正视 · 隐藏式刷组'),('side','侧视 · 斜辊轮缘'),('plan','俯视 · 内置浮舱'),('rear3q','后轴测 · 抽箱口')]):
 x=52+i*280
 if n=='plan':vp(n,x+52,764,148,148)
 elif n in ('side','front'):vp(n,x+52,797,148,148*500/760)
 else:vp(n,x+13,782,228,111,True)
 if i<3:line(x+255,779,x+255,899,sep,.7)
 txt(x+126,920,t,15,ink,500,sans,'middle')
rect(0,939,600,202,'#f6e7d4');rect(600,939,600,202,'#f0e6e8')
head(54,978,'步道清扫模式',24);head(623,978,'开阔水面收集模式',24)
vp('wheel',54,984,210,140,True)
lr(280,1015,['边刷聚叶，滚刷将落叶送上','38° 挡板输送带。四轮独立驱动，','可直行、横移和原地转向。'],16,26)
pic(P/'clean_views/water.png',624,992,201,121,False,True)
lr(845,1014,['尾部浮堰迎叶，双推进器差速转向。','一体外壳内，两侧浮舱各分三格，','中央留出集污箱抽拉通道。'],15,26)
text(625,1133,'水面情境渲染',12,sage)
tag(54,1172,'DOCKING & DISCHARGE');head(53,1214,'岸基自动卸料与无线充电站',33)
vp('docked',52,1221,520,157,True)
xx,yy,kk=576,1206,.239;vp('dockhero',xx,yy,1390*kk,790*kk)
for ni,key,kx,nx,ny in [('1','Dock.charger_and_station_controls',657,615,1256),('2','Dock.L.pad_polymer_face',679,637,1381),('3','Dock.L.formed_hopper_wall-1',860,897,1250)]:
 stamp(0,0,anchor('dockhero',key,xx,yy,kk),ni,nx,ny,kx)
for k,t in enumerate(['岸站控制柜','感应充电发射端','湿叶接收斗']):
 y=1227+37*k;marker(944,y-4,str(k+1));text(964,y,t,16)
text(54,1401,'倒车对接，驻车抱闸闭合，水推进器停机。',16)
text(623,1401,'接收斗与翻转托架共用固定底架。',16)
rule(53,1420,1147)
for k,(n,lab1,desc) in enumerate([('lock','驻车锁止','导向定位，集污箱与托架接合。'),('withdraw','集污箱平移','沿导轨抽出 1 050 mm。'),('tip','托架翻转','倾卸 120°，回平后推箱入车。')]):
 x=53+k*377;vp(n+'_detail',x+27,1427,275,114);lab(x,1563,'0'+str(k+1),17,rust);head(x+37,1563,lab1,20);text(x,1590,desc,15)
 if k<2:line(x+305,1490,x+347,1490,rust,1.4);arrowhead(x+347,1490,0,rust,6)
text(55,1618,'充电联锁  /  集污箱复位、线圈对准、充电区干燥、无异物，且电池管理系统允许充电。',15,deep,500)
folio('01 / 02','问题与创新方法 · 水陆作业 · 岸站');save('叶巡_01_设计推导与产品')
