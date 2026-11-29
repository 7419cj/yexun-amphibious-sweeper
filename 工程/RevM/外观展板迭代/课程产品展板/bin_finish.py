"""Photo-study return lip and floats, in the envelope of the two original parts."""
import math
import bpy
from mathutils import Vector

def update(parts):
    # A rounded return at the rim and radiused float ends stay within the inherited bounds.
    def finish(name, rgb, metallic, roughness):
        m=bpy.data.materials.new(name);m.use_nodes=True
        sh=m.node_tree.nodes.get('Principled BSDF')
        sh.inputs['Base Color'].default_value=(*rgb,1)
        sh.inputs['Metallic'].default_value=metallic;sh.inputs['Roughness'].default_value=roughness
        return m
    def shellmesh(obj,verts,faces,mat):
        mesh=bpy.data.meshes.new(obj.name+' / rounded')
        inv=obj.matrix_world.inverted()
        mesh.from_pydata([inv@Vector(v) for v in verts],[],faces);mesh.update()
        mesh.materials.append(mat);obj.data=mesh
        for f in mesh.polygons:f.use_smooth=True
    def refbox(obj):
        pts=[obj.matrix_world@Vector(v) for v in obj.bound_box]
        return [min(v[i] for v in pts) for i in range(3)],[max(v[i] for v in pts) for i in range(3)]
    rim=parts['bin_rim'];lo,hi=refbox(rim);cx,cy,cz=[(a+b)/2 for a,b in zip(lo,hi)]
    half=.011;rx=(hi[0]-lo[0])/2-half;ry=(hi[1]-lo[1])/2-half;corner=.029
    route=[]
    for i,(u,v) in enumerate([(rx-corner,ry-corner),(-rx+corner,ry-corner),(-rx+corner,-ry+corner),(rx-corner,-ry+corner)]):
        for k in range(19):
            a=i*math.pi/2+k*math.pi/36;nx,ny=math.cos(a),math.sin(a)
            route.append((cx+u+corner*nx,cy+v+corner*ny,nx,ny))
    def squircle(t):return math.copysign(abs(t)**.66,t)
    verts=[];faces=[];N=32
    for x,y,nx,ny in route:
        for j in range(N):
            a=math.tau*j/N;r=half*squircle(math.cos(a))
            verts.append((x+r*nx,y+r*ny,cz+(hi[2]-lo[2])*.5*squircle(math.sin(a))))
    for i in range(len(route)):
        for j in range(N):
            k=(i+1)%len(route);h=(j+1)%N;faces.append((i*N+j,k*N+j,k*N+h,i*N+h))
    shellmesh(rim,verts,faces,finish('Rim / satin champagne alloy',(.34,.27,.185),.76,.32))
    for name,obj in parts.items():
        if not name.startswith('weir_side_float_'):continue
        lo,hi=refbox(obj);cx,cy,cz=[(a+b)/2 for a,b in zip(lo,hi)]
        rad=(hi[2]-lo[2])/2;length=(hi[1]-lo[1])/2;rounding=.007
        profile=[]
        for j in range(11):
            a=j*math.pi/20
            profile.append((-length+rounding*(1-math.cos(a)),rad-rounding+rounding*math.sin(a)))
        profile += [(-y,r) for y,r in reversed(profile)]
        vs=[];fs=[];count=64
        for y,r in profile:
            for j in range(count):
                a=j*math.tau/count;vs.append((cx+r*math.cos(a),cy+y,cz+r*math.sin(a)))
        for i in range(len(profile)-1):
            for j in range(count):
                k=(j+1)%count;fs.append((i*count+j,(i+1)*count+j,(i+1)*count+k,i*count+k))
        fs += [tuple(range(count)),tuple(reversed(range(len(vs)-count,len(vs))))]
        shellmesh(obj,vs,fs,finish('Float / terracotta elastomer',(.42,.13,.047),.03,.49))
        obj.data.polygons[-1].use_smooth=False;obj.data.polygons[-2].use_smooth=False
