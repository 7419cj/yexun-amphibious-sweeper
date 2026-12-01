"""Euler-Bernoulli finite element model in N, mm. Pin/bushing loads distributed over widths."""
import json
from pathlib import Path
import numpy as np
from scipy.linalg import solve
from math import pi,sqrt
E=200000.
def beam(length,dia,loads,supports,n):
    # Point forces obtained by integrating uniform load over each element.
    x=np.linspace(0,length,n+1); h=length/n
    K=np.zeros((2*n+2,2*n+2)); F=np.zeros(2*n+2)
    I=pi*dia**4/64
    ke=E*I/h**3*np.array([[12,6*h,-12,6*h],[6*h,4*h*h,-6*h,2*h*h],
                           [-12,-6*h,12,-6*h],[6*h,2*h*h,-6*h,4*h*h]])
    for i,left in enumerate(x[:-1]):
        ids=np.arange(2*i,2*i+4); K[np.ix_(ids,ids)]+=ke
        for start,end,force in loads:
            a=max(left,start); b=min(left+h,end)
            if b<=a:continue
            for node,wt in zip(*np.polynomial.legendre.leggauss(3)):
                u=((a+b+(b-a)*node)/2-left)/h
                shape=np.array([1-3*u*u+2*u**3,h*(u-2*u*u+u**3),3*u*u-2*u**3,h*(-u*u+u**3)])
                F[ids]+=shape*wt*(b-a)/2*force/(end-start)
    fixed=[2*round(s/h) for s in supports]
    free=np.setdiff1d(np.arange(len(F)),fixed); U=F*0
    U[free]=solve(K[np.ix_(free,free)],F[free],assume_a='pos')
    stress=[]
    for i in range(n):
        for u in (0,1):
            curve=np.array([-6+12*u,(-4+6*u)*h,6-12*u,(-2+6*u)*h])/h**2
            stress.append(abs(curve@U[2*i:2*i+4])*E*dia/2)
    reactions=(K@U-F)[fixed]
    assert abs(sum(reactions)+sum(load[2] for load in loads))<.01
    return dict(elements=n,bending_MPa=round(max(stress),3),deflection_mm=round(max(abs(U[::2])),5),
                reactions_N=np.round(reactions,2).tolist())
g=9.81; load=700*g*.35*1.5
# Moment due to 90 mm axle-to-guide offset, reacted by two shafts over 40 mm.
side=load*.30
couple=load*150/(2*76)
report={'assumptions':dict(mass_kg=700,single_wheel_fraction=.35,impact_factor=1.5,
            eccentricity_mm=150,side_to_vertical=.30,steel_E_MPa=E),'vertical_N':load,'pin':[],
        'guide':{},'curb':[]}
# The centre load on the clevis pin is the actuator thrust, including guide friction.
for width in (25.2,27.8):
    for n in (40,80,160):
        res=beam(40,12,[((40-width)/2,(40+width)/2,6800)],(0,40),n)
        report['pin'].append(dict(eye_width_mm=width,force_N=6800,**res))
for stroke in (0,20,40):
    # 205 mm rod, origin at lower end. Bearing load bands centred 40 mm apart.
    low=71+8-stroke
    loads=[(low-5,low+5,couple+side/4),(low+71,low+81,-couple+side/4)]
    report['guide'][stroke]=[beam(217,25,loads,(0,217),n) for n in (41,82,164)]
for h in (20,30,50):
    arm=sqrt(2*155*h-h*h)/1000
    report['curb'].append(dict(step_mm=h,single_wheel_static_N=round(load/1.5,1),
                      corner_resisting_Nm=round(load/1.5*arm,1)))
report['projected_bushing_pressure_MPa']=round((couple+side/4)/(25*10),2)
report['guide_friction_assumption_0.15_N']=round(.15*2*(abs(couple+side/4)+abs(-couple+side/4)),1)
report['lift_push_N']=round(load+report['guide_friction_assumption_0.15_N'],1)
Path(__file__).with_name('CAE.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(report['pin'][-1],report['guide'][40][-1],report['lift_push_N'])
