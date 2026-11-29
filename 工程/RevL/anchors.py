from pathlib import Path
import bpy, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
P=Path(__file__).resolve().parent;s=bpy.context.scene
txt=bpy.data.texts['结构视图.py'].as_string()
out={}
for cam,parts in {'axleframe':['float_crossarm_1_550','rail_0','battery_48V','L.Wheel.FR.hub'],'dockhero':['Dock.charger_and_station_controls','Dock.L.pad_polymer_face','Dock.L.formed_hopper_wall-1']}.items():
 exec(txt.replace("view='docked'","view="+repr(cam)),{})
 bpy.context.view_layer.update();out[cam]={}
 for n in parts:
  ob=bpy.data.objects[n]
  points=[ob.matrix_world@Vector(v) for v in ob.bound_box]
  p=sum(points,Vector((0,0,0)))/8
  xy=world_to_camera_view(s,s.camera,p)
  out[cam][n]=[round(xy.x*s.render.resolution_x,2),round((1-xy.y)*s.render.resolution_y,2)]
exec(txt.replace("view='docked'","view='front3q'"),{})
pp=[o.matrix_world@Vector(c) for o in s.objects if o.type in ('MESH','CURVE','FONT') and not o.hide_render for c in o.bound_box]
out['bounds_mm']=[[round(min(v[i] for v in pp)*1000,1),round(max(v[i] for v in pp)*1000,1)] for i in range(3)]
(P/'annotations.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
