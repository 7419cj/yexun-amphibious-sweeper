"""Render an explanatory cut of the M.2 collection bin without writing to the master."""
from pathlib import Path
import json
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parent
master=bpy.context.scene
master.frame_set(1)
scene=bpy.data.scenes.new('集叶箱剖视')
bpy.context.window.scene=scene
keep=('screen_guide','screen_rest','inlet_','weir_','floor_nut_','floor_fastener_')
names={'bin','bin_rim','gill_screen_5mm','washthrough_floor_screen'}
parts={}
for original in master.objects:
    if original.name not in names and not original.name.startswith(keep):
        continue
    obj=original.copy()
    world=original.matrix_world.copy()
    obj.parent=None
    obj.animation_data_clear()
    obj.matrix_world=world
    obj.hide_render=False
    scene.collection.objects.link(obj)
    parts[original.name]=obj
def centre(obj):
    return sum((obj.matrix_world@Vector(v) for v in obj.bound_box), Vector())/8
import sys
sys.path.insert(0,str(root))
from bin_finish import update
update(parts)
# Remove only the upper corner of the housing in the illustration, keeping the screens and weir in place.
c=centre(parts['bin'])
bpy.ops.mesh.primitive_cube_add(size=1, location=c+Vector((.25,.20,.265)))
tool=bpy.context.object
tool.dimensions=(.80,.80,.44)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
rounded_cut=tool.modifiers.new("Section transition R48","BEVEL");rounded_cut.width=.048;rounded_cut.segments=14
bpy.context.view_layer.objects.active=tool;bpy.ops.object.modifier_apply(modifier=rounded_cut.name)
tool.hide_render=True
for name in ('bin','bin_rim'):
    cut=parts[name].modifiers.new('Illustration section','BOOLEAN')
    cut.operation='DIFFERENCE';cut.solver='EXACT';cut.object=tool
# A fresh metal surface at the cut and a submillimetre edge catch separate the
# section plane from the powder-coated external skin in the illustration.
section=bpy.data.materials.new('Cut edge / exposed alloy');section.use_nodes=True
shader=section.node_tree.nodes.get('Principled BSDF')
shader.inputs['Base Color'].default_value=(.65,.60,.50,1)
shader.inputs['Metallic'].default_value=.73;shader.inputs['Roughness'].default_value=.34
tool.data.materials.clear();tool.data.materials.append(section)
for name in ('bin','bin_rim'):
    obj=parts[name];obj.data=obj.data.copy()
    obj.modifiers['Illustration section'].material_mode='TRANSFER'
    edge=obj.modifiers.new('Section edge glint','BEVEL')
    edge.width=.0007;edge.segments=3;edge.limit_method='ANGLE';edge.harden_normals=True
for name in ('gill_screen_5mm','washthrough_floor_screen','inlet_float_weir'):
    obj=parts[name];obj.data=obj.data.copy()
    metal=bpy.data.materials.new(name+' / satin finish');metal.use_nodes=True
    nodes=metal.node_tree.nodes;links=metal.node_tree.links
    bs=nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.32,.35,.35,1)
    bs.inputs['Metallic'].default_value=.8;bs.inputs['Roughness'].default_value=.43
    anisotropy=bs.inputs.get('Anisotropic IOR Level') or bs.inputs.get('Anisotropic')
    if anisotropy is not None:anisotropy.default_value=.35
    co=nodes.new('ShaderNodeTexCoord');v=nodes.new('ShaderNodeVectorMath');v.operation='MULTIPLY'
    v.inputs[1].default_value=(1500,24,1250);links.new(co.outputs['Object'],v.inputs[0])
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1
    links.new(v.outputs[0],noise.inputs['Vector'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.14
    bump.inputs['Distance'].default_value=.000045;links.new(noise.outputs['Fac'],bump.inputs['Height'])
    links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    obj.data.materials.clear();obj.data.materials.append(metal)
scene.world=bpy.data.worlds.new('Warm studio');scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.84,.88,.86,1);bg.inputs[1].default_value=.43
for pos,power,size in [((1,-1,2),165,1.55),((-1,1,1),100,1.5),((2,1,1.4),42,1.4)]:
    lamp=bpy.data.lights.new('Softbox','AREA');lamp.energy=power;lamp.shape='RECTANGLE';lamp.size=size;lamp.size_y=size*.30
    obj=bpy.data.objects.new('Softbox',lamp);scene.collection.objects.link(obj);obj.location=c+Vector(pos)
    obj.rotation_euler=(c-obj.location).to_track_quat('-Z','Y').to_euler()
camera=bpy.data.objects.new('Bin camera',bpy.data.cameras.new('Bin camera'))
scene.collection.objects.link(camera);scene.camera=camera
direction=Vector((1.65,1.20,1.55)).normalized()
camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();camera.location=c+direction*4
camera.data.type='ORTHO';camera.data.ortho_scale=1.32
scene.render.resolution_x=1024;scene.render.resolution_y=850;scene.render.resolution_percentage=100
scene.view_layers[0].update()
def project(pos):
    v=world_to_camera_view(scene,camera,pos)
    return [round(v.x,5),round(1-v.y,5)]
points={key:project(centre(parts[name])) for key,name in [('浮子','weir_side_float_175'),('侧筛','gill_screen_5mm'),('底筛','washthrough_floor_screen')]}
(root/'集叶箱标注.json').write_text(json.dumps(points,ensure_ascii=False,indent=2)+'\n')
scene.render.engine='CYCLES';scene.cycles.samples=36;scene.cycles.use_denoising=False
scene.render.film_transparent=True;scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA';scene.render.filepath=str(root/'集叶箱剖视.png')
bpy.ops.render.render(scene=scene.name,write_still=True)

for name in ('bin','bin_rim'):
    parts[name].modifiers.remove(parts[name].modifiers['Illustration section'])
direction=Vector((.75,1.05,-1.9)).normalized()
camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
camera.location=c+direction*4
scene.view_layers[0].update()
points['底筛仰视']=project(centre(parts['washthrough_floor_screen']))
(root/'集叶箱标注.json').write_text(json.dumps(points,ensure_ascii=False,indent=2)+'\n')
scene.render.filepath=str(root/'集叶箱底筛.png')
bpy.ops.render.render(scene=scene.name,write_still=True)
