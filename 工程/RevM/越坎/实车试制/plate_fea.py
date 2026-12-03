"""P09 tetrahedral linear elasticity. CAD in mm; E in MPa; loading in N."""
import json
from pathlib import Path
import gmsh
import numpy as np
from skfem import MeshTet,Basis,ElementVector,ElementTetP1,asm,condense,solve
from skfem.models.elasticity import linear_elasticity,lame_parameters

root=Path(__file__).resolve().parent
def analyse(size):
    gmsh.initialize()
    gmsh.option.setNumber('General.Terminal',0)
    gmsh.model.occ.importShapes(str(root/'CAD/P09.step'))
    gmsh.model.occ.synchronize()
    gmsh.option.setNumber('Mesh.MeshSizeMin',size)
    gmsh.option.setNumber('Mesh.MeshSizeMax',size)
    gmsh.model.mesh.generate(3)
    tags,pts,_=gmsh.model.mesh.getNodes()
    ids,tets=gmsh.model.mesh.getElementsByType(4)
    lookup=np.zeros(tags.max()+1,dtype=int);lookup[tags]=np.arange(len(tags))
    mesh=MeshTet(pts.reshape(-1,3).T, lookup[tets.reshape(-1,4)].T)
    gmsh.finalize()
    basis=Basis(mesh,ElementVector(ElementTetP1()))
    lam,mu=lame_parameters(70000.,.33)
    K=asm(linear_elasticity(lam,mu),basis)
    # Fixed carriage bolt bores; distribute wheel load on the four wheel-side
    # tapped-hole walls by facet area, approximating load transfer via threads.
    faces=mesh.boundary_facets()
    triangles=mesh.p[:,mesh.facets[:,faces]]
    centers=triangles.mean(axis=1)
    area=np.linalg.norm(np.cross((triangles[:,1]-triangles[:,0]).T,
                                 (triangles[:,2]-triangles[:,0]).T),axis=1)/2
    def ring(cx,cy,r,lo,hi):
        rad=np.hypot(centers[0]-cx,centers[1]-cy)
        return (rad<r+.1)&(rad>r*.73)&(centers[2]>lo+.1)&(centers[2]<hi-.1)
    support=np.zeros(len(faces),bool)
    force=np.zeros(basis.N);W=700*9.81*.35*1.5
    for x in (-32,32):
        for y in (-31,31):
            support |= ring(x,y,4.5,-11.5,0)
            selected=ring(x-55,y-100,3.4,-20,-2)
            assert selected.any()
            for ax,load in enumerate((.3*W,0,W)):
                for node in mesh.facets[:,faces[selected]]:
                    np.add.at(force,basis.nodal_dofs[ax,node],load/4*area[selected]/area[selected].sum()/3)
    fixed=basis.get_dofs(facets=faces[support]).all()
    u=solve(*condense(K,force,D=fixed))
    grad=basis.interpolate(u).grad.mean(axis=-1)
    strain=(grad+grad.swapaxes(0,1))/2
    sig=2*mu*strain+lam*np.eye(3)[:,:,None]*np.trace(strain,axis1=0,axis2=1)
    dev=sig-np.eye(3)[:,:,None]*np.trace(sig,axis1=0,axis2=1)/3
    vm=np.sqrt(1.5*(dev**2).sum(axis=(0,1)))
    vol=basis.dx.sum(axis=1);order=np.argsort(vm)
    p95=vm[order[np.searchsorted(np.cumsum(vol[order]),.95*vol.sum())]]
    disp=np.linalg.norm(u[basis.nodal_dofs],axis=0)
    reaction=(K@u-force)[basis.nodal_dofs].sum(axis=1)
    assert np.allclose(reaction,[-.3*W,0,-W],atol=.01)
    if size==2.8:
        # Save exterior stress field with unscaled geometry; axes in mm.
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        fig=plt.figure(figsize=(8,5));ax=fig.add_subplot(projection='3d')
        surface=Poly3DCollection(triangles.transpose(2,1,0),cmap='viridis',linewidths=0)
        surface.set_array(vm[mesh.f2t[0,faces]])
        ax.add_collection3d(surface);ax.auto_scale_xyz(*mesh.p)
        ax.set_box_aspect(np.ptp(mesh.p,axis=1));ax.view_init(33,-67)
        ax.set(xlabel='X (mm)',ylabel='Y (mm)',zlabel='Z (mm)')
        fig.colorbar(surface,ax=ax,shrink=.65,label='von Mises stress (MPa)')
        ax.set_title('P09   |   700 kg load case   |   undeformed geometry')
        fig.savefig(root/'P09-stress.png',dpi=160,bbox_inches='tight');plt.close(fig)
    return dict(h_mm=size,tets=len(ids),u_max_mm=float(disp.max()),vm_vol95_MPa=float(p95),
                vm_peak_MPa=float(vm.max()),reaction_N=reaction.tolist())
if __name__=='__main__':
    results=[]
    for size in (7,5,3.5,2.8):
        results.append(analyse(size))
        print(results[-1],flush=True)
    (root/'P09实体有限元.json').write_text(json.dumps(results,indent=2))
