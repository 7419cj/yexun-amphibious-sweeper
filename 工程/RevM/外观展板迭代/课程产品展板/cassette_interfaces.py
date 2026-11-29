"""Replace the old latch space reservation with a bolt-on receiver and retractable pin.
Mesh dimensions use metres. New interfaces are provisional, sized for the nominal assembly.
"""
import math
import bpy
from mathutils import Vector


def finish(name, color, metallic, roughness):
    material=bpy.data.materials.new(name)
    material.diffuse_color=(*color,1)
    material.use_nodes=True
    shader=material.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Metallic'].default_value=metallic
    shader.inputs['Roughness'].default_value=roughness
    return material


class Parts:
    def __init__(self,collection):
        self.collection=collection

    def mesh(self,name,points,faces,material,parent=None,edge=0,smooth=False):
        data=bpy.data.meshes.new(name)
        data.from_pydata(points,[],faces)
        data.update()
        data.materials.append(material)
        obj=bpy.data.objects.new(name,data)
        self.collection.objects.link(obj)
        obj.parent=parent
        if smooth:
            for face in data.polygons:face.use_smooth=True
        if edge:
            bevel=obj.modifiers.new('机加工倒角','BEVEL')
            bevel.width=edge
            bevel.segments=3
            obj.modifiers.new('端面法线','WEIGHTED_NORMAL')
        return obj

    def section(self,name,profile,y,width,mat,parent=None,edge=.001):
        n=len(profile)
        points=[(x,y+side*width/2,z) for side in (-1,1) for x,z in profile]
        faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
        faces.extend((j,j+n,(j+1)%n+n,(j+1)%n) for j in range(n))
        return self.mesh(name,points,faces,mat,parent,edge)

    def box(self,name,center,size,mat,parent=None,edge=.002):
        x,y,z=center;a,b,c=[v/2 for v in size]
        return self.section(name,[(x-a,z-c),(x+a,z-c),(x+a,z+c),(x-a,z+c)],y,2*b,mat,parent,edge)

    def shaft(self,name,a,b,r,mat,parent=None,bore=0,n=36):
        a,b=Vector(a),Vector(b)
        axis=(b-a).normalized()
        u=axis.orthogonal().normalized()
        v=axis.cross(u)
        pts=[]
        for radius in ([r,bore] if bore else [r]):
            for end in (a,b):
                for j in range(n):
                    ang=math.tau*j/n
                    pts.append(end+radius*(u*math.cos(ang)+v*math.sin(ang)))
        faces=[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        if bore:
            for j in range(n):
                k=(j+1)%n
                faces.extend([(2*n+j,3*n+j,3*n+k,2*n+k),(j,2*n+j,2*n+k,k),(n+j,n+k,3*n+k,3*n+j)])
        else:faces.extend([tuple(reversed(range(n))),tuple(range(n,2*n))])
        obj=self.mesh(name,pts,faces,mat,parent)
        for poly in obj.data.polygons[:n]:poly.use_smooth=n>8
        return obj


def fit_vehicle(scene):
    orig=scene.objects['bin_latch_envelope']
    for col in list(orig.users_collection):
        if col in list(scene.collection.children_recursive) and not col.library:col.objects.unlink(orig)
    col=bpy.data.collections.new('04 车端仓锁与锁耳')
    scene.collection.children.link(col)
    fab=Parts(col)
    steel=finish('换仓 / 拉丝不锈钢',(.34,.39,.39),.85,.26)
    black=finish('换仓 / 石墨阳极氧化',(.042,.060,.062),.68,.33)
    gold=finish('换仓 / 锁耳衬套',(.46,.22,.061),.68,.32)
    # Receiver follows the cassette. Meshes are authored in the assembled coordinate system.
    parent=scene.objects['bin'].parent
    if parent and scene.objects.get(parent.name) is None:
        col.objects.link(parent)
    def cassette(obj):
        obj['cassette_fit']=True
        obj.parent=parent
        obj.matrix_parent_inverse=parent.matrix_world.inverted()
        return obj
    eye=cassette(fab.shaft('仓锁 / 可更换锁耳',(.895,.3895,.415),(.895,.398,.415),.018,gold,bore=.0075))
    eye['exchange_role']='cassette_eye'
    for sign in (-1,1):
        x=.895+sign*.021
        cassette(fab.box('仓锁 / 安装耳翼',(x,.391,.415),(.015,.004,.020),steel))
        cassette(fab.shaft('仓锁 / 锁耳固定件',(x,.385,.415),(x,.396,.415),.004,black,n=6))
    housing=fab.shaft('仓锁 / 执行器筒体',(.895,.407,.415),(.895,.469,.415),.020,black,bore=.0068)
    housing['exchange_role']='vehicle_lock'
    for x in (.873,.917):
        fab.box('仓锁 / 固定耳座',(x,.421,.405),(.015,.039,.020),black)
        fab.shaft('仓锁 / 安装螺钉',(x,.42,.385),(x,.42,.411),.0042,steel,n=6)
    pin=fab.shaft('仓锁 / 弹簧锁销',(.895,.3905,.415),(.895,.444,.415),.006,steel)
    pin['exchange_role']='lock_pin'
    fab.shaft('仓锁 / 防水接插件',(.895,.469,.415),(.895,.481,.415),.009,gold,n=12)
