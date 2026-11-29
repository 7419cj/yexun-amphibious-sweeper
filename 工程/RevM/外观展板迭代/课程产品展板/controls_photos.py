"""Photograph the safety board and station transmitter directly from the M.2 master."""
from pathlib import Path
import bpy
import tempfile
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parent
master=bpy.context.scene
shots=[
    ('安全控制板', ('M.PDU.aux_logic_board','M.PDU.pcb_standoff','M.PDU.safety_MCU','M.PDU.external_watchdog','M.PDU.isolated_CAN','M.PDU.IO_plug'),(-.6,-1.1,1.5)),
    ('岸站发射线圈', ('Dock.L.flat_winding','Dock.L.ferrite_','Dock.L.pad_winding_lead','Dock.L.pad_retainer'),(-1.8,-.6,.65)),
]
def finish_material(name, colour, metallic, roughness):
    material=bpy.data.materials.new(name)
    material.use_nodes=True
    shader=material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*colour,1)
    shader.inputs['Metallic'].default_value=metallic
    shader.inputs['Roughness'].default_value=roughness
    return material

def pcb_finish(scene, objects):
    """Mounting and silkscreen study. Component packages remain layout envelopes."""
    import math
    board=objects['M.PDU.aux_logic_board']
    board.data=board.data.copy()
    mask=finish_material('FR4 / forest solder mask',(.024,.12,.074),.19,.39)
    brass=finish_material('Mount / plated annulus',(.42,.26,.09),.81,.31)
    steel=finish_material('Mount / turned stainless',(.43,.46,.46),.87,.25)
    ivory=finish_material('Legend / screen print',(.79,.78,.67),.0,.63)
    dark=finish_material('Mount / socket shadow',(.035,.038,.040),.48,.4)
    board.data.materials.clear();board.data.materials.append(mask)
    def cylinder(name,xy,z,r,h,mat,vertices=48):
        bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=h,location=(*xy,z))
        ob=bpy.context.object;ob.name=name;ob.data.materials.append(mat)
        return ob
    z=max((board.matrix_world@Vector(p)).z for p in board.bound_box)
    stands=[o for n,o in objects.items() if n.startswith('M.PDU.pcb_standoff')]
    for i,standoff in enumerate(stands,1):
        center=sum((standoff.matrix_world@Vector(p) for p in standoff.bound_box),Vector())/8
        xy=(center.x,center.y)
        hole=cylinder(f'Bore tool {i}',xy,z,.00125,.009,dark)
        cut=board.modifiers.new(f'Mounting through-hole {i}','BOOLEAN')
        cut.operation='DIFFERENCE';cut.object=hole;hole.hide_render=True;hole.hide_set(True)
        cylinder(f'Plated mounting land {i}',xy,z+.00008,.00265,.00014,brass)
        # Revolved screw head with a recessed hexagonal socket.
        circles=[(.00185,.00012,False),(.00204,.00038,False),(.00184,.00106,False),
                 (.00152,.00119,False),(.00094,.00119,True),(.00094,.00060,True)]
        vs=[];fs=[];N=48
        for rad,height,hexagon in circles:
            for j in range(N):
                a=math.tau*j/N
                r=rad*math.cos(math.pi/6)/math.cos((a+math.pi/6)%(math.pi/3)-math.pi/6) if hexagon else rad
                vs.append((center.x+r*math.cos(a),center.y+r*math.sin(a),z+height))
        for ring in range(len(circles)-1):
            for j in range(N):
                a=ring*N+j;b=ring*N+(j+1)%N;fs.append((a,b,b+N,a+N))
        fs.append(tuple(range((len(circles)-1)*N,len(circles)*N)))
        mesh=bpy.data.meshes.new('Fastener');mesh.from_pydata(vs,[],fs);mesh.update()
        head=bpy.data.objects.new(f'Captive screw {i}',mesh);scene.collection.objects.link(head)
        mesh.materials.append(steel);mesh.materials.append(dark);mesh.polygons[-1].material_index=1
    # Illustrative connector recesses, confined to the existing I/O envelopes.
    # Contact count and pinout require the production connector selection.
    for name,plug in objects.items():
        if not name.startswith('M.PDU.IO_plug'):
            continue
        corners=[plug.matrix_world@Vector(k) for k in plug.bound_box]
        lo=Vector([min(v[k] for v in corners) for k in range(3)])
        hi=Vector([max(v[k] for v in corners) for k in range(3)])
        mid=(hi+lo)/2;span=hi-lo
        bpy.ops.mesh.primitive_cube_add(size=1,location=(mid.x,mid.y,hi.z-span.z*.18))
        pocket=bpy.context.object;pocket.name='I/O socket tool'
        pocket.dimensions=(span.x*.64,span.y*.68,span.z*.78)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        cavity=plug.modifiers.new('Insulator pocket','BOOLEAN')
        cavity.operation='DIFFERENCE';cavity.object=pocket
        pocket.hide_render=True;pocket.hide_set(True)
        lip=plug.modifiers.new('Moulded edge radius','BEVEL')
        lip.width=.00013;lip.segments=3;lip.limit_method='ANGLE'
        for offset in (-.15,.15):
            cylinder('Contact / illustrative', (mid.x+span.x*offset,mid.y),hi.z-span.z*.38,.00036,span.z*.32,brass,24)
    origin=sum((board.matrix_world@Vector(p) for p in board.bound_box),Vector())/8
    for legend,dx,dy,height in [('SAFETY I/O',-.012,.010,.00165),('CAN',-.018,.001,.00120),
                                ('MCU',-.007,.004,.00120),('WDT',.007,.003,.00120)]:
        curve=bpy.data.curves.new(legend,'FONT');curve.body=legend;curve.size=height
        ob=bpy.data.objects.new('Silk / '+legend,curve);scene.collection.objects.link(ob)
        ob.location=(origin.x+dx,origin.y+dy,z+.00010);curve.materials.append(ivory)

scenes=[]
for name,prefixes,angle in shots:
    scene=bpy.data.scenes.new(name)
    bpy.context.window.scene=scene
    scene.unit_settings.system="METRIC"
    scenes.append(scene)
    objects={}
    bounds=[]
    for src in master.objects:
        if src.name.startswith(prefixes):
            obj=src.copy()
            objects[src.name]=obj
            transform=src.matrix_world.copy()
            obj.parent=None
            scene.collection.objects.link(obj)
            obj.matrix_world=transform
            obj.hide_render=False
            bounds.extend(transform@Vector(v) for v in src.bound_box)
    if name=='安全控制板':pcb_finish(scene,objects)
    if not bounds:raise RuntimeError(name)
    center=Vector([(max(p[i] for p in bounds)+min(p[i] for p in bounds))/2 for i in range(3)])
    scale=max(max(p[i] for p in bounds)-min(p[i] for p in bounds) for i in range(3))
    scene.world=bpy.data.worlds.new(name+' environment')
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.68,.73,.70,1)
    bg.inputs[1].default_value=.46
    for side,power in [((-.7,-1.2,2),70),((1.0,.8,1.1),40)]:
        light=bpy.data.lights.new(name+' box','AREA');light.energy=power*scale*scale;light.size=1.2*scale;light.shape='RECTANGLE';light.size_y=.42*scale
        obj=bpy.data.objects.new(name+' light',light);scene.collection.objects.link(obj)
        obj.location=center+Vector(side)*scale
        obj.rotation_euler=(center-obj.location).to_track_quat('-Z','Y').to_euler()
    camera=bpy.data.objects.new(name+' view',bpy.data.cameras.new(name))
    scene.collection.objects.link(camera);scene.camera=camera
    camera.data.lens=72;camera.data.clip_start=.001
    direction=Vector(angle).normalized()
    camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=1060;scene.render.resolution_y=560;scene.render.resolution_percentage=100
    for i in range(60):
        camera.location=center+direction*scale*(1.6+i*.1)
        scene.view_layers[0].update()
        xy=[world_to_camera_view(scene,camera,p) for p in bounds]
        if all(.03<q.x<.97 and .03<q.y<.97 for q in xy):break
    else:raise RuntimeError('Camera framing '+name)
    scene.render.engine='CYCLES';scene.cycles.samples=48;scene.cycles.use_denoising=False
    scene.render.film_transparent=True
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.render.filepath=str(root/(name+'.png'))
    bpy.ops.render.render(write_still=True,scene=scene.name)

# A library of scenes alone opens without a workspace. Put the two scenes
# into a fresh Blender file and select the board camera for ordinary F12 use.
with tempfile.TemporaryDirectory() as scratch:
    library_path=Path(scratch)/'scenes.blend'
    bpy.data.libraries.write(str(library_path),set(scenes),compress=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    empty_scene=bpy.context.scene
    with bpy.data.libraries.load(str(library_path),link=False) as (src,dst):
        dst.scenes=src.scenes
    bpy.context.window.scene=bpy.data.scenes['安全控制板']
    bpy.data.scenes.remove(empty_scene)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
    for scene in bpy.data.scenes:
        scene.render.filepath='//'+scene.name+'.png'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'控制板与充电线圈.blend'),compress=True)
