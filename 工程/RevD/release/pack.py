from pathlib import Path
import zipfile,json,csv
from openpyxl import load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter
p=Path(__file__).parent;root=p.parent.parent;dest=root/'shared/downloads';rev=root/'RevC';checked=p.parent/'checked';fea=p.parent
geo=json.loads((checked/'geometry.json').read_text());assert not geo['above_0_1mm3'],geo
wb=load_workbook(rev/'Hardware.xlsx')
sh=wb.create_sheet('本版装配校核',0)
for row in [
['总成','建模与实算内容','需要的外部依据'],
['浮舱','圆弧舱身、两隔板、环护舷、三检修盖、密封垫与螺钉。排水取自外形水下体积。','成形分片与焊缝；六格逐一检漏；空载与湿叶偏载浮稳。'],
['四条横臂','80×48×5 矩形管，净长 322。均载算例和三个网格在 FEA 文件夹。','连接刚度、焊接热影响区、偏心和冲击／循环载荷。'],
['配电与电池','可打开配电盒、安装板、穿壳接头、两根电源线、隔水电池箱、带孔压紧片。','所购接触器、熔断器、BMS 与驱动的接口图；内部电芯、PCB 铜箔与完整线束未建模。'],
['摄像与超声','导航盒含板轮廓、隔柱、镜筒、盖封、穿线件。侧超声移到浮舱外壁。','厂家针脚、探头视场、实际盲区和雨雾水面验证。'],
['集污箱','修订侧筛、双边导向与密封条；水平浮堰铰轴；底筛盖螺钉与下侧螺母。','湿叶堵筛试验；膜类逃逸率、维护力和滑轨公差。'],
['舵轮、推进和岸站','轮叉、轮胎、轮面、推进防护网、抽箱翻倒结构均有外部装配几何。','电机、齿轮箱、推进器、充电线圈仍按安装包络。岸站线圈供应商工作间隙与功率曲线待核。']]:
 sh.append(row)
for i,w in enumerate([21,79,75],1):sh.column_dimensions[get_column_letter(i)].width=w
for i,row in enumerate(sh):
 sh.row_dimensions[i+1].height=44 if i else 26
 for c in row:
  c.alignment=Alignment(wrap_text=True,vertical='center')
  if not i:c.fill=PatternFill('solid',fgColor='203F36');c.font=Font(color='FFFFFF',bold=True)
sh.freeze_panes='B2'
wb.save(p/'Hardware.xlsx')
(p/'打开文件.txt').write_text(f"""叶巡 · 修订 D    云端 CAD / 材质渲染 / 局部有限元

CAD/Sweeper.step 可导入 Rhino、FreeCAD 或其他支持 STEP 装配的软件，单位 mm。Dock.step 与整车共用坐标，车尾为 +X，地面 Z=0。模型原生生成源是 CadQuery / OpenCascade，不依赖 Rhino 插件。Deck、浮舱和配电盒已更新，旧版折板浮舱展开图不适用于本版。局部横臂另存为 crossarm.step。

Studio/Yexun_Studio.blend 含本版整车的分件网格、已打包的环境贴图、材质、相机及灯光。隐藏的截面示意件仅供插图。精确曲面和曲面编辑请打开 STEP。场景用 Blender 4.3，渲染引擎 Cycles。

FEA/crossarm.vtk 是三维实体有限元计算结果，可在 ParaView 中选 von_Mises_MPa 或 displacement_mm。fea.py 用 NumPy、SciPy、Matplotlib 计算。输入和三组网格结果见 fea_results.json。源程序使用 mm、N、MPa，未施加塑性、冲击及焊缝模型。

核查/parts.csv 给出 {geo['named_parts']} 个命名件的有效性及几何体积。fit_checks.csv 给出 {geo['sample_pairs']} 个装配样本的相交体积。只代表已列配对和位置；轴螺纹啮合、整车连续全姿态干涉、公差、IP 等级需另行验证。hydro.json 来自两浮舱外形积分，不计载荷偏心。

供电和采购约束见 Hardware.xlsx。已有模型中含外购件安装包络，厂家工程图、电路针脚、完整线束、焊缝与密封验证、样机试验齐备后方能出生产放行图。样机通电、满载航试和实测材料数据尚未取得。

复算：用 Python + CadQuery、SciPy、NumPy 在可写目录运行 CAD_source/model.py（与 hull.py 同目录），再运行 verify.py。岸站由 dock.py 生成。动态验证目录中的路径规划、转向和联锁是理想化控制算例，不是实机控制软件。
""")
pack=dest/'Yexun_RevD_CAD_FEA.zip'
with zipfile.ZipFile(pack,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 def add(src,d):z.write(src,d)
 add(p/'打开文件.txt','打开文件.txt');add(p/'Hardware.xlsx','Hardware.xlsx')
 for n in ['Sweeper.step','crossarm.step','gill_floor.dxf','gill_floor.step','wheel_face.dxf','wheel_face.step']:add(checked/n,'CAD/'+n)
 add(rev/'Dock.step','CAD/Dock.step')
 for item in sorted((checked/'interfaces').glob('*')):add(item,'CAD/Interfaces/'+item.name)
 add(checked/'details.py','CAD_source/details.py')
 for n in ['model.py','hull.py','verify.py']:add(checked/n,'CAD_source/'+n)
 add(rev/'dock.py','CAD_source/dock.py')
 for n in ['fea.py','crossarm.vtk','fea_results.json','fea.png']:add(fea/n,'FEA/'+n)
 for n in ['parts.csv','hydro.json','geometry.json','fit_checks.csv']:add(checked/n,'核查/'+n)
 for n in ['navigation.py','navigation.json','navigation.csv','interlocks.py','dock_tests.csv','wheel_modes.csv','steering.py','motion_check.py','water_route.csv']:add(rev/n,'动态验证/'+n)
 add(p/'Yexun_Studio.blend','Studio/Yexun_Studio.blend')
 for n in ['hero','reverse','dock','cut','float','nav','power','hatch','bin','wheel','water','power_open']:add(p/(n+'.png'),'Renders/'+n+'.png')
 for n in ['Yexun_RevD_A3.pdf','Yexun_RevD_Engineering.pdf']:add(dest/n,n)
with zipfile.ZipFile(pack) as z:assert z.testzip() is None
print(pack.stat().st_size)
