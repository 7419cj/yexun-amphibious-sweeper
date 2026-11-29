"""Build and photograph the enclosed level cassette exchanger. Dimensions use metres."""
from pathlib import Path
import math, json, sys
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from bin_finish import update
origin=bpy.context.scene
s=bpy.data.scenes.new('叶巡 / 双仓水平交换')
bpy.context.window.scene=s
s.unit_settings.system='METRIC';s.frame_end=232
def group(n):
    c=bpy.data.collections.new(n);s.collection.children.link(c);return c
car=group('01 / 车体');bins=group('02 / 可换集叶仓');body=group('03 / 站体围护')
door=group('04 / 预留');mechanism=group('05 / 双仓换位台');rig=group('06 / 摄影')
def empty(n,col):
    o=bpy.data.objects.new(n,None);col.objects.link(o);o.empty_display_size=.12;return o
def mat(n,rgb,metal=0,rough=.4,emission=0):
    m=bpy.data.materials.new(n);m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*rgb,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
    if emission:b.inputs['Emission Color'].default_value=(*rgb,1);b.inputs['Emission Strength'].default_value=emission
    return m
iv=mat('Porcelain / powder coat',(.69,.64,.53),.36,.34)
graph=mat('Graphite / aluminium',(.075,.091,.088),.50,.29)
gasket=mat('Door seals',(.023,.026,.024),.08,.63)
bronze=mat('Copper-orange anodised',(.48,.19,.07),.7,.34)
al=mat('Brushed rails',(.43,.46,.45),.79,.30)
tint=mat('Inspection window / smoked',(.052,.105,.11),.6,.15)
indicator=mat('Alignment lighting',(.36,.78,.62),.12,.30,.45)
floor_mat=mat('Paved service apron',(.34,.32,.27),.08,.74)
def move(o,to):
    for c in list(o.users_collection):c.objects.unlink(o)
    to.objects.link(o)
def block(n,ctr,dim,m,col=body,r=.012,parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=ctr);o=bpy.context.object;o.name=n
    o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if r:
        b=o.modifiers.new('Edge radius','BEVEL');b.width=min(r,min(dim)*.47);b.segments=4
        w=o.modifiers.new('Face normals','WEIGHTED_NORMAL');w.keep_sharp=True
    o.data.materials.append(m);move(o,col);o.parent=parent;return o
def rod(n,p,q,rad,m,col=mechanism,parent=None):
    a,b=Vector(p),Vector(q);v=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=rad,depth=v.length,location=(a+b)/2)
    o=bpy.context.object;o.name=n;o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
    o.data.materials.append(m);move(o,col);o.parent=parent;return o
def key(o,values):
    for frame,loc in values:
        o.location=loc;o.keyframe_insert(data_path='location',frame=frame)
    if o.animation_data:
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
vehicle=empty('车辆进出轨迹',car);full=empty('满仓 A / 水平轨迹',bins);spare=empty('空仓 B / 水平轨迹',bins)
shuttle=empty('横移台 / 双工位',mechanism)
grab=empty('拉钩 A',mechanism);grab2=empty('拉钩 B',mechanism)
src_bin_parent=bpy.data.objects['bin'].parent;items={}
for o in list(origin.objects):
    if o.name.startswith('STAGE ') or o.hide_render or o.type not in ('MESH','CURVE','FONT'):continue
    mobile=o.parent==src_bin_parent
    ob=o.copy();world=o.matrix_world.copy();ob.parent=None;ob.animation_data_clear()
    (bins if mobile else car).objects.link(ob);ob.parent=full if mobile else vehicle;ob.matrix_world=world;ob.hide_render=False
    if mobile:items[o.name]=ob
bpy.context.view_layer.update()
assert {'bin','bin_rim','weir_side_float_175'}<=items.keys()
update(items)
for n,o in items.items():
    b=o.copy();b.name='备用仓 / '+n;bins.objects.link(b);b.parent=spare
# Keep the vehicle out of the dependency graph during station primitive creation.
# It is relinked before evaluating or saving any animation frames.
s.collection.children.unlink(car)
s.collection.children.unlink(bins)
# A swept open-throat enclosure. The side walls and crowned top form one surface.
# Cross sections are sampled outside the vehicle and longitudinal cassette envelope.
def section(x,width,shoulder,rise,bottom=.11):
    pts=[(x,-width,bottom),(x,-width,shoulder)]
    rad=.39
    for j in range(1,17):
        a=math.pi*j/32
        pts.append((x,-width+rad*(1-math.cos(a)),shoulder+rise*math.sin(a)))
    for j in range(1,19):
        t=j/18;pts.append((x,(-width+rad)*(1-2*t),shoulder+rise+.037*math.sin(math.pi*t)**2))
    for j in range(1,17):
        a=math.pi*(16-j)/32
        pts.append((x,width-rad*(1-math.cos(a)),shoulder+rise*math.sin(a)))
    pts.append((x,width,bottom))
    return pts
def skin(name,profiles,material,thick,edge):
    rows=[section(*sec) for sec in profiles];verts=[v for row in rows for v in row];n=len(rows[0])
    faces=[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(len(rows)-1) for j in range(n-1)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);body.objects.link(o);mesh.materials.append(material)
    for poly in mesh.polygons:poly.use_smooth=True
    mod=o.modifiers.new('内包边','SOLIDIFY');mod.thickness=thick;mod.offset=0
    mod=o.modifiers.new('折边倒圆','BEVEL');mod.width=edge;mod.segments=3
    return o
skin('回收站 / 导入口软包', [(-1.83,1.53,1.06,.56,.16),(-1.78,1.56,1.09,.57,.12),(-1.69,1.59,1.13,.59,.10),(-1.60,1.61,1.18,.60,.10)],gasket,.042,.01)
skin('导入口 / 铜橙识别环',[(-1.725,1.59,1.125,.59),(-1.695,1.60,1.14,.59)],bronze,.045,.006)
skin('设备外罩 / 连续曲面',[(-1.67,1.61,1.15,.59),(-1.55,1.635,1.20,.61),(-1.31,1.665,1.29,.62),(-.91,1.69,1.36,.62),(-.35,1.705,1.39,.62),(.37,1.705,1.39,.61),(.74,1.705,1.38,.60)],iv,.064,.014)
skin('回收单元 / 石墨灰护罩',[(.748,1.704,1.38,.60),(1.55,1.705,1.35,.55),(2.10,1.69,1.32,.53),(2.27,1.67,1.30,.51)],graph,.064,.014)
skin('后盖 / 防水接缝',[(2.23,1.68,1.305,.515),(2.265,1.675,1.30,.512)],gasket,.075,.008)
# Two rear panels give the operator level access to the indexed collection seats.
for sign in (-1,1):
    block('后端集叶仓维护盖',(2.232,sign*.79,.835),(.08,1.568,1.49),graph,r=.033)
    block('盖板 / 拉手基座',(2.282,sign*1.22,1.11),(.055,.23,.095),gasket,r=.022)
    block('盖板 / 折叠手柄',(2.315,sign*1.22,1.11),(.035,.18,.042),bronze,r=.015)
    block('地面 / 轮胎导向条',(-.31,sign*1.245,.043),(2.78,.072,.086),gasket,r=.03)
    block('站体 / 悬浮底座',(.27,sign*1.57,.098),(3.83,.22,.17),graph,r=.056)
    block('入口 / 安全光幕柱',(-1.71,sign*1.48,.83),(.068,.066,1.42),graph,r=.026)
    for k in range(15):
        block('光幕 / 光学窗口',(-1.71,sign*1.444,.18+.091*k),(.026,.012,.033),tint,r=.005)
    block('入口侧 / 工位状态条',(-.72,sign*1.729,.88),(.66,.015,.035),gasket,r=.005)
    block('入口侧 / 状态灯',(-.83,sign*1.739,.88),(.37,.009,.014),indicator,r=.003)
block('工作区 / 照明',(-.65,0,1.81),(.14,1.00,.03),indicator,r=.013)
# Rounded cap closes the upper rear crown above its service panels.
xs=2.255
profile=section(xs,1.66,1.295,.505,.14)
verts=[(xs,-1.63,1.53)]+[(a,b,c) for a,b,c in profile if c>=1.53]+[(xs,1.63,1.53)]
mesh=bpy.data.meshes.new('检修端顶部封板');mesh.from_pydata(verts,[],[tuple(range(len(verts)))]);mesh.update()
cap=bpy.data.objects.new('检修端顶部封板',mesh);body.objects.link(cap);mesh.materials.append(iv)
# Floor flush with the vehicle tyres. Rail structure stays behind the vehicle charge interface.
block('底板',(.27,0,-.018),(4.05,3.39,.036),graph,r=.013)
block('站外铺面',(0,0,-.070),(180,180,.09),floor_mat,rig,r=0)
for y in (-1.24,1.24):
    block('地面引导漆',(-2.99,y,-.023),(2.51,.030,.002),bronze,rig,r=0)
# Sliding table at x=1.64: the two cassette seats move together by one bay pitch.
for x in (1.27,1.98):
    block('横向承重梁',(x,0,.095),(.13,3.15,.18),graph,mechanism)
    rod('横移导轨',(x,-1.54,.204),(x,1.54,.204),.021,al)
block('横移丝杠驱动',(1.45,1.32,.15),(.23,.29,.20),graph,mechanism)
rod('横向丝杠',(1.46,-1.51,.22),(1.46,1.41,.22),.014,al)
for j,lane in enumerate((0,1.05)):
    for y in (lane-.28,lane+.28):
        block('工位箱轨',(1.65,y,.276),(1.0,.065,.048),al,mechanism,.009,shuttle)
        for x in (1.25,1.48,1.73,2.00):
            rod('托辊',(x,y-.03,.292),(x,y+.03,.292),.013,graph,mechanism,shuttle)
    for x in (1.27,1.95):
        block('工位横连梁',(x,lane,.239),(.073,.70,.052),graph,mechanism,.01,shuttle)
    block('水平抽仓执行器',(2.09,lane,.23),(.21,.19,.13),graph,mechanism,.023,shuttle)
    # Retracting telescopic drawbars follow the pull studs at +X. No hinge or tipping axis.
    for sign in (-1,1):
        hook=grab if j==0 else grab2
        block('拉钩滑座',(.99,sign*.265,.436),(.135,.105,.061),graph,mechanism,.012,hook)
        block('拉钩止挡',(.934,sign*.265,.45),(.027,.11,.032),bronze,mechanism,.009,hook)
rod('发射端立柱',(1.077,-.59,.04),(1.077,-.59,.757),.037,al)
block('站端充电盒',(1.038,-.59,.757),(.066,.275,.28),graph,mechanism,.024)
block('站端非金属线圈窗口',(1.0045,-.59,.757),(.004,.247,.251),gasket,mechanism,.002)
key(vehicle,[(1,(-3.12,0,0)),(36,(0,0,0)),(206,(0,0,0)),(232,(-3.12,0,0))])
key(full,[(1,(-3.12,0,0)),(36,(0,0,0)),(61,(0,0,0)),(90,(1.05,0,0)),(96,(1.05,0,0)),(124,(1.05,-1.05,0))])
key(spare,[(1,(1.05,1.05,0)),(96,(1.05,1.05,0)),(124,(1.05,0,0)),(130,(1.05,0,0)),(159,(0,0,0)),(206,(0,0,0)),(232,(-3.12,0,0))])
key(shuttle,[(1,(0,0,0)),(96,(0,0,0)),(124,(0,-1.05,0))])
key(grab,[(1,(1.05,0,0)),(55,(1.05,0,0)),(61,(0,0,0)),(90,(1.05,0,0)),(96,(1.05,0,0)),(124,(1.05,-1.05,0))])
key(grab2,[(1,(1.05,1.05,0)),(96,(1.05,1.05,0)),(124,(1.05,0,0)),(130,(1.05,0,0)),(159,(0,0,0)),(164,(0,0,0)),(181,(1.05,0,0))])
for f,name in [(1,'入口开放'),(36,'驻车对位'),(56,'入口光幕与后盖联锁许可'),(90,'满仓抽出'),(124,'双仓换位'),(159,'空仓入车'),(184,'充电许可工位'),(206,'断能 / 离站许可'),(232,'离站')]:
    s.timeline_markers.new(name,frame=f)
# Equipment marking on the operator-facing flank, inset below the crown.
from mathutils import Matrix
def flank_type(text,loc,size,m):
    f=bpy.data.curves.new('印字','FONT');f.body=text;f.size=size;f.extrude=.0003
    o=bpy.data.objects.new('取仓侧 / 铭文',f);body.objects.link(o);o.location=loc
    o.rotation_euler=(math.pi/2,0,0);f.materials.append(m)
flank_type('YEXUN',(-.97,-1.747,1.11),.177,graph)
flank_type('LEAF RECOVERY',(-.96,-1.746,.997),.062,graph)
# The far lateral service index is externally legible at the rear of the body.
flank_type('CASSETTE',(1.01,-1.743,.67),.122,iv)
flank_type('ORGANIC   /   02',(1.016,-1.744,.55),.054,iv)
def mark_line(name,points,r=.015):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=3
    sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
    for pt,(x,z) in zip(sp.points,points):pt.co=(x,-1.743,z,1)
    ob=bpy.data.objects.new(name,cu);body.objects.link(ob);cu.materials.append(bronze)
mark_line('回收识别 / 仓体',[(1.05,1.04),(1.095,.86),(1.41,.86),(1.455,1.04)])
mark_line('回收识别 / 入仓箭头',[(1.25,1.25),(1.25,1.0)])
mark_line('回收识别 / 箭头',[(1.165,1.08),(1.25,.99),(1.335,1.08)])
# Detached full bins can be collected horizontally through the negative-Y rear panel.
doorparts=[o for o in body.objects if (o.name.startswith('后端集叶仓维护盖') or o.name.startswith('盖板 / ')) and o.location.y<0]
hinge=empty('满仓取仓盖 / 联锁维护位',body);hinge.location=(2.282,-1.574,.09)
bpy.context.view_layer.update()
for o in doorparts:
    w=o.matrix_world.copy();o.parent=hinge;o.matrix_world=w
for frame,angle in [(1,0),(232,0),(255,-105),(270,-105)]:
    hinge.rotation_euler.z=math.radians(angle);hinge.keyframe_insert(data_path='rotation_euler',frame=frame)
s.frame_end=270;s.timeline_markers.new('隔离驱动后 / 满仓取仓位',frame=255)
# Authored wet-leaf load, unique to the full cassette and parented to its moving frame.
import random
rng=random.Random(42);verts=[];faces=[];colours=[]
tints=[mat('落叶 / 湿叶 '+str(i),rgb,0,.46) for i,rgb in enumerate([(.29,.085,.019),(.46,.204,.039),(.22,.10,.028),(.38,.125,.029),(.20,.15,.039)])]
for layer in range(5):
    for row in range(6):
        for column in range(6):
            x=.338+row*.098+rng.uniform(-.016,.016);y=-.299+column*.12+rng.uniform(-.016,.016)
            z=.670+layer*.018+rng.uniform(-.009,.009);angle=rng.random()*math.tau;co,si=math.cos(angle),math.sin(angle)
            length=rng.uniform(.049,.074);width=rng.uniform(.019,.036);start=len(verts);shade=rng.randrange(len(tints))
            for u,v,h in [(-1,0,.005),(-.3,.84,0),(.29,1,.004),(1,0,.012),(.36,-.88,.002),(-.35,-1,0),(.05,0,.014)]:
                verts.append((x+length*u*co-width*v*si,y+length*u*si+width*v*co,z+h))
            for j in range(6):
                faces.append((start+6,start+(j+1)%6,start+j));colours.append(shade)
leaves=bpy.data.meshes.new('湿叶 / 载荷示意');leaves.from_pydata(verts,[],faces);leaves.update()
for m in tints:leaves.materials.append(m)
for poly,i in zip(leaves.polygons,colours):poly.material_index=i
o=bpy.data.objects.new('满仓湿叶 / 展示层',leaves);bins.objects.link(o);o.parent=full
# Local architectural studio light, vehicle and station shot in a single coordinate frame.
s.world=bpy.data.worlds.new('Diffuse sky');s.world.use_nodes=True
bg=s.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.58,.65,.67,1);bg.inputs[1].default_value=.53
for p,energy,length,colour in [((-4,-4,7),1700,5,(1,.89,.76)),((3,1,6),1350,4,(.78,.89,1)),((-4,3,3),480,3,(1,.93,.81))]:
    l=bpy.data.lights.new('Architecture softbox','AREA');l.energy=energy;l.shape='DISK';l.size=length;l.color=colour
    o=bpy.data.objects.new('Studio light',l);rig.objects.link(o);o.location=p;o.rotation_euler=(-Vector(p)).to_track_quat('-Z','Y').to_euler()
l=bpy.data.lights.new('Internal work light','AREA');l.energy=160;l.size=1.8
o=bpy.data.objects.new('Ceiling work light',l);rig.objects.link(o);o.location=(.1,0,1.80)
cam=bpy.data.objects.new('站点摄影',bpy.data.cameras.new('岸站镜头'));rig.objects.link(cam);s.camera=cam
def pose(loc,look,lens):
    cam.location=loc;cam.rotation_euler=(Vector(look)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
pose((-8.85,-8.0,4.10),(-.52,0,.78),60)
s.render.engine='CYCLES';s.cycles.samples=22;s.cycles.use_denoising=False;s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=94;s.view_settings.view_transform='AgX'
s.collection.children.link(car)
s.collection.children.link(bins)
s.render.resolution_x,s.render.resolution_y=1560,975;s.frame_set(15)
s.render.filepath='//封闭换仓站.jpg'
bpy.context.window.scene=s
bpy.data.scenes.remove(origin)
bpy.context.preferences.filepaths.save_version=0
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'叶巡_水平换仓回收站.blend'),compress=True,relative_remap=True)
bpy.ops.render.render(write_still=True,scene=s.name)
# Rear maintenance interface after departure and isolation of the table drive.
s.frame_set(255);pose((7.60,.86,2.42),(1.51,-.32,.83),49)
s.render.resolution_x,s.render.resolution_y=1000,690
s.render.filepath=str(root/'满仓取仓口.jpg');bpy.ops.render.render(write_still=True,scene=s.name)
# Explanatory cutaway of the otherwise closed station.
body.hide_render=True;door.hide_render=True
pose((4.3,-4.5,5.4),(1.03,-.01,.35),58)
s.render.resolution_x,s.render.resolution_y=950,610
for fr,name in [(90,'满仓抽出'),(124,'双仓横移'),(159,'空仓入车')]:
    s.frame_set(fr);s.render.filepath=str(root/(name+'.jpg'));bpy.ops.render.render(write_still=True,scene=s.name)
