"""Build candidate assemblies from A0. Coordinates are mm; Blender holds metres."""
import hashlib
import json
import math
import os
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

folder = Path(__file__).resolve().parent
source = Path(bpy.data.filepath)
full = bpy.context.scene.name.startswith("1:1 ")
s = 1 if full else .1
prefix = "整机" if full else "模型"
destination = Path(os.environ.get("YEXUN_A1_DIR",str(folder / "装配")))
destination.mkdir(parents=True,exist_ok=True)
scene = bpy.context.scene
scene.name = ("1:1" if full else "1:10")+" A1 计算候选装配"
objects = list(scene.objects)

def bbox(obj):
    verts = [obj.matrix_world @ Vector(v)*1000. for v in obj.bound_box]
    return tuple(tuple(fn(p[i] for p in verts) for i in range(3)) for fn in (min,max))

def centered(b):
    return [(x+y)/2 for x,y in zip(*b)]

def overlap_depth(a,b):
    return [min(i,j) - max(k,l) for i,j,k,l in zip(a[1],b[1],a[0],b[0])]

def geom(name, coords, faces, group, mat=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([[v/1000 for v in p] for p in coords], [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges) and bm.calc_volume() > 0
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name,mesh)
    group.objects.link(obj)
    if mat:
        mesh.materials.append(mat)
    return obj

def ring(center,axis,A,B):
    d1,d2 = (0,2) if axis==1 else (0,1)
    pts=[]
    for u,v in ((-1,-1),(1,-1),(1,1),(-1,1)):
        p=list(center)
        p[d1] += A*u/2
        p[d2] += B*v/2
        pts.append(p)
    return pts

def prism(name,a,b,axis,A,B,group,material,wall=None):
    pts = ring(a,axis,A,B)+ring(b,axis,A,B)
    faces = [(i,(i+1)%4,(i+1)%4+4,4+i) for i in range(4)]
    if wall:
        pts+=ring(a,axis,A-2*wall,B-2*wall)+ring(b,axis,A-2*wall,B-2*wall)
        faces += [(8+i,12+i,12+(i+1)%4,8+(i+1)%4) for i in range(4)]
        for n in (0,4):
            faces += [(n+i,n+8+i,n+8+(i+1)%4,n+(i+1)%4) for i in range(4)]
    else:
        faces += [(0,1,2,3),(4,5,6,7)]
    return geom(name,pts,faces,group,material)

stats={"来源":source.name,"来源SHA256":hashlib.sha256(source.read_bytes()).hexdigest()}
sections = ([(70,22,4),(44,40,3),(44,24,2)] if full else [(6,2.2,.5),(5,4,.5),(4.4,2.4,.4)])
tags = ["跨肩支座安装腿","气囊跨肩支座","外侧落脚"]
supports=[]
for obj in objects:
    role = next((i for i,t in enumerate(tags) if obj.name.startswith(t)),None)
    if role is None:
        continue
    lower,upper=bbox(obj)
    middle=centered((lower,upper))
    axis=1 if role==1 else 2
    a,b=list(middle),list(middle)
    a[axis],b[axis]=lower[axis],upper[axis]
    width,depth,wall=sections[role]
    if role==1:
        a[2]=b[2]=897*s+depth/2
    new=prism("A1 "+obj.name,a,b,axis,width,depth,obj.users_collection[0],obj.active_material,wall)
    new["截面_宽高壁厚_mm"]=[float(i) for i in sections[role]]
    supports.append(new)
    bpy.data.objects.remove(obj,do_unlink=True)
assert len(supports)==12
stats["空心支座构件数"]=len(supports)

if not full:
    # Dry-cartridge installation envelope. Leave electrical tail access behind the motor.
    wheels=[o for o in scene.objects if o.name.startswith("轮驱盒 X")]
    battery=[o for o in scene.objects if any(c.name.startswith("M07 电池") for c in o.users_collection)]
    before=[bbox(o) for o in battery]
    bx=25.
    for o in battery:
        o.location.x+=bx/1000.
    bpy.context.view_layer.update()
    after=[bbox(o) for o in battery]
    drive=[]
    for old in wheels:
        cx,cy,_=centered(bbox(old))
        cz=15.5  # Match the wheel/hub centreline in the installed assembly.
        sign=1 if cy>0 else -1
        group=old.users_collection[0]
        mat=old.active_material
        suffix=f" X{cx:.1f} "+("左" if sign>0 else "右")
        # 32-mm body, 3-mm D shaft (9..10 long). Space for plug and board projection assessed separately.
        motor=prism("5139本体包络"+suffix,(cx,sign*10,cz),(cx,sign*42,cz),1,10,12,group,mat)
        case=prism("可拆轮驱干盒套筒候选"+suffix,(cx,sign*4,cz),(cx,sign*43.7,cz),1,16,18,group,mat,1.2)
        for axial in (4.,42.5):
            endplate=prism("端盖毛坯待配孔"+suffix,(cx,sign*axial,cz),(cx,sign*(axial+1.2),cz),1,13.6,15.6,group,mat)
            endplate["待定"]="输出端孔、轴封和后盖穿线件按供应件尺寸配作"
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=.0015,depth=.010,
            location=(cx/1000,sign*.047,cz/1000),rotation=(math.pi/2,0,0))
        shaft=bpy.context.object
        shaft.name="输出轴外圆参考"+suffix
        for c in list(shaft.users_collection):
            c.objects.unlink(shaft)
        group.objects.link(shaft)
        case["选型边界"]="密封结构及电缆弯曲未定版。套筒内腔不代表电机获准浸没。"
        drive.append(case)
        bpy.data.objects.remove(old,do_unlink=True)
    bpy.context.view_layer.update()
    def collisions(parts):
        return sum(min(overlap_depth(bbox(m),b))>1e-4 for m in drive for b in parts)
    for results,label in ((before,"原托盘相交配对数"),(after,"后移托盘相交配对数")):
        stats[label]=collisions(results)
    assert stats["原托盘相交配对数"]>0 and stats["后移托盘相交配对数"]==0
    stats["托盘后移_mm"]=bx
    stats["托盘前缘至前轮驱壳纵向净距_mm"]=round(min(x[0][0] for x in after)-max(bbox(o)[1][0] for o in drive if centered(bbox(o))[0]<0),2)
    # Scan all visible non-vehicle groups with a bounding-box upper bound, then record unresolved pairs.
    def others(o):
        return any(c.name.startswith(("M02 ","M04 ","M05 ","M06 ","M08 ","M12 ")) for c in o.users_collection)
    pairs=[]
    for tested in battery+drive:
        for peer in scene.objects:
            if peer.type!="MESH" or not others(peer):continue
            depth=overlap_depth(bbox(tested),bbox(peer))
            if min(depth)>.025:
                pairs.append((tested.name,peer.name,[round(v,2) for v in depth]))
    stats["托盘及驱动壳与其他选定模块AABB重叠待细核"]=pairs
    stats["9至10mm轴与旧轮毂Y49.4开始的名义插入_mm"]=[1.6,2.6]
    

tx = next(o for o in scene.objects if o.name.startswith("发射端密封盒包络"))
tx["候选轴向止边_mm"]=2.0 if full else .5
tx["候选俯仰偏航各方向_deg"]=1.5
stats["充电座"]="限制角度是机械限位设计目标，真实弹性座及止挡尚待配制。"
bpy.context.view_layer.update()
stats["跨肩柱与A0外罩相交提示"]=[]
from mathutils.bvhtree import BVHTree
def tree(obj):
    return BVHTree.FromPolygons([obj.matrix_world @ v.co for v in obj.data.vertices],
                                [face.vertices[:] for face in obj.data.polygons])
for support in supports:
    if "安装腿" not in support.name:continue
    t=tree(support)
    for obj in scene.objects:
        if not obj.name.startswith(("F01-","M01-")) or min(overlap_depth(bbox(support),bbox(obj)))<0:continue
        if t.overlap(tree(obj)):
            stats["跨肩柱与A0外罩相交提示"].append([support.name,obj.name])
import runpy
ops=runpy.run_path(str(folder/"finish_geometry.py"))
stats.update(ops["finish"](scene, full, destination, stats["跨肩柱与A0外罩相交提示"]))
modules=folder.parent
stats["作业机构装入对象数"]=len(runpy.run_path(str(modules/"作业机构"/"install_screen.py"))["install"](scene, "F" if full else "M").objects)
if full:
    runpy.run_path(str(modules/"结构"/"install_frame.py"))["install"](scene)
    stats["车架"]="A5 前中后横梁，保留顶面和端部搭接"
    foam=modules/"浮稳"/"整机储备浮力"/"fit_reserve.py"
    stats["整机端部泡材"]=runpy.run_path(str(foam))["install"](scene)
else:
    stats["轮驱模块安装对象数"]=len(runpy.run_path(str(modules/"作业机构"/"install_drive.py"))["install"](scene).objects)
    stats["A1双衬套输出轴咬合_mm"]=[7.05,8.05]
    stats["模型电池线束"]=runpy.run_path(str(folder/"install_jumper.py"))["install"](scene,destination)
    floatfile=modules/"浮稳"/"install_float.py"
    stats["浮舱"]=runpy.run_path(str(floatfile))["install"](scene)
    stats["最终外罩"]=ops["export_model_panels"](scene,source.parent,destination,stats["浮舱"])
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(destination/(prefix+"_A1候选.blend")),compress=True)
(folder/(prefix+"装配适配.json")).write_text(json.dumps(stats,ensure_ascii=False,indent=2))
print(stats)
