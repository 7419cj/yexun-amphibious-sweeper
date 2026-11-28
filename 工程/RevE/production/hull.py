import cadquery as cq
def waterwire(t):
 z=252+t; a,b,c=365-t,234-t,220-t
 cen=lambda x:(x,0,z)
 V=cq.Vector
 return cq.Wire.assembleEdges([cq.Edge.makeLine(V(-885,-c,z),V(730,-c,z)),cq.Edge.makeEllipse(b,c,cen(730),(0,0,1),(1,0,0),-90,90),cq.Edge.makeLine(V(730,c,z),V(-885,c,z)),cq.Edge.makeEllipse(a,c,cen(-885),(0,0,1),(1,0,0),90,270)])
def body(t):
 w=waterwire(t)
 p=cq.Solid.extrudeLinear(w,[],(0,0,600-2*t))
 return cq.Workplane(obj=p).edges('not |Z').fillet(82-t).val()
if __name__=='__main__':
 for t in (0,6):
  s=body(t); print(s.Volume(),s.isValid(),s.BoundingBox().xlen)
