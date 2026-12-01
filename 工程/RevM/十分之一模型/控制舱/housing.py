"""Build a removable electronics enclosure and verify its frame interfaces, mm."""
from pathlib import Path
import cadquery as cq
ROOT=Path(__file__).resolve().parent
def box(l,w,h,x=0,y=0,z=0):
    return cq.Workplane().box(l,w,h,centered=(True,True,False)).translate((x,y,z))
def cyl(r,h,x,y,z):
    return cq.Workplane().circle(r).extrude(h).translate((x,y,z))
# Existing chassis holes at x=-95/-67, y=+/-37, top face z=3.
beam=box(9,80,3)
for sign in (-1,1):
    beam=beam.cut(cyl(.8,5,0,sign*37,-1))
    beam=beam.union(box(7,7,51,0,sign*33,3)).cut(cyl(.8,9,0,sign*33,46))
body=box(76,60,40).cut(box(71,55,40,z=2))
for x in (-23,5):
    for s in (-1,1):
        body=body.union(box(8,7,3,x,s*32)).cut(cyl(1.15,5,x,s*33,-1))
for x in (-27,27):
    for y in (-18,18):
        body=body.union(cyl(3,5,x,y,2)).cut(cyl(.8,5,x,y,3))
lid=box(76,60,2.4)
for x in (-34,34):
    for y in (-26,26):
        body=body.union(cyl(3.5,38,x,y,2)).cut(cyl(.8,8,x,y,33))
        lid=lid.cut(cyl(1.15,4,x,y,-1))
# Raised tie saddles on the inside face (lid printed outer face down).
for x in (-17,17):
    for y,width in ((-9,30),(16.5,21)):
        saddle=box(6,width,4,x,y,2.4).cut(box(3,width+1,1.6,x,y,3.2))
        lid=lid.union(saddle)
# Potted wire tail ferrules: two separate bundles; positive X faces aft.
for y in (-12,12):
    body=body.cut(cq.Solid.makeCylinder(4,6,cq.Vector(34,y,21),cq.Vector(1,0,0)))
# Four individual aft uprights leave the collection drawer path open.
upright=box(8,5,54,0,35.5)
upright=upright.union(box(8,7,9,0,34.5,45)).cut(cyl(.8,8,0,37,-1)).cut(cyl(.8,8,0,33,47))
tray=box(62,44,2)
for x in range(-24,25,8):
    for y in range(-16,17,8):
        tray=tray.cut(box(3.4,2,4,x,y,-1))
for x in (-27,27):
    for y in (-18,18):tray=tray.cut(cyl(1.15,4,x,y,-1))
aft_body=body
for side in (-1,1):
    aft_body=aft_body.union(box(8,7,3,-33,side*32)).cut(cyl(1.15,5,-33,side*33,-1))
parts={'driver_shell':aft_body,'bridge':beam,'shell':body,'lid':lid,'driver_upright':upright,'driver_tray':tray}
for name,obj in parts.items():
    assert obj.val().isValid() and len(obj.solids().vals())==1,name
    cq.exporters.export(obj,str(ROOT/(name+'.stl')))
in_use_lid=lid.rotate((0,0,0),(1,0,0),180).translate((-72,0,100.4))
mounted=[('controller_lid',in_use_lid),('controller_shell',body.translate((-72,0,57))),
         ('bridge_front',beam.translate((-95,0,3))),('bridge_aft',beam.translate((-67,0,3)))]
# Include nominal board and populated connector/loom clearance volumes.
mounted+= [('signal_board',box(62,44,1.6,-72,0,64)),
           ('s3_envelope',box(64,28,12,-72,9,82)),
           ('pico_envelope',box(52,21,10,-72,-16.5,84))]
mounted.extend([('driver_shell',aft_body.translate((62,0,57))),('driver_lid',in_use_lid.translate((134,0,0))),
                ('driver_tray',tray.translate((62,0,64)))])
for x in (29,67):
    for side in (-1,1):
        post=upright if side==1 else upright.mirror('XZ')
        mounted.append((f'driver_post_{x}_{side}',post.translate((x,0,3))))
for state in ('充满','收拢'):
    assembly=cq.Assembly()
    for shape,path,loc,_ in cq.Assembly.load(str(ROOT.parent/'充气浮囊'/(state+'.step'))):
        key=path.split('/')[-1]
        if key.startswith(('07_dry_box','08_dry_lid','27_bridge')):continue
        world=shape.located(loc)
        if key.startswith('01_chassis'):
            for x in (29,67):
                for y in (-37,37):world=world.cut(cyl(1.15,5,x,y,-1).val())
            cq.exporters.export(world,str(ROOT/'frame.stl'))
            shape,loc=world,cq.Location()
        for name,new in mounted:
            assert new.intersect(world).val().Volume()<.01,(key,name)
        assembly.add(shape,loc=loc,name=key)
    for i,(name,s) in enumerate(mounted):
        for other,obj in mounted[:i]:
            assert s.intersect(obj).val().Volume()<.01,(name,other)
        assembly.add(s,name=name)
    assembly.save(str(ROOT/(state+'总装.step')))
