import sys
from itertools import combinations
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import build_land as b
import json
report={}
for mode,h in [('hard',0),('grass',4),('hard',8)]:
 shapes={}
 for k,s in b.parts.items():
  if b.role[k] in ('grass','hard') and b.role[k]!=mode:continue
  shapes[k]=(s if b.role[k]=='fixed' or not h else s.translate((0,0,h)))
 pairs=[]
 for (k1,a),(k2,d) in combinations(shapes.items(),2):
  aa=a.BoundingBox();bb=d.BoundingBox()
  if min(min(getattr(aa,t+'max'),getattr(bb,t+'max'))-max(getattr(aa,t+'min'),getattr(bb,t+'min')) for t in 'xyz')<=.004:continue
  vol=a.intersect(d).Volume()
  if vol>1.e-4:pairs.append((k1,k2,round(vol,3)))
 report[mode+'_'+str(h)]={'名义姿态件间正交叠_mm3':pairs,'零件组数':len(shapes),'阈值_mm3':1e-4}
print(report)
(root/'实体交叠复核.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
