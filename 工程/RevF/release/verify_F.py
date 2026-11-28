from pathlib import Path
import cadquery as cq,numpy as np,csv,math,json
from bodywork import tank,outer_skin_volume
p=Path(__file__).parent;f=p/'Machine_F.step'
if not f.exists():f=p.parent/'CAD'/'Machine_F.step'
a=cq.Assembly.load(str(f));obj={n.rsplit('/',1)[-1]:o.obj for n,o in a.objects.items() if isinstance(o.obj,cq.Shape)}
body=outer_skin_volume();bb={n:o.BoundingBox() for n,o in obj.items()};results=[]
def check(t,n,sh,m,other):
 b=bb[n] if n in bb and obj[n] is sh else sh.BoundingBox();c=bb[m] if m in bb and obj[m] is other else other.BoundingBox()
 maybe=all(getattr(b,ax+'max')>getattr(c,ax+'min')+.004 and getattr(c,ax+'max')>getattr(b,ax+'min')+.004 for ax in 'xyz')
 v=sh.intersect(other).Volume() if maybe else 0.
 results.append([t,n,m,round(v,4)])
 if v>.15:print('interference',results[-1],flush=True)
def cx(t,n,m):check(t,n,obj[n],m,obj[m])
def box(x,y,z,l,w,h):return cq.Workplane().box(l,w,h).val().translate((x,y,z))
def cy(x,y,z,r,h):return cq.Solid.makeCylinder(r,h,(x,y,z))
external=obj['continuous_body_skin']
for k in (-1,1):
 n=f'internal_tank_{k}';full=tank(0).translate((0,k*934,0))
 outside=full.cut(body).Volume();assert abs(outside)<.12,(n,outside)
 for m in ('continuous_body_skin',f'flush_service_panel_{k}',f'panel_landing_{k}','bin','power_housing','power_cover',f'thruster_lug_{k}',f'guarded_water_thruster_{k}'):
  cx('assembly',n,m)
 for m in ('continuous_body_skin',f'flush_service_panel_{k}'):cx('return flange',f'panel_landing_{k}',m)
 for x in (-282,664):
  wheel=cy(x,k*545,0,176,427)
  for m in (n,'continuous_body_skin'):
   check('full-yaw cylindrical keepout',f'wheel {x} {k}',wheel,m,obj[m])
 for xx in (-520,-53,562):
  clearance=cy(xx,k*934,810,68,200)
  for m in ('continuous_body_skin',f'panel_landing_{k}'):check('cover removed; vertical access',f'cap {xx} {k}',clearance,m,obj[m])
  cx('sensor cable opening',f'probe_feedthrough_{k}_{xx}',f'cell_cap_{k}_{xx}')
  cx('probe lead',f'probe_tail_{k}_{xx}',f'probe_feedthrough_{k}_{xx}')
 for n1 in (f'outer_sonar_{k}',f'outer_sonar_ring_{k}',f'bow_sonar_body_{k}',f'bow_intake_grid_{k}'):cx('openings',n1,'continuous_body_skin')
for n in ('bow_vision_island','bow_trim','floating_front_deck','bonnet_front','bonnet_rear'):
 cx('outside body interfaces',n,'continuous_body_skin')
# Entire nominal drawer sweep including bin rim, draw studs, handle and projected weir.
sweep=box((258+2005)/2,0,(305+822)/2,2005-258,794,822-305)
for m in ('continuous_body_skin','internal_tank_-1','internal_tank_1','bonnet_rear'):
 check('1050 mm withdrawal envelope','bin sweep',sweep,m,obj[m])
check('bonnet removed; electrical lid vertical lift','power lid sweep',box(-26,463,912,324,152,308),'continuous_body_skin',external)
orig=math.degrees(math.asin((621.58-8-409)/300))
for angle in [20,35,orig,50,70]:
 for n in ['inlet_float_weir','weir_side_float_-175','weir_side_float_175','float_saddle_175','float_saddle_-175']:
  gate=obj[n].rotate((911,0,409),(911,1,409),angle-orig)
  for m in ('bin','bin_rim','inlet_cheek_-1','inlet_cheek_1','dual_bay_partition','gill_screen_5mm'):
   check('test angle '+str(round(angle,2)),n,gate,m,obj[m])
measured=[round(max(getattr(b,ax+'max') for b in bb.values())-min(getattr(b,ax+'min') for b in bb.values()),2) for ax in 'xyz']
with (p/'verification.csv').open('w',newline='',encoding='utf-8-sig') as ff:
 w=csv.writer(ff);w.writerow(['check','A','B','intersection_mm3']);w.writerows(results)
res={'named_components':len(obj),'dimensions_mm':measured,'checked':len(results),'above_tolerance':[r for r in results if r[-1]>.15]}
(p/'verification.json').write_text(json.dumps(res,indent=2));print(res,flush=True)
# Isolated, selectable CAD assembly for one inspection bay.
a=cq.Assembly(name='Port_internal_buoyancy')
for n,s in obj.items():
 if ('_-1' in n and n.startswith(('internal_tank','cell_','sealed_cap','probe_','flush_service_panel','deck_fastener','panel_landing','float_crossarm','gusset','welded_upright','hull_load','chassis_shelf','side_tie'))):a.add(s,name=n)
a.save(str(p/'Buoyancy_bay.step'))
