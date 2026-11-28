"""Project docking motion and collect the true upper-shell plan silhouette for board 2."""
from pathlib import Path
import bpy as b,numpy as np,json
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
R=Path(__file__).resolve().parents[1];C=R/'_cache';C.mkdir(exist_ok=True);s=b.context.scene
view=b.data.texts['RevM_views.py'].as_string()
def activate(n):exec(view,{'selected_view':n})
def centre(n):
    o=b.data.objects[n];return sum((o.matrix_world@V(k) for k in o.bound_box),V())/8
def project(p):
    v=world_to_camera_view(s,s.camera,p);return [v.x,1-v.y]
s.render.resolution_x=1200;s.render.resolution_y=564;s.render.resolution_percentage=100
motion={}
for name,frames in [('lock',[1]),('withdraw',[1,36]),('tip',list(range(36,83,2)))]:
    activate(name);points=[]
    for fr in frames:
        s.frame_set(fr);b.context.view_layer.update()
        points.append(project(centre('Dock.L.pad_polymer_face' if name=='lock' else 'bin_rim')))
    motion[name]=points
(C/'dock_projection.json').write_text(json.dumps(motion))
activate('hero')
tri=[]
for n in ('M.Skin.nose','M.Skin.service','M.Skin.aft'):
    o=b.data.objects[n].evaluated_get(b.context.evaluated_depsgraph_get());me=o.to_mesh();me.calc_loop_triangles();v=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',v);f=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',f);A=np.array(o.matrix_world)
    tri.append((v.reshape(-1,3)@A[:3,:3].T+A[:3,3])[f.reshape(-1,3)][:,:,:2]);o.to_mesh_clear()
np.save(C/'hullplan.npy',np.concatenate(tri))
