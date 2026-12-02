"""2-D plane-stress FE of the 10 mm RevM lifting eye, N and mm. No equipment I/O.
Requires numpy, scipy, matplotlib, triangle. Usage: python eye_fem.py [--out DIR].
"""
from pathlib import Path
import argparse
import csv
import json
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
import numpy as np
import triangle
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

HERE = Path(__file__).resolve().parent
E, NU, T = 193000., .30, 10.
V_LOAD = 2148.59   # Maximum of RevM::four-eyes-vertical (575 kg * 1.5)
R, CROWN, HOLE, ROOT = 25.5, 866., 868., 742.
H = HOLE - ROOT
MESH_LEVELS = [2.2, 1.4, 0.9, 0.6]


def segment(a, b, h):
    n = max(1, math.ceil(np.linalg.norm(b-a)/h))
    return [a + (b-a)*i/n for i in range(n)]


def domain(h, extra):
    # Circle centre sits 2 mm below the hole centre. Retain the 0.079 mm
    # horizontal lip from the union of the original stem rectangle and radius.
    crown_start = np.arcsin((HOLE-CROWN)/R)
    half_chord = R*np.cos(crown_start)
    raw = np.array([[-R-extra/2, ROOT], [R+extra/2, ROOT], [R, ROOT+90],
                    [R, HOLE], [half_chord, HOLE]])
    outline = []
    for a,b in zip(raw, raw[1:]):
        outline.extend(segment(a,b,h))
    n = math.ceil((np.pi-2*crown_start)*R/h)
    angles = np.linspace(crown_start, np.pi-crown_start,n+1)
    outline.extend([np.array([R*np.cos(a), CROWN+R*np.sin(a)]) for a in angles[:-1]])
    raw = np.array([[-half_chord,HOLE],[-R,HOLE],[-R, ROOT+90],[-R-extra/2, ROOT]])
    for a,b in zip(raw,raw[1:]):
        outline.extend(segment(a,b,h))
    # Divisibility by 12 preserves symmetry of the 30-degree pin traction.
    nh = 12*math.ceil(2*np.pi*10/(h*.48)/12)
    t = np.arange(nh)*(-2*np.pi/nh)
    hole = np.column_stack([10*np.cos(t),HOLE+10*np.sin(t)])
    verts = np.vstack([outline,hole])
    n_out=len(outline)
    edges = [(i,(i+1)%n_out) for i in range(n_out)]
    edges += [(n_out+i,n_out+(i+1)%nh) for i in range(nh)]
    result = triangle.triangulate(dict(vertices=verts,segments=np.array(edges),
                                     segment_markers=np.r_[[1]*n_out,[2]*nh],
                                     holes=np.array([[0,HOLE]])),f"pq28a{h*h*.42:.7f}Q")
    xy, tri = result['vertices'],result['triangles']
    hole_edges = result['segments'][result['segment_markers'].ravel()==2]
    return xy, tri, hole_edges


def prepare(xy,tri):
    corners = xy[tri]
    x,y = corners[:,:,0],corners[:,:,1]
    twice_area = (x[:,1]-x[:,0])*(y[:,2]-y[:,0])-(x[:,2]-x[:,0])*(y[:,1]-y[:,0])
    assert np.all(twice_area>0)
    b = (np.roll(y,-1,axis=1)-np.roll(y,-2,axis=1))/twice_area[:,None]
    c = (np.roll(x,-2,axis=1)-np.roll(x,-1,axis=1))/twice_area[:,None]
    B = np.zeros((len(tri),3,6))
    B[:,0,0::2],B[:,1,1::2],B[:,2,0::2],B[:,2,1::2]=b,c,c,b
    D = E/(1-NU**2)*np.array([[1.,NU,0],[NU,1.,0],[0,0,(1-NU)/2]])
    DB = np.einsum("ij,ejk->eik",D,B)
    Ke = np.einsum("eji,ejk,e->eik",B,DB,twice_area*T/2)
    dof = np.column_stack([2*tri[:,0],2*tri[:,0]+1,2*tri[:,1],2*tri[:,1]+1,2*tri[:,2],2*tri[:,2]+1])
    r, c = np.broadcast_arrays(dof[:,:,None],dof[:,None,:])
    K = coo_matrix((Ke.ravel(),(r.ravel(),c.ravel())),shape=(2*len(xy),2*len(xy))).tocsc()
    fixed = np.flatnonzero(np.repeat(np.isclose(xy[:,1],ROOT,atol=1e-7,rtol=0),2))
    free=np.setdiff1d(np.arange(2*len(xy)),fixed)
    return K,splu(K[free,:][:,free]),DB,dof,free,fixed,twice_area/2


def solve(xy,tri,hole_edges,setup,alpha):
    K,solver,DB,dof,free,fixed,areas=setup
    angle = np.deg2rad(alpha)
    unit = np.array([np.sin(angle),np.cos(angle)])
    endpoints=xy[hole_edges]
    mid = endpoints.mean(axis=1)
    radial=mid-np.array([0,HOLE])
    radial /= np.linalg.norm(radial,axis=1)[:,None]
    weights = np.maximum(radial @ unit,0)*np.linalg.norm(endpoints[:,0]-endpoints[:,1],axis=1)*T
    raw = weights[:,None]*radial
    force = np.zeros_like(xy)
    traction_scale=V_LOAD/raw.sum(axis=0)[1]
    for side in (0,1):
        np.add.at(force,hole_edges[:,side],raw*.5*traction_scale)
    expected=unit*V_LOAD/unit[1]
    assert np.max(np.abs(force.sum(axis=0)-expected))<.1
    u = np.zeros(2*len(xy))
    u[free]=solver.solve(force.ravel()[free])
    reac=K@u-force.ravel()
    Rvec=reac.reshape(-1,2).sum(axis=0)
    root_reaction=np.array([reac[fixed[::2]].sum(),reac[fixed[1::2]].sum()])
    r_error = np.max(np.abs(root_reaction+expected))
    assert r_error<.1 and np.max(abs(reac[free])) < 1e-5
    stress=np.einsum("eij,ej->ei",DB,u[dof])
    sx,sz,tau=stress.T
    vm=np.sqrt(sx*sx+sz*sz-sx*sz+3*tau*tau)
    # Identify actual boundary-adjacent elements with a hole-boundary edge.
    rim_pairs={tuple(sorted(edge)) for edge in hole_edges.tolist()}
    rim_cells=np.array([any(tuple(sorted((int(cell[i]),int(cell[(i+1)%3])))) in rim_pairs for i in range(3)) for cell in tri])
    travel=(force.ravel()@u)/np.linalg.norm(expected)
    hole_max=np.linalg.norm(u.reshape(-1,2)[np.unique(hole_edges)],axis=1).max()
    # Integrate an interior cut 12 mm above root by edge intersection. Signed
    # resultant and first moment are independent equilibrium checks.
    zcut = ROOT+12.017
    tri_xy=xy[tri]
    axial=shear=moment=0.
    section_vm=0.
    for idx in np.where((tri_xy[:,:,1].min(axis=1)<zcut)&(tri_xy[:,:,1].max(axis=1)>zcut))[0]:
        points=[]
        for a,b in zip(tri_xy[idx],np.roll(tri_xy[idx],-1,axis=0)):
            if min(a[1],b[1])<zcut<=max(a[1],b[1]) and a[1]!=b[1]:
                points.append(a[0]+(b[0]-a[0])*(zcut-a[1])/(b[1]-a[1]))
        if len(points)!=2:
            continue
        dx=abs(points[1]-points[0])
        axial+=sz[idx]*T*dx
        shear+=tau[idx]*T*dx
        moment+=sz[idx]*T*dx*np.mean(points)
        section_vm=max(section_vm,float(vm[idx]))
    data=dict(load_angle_deg=alpha, force_N=expected.tolist(),reaction_N=root_reaction.tolist(),
              reaction_error_N=r_error, axial_cut_N=axial,shear_cut_N=shear,
              section_moment_abs_Nmm=abs(moment), expected_section_moment_abs_Nmm=abs(expected[0]*(HOLE-zcut)),
              force_weighted_displacement_mm=travel, load_direction_stiffness_N_mm=np.linalg.norm(expected)/travel,
              hole_displacement_max_mm=hole_max, rim_Mises_peak_MPa=vm[rim_cells].max(),
              section12mm_Mises_peak_MPa=section_vm, domain_Mises_peak_MPa=vm.max(),
              pin_cosine_pressure_peak_MPa=traction_scale, strain_energy_Nmm=(u@force.ravel())/2)
    return data,u.reshape(-1,2),vm


def plot(fields,output):
    fig,axes=plt.subplots(2,3,figsize=(12.6,10.3),layout="constrained")
    for row, (title, xy, tri, u, vm) in enumerate(fields):
        xy=xy.copy()
        xy[:,1]-=ROOT
        for col in (0,1):
            ax=axes[row,col]
            mesh=mtri.Triangulation(xy[:,0],xy[:,1],tri)
            im=ax.tripcolor(mesh,facecolors=vm,cmap="inferno",vmin=0,vmax=fields[0][-1].max()*.82)
            if col==1:
                ax.triplot(mesh,color="white",lw=.14,alpha=.55)
                ax.set_xlim(-28,28)
                ax.set_ylim(103,151)
            ax.set_aspect("equal")
            ax.set_xlabel("x  [mm]")
            ax.set_ylabel("z above shoe  [mm]")
            ax.set_title(f"{title} | " + ("plane stress" if col==0 else "pin bore mesh"))
            fig.colorbar(im,ax=ax,shrink=.68,label="von Mises [MPa]",extend="max")
        ax=axes[row,2]
        scale=160.
        displaced=xy+scale*u
        mesh=mtri.Triangulation(displaced[:,0],displaced[:,1],tri)
        im=ax.tripcolor(mesh,np.linalg.norm(u,axis=1),cmap="viridis",shading="gouraud")
        ax.set_aspect("equal")
        ax.set_xlabel("x  [mm]")
        ax.set_ylabel("z above shoe  [mm]")
        ax.set_title(f"{title} | displacement x{scale:g}")
        fig.colorbar(im,ax=ax,shrink=.68,label="|u| [mm]")
    fig.suptitle("RevM lift eye | in-plane pull 30 degrees | vertical component 2.149 kN")
    fig.savefig(output,dpi=165)
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=HERE)
    root=parser.parse_args().out
    root.mkdir(parents=True,exist_ok=True)
    results=[]
    fields=[]
    for tag,extra in (("A0",0.),("A1",12.)):
        for h in MESH_LEVELS:
            xy,tri,edges=domain(h,extra)
            setup=prepare(xy,tri)
            for alpha in (0,30):
                row,u,vm=solve(xy,tri,edges,setup,alpha)
                row.update(version=tag,h_target_mm=h,nodes=len(xy),elements=len(tri),
                           mass_model_kg=setup[-1].sum()*T*7.9e-6)
                results.append(row)
                if h==MESH_LEVELS[-1] and alpha==30:
                    fields.append((tag,xy,tri,u,vm))
                    np.savez_compressed(root/f"{tag}_30deg_field.npz",xy_mm=xy,elements=tri,
                                        displacement_mm=u,element_von_mises_MPa=vm,hole_edges=edges)
    with (root/"网格收敛与应力.csv").open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=results[0])
        w.writeheader()
        w.writerows(results)
    (root/"精细网格结果.json").write_text(json.dumps([r for r in results if r['h_target_mm']==MESH_LEVELS[-1]],ensure_ascii=False,indent=2))
    plot(fields,root/"30度斜拉_应力与变形.png")
    for row in results:
        print(row['version'],row['load_angle_deg'],row['h_target_mm'],row['elements'],
              *(round(row[k],5) for k in ('rim_Mises_peak_MPa','force_weighted_displacement_mm','section12mm_Mises_peak_MPa','domain_Mises_peak_MPa','mass_model_kg')))
if __name__=='__main__':
    main()
