"""Shared with form.py. Contact-side bumpers and quarter-turn service tabs."""
from mathutils.bvhtree import BVHTree
from mathutils import Matrix
def head(name,p,n):
    # Recessed hex socket with a real closed socket floor, normal to the skin.
    n=n.normalized();u=(V((0,0,1)) if abs(n.z)<.9 else V((1,0,0))).cross(n).normalized();v0=n.cross(u)
    verts=[];faces=[];N=30
    for r,h,hexagon in ((.0068,0,False),(.0068,.0014,False),(.0058,.0021,False),(.0029,.0021,True),(.0029,.0006,True)):
        for i in range(N):
            a=2*math.pi*i/N
            fac=math.cos(math.pi/6)/math.cos((a+math.pi/6)%(math.pi/3)-math.pi/6) if hexagon else 1
            verts.append(p+n*h+fac*r*(u*math.cos(a)+v0*math.sin(a)))
    for j in range(4):
        for i in range(N):faces.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
    faces.append(tuple(range(4*N,5*N)));me=b.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();new(name,me,graph)
for sgn in (-1,1):
    for u,v0 in ((.07,.23),(.12,.78),(.94,.24),(.94,.80)):
        p=front_point(u,v0,sgn,.0074);no=(front_point(u,v0,sgn,.0084)-p).normalized()
        head('guard socket '+str((sgn,u,v0)),p,no)
# Stamped satin-metal pads sit on the solid side shoulders and follow the bonnet curvature.
bonnet=b.data.objects['bonnet_rear'];world=bonnet.matrix_world.copy();surf=BVHTree.FromObject(bonnet,b.context.evaluated_depsgraph_get())
def crown(x,y,offset):
    p,n,_,_=surf.ray_cast(world.inverted()@V((x,y,1.55)),world.inverted().to_3x3()@V((0,0,-1)))
    if p is None:raise ValueError((x,y))
    no=(world.to_3x3().inverted().transposed()@n).normalized()
    return world@p+no*offset
for k in (-1,1):
    def tab(u,v):
        x=.405+.416*u+.027*v
        y=k*(.270+.046*u+(.019+.038*math.sin(math.pi*u))*v)
        return crown(x,y,.003+.005*math.sin(math.pi*u)*math.sin(math.pi*v))
    o=grid('canopy service runner '+str(k),tab,copper,26,8,.0028,'bonnet')
    for j in range(3):
        def pad(u,v):
            x=.504+.057*j+.018*u+.009*v
            y=k*(.294+.012*j+.026*v)
            return crown(x,y,.0085)
        grid('canopy grip insert '+str((k,j)),pad,rub,6,5,.001,'bonnet')
