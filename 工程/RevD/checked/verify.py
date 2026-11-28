from pathlib import Path
import csv, json
import cadquery as cq
p=Path(__file__).parent
a=cq.Assembly.load(str(p/'Sweeper.step'))
items={k.rsplit('/',1)[-1]:v.obj for k,v in a.objects.items() if isinstance(v.obj,cq.Shape)}
print('Loaded',len(items),flush=True)
# Real section of the shell for the maintenance plate, retaining lower half.
s=items['formed_float_shell_-1']
cut=s.intersect(cq.Workplane('XY').box(3300,700,730).val().translate((0,-988,229)))
cq.exporters.export(cut,str(p/'pontoon_section.stl'),tolerance=.22,angularTolerance=.12)
cq.exporters.export(items['float_crossarm_1_550'],str(p/'crossarm.step'))
rows=[]
def check(n1,n2,motion=(0,0,0)):
 a,b=items[n1].translate(motion),items[n2]
 overlap=a.intersect(b).Volume()
 rows.append([n1,n2,str(motion),round(overlap,4)])
for k in [-1,1]:
 for x in [-440,550]:
  tag=f'_{k}_{x}'
  for fixed in ['front_cowl','rear_service_cover','bin','formed_float_shell_'+str(k),'welded_upright'+tag,'hull_load_spreader'+tag]:
   check('float_crossarm'+tag,fixed)
 for x in [-730,-53,562]:
  for suffix in ['hatch_gasket','hatch_lid']:
   check(f'{suffix}_{k}_{x}','formed_float_shell_'+str(k))
 check(f'outboard_sonar_body_{k}',f'formed_float_shell_{k}')
for fixed in ['nav_cover','nav_housing','nav_board_outline','nav_gasket']:
 for obj in ['cam_barrel_427','cam_barrel_613','nav_cable_gland','nav_compute_envelope']:
  check(obj,fixed)
for hh in (0,100,240,390,450):
 for fixed in ('bin','bin_rim','dual_bay_partition','screen_guide_return1','screen_guide_spacer1','screen_guide_return-1','screen_guide_spacer-1','side_grille_seal'):
  check('gill_screen_5mm',fixed,(0,0,hh))
for name in ('washthrough_floor_screen','weir_pivot'):
 check(name,'bin')
for first in ('power_housing','power_cover','power_mounting_plate','power_feed_-146','power_feed_-114'):
 for fixed in ('rail_0','rail_1','front_cowl','incline_belt','belt_motor','battery_48V','pack_cover','sealed_pack_enclosure','power_shelf_cross_-85','power_shelf_cross_65'):
    check(first,fixed)
for xx in (-146,-114):
 check(f'power_feed_{xx}','power_mounting_plate')
 check(f'power_feed_{xx}','power_housing')
for name in ('battery_48V','sealed_pack_enclosure','pack_cover'):
 for fixed in ('pack_tray','tray_foot-1','tray_foot1','crossmember_1'):
    check(name,fixed)
with (p/'fit_checks.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['对象','对件','相对平移 mm','实体干涉体积 mm3']);w.writerows(rows)
print('positive intersections', [r for r in rows if r[-1]>.1],flush=True)
report={'named_parts':len(items),'bbox_mm':[(getattr(a.toCompound().BoundingBox(),dim)) for dim in ['xlen','ylen','zlen']], 'sample_pairs':len(rows),'above_0_1mm3':[r for r in rows if r[-1]>.1]}
(p/'geometry.json').write_text(json.dumps(report,indent=2))
