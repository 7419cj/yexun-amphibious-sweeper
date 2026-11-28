from pathlib import Path
import json,math,base64,io,subprocess
from html import escape
from PIL import Image
p=Path(__file__).parent;dst=p.parent.parent/'shared/downloads'
bg='#f7f5ee';dark='#172e29';green='#3e6959';dim='#4c6059';linec='#acb9b0';orange='#ad5c30'
def start():
 global s
 s=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="297mm" height="420mm" viewBox="0 0 1120 1584">'];rect(0,0,1120,1584,bg)
def rect(x,y,w,h,c):s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')
def tx(x,y,v,size=18,c=dark,weight=400,anc='start',font='Noto Sans CJK SC'):
 s.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" fill="{c}" text-anchor="{anc}">{escape(v)}</text>')
def line(x,y,X,Y,col=linec,w=1):s.append(f'<line x1="{x}" y1="{y}" x2="{X}" y2="{Y}" stroke="{col}" stroke-width="{w}"/>')
def lines(x,y,vs,sz=16,dy=24,c=dim):
 for i,v in enumerate(vs):tx(x,y+dy*i,v,sz,c)
def photo(n,x,y,w,h,trim=False,fill=False):
 im=Image.open(p/(n+'.png'))
 if im.mode=='RGBA' and trim:im=im.crop(im.getchannel('A').getbbox())
 bb=io.BytesIO();fmt='png'
 if 'A' not in im.getbands() or im.getchannel('A').getextrema()==(255,255):fmt='jpeg';im=im.convert('RGB')
 im.save(bb,fmt,quality=93)
 s.append(f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" overflow="hidden"><image width="{w}" height="{h}" preserveAspectRatio="xMidYMid {"slice" if fill else "meet"}" xlink:href="data:image/{fmt};base64,{base64.b64encode(bb.getvalue()).decode()}"/></svg>')
def foot(no):
 line(36,1532,1084,1532);tx(36,1560,'校园湖岸清洁设备  /  创新方法论',14,dim)
 tx(1084,1560,'叶巡   ·   装配修订 D      '+no,14,dim,500,'end')
def save(n):
 (p/(n+'.svg')).write_text(''.join(s)+'</svg>')
 subprocess.run(['inkscape',str(p/(n+'.svg')),'--export-type=pdf','--export-filename='+str(p/(n+'.pdf'))],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
start()
tx(39,48,'Y E X U N    /    AMPHIBIOUS LEAF SWEEPER',17,green,650)
tx(1080,48,'工业设计   ·   结构与材料',17,green,500,'end')
tx(33,148,'叶巡',90,dark,800);tx(250,115,'水陆两栖落叶清扫机',41,dark,700)
tx(252,155,'从校园步道驶入湖面，最后把湿叶送回岸上。',19,dim)
photo('hero_board',0,187,1120,535,False,True)
rect(0,722,1120,65,dark)
tx(36,763,'工作尺寸',17,'#c4d3be',650);tx(141,763,'2 248 × 2 440 × 1 294 mm',22,'#fffbed',600)
tx(1080,763,'金属罩壳  /  环形橡胶护舷  /  隐藏双边刷',17,'#f4f4e5',500,'end')
tx(37,832,'三处落叶，三个问题',25,dark,700)
for x,h,l,sel in [(37,'路缘的碎叶怎样捡净？','双刷先汇拢，侧吸口补收。',False),(399,'水面的湿叶怎样留下？','个人选题：鳃耙启发的双筛分流。',True),(756,'满箱后怎样回收？','岸站抽箱、翻倒，再复位充电。',False)]:
 tx(x,875,h,20,green if sel else dark,700);tx(x,905,l,16,dim)
line(37,928,1083,928)
tx(37,970,'罩壳下面，整叶走机械通道',24,dark,700)
tx(599,970,'浮舱为什么要分成三格？',24,dark,700)
photo('cut',38,990,509,237,True);photo('float',585,994,510,181,True)
tx(598,1190,'左舱剖视  /  上半舱壳在此视图中剖去',14,green,600)
lines(38,1260,['双边刷 → 滚刷 → 38° 斜带 → 后置集污箱。','四组橡胶舵轮分别驱动及转向；进入水面后改用双推进器。'],15,24)
lines(597,1226,['两道横隔板将单侧浮舱分成三格。浮力经舱壁加强板、','矩形横臂和立柱传到车架。侧向超声波移至舱外侧。','检修口有独立盖板、橡胶垫圈和六颗内六角螺钉。'],15,25)
line(37,1314,1082,1314)
photo('side',36,1344,152,93,True);photo('front',198,1344,146,93,True);photo('top',361,1332,95,116,True);photo('wheel',476,1326,147,134,True)
for xx,tt in [(109,'侧视'),(271,'正视'),(410,'俯视'),(549,'Ø310 橡胶舵轮')]:tx(xx,1489,tt,14,dim,500,'middle')
line(651,1335,651,1504)
tx(677,1361,'沿岸自动驾驶',21,dark,700)
lines(677,1395,['摄像头与雷达观察前方，超声波补看近处。','陆上沿平行线清扫，遇横穿行人停车，新增','障碍触发 A* 重规划。已做理想地图仿真。'],16,26)
foot('1 / 2');save('Poster1')
start()
tx(37,50,'Y E X U N    /    DESIGN FOR SERVICE',17,green,650);tx(1080,50,'水面作业   ·   电气检修   ·   受力校核',16,green,500,'end')
tx(33,137,'湿叶留在箱里，水回到湖里。',54,dark,800)
lines(39,179,['车尾迎向漂浮物，浮动堰随水面摆动。叶片越过堰唇留在主腔，','水从箱侧和箱底排回湖里。'],17,24)
photo('water',836,77,247,123,False,True)
line(37,214,1083,214)
photo('bin',39,237,487,307,True)
tx(37,576,'侧筛沿导向件上提',22,dark,700)
lines(39,608,['侧筛维护时先把集污箱从车尾抽出。图中侧筛竖直上提，','可见下方出水窗；底筛留在箱底，以螺钉和螺母固定。'],15,24)
line(555,234,555,653)
photo('power',570,228,263,310,True);photo('power_open',845,319,233,145,True)
tx(960,493,'取下盖板后俯视',13,green,500,'middle')
tx(596,576,'配电盒沿紧固轴线拆开',22,dark,700)
lines(597,608,['由上至下为盖螺钉、盖板、密封垫与盒体。盒内布置','接触器、熔断器、驱动器和端子；采购件用安装包络表示。'],15,24)
line(37,665,1083,665)
tx(37,708,'回到同一座岸站',27,dark,700)
tx(1080,707,'橙色始终指同一只集污箱',15,green,500,'end')
for x,n,t,cap in [(37,'load','01   对接、锁车','停稳后确认接收斗有余量。'),(391,'pull','02   后移 1 050 mm','沿导轨抽箱，箱到位后锁架。'),(747,'dump','03   翻转 120°','落叶入斗，再推回空箱。')]:
 photo(n,x,737,333,153,True);line(x,908,x+322,908);tx(x,943,t,19,dark,700);tx(x,975,cap,15,dim)
rect(0,1004,1120,79,dark);tx(38,1054,'上岸以后才充电',26,'#fffdf0',700);tx(333,1051,'箱锁、沥水、对位与电池许可均成立，岸站才接通无线充电。',17,'#dfe8d8')
tx(37,1132,'横臂能承受多大变形？',27,dark,700)
photo('fea',32,1150,565,249,False)
tx(37,1430,'等效应力 / MPa    ·    原尺寸、无变形放大',15,dim)
line(615,1150,615,1500)
tx(647,1189,'0.814 mm',47,green,700)
tx(649,1224,'设计工况下的端面平均竖向位移',18,dark,600)
lines(649,1265,['按总质量 520 kg、四臂均载和 1.5 倍载荷系数，','单臂端载为 1.913 kN。模型固定车架侧端面，','在浮舱侧端面均布向上载荷。','细网格含 5 408 个实体单元。焊缝强度、偏载','浮稳和反复上下岸的疲劳寿命仍待验证。'],16,25)
tx(37,1499,'筛板缝宽 5 mm   /   侧筛与底筛可分别清理',16,green,600)
foot('2 / 2');save('Poster2')
subprocess.run(['pdfunite',str(p/'Poster1.pdf'),str(p/'Poster2.pdf'),str(dst/'Yexun_RevD_A3.pdf')],check=True)
