from pathlib import Path
import bpy as b,json,math
from mathutils import Vector as V
M=Path(__file__).resolve().parents[1];s=b.context.scene;code=b.data.texts['RevM_views.py'].as_string()
def setview(n):exec(code,{'selected_view':n})
setview('hero');home={o.name:o.matrix_world.copy() for o in s.objects if o.get('M_enabled')}
setview('exploded');moved=sum(bool(o.get('M_displaced')) for o in s.objects);setview('hero')
error=max(max(abs(o.matrix_world[i][j]-home[o.name][i][j]) for i in range(4) for j in range(4)) for o in s.objects if o.name in home)
assert error<.000005
shots=json.loads(s['RevM_cameras'])
lenses={n:b.data.objects[c].data.lens for n,(c,_) in shots.items()}
assert all(50<=v<=85 for v in lenses.values())
for n in ('lock','withdraw','tip'):
    setview(n);assert s.frame_current==shots[n][1]
setview('hero')
# Ray origins just outside each exterior optical window. Include the vehicle itself; exclude environment.
rays={}
def cast(name,p,d):
    dep=b.context.evaluated_depsgraph_get();d=V(d).normalized();origin=V(p)
    ok,hit,n,idx,obj,mat=s.ray_cast(dep,origin,d,distance=4)
    rays[name]=dict(origin_m=list(origin),direction=list(d),first_return_geometry=obj.name if ok else None,distance_m=round((hit-origin).length,4) if ok else None)
for i in range(8):
    a=i*math.pi/4;axis=V((math.cos(a),math.sin(a),0));cast('crown_'+str(i),V((.646,0,1.324))+axis*.079,axis)
cast('zenith',(.646,0,1.352),(0,0,1));cast('nadir',(-1.205,.770,.254),(0,0,-1));cast('stereo',(.338,0,1.299),(-1,0,0))
centres=dict(rays)
for key,r in centres.items():
    axis=V(r['direction']);origin=V(r['origin_m'])
    u=(V((0,0,1)) if abs(axis.z)<.9 else V((1,0,0))).cross(axis).normalized();w=axis.cross(u).normalized()
    wh=(math.tan(math.radians(40)),math.tan(math.radians(27.5))) if key=='stereo' else (math.tan(math.radians(13.5))/math.sqrt(2),)*2
    for a,c in ((-1,-1),(-1,1),(1,-1),(1,1)):cast(key+'_corner_'+str((a,c)),origin,axis+u*wh[0]*a+w*wh[1]*c)
corners={k:v for k,v in rays.items() if k not in centres}
files=[im.name for im in b.data.images if im.source=='FILE' and im.filepath and not im.packed_file and not Path(b.path.abspath(im.filepath)).exists()]
out=dict(blender=b.app.version_string,cameras_mm=lenses,exploded_parts=moved,max_home_matrix_difference=error,unresolved_file_images=files,axis_raycast_at_4m=centres,corner_rays=corners)
(M/'工程验证/总装视场检查.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print('M validation',moved,error,files,rays)
