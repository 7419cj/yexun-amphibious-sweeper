"""Experimental replacement floor tongue and brush backing shoe. All dimensions in mm.
The inherited rotor and conveyor axes are not moved. The initial geometry is a proposal.
"""
from math import radians,sin,cos
def profile(gap=2.5,release=13.,rise=.66):
    # Upper wear face of a tapered sheet: thin on approach, stiffened after it clears ground.
    # The lowest tip radius in the supplied mesh is 137.132 mm, shaft height 138 mm.
    coords=[(-735,.105),(-728,.38),(-720,.83),(-713,.86),(-706,.74),(-700,rise)]
    for degree in list(range(-88,int(release),2))+[release]:
        a=radians(degree)
        r=137.132+gap*min(1,max(0,(degree+89)/18))
        x=-700+r*cos(a);z=max(rise,138+r*sin(a))
        coords.append((x,z))
    return coords

def keeper(radius=89.,first=177.,end_u=95.):
    # Under the CAD cleat envelope no stationary guide is permissible. The return
    # guide starts above the main-brush envelope and outside the tail cleat radius.
    bx,bz=-566.406,269.386
    a=radians(38);tx,tz=cos(a),sin(a);nx,nz=-tz,tx
    pts=[(bx+radius*cos(radians(d)),bz+radius*sin(radians(d))) for d in range(int(first),128,-2)]
    pts += [(bx+u*tx+radius*nx,bz+u*tz+radius*nz) for u in (0,22,54,end_u)]
    return pts

def layers(points, upper=False):
    """Wear surface and exterior points; model thickness follows the surface normal."""
    import math
    outer=[]
    for j,(x,z) in enumerate(points):
        a=points[max(0,j-1)];b=points[min(len(points)-1,j+1)]
        dx,dz=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dz)
        nx,nz=(dz/length,-dx/length) if not upper else (-dz/length,dx/length)
        thickness=1.5 if upper else min(2.4,max(.075,.75*z))
        outer.append((x+nx*thickness,z+nz*thickness))
    return list(points),outer

def install(scene,gap=1.,release=37.,rise=.65,with_mounts=True):
    import bpy
    from cassette_interfaces import finish
    key='R / 拾叶托板与尾鼓导罩'
    if scene.collection.children.get(key):raise RuntimeError('Receiving shoe is already fitted')
    col=bpy.data.collections.new(key);scene.collection.children.link(col)
    structure=finish('拾叶 / 不锈耐磨板',(.37,.406,.397),.79,.32)
    uppermat=finish('拾叶 / 暖石墨导罩',(.129,.174,.161),.62,.31)
    def shell(label,curve,outside,width,material):
        n=len(curve);vs=[]
        for y in (-width,width):
            vs.extend((x*.001,y*.001,z*.001) for x,z in curve+outside)
        fs=[]
        for i in range(n-1):
            j=i+1
            fs+= [(i,i+2*n,j+2*n,j),(i+n,j+n,j+3*n,i+3*n),
                  (i,j,j+n,i+n),(i+2*n,i+3*n,j+3*n,j+2*n)]
        for i in (0,n-1):
            q=(i,i+n,i+3*n,i+2*n)
            fs.append(q if i==0 else q[::-1])
        m=bpy.data.meshes.new(label);m.from_pydata(vs,[],fs);m.update()
        import bmesh
        bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(m);bm.free()
        obj=bpy.data.objects.new('Pickup.Shoe.'+label,m);col.objects.link(obj)
        obj.data.materials.append(material);obj['状态']='试验候选；尺寸假设，待样机验证。'
        obj['paved_group']='拾叶承接改件';return obj
    lower=profile(gap,release,rise);upper=keeper(49.5,210.)
    a,b=layers(lower)
    # One continuous tapered wear sheet: there is no unsupported butt seam between
    # the thin compliant entry lip and its supported, thicker aft sheet.
    lower_sheet=shell('顺行低唇与滚刷后下承接弧板',a,b,274,structure)
    lower_sheet['构造']='可拆连续耐磨片；首端渐薄，后部由左右承托耳板固定。落缘扫掠、地面高差与磨耗须在样机标定。'
    a,b=layers(upper,upper=True)
    shell('尾鼓上游导罩',a,b,272,uppermat)
    discharge=outlet()
    a,b=layers(discharge)
    plate=shell('头鼓剥离接收舌',a,b,258,structure)
    plate['尺寸依据']='名义试制。半宽258mm，法向板厚2.4mm，末端X464mm，机架侧支座安装。'
    if with_mounts:
        from pickup_shoe_mounts import install as fit_mounts, install_outlet
        fit_mounts(scene,col,lower,upper)
        install_outlet(scene,col,discharge)
    return col

def outlet(radius=48.,angle=-18.,slope=.48,x_exit=464.):
    """Front rounded peel edge and gravity tray at the head pulley, X/Z in mm."""
    ax,az=300.406,946.614
    a=radians(angle);x=ax+radius*cos(a);z=az+radius*sin(a)
    return [(x,z),(x+7,z-.8),(x+23,z-7.),(x+47,z-18.0),
            (x_exit,z-18-(x_exit-(x+47))*slope)]
