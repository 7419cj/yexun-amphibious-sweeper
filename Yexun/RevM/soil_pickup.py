"""Blender 4.3.2 cutaway study of a soil-mode head at the RevM side riser.
The master assembly uses metres. Profile inputs below are layout hypotheses in mm.
"""
from pathlib import Path
import bpy
from mathutils import Vector
import math
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.system='METRIC'
def group(name):
    c=bpy.data.collections.new(name);s.collection.children.link(c);return c
hardware=group('01 吹吸头总成');cover=group('02 可拆近侧盖板');demo=group('03 剖视展示 / 土样与叶片')
def pos(x,y,z):return ((-529-y)*.001,(x-541)*.001,z*.001)
def mat(name,rgb,metal=0,rough=.42):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
    return m
alloy=mat('喷粉铝 / 暖瓷白',(.68,.62,.48),.43);graph=mat('吸道与沉砂盒 / 石墨灰',(.07,.11,.105),.46)
bronze=mat('气刀与检修拉片 / 铜橙',(.55,.195,.056),.61)
soil=mat('试样 / 土层',(.21,.134,.077));stone=mat('试样 / 碎石',(.32,.29,.24))
leaf=mat('试样 / 落叶',(.64,.245,.038));seal=mat('密封 / 橡胶',(.035,.040,.038))
def mesh(name,verts,faces,m,col=hardware,bev=0):
    d=bpy.data.meshes.new(name);d.from_pydata([pos(*v) for v in verts],[],faces);d.update()
    o=bpy.data.objects.new(name,d);col.objects.link(o);d.materials.append(m)
    if bev:
        b=o.modifiers.new('折边倒角','BEVEL');b.width=.001*bev;b.segments=3
        o.modifiers.new('钣金法向','WEIGHTED_NORMAL')
    return o
def sheet(name,outline,y1,y2,m,col=hardware,bev=1):
    n=len(outline);verts=[(x,y,z) for y in (y1,y2) for x,z in outline]
    faces=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(j,n+j,n+(j+1)%n,(j+1)%n) for j in range(n)]
    return mesh(name,verts,faces,m,col,bev)
def quad(name,x1,z1,x2,z2,y1,y2,t,m):
    dx=x2-x1;dz=z2-z1;k=t/math.hypot(dx,dz);a,b=-dz*k,dx*k
    return sheet(name,[(x1,z1),(x2,z2),(x2+a,z2+b),(x1+a,z1+b)],y1,y2,m)
def ring(name,outer,inner,z1,z2,m):
    def corners(rect,z):
        x,y=rect;return [(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    v=corners(outer,z1)+corners(inner,z1)+corners(outer,z2)+corners(inner,z2)
    f=[]
    for i in range(4):
        j=(i+1)%4
        f.extend([(i,j,j+8,i+8),(4+j,4+i,12+i,12+j),(8+i,8+j,12+j,12+i),(j,i,i+4,j+4)])
    return mesh(name,v,f,m,bev=.4)
# Raised intake at the front, expansion/drop space at the outer bend, vertical outlet.
side=[(-82,38),(-37,32),(-30,14),(24,14),(32,28),(28,134),(-28,134),(-38,95),(-82,65)]
for col,y in [(hardware,43),(cover,-45)]:sheet('可卸吸口侧板',side,y,y+2,alloy,col,1)
quad('吸口上导流面',-82,65,-38,95,-45,45,2,alloy)
quad('上导流面至吸道',-38,95,-28,134,-45,45,2,alloy)
quad('沉降挡壁',32,28,28,134,-45,45,2,alloy)
quad('进气下唇',-82,38,-37,32,-45,45,2,graph)
quad('下唇 / 落砂斜面',-37,32,-30,14,-45,45,2,graph)
# Removable tray closes the bottom of the chamber in operation.
sheet('沉砂抽屉底板',[(-31,12),(25,12),(32,28),(29,28),(23,16),(-31,16)],-45,45,graph)
sheet('抽屉面板',[(-32,11),(33,11),(33,30),(-32,30)],-47,-44,graph,cover)
sheet('抽屉抽拉片',[(-13,16),(13,16),(13,21),(-13,21)],-54,-44,bronze,cover)
ring('原直管配合端 / 至直管', (28,45),(25,42),130,134,graph)
# Offset below deck level; then ease back to the inherited 50 × 84 mm elbow bore.
rows=[(134,0,28,45),(250,0,28,45),(315,30,35,38),(390,69,45,28),(434,69,45,28)]
verts=[];faces=[]
for z,offset,sx,sy in rows:
    for ax,ay in [(sx,sy),(sx-3,sy-3)]:
        verts.extend([(-ax,offset-ay,z),(ax,offset-ay,z),(ax,offset+ay,z),(-ax,offset+ay,z)])
for i in range(len(rows)-1):
    for j in range(4):
        k=(j+1)%4;off=8*i
        faces.extend([(off+j,off+k,off+k+8,off+j+8),(off+4+k,off+4+j,off+12+j,off+12+k)])
for off in [0,8*(len(rows)-1)]:
    for j in range(4):
        k=(j+1)%4;faces.append((off+j,off+4+j,off+4+k,off+k))
riser=mesh('偏置上升管 / 至原弯头',verts,faces,graph)
# Removable for the cutaway photograph; full riser is visible in solid viewport.
riser.hide_render=True
stub=ring('摄影参照 / 上升管局部', (28,45),(25,42),134,158,graph)
hardware.objects.unlink(stub);demo.objects.link(stub)
# Narrow slot discharges into the shaded pickup zone. Feed enters from the left end.
nozzle=[(-157,28),(-157,17),(-126,21),(-126,24)]
for i in [0,1,3]:
    x,z=nozzle[i];xx,zz=nozzle[(i+1)%4];quad('狭缝气刀壁',x,z,xx,zz,-43,43,1.2,bronze)
sheet('气刀端盖',nozzle,43,45,bronze)
# Air feed is open on the opposite end of the hollow nozzle.
for y in (-48,46):
    sheet('连接耳 / 侧臂',[(-155,27),(-149,24),(-78,54),(-63,58),(-63,65),(-82,62)],y,y+2,graph)
# The surrounding screen limits lateral discharge; its near side is cut for the photograph.
for col,y in [(hardware,49),(cover,-51)]:
    sheet('侧挡风帘',[(-160,32),(-78,66),(-76,49),(-154,12)],y,y+2,seal,col)
# Display samples are a separate collection and excluded from the working assembly.
def rock(name,x,y,z,rx,ry,rz,m):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=pos(x,y,z))
    o=bpy.context.object;o.name=name;o.scale=tuple(.001*v for v in (rx,ry,rz))
    for c in list(o.users_collection):c.objects.unlink(o)
    demo.objects.link(o);o.data.materials.append(m)
sheet('地表剖面',[(-180,-8),(53,-8),(53,0),(-180,0)],-64,62,soil,demo)
for i,(x,y,z,r) in enumerate([(-142,0,2,6),(-124,12,2,4),(-104,0,3,8),(-86,10,2,5),(-17,0,18,4),(6,5,19,5)]):
    rock('碎石',x,y,z,r,r*.8,r*.65,stone)
for x,y,z,tilt in [(-130,3,6,.2),(-109,5,19,.6),(-68,0,51,.38),(-29,2,76,.88)]:
    # Multiple positions along a conceptual trajectory, not particles from a CFD run.
    pts=[(-12,0,0),(-4,-5,-1),(4,-5,.2),(12,0,2),(2,5,-1),(-6,4,0),(0,0,1.5)]
    mesh('叶片 / 路径示意',[(x+a,y+b,z+c+a*tilt) for a,b,c in pts],[(6,i,(i+1)%6) for i in range(6)],leaf,demo)
world=bpy.data.worlds.new('摄影棚');world.use_nodes=True;s.world=world
bg=world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.79,.78,.70,1);bg.inputs[1].default_value=.65
def point(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
for xyz,power in [((-200,-300,440),6),((220,100,250),4)]:
    light=bpy.data.lights.new('柔光','AREA');light.energy=power;light.shape='DISK';light.size=.30
    o=bpy.data.objects.new('柔光',light);s.collection.objects.link(o);o.location=pos(*xyz);point(o,pos(-60,0,55))
cam=bpy.data.objects.new('吹吸头剖视镜头',bpy.data.cameras.new('工程摄影'));s.collection.objects.link(cam)
cam.location=pos(-177,-580,160);point(cam,pos(-60,0,73));cam.data.type='ORTHO';cam.data.ortho_scale=.344;s.camera=cam
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=False
s.render.resolution_x=980;s.render.resolution_y=560;s.render.resolution_percentage=100
# With the near wall removed this is an explanatory cutaway, not a proposed open operating state.
cover.hide_render=True
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94;s.render.filepath='//土面吹吸头剖视.jpg'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'土面吹吸头.blend'),compress=True)
bpy.ops.render.render(write_still=True)
