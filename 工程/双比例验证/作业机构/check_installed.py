"""Reopen A0, install C and test geometrical passage through the fitted side screen."""
from pathlib import Path
import json
import sys
import runpy
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
scene=bpy.context.scene
tag='M' if ('1to10' in bpy.data.filepath or scene.name.startswith('1:10')) else 'F'
k=0.1 if tag=='M' else 1.0
group=runpy.run_path(str(root/'install_screen.py'))['install'](scene,tag)
bpy.context.view_layer.update()
def mesh_data(o):
    w=o.matrix_world
    return [w@v.co for v in o.data.vertices], [list(f.vertices) for f in o.data.polygons]
def tree(o):
    verts,faces=mesh_data(o)
    return BVHTree.FromPolygons(verts,faces)
plate=next(o for o in group.objects if '可抽侧筛 A1' in o.name)
named=[o for o in scene.objects if o.type=='MESH']
bin_obj=next(o for o in named if o.name.split('.')[0]=='bin')
bvh=tree(plate)
v_bin=tree(bin_obj)
width, pitch, count=(5,9,5) if tag=='F' else (.8,1.35,3)
probes=0
area=0
clear_area=0
for c in [534*k,621*k,708*k,795*k,842*k]:
    for j in range(count):
        x=c+(j-(count-1)/2)*pitch
        for ix in range(5):
            xx=x+(-.4+ix*.2)*width
            # Midpoints of each 1mm equivalent band, including both covered rail bands.
            for iz in range(348):
                pos=Vector((xx,345*k,(405+iz+.5)*k))*.001
                clear=all(t.ray_cast(pos,(0,1,0),.060*k)[0] is None for t in (bvh,v_bin))
                cell=width/5*k
                area+=cell
                clear_area+=clear*cell
                probes+=1
assert abs(clear_area-count*5*width*(348-20)*k) < .02
# Sweep the full screen along the original bin's vertical extraction route. Inward
# offset 0.06 mm at full size separates intended flush back-stop contact from penetration.
# The rim, collector roof, fixed guides, weir and bin are checked independently.
near=[o for o in named if o!=plate and (o.name.split('.')[0] in ('bin','bin_rim','bin_vacuum_fixed_roof') or
       o.name.startswith(('screen_guide_','inlet_float_weir','dual_bay_partition','M06｜固定仓壁支点')))]
verts,faces=mesh_data(plate)
others=[(o.name,tree(o)) for o in near]
hits={}
for d in range(0,461,5):
    off=Vector((0,-.00006*k,.001*d*k))
    moving=BVHTree.FromPolygons([v+off for v in verts],faces)
    for name,t in others:
        if moving.overlap(t):
            hits.setdefault(name,[]).append(d*k)
report={'scale':tag,'installed_meshes':len(group.objects),'ray_samples':probes,
        'total_slot_area_mm2':round(area,3),'direct_clear_area_mm2':round(clear_area,3),
        'lift_sample_count':93,'lift_distance_mm':460*k,
        'lift_swept_neighbours':[name for name,t in others],
        'lift_contacts_mm':{name:[min(ds),max(ds)] for name,ds in hits.items()}}
print(report)
(root/(tag+'-装配复核.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
