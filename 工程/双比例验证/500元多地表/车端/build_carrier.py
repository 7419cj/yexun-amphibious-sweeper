"""350/500-class 1:10 dry assembly interface, millimetres. All coordinates in vehicle datum."""
from itertools import product
import csv
import json
from pathlib import Path
import cadquery as cq
from cadquery import exporters, importers

ROOT=Path(__file__).resolve().parent
PRINT=ROOT/'打印STL_mm'
PRINT.mkdir(exist_ok=True)
RHO=.00127  # g/mm³, solid reference only


def block(x0,x1,y0,y1,z0,z1):
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,cq.Vector(x0,y0,z0))


def cyl(x,y,z,r,l,axis):
    return cq.Solid.makeCylinder(r,l,cq.Vector(x,y,z),cq.Vector(*axis))


def xy_hex(x,y,z,across,depth):
    diameter=2*across/(3**.5)
    return cq.Workplane('XY',origin=(x,y,z)).polygon(6,diameter).extrude(depth).val()


def yz_hex(x,y,z,across,depth):
    diameter=2*across/(3**.5)
    return cq.Workplane('YZ',origin=(x,y,z)).polygon(6,diameter).extrude(depth).val()


def slotted_plate(plate, x, y, length, diameter):
    slot=cq.Workplane('XY',origin=(x,y,24)).slot2D(length,diameter).extrude(10).val()
    return plate.cut(slot)


def make_bridge():
    face=block(-120,-116,-53,53,37.2,56)
    # Fixed ledges support both the land head's backing plate and water head's ears.
    for sign in (-1,1):
        y=45*sign
        face=face.fuse(block(-123.8,-116,y-4,y+4,37.2,40))
        # Rear wall and an inexpensive transverse wire keep the steel M3 nut in
        # place even after the user takes the front screw out of the open interface.
        pocket=block(-116,-111.95,y-5.1,y+5.1,43.3,53.7)
        pocket=pocket.cut(yz_hex(-116.05,y,48,5.72,2.74))
        pocket=pocket.cut(block(-116.05,-113.31,y-3.35,y+3.35,48,54))
        pocket=pocket.cut(cyl(-114.66,y-5.3,51.38,.50,10.6,(0,1,0)))
        face=face.fuse(pocket)
        face=face.cut(cyl(-120.1,y,48,1.7,4.15,(1,0,0)))
        face=face.cut(cyl(-113.39,y,48,2.,1.6,(1,0,0)))
        yc=33.2*sign
        # Load-carrying 10 x 14 section between plate and front edge of the chassis.
        face=face.fuse(block(-116,-85,yc-5,yc+5,39,53))
        # The previous 4-mm counterbored front shoe failed the lever-load screen.
        # Carry a full-depth, wider section across the front bolt; taper near the rear bolt.
        prof=[(-90,39),(-90,53),(-73,53),(-55,43),(-47,43),(-47,39)]
        shoe=cq.Workplane('XZ',origin=(0,yc+7,0)).polyline(prof).close().extrude(14).val()
        face=face.fuse(shoe)
        for x in (-77,-52):
            face=face.cut(cyl(x,yc,38.9,1.7,14.5,(0,0,1)))
    return face.clean()


def make_frame():
    rails=[]
    for side in (-1,1):
        yc=33.2*side
        rail=block(-85,85,yc-5,yc+5,25,39)
        for x in (-77,-52,-39,40):
            rail=rail.cut(cyl(x,yc,24.8,1.7,14.4,(0,0,1)))
            if x in (-77,-52):
                rail=rail.cut(xy_hex(x,yc,24.9,5.72,6.6))
            else:
                rail=rail.cut(xy_hex(x,yc,32.5,5.72,6.6))
        # Tail motor mounts on the outside of the open rail, without a float penetration.
        for x in (54,79):
            rail=rail.cut(cyl(x,yc-5.15,32,1.4,10.3,(0,1,0)))
        rails.append(rail)
    frame=rails[0].fuse(rails[1])
    for x in (-67,0,73):
        frame=frame.fuse(block(x-4,x+4,-28.2,28.2,25,31))
    pad=block(53,79,-15,15,25,29)
    frame=frame.fuse(pad)
    for y in (-7.366,7.366):
        frame=frame.cut(cyl(66,y,24.9,1.2,6.2,(0,0,1)))
    # Clearance slot for the replacement 30-mm roller at its raised crown.
    frame=frame.cut(block(52.5,79.7,-4,4,24.9,31.1))
    return frame.clean()


def caster_adapter():
    x,y=66.,7.366
    bottom=.53*25.4
    # One removable bridge spacer keeps both M2 axes aligned.
    span=block(x-1.5,x+1.5,-y,y,bottom,25)
    for sign in (-1,1):
        span=span.fuse(cyl(x,sign*y,bottom,3.25,25-bottom,(0,0,1)))
        span=span.cut(cyl(x,sign*y,bottom-.1,1.2,25-bottom+.2,(0,0,1)))
    return span.clean()


def make_float_saddle():
    # Flat centre seats on chassis bottom. Saddles engage pontoon bases at Z21.2.
    x=0
    bar=block(-5,5,-75.5,75.5,17.2,25)
    for sign in (-1,1):
        def radial(a,b,z0,z1):
            lo,hi=sorted((sign*a,sign*b))
            return block(-5,5,lo,hi,z0,z1)
        bar=bar.fuse(radial(72,114,16.2,21.2))
        bar=bar.fuse(radial(71.5,75.5,17.2,26))
        bar=bar.fuse(radial(109.5,114,16.2,26))
        # Horizontal slit just below the pontoon seat, through the saddle
        # along X; accepts a narrow band wound around pontoon and saddle.
        # Bands wrap externally around the 10-mm-wide bar on either X side.
        for a in (73.5,111.5):
            y=sign*a
            # band slots pass through thickness along Z, away from pontoon wall
            slot=cq.Workplane('XY',origin=(0,y,15)).rect(5.3,1.55).extrude(13).val()
            bar=bar.cut(slot)
        bar=bar.cut(cyl(0,sign*33.2,16,1.7,11,(0,0,1)))
        # Counterbore provides a flat Z21 underside for M3 head+washer.
        bar=bar.cut(cyl(0,sign*33.2,17.1,3.55,3.9,(0,0,1)))
    return bar.clean()


def fixed_parts():
    saddle=make_float_saddle()
    return {'车端快换桥':make_bridge(),'低价车一体梯架':make_frame(),
            '前绑带浮舱承托横杆':saddle.translate((-39,0,0)),
            '后绑带浮舱承托横杆':saddle.translate((40,0,0)),'后滚珠双孔垫桥':caster_adapter()}


def outlines():
    out={}
    for side in (-1,1):
        def rect(x0,x1,y0,y1,z0,z1):
            lo,hi=sorted((side*y0,side*y1))
            return block(x0,x1,lo,hi,z0,z1)
        suff='左' if side>0 else '右'
        out['普通轮_'+suff]=cyl(-82,side*59-9,21.5,21.5,18,(0,1,0))
        out['浮舱长方包络_'+suff]=rect(-100,93,76,109,21.2,80.7)
        out['高位N20候选机身_'+suff]=rect(-83,-71,14,44,85,95)
        out['湿轴_'+suff]=cyl(-82,side*50-7,21.5,1.5,13,(0,1,0))
        out['上皮带轮_'+suff]=cyl(-77,side*44.5-1.5,90,5.5,3,(0,1,0))
        out['下皮带轮_'+suff]=cyl(-82,side*44.5-1.5,21.5,6.5,3,(0,1,0))
        # Provision for two straight strands; pulley diameters need measured parts.
        for a in (-1,1):
            xlow,xhigh=-82+a*6,-77+a*6
            outline=[(xlow-.55,21.5),(xlow+.55,21.5),(xhigh+.55,90),(xhigh-.55,90)]
            out[f'皮带直段{a}_'+suff]=cq.Workplane('XZ',origin=(0,side*44.5+1,0)).polyline(outline).close().extrude(2).val()
        out['尾部桨盘_'+suff]=cyl(99.5,side*55,37,12,1,(1,0,0))
    out['后滚珠_尺寸参考Pololu952']=cq.Solid.makeSphere(6.35,cq.Vector(66,0,6.35),cq.Vector(0,0,1),-90,90)
    return out


def mt_solution(pairs,filename):
    ass=cq.Assembly(name='budget_chassis')
    for index,(name,part) in enumerate(pairs.items()):
        # STEP display names use ASCII for importers without UTF-8 labels.
        ass.add(part,name=f'P{index+1:02}',color=cq.Color('#428a93' if index<5 else '#d8a575'))
    path=ROOT/filename
    ass.export(str(path))
    reopened=importers.importStep(str(path)).solids().vals()
    assert len(reopened)==len(pairs) and all(p.isValid() for p in reopened)
    with (ROOT/(path.stem+'_映射.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        c=csv.writer(f);c.writerow(['STEP件号','零件或占位名称']);c.writerows((f'P{i:02}',name) for i,name in enumerate(pairs,1))
    return len(reopened)


def run():
    import trimesh
    parts=fixed_parts()
    assert all(p.isValid() and len(p.Solids())==1 for p in parts.values())
    for i,(n,a) in enumerate(parts.items()):
        for n2,b in list(parts.items())[i+1:]:
            assert a.intersect(b).Volume()<1e-5,(n,n2)
    m1=mt_solution(parts,'车架与快换桥_安装.step')
    m2=mt_solution({**parts,**outlines()},'车架与行走浮舱_占位总装.step')
    specs=[]
    for name,p in parts.items():
        if name.startswith('后绑带'):
            continue
        part=p
        if '承托横杆' in name:
            part=p.translate((39,0,0)).rotate((0,0,0),(0,1,0),90).rotate((0,0,0),(0,0,1),45)
        bbox=part.BoundingBox()
        part=part.translate((-bbox.xmin,-bbox.ymin,-bbox.zmin))
        clean_name='浮舱承托横杆_打印2件' if '承托' in name else name
        dest=PRINT/(clean_name+'.stl')
        exporters.export(part,str(dest),tolerance=.035,angularTolerance=.12)
        mesh=trimesh.load_mesh(dest,process=True)
        assert mesh.is_watertight and mesh.is_winding_consistent and len(mesh.split())==1
        assert max(mesh.extents[:2])<=210
        b=p.BoundingBox(); center=p.Center()
        specs.append({'件名':clean_name,'数量':2 if '承托' in name else 1,
                      'PETG实心参考_g':p.Volume()*RHO,'体积_mm3':p.Volume(),'车身坐标质心_mm':[center.x,center.y,center.z],
                      '打印床占用XYZ_mm':list(map(float,mesh.extents)),'STL回读水密':bool(mesh.is_watertight)})
    (ROOT/'几何回读.json').write_text(json.dumps({'车架STEP实体':m1,'占位STEP实体':m2,'五个制造件名义实体重叠体积_mm3':0,
        '打印零件':specs},ensure_ascii=False,indent=2)+'\n')
    print(specs)
if __name__=='__main__':
    run()
