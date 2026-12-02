"""Install the A5 full-size crossmembers in a supplied Blender scene (metres).

The original shell, anchor planes, end cuts and individual object transforms
are preserved. Call install(scene); the caller owns output naming and saving.
"""

import bpy
import bmesh
from mathutils import Vector


def install(scene):
    specs = [(-780,349,45,4), (40,349,64,3), (770,287,40,4)]
    plan = []
    for i, (x, top, depth, wall) in enumerate(specs):
        prefix = f"crossmember_{i}"
        choices = [o for o in scene.objects if o.type=="MESH" and
                   (o.name==prefix or o.name.startswith(prefix+"."))]
        if len(choices)!=1:
            raise ValueError(f"Expected one {prefix} in {scene.name!r}; found {len(choices)}")
        obj = choices[0]
        if obj.library or obj.modifiers:
            raise ValueError(f"{obj.name}: install on a local, evaluated copy")
        verts = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
        lo,hi = [[float(fn(v[k] for v in verts)*1000) for k in range(3)] for fn in (min,max)]
        target = [x-29,-356.5,x+29,356.5,top]
        observed = [lo[0],lo[1],hi[0],hi[1],hi[2]]
        if any(abs(a-b)>.02 for a,b in zip(observed,target)):
            raise ValueError(f"{obj.name} is not the full-size baseline: {observed}")
        if abs(hi[2]-lo[2]-40)>.02 and abs(hi[2]-lo[2]-depth)>.02:
            raise ValueError(f"{obj.name} has an unexpected section height")
        plan.append((obj,x,top,depth,wall))
    records = []
    for obj,x,top,depth,wall in plan:
        inv = obj.matrix_world.inverted()
        bm = bmesh.new()
        ends = []
        for y in (-356.5,356.5):
            rings = []
            for t in (0,wall):
                x0,x1=x-29+t,x+29-t
                z0,z1=top-depth+t,top-t
                rings.append([bm.verts.new(inv@Vector((xx*.001,y*.001,zz*.001))) for xx,zz in
                              ((x0,z0),(x1,z0),(x1,z1),(x0,z1))])
            ends.append(rings)
        for i in range(4):
            j=(i+1)%4
            for side in (0,1):
                bm.faces.new([ends[side][0][i],ends[side][0][j],ends[side][1][j],ends[side][1][i]])
                bm.faces.new([ends[0][side][i],ends[1][side][i],ends[1][side][j],ends[0][side][j]])
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        world_volume=bm.calc_volume(signed=True)*abs(obj.matrix_world.to_3x3().determinant())*1e9
        expected_volume=713*(58*depth-(58-2*wall)*(depth-2*wall))
        assert abs(world_volume-expected_volume)<0.001*expected_volume, (obj.name, world_volume)
        mesh=bpy.data.meshes.new(obj.name+" A5 rect. tube")
        for material in obj.data.materials:
            mesh.materials.append(material)
        bm.to_mesh(mesh);bm.free()
        mesh.update()
        obj.data=mesh
        obj["车架版本"]="A5"
        obj["矩形管宽高壁厚_mm"]=[58.,float(depth),float(wall)]
        obj["端部连接"]="Y±356.5 保留原端头搭接；焊缝、开槽和端部压溃待样件确认"
        records.append({"对象":obj.name,"外形_宽深壁厚_mm":list(obj["矩形管宽高壁厚_mm"]),
                        "顶面Z_mm":top,"CAD材料体积_mm3":round(world_volume,2)})
    bpy.context.view_layer.update()
    return records
