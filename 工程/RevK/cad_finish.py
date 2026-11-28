from pathlib import Path
import json, cadquery as cq, numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.BRepFeat import BRepFeat_SplitShape
from OCP.TopoDS import TopoDS_Face,TopoDS
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
P=Path(__file__).parent;W=P.parent
def paint(h):
 return cq.Color(*(int(h[i:i+2],16)/255 for i in (0,2,4)),1)
main=paint('DED3BE');lower=paint('333039');accent=paint('B85A31')
def namecolor(n):
 if n in ('continuous_body_skin','cabinet_access_panel') or n.startswith(('flush_service_panel','panel_landing')):return main
 if n in ('bonnet_front','bonnet_rear','nav_housing','scanner_cap','bow_trim','charger_and_station_controls') or n.startswith('wheel_face_'):return lower
 if n in ('bin_handle','rear_pull_handle') or n.startswith(('powered_hook','clearable_catch','wheel_rim_mark_')):return accent
def divide(shape):
 cutter=BRepFeat_SplitShape(shape.wrapped)
 for h in (484.,501.):
  sec=BRepAlgoAPI_Section(shape.wrapped,gp_Pln(gp_Pnt(0,0,h),gp_Dir(0,0,1)),False);sec.ComputePCurveOn1(True);sec.Build()
  edges=cq.Shape.cast(sec.Shape()).Edges();print('section',h,len(edges),flush=True)
  for edge in edges:
   f=TopoDS_Face()
   if sec.HasAncestorFaceOn1(edge.wrapped,f):cutter.Add(TopoDS.Edge_s(edge.wrapped),f)
 cutter.Build();assert cutter.IsDone();out=cq.Shape.cast(cutter.Shape());assert out.isValid()
 print('default volume',out.Volume(),shape.Volume(),len(out.Solids()),len(shape.Solids()),flush=True)
 vv=out.Volume(1e-8);vv0=shape.Volume(1e-8);print('refined volume',vv,vv0,'delta',vv-vv0,flush=True)
 assert abs(vv-vv0)/vv0<.00001 and len(out.Solids())==len(shape.Solids())
 return out
def export(src,dst):
 assem=cq.Assembly.load(str(src));stats={}
 for node in assem.objects.values():
  if node.obj is None:continue
  n=node.name;co=namecolor(n)
  if co is not None:
   node.color=co
   if n=='continuous_body_skin':
    shp=node.obj;split=divide(shp);node.obj=split
    for face in split.Faces():
     box=face.BoundingBox();level=face.Center().z
     if box.zlen>1 and (box.zmin+.06<484<box.zmax-.06 or box.zmin+.06<501<box.zmax-.06):
      raise RuntimeError(('unsplit face',box.zmin,box.zmax))
     co=lower if level<484 else accent if level<501 else main
     node.addSubshape(face,color=co)
    stats={'old_faces':len(shp.Faces()),'new_faces':len(split.Faces()),'volume_mm3':split.Volume(),'parts':len(assem.objects)}
 print('saving',dst,stats,flush=True);assem.export(str(P/dst))
 return stats
k=export(W/'RevG/design/Machine_G10.step','Machine_K.step');export(W/'RevC/Dock.step','Dock_K.step');(P/'cadcheck.json').write_text(json.dumps(k))
