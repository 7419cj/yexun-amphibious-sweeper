"""Export a RevM lifting-eye A1 candidate with the original hole and foot interfaces.
Origin at the lifting-eye X/Y axis; global RevM Z is retained. Lengths in mm.
"""
from pathlib import Path
import json
import cadquery as cq

HERE = Path(__file__).resolve().parent
def box(center, size):
    return cq.Workplane("XY").box(*size).val().translate(center)

def cylinder(r, length, center, axis):
    return cq.Solid.makeCylinder(r,length,cq.Vector(*center),cq.Vector(*axis))

shoe = cq.Workplane("XY").box(76,68,8).edges("|Z").fillet(5).val().translate((0,0,738))
for x in (-26,26):
    for y in (-22,22):
        shoe = shoe.cut(cylinder(4.5,12,(x,y,732),(0,0,1)))
stem = box((0,0,800),(51,10,128)).fuse(cylinder(25.5,10,(0,-5,866),(0,1,0)))
stem = stem.fuse(box((0,0,859),(51,10,18))).cut(cylinder(10,16,(0,-8,868),(0,1,0)))
original = stem.fuse(shoe).clean()
new = original
for side in (-1,1):
    p = [(side*25.5,742),(side*31.5,742),(side*25.5,832)]
    wedge = cq.Workplane("XZ",origin=(0,5,0)).polyline(p).close().extrude(10).val()
    new = new.fuse(wedge)
new = new.clean()
assert len(new.Solids()) == 1 and new.isValid()
delta = new.Volume()-original.Volume()
assert abs(delta-5400)<0.01
filename = HERE / "A1_完整吊耳候选_含底脚与四孔.step"
cq.exporters.export(new,str(filename))
r = cq.importers.importStep(str(filename)).val()
assert r.isValid() and len(r.Solids())==1 and abs(r.Volume()-new.Volume())<.1
result = dict(A0_complete_ear_mm3=original.Volume(),A1_complete_ear_mm3=r.Volume(),
              added_volume_mm3=delta, added_mass_g_at_7_9g_cm3=delta*.0079,
              position="Local X,Y centered on lug; original vehicle Z. Mount X -390/550; Y +/-702 mm")
(HERE/"候选实体回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(result)
