"""Second camera on the soil pickup head. Its near inspection cover is removed in this photograph."""
from pathlib import Path
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parent;s=bpy.context.scene;cam=s.camera
def pos(x,y,z):return Vector(((-529-y)*.001,(x-541)*.001,z*.001))
world=s.world.node_tree;bg=world.nodes['Background']
env=world.nodes.new('ShaderNodeTexEnvironment');env.image=bpy.data.images.load(str(next(base/'素材/autumn_park_1k.hdr' for base in (root.parents[1],root.parent) if (base/'素材/autumn_park_1k.hdr').is_file())))
world.links.new(env.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.21
for m in bpy.data.materials:
    if not m.use_nodes:continue
    nt=m.node_tree;sh=nt.nodes.get('Principled BSDF')
    if not sh:continue
    tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=460 if '土层' in m.name else 2600
    tex.inputs['Detail'].default_value=2.3
    coords=nt.nodes.new('ShaderNodeNewGeometry');nt.links.new(coords.outputs['Position'],tex.inputs['Vector'])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.14 if '土层' in m.name else .11
    bump.inputs['Distance'].default_value=.0013 if '土层' in m.name else .000055
    nt.links.new(tex.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],sh.inputs['Normal'])
floor=bpy.data.materials.new('影棚 / 深色软光');floor.diffuse_color=(.070,.085,.083,1)
bpy.ops.mesh.primitive_plane_add(size=80,location=(0,0,-.0086));bpy.context.object.data.materials.append(floor)
c=pos(-170,-595,204);target=pos(-64,0,68)
cam.location=c;cam.rotation_euler=(target-c).to_track_quat('-Z','Y').to_euler();cam.data.type='PERSP';cam.data.lens=72
s.view_settings.view_transform='AgX';s.view_settings.exposure=-.41;s.cycles.samples=40
s.render.resolution_x=1050;s.render.resolution_y=650;s.render.filepath=str(root/'土面气刀与沉砂腔.jpg')
bpy.ops.render.render(write_still=True)
