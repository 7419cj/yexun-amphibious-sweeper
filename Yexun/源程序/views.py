"""Choose a camera and a reversible assembly configuration. Run from Blender's Text Editor."""
import bpy,json
from mathutils import Vector
view=globals().get('selected_view','hero')
s=bpy.context.scene
shots=json.loads(s['RevM_cameras'])
cam,fr=shots[view]
for o in s.objects:
    if o.get('M_displaced',False):
        o.location=o['M_rest_location']
        o['M_displaced']=False
s.frame_set(fr)
s.camera=bpy.data.objects[cam]
frameparts=('rail_','crossmember_','lower_rear_rail','rear_rail_drop','rear_wheel','float_crossarm','welded_upright','side_tie','gusset','tray_','pack_tray','battery_48V','wheel_mount','L.Wheel.','M.Wheel.')
for o in s.objects:
    if o.type not in ('MESH','CURVE','FONT') or 'M_enabled' not in o:continue
    n=o.name;mod=o.get('module','');dock=n.startswith('Dock.') or mod=='dock'
    frame=n.startswith(frameparts) or mod in ('wheel','frame')
    show=not dock
    if view=='dock':show=dock
    if view in ('lock','withdraw','tip'):
        show=True
        if n.startswith('Dock.M.') and ('-1' in n or 'rear_' in n):show=False
    if view=='frame':show=frame
    if view=='wheel':show=n.startswith('L.Wheel.FL.') or (mod=='wheel' and '_-282_-1' in n) or (n.startswith('M.Wheel.') and '(-282, -1' in n)
    if view=='pdu':show=(mod=='pdu' or n.startswith(('M.PDU.','power_'))) and not n.startswith(('power_cover','power_seal','power_shelf','power_feed','M.PDU.aux_lid'))
    if view=='exploded':
        top=n.startswith(('L.Top.','L.Scan.','nav_','oak_','camera_foot','roof_screw','gnss_','cam_barrel','cam_window'))
        skin=n in ('M.Skin.nose','M.Skin.service','M.Skin.aft')
        tank=n.startswith('internal_tank_')
        binpart=n.startswith(('bin','washthrough_floor','gill_screen','weir_','inlet_float_weir','dual_bay_partition','screen_baffle','screen_rest','return_screen'))
        show=(skin or tank or frame or top or binpart or n.startswith(('incline_belt','conveyor_cheek','pickup_drum','roller_strip','power_housing','guarded_water_thruster')))
        delta=None
        if skin:delta=({'M.Skin.nose':(-.55,.45,1.04),'M.Skin.service':(0,.57,1.16),'M.Skin.aft':(.55,.47,1.08)})[n]
        elif top:delta=(.04,.54,1.45)
        elif tank:delta=(.35 if n.endswith('-1') else 0,-.87 if n.endswith('-1') else .57,.06)
        elif binpart:delta=(1.04,0,.33)
        if delta:
            wm=o.matrix_world.copy();wm.translation+=Vector(delta);o.matrix_world=wm;o['M_displaced']=True
    if n.startswith('M.FOV.'):show=view=='fov'
    show=bool(show and o['M_enabled'])
    o.hide_render=not show;o.hide_set(not show)
bpy.context.view_layer.update()
