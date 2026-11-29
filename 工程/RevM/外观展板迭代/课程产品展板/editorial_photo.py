"""Cycles photography of the published M.2 assembly. All adjustments are scene-local."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

root=Path(__file__).resolve().parent
scene=bpy.context.scene
preview='--preview' in sys.argv
floor=bpy.data.objects['STAGE graphite cyclorama']
mat=bpy.data.materials.new('Studio / warm grey mineral surface')
mat.use_nodes=True
nt=mat.node_tree
bs=nt.nodes.get('Principled BSDF')
bs.inputs['Roughness'].default_value=.73
tex=nt.nodes.new('ShaderNodeTexCoord')
noise=nt.nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value=115
noise.inputs['Detail'].default_value=2
nt.links.new(tex.outputs['Object'],noise.inputs['Vector'])
ramp=nt.nodes.new('ShaderNodeValToRGB')
for el,c in zip(ramp.color_ramp.elements,[(.23,.20,.17,1),(.34,.31,.27,1)]):el.color=c
nt.links.new(noise.outputs['Fac'],ramp.inputs[0])
nt.links.new(ramp.outputs[0],bs.inputs['Base Color'])
bump=nt.nodes.new('ShaderNodeBump')
bump.inputs['Strength'].default_value=.17
bump.inputs['Distance'].default_value=.00045
nt.links.new(noise.outputs['Fac'],bump.inputs['Height'])
nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
floor.data.materials.clear();floor.data.materials.append(mat)
floor.location.z+=.0055
def light(name,location,target,energy,size,height,color):
    obj=bpy.data.objects[name]
    obj.location=location
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
    obj.data.shape='RECTANGLE';obj.data.size=size;obj.data.size_y=height
    obj.data.energy=energy;obj.data.color=color
light('M softbox key',(-2.6,1.45,3.5),(0,0,.5),1100,3.6,1.9,(1,.87,.72))
light('M rim',(2.6,1.15,2.8),(0,0,.8),580,2.5,.65,(1,.94,.84))
light('M longbox',(-2.1,-3.5,1.4),(0,0,.7),190,3.8,1.0,(.80,.89,1))
light('M2 / copper edge',(-1.9,-.85,2.8),(-.8,0,.6),160,1.15,2.9,(1,.97,.89))
light('M2 / white strip',(1.8,-2.9,3.6),(0,0,.9),450,3.8,.48,(.83,.91,1))
scene.view_settings.exposure=-.78
# Material microsurface in metres. No changes to envelopes or interfaces.
for name,rough,metal,grain in [('EPDM and tyre rubber',.68,0,.00015),('L | 橡胶滚子',.67,0,.00018),('CMF / 02 石墨 333039',.32,.24,.00004)]:
    m=bpy.data.materials.get(name)
    if not m or not m.use_nodes:continue
    n=m.node_tree;shader=n.nodes.get('Principled BSDF')
    if not shader:continue
    shader.inputs['Roughness'].default_value=rough
    shader.inputs['Metallic'].default_value=metal
    if shader.inputs['Normal'].is_linked:continue
    co=n.nodes.new('ShaderNodeTexCoord');noise=n.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1400
    n.links.new(co.outputs['Object'],noise.inputs['Vector'])
    b=n.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.20;b.inputs['Distance'].default_value=grain
    n.links.new(noise.outputs['Fac'],b.inputs['Height']);n.links.new(b.outputs['Normal'],shader.inputs['Normal'])
camera=scene.camera
target=Vector((-.03,0,.55))
camera.location=(-5.47,-4.63,2.68)
camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.lens=68
scene.render.resolution_x=820 if preview else 2100
scene.render.resolution_y=505 if preview else 1293
scene.render.resolution_percentage=100
scene.cycles.samples=5 if preview else 64
scene.cycles.use_denoising=False
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=95
scene.render.filepath='/tmp/yx_photo_proof.jpg' if preview else str(root/'整机棚拍.jpg')
bpy.ops.render.render(write_still=True)
