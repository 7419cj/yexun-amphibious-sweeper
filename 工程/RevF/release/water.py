"""Calm surface at the 460 kg CAD-estimated waterline. Leaf patches are scene dressing."""
from pathlib import Path
import bpy as b,math,random,json
from mathutils import Vector
p=Path(__file__).parent;sc=b.context.scene;cam=sc.camera
z=json.loads((p/'stability.json').read_text())['upright']['level_world_mm']*.001
floor=b.data.objects.get('Studio floor');floor.hide_render=True
for ob in sc.objects:
 if ob.name in ['Float ID','Service wordmark']:ob.hide_render=True
def mat(name,col):
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*col,1);bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=m.diffuse_color;return m,bs
b.ops.mesh.primitive_plane_add(size=180,location=(0,0,z));o=b.context.object;m,bs=mat('Lake water',(.035,.125,.112))
nt=m.node_tree;bs.inputs['Roughness'].default_value=.17;bs.inputs['IOR'].default_value=1.333;bs.inputs['Metallic'].default_value=.18
tc=nt.nodes.new('ShaderNodeTexCoord');vec=nt.nodes.new('ShaderNodeVectorMath');vec.operation='MULTIPLY';vec.inputs[1].default_value=(2,5.5,1)
noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.6;noise.inputs['Detail'].default_value=3.
bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.25;bump.inputs['Distance'].default_value=.012
for a,bb in [(tc.outputs['Object'],vec.inputs[0]),(vec.outputs[0],noise.inputs['Vector']),(noise.outputs['Fac'],bump.inputs['Height']),(bump.outputs[0],bs.inputs['Normal'])]:nt.links.new(a,bb)
o.data.materials.append(m)
mats=[mat('fallen leaf '+str(i),c)[0] for i,c in enumerate([(.34,.19,.065),(.43,.26,.08),(.25,.17,.075),(.44,.32,.105)])]
rng=random.Random(18)
for i in range(42):
 x=rng.uniform(.99,2.25);y=rng.uniform(-1.35,.92)
 mesh=b.data.meshes.new('leaf surface');verts=[(0,-.05,0),(-.013,-.028,.002),(-.022,0,.002),(-.017,.023,.001),(0,.049,0),(.015,.017,.001),(.020,-.006,.002),(.012,-.031,.002),(0,-.002,.007)]
 mesh.from_pydata(verts,[],[(j,(j+1)%8,8) for j in range(8)]);o=b.data.objects.new('Water/leaf',mesh);sc.collection.objects.link(o);o.location=(x,y,z+.003);o.rotation_euler.z=rng.random()*math.tau;o.data.materials.append(mats[i%4])
env=next(n for n in sc.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT')
env.image=b.data.images.load('/usr/share/blender/datafiles/studiolights/world/forest.exr')
sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.59
cam.location=Vector((.02,0,.68))+Vector((3.65,-4.2,2.45));cam.rotation_euler=(Vector((.02,0,.68))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.95
sc.cycles.samples=14;sc.render.film_transparent=False;sc.render.filepath=str(p/'water.png');sc.render.resolution_x=1020;sc.render.resolution_y=620
b.ops.render.render(write_still=True)
