"""Photograph the safety board and station transmitter directly from the M.2 master."""
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parent
master=bpy.context.scene
shots=[
    ('安全控制板', ('M.PDU.aux_logic_board','M.PDU.pcb_standoff','M.PDU.safety_MCU','M.PDU.external_watchdog','M.PDU.isolated_CAN','M.PDU.IO_plug'),(-.6,-1.1,1.5)),
    ('岸站发射线圈', ('Dock.L.flat_winding','Dock.L.ferrite_','Dock.L.pad_winding_lead','Dock.L.pad_retainer'),(-1.8,-.6,.65)),
]
for name,prefixes,angle in shots:
    scene=bpy.data.scenes.new(name)
    bounds=[]
    for src in master.objects:
        if src.name.startswith(prefixes):
            obj=src.copy()
            transform=src.matrix_world.copy()
            obj.parent=None
            scene.collection.objects.link(obj)
            obj.matrix_world=transform
            obj.hide_render=False
            bounds.extend(transform@Vector(v) for v in src.bound_box)
    if not bounds:raise RuntimeError(name)
    center=Vector([(max(p[i] for p in bounds)+min(p[i] for p in bounds))/2 for i in range(3)])
    scale=max(max(p[i] for p in bounds)-min(p[i] for p in bounds) for i in range(3))
    scene.world=bpy.data.worlds.new(name+' environment')
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.68,.73,.70,1)
    bg.inputs[1].default_value=.8
    for side,power in [((-.7,-1.2,2),70),((1.0,.8,1.1),40)]:
        light=bpy.data.lights.new(name+' box','AREA');light.energy=power*scale*scale;light.size=1.3*scale
        obj=bpy.data.objects.new(name+' light',light);scene.collection.objects.link(obj)
        obj.location=center+Vector(side)*scale
        obj.rotation_euler=(center-obj.location).to_track_quat('-Z','Y').to_euler()
    camera=bpy.data.objects.new(name+' view',bpy.data.cameras.new(name))
    scene.collection.objects.link(camera);scene.camera=camera
    camera.data.lens=72;camera.data.clip_start=.001
    direction=Vector(angle).normalized()
    camera.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=820;scene.render.resolution_y=418;scene.render.resolution_percentage=100
    for i in range(60):
        camera.location=center+direction*scale*(1.6+i*.1)
        scene.view_layers[0].update()
        xy=[world_to_camera_view(scene,camera,p) for p in bounds]
        if all(.03<q.x<.97 and .03<q.y<.97 for q in xy):break
    else:raise RuntimeError('Camera framing '+name)
    scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=False
    scene.render.film_transparent=True
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.render.filepath=str(root/(name+'.png'))
    bpy.ops.render.render(write_still=True,scene=scene.name)
