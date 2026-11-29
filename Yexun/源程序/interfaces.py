"""Machined/folded RevM interface parts. Units mm in the RevL assembly frame.
Each part's extents and material are recorded alongside native STEP geometry.
Run in CPython with CadQuery and NumPy before building the Blender master.
"""
from pathlib import Path
import math,json,tempfile
import cadquery as cq
import numpy as np
M=Path(__file__).resolve().parents[1];out=M/'制造接口';out.mkdir(exist_ok=True)
cache=M/'_cache';cache.mkdir(exist_ok=True)
assy=cq.Assembly(name='RevM_interfaces');meta={};mesh={}
def box(c,d,r=0):
    p=cq.Workplane('XY').box(*d)
    if r:p=p.edges('|Z').fillet(r)
    return p.val().translate(c)
def cyl(r,h,c,axis):
    return cq.Solid.makeCylinder(r,h,cq.Vector(*c),cq.Vector(*axis))
def add(name,shape,material,group):
    assert shape.isValid() and shape.Volume()>0,name
    assy.add(shape,name=name,color=cq.Color(*tuple(int({'iv':'#ded3be','gr':'#34323a','al':'#969da4','cu':'#af603a','blk':'#26262a','st':'#babec1'}[material][i:i+2],16)/255 for i in (1,3,5))))
    verts,faces=shape.tessellate(.25,.16)
    mesh[name+'v']=np.asarray([v.toTuple() for v in verts],dtype=np.float32)
    mesh[name+'f']=np.asarray(faces,dtype=np.int32)
    bb=shape.BoundingBox()
    meta[name]={'material':material,'group':group,'bbox_mm':[round(x,3) for x in (bb.xmin,bb.ymin,bb.zmin,bb.xmax,bb.ymax,bb.zmax)],'volume_cm3':round(shape.Volume()/1000,4)}
def folded_side(k):
    # Pierced cheek in the floodable outer jacket; independent flotation wall is inboard.
    poly=[(-956,555),(-829,641),(-612,715),(-359,727),(193,696),(333,673),(285,655),(-366,680),(-619,668),(-812,603),(-933,545)]
    skin=cq.Workplane('XZ').polyline(poly).close().extrude(3).val()
    bb=skin.BoundingBox();skin=skin.translate((0,k*1134-(bb.ymin+bb.ymax)/2,0))
    for i in range(8):
        x=-545+23*i;z=699
        cutter=box((x,k*1134,z),(12,18,31),2.5)
        skin=skin.cut(cutter)
    for x,z in [(-829,623),(-607,696),(-335,704),(254,675)]:
        skin=skin.cut(cyl(3.25,20,(x,k*1134-10,z),(0,1,0)))
    return skin
for k in (-1,1):
    add('flank_louver_'+str(k),folded_side(k),'gr','shell')
    # Flanged lifting eye plate welded to a longitudinal leg, bolted through a bridge shoe.
    for x in (-390,550):
        y=k*702
        foot=box((x,y,738),(76,68,8),5)
        for dx in (-26,26):
            for dy in (-22,22):foot=foot.cut(cyl(4.5,12,(x+dx,y+dy,732),(0,0,1)))
        post=box((x,y,800),(51,10,128)).fuse(cyl(25.5,10,(x,y-5,866),(0,1,0))).fuse(box((x,y,859),(51,10,18)))
        post=post.cut(cyl(10,16,(x,y-8,868),(0,1,0)))
        add('lifting_eye_'+str(x)+'_'+str(k),foot.fuse(post).clean(),'st','frame')
    # Removable wear collar and deflector ring, inboard of the moving tread.
    for xc in (-282,664):
        def sleeve(ro,ri,y1,y2):
            p=(xc,545*k-k*y1,155);a=(0,-k,0)
            return cyl(ro,y2-y1,p,a).cut(cyl(ri,y2-y1,p,a))
        add('wheel_carrier_'+str(xc)+'_'+str(k),sleeve(34,26,54,83).fuse(sleeve(40,26,80,83)).clean(),'al','wheel')
        for j,(lo,hi) in enumerate(((56,66),(70,80))):
            add('wheel_outer_race_'+str(xc)+'_'+str(k)+'_'+str(j),sleeve(26,23.7,lo,hi),'st','wheel')
            add('wheel_inner_race_'+str(xc)+'_'+str(k)+'_'+str(j),sleeve(19.5,16,lo,hi),'st','wheel')
        add('wheel_mud_lip_'+str(xc)+'_'+str(k),sleeve(26,16.2,54,55.8),'blk','wheel')
# Cold plate seated on existing PDU mounting plane; fins on a sealed extruded exterior plate.
plate=box((76,456,643.5),(91,82,6),4)
for x in (39,113):
    for y in (423,489):plate=plate.cut(cyl(2.7,10,(x,y,638),(0,0,1)))
add('pdu_coldplate',plate,'al','pdu')
# Shore station lock bolt bracket at right pivot, separate from extraction channel.
br=box((1962,583,760),(117,14,132),5).cut(cyl(10.3,26,(1962,568,786),(0,1,0)))
for x in (1917,2007):
    for z in (714,805):br=br.cut(cyl(4.3,22,(x,572,z),(0,1,0)))
add('station_lock_bracket',br,'al','dock')
# Foundation base plates for the perimeter guards.
for x in (1135,2280,3390):
    for k in (-1,1):
        bp=box((x,905*k,9),(110,110,10),7)
        for dx in (-36,36):
            for dy in (-36,36):bp=bp.cut(cyl(5.5,14,(x+dx,905*k+dy,2),(0,0,1)))
        add('station_foot_'+str(x)+'_'+str(k),bp,'gr','dock')
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reserve import blocks
for j,side,foam in blocks():
    for k in (-1,1):
        add('reserve_block_'+str(k)+'_'+str(j)+'_'+str(side),foam.translate((0,k*934,0)),'iv','reserve')
assy.save(str(out/'RevM_interfaces.step'))
np.savez_compressed(cache/'interfaces.npz',**mesh)
(out/'零部件清单.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
print('STEP parts',len(meta),flush=True)
