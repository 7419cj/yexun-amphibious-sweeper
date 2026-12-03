"""Generate one wheel lift cassette. Dimensions in mm. Z=0 is wheel carrier mating plane."""
from pathlib import Path
import cadquery as cq
from cadquery import exporters
import csv

ROOT = Path(__file__).resolve().parent
CAD = ROOT/'CAD'
CAD.mkdir(exist_ok=True)
def box(x,y,z,center):
    return cq.Workplane().box(x,y,z).translate(center)
def drill(shape,origin,axis,diameter,length):
    return shape.cut(cq.Solid.makeCylinder(diameter/2,length,cq.Vector(*origin),cq.Vector(*axis)))
def zhole(s,x,y,z,d,h): return drill(s,(x,y,z),(0,0,1),d,h)
def sideholes(s,x,z):
    for y in (-30,30):
        s=drill(s,(x,y,z),(1,0,0),6.8,21)
    return s
def ears(base,z,upper):
    # Two 10 mm ears on 30 mm inside spacing. Pin centre 26 mm from crosshead.
    cz=z+(7 if upper else -7)
    for y in (-20,20):
        ear=box(40,10,42,(0,y,cz))
        base=base.union(drill(ear,(0,y-6,z),(0,1,0),12.1,12))
    return base
parts={}
parts['P01']=box(212,90,20,(0,0,454))
parts['P01']=ears(parts['P01'],418,True)
# Fill distance from lug shoulder at z410 to top crosshead.
parts['P02']=box(212,90,20,(0,0,152))
for x in (-72,72):
    parts['P02']=zhole(parts['P02'],x,0,141.9,25,4.1)
    parts['P02']=zhole(parts['P02'],x,0,145,9,18)
parts['P02']=zhole(parts['P02'],0,0,140,62,24)
for p,z in [('P01',454),('P02',152)]:
    for x in (-106,85):
        parts[p]=sideholes(parts[p],x,z)
# Foot attaches to side wall. Pair mirrored by placement.
foot=box(58,90,20,(77,0,-77))
foot=zhole(foot,72,0,-71,25,4.1)
foot=zhole(foot,72,0,-88,9,18)
parts['P03']=sideholes(foot,85,-77)
wall=box(10,90,551,(111,0,188.5))
for z in (-77,152,454):
    for y in (-30,30):
        wall=drill(wall,(105,y,z),(1,0,0),9,12)
# Frame mount holes on side walls use separate y rows to avoid crosshead bolts.
for z in (6,88):
    for y in (-28,28):
        wall=drill(wall,(105,y,z),(1,0,0),11,12)
parts['P04']=wall
car=box(178,90,92,(0,0,46))
for x in (-72,72):
    car=zhole(car,x,0,-1,32,94)
for x in (-32,32):
    for y in (-31,31):
        car=zhole(car,x,y,-1,6.8,20)
parts['P05']=ears(car,118,False)
rod=cq.Workplane().circle(12.5).extrude(217).translate((0,0,-71))
for z in (-72,125):
    rod=zhole(rod,0,0,z,6.8,22)
parts['P06']=rod
parts['P07']=cq.Workplane().circle(16).circle(12.53).extrude(91)
# Pins Ø12 with retaining washers at both ends (M5 tapped axial ends).
pin=cq.Workplane('XZ').circle(6).extrude(52).translate((0,26,0))
for y in (-27,15):
    pin=drill(pin,(0,y,0),(0,1,0),4.2,12)
parts['P08']=pin
# Offset from the legacy wheel face. Local positive Y points outboard.
outline=[(-102,-145),(-8,-145),(50,-45),(50,40),(-50,40),(-102,-56)]
adapter=cq.Workplane('XY').polyline(outline).close().extrude(20).translate((0,0,-20))
for x in (-32,32):
    for y in (-31,31):
        adapter=zhole(adapter,x,y,-21,9,22)
        adapter=zhole(adapter,x,y,-21,15,9.5)
        adapter=zhole(adapter,x-55,y-100,-21,6.8,19)
for x in (-72,72):adapter=zhole(adapter,x,0,-21,30,22)
parts['P09']=adapter
# Purchased actuator conservative main housing and tube envelope, motor faces outboard.
# End fittings and cable exit are deliberately left for supplier STEP verification.
housing=box(76,148,230,(0,38,418-22.6-115))
tube=cq.Workplane().circle(22.25).circle(15).extrude(34).translate((0,0,132))
parts['V01']=housing.union(tube)
parts['V02']=cq.Workplane().circle(13.9).extrude(48).translate((0,0,119))
placements=[('V01',0,0,0,False),('V02',0,0,0,True),('P09',0,0,0,True),('P01',0,0,0,False),('P02',0,0,0,False),('P03',0,0,0,False),
 ('P03',0,0,180,False),('P04',0,0,0,False),('P04',0,0,180,False),('P05',0,0,0,True),
 ('P06',-72,0,0,False),('P06',72,0,0,False),('P07',-72,.5,0,True),
 ('P07',72,.5,0,True),('P08',0,418,0,False),('P08',0,118,0,True)]
exporters.export(adapter.mirror('XZ'),str(CAD/'P09_mirror.step'))
for name,p in parts.items():
    assert len(p.solids().vals())==1 and p.val().isValid(),name
    exporters.export(p,str(CAD/(name+'.step')))
rows=[]
for stroke in (0,10,20,30,40):
    ass=cq.Assembly()
    solids=[]
    for i,(key,x,z,angle,moves) in enumerate(placements):
        s=parts[key].rotate((0,0,0),(0,0,1),angle).translate((x,0,z-stroke*moves))
        ass.add(s,name=f'{key}_{i}')
        solids.append((key,i,s,moves))
    for a,i,s,m in solids:
        for b,j,t,n in solids:
            if i>=j or m==n or {a,b}=={"V01","V02"}:continue
            vol=s.val().intersect(t.val()).Volume()
            if vol>0.01:rows.append([stroke,a,b,round(vol,3)])
    if stroke in (0,40):
        ass.save(str(CAD/f'assy_{stroke}mm.step'))
with (ROOT/'行程相交.csv').open('w') as f:
    writer=csv.writer(f);writer.writerow(['行程mm','活动或固定件A','件B','相交mm3']);writer.writerows(rows)
assert not rows,rows
