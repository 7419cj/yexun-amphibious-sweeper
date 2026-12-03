"""Symmetrical rigid side floats, preliminary hydrostatic sensitivity and closed shell CAD."""
import json,sys
from pathlib import Path
import numpy as np
import cadquery as cq
from cadquery import exporters
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[2]/'RevF/release'))
import stability
import hydro
profile=[(-825,480),(-625,290),(825,290),(825,770),(-825,770)]
outer=cq.Workplane('XZ').polyline(profile).close().extrude(75,both=True).val()
shell=outer.shell([], -3)
assert shell.isValid()
exporters.export(shell,str(root/'CAD/F01_float.step'))
mesh,faces=outer.tessellate(.1)
v=np.array([p.toTuple() for p in mesh])
f=np.array(faces)
source=stability.base
# Hydro import shares the original triangulation reference; substitute only in this run.
hydro.base=np.concatenate([source]+[(v+[0,y,0])[f] for y in (-1220,1220)])
added=[hydro.case(m,o) for m in (642,700) for o in (0,24500)]
result=dict(outside_width_mm=2590,displacement_L_each=outer.Volume()/1e6,
            bare_shell_kg_each=shell.Volume()*2.66e-6,cases=added)
(root/'附加浮舱敏感性.json').write_text(json.dumps(result,indent=2));print(result)
