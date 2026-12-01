"""Export local fixed/moving test envelopes from manufactured geometry for Blender BVH."""
from pathlib import Path
import cadquery as cq
from mechanical import parts,placements
root=Path(__file__).parent/'fit_mesh'
root.mkdir(exist_ok=True)
for moves,name in [(False,'fixed'),(True,'moving')]:
    group=[parts[k].rotate((0,0,0),(0,0,1),a).translate((x,0,z)).val()
           for k,x,z,a,m in placements if m==moves]
    cq.exporters.export(cq.Compound.makeCompound(group),str(root/(name+'.stl')),tolerance=.2)
