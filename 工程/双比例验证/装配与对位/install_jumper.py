"""Model battery to control-box jumper in installed coordinates. All distances in mm."""
import csv
from math import acos, ceil, tan
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def rounded_centreline(anchors, radius):
    path=[anchors[0]]
    for a,b,c in zip(anchors,anchors[1:],anchors[2:]):
        u,v=a-b,c-b
        u,v=u/np.linalg.norm(u),v/np.linalg.norm(v)
        angle=acos(float(np.clip(u@v,-1.,1.)))
        tangent=radius/tan(angle/2)
        if tangent > .48*min(np.linalg.norm(a-b),np.linalg.norm(c-b)):
            raise ValueError("Bend extends past adjacent straight")
        q0,q1=b+u*tangent,b+v*tangent
        axis=(u+v)/np.linalg.norm(u+v)
        centre=b+axis*np.hypot(radius,tangent)
        va,vb=(q0-centre)/radius,(q1-centre)/radius
        arc=acos(float(np.clip(va@vb,-1.,1.)))
        for t in np.linspace(0,1,max(3,ceil(radius*arc/.25))+1):
            w=(np.sin((1-t)*arc)*va+np.sin(t*arc)*vb)/np.sin(arc)
            path.append(centre+radius*w)
    return np.array([*path,anchors[-1]])


def install(scene,folder):
    obj=next(o for o in scene.objects if o.name.startswith("battery_loom"))
    # Terminate against the pack top and the controller underside, leaving the board keepout intact.
    anchors=np.array([(-10,16,25.5),(-10,18,29.0),(-10,23,31.0),(-10,28.7,31.0),
                      (-10,28.7,42.0),(-14.6,47,61.5)],dtype=float)
    path=rounded_centreline(anchors,2.5)
    obj.data.splines.clear()
    spline=obj.data.splines.new("POLY")
    spline.points.add(len(path)-1)
    inv=obj.matrix_world.inverted()
    for pt,co in zip(spline.points,path):
        p=inv@Vector(co/1000)
        pt.co=(*p,1)
    route_dir=folder/"模型_线束"
    route_dir.mkdir(exist_ok=True)
    with (route_dir/"电池跳线中心线_mm.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f)
        w.writerow(("点序","世界X_mm","Y_mm","Z_mm"))
        for i,point in enumerate(path,1): w.writerow((i,*np.round(point,5)))
    points=[]
    for a,b in zip(path,path[1:]):
        points.extend(np.linspace(a,b,ceil(np.linalg.norm(b-a)/.25)+1))
    pmin,pmax=path.min(axis=0),path.max(axis=0)
    checked=0
    hits=[]
    region=("M01 ","M02 ","M03 ","M04 ","M05 ","M06 ","M08 ","M09 ")
    for peer in scene.objects:
        if peer.type!="MESH" or peer.hide_render or not any(c.name.startswith(region) for c in peer.users_collection):
            continue
        verts=[peer.matrix_world@v.co*1000 for v in peer.data.vertices]
        if not verts:continue
        lo,hi=np.min(verts,axis=0),np.max(verts,axis=0)
        if np.any(np.maximum(pmin-1,lo)>np.minimum(pmax+1,hi)):continue
        t=BVHTree.FromPolygons(verts,[p.vertices[:] for p in peer.data.polygons])
        checked+=1
        if any(t.find_nearest(Vector(p),1)[0] is not None for p in points):
            hits.append(peer.name)
    assert not hits,hits
    obj["设计弯曲半径_mm"]=2.5
    obj["端接"]="包顶出线，板盒底面端接；壳内接线、跳线插头与拉脱固持待选型"
    return {"中心线长_mm":round(float(np.linalg.norm(np.diff(path,axis=0),axis=1).sum()),2),
            "设计弯曲半径_mm":2.5,"采样步长不超过_mm":.25,"抽查半径_mm":1.0,
            "包围盒通过初筛的待核物体数":checked,"路径邻近网面":hits,
            "适用范围":"候选中心线周围净空抽样。端子外形、格兰、电缆供应商弯曲限值、装拆路径待核。"}
