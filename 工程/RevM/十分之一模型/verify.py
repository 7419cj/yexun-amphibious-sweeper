"""Rebuild CAD, check binary STL shell edges, nominal layout and drawer motion."""
from collections import Counter
from pathlib import Path
import json,struct
import cadquery as cq
from model import parts,places,assembly,root,out

def shell_check(path):
    raw=path.read_bytes()
    n=struct.unpack_from('<I',raw,80)[0]
    assert len(raw)==84+50*n,path
    edges=Counter()
    for tri in struct.iter_unpack('<12fH',raw[84:]):
        v=(tri[3:6],tri[6:9],tri[9:12])
        assert len(set(v))==3,path
        edges.update(tuple(sorted((v[i],v[(i+1)%3]))) for i in range(3))
    assert set(edges.values())=={2},(path,Counter(edges.values()))
for p in out.glob('*.stl'):shell_check(p)
# Use all STEP nodes, including the rotated motor cradles.
objects=[(name,shape.moved(loc)) for shape,full,loc,_ in assembly for name in [full.split('/')[-1]]]
static=[]
moving=[]
for name,s in objects:
    if name.startswith(('06_screen_drawer','20_drawer_dog')): moving.append((name,s))
    else: static.append((name,s))
assert len(moving)==2
def overlaps(a,b):
    aa,bb=a.BoundingBox(),b.BoundingBox()
    if any(getattr(aa,k+'max')<=getattr(bb,k+'min')+1e-6 or getattr(bb,k+'max')<=getattr(aa,k+'min')+1e-6 for k in 'xyz'):return 0
    return a.intersect(b).Volume()
for i,(a,s) in enumerate(static):
    for b,t in static[:i]:
        assert overlaps(s,t)<.05,(a,b,overlaps(s,t))
for stroke in range(106):
    for moving_name,part in moving:
        moved=part.translate(cq.Vector(stroke,0,0))
        for name,s in static:assert overlaps(moved,s)<.05,(stroke,moving_name,name)
volume=lambda k:parts[k].val().Volume()
assert abs(sum(volume('alt_quarter_'+str(i)) for i in range(1,5))-volume('01_chassis'))<.001
qty={'01_chassis':1,'02_float_R':1,'02_float_L':1,'03_float_roof':2,'04_inspection_cap':6,'05_drawer_track':1,
     '06_screen_drawer':1,'07_dry_box':1,'08_dry_lid':1,'09_brush_yoke':1,'10_brush_core':1,'11_n20_cradle':5,
     '12_floating_weir':1,'13_guide_vane':1,'14_hinge_weir':2,'14_hinge_guide':2,'15_front_cover':1,'16_rear_bezel':1,
     '17_window_frame':1,'21_drawer_tongue':1,'22_pump_strap':2,'26_marker_plate':1,'27_bridge':2,'28_motor_plate':2,'28_motor_plate_L':2,'29_high_drive_tower':5,'30_splash_hood':5,'31_battery_box':1,'32_battery_lid':1,'33_brush_motor_plate':1}
mass=sum(volume(k)*v for k,v in qty.items())*1.27/1000
result={'closed_stl':len(list(out.glob('*.stl'))),'checked_STEP_instances':len(objects),'drawer_samples_mm':[0,105,1],
        'printed_boat_mass_g_solid_PETG':round(mass,1),'purchased_parts_budget_g_at_575g':round(575-mass,1),
        'ideal_twin_float_draft_mm_at_575g':round(575000/(2*194*35),1),'foam_pair_mass_g_at_30kg_m3':9.72,'draft_with_foam_mm_at_800g':round(800000/(2*(194*35+180*18)),1),'boat_print_quantities':qty}
(root/'模型验证.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(result)
