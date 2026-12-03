"""Model envelopes in mm, with the original pontoon keel as hydrostatic z=0."""
from pathlib import Path
import json
import numpy as np
from scipy.optimize import brentq
import cadquery as cq
ROOT=Path(__file__).resolve().parent
R=21
BARREL=138
BAG_Y=138
BAG_Z=24
def capsule():
    # Revolve an exact cylinder with two hemispherical ends around X.
    a=BARREL/2
    edge=(cq.Workplane('XY').moveTo(-a-R,0)
          .threePointArc((-a-R/2**.5,R/2**.5),(-a,R)).lineTo(a,R)
          .threePointArc((a+R/2**.5,R/2**.5),(a+R,0)).close())
    return edge.revolve(360,(0,0),(1,0)).val()
def build():
    donor=cq.Assembly.load(str(ROOT.parent/'布局参考.step'))
    bag=capsule()
    for name in ('收拢','充满'):
        assembly=cq.Assembly()
        for shape,path,loc,_ in donor:
            key=path.split('/')[-1]
            if not key.startswith('foam_'):assembly.add(shape,loc=loc,name=key)
        for side in (-1,1):
            if name=='充满':
                shape=bag.translate(cq.Vector(0,side*BAG_Y,3+BAG_Z))
            else:
                shape=cq.Workplane().box(180,7,40).translate((0,side*118,3+BAG_Z)).val()
            assembly.add(shape,name=f'bladder_{side}',color=cq.Color(.95,.47,.13))
        assembly.save(str(ROOT/(name+'.step')))
    return bag.Volume()/1000
def hydro(mass,working,grid=0.5):
    # Integrate transverse strips; exact displaced X length for a capsule at given y,z.
    y,z=np.meshgrid(np.arange(-161+grid/2,161,grid),np.arange(grid/2,65,grid))
    length=np.where(np.abs(np.abs(y)-97)<17.5,194.,0.)
    for side in working:
        radius2=(y-side*BAG_Y)**2+(z-BAG_Z)**2
        length+=np.where(radius2<R**2,BARREL+2*np.sqrt(np.maximum(0,R**2-radius2)),0.)
    valid=length>0;y,z=y[valid],z[valid]
    vol=length[valid]*grid**2
    def pose(angle):
        c,s=np.cos(angle),np.sin(angle)
        vertical=z*c-y*s
        order=vertical.argsort()
        sums=vol[order].cumsum()
        i=sums.searchsorted(mass*1000)
        if i>=len(order):raise ValueError('Insufficient displacement')
        # Fractional strip volume at the surface; ties averaged to retain symmetry.
        water=vertical[order[i]]
        below=vertical<water;at=vertical==water
        ratio=(mass*1000-vol[below].sum())/vol[at].sum()
        horizontal=y*c+z*s
        cb=((horizontal[below]*vol[below]).sum()+ratio*(horizontal[at]*vol[at]).sum())/(mass*1000)
        return cb-45*s,water
    phi=0.
    if len(working)==1:
        # Follow the initial heel toward the failed side to the first restoring root.
        for deg in range(1,31):
            trial=-working[0]*np.radians(deg)
            if pose(trial)[0]*working[0]<=0:
                phi=brentq(lambda a:pose(a)[0],*sorted((phi,trial)))
                break
            phi=trial
        else:
            return dict(mass_g=mass,inflated=1,status="no equilibrium detected within 30 deg")
    _,water=pose(phi)
    return dict(mass_g=mass,inflated=len(working),heel_deg=round(np.degrees(phi),2),
                water_at_center_mm=round(water/np.cos(phi),1),
                low_pontoon_rim_freeboard_mm=round(65*np.cos(phi)-114.5*abs(np.sin(phi))-water,1))
if __name__=='__main__':
    volume=build()
    rows=[hydro(m,w) for m in (750,800,850) for w in ([],[-1,1],[1])]
    assert abs(volume-np.pi*R*R*(BARREL+4*R/3)/1000)<.01
    for w in ([],[-1,1],[1]):
        fine,base=hydro(800,w,.25),hydro(800,w)
        assert fine.get('status')==base.get('status')
        if 'status' not in base:
            assert abs(fine['low_pontoon_rim_freeboard_mm']-base['low_pontoon_rim_freeboard_mm'])<.6
    (ROOT/'静水校核.json').write_text(json.dumps(dict(full_volume_ml_each=round(volume,1),cases=rows),indent=2))
    print(rows)
