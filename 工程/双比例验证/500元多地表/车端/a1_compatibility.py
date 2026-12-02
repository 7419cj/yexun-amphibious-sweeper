"""Run with CadQuery Python and Blender executable on PATH to compare against the A1 model scene."""
from pathlib import Path
import sys, json, hashlib


def check(mesh_dir):
    import bpy
    import numpy as np
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    def include(layer):
        layer.collection.hide_viewport=False; layer.hide_viewport=False;layer.exclude=False
        for child in layer.children:include(child)
    include(bpy.context.view_layer.layer_collection)
    for ob in bpy.context.scene.objects:ob.hide_viewport=False
    bpy.context.view_layer.update()
    dep=bpy.context.evaluated_depsgraph_get()
    fixed=[]
    for n,p,f in json.loads((mesh_dir/'候选.json').read_text()):
        ps=np.asarray(p); fixed.append((n,ps.min(axis=0),ps.max(axis=0),
            BVHTree.FromPolygons([Vector(v) for v in p],f,all_triangles=True),ps))
    result={name:[] for name,*_ in fixed}; count=0
    def inside(q,tree):
        origin=Vector(q)
        ray=Vector((.75413,.38173,.99977)).normalized()
        n=0
        while True:
            pt,_,idx,_=tree.ray_cast(origin,ray)
            if idx is None:return bool(n%2)
            n+=1;origin=pt+.0001*ray
    for obj in bpy.context.scene.objects:
        if obj.type not in ('MESH','CURVE','SURFACE'):continue
        ev=obj.evaluated_get(dep);m=ev.to_mesh()
        try:
            if not len(m.vertices):continue
            count+=1
            raw=np.empty(3*len(m.vertices),dtype=np.float32);m.vertices.foreach_get('co',raw)
            mat=np.array(ev.matrix_world);ps=1000*(raw.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])
            mn,mx=ps.min(axis=0),ps.max(axis=0)
            candidates=[t for t in fixed if np.all(mx>=t[1]-1e-6) and np.all(t[2]>=mn-1e-6)]
            if not candidates:continue
            faces=[p.vertices[:] for p in m.polygons]
            tree=BVHTree.FromPolygons([Vector(p) for p in ps],faces)
            for name,lo,hi,other,ov in candidates:
                if tree.overlap(other):
                    reason='表面相触或相交'
                elif inside(ps[0],other):reason='原对象采样点在新件内'
                else:
                    edge={}
                    for p in m.polygons:
                        for e in p.edge_keys:edge[e]=edge.get(e,0)+1
                    if not all(c==2 for c in edge.values()) or not inside(ov[0],tree):continue
                    reason='新件采样点在原闭合件内'
                result[name].append([obj.name,reason])
        finally:ev.to_mesh_clear()
    (Path(__file__).resolve().parent/'原A1相交核对.json').write_text(json.dumps({'受检实际网格与曲线':count,'检测输入':Path(bpy.data.filepath).name,'输入装配SHA256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'候选三角网格SHA256':hashlib.sha256((mesh_dir/'候选.json').read_bytes()).hexdigest(),'逐件发现':result},ensure_ascii=False,indent=2)+'\n')
    print({k:len(v) for k,v in result.items()})


if 'bpy' in sys.modules:
    check(Path(sys.argv[-1]))
else:
    import tempfile,subprocess
    from build_carrier import fixed_parts,ROOT
    scene=ROOT.parents[1]/'装配与对位/装配/模型_A1候选.blend'
    with tempfile.TemporaryDirectory() as tmp:
        directory=Path(tmp);rows=[]
        for name,shape in fixed_parts().items():
            pts,faces=shape.tessellate(.025,.12)
            rows.append((name,[p.toTuple() for p in pts],faces))
        (directory/'候选.json').write_text(json.dumps(rows))
        subprocess.run(['blender','-b',str(scene),'-P',str(Path(__file__).resolve()),'--',tmp],check=True)
