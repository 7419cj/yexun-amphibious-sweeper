from pathlib import Path
import cadquery as cq,numpy as np
p=Path(__file__).resolve().parent;s=cq.importers.importStep(str(p/'OAK.stp')).val()
for i,o in enumerate(s.Solids()):
 b=o.BoundingBox()
 print(i,' '.join(f'{getattr(b,k+"min"):.2f},{getattr(b,k+"max"):.2f}' for k in 'xyz'),len(o.Faces()),flush=True)
v,t=s.tessellate(.2,.18);a=np.array([q.toTuple() for q in v]);np.savez(p/'oakmesh.npz',v=a,t=t)
