# Surface-registered graphics on the pressed front panel.
remove(('Body mark ',))
prefix='M.Skin.'
b.context.view_layer.update()
front=nose.evaluated_get(b.context.evaluated_depsgraph_get())
def hit(y,z):
    mtx=front.matrix_world;pt=mtx.inverted()@V((-2.0,y/1000,z/1000))
    ok,p,no,_=front.ray_cast(pt,mtx.inverted().to_3x3()@V((1,0,0)))
    if not ok:raise ValueError(('nose surface',y,z))
    n=(mtx.to_3x3().inverted().transposed()@no).normalized()
    if n.x>0:n=-n
    return (mtx@p+n*.0007)*1000,n
def ink(n,coords,ma):
    pts=[hit(y,z)[0] for y,z in coords];mesh(n,pts,[tuple(range(len(pts)))],ma)
ink('service_id_band',[(-820,568),(-373,568),(-344,604),(-790,604)],gr)
for i in range(3):
    y=-340+46*i
    ink('direction_bar'+str(i),[(y,568),(y+19,568),(y+49,604),(y+30,604)],cu)
for n,string,y,z,size,ma in [('front_code','Y X   /   M',-580,586,25,white),('model_family','Y E X U N',360,642,72,gr),('application','LAKE   /   GROUND',355,593,17,gr)]:
    p,no=hit(y,z);u=v((0,-1,0));up=no.cross(u).normalized();label(n,string,p+no*.65,u,up,size,ma)
