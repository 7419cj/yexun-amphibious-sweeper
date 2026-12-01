"""RevF intact fresh-water float geometry; scan heel from upright for first equilibrium."""
import json,sys,math
from pathlib import Path
from scipy.optimize import brentq
from numpy import array
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[2]/'RevF/release'))
from stability import base,integrate
def case(mass,offset):
    def sample(deg):
        a=math.radians(deg);c,s=math.cos(a),math.sin(a)
        surface=base@array([[1,0,0],[0,c,-s],[0,s,c]])
        lo,hi=surface[:,:,2].min()-1,surface[:,:,2].max()+1
        z=brentq(lambda h:integrate(surface,h)[0]-mass,lo,hi)
        buoy=integrate(surface,z)[1]
        return buoy[1]-offset/mass*c-680*s,z,810*c-1072*s-z
    phi=0.
    if offset:
        for end in range(1,31):
            if sample(end)[0]>=0:
                phi=brentq(lambda t:sample(t)[0],end-1,end);break
        else:return dict(mass_kg=mass,offset_kg_mm=offset,equilibrium='no root in 0..30 deg')
    _,level,free=sample(phi)
    return dict(mass_kg=mass,offset_kg_mm=offset,heel_deg=round(phi,3),
                waterline_mm=round(level,2),low_deck_freeboard_mm=round(free,1))
results=[case(m,o) for m in (575,642,700) for o in (0,24500)]
(root/'浮态敏感性.json').write_text(json.dumps(results,indent=2))
print(results)
