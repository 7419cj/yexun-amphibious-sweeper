"""Run in original Blender RevM donor. Wheel pod stays in old pose; fixed frame rises."""
import bpy,csv,os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
root=Path(__file__).resolve().parent
dg=bpy.context.evaluated_depsgraph_get()
def geometry(obj):
    ev=obj.evaluated_get(dg)
    mesh=ev.to_mesh()
    pts=[ev.matrix_world@v.co for v in mesh.vertices]
    tree=BVHTree.FromPolygons(pts,[f.vertices[:] for f in mesh.polygons])
    ev.to_mesh_clear()
    return tree
baseline=[]
for obj in list(bpy.context.scene.objects):
    if obj.type!='MESH' or obj.hide_render or obj.name.startswith('STAGE'):continue
    bb=[obj.matrix_world@Vector(p) for p in obj.bound_box]
    baseline.append((obj,tuple(min(p[i] for p in bb) for i in range(3)),tuple(max(p[i] for p in bb) for i in range(3))))
cache={};rows=[]
for label in ('fixed','moving'):
    bpy.ops.wm.stl_import(filepath=str(root/'fit_mesh'/(label+'.stl')),global_scale=.001)
    envelope=bpy.context.object
    for x in (-.282,.664):
        for y in (-.545,.545):
            for lift in (0,.02,.04):
                # Relative to the frame. Moving cassette retracts down with wheel.
                offset=float(os.getenv('POD_OFFSET_MM','0'))/1000
                envelope.scale.y=.001 if y>0 else -.001
                envelope.location=(x+float(os.getenv('POD_X_MM','0'))/1000,y+(offset if y>0 else -offset),.399-(lift if label=='moving' else 0))
                bpy.context.view_layer.update()
                tree=geometry(envelope)
                boxes=[envelope.matrix_world@Vector(p) for p in envelope.bound_box]
                for obj,lo,hi in baseline:
                    wheel=obj.name.startswith(('L.Wheel.','M.Wheel.','M.CAD.wheel_'))
                    # Plate adapter, mount bridge and wheel-side drive follow the wheel.
                    # Evaluate in donor frame by shifting cassette up for wheel pairs.
                    dz=lift if wheel else 0
                    if any(max(p[i] for p in boxes)+(dz if i==2 else 0)<lo[i] or
                           min(p[i] for p in boxes)+(dz if i==2 else 0)>hi[i] for i in range(3)):continue
                    if obj not in cache:cache[obj]=geometry(obj)
                    if dz:
                        envelope.location.z+=dz
                        bpy.context.view_layer.update()
                        probe=geometry(envelope)
                        envelope.location.z-=dz
                        bpy.context.view_layer.update()
                    else:probe=tree
                    if probe.overlap(cache[obj]):rows.append([label,x,y,int(lift*1000),obj.name])
    bpy.data.objects.remove(envelope,do_unlink=True)
with (root/('RevM接口干涉'+os.getenv('POD_OFFSET_MM','')+os.getenv('POD_X_MM','')+'.csv')).open('w') as f:
    w=csv.writer(f);w.writerow(['part','wheel_x_m','wheel_y_m','lift_mm','donor_part']);w.writerows(rows)
print('Intersections',len(rows))
