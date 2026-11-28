import cadquery as cq,csv,json,itertools
from pathlib import Path
p=Path(__file__).parent
source=p/'Sweeper.step'
if not source.exists():source=p.parent/'CAD'/'Sweeper.step'
a=cq.Assembly.load(str(source))
parts={k.rsplit('/',1)[-1]:v.obj for k,v in a.objects.items() if isinstance(v.obj,cq.Shape)}
keys=('gusset','side_tie','aft_open_frame','fairing_','shoulder_fairing','chassis_shelf')
bounds={k:s.BoundingBox() for k,s in parts.items()};rows=[];contacts=[]
def possibility(a,b):
 return all(getattr(a,k+'max')>=getattr(b,k+'min')-.02 and getattr(b,k+'max')>=getattr(a,k+'min')-.02 for k in 'xyz')
for x,y in itertools.combinations(parts,2):
 if not x.startswith(keys) and not y.startswith(keys):continue
 if not possibility(bounds[x],bounds[y]):continue
 v=parts[x].intersect(parts[y]).Volume()
 rows.append([x,y,round(v,3)])
 if v>.1:print(x,y,round(v,2),flush=True)
for sign in (-1,1):
 for bx in (-390,550):
  tag=f'_{sign}_{bx}'
  for n,m in [('float_crossarm'+tag,'welded_upright'+tag),('float_crossarm'+tag,'hull_load_spreader'+tag),('hull_load_spreader'+tag,'formed_float_shell_'+str(sign)),('gusset'+tag+'_29','float_crossarm'+tag),('gusset'+tag+'_29','welded_upright'+tag),('side_tie_'+str(sign),'float_crossarm'+tag),('chassis_shelf'+tag,'welded_upright'+tag),('chassis_shelf'+tag,('rail_'+str(int(sign==1)) if bx==-390 else 'lower_rear_rail'+str(sign)))]:
   contacts.append([n,m,round(parts[n].distance(parts[m]),4)])
with (p/'intersections.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['part_A','part_B','common_mm3']);w.writerows(rows)
with (p/'loadpath.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['part_A','part_B','min_distance_mm']);w.writerows(contacts)
sub=cq.Assembly(name='Port_connection')
for n,sh in parts.items():
 if ('_-1' in n and n.startswith(('gusset','side_tie','aft_open','fairing','shoulder_fairing','chassis_shelf','float_crossarm','welded_upright','hull_load','formed_float','transverse_bulkhead'))) or n=='rail_0' or n=='lower_rear_rail-1':sub.add(sh,name=n)
sub.save(str(p/'Port_connection.step'))
(p/'fit.json').write_text(json.dumps({'names':len(parts),'candidate_pairs':len(rows),'thread_envelope_pairs':[r for r in rows if r[-1]>.1 and r[0].startswith('fairing_pillar') and r[1]=='fairing_screw'+r[0][len('fairing_pillar'):]],'other_overlap':[r for r in rows if r[-1]>.1 and not (r[0].startswith('fairing_pillar') and r[1]=='fairing_screw'+r[0][len('fairing_pillar'):])],'contact_gaps':[r for r in contacts if r[-1]>.05]},indent=2))
print('done',len(rows),flush=True)
