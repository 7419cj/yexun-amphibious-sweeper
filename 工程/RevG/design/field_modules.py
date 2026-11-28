"""Land-only prototype instrument crown and adjustable roller throat. Dimensions mm."""
from pathlib import Path
import math,json,cadquery as cq
p=Path(__file__).resolve().parent
def box(x,y,z,l,w,h):return cq.Workplane().box(l,w,h).val().translate((x,y,z))
def cy(pos,r,h,axis=(0,0,1)):return cq.Solid.makeCylinder(r,h,pos,axis)
def circ_plate(x,y,z,r,h):return cy((x,y,z),r,h)
field={};tool={}
def add(d,n,sh):
 assert sh.isValid() and sh.Volume()>.001,n
 d[n]=sh
# Roof flange mounted on the two rear screw axes of the removable nav lid.
for k in (-1,1):
 sh=box(621,k*46,1265.5,75,15,3).cut(cy((597,k*46,1260),2.25,14))
 add(field,'rear_bridge_foot_'+str(k),sh)
 add(field,'rear_bridge_post_'+str(k),box(646,k*46,1284.5,12,14,35))
ring_origin=(646,0,1323)
def octagon(rad,z,h):return cq.Workplane('XY').polygon(8,2*rad).extrude(h).val().rotate((0,0,0),(0,0,1),22.5).translate((646,0,z))
outer=octagon(78,1302,48)
inner=octagon(74,1305,49)
case=outer.cut(inner);R=78*math.cos(math.pi/8)
angles={'front':180,'front_left':135,'left':90,'rear_left':45,'rear':0,'rear_right':-45,'right':-90,'front_right':-135}
# CAD +Y is vehicle left when travelling toward -X as viewed looking down from +Z.
# +X cross +Y = +Z: vehicle right points +Y for a forward vector -X; set physical left to -Y.
angles={'front':180,'front_left':-135,'left':-90,'rear_left':-45,'rear':0,'rear_right':45,'right':90,'front_right':135}
def orient(sh,deg):return sh.rotate((0,0,0),(0,0,1),deg).translate(ring_origin)
def localbox(x,y,z,l,w,h):return box(x,y,z,l,w,h)
for n,deg in angles.items():
 cut=orient(localbox(R,0,0,14,18,13),deg);case=case.cut(cut)
 add(field,'optical_window_'+n,orient(localbox(R-.75,0,0,1.5,17.9,12.9),deg))
 add(field,'sensor_carrier_'+n,orient(localbox(R-9,0,0,2.1,26,20),deg))
 add(field,'tof_optics_'+n,orient(localbox(R-7,0,0,1.9,7,5),deg))
lid=octagon(78,1350,3).cut(box(646,0,1351,18,13,10))
add(field,'range_crown',case);add(field,'range_lid',lid)
add(field,'optical_window_up',box(646,0,1351.5,17.9,12.9,3))
add(field,'sensor_carrier_up',box(646,0,1344,26,20,2.1))
add(field,'tof_optics_up',box(646,0,1346,7,5,1.9))
# Ground-facing independent bracket; model its housing with bottom opening.
x,y,z=-1205,770,267
pod=box(x,y,z,31,35,23).cut(box(x,y,z-2,26,30,20)).cut(box(x,y,z-11,17,13,6))
add(field,'ground_head',pod)
add(field,'optical_window_down',box(x,y,z-11,16.9,12.9,1.0))
add(field,'sensor_carrier_down',box(x,y,z-3,25,19,1.5))
add(field,'tof_optics_down',box(x,y,z-4.8,7,5,2))
# Ground sensor mounting tongue is tied back to the actual bow wall with a contour-matched end.
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid
base=cq.Assembly.load(str(p/'Machine_G.step'))
parts={n.rsplit('/',1)[-1]:o for n,o in base.objects.items() if isinstance(o.obj,cq.Shape)}
skin=parts['continuous_body_skin'].obj
# Cast the tongue into the outer face, stop at first contact (solid not allowed behind the skin).
tongue=box(-1131,y,278.5,148,13,5)
chunks=tongue.cut(skin).Solids()
add(field,'ground_head_weld_tab',min(chunks,key=lambda q:q.Center().x).cut(pod))
# Dedicated gap plate above the swept roller; z=138+sqrt(137^2+6^2).
zt=138+math.hypot(137,6);bottom=zt+18
plate=box(-700,0,bottom+1.5,52,612,3)
for k in (-1,1):
 plate=plate.fuse(box(-700,k*297,bottom+7,22,18,11)).cut(cy((-700,k*297,bottom-1),4.15,18))
plate=plate.clean()
add(tool,'lift_plate',plate)
for k in (-1,1):
 add(tool,'guide_rod_'+str(k),cy((-700,k*297,bottom-4),4,70))
 # frame rests on longitudinal chassis beams, supported inboard of roof
 add(tool,'frame_foot_'+str(k),box(-744,k*332,401,48,45,8))
 add(tool,'frame_riser_'+str(k),box(-744,k*332,415,18,22,20))
 add(tool,'guide_lug_'+str(k),box(-722,k*297,bottom+60,52,19,6).cut(cy((-700,k*297,bottom+55),3.98,15)))
 add(tool,'guide_spine_'+str(k),box(-744,k*297,(bottom+63+425)/2,12,18,425-bottom-63))
add(tool,'support_crossmember',box(-744,0,431,30,695,12))
pin_z=bottom+18.5;fixed=pin_z+108
for k in (-1,1):
 upper=box(-721,k*8,fixed+4,57,4,13).cut(cy((-700,k*8-3,fixed),1.55,6,(0,1,0)))
 add(tool,'actuator_upper_fork_'+str(k),upper)
 lower=box(-700,k*5,bottom+11.5,12,3,bottom+23-(bottom+3)).cut(cy((-700,k*5-3,pin_z),1.55,6,(0,1,0)))
 add(tool,'actuator_lower_fork_'+str(k),lower)
add(tool,'L12_upper_eye',cy((-700,-5.5,fixed),5,11,(0,1,0)).cut(cy((-700,-7,fixed),1.5,14,(0,1,0))))
add(tool,'L12_body_reference',box(-700,0,fixed-35,17,13,61))
add(tool,'L12_rod',cy((-700,0,pin_z+3),3.1,fixed-65.5-pin_z-3))
add(tool,'L12_rod_eye',cy((-700,-3.2,pin_z),4,6.4,(0,1,0)).cut(cy((-700,-4,pin_z),1.5,8,(0,1,0))))
for n,zz in [('upper',fixed),('lower',pin_z)]:add(tool,n+'_clevis_pin',cy((-700,-10,zz),1.48,20,(0,1,0)))
checks=[]
for g in [18,30,42]:
 pl=plate.translate((0,0,g-18));roller_envelope=cy((-700,-365,138),math.hypot(137,6),730,(0,1,0))
 clearance=pl.distance(roller_envelope)
 col=[]
 for n in ['conveyor_cheek_0','conveyor_cheek_1','incline_belt','continuous_body_skin','rail_0','rail_1','pickup_drum']:
  v=pl.intersect(parts[n].obj).Volume()
  if v>.1:col.append((n,v))
 checks.append(dict(target_mm=g,swept_brush_clearance_mm=round(clearance,3),pin_pitch_mm=108-(g-18),overlap=col))
(p/'throat_checks.json').write_text(json.dumps(checks,indent=2))
for name,group in [('RangeCrown',field),('Throat',tool)]:
 a=cq.Assembly(name=name)
 for n,sh in group.items():
  a.add(sh,name=n,color=cq.Color(*((.22,.30,.31) if ('sensor' in n or 'range' in n or 'L12' in n) else (.64,.68,.68))))
 a.save(str(p/(name+'.step')))
 # Small meshes for exact-geometry diagrams and rendering.
 cq.exporters.export(cq.Compound.makeCompound(list(group.values())),str(p/(name+'.stl')),tolerance=.3)
full=cq.Assembly(name='Yexun_G_Range')
for n,o in parts.items():
 if n not in ('nav_lid_screw_597_-46','nav_lid_screw_597_46'):full.add(o.obj,name=n,color=o.color)
for k in (-1,1):
 cap=parts['nav_lid_screw_597_'+str(k*46)].obj.translate((0,0,3));stem=cy((597,k*46,1242),2,5)
 full.add(cap.fuse(stem),name='rear_M4x25_'+str(k))
for group in (field,tool):
 for n,sh in group.items():full.add(sh,name=n,color=cq.Color(.45,.54,.56))
full.save(str(p/'Machine_G10.step'));print(checks)
