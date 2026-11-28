"""Derive 1:1 planar profiles from the exact RevM interface STEP; never trace renders."""
import cadquery as cq
from pathlib import Path
import ezdxf,json
M=Path(__file__).resolve().parents[1];out=M/'制造接口';p=out/'RevM_interfaces.step'
asm=cq.Assembly.load(str(p))
def pick(n):
    for path,obj in asm.objects.items():
        if path.split('/')[-1]==n and obj.obj is not None:return obj.obj.val() if isinstance(obj.obj,cq.Workplane) else obj.obj
    raise KeyError(n)
for n in ('pdu_coldplate','station_foot_1135_-1'):
    sh=pick(n);bb=sh.BoundingBox();face=cq.Workplane(obj=sh).faces('>Z').val()
    flat=cq.Workplane('XY').newObject([w.translate((-bb.center.x,-bb.center.y,-bb.zmax)) for w in face.Wires()])
    filename=out/(n+'_1to1.dxf');cq.exporters.exportDXF(flat,str(filename))
    doc=ezdxf.readfile(filename)
    assert doc.units==4 and len(list(doc.modelspace().query('CIRCLE')))==4
print('DXF 1:1 checked')
