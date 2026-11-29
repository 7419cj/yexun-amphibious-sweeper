"""Reopen the released Blender assembly and sample the geometry of its two exchange axes."""
from pathlib import Path
import json
import bpy
from mathutils import Vector

s=bpy.context.scene
root=Path(__file__).resolve().parent
library=[Path(bpy.path.abspath(lib.filepath)) for lib in bpy.data.libraries]
assert library and all(path.is_file() for path in library)
a=s.objects['满仓 A / 水平轨迹']; b=s.objects['空仓 B / 水平轨迹']
vehicle=s.objects['车辆进出轨迹']
rim=next(o for o in a.children if o.name.split('.')[0]=='bin_rim')
rim_b=next(o for o in b.children if o.name.startswith('备用仓 / bin_rim'))
def bounds(o):
    p=[o.matrix_world@Vector(point) for point in o.bound_box]
    return tuple((min(v[i] for v in p),max(v[i] for v in p)) for i in range(3))
def mm(m):return round(m*1000,2)
def delta(u,v):return (u-v).length
s.frame_set(36)
ref=bounds(rim)
assert abs(ref[1][1]-ref[1][0]-.792)<.0001
lowest_pair_clearance=10.
for frame in range(1,271):
    s.frame_set(frame)
    ra,rb=bounds(rim),bounds(rim_b)
    for dim in (ra,rb):
        assert max(abs(dim[2][j]-ref[2][j]) for j in (0,1))<1e-5
        assert max(abs((dim[i][1]-dim[i][0])-(ref[i][1]-ref[i][0])) for i in (0,1,2))<1e-5
    for obj in (a,b):
        assert obj.matrix_world.to_quaternion().angle<1e-5
    xgap=max(rb[0][0]-ra[0][1],ra[0][0]-rb[0][1],0)
    ygap=max(rb[1][0]-ra[1][1],ra[1][0]-rb[1][1],0)
    lowest_pair_clearance=min(lowest_pair_clearance,(xgap*xgap+ygap*ygap)**.5)
    assert xgap>0 or ygap>0
    if 96 <= frame <=124:
        assert min(ra[0][0],rb[0][0])>1.30
    if 159<=frame<=270:
        assert delta(b.matrix_world.translation,vehicle.matrix_world.translation)<1.e-6
s.frame_set(124)
assert abs(a.location.y+1.05)<1e-5 and abs(b.location.y)<1e-5
doc={'检查对象':'两个仓口外接矩形和运动原点；零件全装配碰撞、后盖扫掠、受力、人员防护及充电性能待验证。',
     '计算_逐帧检查数':270,'计算_交换过程仓口同高':True,'计算_双仓姿态保持水平':True,
     '计算_双仓口平面包络最小间距_mm':mm(lowest_pair_clearance),'计算_横移端位满仓口横向范围_mm':[mm(v) for v in bounds(rim)[1]],
     '计算_横移端位空仓口横向范围_mm':[mm(v) for v in bounds(rim_b)[1]],'模型库依赖':[p.name for p in library]}
(root/'换仓运动复核.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(doc,ensure_ascii=False))
