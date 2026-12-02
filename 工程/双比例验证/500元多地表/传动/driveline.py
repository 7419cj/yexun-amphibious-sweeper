"""Budget drive retrofit. Independent vehicle millimetres, positive X aft, Y port."""
import csv
import json
import math
import sys
from pathlib import Path
import cadquery as cq
from scipy.optimize import brentq
import trimesh

DEST=Path(__file__).resolve().parent
sys.path.insert(0,str(DEST.parent/'车端'))
from build_carrier import fixed_parts, block, cyl

WHEEL_X, WHEEL_Z=-82.,21.5
MOTOR_X=-77.
BELT_Y=44.5
SMALL=BIG=16/math.pi
def belt_length(c):
    dr=BIG-SMALL
    return 2*math.sqrt(c*c-dr*dr)+math.pi*(SMALL+BIG)+2*dr*math.asin(dr/c)
CENTRE=brentq(lambda c:belt_length(c)-172,60,75)
MOTOR_Z=WHEEL_Z+math.sqrt(CENTRE**2-(MOTOR_X-WHEEL_X)**2)
def Y(x,y,z,r,l):
    return cyl(x,y,z,r,l,(0,1,0))
def X(x,y,z,r,l):
    return cyl(x,y,z,r,l,(1,0,0))
def Z(x,y,z,r,l):
    return cyl(x,y,z,r,l,(0,0,1))
def union(*shapes):
    return shapes[0].fuse(*shapes[1:]).clean()
def xz(points,y0,y1):
    return cq.Workplane('XZ',origin=(0,y1,0)).polyline(points).close().extrude(y1-y0).val()
def yz(points,x0,x1):
    return cq.Workplane('YZ',origin=(x0,0,0)).polyline(points).close().extrude(x1-x0).val()
def mirror(p):return p.mirror('XZ')
def ground():
    # Two primary 3 mm lugs and spreader on underside of the existing bridge.
    feet=[block(-82.1,-47.3,28.5,40.55,22.2,25)]
    for x0,x1 in ((-94.4,-87.4),(-66.6,-59.6)):
        feet += [block(x0,x1,40.25,43.2,22.3,94),
                 block(x0,-60,38.6,43.2,22.2,25.7)]
    # Leave two separate vertical arms for free belt installation and wheel clearance.
    feet += [block(-88.15,-76.8,9.0,28.05,14.7,17.4),
             block(-87.9,-78.5,23.2,39.0,16.5,22.7),
             block(-91,-85.0,25.5,41.5,22.2,25)]
    # Seats shoulder the OUTER race on the inboard face of each cup; both bearings
    # enter separately, from opposite sides, for assembly around the ground shaft.
    for y0,y1,start in ((8.6,14.65,8.55),(21.2,27.25,23.20)):
        boss=Y(WHEEL_X,y0,WHEEL_Z,6.4,y1-y0)
        boss=boss.cut(Y(WHEEL_X,y0-.1,WHEEL_Z,3.95,y1-y0+.2))
        boss=boss.cut(Y(WHEEL_X,start,WHEEL_Z,5.03,4.11))
        feet.append(boss)
    base=union(*feet)
    # Clear shaft entire length and match both bearing seats across all support material.
    base=base.cut(Y(WHEEL_X,7,WHEEL_Z,2.1,36))
    base=base.cut(Y(WHEEL_X,36.35,WHEEL_Z,4.05,4.1))
    base=base.cut(Y(WHEEL_X,27.26,WHEEL_Z,2.4,9.2))
    for y0 in (8.55,23.2):
        base=base.cut(Y(WHEEL_X,y0,WHEEL_Z,5.03,4.11))
    for x in (-77,-52):
        base=base.cut(Z(x,33.2,21.9,1.7,4)).cut(Z(x,33.2,18.8,3.5,3.4))
    slot_cz=MOTOR_Z-4.6
    for x in (-90.9,-63.1):
        a,b=slot_cz-2.75,slot_cz+2.75
        slot=union(Y(x,39.8,a,1.4,4),Y(x,39.8,b,1.4,4),block(x-1.4,x+1.4,39.8,43.8,a,b))
        base=base.cut(slot)
    # Lower flanges and both belt strands pass through a relieved opening.
    base=base.cut(Y(WHEEL_X,40.2,WHEEL_Z,8.65,4))
    base=base.cut(xz([(-90.55,21.7),(-88.0,60),(-84.5,60),(-84.5,21.7)],41.05,43.55))
    # Round shaft relief is extended across both inboard cups.
    base=base.cut(Y(WHEEL_X,3,WHEEL_Z,2.20,45))
    return base.clean()

def cradle():
    z=MOTOR_Z; x=MOTOR_X
    pieces=[block(x-7.9,x+7.9,9,34,z-7.6,z-5.05),
            block(x-7.9,x-6.25,9,34,z-6.3,z+2.9),
            block(x+6.25,x+7.9,9,34,z-6.3,z+2.9),
            # End fence contains cable side of the motor, leaving upper lead outlets.
            block(x-6.4,x+6.4,7,9,z-6.5,z-.35),
            block(-94.5,-59.5,31,40.2,z-8.6,z-6.3)]
    for a in (-90.9,-63.1):
        pieces.append(block(a-3.6,a+3.6,36.6,40.25,z-7.3,z-.8))
    part=union(*pieces)
    for a in (-90.9,-63.1):
        part=part.cut(Y(a,36.45,z-4.6,1.4,4)).cut(Y(a,33.2,z-4.6,3.20,3.4))
    # Cable tie loops wrap around a complete saddle section; locating grooves
    # are clear of the motor and leave the supporting floor continuous.
    for y in (13,24.5):
        part=part.cut(block(x-8,x+8,y,y+2.8,z-8.8,z-6.9))
    return part.clean()

def tail():
    # 90-degree V aligns a 18 mm cylindrical shell on the nominal axis.
    apex=37-9*math.sqrt(2)
    prof=[(43,apex-1.9),(67,apex-1.9),(67,apex+9.3),(64.3,apex+9.3),
          (55,apex),(45.7,apex+9.3),(43,apex+9.3)]
    pieces=[yz(prof,60,85),block(50.5,82.5,38.20,40.7,26.5,43.4),
            block(52.6,56.4,39.4,58,23.2,27.6),
            block(52.6,62,54.8,58,23.2,25.2),
            block(77.3,81,39.4,56.8,23.2,27.7)]
    # Fixed shroud plus front and rear open grille, both outside the nominal swept disk.
    ring=X(95,55,37,15,8).cut(X(94.9,55,37,13.6,8.2))
    ribs=[]
    for pivot in (41.25,68.75):
        ribs.append(block(83.5,97,pivot-.8,pivot+.8,32.5,38))
    for xa in (95.,101.8):
        disk=X(xa,55,37,14.2,1.2)
        for off in (-6,6):
            ribs.append(disk.intersect(block(xa,xa+1.2,39,71,37+off-.6,37+off+.6)))
            ribs.append(disk.intersect(block(xa,xa+1.2,55+off-.6,55+off+.6,21,53)))
    for y1,y2 in ((40.45,44.2),(65.8,69.55)):
        pieces.append(block(82.8,85,y1,y2,31.2,34))
    q=union(*pieces,ring,*ribs)
    for a in (54,79):
        for h in (32,40):q=q.cut(Y(a,37.9,h,1.4,3.3)).cut(Y(a,40.7,h,3.15,3.8))
    for a in (64,78.5):
        # Two slots in each cheek accept a tie that passes below the V and over the pod.
        for y in (44.2,64.6):
            q=q.cut(block(a,a+2.85,y,y+1.2,apex-2.2,apex+10))
    return q.clean()

def pulley(x,z,R):
    # Free purchase envelope, tooth zone and flanges; requires a smooth rotating shaft.
    p=union(Y(x,34.5,z,4.5,6.3),Y(x,40.8,z,6.55,.55),Y(x,41.35,z,R-.32,6.3),
            Y(x,47.65,z,6.55,.55))
    return p.cut(Y(x,34.45,z,1.5,14))

def belt():
    # Open-belt tangent directions and pitch arcs; 0.9 mm material either side of pitch line.
    dx,dz=MOTOR_X-WHEEL_X,MOTOR_Z-WHEEL_Z
    u=(dx/CENTRE,dz/CENTRE)
    v=(-u[1],u[0])
    dr=(BIG-SMALL)/CENTRE; t=math.sqrt(1-dr*dr)
    d1=(dr*u[0]+t*v[0],dr*u[1]+t*v[1]); d2=(dr*u[0]-t*v[0],dr*u[1]-t*v[1])
    def pos(c,r,v):return (c[0]+v[0]*r,c[1]+v[1]*r)
    def profile(offset):
        r,R=SMALL+offset,BIG+offset
        top=(MOTOR_X,MOTOR_Z);low=(WHEEL_X,WHEEL_Z)
        a,b,c,d=pos(low,R,d1),pos(top,r,d1),pos(top,r,d2),pos(low,R,d2)
        return (cq.Workplane('XZ',origin=(0,47.5,0)).moveTo(*a).lineTo(*b)
                .threePointArc(pos(top,r,u),c).lineTo(*d)
                .threePointArc(pos(low,R,(-u[0],-u[1])),a).close().extrude(6).val())
    return profile(.75).cut(profile(-.32))

def components():
    p={'L01_ground_tower':ground(),'L02_motor_slide':cradle(),'W01_pod_mount':tail()}
    r={'G01_motor_25mm':block(-83,-71,9,34,MOTOR_Z-5,MOTOR_Z+5),
       'G02_motor_D3_shaft':Y(MOTOR_X,34,MOTOR_Z,1.5,8),
       'G03_16T_pulley':pulley(MOTOR_X,MOTOR_Z,SMALL),
       'G04_16T_pulley':pulley(WHEEL_X,WHEEL_Z,BIG).mirror('XZ',(0,BELT_Y,0)),'G05_172_2GT_belt':belt(),
       'G06_wet_axle':Y(WHEEL_X,4.0,WHEEL_Z,1.5,59),'G07_43x19_wheel':Y(WHEEL_X,55,WHEEL_Z,21.5,19).cut(Y(WHEEL_X,54.9,WHEEL_Z,1.5,19.4)),
       'G08_collar':Y(WHEEL_X,4.0,WHEEL_Z,3.5,4).cut(Y(WHEEL_X,3.9,WHEEL_Z,1.5,4.3)),
       'G10_outer_collar':Y(WHEEL_X,36.4,WHEEL_Z,3.5,4).cut(Y(WHEEL_X,36.3,WHEEL_Z,1.5,4.3)),
       'G11_outer_spacer':Y(WHEEL_X,27.48,WHEEL_Z,2.05,8.92).cut(Y(WHEEL_X,27.42,WHEEL_Z,1.55,9.04)),
       'W02_pod_OD18_trial':X(58,55,37,9,31),
       'W03_prop_disk_D24_trial':X(99,55,37,12,1),
       'W04_prop_shaft_trial':X(89,55,37,1.0,10)}
    for suffix,y in (('a',8.61),('b',23.23)):
        r['G09_bearing_'+suffix]=Y(WHEEL_X,y,WHEEL_Z,5,4).cut(Y(WHEEL_X,y-.1,WHEEL_Z,1.5,4.2))
    return p,r

def odb(q):
    b=q.BoundingBox()
    return (b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax)
def coll(a,b):
    u,v=odb(a),odb(b)
    if any(min(u[j+1],v[j+1])<=max(u[j],v[j])+1e-7 for j in (0,2,4)):return 0.
    return a.intersect(b).Volume()
def main():
    p,r=components()
    frames=fixed_parts()
    hull=block(-100,93,76,109,21.2,80.7)
    dry=cq.importers.importStep(str(DEST.parent/'干舱'/'干舱_托盘与元件包络.step')).val()
    for n,q in p.items():
        assert q.isValid() and len(q.Solids())==1,(n,len(q.Solids()))
    # Nominal mated metal bores and artificial motor body which ends on cradle are checked.
    pairs=list({**p,**r}.items());checks=[]
    for i,(n,q) in enumerate(pairs):
        for k,b in list(frames.items())+[('float',hull),('dry',dry)]+pairs[:i]:
            vol=coll(q,b)
            if vol>.008:checks.append((n,k,round(vol,3)))
    for n in ('W01_pod_mount','W02_pod_OD18_trial','W03_prop_disk_D24_trial','W04_prop_shaft_trial'):
        q=dict(pairs)[n].translate((0,0,-8))
        for k,b in list(frames.items())+[('float',hull),('dry',dry)]:
            vol=coll(q,b)
            if vol>.008:checks.append((n+'-low',k,round(vol,3)))
    print('clashes:',checks,flush=True)
    # The teeth are equivalent smooth pitch envelopes, not individual involutes.
    assert not checks, checks
    a=cq.Assembly(name='external_drive_refit')
    rows=[]
    folder=DEST/'打印STL_mm';folder.mkdir(exist_ok=True)
    for n,q in pairs:
        for side,s in (('P',q),('S',mirror(q))):
            a.add(s,name=side+'_'+n,color=cq.Color('#478c96' if n in p else '#b8a579'))
            if n not in p: continue
            b=s.BoundingBox()
            out=folder/(side+'_'+n+'.stl')
            cq.exporters.export(s.translate((-b.xmin,-b.ymin,-b.zmin)),str(out),tolerance=.035,angularTolerance=.12)
            me=trimesh.load_mesh(str(out),process=True)
            assert me.is_watertight and len(me.split())==1,(out,len(me.split()))
            cent=s.Center().toTuple()
            rows.append([side+'_'+n,'PETG实心1.27g/cm3',round(s.Volume()*.00127,4),*[round(c,4) for c in cent]])
    name=DEST/'传动装车_毫米.step';a.export(str(name))
    count=len(cq.importers.importStep(str(name)).val().Solids())
    assert count==len(pairs)*2
    with (DEST/'分件质量.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['件号','估重依据','g','X_mm','Y_mm','Z_mm']);w.writerows(rows)
    out={'打印件数':len(rows),'总实体数_含采购包络':count,'打印件总实心质量g':sum(i[2] for i in rows),
         '动态件与固定架名义体积重叠_mm3':checks,'电机中心Z':MOTOR_Z,'172带名义中心距mm':CENTRE,
         '开孔验证':'两档尾座与框架座正体积零相交。M398按直径18/长31/桨盘24的试配包络。'}
    print(rows,out)
    (DEST/'装车校核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
