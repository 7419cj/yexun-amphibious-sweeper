import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
s=cq.importers.importStep('design/OAK.stp').val()
for f in s.Faces():
 if f.geomType()=='CYLINDER':
  c=BRepAdaptor_Surface(f.wrapped).Cylinder(); b=f.BoundingBox()
  if (1.5<c.Radius()<2.08 and b.zlen>3) or (5<c.Radius()<12 and b.zlen>2 and abs(c.Axis().Direction().Z())>.9):
   print(round(c.Location().X(),2),round(c.Location().Y(),2),round(b.zmin,2),round(b.zmax,2),round(c.Radius(),2))
