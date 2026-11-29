"""Campus leaf sweeper. All coordinates in mm. Front is negative X."""
from pathlib import Path
import math
import cadquery as cq
import numpy as np
import csv, json
from bodywork import tank,outer_skin_volume
out = Path(__file__).resolve().parent
(out/"stl").mkdir(exist_ok=True)
a = cq.Assembly(name="Campus_sweeper")
parts = []
ink="#27343a"; tread="#202629"; alloy="#aeb8b6"; green="#efa950"; shell="#39474a"; blue="#526663"; ochre="#675c44"
def add(name,s,c,group="base"):
    if not s.isValid() or len(s.Solids())==0: raise ValueError("Invalid solid: "+name)
    rgb=tuple(int(c[i:i+2],16) for i in (1,3,5))
    a.add(s,name=name,color=cq.Color(*(v/255 for v in rgb)))
    parts.append((s,rgb,group))
def box(x,y,z,l,w,h,r=0):
    p=cq.Workplane("XY").box(l,w,h)
    if r:p=p.edges("|Z").fillet(r)
    return p.val().translate((x,y,z))
def cyl(x,y,z,r,l,axis=(0,0,1)):
    v=cq.Vector(*axis)
    return cq.Solid.makeCylinder(r,l,cq.Vector(x,y,z)-v*l/2,v)
def slope(x,y,z,l,w,h,angle):
    return box(0,0,0,l,w,h).rotate((0,0,0),(0,1,0),-angle).translate((x,y,z))
def ringbox(x,y,z,l,w,h,t,r):
    return box(x,y,z,l,w,h,r).cut(box(x,y,z+t,l-2*t,w-2*t,h,r-t))
# Thread profiles are represented by major or pilot diameters; hardware notes carry the fit.
def socket_screw(x,y,interface,shank=2.5,length=16,head=4.25,height=5,key=4):
    sh=cyl(x,y,interface-length/2,shank,length)
    cap=cyl(x,y,interface+height/2,head,height)
    keycut=cq.Workplane("XY",origin=(x,y,interface+height*.45)).polygon(6,key*2/math.sqrt(3)).extrude(height).val()
    return cap.fuse(sh).cut(keycut)
def hollow_tube(x,y,z,l,w,h,t):
    return box(x,y,z,l,w,h).cut(box(x,y,z,l-2*t,w+2,h-2*t))
wheel_x=(-282,664)
wheel_y=545
r=155
raw_tire=cq.Workplane(obj=cyl(0,0,0,r,93,(0,1,0))).edges().fillet(11).val()
grooves=[]
for j in range(32):
    for k in (-1,1):
        tooth=box(0,k*24,r,7,49,11).rotate((0,k*24,0),(0,k*24,1),k*22)
        grooves.append(tooth.rotate((0,0,0),(0,1,0),j*360/32))
tire=raw_tire.cut(cq.Compound.makeCompound(grooves)).cut(cyl(0,0,0,82,120,(0,1,0)))
# CNC faceplate in local XY, mapped onto the outside of the stationary steering fork.
def faceplate():
    part=cq.Workplane('XY').circle(119).extrude(3)
    for j in range(5):
        angle=j*72+45
        pocket=cq.Workplane('XY').center(88,0).slot2D(36,10,78).extrude(4).val().rotate((0,0,0),(0,0,1),angle)
        part=part.cut(pocket)
    for dx in (-18,18):
        for dz in (25,69):
            part=part.cut(cq.Workplane('XY').center(dx,dz).circle(2.75).extrude(4))
    return part.val()
plate=faceplate()

cq.exporters.export(cq.Workplane('XY').add(plate.Faces()).faces('>Z').wires(),str(out/'wheel_face.dxf'))
cq.exporters.export(plate,str(out/'wheel_face.step'))
for m,x in enumerate(wheel_x):
    for k in (-1,1):
        y=k*wheel_y;tag=f"{m}_{k}"
        add("rubber_tire_"+tag,tire.translate((x,y,r)),tread)
        add("traction_hub_"+tag,cyl(x,y,r,82,104,(0,1,0)),alloy)
        add("hub_cap_"+tag,cyl(x,y+k*54,r,48,8,(0,1,0)),ink)
        for q in (-1,1):
            arm=box(x,y+q*65,242,77,14,203,5)
            if q==k:
                for dx in (-18,18):
                    for dz in (25,69):
                        arm=arm.cut(cyl(x+dx,y+k*66,r+dz,2.1,12,(0,1,0)))
            add("steering_yoke_"+tag+str(q),arm,ink)
        face=plate.rotate((0,0,0),(1,0,0),90)
        if k>0:face=face.mirror("XZ")
        add("wheel_face_"+tag,face.translate((x,y+k*72,r)),"#4b5957")
        ring=cyl(x,y+k*75.3,r,113,.6,(0,1,0)).cut(cyl(x,y+k*75.3,r,109,2,(0,1,0)))
        add("wheel_rim_mark_"+tag,ring,"#cd995a")
        for dx in (-18,18):
            for dz in (25,69):
                add("wheel_screw_"+tag+str(dx)+str(dz),cyl(x+dx,y+k*77,r+dz,4.75,4,(0,1,0)),ink)
        add("yoke_bridge_"+tag,box(x,y,345,95,143,19,9),alloy)
        add("slewing_bearing_"+tag,cyl(x,y,366,69,23),ink)
        add("steer_drive_rotary_feed_"+tag,cyl(x,y,401,47,48),blue)
        add("wheel_mount_"+tag,box(x,k*(494 if m else 445),381,99,160 if m else 258,10,4).cut(cyl(x,y,381,49,14)),alloy)
for i,k in enumerate((-1,1)):
    y=332*k
    add(f"rail_{i}",box(0,y,364,1740,56,66).cut(box(635,y,385,802,80,164)),ink)
    by=k*447
    add(f"brush_arm_{i}",box(-785,k*430,155,285,58,40),alloy)
    add(f"brush_motor_{i}",cyl(-890,by,124,58,145),blue)
    add(f"side_disk_{i}",cyl(-890,by,64,137,22),ink)
    for j in range(18):
        ang=360*j/18
        bundle=[]
        for strand in range(7):
            # Each strand below represents a tuft of filaments fixed in the nylon carrier.
            off=(strand-3)*2.7
            start=cq.Vector(118,off,55);end=cq.Vector(236-abs(strand-3)*2,off*2.35+15,2.3)
            axis=end-start
            bundle.append(cq.Solid.makeCone(2.45,1.65,axis.Length,start,axis))
        s=cq.Compound.makeCompound(bundle).rotate((0,0,0),(0,0,1),ang).translate((-890,by,0))
        add(f"side_tuft_{i}_{j}",s,"#444b46")
for i,x in enumerate((-780,40,770)):
    add(f"crossmember_{i}",box(x,0,267 if x==770 else 329,58,713,40),ink)
for kk in (-1,1):
    add("lower_rear_rail"+str(kk),box(546,kk*332,260,649,56,68),ink)
    add("rear_wheel_outrigger"+str(kk),box(664,kk*389,270,92,138,44),alloy)
    add("rear_rail_drop"+str(kk),box(214,kk*332,310,42,56,133),ink)
    add("rear_wheel_mount_riser"+str(kk),box(664,kk*439,329,92,28,90),alloy)
add("pickup_drum",cyl(-700,0,138,95,730,(0,1,0)),ink)
for i in range(12):
    s=box(115,0,0,44,725,12).rotate((0,0,0),(0,1,0),30*i).translate((-700,0,138))
    add(f"roller_strip_{i}",s,"#4a504c")
add("roller_gearmotor",cyl(-700,402,138,64,76,(0,1,0)),blue)
add("roller_encoder",cyl(-700,448,138,38,16,(0,1,0)),ochre)


# Curb-side vacuum pod. Bottom slot -> two hollow ducts -> debris chamber
# -> perforated partition -> clean plenum -> top-mounted fan.
def duct(x,y,z,l,w,h,t,along):
    dx,dy,dz=(2,-2*t,-2*t) if along=="x" else (-2*t,-2*t,2)
    return box(x,y,z,l,w,h).cut(box(x,y,z,l+dx,w+dy,h+dz))
sy=-541
# Smooth loft from the curb slot; a swept hollow elbow retains equal bore.
def transition(w1,b1,w2,b2):
    return (cq.Workplane("XY",origin=(-598,sy,28)).rect(w1,b1)
            .workplane(offset=106).rect(w2,b2).loft().val())
add("slot_transition",transition(32,156,56,90).cut(transition(26,150,50,84)),blue)
add("straight_riser",duct(-598,sy,284,56,90,300,3,"z"),blue)
def bend(dx,dy):
    wire=cq.Workplane("XY",origin=(-598,sy,434)).rect(dx,dy).val()
    return cq.Solid.revolve(wire,[],90,(-488,sy,434),(-488,sy+1,434))
add("swept_elbow_R110",bend(56,90).cut(bend(50,84)),blue)
add("transfer_to_basket",duct(-374.5,sy,544,227,90,56,3,"x"),blue)
def tube(a,b,ro,ri):
    va,vb=cq.Vector(*a),cq.Vector(*b);d=vb-va
    return cq.Solid.makeCylinder(ro,d.Length,va,d).cut(cq.Solid.makeCylinder(ri,d.Length,va,d))
def hose(name,pts,ro,ri):
    for k,(a1,b1) in enumerate(zip(pts,pts[1:])):
        add(name+str(k),tube(a1,b1,ro,ri),blue)
        if k:
            add(name+"joint"+str(k),cq.Solid.makeSphere(ro,cq.Vector(*a1),angleDegrees1=-90).cut(cq.Solid.makeSphere(ri,cq.Vector(*a1),angleDegrees1=-90)),blue)
# Short transition between the rectangular pickup trunk and the round flexible duct.
adapter=(cq.Workplane("YZ",origin=(-261,sy,544)).rect(90,56).workplane(offset=75).circle(40).loft()
         .cut(cq.Workplane("YZ",origin=(-261,sy,544)).rect(84,50).workplane(offset=75).circle(37).loft()))
add("pickup_adapter",adapter.val(),blue)
hose("debris_feed",[(-186,sy,544),(80,-480,620),(178,-333,670),(262,-333,670)],40,37)
hose("screened_return",[(262,-333,760),(173,-333,760),(85,-492,800),(-5,-512,832)],32,28)
add("centrifugal_blower_package",box(-100,-516,838,190,123,118,16),ink)
add("blower_discharge",tube((-100,-516,892),(-100,-516,946),35,31),alloy)
# Rising conveyor bridging from pickup to the lip of the removable bin.
angle=38; co=math.cos(math.radians(angle)); si=math.sin(math.radians(angle))
cx=-159; cz=535
def beltblank(radius,width):
    return cq.Workplane("XZ").slot2D(1100+2*radius,2*radius).extrude(width/2,both=True).val()
belt=beltblank(38,552).cut(beltblank(34,560)).rotate((0,0,0),(0,1,0),-angle).translate((cx,0,cz))
add("incline_belt",belt,ink)
for i in range(17):
    d=-540+67*i
    add(f"belt_flight_{i}",slope(cx+d*co-59*si,0,cz+d*si+59*co,12,542,45,angle),green)
for i,k in enumerate((-1,1)):
    add(f"conveyor_cheek_{i}",slope(cx,k*295,cz+15,1160,22,125,angle),alloy)
for i,d in enumerate((-550,550)):
    add(f"belt_pulley_{i}",cyl(cx+d*co,0,cz+d*si,34,615,(0,1,0)),blue)
add("belt_motor",cyl(cx+550*co,350,cz+550*si,67,105,(0,1,0)),blue)
add("battery_48V",box(-185,0,194,472,396,112,14),blue)
add("pack_tray",box(-185,0,126,496,423,8,5),alloy)
for kk in (-1,1):
    add("tray_hanger"+str(kk),box(-194,kk*303,226.25,52,8,193.5),alloy)
    add("tray_foot"+str(kk),box(-194,kk*259,126,52,94,7),alloy)
# The distribution box sits above the frame and outboard of the conveyor.
ex,ey=-26,463
elec=box(ex,ey,693,324,152,126,12).cut(box(ex,ey,701,314,142,131,8))
for xx in (-146,-114):
    elec=elec.cut(cyl(xx,470,632,7,18))
    add(f"power_gland_{xx}",cyl(xx,470,628,9,7).fuse(cyl(xx,470,634,6.8,8)).cut(cyl(xx,470,630,4.3,20)),alloy)
g=box(ex,ey,757,322,150,2,11).cut(box(ex,ey,757,312,140,6,8))
cap=rounded_elec=cq.Workplane("XY").box(324,152,8).edges().fillet(3).val().translate((ex,ey,762))
for xx in (-171,119):
    for y in (402,524):
        elec=elec.fuse(cyl(xx,y,695.75,7,120.5)).cut(cyl(xx,y,750,1.65,16))
        cap=cap.cut(cyl(xx,y,762,2.3,14));g=g.cut(cyl(xx,y,757,2.3,6))
        add(f"power_cover_screw_{xx}_{y}",socket_screw(xx,y,766,2,22,3.5,4,3),alloy)
add("power_housing",elec,"#536b68");add("power_seal",g,tread);add("power_cover",cap,alloy)
# Electrical components keep envelope geometry until supplier footprints are fixed.
mounting_plate=box(ex,ey,638,275,113,5,4)
for xx in (-146,-114):
    mounting_plate=mounting_plate.cut(cyl(xx,470,638,8,12))
add("power_mounting_plate",mounting_plate,alloy)
add("power_contactor_envelope",box(-57,ey,665.5,67,58,50,5),ink)
for xx in (-76,-38):
    add("power_stud_"+str(xx),cyl(xx,ey,695,5,9),alloy)
add("power_fuse_envelope",box(9,ey,656.5,48,40,32,3),blue)
add("power_driver_envelope",box(73,455,656.5,53,62,32,3),ink)
for xx in (54,60,66,72,78,84,90):
    add("power_driver_fin_"+str(xx),box(xx,455,676.5,2,58,8),alloy)
add("power_current_sensor",box(-113,439,656.5,35,28,32,2).cut(cyl(-113,439,660,6,41,(1,0,0))),blue)
add("power_terminal_strip",box(46,506,647.5,74,16,14,1.5),ink)
for xx in (20,33,46,59,72):add("power_terminal_head_"+str(xx),cyl(xx,506,656,3,3),alloy)
for xx in (-85,65):
    add(f"power_shelf_leg_{xx}",box(xx,342,504,22,22,214),alloy)
    add(f"power_shelf_cross_{xx}",box(xx,427,620.5,28,192,19),alloy)
leafbox=ringbox(588,0,560,648,780,510,14,38)
for z,rr in [(670,37),(760,28)]:leafbox=leafbox.cut(cyl(271,-333,z,rr,35,(1,0,0)))
leafbox=leafbox.cut(box(909,35,584,48,476,382))
for end in (-1,1):
    leafbox=leafbox.cut(cyl(911,36+end*239,409,11.1,16,(0,1,0)))
for xx in (534,621,708,795,842):
    leafbox=leafbox.cut(box(xx,389,579,43,32,360))
leafbox=leafbox.cut(box(600,0,314,506,328,34,6))
floor_grate=box(600,0,321,527,349,4,8)
for j in range(52):floor_grate=floor_grate.cut(box(355+9.6*j,0,321,5,305,9))
screen_bolts=[(xx,yy) for xx in (343,857) for yy in (-112,112)]+[(xx,yy) for xx in (432,768) for yy in (-169,169)]
for xx,yy in screen_bolts:
    floor_grate=floor_grate.cut(cyl(xx,yy,321,2.75,12))
    leafbox=leafbox.cut(cyl(xx,yy,311,2.75,28))
flat=floor_grate.translate((-600,0,-319))
cq.exporters.export(cq.Workplane('XY').add(flat.Faces()).faces('>Z').wires(),str(out/'gill_floor.dxf'))
cq.exporters.export(flat,str(out/'gill_floor.step'))
add("washthrough_floor_screen",floor_grate,alloy,"bin")
add("bin",leafbox,shell,"bin")
# Right-hand gill panel drains outward, along a louvred free-flooding fairing.
screenplate=box(678.5,370,579,382,5,372)
for jj in range(33):
    screenplate=screenplate.cut(box(499+jj*11,370,579,5,14,348))
# Guides capture the screen edges; screen withdraws vertically through the bin rim.
for xx,h in ((483.5,1),(873.5,-1)):
    add("screen_guide_spacer"+str(h),box(xx,371,579,7,10,372),alloy,"bin")
    add("screen_guide_return"+str(h),box(xx+h*3,366,579,13,2,372),alloy,"bin")
rim_seal=box(680,374.25,579,378,3.5,371).cut(box(680,374.25,579,372,6,362))
add("side_grille_seal",rim_seal,tread,"bin")
for xx in (526,848):
    add("screen_rest_"+str(xx),box(xx,371,389,20,10,8),alloy,"bin")
for xx,yy in screen_bolts:
    nut=cq.Workplane("XY",origin=(xx,yy,301)).polygon(6,8/math.cos(math.pi/6)).extrude(4).val().cut(cyl(xx,yy,303,2.51,8))
    add("floor_nut_"+str(xx)+"_"+str(yy),nut,alloy,"bin")
    add("floor_fastener_"+str(xx)+"_"+str(yy),socket_screw(xx,yy,323,2.5,22),alloy,"bin")
add("gill_screen_5mm",screenplate,alloy,"bin")
# Hinge turns inward so the gate remains inside the removable bin during docking.
# Documented 520 kg reference pose: lip at 8 mm below the calculated water surface.
gate_len=300; ang=math.degrees(math.asin((621.58-8-409)/gate_len))-90
def gate_pose(sh):
    return sh.rotate((911,0,409),(911,1,409),ang)
gate=box(911,36,559,6,452,300).cut(cyl(911,36,409,7.15,475,(0,1,0)))
add("inlet_float_weir",gate_pose(gate),"#434c46","bin")
for ey in (-175,175):
    # Two buoyant side pads leave the centre of the collection lip unobstructed.
    flo=cyl(886,36+ey,673,25,74,(0,1,0))
    add(f"weir_side_float_{ey}",gate_pose(flo),"#cd995a","bin")
for side in (-1,1):
    yy=36+side*229
    cheek=(cq.Workplane("XZ",origin=(0,yy,0)).polyline([(618,397),(894,397),(894,700),(618,700)]).close().extrude(1.5,both=True).val())
    add(f"inlet_cheek_{side}",cheek,alloy,"bin")
    for xx in (650,857):
        add(f"inlet_cheek_foot_{side}_{xx}",box(xx,yy,358,30,3,78),alloy,"bin")
for end in (-1,1):
    yy=36+end*239
    add("weir_bushing_"+str(end),cyl(911,yy,409,11,15,(0,1,0)).cut(cyl(911,yy,409,7.15,20,(0,1,0))),alloy,"bin")
add("weir_pivot",cyl(911,36,409,7,494,(0,1,0)),alloy,"bin")


add("dual_bay_partition",box(588,-267,563,618,7,493),alloy,"bin")
screen=box(326,-325,757,3,94,99)
for j in range(9):screen=screen.cut(box(326,-325,718+j*10,9,84,5))
add("return_screen",screen,alloy,"bin")
for z in (705,809):add("screen_baffle_h"+str(z),box(303,-325,z,50,98,3),alloy,"bin")
for yy in (-374,-276):add("screen_baffle_v"+str(yy),box(303,yy,757,50,3,104),alloy,"bin")
add("bin_vacuum_fixed_roof",box(588,-328,825,650,129,5),alloy)
for k in (-1,1):
    add("receiver_roller_track"+str(k),box(610,k*267,296,697,38,16,4),alloy)
    add("bin_pull_stud"+str(k),cyl(927,k*265,442,15,55,(0,1,0)),alloy,"bin")
    add("draw_stud_bracket"+str(k),box(916,k*265,442,26,19,63,4),ink,"bin")

add("bin_rim",box(588,0,811,660,792,22,40).cut(box(588,0,811,616,748,40,24)),green,"bin")
add("bin_handle",box(921,0,723,27,245,33,10),ink,"bin")
def rounded_cover(x,y,z,l,w,h,r):
    return cq.Workplane("XY").box(l,w,h).edges().fillet(r).val().translate((x,y,z))
add("vehicle_fixed_bin_cover",rounded_cover(697,0,851,428,784,43,17),shell)
add("lid_grip",rounded_cover(779,0,878,45,228,17,7),ink)
for k in (-1,1):
    add("lid_hinge_"+str(k),cyl(898,k*240,847,16,82,(0,1,0)),alloy)
    add("guard_mount_"+str(k),box(-765,k*404,237,66,30,74),ink)
    add("brush_cap_"+str(k),rounded_cover(-890,k*447,207,127,126,35,13),shell)
add("front_guard",rounded_cover(-780,0,272,126,839,56,21),shell)
add("guard_visibility_strip",rounded_cover(-845,0,270,9,645,10,4),green)
# Transverse sections of the service cowl. Roof and shoulders share a soft radius.
# x, half-width, upper surface height, lower edge
stations=[(-907,452,405,214),(-854,500,445,224),(-710,564,575,218),
          (-490,624,730,222),(-255,653,903,222),(-40,665,1034,238),
          (170,661,1136,259),(330,650,1161,266),(560,635,1141,258),
          (790,596,1091,242),(935,543,1039,248),(975,506,997,278)]
def section(x,w,z,base,t=0):
    w-=t;z-=t
    # A tangent-continuous path at each shoulder; open bottom comes from hollowing.
    wp=cq.Workplane("YZ",origin=(x,0,0)).moveTo(-w+35,base)
    wp=wp.lineTo(-w,base+52).lineTo(-w,z-116)
    wp=wp.bezier([(-w,z-51),(-w+41,z-15),(-w+107,z-10)],includeCurrent=True)
    wp=wp.bezier([(-w+202,z-2),(-120,z),(0,z)],includeCurrent=True)
    wp=wp.bezier([(120,z),(w-202,z-2),(w-107,z-10)],includeCurrent=True)
    wp=wp.bezier([(w-41,z-15),(w,z-51),(w,z-116)],includeCurrent=True)
    return wp.lineTo(w,base+52).lineTo(w-35,base).close().val()
def loft(seq,t=0):
    return cq.Solid.makeLoft([section(x,w,z,base if not t else base-30,t) for x,w,z,base in seq],False)
outer=loft(stations)
inner_st=[(x+ (8 if i==0 else -8 if i==len(stations)-1 else 0),w,z,bt) for i,(x,w,z,bt) in enumerate(stations)]
body=outer.cut(loft(inner_st,8))
# All dimensional inputs are mm. A tapered deck neatly covers two spaced load stations.
def shear_web(bx,sign,dx):
    profile=[(440,686),(762,686),(762,665),(440,563)]
    wall=(cq.Workplane('YZ',origin=(bx+dx-3,0,0)).polyline(profile).close().extrude(6).val())
    return wall if sign>0 else wall.mirror('XZ')
def saddle_envelope():
    # Smooth transverse curve, with a pointed lead-in and run-out buried in the pontoon shoulder.
    sections=[(-780,783,787),(-686,705,737),(-572,530,680),(-465,399,749),
              (-325,425,777),(-115,425,807),(175,465,832),(410,492,826),
              (560,516,814),(666,615,802),(740,727,787),(778,793,781)]
    wires=[]
    for x,yi,zi in sections:
        yo=840;zo=825;span=yo-yi
        wp=cq.Workplane('YZ',origin=(x,0,0)).moveTo(yi,zi)
        wp=wp.bezier([(yi+span*.31,zi+4),(yo-span*.31,zo+2),(yo,zo)],includeCurrent=True)
        wires.append(wp.lineTo(yo,492).lineTo(yi,492).close().val())
    return cq.Solid.makeLoft(wires,False)

for bx in (-390,550):
    for sign in (-1,1):
        body=body.cut(box(bx,sign*602,710,94,360,62))
        for dx in (-29,29):
            web=shear_web(bx,sign,dx)
            # Clearance relief in the removable cowl for the new tapered cheeks.
            relief=(cq.Workplane("YZ",origin=(bx+dx-6,0,0)).polyline([(435,691),(768,691),(768,661),(435,556)]).close().extrude(12).val())
            body=body.cut(relief if sign>0 else relief.mirror("XZ"))
for x in wheel_x:
    for k in (-1,1):body=body.cut(cyl(x,k*605,155,246,307,(0,1,0)))
# Screened exhaust through the upper shell above the vacuum pod.
for i in range(6):body=body.cut(box(4+i*21,-535,992,12,102,330,4))
front=body.intersect(box(-788,0,700,2268,2000,1500))
rear=body.intersect(box(1171,0,700,1630,2000,1500))
envelope=outer_skin_volume()
bonnet_clear=envelope.translate((0,0,1.8))
front=front.cut(bonnet_clear)
rear=rear.cut(bonnet_clear)
front=front.cut(cyl(220,0,1157,76.1,55.2))
add("bonnet_front",front,"#37494b","hood")
rear=rear.intersect(box(0,0,1245,2600,1900,830))
rear=rear.cut(rounded_cover(814,0,1099,43.2,242.2,34.2,13)).cut(cyl(555,-424,1128,36.1,20.3)).cut(cyl(555,-424,1146,25.1,22.3))
rear=rear.cut(box(973,-590,757,21,273,273,8))
add("bonnet_rear",rear,"#52605c","hood")
# Thin contrasting reveal follows body curvature around the nose and rear.
accent=outer.cut(loft(stations,2)).intersect(box(0,0,316,2100,2000,11))
for x in wheel_x:
    for k in (-1,1):accent=accent.cut(cyl(x,k*605,155,248,307,(0,1,0)))
add("scanner_pedestal",cyl(220,0,1157,76,55),ink,"hood")
add("scanner_band",cyl(220,0,1190,64,23),"#263435","hood")
add("scanner_cap",cyl(220,0,1207,65,11),alloy,"hood")
add("rear_pull_handle",rounded_cover(814,0,1099,43,242,34,13),ink,"hood")
add("stop_bezel",cyl(555,-424,1128,36,20),ink,"hood")
add("emergency_stop",cyl(555,-424,1146,25,22),"#d55736","hood")
# Front vision island and sealed front/side ultrasonic transducer housings.
camera_bridge=rounded_cover(-1211,0,391,30,355,71,10).cut(envelope)
camera_bridge=camera_bridge.cut(cyl(-1221,0,391,19,40,(1,0,0)))
add("bow_vision_island",camera_bridge,ink)
add("bow_camera_bezel",cyl(-1231,0,391,27,10,(1,0,0)),alloy)
add("bow_camera_glass",cyl(-1238,0,391,21,4,(1,0,0)),"#203d52")
for k in (-1,1):
    add("bow_sonar_body_"+str(k),cyl(-1214,k*400,388,14,18,(1,0,0)),ink)
    add("bow_sonar_bezel_"+str(k),cyl(-1223.5,k*400,388,20,3,(1,0,0)).cut(cyl(-1223,k*400,388,14,9,(1,0,0))),alloy)
# Floating low front deck conceals the full brush sweep from above and the sides.
def deckform(w,l,h,r,edge,z):
    v=cq.Workplane("XY").box(l,w,h).edges("|Z").fillet(r).edges(">Z").fillet(edge).val()
    return v.translate((-891,0,z))
deck=deckform(1450,565,188,118,66,158).cut(deckform(1434,549,206,110,58,141))
add("floating_front_deck",deck,"#37494b","hood")
skirt=box(-891,0,63,566,1452,82,118).cut(box(-891,0,63,550,1436,100,110))
# A broad, raised forward lip gives leaf litter clearance.
skirt=skirt.cut(box(-1170,0,33,80,1060,53,13))
add("segmented_rubber_bumper",skirt,"#202629","hood")
add("deck_amber_marker",rounded_cover(-1175,0,144,8,548,9,3),"#ed9c46","hood")
for kk in (-1,1):
    pass  # Enclosed inductive receiver replaces all conductive charging pads.
    add("dock_locator_"+str(kk),cyl(968,kk*444,492,20,35,(1,0,0)),alloy)
add("bin_latch_envelope",box(895,417,415,72,40,68,6),ink)
# Vented outer body, closed buoyancy inserts. Only the latter enter the displacement model.
inner_wall=cq.Solid.makeSolid(min(envelope.shell([], -2.2).Shells(),key=lambda sh:sh.BoundingBox().ylen))
skin=envelope.cut(box(-54,0,147,2180,2168,170,110)).cut(inner_wall)
skin=skin.cut(box(-1115,0,194,570,1470,138,80))
print("Shell blank",len(skin.Solids()),flush=True)
skin=skin.cut(outer.translate((0,0,-2)))
skin=skin.cut(box(1018,0,575,240,1470,660,18))
print("Deck opening",len(skin.Solids()),flush=True)
skin=skin.cut(cyl(-1210,0,391,18.5,66,(1,0,0)))
for k in (-1,1):
    skin=skin.cut(cyl(-1206,k*400,388,14.25,60,(1,0,0)))
    skin=skin.cut(cyl(-1160,k*674,355,97,260,(1,0,0)))
    for xx in (-912,-862,-812):
        skin=skin.cut(box(xx,k*1130,397,26,28,121,7))
    for xx in (-780,-737,-694):
        skin=skin.cut(box(xx,k*1130,735,22,32,58,6))
    skin=skin.cut(cyl(587,k*1130,687,14.25,26,(0,1,0)))
# Conformal anodised front rail, camera/sonar openings and removable intake screens.
front_band=envelope.translate((-3,0,0)).cut(envelope)
mask=cq.Workplane("YZ",origin=(-1260,0,398)).slot2D(1300,82).extrude(160).val()
band=front_band.intersect(mask).cut(camera_bridge)
for sign in (-1,1):
    band=band.cut(cyl(-1214,sign*400,388,20.2,55,(1,0,0)))
    patch=box(-1211,sign*520,414,30,151,7)
    insert=band.intersect(patch)
    add(f"bow_reflector_{sign}",insert,"#efa950")
    band=band.cut(patch)
add("bow_trim",band,ink)
for sign in (-1,1):
    yc=sign*674
    layer=envelope.cut(envelope.translate((7,0,0)))
    disk=layer.intersect(cyl(-1160,yc,355,96.8,260,(1,0,0)))
    inner_grid=cyl(-1160,yc,355,88,270,(1,0,0))
    grid=disk.cut(inner_grid)
    for off in (-60,-40,-20,0,20,40,60):
        grid=grid.fuse(disk.intersect(box(-1160,yc,355+off,250,201,5)))
    add(f"bow_intake_grid_{sign}",grid,ink)
# Two removal paths down to the original independent gasketed cell lids.
for k in (-1,1):
    y=k*934
    cut=box(35,y,875,1318,222,113,26);hatch=skin.intersect(box(35,y,875,1314,218,113,24))
    skin=skin.cut(cut)
    # An internal return flange under the flush cover carries the screws and perimeter.
    ledge=envelope.cut(envelope.translate((0,0,-8))).cut(envelope.cut(envelope.translate((0,0,-2.5))))
    ledge=ledge.intersect(box(35,y,865,1342,246,72,32)).cut(box(35,y,865,1282,186,80,18))
    for xx in (-542,28,613):
        for ey in (-99,99):
            fy=y+ey
            hatch=hatch.cut(cyl(xx,fy,864,2.75,20));ledge=ledge.cut(cyl(xx,fy,862,2.1,22))
            top=envelope.intersect(cyl(xx,fy,850,.10,75)).BoundingBox().zmax
            add(f"deck_fastener_{k}_{xx}_{ey}",socket_screw(xx,fy,top,2.5,9,4.25,2.7,3),ink)
    add(f"flush_service_panel_{k}",hatch,"#829995","hood")
    add(f"panel_landing_{k}",ledge,alloy)
sealed_outer=tank(0);sealed_inner=tank(5)
for k in (-1,1):
    y=k*934;solid=sealed_outer.translate((0,y,0));cavity=sealed_inner.translate((0,y,0))
    walls=solid.cut(cavity)
    for xx in (-520,-53,562):
        walls=walls.cut(cyl(xx,y,808,53,16))
        gasket=cyl(xx,y,811.5,66,3).cut(cyl(xx,y,811.5,53,8))
        lid=cyl(xx,y,816.5,66,7)
        for i in range(6):
            aa=i*math.tau/6;sx=xx+60*math.cos(aa);sy=y+60*math.sin(aa)
            walls=walls.cut(cyl(sx,sy,808,2.1,15));hole=cyl(sx,sy,815,2.75,22)
            gasket=gasket.cut(hole);lid=lid.cut(hole)
            add(f"sealed_cap_bolt_{k}_{xx}_{i}",socket_screw(sx,sy,820,2.5,15),alloy)
        add(f"cell_gasket_{k}_{xx}",gasket,tread);add(f"cell_cap_{k}_{xx}",lid,alloy)
        # Passive probe envelope at the bottom of each cell; harness terminations await detailed routing.
        add(f"cell_probe_{k}_{xx}",box(xx,y,232,32,25,30,3),blue)
    add(f"internal_tank_{k}",walls,"#aeb8b6")
    for bx in (-390,310):
        add(f"cell_bulkhead_{k}_{bx}",cavity.intersect(box(bx,y,520,6,400,640)),alloy)
    collar=cavity.intersect(box(550,y,520,6,400,640))
    collar=collar.cut(box(550,y,515,14,218,400)).cut(cyl(562,y,800,83,175))
    add(f"cell_aft_ring_{k}",collar,alloy)
    for bx,bz in ((-390,364),(550,260)):
        tag=f"_{k}_{bx}"
        add("chassis_shelf"+tag,box(bx,k*400,bz,80,80,20),alloy)
        add("welded_upright"+tag,box(bx,k*422,(bz+10+734)/2,80,36,734-bz-10),alloy)
        add("float_crossarm"+tag,hollow_tube(bx,k*601,710,80,322,48,5),alloy)
        add("hull_load_spreader"+tag,box(bx,k*765,710,155,6,112,2),alloy)
        for ix in (-29,29):add(f"gusset{tag}_{ix}",shear_web(bx,k,ix),alloy)
        for xx in (bx-22,bx+22):
            yyfast=k*718
            top=envelope.intersect(cyl(xx,yyfast,803,.1,200)).BoundingBox().zmax
            base=box(xx,yyfast,(734+top-2.2)/2,20,24,top-2.2-734,3)
            base=base.cut(cyl(xx,yyfast,top-4,2.5,23))
            skin=skin.cut(cyl(xx,yyfast,top,3.3,18))
            add(f"deck_standoff_{k}_{xx}",base,alloy)
            add(f"deck_mount_M6_{k}_{xx}",socket_screw(xx,yyfast,top,3,14,5,3.2,4),ink)
    add(f"side_tie_{k}",box(80,k*735,710,860,36,40).cut(box(80,k*735,710,864,28,32)),alloy)
    add(f"outer_body_rubrail_{k}",rounded_cover(-45,k*1136.5,461,1820,13,46,5),tread)
    add(f"outer_sonar_{k}",cyl(587,k*1125,687,14,23,(0,1,0)),ink)
    add(f"outer_sonar_ring_{k}",cyl(587,k*1132,687,20,4,(0,1,0)).cut(cyl(587,k*1132,687,14,9,(0,1,0))),alloy)
    yy=988*k
    # reference envelopes for ducted water thrusters, not vendor manufacturing geometry.
    sh=cy0=cyl(-754,yy,410,88,190,(1,0,0)).cut(cyl(-754,yy,410,78,200,(1,0,0)))
    # mount below inboard shoulder, clear of skimming inlet, above road datum
    sh=sh.translate((0,-k*314,-55))
    add("guarded_water_thruster_"+str(k),sh,ink)
    add("thruster_lug_"+str(k),box(-754,k*759,359,87,18,35,3).cut(sh),alloy)
    add("thruster_stator_"+str(k),cyl(-754,yy-k*314,355,26,116,(1,0,0)),blue)
    for j in range(5):
        bl=box(0,46,0,12,64,13).rotate((0,0,0),(1,0,0),72*j).translate((-750,yy-k*314,355))
        add("water_prop_"+str(k)+str(j),bl,green)
    for end in (-1,1):
        for z in (-42,-20,0,20,42):
            add("thruster_grid"+str(k)+str(end)+str(z),box(-754+end*88,yy-k*314,355+z,4,2*math.sqrt(76**2-z**2),5),alloy)
add("continuous_body_skin",skin,"#829995","hood")
for zz,rr in [(670,37),(760,28)]:
    add("air_isolation_valve"+str(zz),cyl(207,-333,zz,rr+7,22,(1,0,0)).cut(cyl(207,-333,zz,rr,25,(1,0,0))),ink)
    add("air_valve_actuator"+str(zz),box(207,-391,zz,43,55,42,6),blue)
add("water_level_probe",box(941,299,531,26,26,178,3),blue)
pack=box(-185,0,191,492,416,122,14).cut(box(-185,0,199,482,406,128,10))
for xx in (-146,-114):
    pack=pack.cut(cyl(xx,206,190,7,18,(0,1,0)))
    add(f"pack_gland_{xx}",cyl(xx,206,190,6.8,8,(0,1,0)).fuse(cyl(xx,213,190,9,6,(0,1,0))).cut(cyl(xx,208,190,4.2,22,(0,1,0))),alloy)
    # A routed cable centreline; no pinout or conduit installation claim is made.
    nodes=[(xx,216,190),(xx,260,190),(xx,375,210),(xx,444,238),(xx,470,307),(xx,470,425),(xx,470,570),(xx,470,640)]
    path=cq.Edge.makeSpline([cq.Vector(*pt) for pt in nodes],tangents=[cq.Vector(0,1,0),cq.Vector(0,0,1)])
    profile=cq.Wire.makeCircle(4.1,cq.Vector(*nodes[0]),cq.Vector(0,1,0))
    add(f"power_feed_{xx}",cq.Solid.sweep(profile,[],path),"#b27740" if xx==-146 else ink)
add("sealed_pack_enclosure",pack,ink)
pack_lid=box(-185,0,257,492,448,6,14)
pack_seal=box(-185,0,253,490,414,2,13).cut(box(-185,0,253,482,406,5,9))
for k in (-1,1):
    flange=box(-185,k*216,249,452,16,6,2)
    for xx in (-385,-252,-120,15):
        yy=k*216
        flange=flange.cut(cyl(xx,yy,249,1.65,12))
        pack_lid=pack_lid.cut(cyl(xx,yy,257,2.3,12))
        add(f"pack_cover_fastener_{xx}_{yy}",socket_screw(xx,yy,260,2,14,3.5,4,3),alloy)
    add(f"pack_lid_flange_{k}",flange,ink)
add("pack_cover",pack_lid,alloy)
add("pack_cover_seal",pack_seal,tread)
# Serviceable navigation enclosure. Local assembly with four lid screws and corner bosses.
nx=520;zz=1184
for xx in (465,575):
    for yy in (-43,43):
        leg=cyl(xx,yy,1137,9,94).cut(outer)
        add(f"nav_mount_{xx}_{yy}",leg,ink)
nav=box(nx,0,1218,186,124,68,12).cut(box(nx,0,1226,174,112,73,8))
for xx in (427,613):
    nav=nav.cut(cyl(xx,0,1217,14.25,20,(1,0,0)))
nav=nav.cut(cyl(nx,-62,1205,6.4,20,(0,1,0)))
seal=box(nx,0,1253,183,121,2,11).cut(box(nx,0,1253,170,108,5,7))
lid=rounded_cover(nx,0,1259,186,124,10,4)
pcb=box(nx,0,1201,120,68,1.6,3)
for dx in (-49,49):
    for yy in (-25,25):
        x=nx+dx
        pcb=pcb.cut(cyl(x,yy,1201,1.7,5))
        add(f"board_standoff_{x}_{yy}",cyl(x,yy,1194.85,3.6,10.7).cut(cyl(x,yy,1195,1.2,14)),alloy)
        add(f"board_screw_{x}_{yy}",socket_screw(x,yy,1201.8,1.45,6,2.7,2.6,2),alloy)
for dx in (-77,77):
    for yy in (-46,46):
        x=nx+dx
        nav=nav.fuse(cyl(x,yy,1220.75,7,62.5)).cut(cyl(x,yy,1245,1.65,18))
        lid=lid.cut(cyl(x,yy,1259,2.25,15));seal=seal.cut(cyl(x,yy,1253,2.25,5))
        add(f"nav_lid_screw_{x}_{yy}",socket_screw(x,yy,1264,2,22,3.5,4,3),alloy)
add("nav_housing",nav,"#687e7c")
add("nav_board_outline",pcb,"#20564a")
add("nav_power_header",box(538,-19,1206,22,9,8,1),ink)
add("nav_IO_header",box(503,19,1206,26,9,8,1),ink)
add("nav_compute_envelope",box(521,0,1206.8,29,24,10,1),ink)
for x in (427,613):
    add("cam_barrel_"+str(x),cyl(x,0,1217,14,24,(1,0,0)),ink)
    sign=1 if x>nx else -1
    add("cam_window_"+str(x),cyl(x+13*sign,0,1217,11.5,2,(1,0,0)),"#284450")
add("nav_cable_gland",cyl(nx,-59,1205,6.25,9,(0,1,0)).fuse(cyl(nx,-66.5,1205,8,6,(0,1,0))).cut(cyl(nx,-62,1205,3.1,22,(0,1,0))),alloy)
lid=lid.cut(cyl(nx,0,1259,3.4,15))
add("gnss_pigtail",cyl(nx,0,1259,3,13),ink)
add("nav_gasket",seal,tread);add("nav_cover",lid,"#aeb8b6")
add("gnss_antenna",rounded_cover(nx,0,1279,76,69,30,10),ink)
add("inductive_receiver_face",box(973,-590,757,20,270,270,8),ink)
a.save(str(out/"Sweeper.step"))
with (out/"parts.csv").open("w",newline="",encoding="utf-8-sig") as f:
    writer=csv.writer(f);writer.writerow(["ID","Part name","Visual group","Solids","BRep valid","Volume mm3"])
    for idx,(name,(sh,col,grp)) in enumerate(zip(list(a.objects)[1:],parts)):
        writer.writerow([idx,name,grp,len(sh.Solids()),sh.isValid(),round(sh.Volume(),2)])
for index,(s,col,g) in enumerate(parts):
    name=list(a.objects)[index+1]
    if not name.startswith(("bonnet_","bow_","internal_tank","cell_","sealed_cap","outer_body_","outer_sonar","deck_mount","deck_standoff","deck_fastener","flush_service","panel_landing","continuous_body_skin","thruster_lug","inlet_float_weir","weir_side_float","inlet_cheek")):continue
    filename=f"{index:03d}_{name}_{g}_{bytes(col).hex()}.stl"
    cq.exporters.export(s,str(out/"stl"/filename),tolerance=0.32,angularTolerance=.13)
