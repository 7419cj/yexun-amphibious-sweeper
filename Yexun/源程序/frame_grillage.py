"""Planar grillage for RevM sensitivity. Three DOFs per joint: vertical w, rotations about global X/Y.
Nominal CAD centrelines are projected onto the XY plane. Change in rail height/weld
flexibility, wheel compliance, local plates, residual stress and geometric nonlinearities are excluded.
Units N, mm, rad. Tube wall away from the F crossarms and lumped loads are trial assumptions.
"""
from pathlib import Path
import json,numpy as np
M=Path(__file__).resolve().parents[1];out=M/'工程验证';E=69000;G=E/(2*(1+.33))
nodes=[];bars=[]
def node(p):
    if p not in nodes:nodes.append(p)
    return nodes.index(p)
def member(p,q,w,h,t,name):
    i=node(p);j=node(q);bars.append((i,j,w,h,t,name))
for k in (-1,1):
    y=k*332
    xx=(-870,-780,-390,-282,40,214,550,664,770,870)
    for xa,xb in zip(xx,xx[1:]):member((xa,y),(xb,y),56,66 if xa<214 else 68,4,'main rail')
    for xx0 in (-282,664):member((xx0,y),(xx0,k*545),92,44,4,'wheel bracket proxy')
    for xx0 in (-390,550):
        member((xx0,y),(xx0,k*440),80,48,5,'upright offset proxy')
        member((xx0,k*440),(xx0,k*702),80,48,5,'float arm')
        member((xx0,k*702),(xx0,k*735),80,48,5,'arm tip')
    member((-390,k*735),(550,k*735),36,40,4,'side tie')
for x in (-780,40,770):
    member((x,-332),(x,0),58,40,4,'crossmember');member((x,0),(x,332),58,40,4,'crossmember')
K=np.zeros((3*len(nodes),)*2);elements=[]
for i,j,b,h,t,name in bars:
    d=np.subtract(nodes[j],nodes[i]);L=np.linalg.norm(d);ex,ey=d/L;I=(b*h**3-(b-2*t)*(h-2*t)**3)/12
    # Single-cell closed thin-wall Saint-Venant torsion.
    J=4*((b-t)*(h-t))**2/(2*(b+h-2*t)/t)
    A=np.zeros((6,6))
    for off in (0,3):
        A[off,off]=1;A[off+1,off+1:off+3]=[ey,-ex];A[off+2,off+1:off+3]=[ex,ey]
    B=E*I/L**3*np.array([[12,6*L,-12,6*L],[6*L,4*L*L,-6*L,2*L*L],[-12,-6*L,12,-6*L],[6*L,2*L*L,-6*L,4*L*L]])
    k=np.zeros((6,6));bidx=[0,1,3,4];k[np.ix_(bidx,bidx)]=B;k[np.ix_([2,5],[2,5])]=G*J/L*np.array([[1,-1],[-1,1]])
    ids=[3*i,3*i+1,3*i+2,3*j,3*j+1,3*j+2];K[np.ix_(ids,ids)]+=A.T@k@A;elements.append((ids,A,k,I,J,h,t,b,name))
wheels=[(x,y) for x in (-282,664) for y in (-545,545)]
lifts=[(x,y) for x in (-390,550) for y in (-702,702)]
# Lumped vertical gravitational load applied at six main-rail nodes.
g=np.zeros(3*len(nodes));force=575*9.81*1.5
for x,fraction in [(-390,.28),(40,.42),(550,.30)]:
    for y in (-332,332):g[3*nodes.index((x,y))]-=force*fraction/2
rows=[]
for key,supports in [('four-wheel',wheels),('three-wheel-front-left-clear',wheels[1:]),('four-eyes-vertical',lifts)]:
    fixed=[3*nodes.index(p) for p in supports];free=np.setdiff1d(np.arange(len(g)),fixed);u=np.zeros_like(g);u[free]=np.linalg.solve(K[np.ix_(free,free)],g[free]);r=K@u-g
    assert abs(sum(r[fixed])-force)<.001 and np.max(abs(r[free]))<.001
    peaks=[]
    for ids,A,k,I,J,h,t,b,name in elements:
        forces=k@A@u[ids];moment=max(abs(forces[1]),abs(forces[4]));T=abs(forces[2]);sigma=moment*h/(2*I);tau=T/(2*(h-t)*(b-t)*t)
        peaks.append((float((sigma*sigma+3*tau*tau)**.5),name))
    peak,name=max(peaks);rows.append(dict(case=key,peak_vertical_displacement_mm=round(float(max(abs(u[::3]))),3),max_beam_stress_MPa=round(peak,2),critical_member=name,assumed_110MPa_ratio=round(110/peak,2),reactions_N=[round(float(v),2) for v in r[fixed]],all_vertical_supports_compressive=bool(np.all(r[fixed]>=0))))
(out/'整架梁格有限元.json').write_text(json.dumps(dict(assumptions='575 kg x 1.5; six lumped forces; projected rigid joints; assumed 4 mm other tubes, F crossarms 5 mm; no dynamic contact; negative reaction invalidates a wheel-only support case.',nodes=len(nodes),elements=len(bars),cases=rows),indent=2))
print(rows)
