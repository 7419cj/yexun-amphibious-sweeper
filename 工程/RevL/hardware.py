from pathlib import Path
import openpyxl as xl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
P=Path(__file__).resolve().parent;w=xl.load_workbook(P.parent/'RevG/Hardware_G10.xlsx')
for sheet in w:sheet.title='G10_'+sheet.title
s=w.create_sheet('L版接口与选型',0);s.append(['位置 / 功能','新装配与电气接口','落实程度 / 采购或联调条件','资料'])
data=[
('四轮驱动','4 × Ø310 mm、45° 麦克纳姆轮。每轮 9 个包胶滚子、双轮辐圈、压入轴套、独立止推垫圈及贯穿销。','替代 G10 的 M01/M02 舵轮及独立转向支路。固定轮轴无需舵机，驻车仍需失电抱闸。负载、轴承寿命、制动力、浸没密封尚待选型。','工程/RevL/Yexun_L_Master.blend'),
('动力与控制','四套 48 V 级闭环电机、行星减速、编码器、驻车抱闸。FL/FR/RL/RR 轮中心距 946 × 1 090 mm。','mecanum.py 可解算四轮速度和限幅。电机零位、减速比、CAN 协议、急停回路与防水接头待绑定具体驱动器。','mecanum.py'),
('颈部测距','八向水平 VL53L1X + 顶部一向，底部独立一向。十向独立读数，车顶光窗各自隔光。','厂商 ToF 器件及程序已有。光窗材料按 940 nm 透过率选择；隔离发射接收路径并在成品窗上做串扰标定。','https://www.st.com/resource/en/application_note/dm00542648-cover-window-guidelines-for-the-vl53l1x-long-distance-ranging-time-of-flight-sensor-stmicroelectronics.pdf'),
('双目深度','OAK-D Pro PoE，通过千兆以太网和 PoE 接主机。','厂商相机外形、双目深度与台架入口已有。相机外参和实机盲区待标定。','工程/RevG/使用说明.txt'),
('左右侧超声','两侧卡匣各一套密封超声换能器，候选 Murata MA58MF14-7N，后端参考 TI PGA460-Q1。','本版替代左右侧原 M30 方案。驱动、发射时序、回波阈值、温补、整车接口及密封待验证。旧版 PC 回放/台架仍使用独立传感器。','https://www.ti.com/tool/TIDA-01597'),
('岸站翻转','靠站导向 + 抽箱托架 + 共轴翻转减速器 + 制动电机。接收斗成形侧板、翻边和排水筛均有几何。','模型按 1 050 mm 抽出、120° 翻转。编码器、行程开关、箱体复位和机械锁止应进入站端联锁，满箱力矩和制动待测。','总装第 1、36、82、163 帧'),
('无线补能','固定发射线圈、磁片和非金属面罩，车载接收端对置。柜内控制 BMS 握手、驻车、干燥/FOD 联锁。','外部产品案例供选型。自建线圈模型表达封装结构，未定额定功率、认证、谐振参数或耦合效率。','https://www.wiferion.com/en/faq/faq-etalink/'),
('水面与侧吸','双侧各三格内浮舱、独立水推进器、浮堰与侧底滤缝。陆上有侧吸、隐藏滚刷与挡板带。','浮稳取前期记录工况。新版装配质量和重心要复称。湿叶堆密度、过滤通量、推进器纠缠防护须验证。','工程/RevF/release/stability.json')]
for a in data:s.append(a)
for c in s[1]:c.fill=PatternFill('solid',fgColor='402D3C');c.font=Font(color='FFF6EA',bold=True)
for row in s.iter_rows(min_row=2):
 for c in row:c.alignment=Alignment(vertical='center',wrap_text=True)
 s.row_dimensions[row[0].row].height=85
for i,width in enumerate([20,62,75,53],1):s.column_dimensions[get_column_letter(i)].width=width
s.freeze_panes='B2';s.auto_filter.ref=s.dimensions;w.active=0
w.save(P/'叶巡L_机电接口与硬件表.xlsx')
