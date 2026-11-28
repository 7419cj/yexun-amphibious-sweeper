from pathlib import Path
import json,os,shutil,zipfile,hashlib
from openpyxl import load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
p=Path(__file__).resolve().parents[1];w=p.parent;out=w/'shared/downloads';f=w/'RevF/release'
wb=load_workbook(f/'Hardware.xlsx')
s=wb['本版装配校核'];s['B5']='标准视角 OAK-D Pro PoE 厂家壳体＋后孔安装支架；新增八水平、上下各一 ToF 测头位置。';s['C5']='十条中心线无遮挡；实际近盲区、光窗串扰、日照雨雾待实测。'
s=wb['选型资料']
for row in s:
 if row[0].value=='视觉参考':
  row[1].value='Luxonis OAK-D Pro PoE（标准视角 NG9097）';row[2].value='本次进入总装的厂家壳体；确认 M12 电缆插拔、防水与现场标定';row[3].value='https://docs.luxonis.com/hardware/products/OAK-D%20Pro%20PoE'
s=wb.create_sheet('十向视觉与调隙',0)
items=[
('前视深度','Luxonis OAK-D Pro PoE（标准）',1,'千兆 802.3af PoE / DepthAI v2','前视 RGB＋双目，机体含厂家外壳 STEP。设备图已创建；相机未接入。'),
('PoE 注入','TP-Link TL-POE150S + 兼容的 RJ45–M12 千兆线',1,'台架 AC 供电，单根网线至相机','台架；车载 PoE 需选合规的隔离供电。'),
('车顶、车底近场','ST VL53L1X / Adafruit VL53L1X breakout',10,'I²C，固定 0x29，逐路采样','8 水平＋上＋下。CAD 光窗/电子载板为接口包络。验证窗口视角、载板紧固与串扰。'),
('I²C 多路','TCA9548A / Adafruit #2717',2,'0x70 / 0x71；FT232H USB 适配器一块','一片选通前关断两片复用器；长车体 I²C 总线须复核线长/总电容与抗扰度。'),
('近障独立回声','DFRobot SEN0311 A02YYUW',1,'UART1 RX GP9，9600 8N1','6 V 台架，不代替整机四路工业模拟输入；校验和已测。'),
('台架控制器','Raspberry Pi Pico RP2040 + TTL-232R-3V3',1,'USB-UART ↔ UART0，115200 8N1','Pico 五份 MicroPython 源文件均已编译。'),
('双路电机驱动','Pololu #713，TB6612FNG',1,'独立 6 V VM、3.3 V VCC','A 驱动小滚刷；B 驱动带反馈直流推杆，硬线急停切断 VM。'),
('台架滚刷电机','Pololu #992，100:1 LP 6 V',1,'A 通道 + 6 槽轴端测速','电机与光电开关先上防护台架；不能驱动 520 kg 整车。'),
('调隙执行','Actuonix L12-30-100-6-P',1,'B 通道；电位器滑臂→GP26','厂家行程 30 mm，设计只用 24 mm。CAD 以安装包络和铰接点建模。'),
('当前负载与位置','Adafruit INA219 #904 / 0.1 Ω；NC 行程开关；开集电极六脉冲测速',1,'INA 0x40，GP16/17；GP14/15 限位；GP10 测速','阈值需实测，测试值仅用于回放。推杆自身实际推力与导轨偏载待测。')]
s.append(['用途','实际器件／接口','数量或组数','接线','证据与待测项目'])
for row in items:s.append(row)
for row in s:
 for cell in row:cell.alignment=Alignment(wrap_text=True,vertical='center');cell.font=Font(name='Noto Sans CJK SC',size=10,color='25393A')
 s.row_dimensions[row[0].row].height=48
for c in s[1]:c.fill=PatternFill('solid',fgColor='23333D');c.font=Font(bold=True,color='FFFFFF')
for k,v in zip('ABCDE',(22,51,15,45,68)):s.column_dimensions[k].width=v
s.freeze_panes='B2';s.auto_filter.ref=s.dimensions
wb.save(p/'Hardware_G10.xlsx')
d=out/'Yexun_G_Software.zip'
def addfile(z,src,dst):z.write(src,dst)
def appendtree(z,base,prefix,suffix=None):
 for v in sorted(base.rglob('*')):
  if v.is_file() and '__pycache__' not in v.parts and (not suffix or v.suffix in suffix):z.write(v,prefix+'/'+str(v.relative_to(base)))
with zipfile.ZipFile(d,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for n in ['使用说明.txt','十向与防堵接线.txt','mount.example.json','Hardware_G10.xlsx']:z.write(p/n,n)
 for n in ['app','checks','firmware','planning','sources']:appendtree(z,p/n,n)
 for n in ['avenue.jpg','person.jpg','park.jpg','forest.jpg','single_leaf.jpg','config.json','path.onnx']:z.write(p/'assets'/n,'assets/'+n)
 appendtree(z,p/'assets/stereo','assets/stereo')
 z.write(out/'Yexun_G_Engineering.pdf','工程说明.pdf')
with zipfile.ZipFile(d) as z:assert z.testzip() is None
(p/'CAD使用说明.txt').write_text("""叶巡 G10 / 尺寸单位 mm，前进为全局 −X，竖直为 +Z。
CAD/Machine_G10.step 是最终总装。CAD/Dock.step 是同坐标的岸站。RangeCrown.step 含十方向测头，Throat.step 含可调导流板、导杆、推杆装配接口和固定框架。VisionHead.step 含 Luxonis 实际厂家外壳与自制支架。可按分件在 Rhino、FreeCAD 等支持 STEP 的软件内查看。Blender/Yexun_G10.blend 有灯光、材质与整机模型；深度/方向/间隙的软件、源码和运行说明另见软件包。
Rebuild: 使用 CadQuery、NumPy，在 CAD_source/base 目录依次运行 model.py、refine.py，产生底盘 Machine_F.step。然后在 design 目录运行 bracket.py、field_modules.py，产生 Machine_G10.step。design/OAK.stp 是标准相机的厂家输入件。Verification 内 JSON 记录装配校核；前版静水/横臂文件列在 F_reference，不将其当作对新传感器总成的海试或重新有限元认证。浮舱内置方案沿用。厂家件、3D打印或铣制载板及开窗装配仍需样件实测；供应商模组电路细节、全车精确线束、全公差及所有紧固件未释放。""",encoding='utf-8-sig')
cad=out/'Yexun_G_Assembly.zip'
with zipfile.ZipFile(cad,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for n in ['Machine_G10','RangeCrown','VisionHead','Throat']:z.write(p/'design'/(n+'.step'),'CAD/'+n+'.step')
 z.write(w/'RevC/Dock.step','CAD/Dock.step')
 for n in ['Buoyancy_bay.step','wheel_face.dxf','gill_floor.dxf']:z.write(f/n,'CAD/'+n)
 for n in ['model.py','refine.py','bodywork.py']:z.write(f/n,'CAD_source/base/'+n)
 for n in ['bracket.py','field_modules.py','OAK.stp','verify_mount.py']:z.write(p/'design'/n,'design/'+n)
 z.write(p/'app/inspect_g10.py','app/inspect_g10.py')
 for n in ['mount_checks.json','assembly_review.json','throat_checks.json']:z.write(p/'design'/n,'Verification/'+n)
 for n in ['structure.json','structure.py','Bracket.vtk','stability.py','stability.json','bodywork.py']:z.write(f/n,'F_reference/'+n)
 z.write(p/'design/Yexun_G10.blend','Blender/Yexun_G10.blend')
 for n in ['shell','reveal','crown','jaw','camera']:z.write(p/'assets'/(n+'.png'),'Renders/'+n+'.png')
 for n in ['CAD使用说明.txt','Hardware_G10.xlsx']:z.write(p/n,n)
 z.write(out/'Yexun_G_A3.pdf','海报.pdf');z.write(out/'Yexun_G_Engineering.pdf','工程说明.pdf')
 z.write(p/'sources/项目与素材.txt','Sources.txt')
with zipfile.ZipFile(cad) as z:assert z.testzip() is None
print('checked',d.stat().st_size,cad.stat().st_size)
