"""Static transverse equilibrium of two intact sponsons in fresh water, body/cg coordinates in mm.
Clip the exterior CAD triangles at the water plane, integrate signed tetrahedral moments.
"""
from pathlib import Path
import math,json
import numpy as np
from scipy.optimize import brentq
from bodywork import tank
p=Path(__file__).parent
v,f=tank(0).tessellate(.38,.11);v=np.array([q.toTuple() for q in v]);f=np.array(f)
base=np.concatenate([(v+[0,k*934,0])[f] for k in (-1,1)])
def integrate(t,h):
 tri=t.copy();tri[:,:,2]-=h
 inside=tri[:,:,2]<=0;n=inside.sum(axis=1)
 tris=[tri[n==3]]
 for cnt in (1,2):
  sub=tri[n==cnt]
  if not len(sub):continue
  idx=np.argmax(inside[n==cnt] if cnt==1 else ~inside[n==cnt],axis=1)
  row=np.arange(len(sub))
  a,b,c=[sub[row,(idx+i)%3] for i in range(3)]
  ab=a+(b-a)*(a[:,2]/(a[:,2]-b[:,2]))[:,None];ac=a+(c-a)*(a[:,2]/(a[:,2]-c[:,2]))[:,None]
  if cnt==1:tris.append(np.stack([a,ab,ac],axis=1))
  else:tris.extend([np.stack([ab,b,c],axis=1),np.stack([ab,c,ac],axis=1)])
 poly=np.concatenate(tris);q=np.einsum('ij,ij->i',poly[:,0],np.cross(poly[:,1],poly[:,2]))/6
 V=q.sum()
 if abs(V)<1e-10:return 0.,np.array([0.,0.,h])
 c=np.einsum('i,ij->j',q,poly.sum(axis=1))/(4*V)
 return V/1e6,c+[0,0,h]
def equilibrium_at(phi,mass):
 a=math.radians(phi);co,si=math.cos(a),math.sin(a);T=np.array([[1,0,0],[0,co,si],[0,-si,co]])
 surface=base@T.T
 h=brentq(lambda z:integrate(surface,z)[0]-mass,180,950,xtol=.002)
 b=integrate(surface,h)[1]
 return h,b
def run(mass,zG,yG):
 def arm(deg):
  h,b=equilibrium_at(deg,mass);a=math.radians(deg)
  return b[1]-yG*math.cos(a)-zG*math.sin(a)
 phi=brentq(arm,-.02,15,xtol=.0002) if yG else 0.
 h,b=equilibrium_at(phi,mass);a=math.radians(phi)
 return dict(mass_kg=mass,zG_mm=zG,yG_mm=yG,heel_deg=round(phi,3),level_world_mm=round(h,2),low_deck_freeboard_mm=round(810*math.cos(a)-1072*math.sin(a)-h,1))
def main():
 cases=[run(520,kg,70*350/520) for kg in (550,680,800)]
 upright=run(520,680,0)
 eps=.3;hh,b=equilibrium_at(eps,520);GM=(b[1]-680*math.sin(math.radians(eps)))/math.sin(math.radians(eps))
 assert 212 < upright['level_world_mm'] < 810
 out=dict(upright=upright,GM_mm_at_zG680=round(GM,1),cases=cases,upper_scenario=run(575,680,70*350/575),loads=[run(m,680,0) for m in (400,460,520,532,550,575,600)],volume_per_tank_L=round(tank(0).Volume()/1e6,2),description='520 kg total includes 70 kg translated 350 mm; zero trim, calm freshwater, sealed pontoons. CG height is above road z=0.')
 (p/'stability.json').write_text(json.dumps(out,indent=2));print(out)
if __name__=='__main__':main()
