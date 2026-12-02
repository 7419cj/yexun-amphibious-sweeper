"""Blender 4.3; swap the two end bays per side in RAM, inspect retained RevM/A1 geometry."""
import hashlib
import json
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent


def tree(obj):
    points=[obj.matrix_world@v.co for v in obj.data.vertices]
    return BVHTree.FromPolygons(points,[face.vertices[:] for face in obj.data.polygons])


def install(scene):
    old=[o for o in scene.objects if o.name.startswith("M.CAD.reserve_block_")]
    if not scene.name.startswith("1:1") or len(old)!=12:
        raise ValueError("需含原有六个半舱对的 1:1 总装")
    keep=[o for o in old if o.name.split("_")[-2]=="1"]
    assert len(keep)==4
    group=old[0].users_collection[0]
    material=old[0].active_material
    for obj in old:
        if obj not in keep:
            bpy.data.objects.remove(obj,do_unlink=True)
    new=[]
    with np.load(root/"整机两舷前后换装网格_mm.npz") as meshes:
        for index in range(len(meshes.files)//2):
            name=f"A1-F 储备浮力端舱块 {index+1:02d}"
            mesh=bpy.data.meshes.new(name)
            mesh.from_pydata((meshes["v"+str(index)]/1000).tolist(),[],meshes["f"+str(index)].tolist())
            mesh.update()
            bm=bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0000001)
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            assert bm.calc_volume()>0 and all(e.is_manifold for e in bm.edges)
            bm.to_mesh(mesh)
            bm.free()
            obj=bpy.data.objects.new(name,mesh)
            group.objects.link(obj)
            if material:
                obj.data.materials.append(material)
            new.append(obj)
    bpy.context.view_layer.update()
    fixed=[o for o in scene.objects if o.name.startswith(("internal_tank_","cell_probe_","cell_cap_","cell_bulkhead_","cell_aft_ring_"))]+keep
    assert len(fixed)==24
    fixed_trees={o:tree(o) for o in fixed}
    hits=[]
    for obj in new:
        t=tree(obj)
        for obj2,test in fixed_trees.items():
            if t.overlap(test):
                hits.append((obj.name,obj2.name))
    assert not hits,hits
    return {"移除端舱原几何对象":8,"保留中舱原几何对象":len(keep),"新换入独立实体":len(new),
            "既有舱壁隔板后圈盖探头及中舱泡材网格对象":len(fixed),
            "逐配对网格检查次数":len(new)*len(fixed),"三角面相交":hits,
            "检查基础装配文件":Path(bpy.data.filepath).name,
            "基础文件SHA256":hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()}


if __name__=="__main__":
    (root/"总装试装复核.json").write_text(json.dumps(install(bpy.context.scene),ensure_ascii=False,indent=2))
