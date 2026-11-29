"""Extract installed transverse stations, leaf-bin walls and belt flights for a 2D contact experiment.

blender -b 叶巡_多地表清扫总装.blend -P extract_belt_section.py -- /tmp/belt_section.json
"""
import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector

scene=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
cli=argparse.ArgumentParser();cli.add_argument('output',type=Path);cli.add_argument('--y',type=float,nargs='+',default=[-.170013,.000013,.150013]);args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
stations=args.y
prefix='Paved.Belt.'
bounds=(-.765,1.02,.145,1.21)
out=[{} for _ in stations]
ids={}
for ob in scene.objects:
    if ob.type!='MESH' or ob.hide_render or ob.name.startswith('STAGE '):
        continue
    ev=ob.evaluated_get(dg)
    box=[ev.matrix_world@Vector(p) for p in ev.bound_box]
    bb=[(min(v[i] for v in box),max(v[i] for v in box)) for i in range(3)]
    if ob.name in [prefix+'主动鼓.筒体',prefix+'从动鼓.筒体','pickup_drum','bin','bin_rim','washthrough_floor_screen','gill_screen_5mm']:
        ids[ob.name]=bb
    if not ob.name.startswith('roller_strip_') and (bb[0][0]>bounds[1] or bb[0][1]<bounds[0] or bb[2][0]>bounds[3] or bb[2][1]<bounds[2]):
        continue
    planes=[(i,y) for i,y in enumerate(stations) if bb[1][0]<y<bb[1][1]]
    if not planes:continue
    mesh=ev.to_mesh()
    try:
        pts=[ev.matrix_world@v.co for v in mesh.vertices]
        mesh.calc_loop_triangles()
        tris=[tri.vertices[:] for tri in mesh.loop_triangles]
        for i,y in planes:
            segs=set()
            for a,b,c in tris:
                po=[pts[a],pts[b],pts[c]];ends=[]
                for p,q in zip(po,po[1:]+po[:1]):
                    if (q.y-y)*(p.y-y)>=0:continue
                    f=(y-p.y)/(q.y-p.y)
                    ends.append((round(p.x+(q.x-p.x)*f,7),round(p.z+(q.z-p.z)*f,7)))
                if len(ends)==2 and ends[0]!=ends[1]:
                    segs.add(tuple(sorted(ends)))
            if segs:out[i][ob.name]=sorted(segs)
    finally: ev.to_mesh_clear()
source=Path(bpy.data.filepath)
result={'source':source.name,'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'units':'metres, world X/Z','y':stations,'boxes':ids,'sections':out}
path=args.output
path.write_text(json.dumps(result,separators=(',',':')))
print('sections',[(len(s),sum(map(len,s.values()))) for s in out])
