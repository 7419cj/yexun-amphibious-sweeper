"""Rev M design calculations. Run with the RevF Python dependencies (CadQuery, SciPy)."""
from pathlib import Path
import sys, json, math
sys.dont_write_bytecode=True
import numpy as np
M=Path(__file__).resolve().parents[1]; F=M.parent/'RevF'/'release'
sys.path.insert(0,str(F))
import stability as tank
import structure as arm
out=M/'工程验证';out.mkdir(exist_ok=True)
# Axes and dimensions are inherited from RevF. New scenarios are designated assumptions.
hydro=[]
for mass in (450,520,575):
    balanced=tank.run(mass,680,0)
    alpha=math.radians(.3)
    _,b=tank.equilibrium_at(.3,mass)
    gm=(b[1]-680*math.sin(alpha))/math.sin(alpha)
    h=balanced['level_world_mm']
    hydro.append(dict(mass_kg=mass,level_z_mm=h,hull_draft_mm=round(h-212,2),
        freeboard_mm=balanced['low_deck_freeboard_mm'],GM_transverse_mm=round(gm,1),
        wheel_crown_submersion_mm=round(h-310,2),axle_static_head_kPa=round(1000*9.81*(h-155)/1e6,3)))
# Evaluate the eight Gauss points of each original eight-node brick using the original u and constitutive law.
vtk=(F/'Bracket.vtk').read_text().split()
i=vtk.index('POINTS');n=int(vtk[i+1]);x=np.array(vtk[i+3:i+3+3*n],float).reshape(n,3)
i=vtk.index('CELLS');ne=int(vtk[i+1]);c=np.array(vtk[i+3:i+3+9*ne],int).reshape(ne,9)[:,1:]
i=vtk.index('VECTORS');u=np.array(vtk[i+3:i+3+3*n],float).reshape(n,3)
xe=x[c];ue=u[c];peak=[]
for grad in arm.gauss:
    jac=np.einsum('eia,ib->eab',xe,grad)
    spatial=np.einsum('ia,eab->eib',grad,np.linalg.inv(jac))
    du=np.einsum('eia,eib->eab',ue,spatial)
    eps=np.stack([du[:,0,0],du[:,1,1],du[:,2,2],du[:,0,1]+du[:,1,0],du[:,1,2]+du[:,2,1],du[:,2,0]+du[:,0,2]],axis=1)
    xx,yy,zz,xy,yz,zx=(eps@arm.D.T).T
    peak.append(np.sqrt(((xx-yy)**2+(yy-zz)**2+(zz-xx)**2)/2+3*(xy**2+yz**2+zx**2)))
vm=np.max(peak,axis=0);hot=int(np.argmax(vm))
vals=dict(cells=ne,nodes=n,end_deflection_F_mm=json.loads((F/'structure.json').read_text())['gusseted_arm'][-1]['end_mm'],
    max_gauss_von_mises_MPa=round(float(vm[hot]),3),peak_cell_centroid_mm=[round(v,2) for v in xe[hot].mean(0)],
    assumed_HAZ_yield_MPa=110,screening_ratio=round(110/float(vm[hot]),2),required_ratio_assumed=2.0,
    scope='Local linear displacement postprocessing; clamp/ideal bonded webs. Weld notch, frame torsion and buckling excluded.')
# Mesh contour as vector overview, maximum Gauss von Mises per visible projected cell, no extrapolation.
html=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 390 200">']
colors=['#d4e5d4','#acccb9','#79a89e','#578780','#efad66','#d77446','#ad4734']
for j in np.argsort(-xe.mean(1)[:,1]):
    a=xe[j,:,0];b=xe[j,:,2];s=min(6,int(7*vm[j]/vm.max()))
    ix=[0,1,5,4];ps=' '.join(f'{28+a[k]:.1f},{38-b[k]:.1f}' for k in ix)
    html.append(f'<polygon points="{ps}" fill="{colors[s]}"/>')
(out/'支臂等效应力投影.svg').write_text(''.join(html)+'</svg>')
(out/'计算.json').write_text(json.dumps(dict(hydro=hydro,structure=vals,offset_575=tank.run(575,680,70*350/575)),ensure_ascii=False,indent=2))
print(json.dumps(vals))
