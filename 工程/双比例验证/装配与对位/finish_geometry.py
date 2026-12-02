"""Cut replaceable fairings at actual mounting posts; Blender, manifold3d and numpy."""
import csv
import os
import struct
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

if os.environ.get("YEXUN_MANIFOLD"):
    sys.path.insert(0, os.environ["YEXUN_MANIFOLD"])
from manifold3d import Manifold, Mesh64


def bounds(obj):
    corners = np.array([tuple(obj.matrix_world @ Vector(v)) for v in obj.bound_box])*1000
    return corners.min(axis=0), corners.max(axis=0)


def solid(obj):
    verts = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices], dtype="float64")*1000
    obj.data.calc_loop_triangles()
    faces = np.array([t.vertices[:] for t in obj.data.loop_triangles], dtype="uint64")
    mesh=Mesh64(verts,faces)
    mesh.merge()
    shape=Manifold(mesh)
    if shape.is_empty() or shape.volume()<=0:
        raise ValueError((obj.name,shape.status()))
    return shape


def tree(obj):
    return BVHTree.FromPolygons([obj.matrix_world @ v.co for v in obj.data.vertices],
                                [face.vertices[:] for face in obj.data.polygons])


def write_stl(path, verts, faces):
    facets=verts[faces]
    normals=np.cross(facets[:,1]-facets[:,0],facets[:,2]-facets[:,0])
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    with path.open("wb") as out:
        out.write(bytes(80)+struct.pack("<I",len(faces)))
        for normal,tri in zip(normals,facets):
            out.write(struct.pack("<12fH",*normal,*tri.flatten(),0))


def finish(scene,full,destination,original_hits):
    margin=1.0 if full else .35
    prefix="整机" if full else "模型"
    target=destination/(prefix+"_替换罩片_STL_mm")
    target.mkdir(exist_ok=True)
    stats={}
    rows=[]
    for name in sorted({p[1] for p in original_hits}):
        obj=scene.objects[name]
        shape=solid(obj)
        old_volume=shape.volume()
        low,_=bounds(obj)
        original=shape
        holes=0
        for post,part in original_hits:
            if name!=part:
                continue
            a,b=bounds(scene.objects[post])
            a-=np.array([margin,margin,margin])
            b+=np.array([margin,margin,margin])
            cutter=Manifold.cube(b-a).translate(a)
            shape=shape-cutter
            holes+=1
        assert len(shape.decompose())==len(original.decompose())==1 and 0<shape.volume()<old_volume
        mesh=shape.to_mesh64()
        verts=mesh.vert_properties[:,:3].copy()
        faces=mesh.tri_verts.copy()
        old=obj.data
        obj.data=bpy.data.meshes.new(name+" 开避让口")
        obj.parent=None
        obj.matrix_world=Matrix.Identity(4)
        obj.data.from_pydata((verts/1000).tolist(),[],faces.tolist())
        obj.data.update()
        for mat in old.materials:
            obj.data.materials.append(mat)
        bpy.context.view_layer.update()
        for post,part in original_hits:
            if name==part:
                assert not tree(obj).overlap(tree(scene.objects[post])),(post,name)
        write_stl(target/(name+".stl"),verts-low,faces)
        rows.append((name,*[round(c,5) for c in low],holes,margin,round(old_volume-shape.volume(),3),int(shape.num_tri())))
    with (target/"装配原点与开口.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f)
        w.writerow(("零件","世界原点X_mm","Y_mm","Z_mm","开口数","单侧间隙_mm","去除体积_mm3","三角面数"))
        w.writerows(rows)
    stats["外罩更新"]={"更改件号":[r[0] for r in rows],"开口数":sum(r[4] for r in rows),"单侧间隙_mm":margin,"开口后支腿网格相交对数":0}
    if not full:
        test=[o for o in scene.objects if o.type=="MESH" and
              (o.name.startswith("可拆轮驱干盒套筒") or any(c.name.startswith("M07 电池") for c in o.users_collection))]
        others=[o for o in scene.objects if o.type=="MESH" and any(c.name.startswith(("M02 ","M04 ","M05 ","M06 ","M08 ","M12 ")) for c in o.users_collection)]
        hits=[]
        for a in test:
            lo,hi=bounds(a)
            ta=tree(a)
            for b in others:
                u,v=bounds(b)
                if np.min(np.minimum(hi,v)-np.maximum(lo,u))>.025 and ta.overlap(tree(b)):
                    hits.append((a.name,b.name))
        stats["选定托盘和轮驱与其余模块的表面三角片相交"]=hits
    return stats


def export_model_panels(scene, source_folder, destination, metrics):
    """Re-use exact archived local STL reference origins after all floating-body modifications."""
    folder=destination/"模型_替换罩片_STL_mm"
    with (source_folder/"M01_打印件坐标与包络_mm.csv").open(encoding="utf-8-sig",newline="") as f:
        original=list(csv.DictReader(f))
    records=[]
    for row in original:
        name=row["零件"]
        obj=scene.objects[name]
        shape=solid(obj)
        assert len(shape.decompose())==1 and shape.volume()>0
        mesh=shape.to_mesh64()
        origin=np.array([float(row["装配原点 "+axis]) for axis in "XYZ"])
        write_stl(folder/(name+".stl"), mesh.vert_properties[:,:3]-origin,mesh.tri_verts)
        records.append((name,*origin,2 if name.startswith("M01-2") else 0,.35 if name.startswith("M01-2") else "",.60,
                        round(float(row["体积 mm³"])-shape.volume(),3),int(shape.num_tri())))
    with (folder/"装配原点与开口.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f)
        w.writerow(("零件","A0世界原点X_mm","Y_mm","Z_mm","支腿开口数","支腿单侧间隙_mm","浮舱避空_mm","相对A0移除体积_mm3","三角面数"))
        w.writerows(records)
    assert len(records)==6 and not metrics["其他模块几何筛查_候选配对及AABB交叠深mm"]
    return {"最终罩片":[r[0] for r in records],"支腿开孔及浮舱避空合并":True}
