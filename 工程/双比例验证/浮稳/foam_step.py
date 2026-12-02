"""Export the 1:10 compartment insert and bulkhead candidate in assembly coordinates (mm)."""
from pathlib import Path

import cadquery as cq

out = Path(__file__).resolve().parent
ends = (-100., -39., 31., 93.)
assembly = cq.Assembly(name="A1_model_pontoon_inserts")
parts=[]
for side in (-1,1):
    for i,(a,b) in enumerate(zip(ends,ends[1:])):
        size=(b-a-2,29.5,55.8)
        shape=cq.Workplane("XY").box(*size).val().translate(((a+b)/2,side*(77.2+106.7)/2,50.3))
        assembly.add(shape, name=f"foam_{side}_{i}",color=cq.Color(.8,.74,.45))
        parts.append(shape)
    for x in ends[1:-1]:
        # Barrier trimmed to theoretical inner walls of the envelope; fillet/adhesive chosen after testing.
        shape=cq.Workplane("XY").box(.8,31.,57.5).val().translate((x,side*92.5,50.95))
        assembly.add(shape,name=f"bulkhead_{side}_{abs(int(x))}",color=cq.Color(.3,.65,.7))
        parts.append(shape)
for i,shape in enumerate(parts):
    for other in parts[:i]:
        assert shape.distance(other)>.001
path=out/"模型浮舱_泡材与隔板_试配.step"
assembly.save(str(path))
readback=cq.importers.importStep(str(path)).val()
assert len(readback.Solids())==10
print(len(readback.Solids()), readback.Volume(), path)

# Complete external shell, lid and inserts as separate service parts, in the same assembly coordinates.
whole = cq.Assembly(name="A1_twin_pontoon_complete")
whole.add(assembly)
for sign in (-1, 1):
    cy=sign*92.5
    def board(dx, dy, dz, z):
        return cq.Workplane("XY").box(dx,dy,dz).val().translate((-3.5,cy,z))
    tray=board(193,33,58.5,50.45).cut(board(191,31,60,52.2))
    cover=board(193,33,1,80.2)
    assert abs(tray.Volume() + cover.Volume() - 38498) < .01
    whole.add(tray,name=f"tray_{sign}",color=cq.Color(.12,.47,.47))
    whole.add(cover,name=f"cover_{sign}",color=cq.Color(.35,.67,.67))
complete=out/"模型左右浮舱_14件完整模块.step"
whole.save(str(complete))
loaded=cq.importers.importStep(str(complete)).val()
assert len(loaded.Solids())==14
print("complete",len(loaded.Solids()),round(loaded.Volume(),2))
