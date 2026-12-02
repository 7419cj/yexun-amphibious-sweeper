"""Blender geometry readback, motion sweep and fixture checks, A1 assembly."""
from pathlib import Path
import math, os, runpy, json
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent
scene=bpy.context.scene
ops=runpy.run_path(str(ROOT/'install_drive.py'))
ops['install'](scene)
if not os.environ.get('YEXUN_DRIVE_READBACK'):
    path=str(Path(os.environ.get('TMPDIR','/tmp'))/'yexun-wheel-A1-checked.blend')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=path,compress=True)
    bpy.ops.wm.open_mainfile(filepath=path)
scene=bpy.context.scene
def geom(obj):
    return [obj.matrix_world@v.co for v in obj.data.vertices], [f.vertices[:] for f in obj.data.polygons]
def bbox(obj):
    verts=[obj.matrix_world@Vector(p) for p in obj.bound_box]
    return [(min(v[i] for v in verts),max(v[i] for v in verts)) for i in range(3)]
def cluster(objects):
    p=[];f=[]
    for obj in objects:
        vs,fs=geom(obj);off=len(p);p+=vs;f.extend([i+off for i in face] for face in fs)
    return BVHTree.FromPolygons(p,f),p
rotor_keys=('wheel-hub','hub-M2','hub-washer')
structural_keys=('hanger','nut','stud','front-cap','cap-lugs','cap-screws','torque-cradle','bush-in','bush-out')
def motor_deets(o,tag):
    return o.get('轮位','')==tag
report={'来源坐标':'A1模型，复制安装后保存并重新打开；mm','轮位':{}}
for tag in ('FR','FL','RR','RL'):
    sign=1 if tag[1]=='R' else -1;front=tag[0]=='F';x=-.0282 if front else .0664
    center=Vector((x,0,.0155))
    moving=[o for o in scene.objects if o.type=='MESH' and (
        o.name.startswith('L.Wheel.'+tag+'.') or o.name.startswith('M03 RevL '+tag+' ') or
        (motor_deets(o,tag) and o.get('构件','') in rotor_keys))]
    rotor,verts=cluster(moving)
    ys=[p.y*sign for p in verts]
    ymax=max(ys);ymin=min(ys);radius=max(math.hypot(p.x-x,p.z-.0155) for p in verts)
    fixed=[]
    for o in scene.objects:
        if o.type!='MESH' or o in moving or o.hide_render or o.get('构件','') in ('spindle','motor-D'):continue
        if not o.visible_get():continue
        bb=bbox(o)
        amin,amax=sorted([sign*q for q in bb[1]])
        if amax<ymin-.00001 or amin>ymax+.00001 or bb[0][0]>x+radius or bb[0][1]<x-radius or bb[2][0]>.0155+radius or bb[2][1]<.0155-radius:continue
        if max(b-a for a,b in bb)>.85:continue
        fixed.append(o)
    seen={}
    for o in fixed:
        p,faces=geom(o)
        for deg in range(0,360,5):
            mat=Matrix.Rotation(math.radians(deg),3,'Y')
            tree=BVHTree.FromPolygons([mat@(v-center)+center for v in p],faces)
            if rotor.overlap(tree):
                seen.setdefault(o.name,[]).append(deg)
    # Remove end screw and washer, withdraw the whole roller wheel normal to the chassis.
    detachable=[o for o in moving if o.get('构件') not in ('hub-M2','hub-washer')]
    wheel,parts_points=cluster(detachable)
    extraction_neighbors=[]
    withdrawal_hits={}
    for o in scene.objects:
        if o.type!='MESH' or o in moving or o.hide_render or not o.visible_get() or o.get('构件') in ('spindle','motor-D'):continue
        bb=bbox(o)
        amin,amax=sorted([sign*q for q in bb[1]])
        if amax<ymin-.00001 or amin>ymax+.012 or bb[0][0]>x+radius or bb[0][1]<x-radius or bb[2][0]>.0155+radius or bb[2][1]<.0155-radius:continue
        if max(b-a for a,b in bb)>.85:continue
        extraction_neighbors.append(o.name)
        pp,ff=geom(o)
        for half_mm in range(25):
            offset=Vector((0,sign*.0005*half_mm,0))
            displaced=BVHTree.FromPolygons([v-offset for v in pp],ff)
            if wheel.overlap(displaced):
                withdrawal_hits.setdefault(o.name,[]).append(half_mm*.5)
    frame=next(o for o in scene.objects if o.name.startswith('rail_' if front else 'rear_wheel_mount_riser') and ops['bbox_mid'](o)[1]*sign>0)
    ph,ff=geom(frame);frame_bvh=BVHTree.FromPolygons(ph,ff)
    through=[]
    frame_contact=[]
    for dx in ((-3.35,3.35) if front else (-2.45,2.45)):
        # Traverse the full solid rail along the actual rod centreline.
        p=Vector((x+dx*.001,.027*sign,.0366 if front else .03435))
        through.append(frame_bvh.ray_cast(p,Vector((0,sign,0)),.024)[0] is None)
        p.x+=.0011
        frame_contact.append(frame_bvh.ray_cast(p,Vector((0,sign,0)),.024)[0] is not None)
    assert all(through+frame_contact), (tag,through,frame_contact)
    # Distinct potential overlaps of the hanger with existing structure (nominal touching faces excluded by CAD design).
    hanger=next(o for o in scene.objects if motor_deets(o,tag) and o.get('构件')=='hanger')
    studied=[o for o in scene.objects if o.name.startswith(('rail_','rear_wheel_outrigger','rear_wheel_mount_riser','Paved.Belt.侧板','Paved.Belt.闭环','可拆轮驱干盒'))]
    hp,hf=geom(hanger)
    nearby=[]
    for o in studied:
        if o==frame:continue
        b0,b1=bbox(hanger),bbox(o)
        if min(min(s[1],h[1])-max(s[0],h[0]) for s,h in zip(b0,b1))<=.00005:continue
        pp,ff=geom(o)
        if BVHTree.FromPolygons(hp,hf).overlap(BVHTree.FromPolygons(pp,ff)):
            nearby.append(o.name)
    report['轮位'][tag]={'转动构件组对象数':len(moving),'转动件最大半径_mm':round(radius*1000,3),
        '转动件内侧至中心面_mm':round(ymin*1000,3),'转动件外侧至中心面_mm':round(ymax*1000,3),
        '非轴对称静止件运动邻件':[o.name for o in fixed],'轮组72相位表面相交':seen,'支架与其他已检实体穿入':nearby,
        '卸下外端螺钉垫片后的轮组外抽12mm_25个采样位置相交':withdrawal_hits,'抽出筛选邻件':extraction_neighbors,
        '车架孔中心射线直通':through,'孔边1.1mm有实体':frame_contact}
report['设计值_mm']={'旧轴插入':[1.6,2.6],'D孔啮入':[7.05,8.05],'最长轴端间隙':.35,
   '衬套内径':5.06,'空心轮轴外径':5.,'轮轴双扁夹宽':4.24,'轮毂配孔夹宽':4.30,
   '衬套工作带中心距':2.325,'内挡肩到内衬套':.09,'毂内挡肩到外衬套':.18,'端盖出轴孔':3.70,'端盖厚':1.20,'支架车架孔径':1.82}
(ROOT/'模型轮驱装配与转动复核.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(report)
