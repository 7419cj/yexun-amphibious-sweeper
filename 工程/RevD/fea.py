"""Static small-strain 3D elasticity, dimensions mm, N, MPa. Model of one straight RHS between reference planes."""
from pathlib import Path
import itertools, csv, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
out=Path(__file__).parent
L,W,H,t=322.,80.,48.,5.
E,nu=69000.,.33
F=520*9.81*1.5/4
mu=E/(2*(1+nu)); la=E*nu/((1+nu)*(1-2*nu))
D=np.diag([2*mu]*3+[mu]*3);D[:3,:3]+=la
signs=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
def Bmat(size,g):
 deriv=np.empty((8,3))
 for j in range(3):
    other=[k for k in range(3) if k!=j]
    deriv[:,j]=signs[:,j]*np.prod(1+signs[:,other]*g[other],axis=1)/(4*size[j])
 b=np.zeros((6,24))
 for i,(a,c,d) in enumerate(deriv):
    b[:,3*i:3*i+3]=[[a,0,0],[0,c,0],[0,0,d],[c,a,0],[0,d,c],[d,0,a]]
 return b
def axis(s,n,k):
 return np.unique(np.r_[np.linspace(-s/2,-s/2+t,k+1),np.linspace(-s/2+t,s/2-t,n+1),np.linspace(s/2-t,s/2,k+1)])
def mises(q):
 a,b,c,d,e,f=q.T
 return np.sqrt(((a-b)**2+(b-c)**2+(c-a)**2)/2+3*(d*d+e*e+f*f))
def solve(nx,ny,nz,nt,save=False):
 xs=np.linspace(0,L,nx+1);ys=axis(W,ny,nt);zs=axis(H,nz,nt)
 cells=[]; nodeids={};nodes=[];sizes=[]
 for ix in range(nx):
  for iy in range(len(ys)-1):
   for iz in range(len(zs)-1):
    if nt<=iy<nt+ny and nt<=iz<nt+nz:continue
    row=[]
    for dx,dy,dz in (signs+1)//2:
     key=(ix+dx,iy+dy,iz+dz)
     if key not in nodeids:nodeids[key]=len(nodes);nodes.append((xs[key[0]],ys[key[1]],zs[key[2]]))
     row.append(nodeids[key])
    cells.append(row);sizes.append((xs[ix+1]-xs[ix],ys[iy+1]-ys[iy],zs[iz+1]-zs[iz]))
 cells=np.array(cells);nodes=np.array(nodes);sizes=np.round(sizes,8)
 n=len(nodes);dofs=(cells[:,:,None]*3+np.arange(3)).reshape(-1,24)
 mats,keys=np.unique(sizes,axis=0,return_inverse=True)
 K=np.zeros((len(mats),24,24));Bs=[]
 for j,dim in enumerate(mats):
  Bs.append(Bmat(dim,np.zeros(3)))
  for q in itertools.product([-1/np.sqrt(3),1/np.sqrt(3)],repeat=3):
   b=Bmat(dim,np.array(q));K[j]+=b.T@D@b*np.prod(dim)/8
 stiff=coo_matrix((K[keys].ravel(),(np.repeat(dofs,24,axis=1).ravel(),np.tile(dofs,(1,24)).ravel())),shape=(3*n,3*n)).tocsr()
 A=W*H-(W-2*t)*(H-2*t)
 rhs=np.zeros(3*n)
 end=nodes[cells[:,1],0]==L
 for cell,sz in zip(cells[end],sizes[end]):
    rhs[3*cell[[1,2,6,5]]+2]+=F*sz[1]*sz[2]/(A*4)
 free=np.repeat(nodes[:,0]>0,3);u=np.zeros(3*n)
 u[free]=spsolve(stiff[free][:,free],rhs[free])
 reactions=(stiff@u-rhs).reshape(-1,3);u3=u.reshape(-1,3)
 strain=np.einsum('ijk,ik->ij',np.array(Bs)[keys],u[dofs]);stress=strain@D.T
 vm=mises(stress);cen=nodes[cells].mean(axis=1)
 # report a reproducible section approximately 32 mm from the root.
 xsec=cen[np.argmin(abs(cen[:,0]-32)),0];at=np.isclose(cen[:,0],xsec)
 mean_u=rhs@u/F
 root=nodes[:,0]==0
 moment=np.cross(nodes[root],reactions[root]).sum(axis=0)
 result=dict(nx=nx,through_wall=nt,elements=len(cells),nodes=n,end_mean_uz_mm=round(mean_u,5),
 max_center_vm_MPa=round(vm.max(),3),section_x_mm=round(xsec,2),section_center_vm_MPa=round(vm[at].max(),3),
 reaction_z_N=round(reactions[root,2].sum(),3),reaction_y_moment_Nmm=round(moment[1],3))
 print(result,flush=True)
 if save:
    with (out/'crossarm.vtk').open('w') as f:
     f.write('# vtk DataFile Version 2.0\nYexun RH crossarm mm MPa\nASCII\nDATASET UNSTRUCTURED_GRID\n')
     f.write(f'POINTS {n} double\n');np.savetxt(f,nodes,fmt='%.8g')
     f.write(f'CELLS {len(cells)} {9*len(cells)}\n');np.savetxt(f,np.c_[np.full(len(cells),8),cells],fmt='%d')
     f.write(f'CELL_TYPES {len(cells)}\n');np.savetxt(f,np.full(len(cells),12),fmt='%d')
     f.write(f'CELL_DATA {len(cells)}\nSCALARS von_Mises_MPa double 1\nLOOKUP_TABLE default\n');np.savetxt(f,vm,fmt='%.8g')
     f.write(f'POINT_DATA {n}\nVECTORS displacement_mm double\n');np.savetxt(f,u3,fmt='%.8g')
    # Exterior faces only: show physical geometry, colour by cell-centre stress.
    faces={}
    for i,row in enumerate(cells):
     for local in ((0,1,2,3),(4,7,6,5),(0,4,5,1),(3,2,6,7),(0,3,7,4),(1,5,6,2)):
      face=tuple(row[list(local)]);key=tuple(sorted(face))
      if key in faces:faces.pop(key)
      else:faces[key]=(face,i)
    fig=plt.figure(figsize=(8,3.2),dpi=210,facecolor='#f7f5ef')
    ax=fig.add_axes([0,.05,.85,.93],projection='3d',facecolor='#f7f5ef')
    norm=plt.Normalize(0,np.ceil(vm.max()));cmap=plt.get_cmap('viridis')
    poly=Poly3DCollection([nodes[np.array(face)] for face,i in faces.values()],facecolors=[cmap(norm(vm[i])) for face,i in faces.values()],edgecolors=(0,0,0,.13),linewidths=.18)
    ax.add_collection3d(poly);ax.set(xlim=(0,L),ylim=(-W/2,W/2),zlim=(-H/2,H/2));ax.set_box_aspect((L,W,H),zoom=1.58);ax.view_init(24,-64);ax.set_axis_off()
    fig.text(.11,.84,'FIXED FACE',fontsize=8,color='#3c5148',weight='bold')
    fig.text(.57,.15,'END LOAD   +1.913 kN',fontsize=8,color='#3c5148',weight='bold')
    bar=fig.colorbar(plt.cm.ScalarMappable(norm,cmap),cax=fig.add_axes([.85,.22,.018,.56]));bar.set_label('von Mises  /  MPa')
    fig.savefig(out/'fea.png',facecolor=fig.get_facecolor());plt.close(fig)
 return result
records=[solve(*args,save=(i==2)) for i,args in enumerate([(16,8,5,1),(32,10,6,2),(52,14,8,2)])]
I=(W*H**3-(W-2*t)*(H-2*t)**3)/12
with (out/'fea_results.json').open('w') as f:json.dump(dict(force_N=F,elastic_E_MPa=E,poisson=nu,beam_tip_mm=F*L**3/(3*E*I),beam_root_MPa=F*L*H/2/I,meshes=records),f,indent=2)
