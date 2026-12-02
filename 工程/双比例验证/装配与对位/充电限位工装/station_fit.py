"""Audit the named STEP fixture against evaluated A1 Blender scenes; millimetres.

Run with system Python having FreeCAD/Part/Import. Requires blender on PATH.
python3 station_fit.py  [A1 .blend directory]
"""
from pathlib import Path
import sys


def extract_scene(dest):
    import json
    import bpy
    import numpy as np
    scene=bpy.context.scene
    # Include normally excluded envelope collections, evaluating their real positions.
    def include(layer):
        layer.collection.hide_viewport=False
        layer.hide_viewport=False
        layer.exclude=False
        for child in layer.children:
            include(child)
    include(bpy.context.view_layer.layer_collection)
    for obj in scene.objects:
        obj.hide_viewport=False
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    rows=[]
    for obj in scene.objects:
        if obj.type not in ('MESH','CURVE','SURFACE'):continue
        evaluated=obj.evaluated_get(graph)
        mesh=evaluated.to_mesh()
        try:
            if len(mesh.vertices)==0:continue
            pos=np.empty(len(mesh.vertices)*3,dtype=np.float32)
            mesh.vertices.foreach_get('co',pos)
            matrix=np.array(evaluated.matrix_world)
            xyz=1000*(pos.reshape(-1,3)@matrix[:3,:3].T+matrix[:3,3])
            row={'name':obj.name,'lo':xyz.min(axis=0).tolist(),'hi':xyz.max(axis=0).tolist()}
            if obj.name.startswith('浮动座弹性导向参考'):row['points']=xyz.tolist()
            rows.append(row)
        finally:evaluated.to_mesh_clear()
    Path(dest).write_text(json.dumps(rows,ensure_ascii=False))


def check(prefix,scene_json,folder):
    import json, math, hashlib, itertools
    import FreeCAD as A,Import
    rows=json.loads(scene_json.read_text())
    full=prefix=='整机'
    dx=2 if full else .5
    lateral=8 if full else 2
    tx=next(r for r in rows if r['name'].startswith('发射端密封盒包络'))
    origin=[tx['lo'][0]]+[(tx['hi'][i]+tx['lo'][i])/2 for i in (1,2)]
    def role(r):
        n=r['name']
        if n.startswith('止挡支架包络'):return '拆除旧止挡板'
        if n.startswith('发射端密封盒包络'):return '拆除有源盒'
        if n.startswith('浮动座弹性导向参考'):return '拆除原示意弹簧'
        if n.startswith(('inductive_receiver_face','车端密封接收盒')):return '保留接收端'
        if n.startswith('站口导向基准'):return '保留站口导向'
        return '保留其他'
    for r in rows:
        for key in ('lo','hi'):
            r[key]=[x-o for x,o in zip(r[key],origin)]
    doc=A.newDocument('station')
    model=folder/f'{prefix}_M10双向限位台架.step'
    Import.insert(str(model),doc.Name)
    parts={o.Label:o.Shape for o in doc.Objects if o.Name.startswith('Part__Feature')}
    assert len(parts)==19
    def bbox(shape):
        b=shape.BoundBox
        return [b.XMin,b.YMin,b.ZMin],[b.XMax,b.YMax,b.ZMax]
    def gap(a,b,c,d):
        return math.sqrt(sum(max(x-v,u-y,0)**2 for x,y,u,v in zip(a,b,c,d)))
    def swept(a,b,move):
        if not move:return a,b
        # Intersecting pitch/yaw axes at the center of the face. R = Rz(yaw) Ry(pitch).
        s=math.sin(math.radians(1.5)); c=math.cos(math.radians(1.5))
        X,Y,Z=[max(abs(x),abs(y)) for x,y in zip(a,b)]
        pad=[dx+(1-c*c)*X+s*(Y+Z),lateral+s*X+(1-c)*Y+s*s*Z,lateral+s*X+(1-c)*Z]
        return [x-y for x,y in zip(a,pad)],[x+y for x,y in zip(b,pad)]
    detail=[]
    springs={}
    for n,shape in parts.items():
        a,b=bbox(shape)
        moving=n.startswith(('cross_','spacer_','inert_'))
        c,d=swept(a,b,moving)
        for r in rows:
            rr=role(r)
            if rr.startswith('拆除'):
                if rr=='拆除原示意弹簧' and gap(a,b,r['lo'],r['hi'])<1e-6:
                    # A curve skin vertex strictly inside an imported STEP solid proves collision.
                    points=[[x-o for x,o in zip(q,origin)] for q in r['points']]
                    count=sum(shape.isInside(A.Vector(*v),1.e-6,False) for v in points)
                    if count:springs.setdefault(r['name'],{})[n]=int(count)
                continue
            detail.append((gap(c,d,r['lo'],r['hi']),gap(a,b,r['lo'],r['hi']),n,r['name'],rr))
    A.closeDocument(doc.Name)
    others=[x for x in detail if x[-1]=='保留其他']
    guide=[x for x in detail if x[-1]=='保留站口导向']
    rx=[x for x in detail if x[-1]=='保留接收端']
    retained=sorted(detail)
    def describe(row):
        return dict(全行程包络间距下界_mm=round(row[0],4),名义同件包络间距下界_mm=round(row[1],4),工装实体=row[2],原装配件=row[3])
    def ranges(r):
        return [list(map(lambda n:round(n,4),r[k])) for k in ('lo','hi')]
    nearest={}
    for record in retained:
        nearest.setdefault(record[3],record)
    return dict(基准STEP=model.name,STEP_SHA256=hashlib.sha256(model.read_bytes()).hexdigest(),
                局部原点整车坐标_mm=[round(n,4) for n in origin],原装配受检网格与曲线数=len(rows),
                STEP实体数=len(parts),许可坐标外包_mm_deg=dict(X=dx,Y=lateral,Z=lateral,俯仰=1.5,偏航=1.5),
                标志件局部包围盒_mm={r['name']:ranges(r) for r in rows if role(r)!='保留其他'},
                弹簧表面严格落入各STEP实体的采样顶点数=springs,
                未移除零件最近=describe(retained[0]),车端=describe(min(rx)),导向=describe(min(guide)),其余=describe(min(others)),
                全行程包围盒重合的保留对数=sum(row[0]<1e-6 for row in retained),
                最近保留件=[describe(x) for x in list(nearest.values())[:5]])


def main():
    import json, subprocess
    from tempfile import TemporaryDirectory
    folder=Path(__file__).resolve().parent
    baseline=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else folder.parent/'装配'
    try:import FreeCAD
    except ImportError:sys.path.append('/usr/lib/freecad-python3/lib')
    result={}
    with TemporaryDirectory() as tmp:
        for prefix in ('整机','模型'):
            blend=baseline/f'{prefix}_A1候选.blend'
            out=Path(tmp)/(prefix+'.json')
            subprocess.run(['blender','-b',str(blend),'-P',__file__,'--','--extract-station',str(out)],
                           check=True,stdout=subprocess.DEVNULL)
            result[prefix]=check(prefix,out,folder)
            import hashlib
            result[prefix]['A1文件_SHA256']=hashlib.sha256(blend.read_bytes()).hexdigest()
    (folder/'A1原装配接口核对.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')


if __name__=='__main__':
    if '--extract-station' in sys.argv:extract_scene(sys.argv[-1])
    else:main()
