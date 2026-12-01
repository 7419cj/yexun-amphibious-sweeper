"""Generate the low-cost layout, in mm. +X is aft, +Z is up; XY plates start at z."""
from pathlib import Path
import csv
import cadquery as cq
from cadquery import exporters
root=Path(__file__).resolve().parent
out=root/'STL'
out.mkdir(exist_ok=True)
def block(l,w,h,x=0,y=0,z=0):
    return cq.Workplane('XY').box(l,w,h,centered=(True,True,False)).translate((x,y,z))
def disk(r,h,x=0,y=0,z=0):
    return cq.Workplane('XY').circle(r).extrude(h).translate((x,y,z))
def shell(l,w,h,t):
    return block(l,w,h).cut(block(l-2*t,w-2*t,h,0,0,t))
def hole_y(s,x,y,z,r,length):
    return s.cut(cq.Solid.makeCylinder(r,length,cq.Vector(x,y,z),cq.Vector(0,1,0)))
def railholes(s,positions):
    for x,y in positions:s=s.cut(disk(1.4,12,x,y,-2))
    return s
parts={}
# Ring and cross-members; open wheel bays and brush throat.
frame=block(223,229,3).cut(block(215,221,5,z=-1))
for y in (-75,75,-37,37):frame=frame.union(block(223,5,3,y=y))
for x in (-85,0,85):
    beam=block(6,229,3,x=x)
    if x==0:beam=beam.cut(block(8,66,5,z=-1))
    frame=frame.union(beam)
holes=[(x,y) for x in (-85,0,85) for y in (-75,75)]
frame=railholes(frame,holes)
# Tie slots along the inner rails for electronics, wiring and motor cradles.
for y in (-37,37):
    for x in (-69,-53,-12,12,43,60,72):frame=frame.cut(block(2,3,5,x,y,-1))
frame=frame.cut(block(9,65,6,-110,0,-1)).cut(block(8,65,6,-85,0,-1))
parts['01_chassis']=frame
# Four optional quadrants. Butt joints are bonded over strap plates after alignment.
parts['alt_splice']=block(22,5,2)
# Port/starboard hulls: integral partitions and dry mounting ears. Mirror counterpart.
tank=shell(194,35,65,1.8)
for x in (-32,32):tank=tank.union(block(1.8,32,63.2,x=x,z=1.8))
for x in (-85,0,85):
    ear=block(10,10,3,x,-21,0).cut(disk(1.4,5,x,-22,-1))
    tank=tank.union(ear)
parts['02_float_R']=tank
parts['02_float_L']=tank.mirror('XZ')
roof=block(194,35,3)
cap=disk(15.8,2)
for x in (-64,0,64):
    roof=roof.cut(disk(8,5,x,0,-1))
    groove=disk(11.2,1.1,x,0,2).cut(disk(9.3,1.2,x,0,2))
    roof=roof.cut(groove)
    for dx in (-9.6,9.6):
        for dy in (-9.6,9.6):
            roof=roof.union(disk(2.6,5,x+dx,dy,-4)).cut(disk(.8,5.5,x+dx,dy,-2))
for dx in (-9.6,9.6):
    for dy in (-9.6,9.6):cap=cap.cut(disk(1.1,4,dx,dy,-1))
parts.update({'03_float_roof':roof,'04_inspection_cap':cap})
# Tray with open rear, integral floor and guides.
tray=block(91,64,2)
for y in (-31,31):tray=tray.union(block(91,2,7,y=y))
for y in (-27,27):tray=tray.union(block(2,6,7,-44.5,y))
drawer=shell(85,59.4,24,1.4).cut(block(60,39,3,z=-.2))
drawer=drawer.cut(block(5,50,18,-42,0,4))
parts.update({'05_drawer_track':tray,'06_screen_drawer':drawer})
dry=shell(73,56,23,2)
for x in (-31,31):
    for y in (-23,23):
        dry=dry.union(disk(3.7,22,x,y,1)).cut(disk(.8,7,x,y,17))
lid=block(73,56,2)
for x in (-31,31):
    for y in (-23,23):lid=lid.cut(disk(1.1,4,x,y,-1))
parts.update({'07_dry_box':dry,'08_dry_lid':lid})
# Removable front brush yoke; bearings seated from outside, Ø3 shaft.
yoke=block(10,76,2,z=32)
for sy in (-1,1):
    y=sy*36
    cheek=block(28,4,34,0,y,0)
    cheek=hole_y(cheek,0,y-3,12,1.7,6)
    cheek=hole_y(cheek,0,y+(0 if sy>0 else -2),12,3.05,2)
    yoke=yoke.union(cheek)
yoke=yoke.cut(block(24,66,4,z=-1))
parts['09_brush_yoke']=yoke
core=cq.Workplane('XY').circle(4).circle(1.55).extrude(62)
for z in range(4,60,6):
    for ang in (0,60,120):
        bore=cq.Workplane('YZ').circle(.65).extrude(12,both=True).rotate((0,0,0),(0,0,1),ang+z*3)
        core=core.cut(bore.translate((0,0,z)))
parts['10_brush_core']=core
# Removable motor clamp and slotted feet for zip-tie mounting.
mount=block(30,20,2)
for y in (-7.1,7.1):mount=mount.union(block(22,2,10,y=y))
for x in (-9,9):
    for y in (-8.7,8.7):mount=mount.cut(block(3.2,1.6,4,x,y,-1))
parts['11_n20_cradle']=mount
flap=block(15,54,1.6)
flap=hole_y(flap.union(block(4,54,4,6,0)),6,-28,2,.55,56)
parts['12_floating_weir']=flap
guide=hole_y(block(18,62,1.6).union(block(4,62,4,-7,0)),-7,-32,2,.65,64)
parts['13_guide_vane']=guide
# Hinge carriers retained by adhesive, aligned on wire during cure.
for name,bore in [('weir',.55),('guide',.65)]:
    parts['14_hinge_'+name]=hole_y(block(8,4,6),0,-3,3,bore,6)
front=shell(56,82,41,1.6).rotate((0,0,0),(1,0,0),180).translate((0,0,41))
front=front.cut(block(5,66,22,-27,0,-1)).cut(block(5,66,32,27,0,-1))
parts['15_front_cover']=front
rear=block(3,78,35).cut(block(5,61,29,z=-1))
parts['16_rear_bezel']=rear
parts['17_window_frame']=block(18,3,15).cut(block(13,5,10,z=2.5))
dock=block(153,84,3)
for y in (-32,32):dock=dock.union(block(153,2,5,y=y,z=3))
parts['18_dock_bed']=dock
deck=block(147,62,2)
for y in (-30.8,30.8):
    deck=deck.union(block(147,1.6,6,y=y,z=1))
deck=deck.cut(block(122,6,4,z=-1))
# Four overhead keepers capture the drawer once its rim enters the tilting deck.
for x in (-58,-9):
    for sy in (-1,1):
        deck=deck.union(block(7,2,27.2,x,sy*31))
        deck=deck.union(block(7,5,1.6,x,sy*29.5,26.8))
parts['19_tilt_deck']=deck
# Nut shoe for standard M4 hex nut (7 mm across flats); captive beneath deck.
shoe=block(12,16,12)
hexagon=cq.Workplane('YZ').polygon(6,8.31).extrude(4).translate((-2,0,6))
shaft=cq.Solid.makeCylinder(2.3,14,cq.Vector(-7,0,6),cq.Vector(1,0,0))
shoe=shoe.cut(hexagon.union(block(4,7.25,7,0,0,6))).cut(shaft)
shoe=shoe.union(block(6,5.4,6,z=12)).union(block(51,9,2,-22,0,17))
parts['20_drawer_dog']=shoe.cut(disk(1.1,4,-45,0,16))
parts['21_drawer_tongue']=block(11,10,2).cut(disk(1.1,4,z=-1))
parts['22_pump_strap']=block(26,12,2).cut(block(3,8,4,-9,0,-1)).cut(block(3,8,4,9,0,-1))
parts['23_gap_coupon']=block(34,13,3)
for i,d in enumerate((1.6,2,2.2,2.4,3.0)):
    parts['23_gap_coupon']=parts['23_gap_coupon'].cut(disk(d/2,5,-12+i*6,0,-1))
# Glued during assembly, holes are aligned around a common 2 mm shaft.
parts['24_dock_hinge']=hole_y(block(10,10,8),0,-6,4,1.1,12)
parts['25_trunnion']=hole_y(block(10,5,8),0,-3,4,1.1,6)
parts['26_marker_plate']=block(61,61,1.2)
bearing=block(5,22,14)
bearing=bearing.cut(cq.Solid.makeCylinder(2.25,7,cq.Vector(-3.5,0,5),cq.Vector(1,0,0)))
parts['34_dock_screw_support']=bearing

# Removable mesh and purchased pumps are sized after measurement.
assembly=cq.Assembly()
# Stand-offs support the dry box across the side rails, clear of the intake.
bridge=block(10,79,3)
for y in (-37,37):
    bridge=bridge.cut(disk(1.15,5,0,y,-1))
for y in (-24.5,24.5):
    bridge=bridge.union(block(7,6,51,y=y,z=3))
parts['27_bridge']=bridge
for x in (-95,-67):
    for y in (-37,37):frame=frame.cut(disk(1.15,5,x,y,-1))
parts['01_chassis']=frame
places=[('27_bridge',-95,0,3),('27_bridge',-67,0,3),('01_chassis',0,0,0),('02_float_R',0,97,3),('02_float_L',0,-97,3),
        ('03_float_roof',0,97,68),('03_float_roof',0,-97,68),
        ('05_drawer_track',62,0,3),('06_screen_drawer',62,0,5),
        ('07_dry_box',-72,0,57),('08_dry_lid',-72,0,80),
        ('09_brush_yoke',0,0,3),('15_front_cover',-4,0,3),
        ('16_rear_bezel',110,0,3),('18_dock_bed',200,0,-17),('19_tilt_deck',200,0,3),('34_dock_screw_support',132,0,-11),('34_dock_screw_support',268,0,-11),('20_drawer_dog',151.5,0,-12)]
for y in (-97,97):
    for x in (-64,0,64):places.append(('04_inspection_cap',x,y,71))
motor_plate=block(26,44,2)
for y in (-18.5,19.5):
    motor_plate=motor_plate.cut(disk(1.15,4,0,y,-1))
for x in (-9,9):
    for y in (-8,8):motor_plate=motor_plate.cut(block(3.4,2,4,x,y,-1))
parts['28_motor_plate']=motor_plate
# Raise the unsealed N20 above the design waterline and transmit power by belt.
tower=block(24,28,2)
for x in (-11,11):
    tower=tower.union(block(2,28,56,x=x).cut(block(4,19,36,x=x,z=11)))
tower=tower.union(block(24,28,2,z=54))
for y in (-8,8):
    cheek=hole_y(block(16,4,12,y=y),0,y-3,7,1.7,6)
    recess=y+(0 if y>0 else -2)
    cheek=hole_y(cheek,0,recess,7,3.05,2)
    tower=tower.union(cheek)
parts['29_high_drive_tower']=tower
# Slip-on splash cover, roof uppermost in use; leave belt exit facing downward.
hood=shell(38,37,23,1.2).rotate((0,0,0),(1,0,0),180).translate((0,0,23))
hood=hood.cut(block(23,5,15,0,18,0))
parts['30_splash_hood']=hood
battery=shell(52,39,21,1.6)
bat_lid=block(52,39,1.8)
for x in (-21,21):
    for y in (-15,15):
        battery=battery.union(disk(3,20,x,y,.5)).cut(disk(.8,6,x,y,16))
        bat_lid=bat_lid.cut(disk(1.1,4,x,y,-1))
parts['31_battery_box']=battery
parts['32_battery_lid']=bat_lid
places.extend([('31_battery_box',-72,0,6),('32_battery_lid',-72,0,27)])

for side in (-1,1):
    for x in (-47.3,47.3):
        for y in (37,75):frame=frame.cut(disk(1.15,5,x,side*y,-1))
        key='28_motor_plate' if side>0 else '28_motor_plate_L'
        parts['28_motor_plate_L']=motor_plate.mirror('XZ')
        places.append((key,x,side*55.5,3))
        places.append(('29_high_drive_tower',x,side*51,5))
        assembly.add(mount,loc=cq.Location(cq.Vector(x,side*51,61),cq.Vector(0,0,1),side*90),
                     name=f'N20_cradle_{side}_{x}')
# Fifth N20 drives brush shaft via a separate belt; upper motor turned inwards.
brush_plate=block(26,27,2)
for y in (-10,10):
    brush_plate=brush_plate.cut(disk(1.15,4,0,y,-1))
    frame=frame.cut(disk(1.15,5,0,57+y,-1))
parts['33_brush_motor_plate']=brush_plate
places.extend([('33_brush_motor_plate',0,57,3),('29_high_drive_tower',0,57,5)])
assembly.add(mount,loc=cq.Location(cq.Vector(0,57,61),cq.Vector(0,0,1),-90),name='brush_motor_cradle')
parts['01_chassis']=frame
for i,(sx,sy) in enumerate(((-1,-1),(-1,1),(1,-1),(1,1)),1):
    parts[f'alt_quarter_{i}']=frame.intersect(block(111.5,114.5,5,55.75*sx,57.25*sy,-1))
# Cut these out of closed-cell foam; do not print solid plastic pontoons.
for sign in (-1,1):
    assembly.add(block(180,18,50,0,sign*123.5,3),name=f'foam_{sign}')
for i,(key,x,y,z) in enumerate(places):
    assembly.add(parts[key],loc=cq.Location(cq.Vector(x,y,z)),name=f'{key}_{i}')
assembly.save(str(root/'布局参考.step'))
with (root/'零件核查.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['file','X_mm','Y_mm','Z_mm','solid_volume_cm3','PETG_solid_g_at_1.27'])
    for name,s in parts.items():
        assert s.val().isValid() and len(s.solids().vals())==1,name
        b=s.val().BoundingBox();vol=s.val().Volume()/1000
        exporters.export(s,str(out/(name+'.stl')),tolerance=.08)
        w.writerow([name,*[round(v,2) for v in (b.xlen,b.ylen,b.zlen,vol,vol*1.27)]])
