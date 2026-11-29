"""Index delivered Blender parts and add engineering interfaces to the existing RevM workbook."""
from pathlib import Path
import json
import os
import sys
import tempfile

HERE=Path(__file__).resolve().parent
SHEET='硬地清扫装配接口'
INDEX='硬地模型零件索引'
FIELDS=('基线与机构','动力或介质路径','固定与维护接口','试制前仍需确认')

def workbook_path():
    return next(p for p in (HERE.parents[1]/'RevM_机电接口与试制.xlsx',HERE/'RevM_机电接口与试制.xlsx') if p.is_file())

def export(rows):
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    target=workbook_path()
    book=load_workbook(target)
    for name in (SHEET,INDEX):
        if name in book:del book[name]
    interfaces=book.create_sheet(SHEET)
    interfaces.append(FIELDS)
    for row in (
        ('M03 / 主滚刷','减速电机经联轴器、阶梯轴和平键带动刷鼓。两端轴承将径向力传至支承板和车架。','检查电机法兰、轴肩与轴向挡件；拆装后复核刷轴同轴度、轴向游隙及喉口。','额定转矩、湿叶堵转、键强度、动平衡、轴承寿命和浸水轴封。'),
        ('M03 / 左右边刷','每只电机经输出套和立轴驱动可换刷盘。刷毛的工作外廓与刷盘的刚性外廓分开核对。','六方轴传扭，平轴肩和止退垫圈夹盘。维修支撑上从盘底用 5 mm 内六角取下中心螺钉和垫圈，再沿轴向退盘。','轴端配合、轴向定位、刷丝弯曲、接地压力、缠绕和湿区接头。'),
        ('M04 / 斜输送带','驱动端带动闭环挡板带，另一端由滑座调节张力。继承带宽 552 mm、倾角 38° 和两鼓轴距 1 100 mm。','横筋与橡胶带一体模压：候选筋高 6.5 mm，两端各 12 mm 收薄（设计假设）。鼓轴穿过侧板，释放张紧后换整条带，锁紧后校核防跑偏及刷筒净空。','张紧极位裕量、湿态摩擦、橡胶硬度与耐屈挠性、带厂最小绕鼓半径、轴承负荷及湿叶稳定入仓。'),
        ('土面适配件 / 负压吸口与回风','回风送至气刀；主吸道从吸头接至偏置上升管。风路接口与承力支架各有安装基准。','隔离泄压并托稳，松开两侧螺母并将摆栓翻出叉口。上提回风锁套并保持，托台带吸头与公插向下退出。','管件锁止/拔脱、密封压缩、负压泄漏、风量及软管运动空间。'),
        ('P-05 / 作业动力与反馈','沿用分支熔断、驱动、电机及速度/电流采样架构。模型定位电机端引出、密封或应力释放。','电气接口的功率端与反馈端分别标识；装配时记录实物接插件与线束规格。','端子、针脚、相序、熔断和线截面须按选定电机匹配。台架 6 V 电机不能直接作为整车选型。'),
        ('几何验证范围','表中“模型零件”逐项对应当前 Blender 物件名，材质栏记录渲染材质。','各机构专项与跨组网格复核见课程工程目录的 JSON。模型零件项数用于检索。','采购数量、供方型号、公差分配及材料证书以定型物料表和试验为准。')
    ):interfaces.append(row)
    parts=book.create_sheet(INDEX)
    parts.append(('机构','Blender 物件名','渲染材质','检查文件'))
    for group,name,material in rows:parts.append((group,name,material,'叶巡_多地表清扫总装.blend'))
    for sheet,widths in ((interfaces,(28,63,69,65)),(parts,(20,59,55,34))):
        sheet.freeze_panes='B2'
        sheet.auto_filter.ref=sheet.dimensions
        for i,width in enumerate(widths,1):sheet.column_dimensions[get_column_letter(i)].width=width
        for row in sheet.iter_rows():
            for c in row:
                c.alignment=Alignment(vertical='center',wrap_text=sheet==interfaces)
                if c.row==1:
                    c.fill=PatternFill('solid',fgColor='29463E');c.font=Font(name='等线',bold=True,color='FFF5DF')
                else:
                    c.font=Font(name='等线',size=11,color='1A302E')
                    if c.row%2==0:c.fill=PatternFill('solid',fgColor='E8F0EB')
            sheet.row_dimensions[row[0].row].height=31 if row[0].row==1 else (64 if sheet==interfaces else 20)
    with tempfile.NamedTemporaryFile(dir=target.parent,suffix='.xlsx',delete=False) as tmp:temp=Path(tmp.name)
    try:
        book.save(temp)
        os.replace(temp,target)
    finally:temp.unlink(missing_ok=True)

if __name__=='__main__':
    if '--write' in sys.argv:
        export(json.load(sys.stdin))
    else:
        import bpy,subprocess
        rows=[]
        for obj in bpy.context.scene.objects:
            if obj.get('paved_group') and obj.type in ('MESH','CURVE'):
                mats='、'.join(dict.fromkeys(slot.material.name for slot in obj.material_slots if slot.material))
                rows.append((obj['paved_group'],obj.name,mats))
        assert len({r[0] for r in rows})==4
        subprocess.run(['python3',str(Path(__file__).resolve()),'--write'],input=json.dumps(sorted(rows)),text=True,check=True)
        print('PAVED CATALOGUE',len(rows),workbook_path())
