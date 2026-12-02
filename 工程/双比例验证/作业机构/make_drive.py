"""CadQuery 2.7 model wheel adapter. X local to axle, Y towards the outside, Z vehicle datum."""
from pathlib import Path
import math
import cadquery as cq
V=cq.Vector
OUT=Path(__file__).resolve().parent/'CAD'/'M03'
OUT.mkdir(parents=True,exist_ok=True)
Z=15.5
def box(x0,x1,y0,y1,z0,z1):
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def cyl(r,y0,y1,x=0,z=Z):
    return cq.Solid.makeCylinder(r,y1-y0,V(x,y0,z),V(0,1,0))
def ring(ro,ri,y0,y1):
    return cyl(ro,y0,y1).cut(cyl(ri,y0-.01,y1+.01))
def dshape(r,flat,y0,y1,single=False):
    return cyl(r,y0,y1).intersect(box(-r-.1 if single else -flat,flat,y0-.01,y1+.01,Z-r-.1,Z+r+.1))
def outer(profile):
    sections=[]
    for (y0,r0),(y1,r1) in zip(profile,profile[1:]):
        sections.append(cyl(r0,y0,y1) if r0==r1 else cq.Solid.makeCone(r0,r1,y1-y0,V(0,y0,Z),V(0,1,0)))
    return sections[0].fuse(*sections[1:]).clean()
def hex_body(rad,y0,y1,x,z):
    pts=[V(x+rad*math.cos(j*math.pi/3),y0,z+rad*math.sin(j*math.pi/3)) for j in range(6)]
    wire=cq.Wire.makePolygon(pts+[pts[0]])
    return cq.Solid.extrudeLinear(wire,[],V(0,y1-y0,0))
def export(name, shape):
    assert shape.isValid(),name
    cq.exporters.export(shape,str(OUT/(name+'.stl')),tolerance=.004,angularTolerance=.08)
def corners():
    return [(x,Z+dz) for x in (-6.,6.) for dz in (-7.,7.)]
parts={}
parts['motor-D']=dshape(1.5,1.0,42,52,True)
parts['spindle']=cyl(2.50,43.95,49.40).fuse(cyl(3.30,43.95,44.26),dshape(2.5,2.12,49.40,59.49)).cut(
    dshape(1.53,1.03,43.90,52.35,True), cyl(.80,54.8,59.6)).clean()
parts['wheel-hub']=outer([(49.4,4.5),(50.,5.4),(50.7,5.6),(51.2,4.4),(57.8,4.2),(58.3,5.6),(59.,5.4),(59.6,4.5)]).cut(dshape(2.53,2.15,49.39,59.8)).fuse(ring(3.25,2.53,49.08,49.40)).clean()
parts['hub-washer']=ring(3.5,1.10,59.60,60.05)
# Threaded regions are drawn at the tap minor diameter. Uptake and strength require actual thread gauges.
parts['hub-M2']=cyl(.79,56.05,60.05).fuse(cyl(1.85,60.05,61.35)).clean()
parts['bush-in']=ring(3.85,2.53,44.35,44.55).fuse(ring(3.5,2.53,44.55,46.30)).clean()
parts['bush-out']=ring(3.5,2.53,46.80,48.70).fuse(ring(3.85,2.53,48.70,48.90)).clean()
cap=box(-6.75,6.75,42.5,43.70,Z-7.75,Z+7.75).cut(cyl(1.85,42.4,43.8))
bosses=[]
screws=[]
for x,z in corners():
    cap=cap.cut(cyl(.58,42.4,43.8,x,z))
    bosses.append(box(x-.8,x+.8,37.5,42.50,z-.8,z+.8).cut(cyl(.38,37.4,42.6,x,z)))
    screws.append(cyl(.375,39.6,44.35,x,z).fuse(cyl(.83,44.35,44.85,x,z)).clean())
parts['front-cap']=cap
parts['cap-lugs']=cq.Compound.makeCompound(bosses)
parts['cap-screws']=cq.Compound.makeCompound(screws)
# U-shaped slide datum leaves the upper side of the motor free for fit shims; oversize perimeter keys into sleeve.
parts['torque-cradle']=box(-6.75,6.75,14,37.45,Z-7.75,Z+7.75).cut(box(-5.05,5.05,13.9,39.1,Z-6.05,Z+8))
for kind in ('front','rear'):
    front=kind=='front'
    label='M03-'+kind
    post=cyl(5,44.20,48.70).fuse(box(-4.4,4.4,44.2,48.7,Z,23.8),
                                    box(-4.4,4.4,45.82,48.10,23.7,35.8))
    if front:
        post=post.fuse(box(-5.8,5.8,36,48.7,34.1,39.1))
    else:
        post=post.fuse(box(-4.6,4.6,45.3,48.7,31.65,36.6))
    # Four bosses in the sleeve anchor the gearbox reaction path through this cap flange into the frame arm.
    post=post.fuse(box(-6.75,6.75,43.70,44.35,Z-7.75,Z+7.75))
    post=post.cut(cyl(4.06,43.60,44.55),cyl(3.5,44.55,46.3),cyl(3.10,46.30,46.80),cyl(3.5,46.80,48.80))
    for x,z in corners():
        post=post.cut(cyl(.58,43.6,44.95,x,z))
    xs=(-3.35,3.35) if front else (-2.45,2.45)
    z=36.60 if front else 34.35
    inner=30.4 if front else 42.5
    rods=[];nuts=[]
    for x in xs:
        post=post.cut(cyl(.91,inner-.2,48.9,x,z))
        rods.append(cyl(.79,inner-1.65,50.35,x,z))
        for y0,y1 in ((inner-1.4,inner),(48.7,50.1)):
            nuts.append(hex_body(1.63,y0,y1,x,z).cut(cyl(.80,y0-.02,y1+.02,x,z)))
    local={**parts,'hanger-'+kind:post.clean(),'stud-'+kind:cq.Compound.makeCompound(rods),
           'nut-'+kind:cq.Compound.makeCompound(nuts)}
    assy=cq.Assembly(name=label)
    for name,shape in local.items():
        assert shape.isValid(),name
        if not (OUT/(name+'.stl')).exists() or name not in parts or front:
            export(name,shape)
        assy.add(shape,name=name)
    assy.save(str(OUT/(label+'.step')))
    assert cq.importers.importStep(str(OUT/(label+'.step'))).val().isValid()
