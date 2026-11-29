from pathlib import Path
import zipfile, json, shutil
from openpyxl import load_workbook
p=Path(__file__).resolve().parent;w=p.parents[1];d=w/'shared/downloads'
wb=load_workbook(w/'RevE/production/Hardware.xlsx');s=wb['本版装配校核']
s['B2']='一体外罩 2.2 mm；两只内置水密舱各 3 格，舱壁 5 mm；左右各设独立外层检修盖。六格含探头、穿舱接头和引线。'
s['B3']='前后接点中心距 940 mm；横臂 80×48×5 mm、净跨 322 mm、双 6 mm 腹板；收在外罩内。'
s['C3']='本版按 575 kg 四臂均载复算。焊接、立柱柔度、碰撞、接头疲劳需样件实测。'
s['B5']='导航盒、镜筒、摄像窗及近距超声传感器。侧超声在连续外罩开孔处，核对探头包络。'
s['B6']='车尾抽箱、浮动堰板 300 mm、双侧浮子、5 mm 开缝侧筛、螺栓安装的底筛。'
t=wb['功能与硬件']
for row in t:
 if row[0].value=='M09':
  row[-1].value='本版六格各有低位探头、穿线件与引线。接插件与整车线束待定。逐舱检漏、实测偏载与单舱进水试验待做。'
wb.save(p/'Hardware.xlsx')
(p/'说明.txt').write_text("""叶巡 F / 两侧浮力舱内置修订
CAD/Machine_F.step 是交付整机装配，毫米，可导入 Rhino、FreeCAD 或支持 STEP 的云 CAD。Buoyancy_bay.step 将一侧舱体、隔板、舱盖、三组探头与支承单列。Dock.step 是同坐标系下的岸站。顶层外观件 continuous_body_skin 和 flush_service_panel 可单独隐藏。Blender/Yexun_F.blend 是整机带材质场景，CAD 的尺寸以 STEP 为准。打开 A3.pdf 可按原大打印两页，Engineering.pdf 给出改版前后与实算条件。

在 CAD_source 目录安装 Python、CadQuery、NumPy 后，依次运行 model.py 和 refine.py，生成 Machine_F.step。dock.py 独立重建岸站。Verification/verify_F.py 从 ../CAD 回读最终文件；Verification/stability.py 用浮舱外形与 SciPy 求静水力平衡，Verification/structure.py 用 NumPy、SciPy 求解单横臂载荷并导出 VTK。Control 是理想地图导航、回站联锁与动作状态的设计参考代码和算例，不接真实电机。

F 版采用外罩内的独立封闭舱，外层可进水和排水；实际水密性取决于拼焊与舱盖密封。左右舱间距1868 mm。总质量520 kg 是估算工况，未称重。无风浪且无纵倾时，70 kg 湿载横移350 mm，计算低侧舱顶干舷161 mm。此值是到封闭浮舱顶的距离。核对完整机体真实重心、纵倾、单舱破损和推进器吸入杂物情形后再开放水面作业。车尾堰唇名义工作位置比设计水线低8 mm，浮子的平衡、吃水和滤网过流需要在水槽实测。

工程验证限定于报告中的指定几何对、抽箱和若干浮堰角度。舵轮直径、采购设备、线圈、总线端子等按安装接口或包络设计。生成实体、支路表与运动逻辑供设计复核；制造前还需完整装配公差、展开与焊接工艺、材料定牌、供应商接口、线束、驱动软件标定及安全试验。
""",encoding='utf-8-sig')
out=d/'Yexun_RevF_CAD.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as a:
 def add(path,name):a.write(path,name)
 for n in ['Machine_F.step','Buoyancy_bay.step','wheel_face.dxf','wheel_face.step','gill_floor.dxf','gill_floor.step']:add(p/n,'CAD/'+n)
 add(w/'RevC/Dock.step','CAD/Dock.step')
 for n in ['model.py','refine.py','bodywork.py']:add(p/n,'CAD_source/'+n)
 add(w/'RevC/dock.py','CAD_source/dock.py')
 for n in ['parts_F.csv','verification.json','verification.csv','verify_F.py','stability.json','stability.py','bodywork.py','structure.py','structure.json','Bracket.vtk']:add(p/n,'Verification/'+n)
 for n in ['navigation.py','navigation.json','interlocks.py','dock_tests.csv','steering.py','wheel_modes.csv','motion_check.py','water_route.csv']:add(w/'RevC'/n,'Control/'+n)
 for n in ['hero','internal','service','bin','water','section','load','pull','dump']:add(p/(n+'.png'),'Renders/'+n+'.png')
 add(p/'Yexun_F.blend','Blender/Yexun_F.blend')
 for n in ['说明.txt','Hardware.xlsx']:add(p/n,n)
 for n in ['A3','Engineering']:add(d/('Yexun_RevF_'+n+'.pdf'),n+'.pdf')
 for n in ['LeafFlow_Research.txt','Yexun_Casebook.pdf']:add(d/n,'References/'+n)
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 assert len(z.namelist())==len(set(z.namelist()))
print('checked',out,out.stat().st_size)
