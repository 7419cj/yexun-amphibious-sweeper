"""Hardened pavement intake in working position, photographed from the current assembly.

blender -b 叶巡_多地表清扫总装.blend -P action_pavement.py -- --preview --output /tmp/stone
blender -b 叶巡_多地表清扫总装.blend -P action_pavement.py
python finish_recovery.py 硬地刷扫作业剖视
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

root = Path(__file__).resolve().parent
cli = argparse.ArgumentParser()
cli.add_argument('--preview', action='store_true')
cli.add_argument('--output', type=Path, default=root)
cli.add_argument('--camera', choices=('primary','front','low'), default='primary')
options=cli.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
options.output.mkdir(parents=True, exist_ok=True)
source=bpy.context.scene
scene=bpy.data.scenes.new('硬质步道 / 在位剖示')
# The lower intake, both side brush spindles, both rails and the whole conveying line
# retain their installed positions. Inspection covers and the soil module are omitted.
objects={}
source_dg=bpy.context.evaluated_depsgraph_get()

def cut_copy(part, cuts):
    ev=part.evaluated_get(source_dg)
    dst=bpy.data.meshes.new_from_object(ev,depsgraph=source_dg)
    dst.transform(ev.matrix_world)
    bm=bmesh.new();bm.from_mesh(dst)
    for point,normal in cuts:
        result=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=1e-7,
                                     plane_co=point,plane_no=normal,clear_outer=True)
        cut=[e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary and e.is_valid]
        if cut:bmesh.ops.holes_fill(bm,edges=cut,sides=0)
    bm.to_mesh(dst);bm.free()
    ob=bpy.data.objects.new('摄影剖切 / '+part.name,dst)
    scene.collection.objects.link(ob)
    return ob
def x_extent(ob):
    xs=[(ob.matrix_world@Vector(p)).x for p in ob.bound_box]
    return min(xs),max(xs)
for part in source.objects:
    if part.type not in ('MESH','CURVE') or part.hide_render:continue
    name=part.name
    if name.startswith('Pickup.Shoe.'):
        if '剥离' in name:continue   # Head chute is beyond the sectioned length of belt.
        # Keep the far 310 mm and a near witness section. Leaves and the exposed central
        # contact surfaces remain readable, while the physical backing shoe is present.
        objects[name]=cut_copy(part,[((0,-.04,0),(0,-1,0))])
        objects[name+' / 近侧留样']=cut_copy(part,[((0,-.245,0),(0,1,0))])
        continue
    if name.startswith('Side.Deck / 侧刷安装桥'):
        for sign in (-1,1):
            center=sign*.447
            tag=name+(' / 右端' if sign<0 else ' / 左端')
            objects[tag]=cut_copy(part,[((-.947,0,0),(-1,0,0)),((-.836,0,0),(1,0,0)),
                                         ((0,center-.065,0),(0,-1,0)),((0,center+.065,0),(0,1,0)),
                                         ((0,0,.243),(0,0,-1))])
        continue
    if name.startswith('Side.Deck') or name=='front_guard':continue
    fitted=part.get('paved_group') in ('主滚刷','侧刷','斜输送带') or name.startswith(('PickupMount.','ShoeMount.'))
    legacy=name.startswith('roller_strip_') or name in ('rail_0','rail_1','G10_Throat')
    if not (fitted or legacy):continue
    a,b=x_extent(part)
    # Show the bottom and receiving reach of the actual conveyor. An X plane
    # sections the rails and both runs, retaining the genuine belt/cheek spacing.
    if a>-.215:continue
    if b>-.215:
        objects[name]=cut_copy(part,[((-.215,0,0),(1,0,0))])
    else:
        scene.collection.objects.link(part);objects[name]=part
assert any(n.startswith('Paved.Belt.轴承座.张紧端') for n in objects)
bpy.context.window.scene=scene
scene.render.engine='CYCLES';scene.cycles.device='CPU'
if sys.platform=='darwin':
    cp=bpy.context.preferences.addons['cycles'].preferences
    try:
        cp.compute_device_type='METAL';cp.refresh_devices()
        for dev in cp.devices:dev.use=dev.type=='METAL'
        if any(dev.use for dev in cp.devices):scene.cycles.device='GPU'
    except TypeError:pass
scene.cycles.samples=5 if options.preview else 48
scene.cycles.max_bounces=5;scene.cycles.use_denoising=False
scene.render.resolution_x=1450;scene.render.resolution_y=850
scene.render.resolution_percentage=46 if options.preview else 100
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=96
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.04
world=bpy.data.worlds.new('漫射天光');world.use_nodes=True
bg=world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.78,.83,.84,1);bg.inputs[1].default_value=.38
scene.world=world
def mesh(name,vs,polys,mat):
    m=bpy.data.meshes.new(name);m.from_pydata(vs,[],polys);m.update();m.materials.append(mat)
    o=bpy.data.objects.new(name,m);scene.collection.objects.link(o);return o
def mat(name,colour,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True;sh=m.node_tree.nodes['Principled BSDF'];sh.inputs['Base Color'].default_value=(*colour,1);sh.inputs['Roughness'].default_value=rough
    return m
def slab_mat(name,value):
    m=mat(name,value,.82);nt=m.node_tree;sh=nt.nodes['Principled BSDF']
    geo=nt.nodes.new('ShaderNodeNewGeometry')
    tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=570
    nt.links.new(geo.outputs['Position'],tex.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    for el,fac in zip(ramp.color_ramp.elements,(.67,1.25)):
        el.color=tuple(v*fac for v in value)+(1,)
    nt.links.new(tex.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],sh.inputs['Base Color'])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00034;bump.inputs['Strength'].default_value=.21
    nt.links.new(tex.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],sh.inputs['Normal']);return m

stone=[slab_mat('烧面石材 / '+str(i),c) for i,c in enumerate(((.232,.216,.179),(.212,.195,.164),(.257,.232,.195),(.242,.225,.19)))]
grout=mat('石缝 / 嵌填砂',(.113,.102,.084),.95)
mesh('找平层',[(-14,-14,-.003),(14,-14,-.003),(14,14,-.003),(-14,14,-.003)],[(0,1,2,3)],grout)
rng=random.Random(1270)
for row in range(-8,9):
    for col in range(-9,10):
        x=.80*col+(row%2)*.40;y=.48*row-.13
        # A bevelled narrow joint casts a real shadow at the edge of each slab.
        vertices=[(x+dx,y+dy,z) for z,margin in ((-.002,.0014),(0,.0025)) for dx,dy in (
            (margin,margin),(.80-margin,margin),(.80-margin,.48-margin),(margin,.48-margin))]
        mesh('铺装板',vertices,[(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],rng.choice(stone))
leaf_colours=((.225,.025,.009),(.39,.15,.019),(.125,.031,.008),(.32,.061,.018),(.50,.242,.055))
leaf_mats=[mat('落叶 / '+str(i),c,.56) for i,c in enumerate(leaf_colours)]
ribmat=mat('干叶中脉',(.255,.127,.041),.67)
rng=random.Random(2839)
def leaf(base,length,angle,*,normal=(0,0,1),tangent=(1,0,0),kind=None,tone=None):
    # Build each leaf from its real support point: the origin is the lamina centre.
    n=Vector(normal).normalized();t=Vector(tangent)
    t=(t-n*t.dot(n)).normalized();b=n.cross(t)
    ca,sa=math.cos(angle),math.sin(angle)
    along=ca*t+sa*b;across=-sa*t+ca*b;base=Vector(base)+.0005*n
    kind=kind or rng.choice(('alder','willow','oak'))
    tone=rng.randrange(len(leaf_mats)) if tone is None else tone
    width=length*{'alder':.26,'willow':.13,'oak':.235}[kind]
    curl=length*rng.uniform(.023,.068);twist=rng.uniform(-.6,.6)
    def profile(u):
        arc=math.sin(math.pi*u)**.79
        if kind=='oak':arc*=.79+.21*math.cos(10*math.pi*u+.7)
        if kind=='alder':arc*=.91+.09*math.cos(30*math.pi*u)
        return width*arc
    def surface(u,f):
        v=f*profile(u)
        ridge=curl*((1-abs(f))*.56*math.sin(math.pi*u)+(u-.51)**2*1.6+f*twist*(u-.44))
        return base+along*((u-.5)*length)+across*v+n*ridge
    vs=[];fs=[]
    for j in range(33):
        for f in (-1,-.52,0,.52,1): vs.append(surface(j/32,f))
        if j:
            for k in range(4):
                a=(j-1)*5+k;fs.append((a,a+1,a+6,a+5))
    body=mesh('自然落叶 / '+kind,vs,fs,leaf_mats[tone])
    for face in body.data.polygons:face.use_smooth=True
    # Narrow, tapered ribbons follow the cupped surface, including branching veins.
    veins=[];faces=[]
    def ribbon(curve,w0,w1):
        start=len(veins)
        for j,pt in enumerate(curve):
            tangent=(curve[min(len(curve)-1,j+1)]-curve[max(0,j-1)]).normalized()
            w=n.cross(tangent).normalized()*(w0+(w1-w0)*j/(len(curve)-1))
            veins.extend((pt+n*.00012-w,pt+n*.00012+w))
            if j:
                i=start+2*j;faces.append((i-2,i-1,i+1,i))
    start=surface(0,0)-along*(.14*length)
    ribbon([start]+[surface(u/12,0) for u in range(13)],length*.008,length*.0014)
    for j in range(2,9,2):
        for side in (-1,1):
            ribbon([surface(j/12+.14*k/4,side*.80*k/4) for k in range(5)],length*.0028,length*.0007)
    mesh('叶脉 / '+kind,veins,faces,ribmat)
for x,y in [(-1.24,.35),(-1.18,.22),(-1.09,-.04),(-1.03,.16),(-1.13,.46),(-.91,.22),
            (-1.07,-.55),(-1.19,-.41),(-1.22,-.12),(-1.07,.09),(-.94,-.18)]:
    leaf((x,y,.0005),rng.uniform(.047,.087),rng.uniform(0,math.tau))
leaf((-1.10,-.55,.0005),.12,-.4,kind='oak',tone=0)
leaf((-1.025,.34,.0005),.103,1.06,kind='alder',tone=3)
leaf((-.874,-.142,.0005),.096,1.29,kind='willow',tone=1)

def first_surface(prefix,origin,direction):
    origin=Vector(origin);direction=Vector(direction).normalized();hit=None
    for name,ob in objects.items():
        if not name.startswith(prefix):continue
        ev=ob.evaluated_get(source_dg);inv=ev.matrix_world.inverted()
        ok,p,no,_=ev.ray_cast(inv@origin,(inv.to_3x3()@direction).normalized())
        if not ok:continue
        p=ev.matrix_world@p
        distance=(p-origin).length
        if hit is None or distance<hit[0]:
            hit=(distance,p,(inv.transposed().to_3x3()@no).normalized(),name)
    assert hit, (prefix,origin)
    return hit[1:]
# Two pockets of the inclined carry run are resolved from the fitted cleat centres.
# Centre each lamina on an actual first hit from above, between two cleats.
sys.path.insert(0,str(root))
from paved_belt import xyz,C,S
n_belt=Vector((-S,0,C));t_belt=Vector((C,0,S));stations=[]
for name,ob in objects.items():
    if name.startswith('Paved.Belt.横挡板'):
        center=sum((ob.matrix_world@Vector(p) for p in ob.bound_box),Vector())/8
        stations.append((center.x+.133)*C+(center.z-.608)*S)
stations=sorted(set(round(v,4) for v in stations))
pockets=[(a+b)/2 for a,b in zip(stations,stations[1:]) if .035<b-a<.13]
for aim,y,tone,length,angle in [(-.425,-.030,0,.138,1.28),(-.301,.095,4,.102,-1.36)]:
    u=min(pockets,key=lambda v:abs(v-aim))
    point,n,_=first_surface(('Paved.Belt.闭环输送带',),xyz(u*1000,y*1000,115),-n_belt)
    leaf(point,length,angle,normal=n,tangent=t_belt,kind='oak' if tone==0 else 'alder',tone=tone)
# A curled leaf touches the brush-facing surface; its support is read from the authored mesh.
point,n,_=first_surface(('roller_strip_','pickup_drum'),(-1.02,-.083,.099),(1,0,0))
leaf(point,.106,-.17,normal=n,tangent=(0,1,0),kind='alder',tone=3)
camdata=bpy.data.cameras.new('摄像机 / 步道剖示');camdata.lens=50;camdata.clip_start=.004
cam=bpy.data.objects.new('步道剖示 / 相机',camdata);scene.collection.objects.link(cam);scene.camera=cam
target,eye={
    'primary':((-.72,-.018,.183),(-2.70,-1.77,1.32)),
    'front':((-.72,-.024,.167),(-2.44,-1.55,1.17)),
    'low':((-.72,.032,.158),(-2.04,2.08,1.04))}[options.camera]
cam.location=Vector(eye);cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,pos,size,width,energy,color):
    d=bpy.data.lights.new(name,'AREA');d.shape='RECTANGLE';d.size=size;d.size_y=width;d.energy=energy;d.color=color
    ob=bpy.data.objects.new(name,d);scene.collection.objects.link(ob);ob.location=pos
    ob.rotation_euler=(Vector((-.69,.02,.19))-ob.location).to_track_quat('-Z','Y').to_euler()
lamp('大柔光箱',(-2.13,-1.20,2.76),2.3,1.5,215,(1,.89,.75))
lamp('金属侧光',(.3,.3,2.0),.38,1.9,159,(.83,.91,1))
lamp('正面反光',(-1.6,1.85,1.11),1.4,.78,91,(.9,.95,1))
lamp('刷丝轮廓',(-.46,-1.85,1.2),1.9,.37,54,(1,.91,.79))
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def project(point):
    p=world_to_camera_view(scene,cam,Vector(point))
    return [round(p.x,6),round(1-p.y,6)]
def visible_point(prefix,ideal):
    accept=[ob for n,ob in objects.items() if n.startswith(prefix)]
    score=float('inf');best=None
    for ob in accept:
        ev=ob.evaluated_get(dg);m=ev.to_mesh()
        try:
            for poly in list(m.polygons)[::max(1,len(m.polygons)//130)]:
                pt=ev.matrix_world@poly.center;uv=project(pt)
                if not (.04<uv[0]<.96 and .06<uv[1]<.94):continue
                distance=(uv[0]-ideal[0])**2+(uv[1]-ideal[1])**2
                if distance>=score:continue
                vec=pt-cam.location
                ok,where,_,_,first,_=scene.ray_cast(dg,cam.location,vec.normalized(),distance=vec.length+.00013)
                if ok and first.original==ob and (pt-where).length<.00013:
                    score=distance;best={'物件':ob.name.removeprefix('摄影剖切 / '),'世界坐标_m':[round(v,6) for v in pt],'uv':uv}
        finally:ev.to_mesh_clear()
    return best
anchors={}
for label,prefix,ideal in [('边刷刷束',('Side.L.尼龙刷束','Side.R.尼龙刷束'),(.31,.73)),
                          ('主滚刷',('roller_strip_','pickup_drum'),(.49,.56)),
                          ('斜输送带',('Paved.Belt.横挡板','Paved.Belt.闭环输送带'),(.76,.26)),
                          ('尾辊轴承座',('Paved.Belt.轴承座.张紧端',),(.73,.59))]:
    hit=visible_point(prefix,ideal)
    if hit:anchors[label]=hit
if not {'边刷刷束','主滚刷','斜输送带'} <= anchors.keys():raise RuntimeError('Camera verification failed: '+str(anchors))
# Independent schematic paths. They describe a nominal direction of material transfer.
# They are deliberately separate from hardware labels and from the product photograph.
paths={
    '边刷向内归拢':[Vector((-.890+.194*math.cos(math.radians(a)),.447+.194*math.sin(math.radians(a)),.014)) for a in range(100,301,20)],
    '主刷带叶上行':[Vector((-.7+.14*math.cos(math.radians(a)),.105,.138+.14*math.sin(math.radians(a)))) for a in range(-130,42,14)],
    '沿带面上送':[xyz(u,-22,43) for u in (-525,-478,-425,-370,-316)]}
data={'图像':'硬地刷扫作业剖视.jpg','尺寸_px':[1450,850],'投影':'左上原点，归一化像面；引线锚点经过相机到可见面的首个命中核对。',
      '展示范围':'装配坐标不变。摄影剖留侧刷安装桥和斜带接料段，省略外罩、前护板和土面可拆吸头。地面与落叶为程序化场景。移动路径仅表示原理。','标注':anchors,
      '锚点':{short:anchors[label]['uv'] for short,label in [('侧刷','边刷刷束'),('滚刷','主滚刷'),('斜输送带','斜输送带')]},

      '路径示意':{n:{'世界坐标_m':[[round(v,6) for v in p] for p in path],'uv':[project(p) for p in path]} for n,path in paths.items()}}
(options.output/'硬地刷扫作业标注.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
scene.render.filepath=str(options.output/'硬地刷扫作业剖视.jpg')
print('PAVEMENT CAMERA',options.camera,{n:p['uv'] for n,p in anchors.items()},flush=True)
bpy.ops.render.render(write_still=True,scene=scene.name)
