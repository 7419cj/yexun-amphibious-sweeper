"""Blender check of the installed M04 assembly. Limited to nominal geometry, dimensions in mm."""
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from paved_belt import PREFIX, xyz, SHIFT_X, SHIFT_Z


def check(scene):
    dg=bpy.context.evaluated_depsgraph_get()
    objs=list(scene.objects)
    parts=[o for o in objs if o.type=='MESH' and o.name.startswith(PREFIX)]
    def named(part):return scene.objects[PREFIX+part]
    def bounds(o):
        vertices=[o.matrix_world@Vector(c) for c in o.bound_box]
        return [(min(v[i] for v in vertices),max(v[i] for v in vertices)) for i in range(3)]
    def points(o):return [o.matrix_world@v.co for v in o.data.vertices]
    def center(o):
        bb=bounds(o)
        return Vector([(lo+hi)/2 for lo,hi in bb])
    def mesh_tree(o):
        e=o.evaluated_get(dg);me=e.to_mesh()
        try:return BVHTree.FromPolygons([e.matrix_world@v.co for v in me.vertices],[f.vertices[:] for f in me.polygons])
        finally:e.to_mesh_clear()
    def mm(v):return round(v*1000,3)
    def vecmm(v):return [mm(x) for x in v]
    def radii(o,axis):
        return sorted(math.hypot(p.x-axis.x,p.z-axis.z) for p in points(o))
    def diameters(o,u):
        rs=radii(o,xyz(u,0,0));return [mm(2*rs[0]),mm(2*rs[-1])]
    assert parts and len([o for o in parts if o.name.startswith(PREFIX+'横挡板.')])==17
    lo,hi=[center(named(tag+'鼓.筒体')) for tag in ('从动','主动')]
    pitch=mm((hi-lo).length)
    angle=round(math.degrees(math.atan2(hi.z-lo.z,hi.x-lo.x)),3)
    belt=named('闭环输送带')
    bl,br=bounds(belt)[1];width=mm(br-bl)
    assert (angle,pitch,width)==(38.,1100.,552.)
    for u,tag in ((-550,'从动'),(550,'主动')):
        assert diameters(named(tag+'鼓.筒体'),u)==[60.,68.]
        assert diameters(named(tag+'轴.磨制轴颈'),u)==[20.,20.]
    # Probe the genuinely machined clearance in both cheeks at both tail adjustment endpoints;
    # bearing clamping screw holes and the middle of the keyway must be open too.
    for side in (-1,1):
        sid='左' if side<0 else '右'
        cheektree=mesh_tree(named('侧板.'+sid))
        def open_ray(u,n):
            p=xyz(u,side*270,n)
            assert cheektree.ray_cast(p,(0,side,0),.045)[0] is None,(sid,u,n)
        for du in (-5,5):
            for angle_deg in range(0,360,30):
                a=math.radians(angle_deg)
                open_ray(-550+du+10*math.cos(a),10*math.sin(a))
                for z in (-28,28):open_ray(-532+du+4*math.cos(a),z+4*math.sin(a))
        for u,tag in ((-550,'张紧端'),(550,'驱动端')):
            assert diameters(named('滚道内圈.'+tag+'.'+sid),u)==[20.,28.]
            assert diameters(named('滚道外圈.'+tag+'.'+sid),u)==[35.6,42.]
            bb=bounds(named('滚道内圈.'+tag+'.'+sid))
            assert mm(bb[1][1]-bb[1][0])==12.
    # The key penetrates the original circular form: verify the machined flats in both mating meshes.
    # Probe only this keyed axial stretch; circular bearing journals intentionally retain their full diameter.
    key_stations=[(named('主动轴.平键段.001'),322,348,9),(named('减速端.带键输出套'),322,349,11)]
    for component,y1,y2,n in key_stations:
        pos=xyz(550,y1-.1,n)
        assert mesh_tree(component).ray_cast(pos,(0,1,0),(y2-y1+.2)*.001)[0] is None,component.name
    gap=min(abs(bounds(named('侧板.左'))[1][1]-bl),
            abs(bounds(named('侧板.右'))[1][0]-br))
    assert mm(gap)==8.
    # Continuous brush sweep in the X/Z working plane. Edges are projected before measuring,
    # so the minimum may lie between vertices (and not at a sampled rotation angle).
    brush=scene.objects['pickup_drum'];axis=center(brush)
    strips=[o for o in objs if o.name.startswith('roller_strip_')]
    radius=max(math.hypot(p.x-axis.x,p.z-axis.z) for o in strips for p in points(o))
    def sweep_distance(v,w):
        a=Vector((v.x-axis.x,v.z-axis.z));b=Vector((w.x-axis.x,w.z-axis.z))
        d=b-a
        t=max(0,min(1,-a.dot(d)/d.length_squared)) if d.length_squared>1e-12 else 0
        return (a+t*d).length
    margin=1e3
    for o in parts:
        if bounds(o)[0][0]>-.30:continue
        verts=points(o)
        dd=min(sweep_distance(verts[e.vertices[0]],verts[e.vertices[1]]) for e in o.data.edges)
        margin=min(margin,dd-radius)
    assert margin>.003,margin
    # Static assembly. Other newly added M03/side/intake mechanisms are included when present.
    other=[o for o in objs if o.type=='MESH' and not o.hide_render and not o.name.startswith((PREFIX,'STAGE '))]
    boxes={o:bounds(o.evaluated_get(dg)) for o in parts+other};trees={};hits=[];pairs=0
    for a in parts:
        for b in other:
            if all(min(hi,hj)-max(lo,lj)>.00001 for (lo,hi),(lj,hj) in zip(boxes[a],boxes[b])):
                pairs+=1
                if a not in trees:trees[a]=mesh_tree(a)
                if b not in trees:trees[b]=mesh_tree(b)
                if trees[a].overlap(trees[b]):hits.append([a.name,b.name])
    # Existing rubber belt inner and drum outside faces have a designed tangency at R34.
    # Self-contact of the belt/standard fits and deformed loaded components are not inferred from this test.
    rim=[o for o in objs if o.name=='bin_rim'][0]
    discharge_x=hi.x
    opening=bounds(rim)[0]
    assert opening[0]<discharge_x<opening[1]
    return {
        '设计依据':'原硬件表 M04、RevM CAD。原包络圆柱和实心侧板改为可区分构件。',
        '计算_上端轴心XYZ_mm':vecmm(hi),'计算_下端轴心XYZ_mm':vecmm(lo),
        '布置假设_整架相对原坐标XYZ偏移_mm':[SHIFT_X,0,SHIFT_Z],
        '计算_带宽_mm':width,'计算_倾角_deg':angle,'计算_轴距_mm':pitch,
        '计算_主从鼓外径_mm':68,'假设_主从轴径_mm':20,'选型待定_四处轴承内外径及宽度_mm':[20,42,12],
        '计算_两侧最小带边至侧板内壁间距_mm':mm(gap),'复核_主动轴平键槽与电机输出套键槽射线':'通过',
        '布置假设_两尾端张紧槽轴向行程_mm':[-5,5],
        '复核_两端行程侧板轴孔与夹紧螺栓槽射线':'通过',
        '计算_主刷条刚体回转半径_mm':mm(radius),'计算_输送构件相对连续刷条扫掠圆柱的保守截面余量_mm':mm(margin),
        '计算_排料轴心处于仓沿前后范围':True,
        '复核_已比较M04网格数':len(parts),'复核_整车其他可见网格数':len(other),
        '复核_外接盒候选对':pairs,'复核_实际三角面交叉对':hits,
        '验证范围':'名义静止装配、皮带位于名义张紧位置。刷筒连续圆柱按原刷条外缘构造；软刷弯曲、皮带动态跑偏、挡板回程、轴承寿命、键连接疲劳、湿叶交接和满载防水/防堵均待台架及整机验证。滚动元件为布置表达，须根据真实载荷及供应商图纸选型。'
    }


if __name__=='__main__':
    doc=check(bpy.context.scene)
    dest=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else root/'铺装斜带传动接口复核.json'
    dest.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
    print('M04',json.dumps(doc,ensure_ascii=False))
    assert not doc['复核_实际三角面交叉对'],doc['复核_实际三角面交叉对']
