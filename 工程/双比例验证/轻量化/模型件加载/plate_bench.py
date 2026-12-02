"""Full-thickness test coupons cut from the 1:10 roof STL, MITC4 plate FE, dimensions in mm.

python plate_bench.py A0_folder lightened_folder output_folder
Inputs are the released A0 package and the lightweight 候选件 directory.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from manifold3d import Manifold

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from panel_review import read_stl, closed_solid, write_stl

BOUNDS = (-25., 47., 12., 66.)
SUPPORT = (-19., 41.)
CENTER = (11.,39.)
PUNCH = (8.,14.,36.,42.)
# Effective properties along first/second in-plane print directions and transverse shear.
MATERIALS = {
    "等向参考": (1800.,1800.,.35,1800./2.7,1800./2.7,1800./2.7),
    "打印0度情景": (1800.,1250.,.32,520.,420.,350.),
    "打印90度情景": (1250.,1800.,.32*1250/1800,520.,350.,420.),
}
MAX_FORCE=.3


def stencil(xi, eta, dx, dy):
    a=np.array([-1.,1.,1.,-1.]); b=np.array([-1.,-1.,1.,1.])
    return (1+a*xi)*(1+b*eta)/4, a*(1+b*eta)/(2*dx), b*(1+a*xi)/(2*dy)


def matrices(xi,eta,dx,dy):
    N,Nx,Ny=stencil(xi,eta,dx,dy)
    B=np.zeros((3,12)); B[0,1::3]=Nx; B[1,2::3]=Ny
    B[2,1::3]=Ny; B[2,2::3]=Nx
    S=np.zeros((2,12))
    # Rectangular MITC4 assumed shear strains from the four edge-midpoint tying points.
    for sign in (-1.,1.):
        n, gx, _=stencil(0,sign,dx,dy)
        fac=.5*(1+sign*eta)
        S[0,::3]+=fac*gx; S[0,1::3]-=fac*n
        n, _, gy=stencil(sign,0,dx,dy)
        fac=.5*(1+sign*xi)
        S[1,::3]+=fac*gy; S[1,2::3]-=fac*n
    return N,B,S


def height_field(tri, x, y):
    lo=np.full(x.shape,np.inf); hi=np.full(x.shape,-np.inf)
    for p,a,b in tri:
        dx1,dy1,dz1=a-p; dx2,dy2,dz2=b-p
        det=dx1*dy2-dy1*dx2
        if abs(det)<1e-9:continue
        mask=(x>=min(p[0],a[0],b[0])-1e-7)&(x<=max(p[0],a[0],b[0])+1e-7)&(y>=min(p[1],a[1],b[1])-1e-7)&(y<=max(p[1],a[1],b[1])+1e-7)
        if not np.any(mask):continue
        inds=np.flatnonzero(mask); u=((x[inds]-p[0])*dy2-(y[inds]-p[1])*dx2)/det
        v=((y[inds]-p[1])*dx1-(x[inds]-p[0])*dy1)/det
        inside=(u>=-1.e-7)&(v>=-1.e-7)&(u+v<=1.0000001)
        z=p[2]+u[inside]*dz1+v[inside]*dz2
        inds=inds[inside];lo[inds]=np.minimum(lo[inds],z);hi[inds]=np.maximum(hi[inds],z)
    assert np.all(np.isfinite(hi)) and np.all(hi-lo>.93)
    return lo,hi


def mesh_system(step,tri):
    x=np.arange(BOUNDS[0],BOUNDS[1]+step/2,step)
    y=np.arange(BOUNDS[2],BOUNDS[3]+step/2,step)
    X,Y=np.meshgrid(x,y); nodes=np.arange(X.size).reshape(X.shape)
    indices=np.array([nodes[:-1,:-1].ravel(),nodes[:-1,1:].ravel(),
                      nodes[1:,1:].ravel(),nodes[1:,:-1].ravel()]).T
    dof=(indices[:,:,None]*3+np.arange(3)).reshape(-1,12)
    x0=X[:-1,:-1].ravel(); y0=Y[:-1,:-1].ravel()
    fixed=np.flatnonzero(np.isclose(X.ravel(),SUPPORT[0])|np.isclose(X.ravel(),SUPPORT[1]))*3
    center=nodes[np.isclose(Y,CENTER[1]) & np.isclose(X,CENTER[0])][0]*3
    qps=[]
    force=np.zeros(X.size*3)
    for xi in (-1/np.sqrt(3),1/np.sqrt(3)):
        for eta in (-1/np.sqrt(3),1/np.sqrt(3)):
            N,B,S=matrices(xi,eta,step,step)
            qx=x0+.5*step*(1+xi); qy=y0+.5*step*(1+eta)
            low,high=height_field(tri,qx,qy)
            mask=(qx>=PUNCH[0])&(qx<=PUNCH[1])&(qy>=PUNCH[2])&(qy<=PUNCH[3])
            values=MAX_FORCE/36*step**2/4*N
            np.add.at(force,dof[mask,::3].reshape(-1),np.tile(values,mask.sum()))
            qps.append((B,S,high-low,qx,qy))
    assert np.isclose(force.sum(),MAX_FORCE)
    return X,Y,dof,fixed,center,qps,force


def solve(system,step,properties):
    X,Y,dof,fixed,center,qps,force=system
    ex,ey,nu,gxy,gxz,gyz=properties
    nuy=nu*ey/ex
    D=np.array([[ex,nu*ey,0],[nu*ey,ey,0],[0,0,gxy*(1-nu*nuy)]])/(1-nu*nuy)
    G=(5/6)*np.diag([gxz,gyz])
    ke=np.zeros((len(dof),12,12))
    for B,S,t,_,_ in qps:
        ke+=((t**3/12)[:,None,None]*(B.T@D@B)+t[:,None,None]*(S.T@G@S))*step**2/4
    n=len(force)
    matrix=coo_matrix((ke.ravel(),(np.repeat(dof,12,axis=1).ravel(),np.tile(dof,12).ravel())),
                      shape=(n,n)).tocsr()
    free=np.setdiff1d(np.arange(n),fixed)
    u=np.zeros(n);u[free]=spsolve(matrix[free][:,free],force[free])
    r=matrix@u-force
    assert abs(-r[fixed].sum()-MAX_FORCE)<5e-6
    sigma=[];away=[];maxw=abs(u[::3]).max()
    for B,_,t,qx,qy in qps:
        stress=(u[dof]@B.T@D.T)*(t/2)[:,None]
        sx,sy,tau=stress.T
        eq=np.sqrt(sx*sx+sy*sy-sx*sy+3*tau*tau)
        sigma.extend(eq)
        mask=(abs(qx-SUPPORT[0])>2)&(abs(qx-SUPPORT[1])>2)&((abs(qx-CENTER[0])>5)|(abs(qy-CENTER[1])>5))
        away.extend(eq[mask])
    right=np.flatnonzero(np.isclose(X.ravel(),SUPPORT[1]))*3
    left=np.flatnonzero(np.isclose(X.ravel(),SUPPORT[0]))*3
    return dict(单元数=len(dof),自由度=n,中心位移_mm=float(u[center]),全片最大位移_mm=float(maxw),
                单元积分点等效应力峰_MPa=float(np.max(sigma)),远离载荷与支承的峰值_MPa=float(np.max(away)),
                左支承反力_N=float(-r[left].sum()),右支承反力_N=float(-r[right].sum())),u[::3].reshape(X.shape)


def reference_plate(system, step):
    # Homogeneous rectangular plate, with w and tangential rotation restrained on each edge.
    X,Y,dof,_,center,qps,force=system
    xedge=np.isclose(X,X.min())|np.isclose(X,X.max())
    yedge=np.isclose(Y,Y.min())|np.isclose(Y,Y.max())
    fixed=np.unique(np.r_[3*np.flatnonzero(xedge|yedge),3*np.flatnonzero(xedge)+2,
                          3*np.flatnonzero(yedge)+1])
    thickness=1.2
    flat=[(B,S,np.full_like(t,thickness),x,y) for B,S,t,x,y in qps]
    fe,_=solve((X,Y,dof,fixed,center,flat,force),step,MATERIALS['等向参考'])
    # Double Fourier series for the center of an isotropic Mindlin plate.
    # Odd terms only. The centered, uniform square pressure integrates to two sinc factors.
    a,b=np.ptp(X),np.ptp(Y)
    E,_,nu,G,_,_=MATERIALS['等向参考']
    D=E*thickness**3/(12*(1-nu**2))
    m=np.arange(1,600,2)[:,None]; n=m.T
    k2=(np.pi*m/a)**2+(np.pi*n/b)**2
    load=(4*MAX_FORCE/(a*b))*np.sinc(6*m/(2*a))*np.sinc(6*n/(2*b))
    ref=float(np.sum(load*(1/(D*k2**2)+1/((5/6)*G*thickness*k2))))
    actual=fe['中心位移_mm']
    return dict(网格_mm=step,有限元_mm=actual,级数参考_mm=ref,相对偏差_pct=100*(actual/ref-1))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('a0','candidate','output'):ap.add_argument(key,type=Path)
    args=ap.parse_args(); args.output.mkdir(parents=True,exist_ok=True)
    d=json.loads((args.a0/'geometry.json').read_text())
    row=next(r for r in d['M_1to10']['打印件'] if r['part']=='M01-2L')
    origin=np.array(row['origin_mm'])
    files={'A0':args.a0/'M_1to10'/'STL_mm'/'M01-2L.stl','浅腔':args.candidate/'M_1to10'/'M01-2L.stl'}
    results=[];geo={}; fields={}; controls=[]
    for design,path in files.items():
        tri=read_stl(path)
        x0,x1,y0,y1=BOUNDS
        cutter=Manifold.cube([x1-x0,y1-y0,8]).translate([x0-origin[0],y0-origin[1],81-origin[2]])
        coupon=closed_solid(tri)^cutter
        assert coupon.volume()>0
        bbox=coupon.bounding_box()
        filename=args.output/f'台架试片_{design}.stl'
        write_stl(filename,coupon.translate([-v for v in bbox[:3]]))
        reopened=closed_solid(read_stl(filename))
        actual_origin=np.array(bbox[:3])+origin
        tri=read_stl(filename)+actual_origin
        grid=np.linspace(.1,.9,13)
        xx,yy=np.meshgrid(x0+grid*(x1-x0),y0+grid*(y1-y0))
        lo,hi=height_field(tri,xx.ravel(),yy.ravel())
        plane=np.c_[xx.ravel(),yy.ravel(),np.ones(xx.size)]
        beta=np.linalg.lstsq(plane,hi,rcond=None)[0]
        geo[design]=dict(几何来源=str(path.name),试片装配原点_mm=actual_origin.tolist(),体积_mm3=reopened.volume(),
                        顶面最佳拟合斜率_XY=beta[:2].tolist(),顶面相对平面最大残差_mm=float(abs(hi-plane@beta).max()))
        # The actual underside slopes slightly. Rod-end elevations prevent flattening the coupon.
        for key,sx in zip(('左杆两端接触Z_mm','右杆两端接触Z_mm'),SUPPORT):
            end_y=np.array([y0,y1])
            end_z,_=height_field(tri,np.full_like(end_y,sx),end_y)
            geo[design][key]=end_z.tolist()
        for step in (3,1.5,.75):
            system=mesh_system(step,tri)
            if design=='A0':controls.append(reference_plate(system,step))
            for material,params in MATERIALS.items():
                result,w=solve(system,step,params)
                results.append(dict(设计=design,材料情景=material,网格尺寸_mm=step,载荷_N=MAX_FORCE,**result))
                if step==.75 and material=='打印0度情景':fields[design]=w
        print(design,results[-1],flush=True)
    (args.output/'加载模型结果.json').write_text(json.dumps({'试片几何':geo,'工况':results,'四边简支平板独立核对':controls},ensure_ascii=False,indent=2))
    with (args.output/'网格与反力.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        wr=csv.DictWriter(fp,fieldnames=list(results[0]));wr.writeheader();wr.writerows(results)
    with (args.output/'载荷位移.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp);w.writerow(['设计','材料','载荷_N','冲头中心位移_mm'])
        for row in results:
            if row['网格尺寸_mm']==.75:
                for f in (0,.05,.1,.15,.2,.25,.3):
                    w.writerow([row['设计'],row['材料情景'],f,row['中心位移_mm']*f/MAX_FORCE])
    figures(args.output,results,fields)


def figures(output,results,fields):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    from matplotlib.patches import Rectangle,Circle
    prop=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    matplotlib.rcParams.update({'font.family':prop.get_name(),'svg.fonttype':'none','axes.unicode_minus':False})
    fig,axes=plt.subplots(2,2,figsize=(11.69,8.27),layout='constrained')
    fig.suptitle('1:10 中段上罩左片 · 局部弯曲加载台架',fontsize=19,fontweight='bold')
    ax=axes[0,0];ax.set_title('俯视  /  肩部以上的实际顶面截取',loc='left')
    ax.add_patch(Rectangle((-25,12),72,54,fc='#ecf3ef',ec='#184c45',lw=2))
    for x in SUPPORT:
        ax.plot([x,x],[8,70],ls='--',color='#4c6f84',lw=2)
    ax.add_patch(Rectangle((8,36),6,6,fc='#bc612d',ec='#8a361c'))
    ax.annotate('6 × 6 平压头\n下方同轴测位移',(11,39),(21,46),arrowprops=dict(arrowstyle='->'),fontsize=9)
    ax.annotate('',(-19,6),(41,6),arrowprops=dict(arrowstyle='<->'));ax.text(11,2,'支承跨距 60 mm',ha='center')
    ax.set(xlim=(-32,54),ylim=(-1,74),aspect='equal',xlabel='整车 X / mm',ylabel='整车 Y / mm')
    ax=axes[0,1];ax.set_title('侧视  /  工装基准',loc='left')
    ax.add_patch(Rectangle((-25,0),72,1.2,fc='#2f6b67'))
    for x in SUPPORT:
        ax.add_patch(Circle((x,-2),2,fc='#96b9c4',ec='#465a63'))
        ax.add_patch(Rectangle((x-3.5,-16),7,12,fc='#a9bdc0'))
    ax.add_patch(Rectangle((-26,-18),24,2,fc='#71848e'));ax.add_patch(Rectangle((25,-18),23,2,fc='#71848e'))
    ax.add_patch(Rectangle((8,1.2),6,4,fc='#e7b48c'));ax.annotate('0–0.30 N',(11,5.3),(11,15),ha='center',arrowprops=dict(arrowstyle='->',color='#a24e26'))
    ax.annotate('位移表探针\n低测力或光学读数',(11,0),(18,-13),arrowprops=dict(arrowstyle='->'),fontsize=9)
    ax.text(-25,-22,'两根 Ø4 圆杆沿 Y 向。工装留中心通孔。',fontsize=9)
    ax.set(xlim=(-32,54),ylim=(-26,21),aspect='equal');ax.axis('off')
    ax=axes[1,0];ax.set_title('计算载荷—位移  /  0.75 mm 网格',loc='left')
    for row in results:
        if row['网格尺寸_mm']!=.75:continue
        d=row['设计'];t=row['材料情景']
        ax.plot([0,.3],[0,row['中心位移_mm']],c=('#045d56' if d=='A0' else '#bd5a28'),ls={'等向参考':':','打印0度情景':'-','打印90度情景':'--'}[t],label=f'{d} {t}')
    ax.set(xlabel='集中面载荷 / N',ylabel='中心下挠 / mm');ax.grid(alpha=.22);ax.legend(fontsize=7,ncols=2)
    ax=axes[1,1];ax.set_title('浅腔试片下挠 / 打印0度情景，0.30 N',loc='left')
    im=ax.imshow(fields['浅腔'],extent=[-25,47,12,66],origin='lower',cmap='viridis',aspect='equal')
    cb=fig.colorbar(im,ax=ax,shrink=.83);cb.set_label('下挠 / mm')
    ax.set(xlabel='整车 X / mm',ylabel='整车 Y / mm')
    fig.savefig(output/'台架与加载曲线.pdf');fig.savefig(output/'台架与加载曲线.png',dpi=150)
    plt.close(fig)


if __name__=='__main__':main()
