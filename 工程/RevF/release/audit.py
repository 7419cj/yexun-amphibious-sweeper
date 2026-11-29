from pathlib import Path
import csv, json, math
import cadquery as cq
p=Path(__file__).parent;a=cq.Assembly.load(str(p/'Sweeper.step'));parts={n.rsplit('/',1)[-1]:v.obj for n,v in a.objects.items() if isinstance(v.obj,cq.Shape)}
bds={k:s.BoundingBox() for k,s in parts.items()};rows=[]
def near(a,b):return all(getattr(a,t+'max')>getattr(b,t+'min')+.005 and getattr(b,t+'max')>getattr(a,t+'min')+.005 for t in 'xyz')
def do(n,s,m,test):
 if not near(bds[n] if n in parts and s is parts[n] else s.BoundingBox(),bds[m]):return
 v=s.intersect(parts[m]).Volume()
 if v>.15:print(test,n,m,round(v,2),flush=True)
 rows.append([test,n,m,round(v,3)])
for name in ('continuous_body_skin','internal_tank_1','internal_tank_-1','panel_landing_1','panel_landing_-1','bonnet_front','bonnet_rear'):
 for n in parts:
  if n==name or n.startswith(('deck_fastener','deck_mount_M6','sealed_cap_bolt')):continue
  do(n,parts[n],name,'assembled')
for x in (-282,664):
 for k in (-1,1):
  env=cq.Solid.makeCylinder(176,427,(x,k*545,0))
  for n in ['internal_tank_'+str(k),'continuous_body_skin']:
   do('steer_envelope',env,n,'full_yaw')
for dx in (0,70,160,300,690,1050):
 for b in ['bin','bin_rim','inlet_float_weir','weir_buoyancy_tube']:
  if b not in parts:continue
  for n in ('continuous_body_skin','internal_tank_-1','internal_tank_1'):do(b,parts[b].translate((dx,0,0)),n,'drawer_'+str(dx))
for h in (0,55,99,145,230,300):
 do('power_cover',parts['power_cover'].translate((0,0,h)),'continuous_body_skin','power_lift_'+str(h))
for k in (-1,1):
 for xx in (-520,-53,562):
  for n in ('continuous_body_skin','panel_landing_'+str(k)):
   do('hatch_clearance',cq.Solid.makeCylinder(68,160,(xx,934*k,810)),n,'internal_cap_lift')
with (p/'checks.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['test','moving','fixed','intersection_mm3']);w.writerows(rows)
(p/'checks.json').write_text(json.dumps({'names':len(parts),'evaluated_near_pairs':len(rows),'dimensions_mm':[round(max(getattr(b,t+'max') for b in bds.values())-min(getattr(b,t+'min') for b in bds.values()),2) for t in 'xyz'],'positive':[r for r in rows if r[3]>.15]},indent=2))
