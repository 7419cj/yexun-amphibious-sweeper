"""RevM PDU lid: recessed under-head face seals, nominal assembled state; metres."""
from pathlib import Path
import json
import math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def surface_tree(obj, graph):
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh()
    try:
        return BVHTree.FromPolygons([ev.matrix_world @ v.co for v in mesh.vertices],
                                    [tuple(f.vertices) for f in mesh.polygons])
    finally:
        ev.to_mesh_clear()


def install(scene):
    source = scene.objects['power_cover']
    group = bpy.data.collections.new('配电盒检修盖 · 螺钉孔密封')
    scene.collection.children.link(group)
    lid = source.copy()
    lid.data = source.data.copy()
    lid.name = 'WetSeal.配电盒止口盖板'
    group.objects.link(lid)
    for coll in list(source.users_collection):
        if coll in list(scene.collection.children_recursive) and not coll.library:
            coll.objects.unlink(source)
    assert source not in list(scene.objects)

    material = bpy.data.materials.new('EPDM 模压件（材料选型）')
    material.diffuse_color = (.035,.054,.049,1)
    material.use_nodes = True
    shader = material.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = material.diffuse_color
    shader.inputs['Roughness'].default_value = .57
    centres = [(x,y) for x in (-.171,.119) for y in (.402,.524)]
    z_lid = .766
    depth = .00060
    r_pocket = .00323
    # Compressed-section radii. The narrower free section can expand sideways.
    r_in, r_out = .00244,.00309
    free_thickness = .00075
    rings = []
    for x,y in centres:
        bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=r_pocket,
            depth=depth+.0005,location=(x,y,z_lid+(.0005-depth)/2))
        tool = bpy.context.object
        cut = lid.modifiers.new('螺钉头下浅沉孔','BOOLEAN')
        cut.operation='DIFFERENCE';cut.solver='EXACT';cut.object=tool
        bpy.context.view_layer.objects.active=lid
        bpy.ops.object.modifier_apply(modifier=cut.name)
        bpy.data.objects.remove(tool,do_unlink=True)
        profile=[(r_out,z_lid-depth),(r_out,z_lid),(r_in,z_lid),(r_in,z_lid-depth)]
        n=96
        vs=[(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n),z)
            for r,z in profile for i in range(n)]
        faces=[(k*n+i,k*n+(i+1)%n,((k+1)%4)*n+(i+1)%n,((k+1)%4)*n+i)
               for k in range(4) for i in range(n)]
        mesh=bpy.data.meshes.new('受压密封环');mesh.from_pydata(vs,[],faces);mesh.update()
        ring=bpy.data.objects.new('WetSeal.头下端面密封圈',mesh)
        mesh.materials.append(material);group.objects.link(ring);rings.append(ring)

    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    lid_tree=surface_tree(lid,dg)
    errors=[]
    for (x,y),ring in zip(centres,rings):
        screw=scene.objects[f'power_cover_screw_{round(1000*x)}_{round(1000*y)}']
        head=surface_tree(screw,dg);rubber=surface_tree(ring,dg)
        for i in range(48):
            a=math.tau*i/48;r=(r_in+r_out)/2
            px,py=x+r*math.cos(a),y+r*math.sin(a)
            def hit(tree,origin,direction):
                pos=tree.ray_cast(Vector((px,py,origin)),Vector((0,0,direction)))[0]
                assert pos is not None
                return pos.z
            floor=hit(lid_tree,z_lid+.001,-1)
            ceiling=hit(head,z_lid-.0001,1)
            bottom=hit(rubber,z_lid-.001,1);top=hit(rubber,z_lid+.001,-1)
            errors.extend((abs(ceiling-floor-depth),abs(ceiling-top),abs(bottom-floor)))
    assert max(errors)<.000004
    report={'位置':'车载配电盒检修盖四个原螺钉孔；沿用原周圈密封和螺钉轴线。',
            '新尺寸性质':'试制假设。圈料、规格、自由截面、硬度、盖板表面和尺寸公差待供应商及实物验证。',
            '假设_自由厚度_mm':free_thickness*1000,'设计_止口深度_mm':depth*1000,
            '计算_名义轴向压缩率_pct':round(100*(1-depth/free_thickness),1),
            '每圈抽查射线数':48,'密封圈数量':len(rings),
            '计算_压缩高度及上下贴合最大偏差_mm':round(max(errors)*1000,5),
            '验证范围':'模型仅核对名义压缩空间与贴合。未测压紧力、盖板挠度、长期压缩变形、漏水率或 IP 等级。'}
    Path(__file__).with_name('配电盒盖密封复核.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    install(bpy.context.scene)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)
