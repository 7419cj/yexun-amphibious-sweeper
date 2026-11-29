"""Coupled roll/trim lost-buoyancy sensitivity using the intact Rev F tank outer solid."""
from pathlib import Path
import sys,json,math
sys.dont_write_bytecode=True
M=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(M.parent/'RevF/release'))
import cadquery as cq,numpy as np
from scipy.optimize import least_squares
from stability import tank,integrate,base,equilibrium_at
def tris(shape,dy):
    v,f=shape.tessellate(.45,.14)
    return (np.asarray([p.toTuple() for p in v])+[0,dy,0])[np.array(f)]
full=tank(0)
# The as-built transverse bulkhead reference planes are x=-390 and x=310.
comp=[]
for lo,hi in ((-1400,-390),(-390,310),(310,1400)):
    block=cq.Workplane().box(hi-lo,800,1400).val().translate(((lo+hi)/2,0,500))
    comp.append(tris(full.intersect(block),934))
x0=equilibrium_at(0,520)[1][0]
def solve(mass,tri,xG,yG):
    cg=np.array([xG,yG,680])
    def evaluate(u):
        r,p,h=u;a,b=np.cos(r),np.sin(r);c,d=np.cos(p),np.sin(p)
        R=np.array([[c,-d*b,d*a],[0,a,b],[-d,-c*b,c*a]])
        vol,B=integrate(tri@R.T,h);G=R@cg
        return np.array([(vol-mass)/mass,(B[0]-G[0])/900,(B[1]-G[1])/900])
    sol=least_squares(evaluate,[0,0,630],bounds=([-.95,-.8,180],[.95,.8,1100]),xtol=2e-8,gtol=1e-9)
    r,p,h=sol.x;res=float(np.linalg.norm(evaluate(sol.x)))
    limits=[-math.sin(p)*x-math.cos(p)*math.sin(r)*y+math.cos(p)*math.cos(r)*810-h for x in (-390,550) for y in (-1072,1072)]
    return dict(mass_kg=mass,converged=res<.0001,dimensionless_residual=res,roll_deg=round(math.degrees(r),2),trim_deg=round(math.degrees(p),2),water_z=round(h,1),min_sampled_deck_margin_mm=round(min(limits),1))
rows=[]
for m in (450,520,575):
    rows.append(dict(case='intact-centred',**solve(m,base,x0,0)))
rows.append(dict(case='wet-load-stern-offset',**solve(520,base,x0+70*350/520,70*350/520)))
from reserve import blocks
foam=list(blocks());volume_l=sum(q.Volume() for _,_,q in foam)*2/1e6
for j,n in enumerate(('fore','mid','aft')):
    tri=np.concatenate([tris(full,-934)]+[t for i,t in enumerate(comp) if i!=j])
    for m in (520,575):rows.append(dict(case='starboard-free-flood-'+n,**solve(m,tri,x0,0)))
    with_foam=np.concatenate([tri]+[tris(q,934) for i,side,q in foam if i==j])
    for m in (520,575):rows.append(dict(case='M-with-reserve-'+n,**solve(m,with_foam,x0,0)))
# Preserve failed iterates as solver diagnostics only, never as indicative stable load states.
for row in rows:
    if not row['converged']:
        keys=('roll_deg','trim_deg','water_z','min_sampled_deck_margin_mm')
        row['failed_iterate_diagnostic']={key:row[key] for key in keys}
        for key in keys:row[key]=None
def slope(mass,angle,mu,cr):
    t=math.radians(angle);w=mass*9.81;normal=w*math.cos(t);f=w*math.sin(t)+cr*normal
    return dict(demand_N=round(f,1),available_N=round(mu*normal,1),minimum_mu=round(f/normal,3),wheel_torque_equal_load_Nm=round(f*.155/4,2))
budget=dict(traction_at_6deg=slope(575,6,.25,.045),tilt_gravity_Nm=round((70+40)*9.81*.34,2),tilt_hold_screen_Nm=round(1.8*(70+40)*9.81*.34,2),precharge_i_peak_A=.546,precharge_tau_s=.47,precharge_t90_s=round(-.47*math.log(.1),3),precharge_energy_J=round(.5*.0047*54.6**2,3),max_plate_to_air_K_W=round((70-40)/35,3))
(M/'工程验证/扩展工况.json').write_text(json.dumps(dict(reserve_total_L=round(volume_l,2),foam_mass_at_30kg_m3=round(volume_l*.030,2),assumed_cg_x_mm=x0,hydro=rows,budgets=budget),ensure_ascii=False,indent=2))
print(rows)
