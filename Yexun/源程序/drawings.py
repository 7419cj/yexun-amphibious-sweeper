"""Generate schematic and dimensioned interface drawing, in editable SVG."""
from pathlib import Path
from xml.sax.saxutils import escape
import math
M=Path(__file__).resolve().parents[1];D=M/'制造接口'
ink='#2f3036';teal='#28686a';orange='#ab522c';light='#f5f0e7'
def start(w,h):return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="420mm" height="297mm"><rect width="100%" height="100%" fill="#faf7ef"/>']
def txt(x,y,t,size=15,color=ink,bold=400):
    a.append(f'<text x="{x}" y="{y}" font-family="Noto Sans CJK SC" font-size="{size}" fill="{color}" font-weight="{bold}">{escape(t)}</text>')
def line(x,y,X,Y,col=ink,sw=1.5,dash=''):
    a.append(f'<path d="M{x} {y} L{X} {Y}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-dasharray="{dash or "none"}"/>')
def rec(x,y,w,h,fill='none',stroke=ink):
    a.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
def circle(x,y,r,col=ink):a.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{col}" stroke-width="1.4"/>')
def box(x,y,w,l1,l2):
    rec(x,y,w,53,'#eeece2',teal);txt(x+8,y+22,l1,16,ink,650);txt(x+8,y+43,l2,12,teal)
def title(main,sub):
    txt(36,46,main,30,ink,700);txt(37,74,sub,14,teal);line(36,88,1152,88)
def save(n): (D/n).write_text(''.join(a)+'</svg>')
a=start(1188,840);title('叶巡　/　动力、安全与通信','REV M     ELECTRICAL ARCHITECTURE     ·     功能接线图，实购针脚与载流量按试制工作簿冻结')
for x,y,w,l1,l2 in [(40,144,155,'电池组 / BMS','13S · 48.1 V 基线'),(220,144,137,'F01 / SD1','近源熔断、检修断开'),(402,144,149,'K1 主接触器','辅助触点反馈'),(402,232,149,'K2 + Rpre','预充许可与压差检测'),(614,144,139,'动力正母排','分支各自直流保护')]:box(x,y,w,l1,l2)
for x,X in [(195,220),(357,402),(551,614)]:line(x,170,X,170)
for x in (380,579):line(x,170,x,257)
line(380,257,402,257);line(551,257,579,257)
line(753,170,789,170);line(789,128,789,418)
for i,(p,q) in enumerate([('牵引驱动 ×4','编码器、减速器、抱闸'),('滚刷 / 吸风 / 输送','电流、速度、压差、阀位'),('隔离降压 → 左右 ESC','湿端推进、堵转保护'),('控制 DC/DC → PoE / CAN','OAK 双目、主机、驱动通信'),('泄放与残压监测','断开、验电、维护')]):
    y=102+i*72;line(789,y+26,818,y+26);box(818,y,318,p,q)
box(40,340,212,'负母排 / 双向采样','车身以独立等电位排连接')
box(294,340,210,'浮置母线绝缘监测','两极对壳、独立故障接点')
line(115,197,115,340);line(252,367,294,367);txt(40,426,'湿区穿舱件经格兰、护套及滴水弯引出；呼吸膜位于干舱高处。',15)
line(36,463,1152,463);txt(40,500,'硬线安全链',21,ink,700)
for x,w,p,q in [(40,244,'受保护安全辅助源','舱格进水、绝缘与电源反馈'),(318,240,'急停 / 门锁双通道','安全 MCU 与外部看门狗'),(593,230,'硬线失能 / 接触器','主机掉线仍可撤销危险驱动'),(857,279,'抱闸保持 / 告警锁存','人工确认、复位、重新预充')]:
    box(x,522,w,p,q)
for x,X in [(284,318),(558,593),(823,857)]:line(x,549,X,549,orange,2)
txt(40,621,'岸站交流保护与无线补能',21,ink,700)
for x,w,p,q in [(40,244,'岸电 / PE','漏电及过流保护、检修隔离'),(318,240,'隔离发射 / FOD','驻车锁、干燥、温度与门锁'),(593,230,'接收 / 充电控制','面隙、偏心及角度校验'),(857,279,'充电保护 → BMS','独立受控开断，与翻转互斥')]:
    box(x,644,w,p,q)
for x,X in [(284,318),(558,593),(823,857)]:line(x,670,X,670,teal,2)
txt(40,755,'【计算】预充峰值 0.546 A；电容、电阻与电压为计算假设。实测残压、母线回馈、故障断能与抱闸时序后冻结器件。',15)
line(36,782,1152,782);txt(40,809,'YE XUN    ·    SYSTEMS ENGINEERING',13);txt(1050,809,'E  /  M01',15);save('电气框图.svg')
a=start(1188,840);title('叶巡　/　制造接口与试制量检','REV M     INTERFACE DETAILS     ·     全部尺寸 mm；新增尺寸【选型】；投影示意，请以一比一 STEP 实体复核')
def dim(x,y,X,Y,t):
    line(x,y,X,Y,teal,1);line(x-4,y+5,x+4,y-5,teal,1);line(X-4,Y+5,X+4,Y-5,teal,1);txt((x+X)/2-13,(y+Y)/2-8,t,13,teal)
txt(40,130,'A　/　冷板安装面',21,ink,700)
rec(90,175,273,246,light);dim(90,155,363,155,'91');dim(385,175,385,421,'82')
for x in (115.5,337.5):
    for y in (199,397):circle(x,y,8.1)
dim(115.5,445,337.5,445,'74');txt(72,486,'四孔 Ø5.4，孔距 74 × 66。厚 6。',16)
txt(72,513,'A 面向驱动底板；绝缘 TIM 依器件底板定义。',14)
txt(443,130,'B　/　承力吊耳',21,ink,700)
rec(495,368,185,20,light);rec(530,185,114,183,light);circle(587,205,22);dim(667,205,667,368,'126');txt(466,430,'吊孔 Ø20；立片厚 10。底脚厚 8。',15);txt(466,458,'孔心距脚板上表面 126（Z868 − Z742）。',14)
txt(466,486,'底脚四孔 Ø9，中心距 52 × 44。',15);txt(466,513,'吊点根部与横臂配钻、隔离及应变复核。',14)
txt(815,130,'C　/　轮端径向剖面',21,ink,700)
line(800,295,1142,295,teal,1,'8 5')
for x in (846,935):
    for sy in (-1,1):
        rec(x,295+sy*78-(5 if sy<0 else 0),50,8,light)
        rec(x,295+sy*49-(6 if sy<0 else 0),50,8,light)
        circle(x+25,295+sy*65,7)
line(820,202,1030,202);line(820,388,1030,388);line(820,202,820,388)
txt(818,430,'双列滚动支承，内侧泥唇与磨耗套。',15)
txt(818,458,'承座 Ø52，模型内圈孔 Ø32。',15)
txt(818,486,'压配、游隙和寿命按实购轴承定版。',14)
line(40,553,1148,553);txt(40,595,'装配基准与顺序',22,ink,700)
for i,(a1,a2) in enumerate([('浮舱与外罩','浮材先于封舱安装。贯通探水井、检修口与底部排水槽，封舱后逐格检漏。'),('轮端与车架','横梁上平面作高度基准，中心面作横向基准。压套后精整，量销孔、端面游隙与回转阻力。'),('岸站与对位','导轨水平后定位地脚。分别记录抽取端、回零端与翻转限位，量规测线圈四角面隙。')]):
    y=645+i*48;txt(45,y,a1,17,teal,650);txt(234,y,a2,16)
line(36,782,1152,782);txt(40,809,'试制接口图　·　材料、焊态许用与紧固扭矩待供方和样件确认。',14);txt(1050,809,'D  /  M01',15);save('接口量检图.svg')
