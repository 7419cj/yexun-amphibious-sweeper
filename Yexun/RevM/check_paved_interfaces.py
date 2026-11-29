"""Screen the as-installed four service groups for cross-assembly mesh intersections."""
from itertools import combinations
from pathlib import Path
import hashlib
import json
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
groups={}
bounds={}
cache={}
def evaluated_bounds(part):
    obj=part.evaluated_get(dg)
    pts=[obj.matrix_world@Vector(p) for p in obj.bound_box]
    return tuple((min(q[i] for q in pts),max(q[i] for q in pts)) for i in range(3))
def mesh_tree(part):
    if part.name not in cache:
        obj=part.evaluated_get(dg);mesh=obj.to_mesh()
        try:
            cache[part.name]=BVHTree.FromPolygons([obj.matrix_world@v.co for v in mesh.vertices],[f.vertices[:] for f in mesh.polygons])
        finally:obj.to_mesh_clear()
    return cache[part.name]
for part in scene.objects:
    if part.type not in ('CURVE','MESH') or part.hide_render:continue
    group=part.get('paved_group')
    if group is None:
        if part.name.startswith(('incline_belt','belt_flight_','conveyor_cheek')):group='斜输送带'
        elif part.name.startswith(('roller_strip_','pickup_drum')):group='主滚刷'
        elif any(c.name.startswith('02 土面适配件') for c in part.users_collection):group='可拆吸头'
        elif part.name.startswith(('brush_tuft','brush_disk','brush_bristle')):group='侧刷'
    if group is not None:
        groups.setdefault(group,[]).append(part)
        bounds[part.name]=evaluated_bounds(part)
assert len(groups)==4,groups.keys()
report=[]
for a,b in combinations(sorted(groups),2):
    pairs=[];bristles=[]
    for part_a in groups[a]:
        bb=bounds[part_a.name]
        for part_b in groups[b]:
            bc=bounds[part_b.name]
            if any(min(e[1],f[1])-max(e[0],f[0])<=1.e-6 for e,f in zip(bb,bc)):continue
            if mesh_tree(part_a).overlap(mesh_tree(part_b)):
                container=bristles if part_a.get('paved_flexible') or part_b.get('paved_flexible') else pairs
                container.append([part_a.name,part_b.name])
    report.append({'机构':[a,b],'刚性包络有交叉的物件对':pairs,'涉及柔性刷丝的交叉对':bristles})
doc={'验证范围':'名义静止姿态。使用求值后的网格，按四组两两筛查包围盒正向重叠超过 0.001 mm 的三角面交叉。未计入几何体完全包容、弹性变形、公差链、磨损及线束动态。各机构内部连接及调隙另按专项检查。','检查组物件数':{k:len(groups[k]) for k in sorted(groups)},'跨组结果':report}
model_file=Path(bpy.data.filepath)
doc['总装文件']={'名称':model_file.name,'SHA256':hashlib.sha256(model_file.read_bytes()).hexdigest()}
output=Path(__file__).with_name('硬地清扫跨机构静态复核.json')
output.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
print('PAVED INTERFACE AUDIT',[(r['机构'],len(r['刚性包络有交叉的物件对']),len(r['涉及柔性刷丝的交叉对'])) for r in report])
if any(row['刚性包络有交叉的物件对'] for row in report):
    raise RuntimeError('刚性件网格交叉，详见输出 JSON。')
