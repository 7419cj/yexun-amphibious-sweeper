"""Photograph the assembled soil pickup in working section; Blender 4.3.2 Cycles.

blender -b 叶巡_多地表清扫总装.blend -P action_soil.py
Add -- --preview --output /tmp/soil-preview for the same frame at lower resolution.
For the print finish, use finish_recovery.py 裸土吹吸作业剖视 with OIDN.
The product meshes come from the assembly. Soil, leaves and path marks are
illustration geometry, not measured trajectories or a particulate flow solution.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector, noise

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--preview', action='store_true')
parser.add_argument('--output', type=Path, default=HERE)
options = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
options.output.mkdir(parents=True, exist_ok=True)
original = bpy.context.scene
assembly = Path(bpy.data.filepath)
assembly_hash = hashlib.sha256(assembly.read_bytes()).hexdigest()
if assembly.name != '叶巡_多地表清扫总装.blend':
    raise ValueError('Load 叶巡_多地表清扫总装.blend as the input.')
dg = bpy.context.evaluated_depsgraph_get()
scene = bpy.data.scenes.new('裸土吹吸 · 作业剖视')
parts = {}
for src in original.objects:
    head = any(c.name.startswith('02 土面适配件') for c in src.users_collection)
    if not (head or src.get('paved_group')=='可拆吸头') or src.type!='MESH' or src.hide_render:
        continue
    mesh = bpy.data.meshes.new_from_object(src.evaluated_get(dg), depsgraph=dg)
    mesh.transform(src.matrix_world)
    obj = bpy.data.objects.new('剖视 / '+src.name, mesh)
    obj['总装零件']=src.name
    scene.collection.objects.link(obj)
    parts[src.name]=obj
assert '偏置上升管 / 至原弯头' in parts and 'Intake.回风柔管' in parts
bpy.context.window.scene=scene
scene.render.engine='CYCLES'
scene.cycles.samples=8 if options.preview else 96
scene.cycles.use_denoising=False
if sys.platform=='darwin':
    cp=bpy.context.preferences.addons['cycles'].preferences
    try:
        cp.compute_device_type='METAL';cp.get_devices()
        for device in cp.devices:device.use=device.type=='METAL'
        if any(device.use for device in cp.devices):scene.cycles.device='GPU'
    except TypeError:pass
scene.view_settings.view_transform='AgX'
scene.view_settings.exposure=-.53
scene.render.resolution_x=1440;scene.render.resolution_y=900
scene.render.resolution_percentage=42 if options.preview else 100
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=95
rng=random.Random(9473)

def pos(x,y,z):
    # x points from the slot nozzle into the suction mouth; y is the section depth, in mm.
    return Vector(((-529-y)*.001,(x-541)*.001,z*.001))

def material(name,rgb,rough=.45,metal=0):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*rgb,1)
    shader.inputs['Roughness'].default_value=rough
    shader.inputs['Metallic'].default_value=metal
    return mat

def objmesh(name,verts,faces,mats):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob)
    for mat in mats:me.materials.append(mat)
    return ob

# Restrict the photograph to the actual cut volume. The hose and removable
# near cheek fall on the discarded side, preserving their mounted geometry.
bpy.ops.mesh.primitive_cube_add(size=1,location=(-.610,-.600,.060))
window=bpy.context.object;window.name='摄影剖切范围'
window.dimensions=(.178,.340,.210)
bpy.context.view_layer.objects.active=window
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.context.view_layer.update()
default_upper=Vector((-.521,-.430,.165));lower=Vector((-.699,-.770,-.045))
feed_prefix=('狭缝气刀壁','气刀端盖','Intake.气刀侧口渐变接管','Intake.气刀倒钩管嘴','Intake.软管端压套','Intake.回风柔管')
for name,obj in list(parts.items()):
    upper=Vector((-.444,-.679,.038)) if name.startswith(feed_prefix) else default_upper
    if name.startswith(('狭缝气刀壁','气刀端盖','Intake.气刀倒钩管嘴','Intake.气刀侧口渐变接管','Intake.软管端压套')):
        upper=Vector((-.38,-.650,.06))
    window.location=(lower+upper)/2
    window.dimensions=upper-lower
    bpy.context.view_layer.update()
    if name=='Intake.回风柔管':
        for face in obj.data.polygons:face.use_smooth=True
    points=[Vector(v.co) for v in obj.data.vertices]
    if not points:continue
    lo=Vector(map(min,zip(*points)));hi=Vector(map(max,zip(*points)))
    if any(hi[i]<=lower[i]+1e-7 or lo[i]>=upper[i]-1e-7 for i in range(3)):
        del parts[name];bpy.data.objects.remove(obj,do_unlink=True);continue
    if any(lo[i]<lower[i] or hi[i]>upper[i] for i in range(3)):
        cut=obj.modifiers.new('摄影副本 / 实体剖切','BOOLEAN');cut.operation='INTERSECT';cut.solver='EXACT';cut.object=window
        deps=bpy.context.evaluated_depsgraph_get()
        result=bpy.data.meshes.new_from_object(obj.evaluated_get(deps),depsgraph=deps)
        obj.modifiers.clear();obj.data=result
bpy.data.objects.remove(window,do_unlink=True)

def textured(name,a,b,scale,rough,bump):
    mat=material(name,a,rough)
    nt=mat.node_tree;shader=nt.nodes.get('Principled BSDF')
    tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=scale
    tex.inputs['Detail'].default_value=4.2;tex.inputs['Roughness'].default_value=.68
    coord=nt.nodes.new('ShaderNodeNewGeometry')
    nt.links.new(coord.outputs['Position'],tex.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=.22;ramp.color_ramp.elements[0].color=(*a,1)
    ramp.color_ramp.elements[1].position=.75;ramp.color_ramp.elements[1].color=(*b,1)
    nt.links.new(tex.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],shader.inputs['Base Color'])
    grains=nt.nodes.new('ShaderNodeTexNoise');grains.inputs['Scale'].default_value=scale*9
    nt.links.new(coord.outputs['Position'],grains.inputs[0])
    node=nt.nodes.new('ShaderNodeBump');node.inputs['Strength'].default_value=.30;node.inputs['Distance'].default_value=bump
    nt.links.new(grains.outputs['Fac'],node.inputs['Height']);nt.links.new(node.outputs[0],shader.inputs['Normal'])
    return mat

soil=textured('表土 / 细碎土壤',(.037,.021,.011),(.155,.092,.041),125,.88,.0012)
def terrain(x,y):
    return .7*noise.fractal(Vector((x*.063,y*.063,.34)),1.05,2,3)+1.45*noise.noise(Vector((x*.018,y*.018,.57)))-.8
verts=[];faces=[];nx,ny=97,80
for j in range(ny):
    y=-220+j*7
    for i in range(nx):
        x=-410+i*7;verts.append(pos(x,y,terrain(x,y)))
        k=j*nx+i
        if i and j:faces.append((k-nx-1,k-nx,k,k-1))
# Continue the ground into the optical background with no cut edge behind the head.
for y in (360,405,480,620,900,1300,2200,4000):
    for i in range(nx):
        x=-410+i*7;k=len(verts);verts.append(pos(x,y,terrain(x,y)))
        if i:faces.append((k-nx-1,k-nx,k,k-1))
earth=objmesh('压实裸土',verts,faces,[soil])
for face in earth.data.polygons:face.use_smooth=True
objmesh('远景裸土延伸',[pos(-40000,-40000,-5),pos(40000,-40000,-5),pos(40000,40000,-5),pos(-40000,40000,-5)],[(0,1,2,3)],[soil])

minerals=[textured('土粒 '+str(i),a,b,850,.85,.00026) for i,(a,b) in enumerate([
    ((.074,.060,.045),(.26,.22,.16)),((.11,.075,.041),(.32,.24,.14)),((.068,.065,.052),(.24,.21,.17))])]
pebble_verts=[];pebble_faces=[];pebble_mats=[]
def pebble(x,y,z,r,shade):
    base=len(pebble_verts);n=7;a=rng.uniform(0,math.tau);stretch=rng.uniform(.56,.92)
    for row,(size,height) in enumerate(((.70,-.32),(1,.15),(.63,.69))):
        for j in range(n):
            az=a+math.tau*j/n+(.29 if row==2 else 0)
            fac=size*r*rng.uniform(.86,1.12)
            pebble_verts.append(pos(x+fac*math.cos(az),y+fac*stretch*math.sin(az),z+r*(height+rng.uniform(-.07,.07))))
    for row in range(2):
        for j in range(n):
            v=base+row*n+j;w=base+row*n+(j+1)%n
            pebble_faces.append((v,w,w+n,v+n));pebble_mats.append(shade)
    pebble_faces.append(tuple(base+2*n+j for j in range(n)));pebble_mats.append(shade)
for _ in range(2800):
    x=rng.uniform(-380,260);y=rng.uniform(-188,300);r=rng.uniform(.38,2.9)
    if rng.random()<.055:r*=1.8
    pebble(x,y,terrain(x,y),r,rng.randrange(3))
for x,y,r in [(-16,4,3.5),(-23,12,2.7),(-1,-1,2.55),(10,4,1.7),(-116,-31,4.9),(-104,-8,3.8)]:
    pebble(x,y,16.1 if x>=-24 else terrain(x,y),r,2)
for x,y,z,r in [(-24,3.5,54,.75),(-13,6,42,1.05),(-6,5,29,1.05),(-5,5,19,.94)]:
    pebble(x,y,z,r,1)
rocks=objmesh('地面土粒与抽屉中的少量砂粒',pebble_verts,pebble_faces,minerals)
for poly,index in zip(rocks.data.polygons,pebble_mats):poly.material_index=index;poly.use_smooth=True

def curve(name,points,mat,radius):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.resolution_u=4
    spl=data.splines.new('BEZIER');spl.bezier_points.add(len(points)-1)
    for knot,p in zip(spl.bezier_points,points):
        knot.co=p;knot.handle_left_type='AUTO';knot.handle_right_type='AUTO'
    data.bevel_depth=radius;data.bevel_resolution=2
    obj=bpy.data.objects.new(name,data);scene.collection.objects.link(obj);data.materials.append(mat)

leaves=[textured('秋叶 '+str(i),a,b,550,.56,.00008) for i,(a,b) in enumerate([
    ((.19,.053,.011),(.60,.265,.039)),((.21,.093,.019),(.72,.43,.076)),
    ((.15,.030,.010),(.53,.134,.026)),((.155,.076,.016),(.51,.26,.043))])]
vein=material('凸起叶脉',(.41,.215,.047),.65)
def leaf(name,center,length,width,yaw,pitch,roll,mat):
    # The blade has a tapered stem, a curved midrib and folded halves with serrated margins.
    a,b,c=map(math.radians,(yaw,pitch,roll))
    forward=Vector((math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)))
    side0=Vector((-math.sin(a),math.cos(a),0));up=forward.cross(side0)
    side=side0*math.cos(c)+up*math.sin(c);normal=forward.cross(side)
    def pt(t,w=0):
        span=math.sin(math.pi*t)**.88
        curl=length*(.085*(t-.44)**2+.025*math.sin(math.pi*t))
        xyz=Vector(center)+forward*((t-.5)*length)+side*(w*width*span)+normal*(curl+abs(w)**1.6*width*.17+.3)
        return pos(*xyz)
    vs=[];fs=[];n=21
    for i in range(n):
        t=i/(n-1)
        for j in (-1,0,1):vs.append(pt(t,j*(.91 if i%2 else 1)))
        if i:
            k=i*3;fs.extend(((k-3,k-2,k+1,k),(k-2,k-1,k+2,k+1)))
    blade=objmesh(name,vs,fs,[leaves[mat]])
    for f in blade.data.polygons:f.use_smooth=True
    curve('叶中脉',[pt(t) for t in (0,.19,.43,.67,.88,.98)],vein,.00014)
    for t in (.22,.38,.55,.71):
        for s in (-1,1):
            curve('叶侧脉',[pt(t,0),pt(t+.035,.32*s),pt(t+.10,.78*s)],vein,.000055)
for i,(x,y,z,L,W,angle,pitch,roll,shade) in enumerate([
    (-166,-22,1.6,30,7.8,27,0,4,0),(-108,-48,1.5,24,6,-19,0,3,1),
    (-136,19,1.6,27,6.0,16,1,4,2),(-107,1,11.4,34,8.5,-5,32,28,2),
    (-80,3,46.5,27,6.1,5,18,53,1),(-40,6,65.0,26,7.2,-5,40,57,0),
    (-5,6,102.5,27,6.4,10,70,61,2),(4,0,146,22,5.2,-19,81,66,1),
    (58,-28,1.9,32,8,13,0,5,0),(-180,62,1.8,29,7,-17,1,3,1)]):
    leaf('姿态示意 / 叶片 '+str(i),(x,y,z),L,W,angle,pitch,roll,shade)

# These centreline samples are projected for the independently editable board overlay.
# Keep the actual photograph free of duplicate path marks.
routes={'气刀射流':[(-126,0,22),(-118,-2,22),(-110,-3,22.5),(-100,-3,25),(-94,-3,28.5)],
        '含叶吸气':[(-89,-3,42),(-73,-4,50),(-46,-4,64),(-25,-4,83),(-8,-4,110),(-3,-4,128.5),(0,-4,151)],
        '砂粒沉降':[(-36,4,57),(-23,4,54),(-13,4,42),(-6,4,29),(-5,4,19)]}
# Soft broad sources and a real CC0 environment produce reflections on sectioned hardware.
world=bpy.data.worlds.new('裸土镜头 / 天空');world.use_nodes=True;scene.world=world
env=world.node_tree.nodes.new('ShaderNodeTexEnvironment')
hdr=next(b/'素材/autumn_park_1k.hdr' for b in (HERE.parents[1],HERE.parent) if (b/'素材/autumn_park_1k.hdr').is_file())
env.image=bpy.data.images.load(str(hdr));back=world.node_tree.nodes.get('Background')
world.node_tree.links.new(env.outputs[0],back.inputs[0]);back.inputs[1].default_value=.29
def aim(ob,at):ob.rotation_euler=(at-ob.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,xyz,at,size,energy,rgb):
    data=bpy.data.lights.new(name,'AREA');data.shape='DISK';data.size=size;data.energy=energy;data.color=rgb
    ob=bpy.data.objects.new(name,data);scene.collection.objects.link(ob);ob.location=pos(*xyz);aim(ob,pos(*at))
lamp('柔光顶窗',(-190,-218,335),(-68,7,45),.33,6.5,(1,.91,.80))
lamp('冷色侧反光板',(137,-92,210),(-39,2,60),.26,4.0,(.73,.86,1))
lamp('掠射轮廓光',(-80,167,164),(-65,0,63),.18,4.1,(1,.88,.68))
sun=bpy.data.lights.new('阴晴间日光','SUN');sun.energy=.48;sun.angle=math.radians(20);sun.color=(1,.955,.85)
sun_obj=bpy.data.objects.new('漫射日光',sun);scene.collection.objects.link(sun_obj)
sun_obj.location=pos(-250,60,520);aim(sun_obj,pos(-40,0,0))
cam=bpy.data.objects.new('工作剖视 / 62 mm',bpy.data.cameras.new('产品微距'));scene.collection.objects.link(cam)
cam.location=pos(-170,-535,178);aimpoint=pos(-62,2,76)
aim(cam,aimpoint);cam.data.lens=64;cam.data.clip_start=.005;scene.camera=cam
cam.data.dof.use_dof=True;cam.data.dof.focus_distance=(cam.location-aimpoint).length;cam.data.dof.aperture_fstop=9.5
bpy.context.view_layer.update()

def projected(p):
    q=world_to_camera_view(scene,cam,p);return [round(q.x,5),round(1-q.y,5)]

def visible_on(name,desired):
    obj=parts[name];deps=bpy.context.evaluated_depsgraph_get();ev=obj.evaluated_get(deps);me=ev.to_mesh()
    try:
        me.calc_loop_triangles();values=[]
        for tri in me.loop_triangles:
            ps=[ev.matrix_world@me.vertices[v].co for v in tri.vertices]
            for weights in ((.33,.33,.34),(.65,.2,.15),(.2,.65,.15),(.15,.2,.65)):
                p=sum((q*w for q,w in zip(ps,weights)),Vector());v=p-cam.location
                hit,where,_,_,ob,_=scene.ray_cast(deps,cam.location,v.normalized(),distance=v.length+.00015)
                uv=projected(p)
                if hit and ob.original==obj and (where-p).length<.00015 and all(.04<k<.96 for k in uv):
                    values.append(((p-pos(*desired)).length,uv))
        if not values:raise ValueError('No exposed face for '+name)
        return min(values,key=lambda item:item[0])[1]
    finally:ev.to_mesh_clear()
labels={'气刀':('狭缝气刀壁.002',(-131,-5,23)),'吸口':('进气下唇',(-79,-6,38)),
        '沉砂腔':('沉砂抽屉底板',(-2,-5,15)),'上升管':('偏置上升管 / 至原弯头',(19,-4,156))}
anchors={key:visible_on(name,point) for key,(name,point) in labels.items()}
photo='裸土吹吸作业剖视.jpg'
doc={'图像':photo,'尺寸_px':[int(scene.render.resolution_x*scene.render.resolution_percentage/100),int(scene.render.resolution_y*scene.render.resolution_percentage/100)],
     '锚点':anchors,'零件':{key:name for key,(name,_) in labels.items()},
     '示意路径':{key:[projected(pos(*p)) for p in values] for key,values in routes.items()},
     '坐标':'图像左上角为原点，横向、纵向归一化至 0–1。锚点在可见零件表面通过相机首交射线校核。',
     '验证范围':'总装模型的摄影剖切。叶片姿态、砂粒分布及气流线只表示工作机理；流速、分离率、含砂量和扬尘均待实测。',
     '总装SHA256':assembly_hash}
scene.render.filepath=str(options.output/photo);bpy.ops.render.render(write_still=True)
(options.output/'裸土吹吸作业标注.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
print('SOIL ACTION',anchors)
