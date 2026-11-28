"""Replay Rev L distance checks on the evaluated Rev M assembly. Requires python-fcl."""
from pathlib import Path
import os,sys
M=Path(__file__).resolve().parents[1];L=M.parent/'RevL';tmp=M/'_cache'
if 'bpy' in sys.modules:
    source=(L/'dump.py').read_text()
    source=source.replace('P=Path(__file__).resolve().parent','P=tmp').replace("b.data.texts['结构视图.py'].as_string();exec(txt,{})","b.data.texts['RevM_views.py'].as_string();exec(txt,{'selected_view':'lock'})")
    # Include near-side guard groups hidden only to illustrate the three-step storyboard.
    source=source.replace('b.context.view_layer.update();',"""for o in s.objects:
 if o.name.startswith('Dock.M.'):o.hide_render=False;o.hide_set(False)
b.context.view_layer.update();""")
    exec(compile(source,'RevM meshes','exec'))
else:
    import shutil
    shutil.copyfile(L/'parts_F.csv',tmp/'parts_F.csv')
    source=(L/'clearance.py').read_text().replace('P=Path(__file__).resolve().parent','P=tmp')
    source=source.replace("'continuous_body_skin'","'M.Skin.nose','M.Skin.service','M.Skin.aft'")
    extra="""
run('辅助电源箱 / 密封浮舱及输送侧板',grab('M.PDU.aux_tray'),grab('internal_tank_','conveyor_cheek_'),once)
run('配电冷板 / 浮舱及输送侧板',grab('M.CAD.pdu_coldplate'),grab('internal_tank_','conveyor_cheek_'),once)
run('浮舱肩部格栅 / 密封浮舱',grab('M.CAD.flank_louver'),grab('internal_tank_'),once)
guard=grab('Dock.M.upright','Dock.M.mesh_rail','Dock.M.mesh_stile','Dock.M.weldmesh','Dock.M.rear_bar','Dock.M.rear_spindle','M.CAD.station_foot')
run('抽箱 / 围护',binset,guard,pull)
run('翻箱 / 围护',binset,guard,tip)
run('翻转托架 / 围护',cradle,guard,[(str(a),rotY(a,(1962,0,805))) for a in range(0,121,2)])
for xc,k,tag in [(-282,-1,'FL'),(-282,1,'FR'),(664,-1,'RL'),(664,1,'RR')]:
 prefix='L.Wheel.'+tag+'.'
 run('旋转轮辐 / 防泥唇 '+tag,grab(prefix+'swept_spoke',prefix+'tread',prefix+'support_web'),grab('M.CAD.wheel_mud_lip_'+str(xc)+'_'+str(k)),[(str(a),rotY(a,(xc,545*k,155))) for a in range(0,360,5)])
"""
    source=source.replace('def write():',extra+'\ndef write():')
    source=source.replace("P/'名义装配间隙.csv'","M/'工程验证/名义装配间隙.csv'")
    exec(compile(source,'RevM clearance','exec'))
