"""Check optical self-occlusion and static clearance to functional neighbours of the new trim."""
from pathlib import Path
import json,sys,csv
R=Path(__file__).resolve().parents[1];M=R.parent;O=R/'检查';O.mkdir(exist_ok=True);C=R/'_cache';C.mkdir(exist_ok=True)
if 'bpy' in sys.modules:
    import bpy as b,numpy as np
    wrapper=(M/'源程序/inspect_master.py').read_text().replace("M/'工程验证/总装视场检查.json'","O/'视场与复位.json'")
    exec(compile(wrapper,'inherited master checks','exec'),{'O':O,'__file__':__file__})
    dep=b.context.evaluated_depsgraph_get()
    groups={'front':('M2.front guard','M2.wear rib','M2.return highlight','M2.guard socket'),'side':('M2.flank ',),'top':('M2.canopy ',),'optics':('bow_vision_island','bow_sonar_','bow_reflector_','bow_trim','bow_camera_'),'inlet':('bow_intake_grid_','pickup_drum','roller_strip_'),'sideSensors':('L.Side.',),'tank':('internal_tank_',),'roofHead':('L.Top.','oak_pro_poe','camera_foot','L.Scan.')}
    arrays={}
    for tag,pre in groups.items():
        verts=[];faces=[];offset=0
        for o in b.context.scene.objects:
            if o.hide_render or o.type!='MESH' or not o.name.startswith(pre):continue
            ev=o.evaluated_get(dep);m=ev.to_mesh();m.calc_loop_triangles()
            v=np.empty(len(m.vertices)*3,'f');f=np.empty(len(m.loop_triangles)*3,'i');m.vertices.foreach_get('co',v);m.loop_triangles.foreach_get('vertices',f);T=np.array(ev.matrix_world)
            verts.append((v.reshape(-1,3)@T[:3,:3].T+T[:3,3])*1000);faces.append(f.reshape(-1,3)+offset);offset+=len(v)//3;ev.to_mesh_clear()
        if offset==0:raise ValueError(tag)
        arrays[tag+'v']=np.concatenate(verts);arrays[tag+'f']=np.concatenate(faces)
    np.savez(C/'fit.npz',**arrays)
else:
    import numpy as np,fcl
    d=np.load(C/'fit.npz')
    def body(n):
        v=d[n+'v'];f=d[n+'f'];g=fcl.BVHModel();g.beginModel(len(f),len(v));g.addSubModel(v,f);g.endModel();return fcl.CollisionObject(g)
    results=[]
    for a,n in [('front','optics'),('front','inlet'),('side','sideSensors'),('side','tank'),('top','roofHead')]:
        v=fcl.distance(body(a),body(n),fcl.DistanceRequest(),fcl.DistanceResult())
        results.append([a,n,round(float(v),3)])
    baseline=json.loads((M/'工程验证/总装视场检查.json').read_text());current=json.loads((O/'视场与复位.json').read_text())
    hits=lambda d,k:{n:r['first_return_geometry'] for n,r in d[k].items() if r['first_return_geometry']}
    assert hits(baseline,'axis_raycast_at_4m')==hits(current,'axis_raycast_at_4m') and hits(baseline,'corner_rays')==hits(current,'corner_rays')
    with (O/'外饰件名义间隙.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['外饰组','功能组','最小表面距离_mm']);w.writerows(results)
    assert min(r[-1] for r in results)>0
    print(results)
