from pathlib import Path
import bpy as b,numpy as np,json
P=Path(__file__).resolve().parent;s=b.context.scene;txt=b.data.texts['结构视图.py'].as_string();exec(txt,{})
b.context.view_layer.update();dep=b.context.evaluated_depsgraph_get();arr={};order=[]
for o in s.objects:
 if o.hide_render or o.type not in ('MESH','CURVE'):continue
 obj=o.evaluated_get(dep);me=obj.to_mesh();me.calc_loop_triangles()
 vs=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',vs);tr=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',tr)
 if len(vs)==0 or len(tr)==0:obj.to_mesh_clear();continue
 T=np.array(obj.matrix_world);vs=(vs.reshape(-1,3)@T[:3,:3].T+T[:3,3])*1000
 num=len(order);order.append(o.name);arr[f'v{num}']=vs.astype(np.float32);arr[f'f{num}']=tr.reshape(-1,3);obj.to_mesh_clear()
np.savez(P/'evaluated.npz',**arr);(P/'mesh_names.json').write_text(json.dumps(order,ensure_ascii=False))
print('MESHES',len(order),flush=True)
