"""Eight-node 3D isoparametric hexahedra, elastic tube with two tapered welded side webs.
Coordinates local to one attachment: span 0..322, transverse -40..40, vertical origin at tube centre.
Perfectly bonded steel-free aluminium model; kinematic clamp at root; no weld-toe stress modelling.
"""
from pathlib import Path
import itertools,json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
p=Path(__file__).parent
S=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
E=69000.;v=.33;mu=E/(2*(1+v));lam=2*mu*v/(1-2*v)
D=np.diag([2*mu]*3+[mu]*3);D[:3,:3]+=lam
F=575*9.81*1.5/4
def grad(g):
 return np.array([S[:,i]*(1+S[:,(i+1)%3]*g[(i+1)%3])*(1+S[:,(i+2)%3]*g[(i+2)%3])/8 for i in range(3)]).T
def strainmat(d):
 B=np.zeros((6,24))
 for i,(a,b,c) in enumerate(d):
  B[:,3*i:3*i+3]=[[a,0,0],[0,b,0],[0,0,c],[b,a,0],[0,c,b],[c,0,a]]
 return B
gauss=[grad(q) for q in itertools.product([-.57735026919,.57735026919],repeat=3)]
def solve(nx,scale,web,export=False):
 xs=np.linspace(0,322,nx+1)
 ys=np.unique(np.concatenate([np.linspace(a,b,n+1) for a,b,n in zip([-40,-35,-32,-26,26,32,35],[-35,-32,-26,26,32,35,40],[scale,1,scale,4*scale,scale,1,scale])]))
 ht=3*scale
 z_grid=[]
 for x in xs:
  depth=123+(21-123)*x/322
  z_grid.append(np.unique(np.r_[np.linspace(-24-depth,-24,ht+1),np.linspace(-24,-19,scale+1),np.linspace(-19,19,3*scale+1),np.linspace(19,24,scale+1)]))
 nodes=[];lookup={};cells=[];forces={};Ks=[];cache={};keys=[]
 for i in range(nx):
  for j in range(len(ys)-1):
   y=(ys[j]+ys[j+1])/2
   for k in range(len(z_grid[i])-1):
    z=(z_grid[i][k]+z_grid[i][k+1])/2
    if z < -24:
     if not web or not 26 < abs(y) < 32:continue
    elif abs(z)<19 and abs(y)<35:continue
    cell=[]
    for dx,dy,dz in (S+1)//2:
     ij=(i+dx,j+dy,k+dz)
     if ij not in lookup:lookup[ij]=len(nodes);nodes.append((xs[i+dx],ys[j+dy],z_grid[i+dx][k+dz]))
     cell.append(lookup[ij])
    xyz=np.array([nodes[u] for u in cell]); key=tuple(np.around((xyz-xyz[0]).flatten(),6))
    if key not in cache:
     mat=np.zeros((24,24))
     for g in gauss:
      J=xyz.T@g
      B=strainmat(g@np.linalg.inv(J));mat+=B.T@D@B*np.linalg.det(J)
     cache[key]=len(Ks);Ks.append(mat)
    keys.append(cache[key]);cells.append(cell)
    if i==nx-1:
     area=(ys[j+1]-ys[j])*(z_grid[-1][k+1]-z_grid[-1][k])
     for m in [1,2,6,5]:idx=cell[m];forces[idx]=forces.get(idx,0)+area/4
 N=np.array(nodes);C=np.array(cells);M=len(N)
 ed=(C[:,:,None]*3+np.arange(3)).reshape(-1,24)
 K=coo_matrix((np.asarray(Ks)[keys].ravel(),(np.repeat(ed,24,axis=1).ravel(),np.tile(ed,(1,24)).ravel())),shape=(3*M,3*M)).tocsr()
 f=np.zeros(3*M);area=sum(forces.values())
 for ix,a in forces.items():f[3*ix+2]=F*a/area
 free=np.repeat(N[:,0]>.001,3);u=np.zeros(3*M);u[free]=spsolve(K[free][:,free],f[free])
 R=(K@u-f).reshape(-1,3)[N[:,0]<.001].sum(0)
 assert abs(R[2]+F)<.002
 if export:
  with (p/'Bracket.vtk').open('w') as o:
   o.write('# vtk DataFile Version 2.0\nOne socket mm N MPa\nASCII\nDATASET UNSTRUCTURED_GRID\n')
   o.write(f'POINTS {M} double\n');np.savetxt(o,N,fmt='%.7g')
   o.write(f'CELLS {len(C)} {len(C)*9}\n');np.savetxt(o,np.c_[np.full(len(C),8),C],fmt='%d')
   o.write(f'CELL_TYPES {len(C)}\n');np.savetxt(o,np.full(len(C),12),fmt='%d')
   o.write(f'POINT_DATA {M}\nVECTORS displacement_mm double\n');np.savetxt(o,u.reshape(-1,3),fmt='%.7g')
 return dict(cells=len(C),nodes=M,end_mm=float(u@f/F),reaction_N=float(R[2]))
if __name__=='__main__':
 result={'scenario_mass_kg':575,'design_load_N':F,'gusseted_arm':[solve(nx,scale,True,nx==48) for nx,scale in [(16,1),(32,2),(48,2)]]}
 (p/'structure.json').write_text(json.dumps(result,indent=2))
 print(result)
