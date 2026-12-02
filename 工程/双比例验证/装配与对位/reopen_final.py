"""Read the saved assembly as delivered, check key component geometry and write its evidence."""
import hashlib
import json
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene=bpy.context.scene
root=Path(__file__).resolve().parent
full=scene.name.startswith("1:1 ")
prefix="整机" if full else "模型"
assert "A1" in scene.name
assert not bpy.data.libraries
objects=list(scene.objects)
def names(start):return [o for o in objects if o.name.startswith(start)]
def bounds(o):
    points=[o.matrix_world@Vector(p)*1000 for p in o.bound_box]
    return [[fn(p[i] for p in points) for i in range(3)] for fn in (min,max)]
def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[f.vertices[:] for f in o.data.polygons])
posts=names("A1 跨肩支座安装腿")
covers=names("F01-" if full else "M01-")
assert len(posts)==4 and len(covers)==(32 if full else 6)
for post in posts:
    tp=tree(post)
    assert not any(tp.overlap(tree(o)) for o in covers)
assert len(names("M06｜可抽侧筛 A1"))==1
assert len(names("washthrough_floor_screen"))>=1 and len(names("inlet_float_weir"))>=1
tx=names("发射端密封盒包络")[0]
rx=names(("inductive_receiver_face","车端密封接收盒"))[0]
gap=bounds(tx)[0][0]-bounds(rx)[1][0]
assert abs(gap-(19.5 if full else 3.0))<.01
result={"场景":scene.name,"场景对象数":len(objects),"外链依赖":len(bpy.data.libraries),"外罩片":len(covers),
        "气囊支腿与外罩表面相交":0,"名义充电盒面距_mm":round(gap,3),
        "源文件SHA256":hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()}
if full:
    assert len(names("A1-F 储备浮力端舱块"))==12
    result["换装泡材件数"]=12
    beams=[o for o in objects if o.get("车架版本")=="A5"]
    assert len(beams)==3
    result["确认车架横梁"]=[list(o["矩形管宽高壁厚_mm"]) for o in beams]
else:
    assert [len(names(key)) for key in ("A1 M02 一体封舱盖","A1 M02 水密隔板","A1 M02 闭孔泡材")]==[2,4,6]
    result["左、右舱内部"]= {"顶盖":2,"隔板":4,"闭孔泡材":6}
    assert sum(o.get("构件")=="spindle" for o in objects)==4
    result["独立轮支承套数"]=4
    loom=names("battery_loom")[0]
    assert abs(loom["设计弯曲半径_mm"]-2.5)<.001
    result["跳线折线离散点"]=len(loom.data.splines[0].points)
(root/(prefix+"A1重开复核.json")).write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(result)
