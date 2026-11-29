"""Check the installed air head on the current vehicle. Run in Blender with -P."""
from pathlib import Path
import math
import hashlib
import json
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paved_intake import GROUP,PREFIX,CX,CY,PORT


def inspect(scene):
    group=scene.collection.children[GROUP]
    own=list(group.objects)
    others=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and
            o not in own and not o.name.startswith('STAGE')]
    deps=bpy.context.evaluated_depsgraph_get()
    def part(label):return group.objects[PREFIX+label]
    def mm(x):return round(x*1000,3)
    def bounds(obj):
        ev=obj.evaluated_get(deps);points=[ev.matrix_world@Vector(v) for v in ev.bound_box]
        return [(min(p[i] for p in points),max(p[i] for p in points)) for i in range(3)]
    def touches(box,other):
        return all(min(a[1],b[1])-max(a[0],b[0])>.000005 for a,b in zip(box,other))
    def tree(obj,xf=None):
        ev=obj.evaluated_get(deps);mesh=ev.to_mesh()
        try:
            matrix=ev.matrix_world if xf is None else xf@ev.matrix_world
            return BVHTree.FromPolygons([matrix@v.co for v in mesh.vertices],[f.vertices[:] for f in mesh.polygons])
        finally:ev.to_mesh_clear()
    def point(x,y,z):return Vector((x*.001,y*.001,z*.001))
    def paths(objects,rays):
        solids=[tree(o) for o in objects]
        failed=[]
        for number,(a,b) in enumerate(rays):
            d=b-a
            if any(t.ray_cast(a,d.normalized(),d.length)[0] is not None for t in solids):
                failed.append(number)
        return failed
    other_boxes=[bounds(o) for o in others];candidates=set();cache={};hits=[]
    own_trees={o:tree(o) for o in own}
    for o in own:
        bound=bounds(o)
        for target,other_box in zip(others,other_boxes):
            if not touches(bound,other_box):continue
            candidates.add(target.name)
            if target not in cache:cache[target]=tree(target)
            if own_trees[o].overlap(cache[target]):hits.append([o.name,target.name])
    # Sample the opening, including points 0.2 mm inside the nominal 84 x 50 bore.
    port_rays=[(point(CX+x,CY+y,124),point(CX+x,CY+y,144)) for x in (-41.8,0,41.8) for y in (-24.8,0,24.8)]
    blocked=paths(own,port_rays)
    px,py=PORT
    air=[(point(px+x,py+y,110),point(px+x,py+y,182)) for x,y in [(0,0),(6,0),(-6,0),(0,6),(0,-6)]]
    air_blocked=paths(own,air)
    fixed=[part('固定承力法兰')]+[o for o in own if '上法兰开口叉' in o.name or '折边吊架' in o.name]
    fixed_trees={o:tree(o) for o in fixed};sweep=[]
    # Hands back the nut and washer off by 5 mm, then swings the bolt about its true X-axis.
    for caption,side in [('内',1),('外',-1)]:
        pivot=point(CX,CY+side*42,120)
        shift=Matrix.Translation(pivot)
        for deg in [*range(0,61,5),62]:
            spin=shift@Matrix.Rotation(math.radians(-side*deg),4,'X')@shift.inverted()
            for name,retraction in [('摆栓芯轴',0),('摆栓螺纹段',0),('芯轴尾槽',0),('螺母防脱卡圈',0),('防滑手拧螺母',5),('螺母浮动垫圈翻边',5),('锁紧垫圈',4.9),('摆栓眼环',0)]:
                # Five complete turns bring the nut back to its original angular phase.
                xform=spin@Matrix.Translation((0,0,.001*retraction))
                probe=tree(part(caption+name),xform)
                for target,t in fixed_trees.items():
                    if probe.overlap(t):sweep.append([caption,deg,name,target.name])
    bottom=max(bounds(part('吸头承力法兰'))[2])
    top=min(bounds(part('固定承力法兰'))[2])
    gasket=bounds(part('矩形外缘面密封'))[2]
    source=Path(bpy.data.filepath)
    record={
        '总装文件':source.name,'总装SHA256':hashlib.sha256(source.read_bytes()).hexdigest(),
        '版本与边界':'静止装配，尺寸单位 mm。新增件为布置假设；材料硬度、螺纹及锁紧预载、回风压力、排量、密封、水密、泥沙耐久、拆装可达性和承载均待选型或样机试验。',
        '原界面':'吹吸头与上升管交界 z=134。原管道净孔 84×50。气刀开放侧加装过渡接头。气刀头为纯气路，穿板母接头上端为待对接的洁净回风支路。',
        '新增或改形零件数':len(own),'静止对照在车网格数':len(others),'对照候选网格数':len(candidates),
        '静止新增件对保留网格相交':hits,
        '计算_法兰座面距离_mm':mm(top-bottom),'计算_面密封装配厚度_mm':mm(gasket[1]-gasket[0]),
        '计算_主吸道直线数':len(port_rays),'主吸道被新增件挡住的射线':blocked,
        '计算_回风插接处直线数':len(air),'回风直通孔被挡射线':air_blocked,
        '计算_快接锁珠数':sum(o.name.startswith(PREFIX+'快接锁珠') for o in own),
        '摆栓检查':'螺母退5圈/5 mm，防脱垫圈随动4.9 mm；两侧由0°至60°每5°采样，再查62°端点。对照固定上法兰、叉耳及吊架。','摆栓与固定件相交':sweep,
        '检修条件':'停机、隔离、泄压，使用维修架并托住吸头。松开两侧螺母并向外翻摆栓，上提回风滑套，保持上提让托台带吸头与公插一同下移；脱开后外移。反向装配后用轻拉确认闭锁。完整路径见吸头快拆完整动作复核。'
    }
    return record


if __name__=='__main__':
    result=inspect(bpy.context.scene)
    root=Path(__file__).resolve().parent
    (root/'吹吸头快拆与气路复核.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))
    assert not any(result[k] for k in ('静止新增件对保留网格相交','主吸道被新增件挡住的射线','回风直通孔被挡射线','摆栓与固定件相交'))
    assert abs(result['计算_法兰座面距离_mm']-1.8)<.01 and result['计算_快接锁珠数']==3
