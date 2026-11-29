from pathlib import Path
import cadquery as cq
p=Path(__file__).resolve().parent;groups={n:[] for n in ('Crown','Optics','Throat','Drive')}
for f in ('RangeCrown','Throat'):
 a=cq.Assembly.load(str(p/(f+'.step')))
 for n,o in a.objects.items():
  if not isinstance(o.obj,cq.Shape):continue
  n=n.rsplit('/',1)[-1]
  k=('Optics' if n.startswith(('optical_','tof_','sensor_')) else 'Crown') if f=='RangeCrown' else ('Drive' if n.startswith('L12_') else 'Throat')
  groups[k].append(o.obj)
for n,sh in groups.items():cq.exporters.export(cq.Compound.makeCompound(sh),str(p/(n+'_view.stl')),tolerance=.25)
