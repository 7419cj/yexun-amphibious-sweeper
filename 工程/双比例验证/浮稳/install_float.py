"""Install the model's compartmented pontoons into a Blender A0/A1 scene in metres."""
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def _ring(x0, x1, y0, y1, z):
    return [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]


def _sides(first, second):
    return [(first+i, first+(i+1)%4, second+(i+1)%4, second+i) for i in range(4)]


def _part(group, name, vertices, faces, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(a/1000.0 for a in point) for point in vertices], [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if not all(e.is_manifold for e in bm.edges):
        raise ValueError(name + " 非流形")
    volume = bm.calc_volume(signed=True)*1e9
    if volume <= 0:
        raise ValueError(name + " 法向或体积错误")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    obj["材料实体体积_mm3"] = volume
    return obj


def _box(group, name, bounds, material):
    x0, x1, y0, y1, z0, z1 = bounds
    vertices = _ring(x0, x1, y0, y1, z0) + _ring(x0, x1, y0, y1, z1)
    faces = [(3, 2, 1, 0), (4, 5, 6, 7)] + _sides(0,4)
    return _part(group, name, vertices, faces, material)


def _shell(group, label, y0, y1, material):
    vertices = _ring(-100, 93, y0, y1, 21.2) + _ring(-100, 93, y0, y1, 79.7)
    vertices += _ring(-99, 92, y0+1, y1-1, 22.2) + _ring(-99, 92, y0+1, y1-1, 79.7)
    faces = [(3, 2, 1, 0), (8, 9, 10, 11)]
    faces += _sides(0,4) + _sides(4,12) + _sides(12,8)
    return _part(group, "A1 M02 开口浮舱壳 "+label, vertices, faces, material)


def _bounds(obj):
    points = [obj.matrix_world @ Vector(corner)*1000 for corner in obj.bound_box]
    return tuple(tuple(f(p[i] for p in points) for i in range(3)) for f in (min,max))


def _depth(a, b):
    return [min(a[1][i], b[1][i])-max(a[0][i], b[0][i]) for i in range(3)]


def _tree(obj):
    vertices = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return BVHTree.FromPolygons(vertices, [f.vertices[:] for f in obj.data.polygons])


def _fit_neighbours(scene):
    """Machine pockets in the decorative panels and seat the load spreaders at the new walls."""
    import numpy as np
    # Use the same solid conversion as the preceding post-slot operation on the fairings.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent/"装配与对位"))
    from finish_geometry import solid
    from manifold3d import Manifold

    def replace_mesh(obj, shape):
        assert len(shape.decompose())==1 and shape.volume()>0
        mesh=shape.to_mesh64()
        old=obj.data
        obj.data=bpy.data.meshes.new(obj.name+" 浮舱避让")
        obj.parent=None
        obj.matrix_world=Matrix.Identity(4)
        obj.data.from_pydata((mesh.vert_properties[:,:3]/1000).tolist(),[],mesh.tri_verts.tolist())
        obj.data.update()
        for material in old.materials:
            obj.data.materials.append(material)

    covers=[o for o in scene.objects if o.name.startswith("M01-") and o.type=="MESH"]
    assert len(covers)==6
    rows=[]
    for cover in covers:
        lo,hi=_bounds(cover)
        original=solid(cover)
        # Keep the existing slots, seams and fastener locations. Expose the pontoon below the fairing.
        lower_y=75.4 if hi[1]>0 else -109.6
        cutter=Manifold.cube([194.2,34.2,60.7]).translate([-100.6,lower_y,20.6])
        revised=original-cutter
        rows.append({"件名":cover.name,"浮舱修整前_mm3":round(original.volume(),3),
                     "修整后_mm3":round(revised.volume(),3),"保留体积分数":round(revised.volume()/original.volume(),4)})
        replace_mesh(cover,revised)
    spreaders=[o for o in scene.objects if o.name.startswith("hull_load_spreader_")]
    arms=[o for o in scene.objects if o.name.startswith("float_crossarm_")]
    prop=[o for o in scene.objects if o.name.startswith("有护网的微型推进盒")]
    posts=[o for o in scene.objects if o.name.startswith("A1 跨肩支座安装腿")]
    assert [len(g) for g in (spreaders,arms,prop,posts)]==[4,4,2,4]
    for plate in spreaders:
        lo,hi=_bounds(plate)
        sign=1 if hi[1]>0 else -1
        plate_shape=solid(plate).translate([0,-1.05*sign,0])
        # Recess at the upper edge of the 0.6-mm load spreader where the airbag bridge upright passes.
        for post in posts:
            a,b=(np.array(c) for c in _bounds(post))
            if abs((a[0]+b[0]-lo[0]-hi[0])/2)<1 and a[1]*sign>0:
                a-=.15
                b+=.15
                cut=Manifold.cube(b-a).translate(a)
                plate_shape=plate_shape-cut
        replace_mesh(plate,plate_shape)
    for arm in arms:
        lo,hi=_bounds(arm)
        sign=1 if hi[1]>0 else -1
        # The inner end stays bolted to the frame. Shorten its outer end to the inner face of its plate.
        matrix=arm.matrix_world.copy()
        for vertex in arm.data.vertices:
            point=matrix@vertex.co
            length=abs(point.y*1000)
            point.y=sign*(44+(length-44)*(75.15-44)/(76.2-44))/1000
            vertex.co=matrix.inverted()@point
        arm.data.update()
    for obj in prop:
        sign=1 if _bounds(obj)[1][1]>0 else -1
        m=obj.matrix_world.copy()
        m.translation.y-=sign*.0006
        obj.matrix_world=m
    bpy.context.view_layer.update()
    assert all(not _tree(panel).overlap(_tree(post)) for panel in covers for post in posts)
    return {"外罩切口单侧避空_mm":.60,"装配修整后的六片外罩":rows,
            "罩片单独连通实体数":6,"罩片与四支腿三角网格相交配对":0,
            "两侧浮舱和承力贴片间预留胶层_mm":.25,
            "承力贴片与支腿避空_mm":.15,"四横臂外端截短_mm":1.05,
            "推进盒向内移动_mm":.6,"推进盒与浮舱侧面净距_mm":.5}


def install(scene):
    """Replace the two rectangular envelopes. Return measurements and other-module contacts."""
    olds = [o for o in scene.objects if o.name.startswith("薄壁浮舱包络")]
    if len(olds)!=2 or not scene.name.startswith("1:10"):
        raise ValueError("需含左右两个原浮舱包络的 1:10 场景。")
    foam_mat = bpy.data.materials.get("M02闭孔泡材") or bpy.data.materials.new("M02闭孔泡材")
    foam_mat.diffuse_color = (.83,.66,.26,1)
    parts = []
    foams = []
    dividers = []
    shells = []
    lids = []
    ends = (-100.,-39.,31.,93.)
    for old in olds:
        group = old.users_collection[0]
        mat = old.active_material
        lo,hi = _bounds(old)
        side = 1 if lo[1]>0 else -1
        y0,y1 = sorted([76.*side,109.*side])
        expected = [-100, y0, 21.2, 93, y1, 80.7]
        if max(abs(a-b) for a,b in zip(lo+hi,expected))>.01:
            raise ValueError("浮舱包络尺寸改变，请同步重算浮稳。")
        label = "左" if side==1 else "右"
        shell = _shell(group, label, y0, y1, mat)
        lid = _box(group, "A1 M02 一体封舱盖 "+label, (-100,93,y0,y1,79.7,80.7), mat)
        lid["接合条件"] = "周边与两处分舱顶边连续粘封；可整体更换浮舱。胶缝与耐久待验证。"
        lids.append(lid)
        shells.append(shell)
        for i,x in enumerate(ends[1:-1]):
            divider = _box(group, f"A1 M02 水密隔板 {i+1} "+label, (x-.4,x+.4,y0+1,y1-1,22.2,79.7), mat)
            dividers.append(divider)
        yy = sorted([77.2*side,106.7*side])
        for i,(a,b) in enumerate(zip(ends,ends[1:])):
            block = _box(group, f"A1 M02 闭孔泡材 {i+1} "+label, (a+1,b-1,*yy,22.4,78.2), foam_mat)
            foams.append(block)
        bpy.data.objects.remove(old, do_unlink=True)
    parts = shells+lids+dividers+foams
    bpy.context.view_layer.update()
    metrics = {"壳_盖_隔板_泡材数量":[len(g) for g in (shells,lids,dividers,foams)],
               "浮舱外形_mm":[193.,33.,59.5],"壳底侧端及盖厚_mm":1.0,
               "六块泡材合计_mL":round(sum(o["材料实体体积_mm3"] for o in foams)/1000,3),
               "四片净隔板体积_cm3":round(sum(o["材料实体体积_mm3"] for o in dividers)/1000,3),
               "两只壳盖合计体积_cm3":round(sum(o["材料实体体积_mm3"] for o in shells+lids)/1000,3),
               "已核对_胶接接触":"隔板侧面、底边和顶边名义贴合，顶盖与壳沿连续贴合；首尾泡材端面与端壁内面齐平。",
               "泡材对长侧壁最小间隙_mm":.2,"泡材对底_盖间隙_mm":[.2,1.5],"泡材对相邻隔板最小间隙_mm":.6}
    assert abs(metrics["六块泡材合计_mL"]-615.642)<.01
    assert abs(metrics["两只壳盖合计体积_cm3"]-2*(193*33*59.5-191*31*57.5)/1000)<.001
    assert abs(metrics["四片净隔板体积_cm3"]-4*.8*31*57.5/1000)<.001
    # Independent quantitative checks for all inserted parts against inner-wall bounds.
    internals = dividers + foams
    for p in internals:
        lo, hi = _bounds(p)
        ly, hy = (77,108) if lo[1]>0 else (-108,-77)
        assert min(lo[0]+99,92-hi[0],lo[1]-ly,hy-hi[1],lo[2]-22.2,79.7-hi[2])>-.001
    for i,p in enumerate(internals):
        assert all(min(_depth(_bounds(p),_bounds(q)))<.001 for q in internals[:i])
    # Flag surface intersections or fully enclosed peer vertices, independent of material and group.
    metrics.update(_fit_neighbours(scene))
    boxes = {o:_bounds(o) for o in parts}
    trees = {o:_tree(o) for o in parts}
    intersections=[]
    for peer in scene.objects:
        if peer in boxes or peer.type!="MESH" or peer.hide_render or any(c.hide_render for c in peer.users_collection):
            continue
        pb = _bounds(peer)
        pts = None
        tree = None
        for p in parts:
            depths = _depth(pb, boxes[p])
            if min(depths)<.025:
                continue
            if tree is None:
                tree = _tree(peer)
            if trees[p].overlap(tree):
                kind="表面穿越或接触"
            else:
                # Test containment in a new part using closest-face normals.
                if pts is None:
                    pts=[peer.matrix_world @ v.co for v in peer.data.vertices]
                inside = False
                for point in pts:
                    nearest,n,idx,dist=trees[p].find_nearest(point)
                    if nearest is not None and (point-nearest).dot(n)<-.000025:
                        inside=True
                        break
                # Also catch a new part wholly contained in a peer (e.g. a visual envelope).
                if not inside:
                    for v in p.data.vertices:
                        point=p.matrix_world @ v.co
                        nearest,n,idx,dist=tree.find_nearest(point)
                        if nearest is not None and (point-nearest).dot(n)<-.000025:
                            inside=True
                            break
                if not inside:
                    continue
                kind="内含候选，复核外购件实体"
            intersections.append([p.name,peer.name,kind,[round(d,3) for d in depths]])
    metrics["其他模块几何筛查_候选配对及AABB交叠深mm"] = intersections
    return metrics


if __name__ == "__main__":
    path=Path(__file__).resolve().parent/"模型浮舱装配几何复核.json"
    path.write_text(json.dumps(install(bpy.context.scene),ensure_ascii=False,indent=2))
