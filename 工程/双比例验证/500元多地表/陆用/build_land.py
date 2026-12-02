"""Millimetres. F-CAD vehicle coordinates, +X rear, right hand. CadQuery 2.7."""
from pathlib import Path
import math,json
import cadquery as cq
V=cq.Vector
root=Path(__file__).resolve().parent
out=root/'CAD';out.mkdir(exist_ok=True)
stock=out/'零件_STL_mm';stock.mkdir(exist_ok=True)
BX=-206.;BZ=18.; GX=-182.;GZ=29.
def box(x0,x1,y0,y1,z0,z1):
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def cyl(r,start,direction,length):
    return cq.Solid.makeCylinder(r,length,V(*start),V(*direction))
def cy(r,x,y0,y1,z):
    return cyl(r,(x,y0,z),(0,1,0),y1-y0)
def cz(r,x,y,z0,z1):
    return cyl(r,(x,y,z0),(0,0,1),z1-z0)
def cx(r,x0,x1,y,z):
    return cyl(r,(x0,y,z),(1,0,0),x1-x0)
def profile(xz,y0,y1):
    pts=[V(x,y0,z) for x,z in xz]
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon(pts+[pts[0]]),[],V(0,y1-y0,0))
def fy(x0,x1,y0,y1,z0,z1,side):
    a,b=sorted((side*y0,side*y1));return box(x0,x1,a,b,z0,z1)
def join(shapes):
    return shapes[0].fuse(*shapes[1:]).clean()
def rotate(obj,x,z,angle):
    return obj.rotate((x,0,z),(x,1,z),angle)
def ring(x,z,y0,y1,ro,ri):
    return cy(ro,x,y0,y1,z).cut(cy(ri,x,y0-.1,y1+.1,z))
def lip_top(x):
    return .82+(x+204)*.35
def ramp_width(x0,x1,y0,y1,t=.48):
    return profile([(x0,lip_top(x0)),(x1,lip_top(x1)),(x1,lip_top(x1)-t),(x0,lip_top(x0)-t)],y0,y1)
def lip_normal_cylinder(r,y,s0,s1):
    nx=-.35/math.sqrt(1+.35**2);nz=1/math.sqrt(1+.35**2)
    return cyl(r,(-190+s0*nx,y,lip_top(-190)+s0*nz),(nx,0,nz),s1-s0)
def drill_lip(s):
    return s.cut(*[lip_normal_cylinder(1.08,sy*51,-10,3) for sy in (-1,1)])
def lip_screw(y):
    return lip_normal_cylinder(.96,y,-4,0).fuse(lip_normal_cylinder(1.60,y,0,1.0))
def compound(items):
    return cq.Compound.makeCompound(items)
parts={};materials={};role={}
def add(name,shape,mat,group):
    assert shape.isValid(),name
    parts[name]=shape;materials[name]=mat;role[name]=group
# Fixed interface, +X face is flush with the chassis adapter. Box ears are outside the lift frame.
back=box(-124,-120,-65,65,40,63)
for y0,y1 in ((-36.,-3.),(3.,36.)):
    back=back.cut(box(-125,-119,y0,y1,44.0,59.0))
back=back.cut(*[cx(1.70,-125,-119,sy*45,48) for sy in (-1,1)])
fixed=[back]
for sy in (-1,1):
    ear=fy(-165,-123.8,62,65,44.5,62.0,sy)
    for x in (-159.,-140.):
        for h in (0.,4.,8.):
            ear=ear.cut(cy(1.34,x,-67,67,49+h))
    fixed.append(ear)
add('L01_interface',join(fixed),'PETG','fixed')
# Printed moving cradle. Two longitudinal sides and two low crossrails leave the drawer removable from above.
deck=[]
for sy in (-1,1):
    lim=sorted((sy*60,sy*62)); p0,p1=lim
    deck.extend([box(-215,-129,p0,p1,9.0,15.5),box(-165,-134,p0,p1,45.0,53.0)])
    for x in (-159,-140):
        deck.append(box(x-3,x+3,p0,p1,14.5,46))
    deck.extend([fy(-186,-127,47,55,1.0,2.10,sy),fy(-186,-127,53.0,55.,1.90,10.4,sy)])
    for x in (-178,-136):
        deck.append(fy(x-2,x+2,53.0,62,8.0,11.5,sy))
    # Local bearing housing and a high bridge to the longitudinal side rail.
    yl,yh=sorted((sy*48.5,sy*51.0))
    deck.extend([cy(5.0,BX,yl,yh,BZ),fy(-210,-202,48.5,62,21,24.5,sy),
                 fy(-213,-209.0,48.5,62,12.7,23.5,sy),fy(-214,-209.0,57.5,62,11,22.,sy)])
    # Wing underneath the 0.48 mm exchangeable intake sheet; bonded to outer side rail.
    ys=sorted((48.0*sy,62*sy))
    deck.append(profile([(-192.7,lip_top(-192.7)-.48),(-187.6,lip_top(-187.6)-.48),
      (-187.6,2.2),(-192.7,2.2)],*ys))
    deck.append(fy(-191.6,-188.1,58.,62.,2.2,10,sy))
for x in (-177,-134):
    deck.append(box(x-2.2,x+2.2,-54.5,54.5,.9,2.10))
# Motor saddle U-section. Commercial item is measured at arrival and banded through two holes beneath it.
motor_shell=box(-214,-198,60.6,89.5,9.,17.5).cut(box(-212.2,-199.8,63.85,90,12.85,19))
deck.append(motor_shell)
moving=join(deck)
moving=moving.cut(cy(3.75,BX,51.1,64.3,BZ))
for sy in (-1,1):
    lo,hi=sorted((sy*48.4,sy*51.1))
    moving=moving.cut(cy(3.0,BX,lo,hi,BZ),lip_normal_cylinder(1.08,sy*51,-10,3))
    for x in (-159.,-140.):
        moving=moving.cut(cy(1.34,x,-66,66,49.))
for x in (-212.9,-199.1):
    moving=moving.cut(box(x-.41,x+.41,73.2,76.2,8,19))
add('L02_lift_frame',moving.clean(),'PETG','lift')
# Ø3 shaft and miniature replaceable bushings. Two M2 radial grub holes (illustrated at tapping diameter).
add('L03_axle',cy(1.50,BX,-69.05,54.5,BZ),'steel','rotor')
core=cy(7.20,BX,-47.,47.,BZ)
for deg in (0,90,180,270):
    groove=box(BX-1.35,BX+1.35,-47.1,47.1,BZ+4.75,BZ+6.40).fuse(box(BX-.55,BX+.55,-47.1,47.1,BZ+6.35,BZ+8.))
    core=core.cut(rotate(groove,BX,BZ,deg))
for a in (135,225,315):
    core=core.cut(rotate(cy(1.85,BX,-47.1,47.1,BZ+4.40),BX,BZ,a))
for sign in (-1,1):
    yy0,yy1=sorted((43.05*sign,47.10*sign))
    for dx in (-3.30,3.30):
        core=core.cut(cy(.67,BX+dx,yy0,yy1,BZ))
core=core.cut(cy(1.54,BX,-48,48,BZ))
for y in (-42,42):
    core=core.cut(rotate(cz(.81,BX,y,BZ+.7,BZ+8),BX,BZ,45))
add('L04_brush_hub',core,'PETG','rotor')
def make_strip():
    strips=[box(BX-1.22,BX+1.22,-46.6,46.6,BZ+4.8,BZ+6.26),box(BX-.49,BX+.49,-46.6,46.6,BZ+6.16,BZ+7.08)]
    for i in range(12):
        ya=-46.2+i*7.8
        strips.append(box(BX-.31,BX+.31,ya,ya+5.70,BZ+6.95,BZ+18))
    return join(strips)
strip=make_strip()
for idx,deg in enumerate((0,90,180,270)):
    add('L05_strip_'+str(idx+1),rotate(strip,BX,BZ,deg),'flex','rotor')
for sy in (-1,1):
    yy0,yy1=sorted((sy*47.0,sy*48.18))
    cap=ring(BX,BZ,yy0,yy1,7.28,1.55)
    for dx in (-3.30,3.30):
        x=BX+dx
        cs=cq.Solid.makeCone(.85,1.52,.81,V(x,sy*47.37,BZ),V(0,sy,0))
        cap=cap.cut(cy(.85,x,yy0-.01,yy1+.01,BZ),cs)
        a,b=sorted((sy*43.4,sy*47.39))
        screw=cy(.64,x,a,b,BZ).fuse(cq.Solid.makeCone(.78,1.44,.78,V(x,sy*47.39,BZ),V(0,sy,0)))
        add(f'L26_cap_screw_{sy}_{dx}',screw,'steel','rotor')
    add('L27_strip_endcap_'+str(sy),cap,'PETG','rotor')
for i,(ya,yb) in enumerate(((-51,-48.5),(48.5,51))):
    add('L06_bush_'+str(i+1),ring(BX,BZ,ya,yb,3.,1.53),'bush','lift')
add('L07_lock_ring',ring(BX,BZ,-54.3,-51.4,2.9,1.54).cut(cz(.81,BX,-52.85,BZ+.8,BZ+3.1)),'aluminium','rotor')
coupler=cy(3.14,BX,51.45,63.55,BZ).cut(cy(1.54,BX,51.3,55.0,BZ))
motor_d=cy(1.50,BX,55.,64.,BZ).intersect(box(BX-1.8,BX+1.,54,65,15.5,21.5))
socket=cy(1.54,BX,54.8,63.75,BZ).intersect(box(BX-2,BX+1.04,54,65,15.5,21.5))
coupler=coupler.cut(socket,cz(.81,BX,53.25,BZ+.9,BZ+3.3))
add('L08_D_coupler',coupler,'aluminium','rotor')
add('L09_motor_envelope',box(-212,-200,64,88.5,13,23).fuse(motor_d).clean(),'motor','lift')
# Bolt adjusts the entire intake, brush and bin together.
for sy in (-1,1):
    for x in (-159.,-140.):
        a,b=sorted((sy*57.7,sy*65.0));c,d=sorted((sy*65.0,sy*66.6))
        add(f'L10_adjust_{sy}_{int(-x)}',cy(1.22,x,a,b,49).fuse(cy(2.12,x,c,d,49)).clean(),'steel','lift')
        yl,yh=sorted((sy*58.,sy*60.))
        pts=[V(x+2.30*math.cos(t*math.pi/3),yl,49+2.30*math.sin(t*math.pi/3)) for t in range(6)]
        nut=cq.Solid.extrudeLinear(cq.Wire.makePolygon(pts+[pts[0]]),[],V(0,yh-yl,0)).cut(cy(1.25,x,yl-.1,yh+.1,49))
        add(f'L10_nut_{sy}_{int(-x)}',nut,'steel','lift')
hard=drill_lip(ramp_width(-204,-187.6,-54,54))
add('L11_hard_lip',hard,'PET','hard')
grass=[ramp_width(-199.6,-187.6,-54,54)]
for j in range(13):
    y=-45.+j*7.5
    # Upturned, flexible comb fingers in front of the backing sheet.
    grass.append(profile([(-211.5,2.85),(-211.1,2.30),(-204,0.82),(-199.50,lip_top(-199.50)),
                          (-199.50,lip_top(-199.50)-.48),(-204,.34),(-211.2,1.82),(-211.8,2.48)],y-1.7,y+1.7))
grass=drill_lip(join(grass))
add('L12_grass_comb',grass,'PP','grass')
for sy in (-1,1):
    add('L13_lip_screw_'+str(sy),lip_screw(sy*51),'steel','lift')
# Drawer sidewalls carry the gate. It therefore leaves together with the drawer.
basket=box(-187,-126,-52.5,52.5,2.10,3.12)
walls=[basket,box(-127.4,-126,-52.5,52.5,3.04,36.),
       box(-187,-185.7,-52.5,52.5,3.04,4.60)]
for sy in (-1,1):
    walls.extend([fy(-187,-126,51.1,52.5,3.04,36.,sy),fy(-154,-143,48.5,52.5,35.,37.6,sy)])
# Circular bosses for a horizontal removable gate pin.
for sy in (-1,1):
    ya,yb=sorted((sy*50.5,sy*52.5))
    walls.append(cy(3.3,GX,ya,yb,GZ))
shell=join(walls).cut(cy(.82,GX,-54,54,GZ))
slots=[]
for i in range(15):
    y=-44.8+6.4*i
    slots.extend([box(a,b,y-1.2,y+1.2,1.9,3.4) for a,b in ((-177.,-157.),(-152.,-133.))])
    slots.append(box(-127.6,-125.9,y-1.15,y+1.15,10.5,28.))
for i in range(6):
    x=-168.+6.*i
    slots.append(box(x-1.15,x+1.15,-53,53,10.5,28.))
shell=shell.cut(*slots).clean()
add('L14_leaf_drawer',shell,'PETG','drawer')
add('L15_gate_pin',cy(.75,GX,-52.8,52.8,GZ),'steel','drawer')
gate=ring(GX,GZ,-49.9,49.9,1.8,.80)
gate=gate.fuse(box(GX-.44,GX+.44,-49.9,49.9,GZ-5.0,GZ-1.65)).clean()
add('L16_gate_carrier',rotate(gate,GX,GZ,-8),'PETG','gate')
fingers=[]
for j in range(7):
    y=-48.8+j*14.0
    fingers.append(box(GX+.44,GX+.69,y,y+13.6,GZ-24.,GZ-3.5))
add('L17_gate_flaps',rotate(compound(fingers),GX,GZ,-8),'PP','gate')
# Two stops on rear side of front edge, at Y edges of gate carrier, allow opening towards +X only.
for sy in (-1,1):
    st=rotate(fy(GX-1.7,GX-.44,48.,52.5,GZ-4.8,GZ-2.5,sy),GX,GZ,-8)
    # Stop is fitted to basket sidewall, face mates to carrier at 8°.
    parts['L14_leaf_drawer']=parts['L14_leaf_drawer'].fuse(st).clean()
# Three M2 rotor/shaft clamp screws: solid is the root envelope of a grub screw, contact set with shaft on bench.
for sy in (-1,1):
    plug=rotate(cz(.78,BX,sy*42.,BZ+1.53,BZ+6.4),BX,BZ,45.)
    add('L19_core_setscrew_'+str(sy),plug,'steel','rotor')
add('L20_coupler_setscrew',cz(.78,BX,53.25,BZ+1.53,BZ+3.05),'steel','rotor')
add('L21_lock_setscrew',cz(.78,BX,-52.85,BZ+1.53,BZ+2.85),'steel','rotor')
# Direct brush revolutions: magnet on the output axle, independent of gearbox spin.
disc=ring(BX,BZ,-69.,-66.65,5.6,1.54).cut(cy(1.03,BX,-69.1,-67.9,BZ+3.8),cz(.81,BX,-67.8,BZ-6,BZ-.8))
add('L22_tach_disc',disc,'PETG','rotor')
add('L23_tach_magnet',cy(1.,BX,-68.98,-67.98,BZ+3.8),'neodymium','rotor')
add('L24_disc_setscrew',cz(.78,BX,-67.8,BZ-3.0,BZ-1.53),'steel','rotor')
# U-pocket leaves sensor face open towards the magnet with a nominal 0.8 mm air distance.
sensor=box(BX-2.1,BX+2.1,-71.5,-69.8,BZ+1.75,BZ+5.85)
holder=join([box(BX-4.,BX+3.,-63,-60.1,23.5,26.7),box(BX-4.,BX+3.,-74,-60.1,25.5,27.2),
             box(BX-3.3,BX+3.3,-73.3,-69.76,BZ+1.45,26.)])
holder=holder.cut(box(BX-2.18,BX+2.18,-71.60,-69.60,BZ+1.67,24.0))
# This holder shares its root with the moving frame. Merge root into the printed body.
parts['L02_lift_frame']=parts['L02_lift_frame'].fuse(holder).clean()
add('L25_hall_envelope',sensor,'sensor','lift')
# Two slotted upper tie-lugs for a dry, five-contact plug and strain relief; actual vendor shell TBD.
tie_lugs=[]
for z in (54.,60.):
    tie_lugs.append(box(-130.5,-123.65,-59.6,-55.2,z-2.2,z+2.2).cut(cy(1.16,-128.1,-59.8,-55.0,z)))
parts['L01_interface']=parts['L01_interface'].fuse(*tie_lugs).clean()
# Stationary return stripper: 11 teeth enter the 2.10 mm gaps in the 12 flexible strips.
# The round, fixed crossbar is outside the working sweep; the comb is bolted to the moving cradle.
comb_parts=[box(-193.0,-189.6,-53.5,53.5,32.20,35.10)]
for i in range(11):
    y=-46.2+5.70+1.05+i*7.8
    comb_parts.append(profile([(BX+8.5,BZ+8.0),(BX+8.0,BZ+8.5),(BX+14.20,BZ+15.0),(BX+15.,BZ+14.3)],y-.45,y+.45))
stripper=join(comb_parts)
brackets=[]
for sy in (-1,1):
    brackets.extend([fy(-193.8,-189.7,58.0,62.0,10.1,32.2,sy),fy(-193.8,-189.7,48.5,62,30.7,32.2,sy)])
    stripper=stripper.cut(cz(1.08,-191.1,sy*50.6,32.0,35.4))
    bolt=cz(.95,-191.1,sy*50.6,30.75,35.10).fuse(cz(1.50,-191.1,sy*50.6,35.1,36.10))
    add('L29_comb_screw_'+str(sy),bolt,'steel','lift')
add('L28_return_comb',stripper,'PETG','lift')
support=join([parts['L02_lift_frame'],*brackets])
parts['L02_lift_frame']=support.cut(*[cz(1.02,-191.1,sy*50.6,30.5,32.30) for sy in (-1,1)]).clean()
density={'PETG':1.27,'PP':.91,'PET':1.38,'flex':1.08,'steel':7.85,'aluminium':2.70,'bush':1.40,'motor':0,'sensor':1.85,'neodymium':7.50}
def nominal_mass(key):
    return 10.0 if materials[key]=='motor' else parts[key].Volume()*density[materials[key]]/1000
def build(mode,h):
    assy=cq.Assembly(name='LAND-'+mode)
    for name,shape in parts.items():
        kind=role[name]
        if kind in ('hard','grass') and kind!=mode:continue
        pos=cq.Location(V(0,0,0 if kind=='fixed' else h))
        assy.add(shape,name=name,loc=pos)
    return assy
def measure(mode,h):
    active=[key for key in parts if role[key] not in ('grass','hard') or role[key]==mode]
    mass=sum(nominal_mass(k) for k in active)
    cog=[sum((parts[k].Center().toTuple()[i]+(h if i==2 and role[k]!='fixed' else 0))*nominal_mass(k) for k in active)/mass for i in range(3)]
    return {'质量预算_g':round(mass,2),'质心预算_mm':[round(t,2) for t in cog],'打印件净质量_g':round(sum(nominal_mass(k) for k in active if materials[k]=='PETG'),2)}
if __name__=='__main__':
    meta={'units':'mm','parts':{}}
    for name,s in parts.items():
        cq.exporters.export(s,str(stock/(name+'.stl')),tolerance=.04,angularTolerance=.13)
        b=s.BoundingBox()
        meta['parts'][name]={'材质':materials[name],'组别':role[name],'实体数':len(s.Solids()),
                '净质量估算_g':round(nominal_mass(name),3),'bbox':[round(v,3) for v in (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)]}
    for mode,h,output in [('hard',0,'陆用_硬地总装'),('grass',4,'陆用_短草总装')]:
        ass=build(mode,h); path=out/(output+'.step');ass.save(str(path));cq.exporters.export(ass.toCompound(),str(out/(output+'_参考.stl')),tolerance=.04,angularTolerance=.13)
        check=cq.importers.importStep(str(path)).val()
        assert check.isValid()
        b=check.BoundingBox()
        meta[mode]={**measure(mode,h),'装配有效':True,'实体数':len(check.Solids()),'包络_mm':[round(v,3) for v in (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)]}
    (root/'实体与质量预算.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
    print(meta['hard'],meta['grass'])
