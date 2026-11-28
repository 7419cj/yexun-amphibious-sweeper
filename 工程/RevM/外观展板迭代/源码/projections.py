"""Generate technical passes and exploded-view leader anchors from the M.2 master."""
from pathlib import Path
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
import bpy as b,json
R=Path(__file__).resolve().parents[1];cache=R/'_cache';cache.mkdir(exist_ok=True);s=b.context.scene
views=b.data.texts['RevM_views.py'].as_string()
def activate(name):exec(views,{'selected_view':name})
def proj(p):
    q=world_to_camera_view(s,s.camera,p)
    return [round(q.x,5),round(1-q.y,5)]
activate('exploded');s.render.resolution_x=1840;s.render.resolution_y=int(1840*.86);s.render.resolution_percentage=100;b.context.view_layer.update()
points={}
for label,name in [('测距冠','L.Top.crown_cap'),('检修中罩','M.Skin.service'),('湿叶筛箱','bin'),('内置浮舱','internal_tank_-1'),('滚刷轴','pickup_drum')]:
    o=b.data.objects[name];c=sum((o.matrix_world@V(c) for c in o.bound_box),V())/8
    points[label]=proj(c)
(cache/'爆炸图引线.json').write_text(json.dumps(points,ensure_ascii=False,indent=2))
activate('hero');s.render.engine='CYCLES';s.cycles.samples=1;s.cycles.max_bounces=1;s.cycles.use_denoising=False;s.render.film_transparent=True
s.render.resolution_x=1100;s.render.resolution_y=704;s.render.resolution_percentage=100
layer=b.context.view_layer;layer.use_pass_normal=True;layer.use_pass_object_index=True
for i,o in enumerate(s.objects):
    if o.type in ('MESH','CURVE','FONT'):o.pass_index=i+1
s.use_nodes=True;nt=s.node_tree;nt.nodes.clear();rl=nt.nodes.new('CompositorNodeRLayers')
for key,socket in [('ids','IndexOB'),('normals','Normal')]:
    node=nt.nodes.new('CompositorNodeOutputFile');node.base_path=str(cache);node.format.file_format='OPEN_EXR';node.format.color_depth='32';node.file_slots[0].path=key+'_';nt.links.new(rl.outputs[socket],node.inputs[0])
s.render.filepath=str(cache/'pass.png');b.ops.render.render(write_still=True)
