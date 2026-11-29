"""Cycles studio photographs of RevM's fitted assemblies, with projected visible-surface callouts.

Open the current vehicle .blend. Pass --preview and optionally --output /tmp/photos or a
subset of overview, brush, side, intake, belt, gearbox after --. The production assembly is never saved here.
"""
import argparse
import json
import math
import os
import tempfile
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view


ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('shots', nargs='*')
parser.add_argument('--preview', action='store_true')
parser.add_argument('--output', type=Path, default=ROOT)
options = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
options.output.mkdir(parents=True, exist_ok=True)
names = {'overview':'硬地清扫传动总成', 'brush':'滚刷轴系剖视', 'side':'侧刷驱动与快换', 'intake':'吸头快拆接口', 'belt':'输送尾鼓与张紧座', 'gearbox':'滚刷行星减速级'}
shots = options.shots or list(names)
if any(s not in names for s in shots):
    raise ValueError(f'Unknown shot selection: {shots}')

assembly = bpy.context.scene
sources = [o for o in assembly.objects if o.type in ('MESH','CURVE') and not o.hide_render]
original = {o.name: o for o in sources}
camera_model = bpy.data.cameras.new('77 mm / 产品棚拍')
camera_model.lens = 77
camera_model.clip_start = .006
camera_model.clip_end = 100
studio = bpy.data.scenes.new('硬地清扫机构摄影')
studio.collection.objects.link(camera := bpy.data.objects.new('相机 / 可见表面标注',camera_model))
studio.camera = camera
studio.render.engine = 'CYCLES'
studio.cycles.device = 'CPU'
if sys.platform == 'darwin':
    devices = bpy.context.preferences.addons['cycles'].preferences
    try:
        devices.compute_device_type = 'METAL'
        devices.refresh_devices()
        for dev in devices.devices:
            dev.use = dev.type == 'METAL'
        if any(dev.use for dev in devices.devices):
            studio.cycles.device = 'GPU'
    except TypeError:
        pass
studio.cycles.samples = 5 if options.preview else 32
studio.cycles.max_bounces = 5
studio.cycles.use_denoising = False
studio.render.resolution_x = 1400
studio.render.resolution_y = 920
studio.render.resolution_percentage = 42 if options.preview else 100
studio.render.image_settings.file_format = 'JPEG'
studio.render.image_settings.quality = 96
studio.view_settings.view_transform = 'AgX'
studio.view_settings.look = 'AgX - Medium High Contrast'
studio.view_settings.exposure = -.20
studio.world = bpy.data.worlds.new('中性棚光')
studio.world.use_nodes = True
background = studio.world.node_tree.nodes['Background']
background.inputs['Color'].default_value = (.72,.79,.79,1)
background.inputs['Strength'].default_value = .39

floor_material = bpy.data.materials.new('展件摄影 / 哑光中性灰绿背景')
floor_material.use_nodes = True
shader = floor_material.node_tree.nodes['Principled BSDF']
shader.inputs['Base Color'].default_value = (.086,.101,.100,1)
shader.inputs['Roughness'].default_value = .80

def choose(shot, o):
    n = o.name
    if shot == 'overview':
        if n.startswith('Side.Deck'):
            return False
        return o.get('paved_group') in ('主滚刷','侧刷','斜输送带') or n.startswith(('PVBrush.','Side.L.','Side.R.','Paved.Belt.','roller_strip_','pickup_drum','incline_belt','belt_flight_','G10_Throat','side_tuft_','roller_gearmotor','roller_encoder')) or n in ('rail_0','rail_1')
    if shot == 'brush':
        return bool(o.get('brush_role')) or n.startswith(('PVBrush.','pickup_drum','roller_strip_'))
    if shot == 'gearbox':
        return o.get('brush_role') in ('ring_gear','sun','planet','planet_pin','carrier','motor_shell','gearbox','motor_mount')
    if shot == 'side':
        return n.startswith(('Side.L.','side_tuft_1_'))
    if shot == 'belt':
        return n.startswith(('Paved.Belt.','incline_belt','belt_flight_'))
    return n.startswith('Intake.') or any(c.name.startswith('02 土面适配件') for c in o.users_collection)

def display_meshes(shot):
    bpy.context.window.scene = assembly
    view = bpy.context.evaluated_depsgraph_get()
    displays = {}
    for src in sources:
        if not choose(shot, src):
            continue
        obj = src.evaluated_get(view)
        mesh = bpy.data.meshes.new_from_object(obj, preserve_all_data_layers=True, depsgraph=view)
        if not mesh.vertices:
            bpy.data.meshes.remove(mesh)
            continue
        ob = bpy.data.objects.new('展件 / '+src.name,mesh)
        studio.collection.objects.link(ob)
        ob.matrix_world = obj.matrix_world.copy()
        displays[src.name] = ob
    bpy.context.window.scene = studio
    return displays

def light(name, target, position, power, w, h, color):
    data = bpy.data.lights.new(name,'AREA')
    data.shape = 'RECTANGLE'
    data.energy,data.size,data.size_y,data.color = power,w,h,color
    o = bpy.data.objects.new(name,data)
    studio.collection.objects.link(o)
    o.visible_camera=False
    o.location = position
    o.rotation_euler = (target-o.location).to_track_quat('-Z','Y').to_euler()
    return o

def studio_lighting(target, viewdir, width):
    up = camera.rotation_euler.to_quaternion() @ Vector((0,1,0))
    right = camera.rotation_euler.to_quaternion() @ Vector((1,0,0))
    # Keep the apparent size and illuminance of the softboxes consistent across scales.
    return [light(n,target,target+width*(right*x+up*y+viewdir*z),
                  power*width**2,w*width,h*width,color)
            for n,x,y,z,power,w,h,color in [
                ('大柔光箱',-.6,1.10,1.05,40,1.9,1.0,(1.0,.94,.83)),
                ('窄条轮廓光',.72,.58,-.70,57,.32,1.65,(.77,.88,1.0)),
                ('反光板',.77,-.13,.87,12,1.6,.86,(.86,.94,1.0)),
                ('顶部亮线',-.40,.75,-.82,40,1.15,.18,(1.0,.90,.76))]]

def card(target, normal, extent):
    mesh = bpy.data.meshes.new('摄影背景平面')
    e = extent
    mesh.from_pydata([(-e,-e,0),(e,-e,0),(e,e,0),(-e,e,0)], [], [(0,1,2,3)])
    mesh.materials.append(floor_material)
    obj = bpy.data.objects.new('中性摄影台',mesh)
    studio.collection.objects.link(obj)
    obj.location = target
    obj.rotation_euler = normal.to_track_quat('Z','Y').to_euler()
    return obj

def section_block(near, far):
    # A quarter section through existing concentric parts. This operation runs only on
    # evaluated photography copies. Shafts, rolling elements and fasteners remain intact.
    x,y,z = near
    X,Y,Z = far
    mesh = bpy.data.meshes.new('局部剖切刀体')
    mesh.from_pydata([(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],[],
                     [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    op = bpy.data.objects.new('摄影剖切体',mesh)
    studio.collection.objects.link(op)
    op.hide_render = True
    return op

def apply_section(displays,lower,upper,cut):
    cutter=section_block(lower,upper)
    for name,ob in displays.items():
        if cut(name):
            mod=ob.modifiers.new('摄影剖面','BOOLEAN')
            mod.object=cutter
            mod.operation='DIFFERENCE'
            mod.solver='EXACT'
    # Invisible cutters still participate in ray_cast. Bake only disposable photography
    # meshes and discard the cutter before evaluating visibility of annotation anchors.
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    for ob in displays.values():
        if ob.modifiers:
            baked=bpy.data.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
            ob.modifiers.clear()
            ob.data=baked
    bpy.data.objects.remove(cutter,do_unlink=True)

def orientation(target, direction, distance):
    target = Vector(target)
    direction = Vector(direction).normalized()
    camera.location = target+direction*distance
    camera.rotation_euler = (-direction).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    return direction

def corners(ob):
    return [ob.matrix_world @ Vector(v) for v in ob.bound_box]

def surface_anchor(displays, selectors, depsgraph):
    # Select a visible triangle on the named part, with a short ray tolerance. The anchor
    # is rejected if a neighbouring object masks the sample or if it falls beyond the frame.
    for select in selectors:
        candidates = [ob for name,ob in displays.items() if select(name)]
        visible = []
        # Round shafts often have long quadrilateral faces. Their face centres may all
        # lie under a nut even when the end of the shank is visible. Try interior points
        # near the face corners only when the quick centroid pass finds no visible part.
        for near_corners in (False, True):
            for ob in candidates:
                current = ob.evaluated_get(depsgraph)
                mesh = current.to_mesh()
                try:
                    n = len(mesh.polygons)
                    for ix in range(0,n,max(1,n//140)):
                        face=mesh.polygons[ix]
                        samples = [face.center]
                        if near_corners:
                            samples = [face.center.lerp(mesh.vertices[j].co,.68) for j in face.vertices[:4]]
                        for sample in samples:
                            point = current.matrix_world @ sample
                            p = world_to_camera_view(studio,camera,point)
                            if not (.04<p.x<.96 and .05<p.y<.95 and p.z>0):
                                continue
                            v = point-camera.location
                            hit,where,_,_,first,_ = studio.ray_cast(depsgraph,camera.location,v.normalized(),distance=v.length+.0002)
                            if hit and first.original == ob and (point-where).length < .0002:
                                visible.append((p.x,1-p.y))
                finally:
                    current.to_mesh_clear()
            if visible:
                break
        if visible:
            median = sorted(p[0] for p in visible)[len(visible)//2],sorted(p[1] for p in visible)[len(visible)//2]
            p = min(visible,key=lambda uv:(uv[0]-median[0])**2+(uv[1]-median[1])**2)
            return [round(p[0],5),round(p[1],5)]
    return None

def prefix(text):
    return lambda n:n.startswith(text)
def contains(text):
    return lambda n:text in n
def role(field, *values):
    return lambda n:original[n].get(field) in values

def compose(shot, displays):
    if not displays:
        raise ValueError(f'No source parts for {shot}, rebuild the native assembly first')
    extras = []
    if shot == 'overview':
        pts = [p for ob in displays.values() for p in corners(ob)]
        target = Vector([(min(p[i] for p in pts)+max(p[i] for p in pts))/2 for i in range(3)])
        direction = Vector((-1.65,1.44,.69)).normalized()
        rotation=(-direction).to_track_quat('-Z','Y')
        right=rotation @ Vector((1,0,0))
        up=rotation @ Vector((0,1,0))
        frame=camera_model.view_frame(scene=studio)[0]
        spread_x=.91*frame.x/-frame.z
        spread_y=.88*frame.y/-frame.z
        # Solve the perspective inequalities at every bounding corner in one pass.
        offsets=[p-target for p in pts]
        tight=max(d.dot(direction)+max(abs(d.dot(right))/spread_x,abs(d.dot(up))/spread_y)
                  for d in offsets)
        distance=1.15+.045*max(0,math.ceil((tight-1.15)/.045))
        extras.append(card(Vector((target.x,target.y,min(p.z for p in pts)-.002)),Vector((0,0,1)),100))
        labels = {'主滚刷': [prefix('roller_strip_'),prefix('PVBrush.Drum'),role('brush_role','drum')],
                  '一体浅筋': [prefix('Paved.Belt.横挡板.')],
                  '输送带': [prefix('Paved.Belt.闭环输送带'),prefix('incline_belt'),prefix('Paved.Belt.横挡板'),prefix('belt_flight_')],
                  '减速器法兰': [prefix('Paved.Belt.驱动.减速器法兰')],
                  '电机机壳': [prefix('Paved.Belt.输送电机.定子壳')],
                  '张紧端轴承座':[prefix('Paved.Belt.轴承座.张紧端')],
                  '侧刷': [contains('尼龙刷束'),prefix('side_tuft_1_'),prefix('side_tuft_0_'),contains('刷盘_六方驱动孔')]}
    elif shot == 'brush':
        target = Vector((-.700,.329,.145))
        direction = Vector((-1,.44,.53)).normalized()
        distance = .57
        apply_section(displays,(-.90,.213,-.012),(-.700,.365,.37),
                      lambda n:original[n].get('brush_role') in ('housing','seal','outer_race','drum','flange','cap','retainer') or n.startswith('roller_strip_'))
        labels = {'轴承滚动体':[role('brush_role','balls')],
                  '轴承外圈':[role('brush_role','outer_race')],
                  '滚刷轴':[role('brush_role','shaft')],
                  '联轴器':[role('brush_role','coupling'),contains('联轴')],
                  '减速电机':[role('brush_role','motor_fin'),role('brush_role','motor_shell')]}
    elif shot == 'side':
        # Along its actual removal axis: shaft and motor remain fixed, the carrier, washer
        # and retaining screw are shown successively lower. This is an assembly illustration.
        for n,ob in displays.items():
            dz=0
            if n.startswith('side_tuft_1_') or '尼龙刷束' in n or '刷盘_六方驱动孔' in n: dz=-.052
            elif '止退垫圈' in n: dz=-.123
            elif '止退螺钉' in n: dz=-.150
            if dz:ob.matrix_world.translation+=Vector((0,0,dz))
        target = Vector((-.890,.447,.050))
        direction = Vector((-.72,1.16,-.28)).normalized()
        distance = 1.48
        labels = {'六方刷轴':[contains('刷轴_台阶与六方端')],
                  '止退螺钉':[contains('止退螺钉_头与内六方')],
                  '刷盘':[contains('刷盘_六方驱动孔')],
                  '驱动电机':[contains('Motor'),contains('电机')]}
    elif shot == 'gearbox':
        # Endbell removed; a transverse sectional plane through the casing and rotor shaft
        # reveals the actual sun and three planets. The carrier and mounting flange remain.
        target=Vector((-.700,.393,.138))
        direction=Vector((-.28,1.0,.30)).normalized()
        distance=.375
        apply_section(displays,(-.81,.399,-.005),(-.56,.55,.29),
                      lambda n:original[n].get('brush_role')=='motor_shell' or '转子轴' in n)
        labels={'太阳轮':[contains('太阳轮')],'行星轮':[role('brush_role','planet')],
                '内齿圈':[role('brush_role','ring_gear')],'行星销':[contains('行星销')]}
    elif shot == 'belt':
        # Only the outboard dust seal of the tail bearing is omitted in the inspection photo.
        # Keep the locating ring, inner/outer races, shaft and eccentric adjustment hardware.
        for n,ob in list(displays.items()):
            if '外侧密封圈.张紧端' in n and sum(p.y for p in corners(ob))>0:
                del displays[n]
                bpy.data.objects.remove(ob,do_unlink=True)
        blocks=[ob for n,ob in displays.items() if n.startswith('Paved.Belt.轴承座.张紧端')]
        if not blocks:raise ValueError('Missing tail bearing housings')
        centre=lambda obj:sum(corners(obj),Vector())/8
        block=max(blocks,key=lambda ob:centre(ob).y)
        target=centre(block)+Vector((.019,-.002,.012))
        direction=Vector((-.28,1.90,.55)).normalized()
        distance=.43
        labels={'尾鼓轴端':[prefix('Paved.Belt.从动轴.磨制轴颈'),prefix('Paved.Belt.从动轴.平键段')],
                '张紧端轴承座':[prefix('Paved.Belt.轴承座.张紧端')],
                '调节螺杆':[prefix('Paved.Belt.张紧.调节螺杆')],
                '防松螺母':[prefix('Paved.Belt.张紧.防松螺母')],
                '尾鼓轴承滚动体':[prefix('Paved.Belt.滚动体.张紧端')]}
    else:
        target = Vector((-.518,-.567,.125))
        direction = Vector((1,-1.13,.69)).normalized()
        distance = .55
        labels = {'摆栓手拧螺母':[contains('外防滑手拧螺母'),contains('防滑手拧螺母'),contains('压紧'),contains('锁紧'),contains('Knob'),contains('锁扣')],
                  '对接法兰':[contains('法兰'),contains('Flange')],
                  '气路快接滑套':[contains('快接滑套'),contains('快插'),contains('快接'),contains('Fitting')]}
    orientation(target,direction,distance)
    width=distance*camera_model.sensor_width/camera_model.lens
    if shot != 'overview':
        extras.append(card(target-direction*width*.85,direction,width*3))
    lamps = studio_lighting(target,direction,width)
    if shot == 'overview':
        ground=min(p.z for p in pts)
        for lamp in lamps:
            # Tall studio strips must stay above the physical floor. Intersecting a large
            # area light with the ground produces a bright rectangular seam in Cycles.
            for _ in range(4):
                q=lamp.rotation_euler.to_quaternion()
                dz=(abs((q @ Vector((1,0,0))).z)*lamp.data.size + abs((q @ Vector((0,1,0))).z)*lamp.data.size_y)/2
                clearance=lamp.location.z-dz-ground
                if clearance>=.12*width: break
                lamp.location.z+=.12*width-clearance
                lamp.rotation_euler=(target-lamp.location).to_track_quat('-Z','Y').to_euler()
    extras.extend(lamps)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    result={}
    for label,choices in labels.items():
        uv=surface_anchor(displays, choices, dg)
        if uv is not None: result[label]=uv
    required = {
        'overview': ('主滚刷', '输送带', '一体浅筋', '张紧端轴承座'),
        'brush': ('轴承滚动体', '滚刷轴', '联轴器', '减速电机'),
        'side': ('六方刷轴', '止退螺钉', '刷盘'),
        'intake': ('摆栓手拧螺母', '对接法兰', '气路快接滑套'),
        'belt': ('尾鼓轴端', '张紧端轴承座', '调节螺杆'),
        'gearbox': ('太阳轮', '行星轮', '内齿圈')
    }
    missing = set(required[shot]) - result.keys()
    if missing:
        raise ValueError(f'{shot} has no visible surface for {sorted(missing)}')
    return extras, result

def save_anchors(filename, anchors):
    # Preserve independent shots that finish concurrently on Linux and macOS.
    # An advisory lock on this existing script avoids a lock file in the project.
    import fcntl
    projection = options.output/'硬地机构摄影标注.json'
    with Path(__file__).open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        data = json.loads(projection.read_text()) if projection.is_file() else {}
        data[filename]=anchors
        with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=projection.parent,delete=False) as tmp:
            json.dump(data,tmp,ensure_ascii=False,indent=2)
            tmp.write('\n')
        os.replace(tmp.name,projection)


for shot in shots:
    disp=display_meshes(shot)
    stage,uv=compose(shot,disp)
    filename=names[shot]+'.jpg'
    studio.render.filepath=str(options.output/filename)
    print('PHOTO',shot,len(disp),uv,flush=True)
    bpy.ops.render.render(write_still=True,scene=studio.name)
    save_anchors(filename,uv)
    for o in list(disp.values())+stage:
        bpy.data.objects.remove(o,do_unlink=True)
