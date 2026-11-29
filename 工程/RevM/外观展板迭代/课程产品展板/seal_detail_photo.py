"""Photograph one of the four lid seals; exploded offsets apply to this render only."""
from pathlib import Path
import bpy
from mathutils import Vector

s=bpy.context.scene
bolt=s.objects['power_cover_screw_119_524']
lid=s.objects['WetSeal.配电盒止口盖板']
ring=next(o for o in s.objects if o.name.startswith('WetSeal.头下') and
          abs(o.data.vertices[0].co.y-.524)<.00001 and o.data.vertices[0].co.x>0)
photo=bpy.data.scenes.new('检修盖 · 局部摄影')
bpy.context.window.scene=photo
for src,offset in ((bolt,.030),(ring,.005),(lid,0)):
    ob=src.copy();ob.parent=None;photo.collection.objects.link(ob)
    ob.matrix_world=src.matrix_world.copy();ob.location.z+=offset
world=bpy.data.worlds.new('中性工作台');world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.33,.39,.37,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.63
photo.world=world
target=Vector((.119,.524,.780))
for delta,size,energy,tint in [((.07,.03,.065),.09,.24,(1,.92,.81)),((-.03,-.05,.075),.06,.35,(.83,.94,1))]:
    l=bpy.data.lights.new('柔光箱','AREA');l.size=size;l.energy=energy;l.color=tint
    ob=bpy.data.objects.new('柔光箱',l);photo.collection.objects.link(ob)
    ob.location=target+Vector(delta);ob.rotation_euler=(-Vector(delta)).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('检修近景',bpy.data.cameras.new('微距镜头'));photo.collection.objects.link(cam);photo.camera=cam
cam.data.lens=63;cam.data.clip_start=.0004
cam.location=target+Vector((.078,.064,.055));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
photo.render.engine='CYCLES';photo.cycles.samples=30;photo.cycles.use_denoising=False
photo.render.resolution_x=840;photo.render.resolution_y=660;photo.render.resolution_percentage=100
photo.render.image_settings.file_format='JPEG';photo.render.image_settings.quality=95
photo.render.filepath=str(Path(__file__).with_name('配电盒螺钉密封分解.jpg'))
bpy.ops.render.render(write_still=True,scene=photo.name)
