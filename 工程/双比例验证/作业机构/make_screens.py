"""Export dimensioned CAD plates at the original vehicle datum."""
from pathlib import Path
import cadquery as cq
from screen_design import FULL, MODEL, DENSITY, slot_centres, pieces, case

OUT = Path(__file__).resolve().parent / "CAD"
OUT.mkdir(exist_ok=True)


def stock(part):
    a,b,c,d,e,f = part
    return cq.Solid.makeBox(b-a,d-c,f-e,cq.Vector(a,c,e))


for tag, spec in (("F", FULL), ("M", MODEL)):
    k=spec.factor
    plate=stock([487.5*k,869.5*k,372.5*k-spec.thickness,372.5*k,393*k,765*k])
    cuts=[stock((x-spec.slot_width/2,x+spec.slot_width/2,360*k,380*k,405*k,753*k))
          for x in slot_centres(spec)]
    panel=plate.cut(*cuts)
    fixed=[stock(bounds) for name,bounds in pieces(spec) if name.startswith('stop-')]
    stops=cq.Compound.makeCompound(fixed)
    cq.exporters.export(stops, str(OUT/(tag+'-M06-bin-stops.step')))
    cq.exporters.export(stops, str(OUT/(tag+'-M06-bin-stops.stl')))
    assembly=panel.fuse(*[stock(bounds) for name,bounds in pieces(spec) if not name.startswith('stop-')]).clean()
    assert assembly.isValid() and len(assembly.Solids())==1
    assert abs((assembly.Volume()+stops.Volume())*DENSITY-case(spec,'C')['金属几何质量_kg'])<1.e-6
    model=OUT/(tag+"-M06-side-screen")
    cq.exporters.export(assembly,str(model.with_suffix('.step')))
    cq.exporters.export(assembly,str(model.with_suffix('.stl')),tolerance=.002*k,angularTolerance=.04)
    assert cq.importers.importStep(str(model.with_suffix('.step'))).val().isValid()
    print(tag,assembly.Volume(),len(assembly.Solids()))
