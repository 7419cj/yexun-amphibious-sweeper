"""Export the evaluated bin assembly as true triangle meshes for dry-leaf contact."""
from pathlib import Path
import gzip
import hashlib
import json
import sys
import bpy

model=Path(bpy.data.filepath)
destination=Path(sys.argv[sys.argv.index('--')+1])
graph=bpy.context.evaluated_depsgraph_get()
main_parts={'bin','bin_rim','washthrough_floor_screen','gill_screen_5mm',
            'bin_vacuum_fixed_roof','dual_bay_partition'}
families=('inlet_','screen_guide','screen_rest','weir_','floor_nut_','floor_fastener_')
surfaces={}
for part in bpy.context.scene.objects:
    if part.type!='MESH' or part.hide_render:
        continue
    if part.name not in main_parts and not part.name.startswith(families):
        continue
    obj=part.evaluated_get(graph)
    mesh=obj.to_mesh()
    try:
        # Centimetres improve numerical conditioning of thin, millimetre-scale contacts.
        vertices=[[round(v*100,7) for v in obj.matrix_world@p.co] for p in mesh.vertices]
        mesh.calc_loop_triangles()
        surfaces[part.name]=[vertices,[list(f.vertices) for f in mesh.loop_triangles]]
    finally:
        obj.to_mesh_clear()
assert main_parts<=surfaces.keys()
payload={'source':model.name,'sha256':hashlib.sha256(model.read_bytes()).hexdigest(),
         'units':'cm','geometry':surfaces}
with gzip.open(destination,'wt',encoding='utf-8') as file:
    json.dump(payload,file,separators=(',',':'))
print('BIN CONTACT',len(surfaces),'native meshes',sum(len(m[1]) for m in surfaces.values()),'triangles')
