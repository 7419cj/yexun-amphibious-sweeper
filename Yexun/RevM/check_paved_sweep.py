"""Rotate the installed main-brush strips about their actual drum axis and test adjacent rigid geometry."""
from pathlib import Path
import hashlib
import json, math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

s=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
strips=[o for o in s.objects if o.name.startswith('roller_strip_') and not o.hide_render]
assert len(strips)==12
drum=next(o for o in s.objects if o.get('brush_role')=='drum' or o.name=='pickup_drum')
pts=[drum.matrix_world@Vector(k) for k in drum.bound_box]
pole=np.array([(min(v[i] for v in pts)+max(v[i] for v in pts))/2 for i in range(3)])
def snapshot(obj):
    evaluated=obj.evaluated_get(dg);mesh=evaluated.to_mesh()
    try:
        points=np.array([tuple(evaluated.matrix_world@v.co) for v in mesh.vertices])
        faces=[f.vertices[:] for f in mesh.polygons]
    finally:evaluated.to_mesh_clear()
    return points,faces
def nearby(lo,hi,low,high):
    return np.all(np.minimum(hi,high)-np.maximum(lo,low)>.000001)
shapes=[(o.name,*snapshot(o)) for o in strips]
vertices=np.vstack([p for _,p,_ in shapes]);rad=np.linalg.norm((vertices-pole)[:,[0,2]],axis=1).max()
lo=np.array([pole[0]-rad,vertices[:,1].min(),pole[2]-rad]);hi=np.array([pole[0]+rad,vertices[:,1].max(),pole[2]+rad])
fixed={};filaments=set()
for o in s.objects:
    if o.type not in ('MESH','CURVE') or o.hide_render:continue
    name=o.name
    if not (o.get('paved_group') in ('侧刷','可拆吸头','斜输送带') or name.startswith(('G10_Throat','incline_belt','belt_flight_','floating_front_deck','front_bumper','rail_'))):continue
    ev=o.evaluated_get(dg);b=np.array([tuple(ev.matrix_world@Vector(k)) for k in ev.bound_box])
    low=b.min(0);high=b.max(0)
    if not nearby(lo,hi,low,high):continue
    if o.get('paved_flexible'):filaments.add(name)
    p,f=snapshot(o);fixed[name]=(low,high,BVHTree.FromPolygons(p.tolist(),f))
hits={}
for angle in range(0,360,5):
    a=math.radians(angle);c=math.cos(a);t=math.sin(a)
    rot=np.array([[c,0,t],[0,1,0],[-t,0,c]])
    for name,p,f in shapes:
        pts=(p-pole)@rot.T+pole
        low=pts.min(0);high=pts.max(0);bvh=None
        for other,(fl,fh,tree) in fixed.items():
            if not nearby(low,high,fl,fh):continue
            if bvh is None:bvh=BVHTree.FromPolygons(pts.tolist(),f)
            if bvh.overlap(tree):hits.setdefault(other,set()).add(angle)
doc={'范围':'12 条主滚刷刷条每 5° 取样一周。以实际网格作刚性几何检查，侧刷按图示角度、喉板按名义开度，未模拟刷毛变形、带挡板循环、湿叶及连续接触。分别记录与邻近硬件及侧刷柔性刷丝的三角面相交。','角度步长_度':5,'位置数':72,'主刷条数':len(strips),'主轴中心XZ_mm':[round(pole[i]*1000,3) for i in (0,2)],'刷条最大回转半径_mm':round(float(rad)*1000,3),'进入回转包围盒的邻件':sorted(fixed),'刚性邻件交叉角度':{k:sorted(v) for k,v in sorted(hits.items()) if k not in filaments},'柔性刷丝交叉角度':{k:sorted(v) for k,v in sorted(hits.items()) if k in filaments}}
model_file=Path(bpy.data.filepath)
doc['总装文件']={'名称':model_file.name,'SHA256':hashlib.sha256(model_file.read_bytes()).hexdigest()}
Path(__file__).with_name('主刷条回转与相邻硬件.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
print('BRUSH SWEEP',len(fixed),[(o,len(q)) for o,q in hits.items()])
if bool(doc['刚性邻件交叉角度']):
    raise RuntimeError('刚性件网格交叉，详见输出 JSON。')
