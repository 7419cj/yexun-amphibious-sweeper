"""Photograph of the operating stern weir at the RevF nominal waterline.

Run from the course assembly in Blender 4.3.2, optionally with -- --preview --output /tmp/water.
All sections and the photographic water surface belong to a disposable render scene.
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

root=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--preview',action='store_true')
parser.add_argument('--output',type=Path,default=root)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
args.output.mkdir(exist_ok=True,parents=True)
master=bpy.context.scene
master.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
scene=bpy.data.scenes.new('尾部浮堰工作剖视')
waterline=.62158
name='水面浮堰作业剖视.jpg'
parts={}

def object_mesh(name,verts,faces,mat):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.materials.append(mat)
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    return obj

def finish(name,color,metallic,rough):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    sh=mat.node_tree.nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value=(*color,1)
    sh.inputs['Metallic'].default_value=metallic
    sh.inputs['Roughness'].default_value=rough
    return mat,sh

def bsdf_map(mat,shader,param,scale,lo,hi):
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    co=nodes.new('ShaderNodeTexCoord');noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=scale
    links.new(co.outputs['Object'],noise.inputs['Vector'])
    ramp=nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(*lo,1);ramp.color_ramp.elements[1].color=(*hi,1)
    links.new(noise.outputs['Fac'],ramp.inputs['Fac']);links.new(ramp.outputs[0],shader.inputs[param])

screen,sh=finish('拉丝筛条，浸润态',(.38,.45,.43),.80,.26)
anisotropy=sh.inputs.get('Anisotropic IOR Level') or sh.inputs.get('Anisotropic')
if anisotropy: anisotropy.default_value=.38
sh.inputs['Coat Weight'].default_value=.20
lip,sh=finish('湿润浮堰 / 哑光不锈钢',(.14,.24,.23),.52,.47)
sh.inputs['Coat Weight'].default_value=.09
float_mat,sh=finish('浮子 / 铜橙色外皮',(.36,.105,.030),.15,.38)
sh.inputs['Coat Weight'].default_value=.25
sh.inputs['Coat Roughness'].default_value=.21
section_mat,sh=finish('湿仓切边 / 缎面金属',(.41,.38,.29),.64,.25)

for src in master.objects:
    n=src.name
    context_shell=n in ('Flow.M.Skin.aft','M.Skin.service')
    if src.type!='MESH' or not (context_shell or n.startswith(('bin','weir_','inlet_','screen_rest','screen_guide','floor_nut_','floor_fastener_')) or n in ('gill_screen_5mm','washthrough_floor_screen','dual_bay_partition')):
        continue
    ev=src.evaluated_get(dg)
    data=bpy.data.meshes.new_from_object(ev,depsgraph=dg)
    data.transform(ev.matrix_world)
    # The port-side service bay is removed in section. The starboard shell return is
    # retained to orient the bin; no collection part is shifted away from its mounts.
    if context_shell:
        bm=bmesh.new();bm.from_mesh(data)
        for pt,normal in [((0,.426,0),(0,1,0)),((.05,0,0),(1,0,0))]:
            bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-6,plane_co=pt,plane_no=normal,clear_inner=True)
        bm.to_mesh(data);bm.free()
    obj=bpy.data.objects.new(n+' / 水面摄影',data);scene.collection.objects.link(obj);parts[n]=obj
    mat=(screen if n in ('gill_screen_5mm','washthrough_floor_screen') else lip if n=='inlet_float_weir' else float_mat if n.startswith('weir_side_float_') else None)
    if mat is not None:
        data.materials.clear();data.materials.append(mat)
        for face in data.polygons:face.material_index=0

bpy.context.window.scene=scene

def section(names,mins,maxs):
    x,y,z=mins;X,Y,Z=maxs
    tool=object_mesh('临时摄影截面',[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],section_mat)
    for n in names:
        obj=parts[n]
        bo=obj.modifiers.new('安装位置摄影剖切','BOOLEAN');bo.solver='EXACT';bo.operation='DIFFERENCE';bo.object=tool;bo.material_mode='TRANSFER'
    bpy.context.view_layer.update();view=bpy.context.evaluated_depsgraph_get()
    for n in names:
        obj=parts[n];mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(view),depsgraph=view);obj.modifiers.clear();obj.data=mesh
    bpy.data.objects.remove(tool,do_unlink=True)

section(['bin','bin_rim','bin_vacuum_fixed_roof','dual_bay_partition','inlet_cheek_-1'],(.255,-1,.324),(1.02,-.033,1.2))
section(['bin','bin_rim','bin_handle'],(.878,-.47,.568),(1.03,.282,1.02))
# The wetted sieve on +Y and the slotted bottom remain uncut.
def height(x,y):
    r=math.hypot((x-.91)*.89,(y-.033)*1.15)
    wake=0.
    for px,py,amp in ((.722,.174,.0031),(.722,-.14,.0024),(1.04,.06,.0023),(1.235,-.25,.0015)):
        d=math.sqrt((x-px)**2+((y-py)*1.14)**2)
        wake+=amp*math.sin(145*d)*math.exp(-7*d)
        wake+=.55*amp*math.cos(207*d)*math.exp(-11*d)
    return waterline+.0027*math.sin(38*x+8*y)+.0026*math.sin(52*r-.5)*math.exp(-.58*r)+.0010*math.sin(40*y-14*x)+wake

water,sh=finish('湖水 / 青绿色折射与微波',(.56,.72,.71),.0,.080)
sh.inputs['Transmission Weight'].default_value=.91;sh.inputs['IOR'].default_value=1.333
sh.inputs['Coat Weight'].default_value=.13
nodes=water.node_tree.nodes;links=water.node_tree.links
tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=113;tex.inputs['Detail'].default_value=2
co=nodes.new('ShaderNodeTexCoord');links.new(co.outputs['Object'],tex.inputs['Vector'])
bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.0012
links.new(tex.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],sh.inputs['Normal'])
surface_parts=[]
def water_patch(label,x0,x1,y0,y1,step):
    nx=math.ceil((x1-x0)/step);ny=math.ceil((y1-y0)/step)
    row=nx+1
    vertices=[]
    for j in range(ny+1):
        y=y0+(y1-y0)*j/ny
        for i in range(nx+1):
            x=x0+(x1-x0)*i/nx
            vertices.append((x,y,height(x,y)))
    faces=[(j*row+i,j*row+i+1,(j+1)*row+i+1,(j+1)*row+i) for j in range(ny) for i in range(nx)]
    o=object_mesh(label,vertices,faces,water);surface_parts.append(o)
    for p in o.data.polygons:p.use_smooth=True
# Outside and inside water meet at the stern, at the same waterline and with the
# same height function. The near portion of the water is sectioned to reveal the floor screen.
water_patch('水面 / 来叶侧',.925,2.08,-1.15,1.28,.0075)
water_patch('水面 / 远岸',2.08,4.1,-2.5,2.5,.041)
water_patch('水面 / 仓内远侧',-.45,.925,.097,1.28,.008)
under,sh=finish('水下背景 / 有色水体',(.057,.091,.095),.02,.74)
bsdf_map(under,sh,'Base Color',7.4,(.024,.051,.058),(.141,.179,.169))
object_mesh('水下摄影背景',[(-10,-10,.13),(10,-10,.13),(10,10,.13),(-10,10,.13)],[(0,1,2,3)],under)

# A mildly serrated elliptic lamina, raised midrib and forked lateral veins. This is
# original procedural dressing. Heights follow the same water surface as the weir.
rng=random.Random(516)
leaf_mats=[]
for idx,c in enumerate(((.285,.073,.026),(.43,.190,.038),(.315,.117,.045),(.51,.295,.064))):
    m,s=finish('湿叶 / '+str(idx),c,.025,.39);s.inputs['Coat Weight'].default_value=.25;s.inputs['Coat Roughness'].default_value=.21
    bsdf_map(m,s,'Base Color',77,tuple(b*.61 for b in c),tuple(b*1.18 for b in c))
    leaf_mats.append(m)
vein,sh=finish('叶脉 / 金褐',(.46,.236,.078),.03,.37)
def leaf(x,y,length,yaw,palette):
    w=length*rng.uniform(.187,.218);a=math.cos(yaw);b=math.sin(yaw);curl=length*rng.uniform(.045,.071)
    def point(t,f,raise_z=0):
        half=w*max(0,math.sin(math.pi*max(0,min(t,1))))**.82*(1.13-.23*t)
        serr=1 if abs(f)<.95 else (1. if int(t*22)%2==0 else .955)
        v=half*f*serr+length*.025*math.sin(t*math.pi);u=(t-.48)*length
        X=x+a*u-b*v;Y=y+b*u+a*v
        return (X,Y,height(X,Y)+.0004+curl*(1-abs(f)**.8)*max(0,math.sin(math.pi*t))+.0017*(abs(f)**2+.2*t)+raise_z)
    fs=[];vs=[];rows=24;ss=(-1.,-.49,0,.49,1.)
    for j in range(rows+1):
        t=.002+.996*j/rows
        for f in ss:vs.append(point(t,f))
    for j in range(rows):
        for k in range(4):
            p=j*5+k;fs.append((p,p+5,p+6,p+1))
    ob=object_mesh('浮叶',vs,fs,leaf_mats[palette])
    for face in ob.data.polygons:face.use_smooth=True
    verts=[];faces=[]
    def trace(points,r0,r1):
        for j,(t,f) in enumerate(points):
            width=r0+(r1-r0)*j/(len(points)-1)
            X,Y,Z=point(t,f,.00064)
            verts.extend(((X-b*width,Y+a*width,Z),(X+b*width,Y-a*width,Z)))
            if j:
                p=len(verts)-4;faces.append((p,p+1,p+3,p+2))
    trace([(-.14,0),(.01,0),(.18,0),(.38,0),(.62,0),(.82,0),(.96,0)],.00130,.00010)
    for t in (.15,.29,.44,.60,.74):
        for f in (-1,1):
            trace([(t,0),(t+.065,f*.43),(t+.14,f*.84)],.00083,.00020)
    object_mesh('浮叶叶脉',verts,faces,vein)
    # Render-sized water beads on the exposed midrib catch the same sky as the water.
    for t,f in ((.28,.32),(.69,-.31)):
        X,Y,Z=point(t,f,.0010)
        bead(X,Y,Z,length*.017,length*.0075)
droplet,sh=finish('细水珠 / 接触弯月面',(.78,.86,.83),.0,.055)
sh.inputs['IOR'].default_value=1.333;sh.inputs['Transmission Weight'].default_value=.88
def bead(x,y,z,r,h):
    verts=[(x,y,z+h)];faces=[];segs=12
    for layer in range(1,5):
        phi=math.pi/2*layer/4
        for j in range(segs):
            a=math.tau*j/segs
            verts.append((x+r*math.sin(phi)*math.cos(a),y+r*math.sin(phi)*math.sin(a),z+h*math.cos(phi)))
    for j in range(segs):faces.append((0,1+j,1+(j+1)%segs))
    for a in range(3):
        for j in range(segs):
            h1=1+a*segs+j;h2=1+a*segs+(j+1)%segs
            faces.append((h1,h1+segs,h2+segs,h2))
    ob=object_mesh('接触小水珠',verts,faces,droplet)
    for face in ob.data.polygons:face.use_smooth=True
# The sparse capillary crests are modelled as clear water, tapered smoothly at both ends.
# Their two moving contact zones are confined to existing photographic water patches.
def crest(cx,cy,r,start,end):
    vs=[];faces=[];N=70
    for i in range(N+1):
        t=i/N;phi=start+(end-start)*t;fade=math.sin(math.pi*t)**.8
        for lateral,up in ((-1,0),(0,1),(1,0)):
            rad=r+.0027*lateral*fade
            x=cx+rad*math.cos(phi);y=cy+.83*rad*math.sin(phi)
            vs.append((x,y,height(x,y)+.00018+.0011*up*fade))
        if i:
            k=i*3
            faces.extend(((k-3,k,k+1,k-2),(k-2,k+1,k+2,k-1)))
    ob=object_mesh('浮堰旁弧形波脊',vs,faces,water)
    for face in ob.data.polygons:face.use_smooth=True
for rad in (.043,.068,.099):crest(.729,.174,rad,-.49,2.52)
for rad in (.048,.071):crest(1.16,-.068,rad,-2.62,.98)
# Sparse leaves approach from +X; two have passed the crest into the wet chamber.
for x,y,l,a,p in [(1.24,-.25,.135,.62,1),(1.13,-.06,.085,2.45,0),(1.20,.16,.11,1.96,2),
                    (1.02,.055,.096,-1.7,3),(1.33,.40,.085,.53,2),(.945,.18,.077,.32,0),
                    (.826,.129,.073,-.18,2),(.719,.127,.102,2.53,1),(.563,.142,.080,.38,0),(.429,.169,.056,-.57,3)]:
    leaf(x,y,l,a,p)

target=Vector((.734,.042,.552))
direction=Vector((.91,-1.52,1.29)).normalized()
cam=bpy.data.objects.new('水面剖视 / 72 mm',bpy.data.cameras.new('72 mm 产品剖视'))
scene.collection.objects.link(cam);scene.camera=cam;cam.data.lens=72;cam.data.clip_start=.005
cam.location=target+direction*2.90;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()

scene.world=bpy.data.worlds.new('临水天光');scene.world.use_nodes=True
nt=scene.world.node_tree;nodes=nt.nodes;links=nt.links;bg=nodes['Background']
sky=nodes.new('ShaderNodeTexCoord');nz=nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=3.8;nz.inputs['Detail'].default_value=2
scale=nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=(1.6,1.8,3.5)
links.new(sky.outputs['Normal'],scale.inputs[0]);links.new(scale.outputs[0],nz.inputs['Vector'])
cr=nodes.new('ShaderNodeValToRGB')
cr.color_ramp.elements[0].position=.29;cr.color_ramp.elements[0].color=(.11,.16,.16,1)
cr.color_ramp.elements[1].position=.68;cr.color_ramp.elements[1].color=(.91,1.,1.05,1)
mid=cr.color_ramp.elements.new(.49);mid.color=(.39,.50,.52,1)
links.new(nz.outputs['Fac'],cr.inputs[0]);links.new(cr.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.74
def lamp(label,pos,power,w,h,c):
    light=bpy.data.lights.new(label,'AREA');light.shape='RECTANGLE';light.energy=power;light.size=w;light.size_y=h;light.color=c
    ob=bpy.data.objects.new(label,light);scene.collection.objects.link(ob);ob.location=pos
    ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
lamp('阴天窗光 / 暖',(-1.15,-.62,3.4),90,3.20,2.4,(1,.94,.83))
lamp('岸面反射',(2.4,1.8,2.6),60,.76,1.90,(.88,.96,1))
lamp('筛面补光',(2.2,-2,2.2),55,1.90,1.25,(.82,.91,1))
scene.render.engine='CYCLES';scene.cycles.samples=5 if args.preview else 40;scene.cycles.max_bounces=6
scene.cycles.use_denoising=False
if sys.platform=='darwin':
    settings=bpy.context.preferences.addons['cycles'].preferences
    try:
        settings.compute_device_type='METAL';settings.refresh_devices()
        for device in settings.devices:device.use=device.type=='METAL'
        if any(d.use for d in settings.devices):scene.cycles.device='GPU'
    except TypeError:
        pass
scene.render.resolution_x=1450;scene.render.resolution_y=850;scene.render.resolution_percentage=44 if args.preview else 100
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=.03
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=96;scene.render.filepath=str(args.output/name)

def project(point):
    p=world_to_camera_view(scene,cam,point)
    return [round(p.x,5),round(1-p.y,5)]

# Ray test the solid mechanisms before adding the optically transmissive water to
# camera visibility. Where a direct above-water sight line exists it is preferred.
bpy.context.view_layer.update()
def visible_uv(obj,priority=None,samples=None):
    hits=[]
    dg=bpy.context.evaluated_depsgraph_get()
    if samples is None: samples=(obj.matrix_world@face.center for face in obj.data.polygons)
    for point in samples:
        if priority and not priority(point):
            continue
        uv=project(point)
        if not (.025<uv[0]<.975 and .035<uv[1]<.965):
            continue
        r=point-cam.location;axis=r.normalized();origin=cam.location
        for count in range(3):
            yes,pos,_,_,first,_=scene.ray_cast(dg,origin,axis,distance=(point-origin).length+.00025)
            if not yes:break
            if first.original==obj and (pos-point).length<.00025:
                hits.append((count,*uv));break
            if first.original not in surface_parts:break
            origin=pos+axis*.00012
    if not hits:return None
    k=min(h[0] for h in hits);choices=[h[1:] for h in hits if h[0]==k]
    mx=sorted(c[0] for c in choices)[len(choices)//2];my=sorted(c[1] for c in choices)[len(choices)//2]
    return list(min(choices,key=lambda c:(c[0]-mx)**2+(c[1]-my)**2))

anchors={}
for label,key,priority in [('浮堰','inlet_float_weir',lambda p:p.x<.78),('侧筛','gill_screen_5mm',lambda p:p.z>waterline+.005),('底筛','washthrough_floor_screen',None)]:
    anchors[label]=visible_uv(parts[key],priority) or visible_uv(parts[key])
float_obj=parts['weir_side_float_175']
contact=[]
for edge in float_obj.data.edges:
    a,b=(float_obj.matrix_world@float_obj.data.vertices[i].co for i in edge.vertices)
    da=a.z-height(a.x,a.y);db=b.z-height(b.x,b.y)
    if da*db<0:
        # Slightly favour the dry side so the camera ray resolves the float skin.
        contact.append(a.lerp(b,da/(da-db)))
anchors['水线']=visible_uv(float_obj,samples=contact)
if anchors['水线'] is None:
    raise ValueError('The actual float/water contact is hidden by the viewing section.')
print('WATER ANCHORS',anchors,flush=True)
if not all(anchors.values()): raise ValueError('One or more original parts are occluded by the render section.')
# Use actual slot apertures for the schematic leakage paths. Rays originate just
# inside the screen bounding box and traverse its thickness along the screen normal.
def slot_at(obj,point,axis,vary):
    for part in range(19):
        for sign in (1,-1):
            q=Vector(point)+Vector(vary)*sign*part*.001
            yes,*_=obj.ray_cast(q,Vector(axis),distance=.035)
            if not yes:return q
    raise ValueError('No open slot at the proposed section')
side_slot=slot_at(parts['gill_screen_5mm'],(.570,.358,.496),(0,1,0),(1,0,0))
floor_slot=slot_at(parts['washthrough_floor_screen'],(.464,-.081,.336),(0,0,-1),(1,0,0))
def path(points): return [project(Vector(p)) for p in points]
axes={
    '浮叶入仓':path([(1.19,.023,height(1.19,.023)),(.94,.041,height(.94,.041)),(.722,.048,waterline),(.56,.045,waterline)]),
    '侧筛排水':path([(.592,.23,.509),(side_slot.x,.32,.497),(side_slot.x,.37,.496),(side_slot.x,.44,.495)]),
    '底筛排水':path([(.479,floor_slot.y,.400),(.470,floor_slot.y,.354),(floor_slot.x,floor_slot.y,.321),(floor_slot.x-.007,floor_slot.y,.273)])}
annotation={'图像':name,'锚点':anchors,'示意路径':axes}
(args.output/'水面浮堰作业标注.json').write_text(json.dumps(annotation,ensure_ascii=False,indent=2)+'\n')
bpy.ops.render.render(scene=scene.name,write_still=True)
