from pathlib import Path
from openpyxl import load_workbook
import json,zipfile,shutil
p=Path(__file__).parent;w=p.parents[1];root=p.parent;d=w/'shared/downloads';prior=w/'RevD';C=w/'RevC'
fit=json.loads((p/'fit.json').read_text());assert not fit['contact_gaps'] and not fit['other_overlap']
wb=load_workbook(prior/'release/Hardware.xlsx');ws=wb['本版装配校核'];ws['B2']='连续曲面肩罩、原有水密隔板、后站开口框、环护舷。前承载隔板位置 X = −390 mm。'
ws['B3']='两个接点中心距 940 mm；矩形管 80×48×5、净跨322、双6 mm渐变腹板，纵梁36×40×4。'
ws['C3']='理想固接横臂已做对比有限元。连接处焊缝、后框局部屈曲、立柱柔度及单侧冲击待测。'
wb.save(p/'Hardware.xlsx')
(p/'说明.txt').write_text(f"""叶巡 E / 侧浮舱连接修订

打开 CAD/Sweeper.step 和 Dock.step，两者坐标一致，单位 mm。Port_connection.step 可单独查看左侧支承与浮舱；整机可导入 Rhino 或 FreeCAD。Blender/Yexun_E.blend 含本版真实分件网格、灯光与表面材质。肩罩是外观件，前后两处承力结构与之分开。CAD_source/model.py 和 hull.py 生成完整 STEP，脚本只为本次改动件另外导出 STL。

相比 D 版，两前接点后移 50 mm，前舱壁与前接点均为 X = −390，后站位 X = 550，间距 940 mm。两块 6 mm 腹板、纵向矩形管、后开口框和可拆肩罩见实体。按改动铝件 2700 kg/m³、紧固件 7850 kg/m³ 及 CAD 净体积估算增加约 12.2 kg。实际焊材、涂层与称重待定。

Verification/intersections.csv 列出本次新接件的相邻实体交叠；8 组 M5 简化外径与攻丝底孔的重叠属于名义啮合。Verification/loadpath.csv 列出四处载荷通路的最短接触距离。结果只涵盖所列部件和相对位置。
Verification/structure.py 对原矩形管及加腹板矩形管使用三组同类实体网格。两处实际根部结构在此均按刚固处理。VTK 含细网格及位移矢量，坐标 x 为横臂跨度、z 为竖向；与整机 CAD 使用不同局部坐标系。
Verification/stability.py 和 hull.py 由真实浮舱实体计算淡水排量和横向静平衡；stability.json 给出重心高度敏感性和新增约12 kg 的情形。未计纵倾、自由液面、波浪或单舷碰撞，也未测试焊缝疲劳。外购电机、线圈、减速器等沿用安装包络，需供应商数据和样机试验完成制造放行。
""")
out=d/'Yexun_RevE_CAD.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 def add(src,n):z.write(src,n)
 for n in ['Sweeper.step','Port_connection.step','wheel_face.dxf','wheel_face.step','gill_floor.dxf','gill_floor.step']:add(p/n,'CAD/'+n)
 add(C/'Dock.step','CAD/Dock.step')
 for f in (prior/'checked/interfaces').iterdir():add(f,'CAD/Interfaces/'+f.name)
 for n in ['model.py','hull.py']:add(p/n,'CAD_source/'+n)
 add(C/'dock.py','CAD_source/dock.py');add(p/'Yexun_E.blend','Blender/Yexun_E.blend')
 for n in ['parts.csv','check.py','fit.json','loadpath.csv','intersections.csv','hull.py','hydro.json']:add(p/n,'Verification/'+n)
 for n in ['structure.py','structure.json','Bracket.vtk','stability.py','stability.json']:add(root/n,'Verification/'+n)
 for n in ['navigation.py','navigation.json','interlocks.py','dock_tests.csv','steering.py','wheel_modes.csv','motion_check.py','water_route.csv']:add(C/n,'Control/'+n)
 for n in ['hero','joint','frame','water','waterline']:add(p/(n+'.png'),'Renders/'+n+'.png')
 for n in ['Hardware.xlsx','说明.txt']:add(p/n,n)
 for n in ['Yexun_RevE_A3.pdf','Yexun_RevE_Engineering.pdf']:add(d/n,n)
with zipfile.ZipFile(out) as z:assert z.testzip() is None
print(out.stat().st_size,fit['names'],fit['candidate_pairs'])
