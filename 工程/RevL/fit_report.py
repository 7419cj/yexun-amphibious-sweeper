from pathlib import Path
from xml.sax.saxutils import escape
import csv,subprocess
P=Path(__file__).resolve().parent;D=P.parent/'shared/downloads';D.mkdir(parents=True,exist_ok=True)
rows=list(csv.reader((P/'名义装配间隙.csv').open(encoding='utf-8-sig')))[1:]
lookup={r[0]:float(r[2]) for r in rows}
def dim(k):return f'{lookup[k]:.2f}'
tot=sum(int(r[1]) for r in rows)
sumcontact=sum(int(r[4]) for r in rows)
pieces=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 800 1131"><rect width="800" height="1131" fill="#faf6ef"/>']
def rect(x,y,w,h,color):pieces.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')
def text(x,y,s,z=17,color='#322936',bold=400):
 pieces.append(f'<text x="{x}" y="{y}" font-family="Noto Sans CJK SC" font-weight="{bold}" font-size="{z}" fill="{color}">{escape(str(s))}</text>')
def rule(y):rect(43,y,714,1,'#c9bcae')
rect(0,0,800,154,'#302536');rect(43,30,32,4,'#ff853e')
text(43,70,'叶巡   /   机械设计校核记录',32,'#fff5e7',650)
text(43,107,'装配间隙、运动干涉与试制配合',21,'#fbd7a4')
text(43,136,f'修订 L     ·     Blender 4.3.2     /     FCL 三角网格名义尺寸检查',13,'#e8d7ca')
text(43,193,f'{len(rows)} 组检查，{tot} 次组间姿态对比，{sumcontact} 次低于 0.01 mm',22,'#482c3a',650)
text(43,223,'整周轮转每 5° 采样，抽箱 0–1 050 mm 每 10 mm 采样，翻箱 0–120° 每 2° 采样。',15)
text(43,247,'以下为模型表面之间的最小距离。全部组合、姿态及件数可在同包 CSV 中复核。',15)
rect(43,271,714,38,'#e8ddcd');text(54,296,'检查面 / 活动件',15);text(443,296,'最小净距',15);text(554,296,'设计处理',15)
selected=[
 ('滚子 / 全轮支撑筋与轮辐','橡胶滚子 — 支撑筋及轮辐','支撑筋改用偏置板件'),
 ('轴套端部法兰 / 叉耳','止推垫圈端面 — 固定叉耳','控制轴向尺寸链'),
 ('驱动轮RL / 内浮舱及主车架','左后轮总成 — 浮舱及主车架','整周扫描'),
 ('两侧探头卡匣 / 封闭浮舱','侧向超声探头组件 — 浮舱','背部净距¹'),
 ('配电盒 / 浮舱与输送侧板','配电盒 — 浮舱与输送侧板','安装位置'),
 ('集污箱抽出 / 电池与配电盒','抽拉集污箱 — 电池及配电盒','全行程扫描'),
 ('翻转托架 / 新岸站外罩及料斗','翻转托架 — 新岸站外罩及料斗','接收斗两壁各外移 8 mm'),
 ('线圈发射面 / 车载接收面','发射面 — 接收面','靠站名义端位')]
for i,(key,label,action) in enumerate(selected):
 y=335+34*i;text(54,y,label,15);text(446,y,dim(key)+' mm',15,'#973e2d',600);text(554,y,action,14);rule(y+10)
text(44,622,'¹ 此项只度量设备之间的几何距离。工具操作及线束拆卸路径须另行验证。',13,'#70646a')
text(43,671,'试制公差分配',23,'#482c3a',650)
text(43,700,'单位 mm。下列上下限为设计分配，供样件加工与量检讨论。',15)
for i,(name,detail) in enumerate([
 ('滚子销轴 / 轴套内孔','销轴 Ø9.990–10.000，压入后精整内孔 Ø10.160–10.240，直径间隙 0.160–0.250。'),
 ('钢芯座孔 / 轴套外圆','座孔 Ø19.985–20.000，轴套外圆 Ø20.005–20.025，直径过盈 0.005–0.040。'),
 ('止推垫圈 / 叉耳','按垫圈居中装配，单侧 0.35，叉耳 ±0.08、垫圈端面 ±0.05、居中 ±0.08，极限 0.14–0.56。'),
 ('岸站定位 / 线圈面隙','19.50 ±（发射端 0.50 + 接收端 0.50 + 挡停位置 1.00），极限 17.50–21.50。')]):
 y=735+57*i;text(43,y,name,16,'#482c3a',650);text(43,y+23,detail,14)
rule(941);text(43,980,'验证范围',21,'#482c3a',650)
for i,t in enumerate(['检查采用刚体、名义尺寸和离散姿态。滑动配合、压装与紧固接合面按设计单独评估。','制造偏差叠加、橡胶滚子挠曲、泥沙磨损、线束弯曲和维护工具空间须经图纸审查与实物试装。','感应充电须取得选定供应商的允许间隙、偏心及功率曲线。整机水密、湿地牵引和满载翻箱尚待试验。']):
 text(43,1011+i*27,t,14)
rule(1092);text(43,1116,'叶巡  /  工程附件',13);text(608,1116,'REV L   ·   01 / 01',13)
(P/'装配校核.svg').write_text(''.join(pieces)+'</svg>')
subprocess.run(['inkscape',str(P/'装配校核.svg'),'--export-filename='+str(D/'Yexun_L_Fit.pdf')],check=True)
