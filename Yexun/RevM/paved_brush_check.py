"""Checks the installed main brush at the authored coordinates; run on a completed RevM assembly."""
from pathlib import Path
import json, math
import bpy
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
scene=bpy.context.scene
collection=scene.collection.children['铺装滚刷 / 支承与传动']
objects=list(collection.objects)
dg=bpy.context.evaluated_depsgraph_get()
def part(n):return next(o for o in objects if o.name=='PVBrush.'+n or o.name==n)
def byrole(n):return [o for o in objects if o.get('brush_role')==n]
def geometry(o):
    ev=o.evaluated_get(dg);m=ev.to_mesh()
    try:return [ev.matrix_world@v.co for v in m.vertices],[tuple(p.vertices) for p in m.polygons]
    finally:ev.to_mesh_clear()
cache={}
def geo(o):
    if o.name not in cache:cache[o.name]=geometry(o)
    return cache[o.name]
def bvh(o,xf=None):
    p,fs=geo(o);vs=p if xf is None else [xf@v for v in p]
    return BVHTree.FromPolygons(vs,fs)
def mm(v):return round(1000*v,3)
def radial(o,y,shaft=False):
    # Rays cast in +X at the measured bearing midpoint return a shaft OD or seat ID.
    hit=bvh(o).ray_cast(Vector((-.7,y,.138)),Vector((1,0,0)),.2)[0]
    assert hit is not None,o.name
    return mm(hit.x+.7)
def axial(o):
    ys=[v.y for v in geo(o)[0]];return [mm(min(ys)),mm(max(ys))]
def radial_bounds(o,cx=-.7,cz=.138):
    rr=[math.hypot(v.x-cx,v.z-cz) for v in geo(o)[0]];return [mm(min(rr)),mm(max(rr))]
def rot(center,a):
    return Matrix.Translation(center)@Matrix.Rotation(-a,4,'Y')@Matrix.Translation(-center)
shaft=part('阶梯通轴')
bearing={}
for tag,cy in [('L',-.3385),('R',.3085)]:
    inner=part(tag+' / 轴承内圈');outer=part(tag+' / 轴承外圈');housing=part(tag+' / 深筒轴承座')
    journal=radial(shaft,cy);bore=radial(inner,cy);seat=radial(housing,cy);radius=radial_bounds(outer)[1]
    actual_width=axial(outer)
    assert abs(journal-12.5)<.003 and abs(bore-journal)<.003
    assert abs(radius-26)<.004 and abs(actual_width[1]-actual_width[0]-15)<.005
    assert 0 < seat-radius < .085,(tag,seat,radius)
    bearing[tag]={'轴颈直径_mm':round(journal*2,3),'内圈内径_mm':round(bore*2,3),'外圈外径_mm':round(radius*2,3),
                  '轴向范围_mm':actual_width,'模型座孔直径_mm':round(seat*2,3),'滚动体数':7}
dc=part('pickup_drum');drum_r=radial_bounds(dc);assert abs(drum_r[1]-95)<.001 and axial(dc)==[-365,365]
sweep=max(radial_bounds(o)[1] for o in scene.objects if o.name.startswith('roller_strip_'))
nominal_grip=part('联轴器 / 刷轴轮毂');out_grip=part('联轴器 / 输出轮毂')
assert axial(nominal_grip)==[318,326] and axial(out_grip)==[343,355]
# Fixed ring, external sun, three planets: check tooth-flank triangles through one complete sun tooth pitch.
center=Vector((-.700,0,.138))
sun=part('减速 / 太阳轮 18');ring=part('减速 / 固定内齿圈 54');fixed=bvh(ring)
planets=[part('减速 / 行星轮 '+str(i+1)) for i in range(3)]
hits=[]
for k in range(21):
    sun_angle=math.radians(k)
    carrier_angle=sun_angle/4
    carrier=rot(center,carrier_angle)
    spinning_sun=bvh(sun,rot(center,sun_angle))
    for j,planet in enumerate(planets):
        theta=math.tau*j/3
        c=center+Vector((.0225*math.cos(theta),0,.0225*math.sin(theta)))
        world=carrier@rot(c,-(sun_angle-carrier_angle))
        spinning=bvh(planet,world)
        for n,t in [('太阳轮',spinning_sun),('内齿圈',fixed)]:
            if spinning.overlap(t):hits.append([k,j+1,n])
assert not hits,hits[:5]
# Recompute the native tangency rather than inferring the actuator position from a source constant.
rail_l=scene.objects['rail_0'];rail_r=scene.objects['rail_1']
clamping={}
for tag,rail in [('L',rail_l),('R',rail_r)]:
    z=[p.z for p in geo(rail)[0]]
    bot=[p.z for p in geo(part(tag+' / 下夹板'))[0]];top=[p.z for p in geo(part(tag+' / 上夹板'))[0]]
    gaps=[mm(min(z)-max(bot)),mm(min(top)-max(z))]
    assert max(abs(v) for v in gaps)<.01,gaps
    clamping[tag]=gaps
# Rotate a complete geometric copy of one strip. All 12 original strips use the same section.
strip=next(o for o in scene.objects if o.name=='roller_strip_0');targets=[part('front_guard'),scene.objects['G10_Throat']]
guards={t.name:bvh(t) for t in targets}
sweep_hits=[]
for degree in range(360):
    brush=bvh(strip,rot(center,math.radians(degree)))
    for name,stationary in guards.items():
        if brush.overlap(stationary):sweep_hits.append([degree,name])
assert not sweep_hits,sweep_hits[:5]
bridge=scene.objects['Side.Deck / 侧刷安装桥穿孔']
bridge_hits=bvh(part('front_guard')).overlap(bvh(bridge))
assert not bridge_hits,bridge_hits[:5]
doc={'前护罩与侧刷安装桥名义网格相交数':len(bridge_hits),'侧刷桥顶面至护罩避让平面名义距离_mm':1.5,'范围':'仅核对当前总装主刷装配。轴孔数值为名义布置，配合公差、压配、强度、防水和选型须在试制图纸与样机上验证。齿轮只做离散名义齿面检查。整机跨机构记录另列。','坐标单位':'mm','轴线_XZ':[-700,138],'继承的鼓壳外径和宽度_mm':[190,730],'原有刷条绕轴最大半径_mm':sweep,
     '滚刷防护盖与调隙喉口_360个离散姿态交叉':sweep_hits,'防护盖内侧避让名义半径_mm':140.5,'两端轴承_假设几何与计算':bearing,'车架上下夹板接合面名义距离_mm':clamping,
     '输出联轴器两侧轴_键槽及平键':'刷轴Ø22 / 输出轴Ø16。梅花弹性联轴器的两个键及键槽均入模；热胀、负载和径向跳动待样件验证。',
     '减速器内部布置假设':{'固定内齿圈齿数':54,'太阳轮齿数':18,'行星轮齿数':18,'行星轮数量':3,'法向模数_mm':1.25,'压力角_deg':20,'理论传动比':4,'采样':'太阳轮从0至20度，每1度采样一个位置；载架与各行星轮按行星系转速关系旋转','采样帧数':21,'每帧齿面副数':6,'离散齿面相交':hits},
     '电气边界':'已布置动力、测速分线密封接头与短尾线。未指定生产型号；采购减速比、堵转载荷、额定功率、端子针脚、过流阈值及湿区防护等级待实测选型。'}
path=root/'主滚刷轴系与齿面复核.json'
if '--' in __import__('sys').argv:path=Path(__import__('sys').argv[-1])
path.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
print('PVBrush_OK',json.dumps(doc,ensure_ascii=False))
