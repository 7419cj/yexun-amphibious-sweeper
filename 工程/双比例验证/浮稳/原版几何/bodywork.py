"""Integrated vented outer body and independent buoyancy chambers, all in millimetres."""
import cadquery as cq
def contour():
 p=cq.Workplane('XZ').moveTo(-1215,388)
 p=p.bezier([(-1215,454),(-1185,503),(-1148,540)],includeCurrent=True)
 p=p.bezier([(-1037,651),(-909,791),(-755,840)],includeCurrent=True)
 p=p.bezier([(-698,858),(-640,865),(-566,865)],includeCurrent=True).lineTo(658,865)
 p=p.bezier([(762,865),(864,850),(928,820)],includeCurrent=True)
 p=p.bezier([(959,805),(970,779),(970,745)],includeCurrent=True).lineTo(970,286)
 p=p.bezier([(970,221),(936,185),(865,185)],includeCurrent=True).lineTo(-986,185)
 p=p.bezier([(-1095,185),(-1215,283),(-1215,388)],includeCurrent=True).close()
 return p.val()
def outer_skin_volume():
 w=contour()

 sh=cq.Solid.extrudeLinear(w,[],(0,2260,0)).translate((0,-1130,0))
 return cq.Workplane(obj=sh).faces('>Y or <Y').edges().fillet(68).val()
def tank(t=0):
 # Inner face Y=768 preserved for the welded load spreader. Caps and partitions built separately.
 sh=cq.Workplane('XY').box(1934-2*t,332-2*t,598-2*t).edges('|Z').fillet(78-t).edges('not |Z').fillet(28-t).val().translate((-37,0,511))
 # Raked forward ceiling follows the front cover, with clearance.
 roof=(cq.Workplane('XZ').polyline([(-1200,110),(-1200,411-t),(-770,810-t),(1100,810-t),(1100,110)]).close().extrude(240,both=True).val())
 return sh.intersect(roof)
