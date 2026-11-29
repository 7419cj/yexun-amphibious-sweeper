from pathlib import Path
import cadquery as cq,json
p=Path(__file__).parent
def load(f):return {n.rsplit('/',1)[-1]:o.obj for n,o in cq.Assembly.load(str(f)).objects.items() if isinstance(o.obj,cq.Shape)}
a=load(p/'VisionHead.step');v=load(p/'Machine_G.step')
def chk(n,m):return dict(pair=[n,m],distance_mm=round(v[n].distance(v[m]),3),overlap_mm3=round(v[n].intersect(v[m]).Volume(),4))
checks=[]
for k in (-1,1):
 n='camera_foot_'+str(k)
 for m in ['nav_cover','gnss_antenna','oak_pro_poe','nav_housing']:checks.append(chk(n,m))
 for m in [n,'oak_pro_poe']:checks.append(chk('oak_screw_'+str(k),m))
checks.append(chk('oak_pro_poe','gnss_antenna'))
(p/'mount_checks.json').write_text(json.dumps(checks,indent=2));print(checks)
