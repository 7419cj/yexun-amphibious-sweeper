"""Generate and reopen two removable, unpowered M10 clearance fixtures in millimetres."""
from dataclasses import dataclass
from pathlib import Path
import json
import math
import cadquery as cq
from cadquery import exporters, importers

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Fixture:
    title: str
    w: float
    h: float
    d: float
    back_gap: float
    mount_t: float
    mount_y: float
    mount_z: float
    sheet_x: float
    sheet_t: float
    reach: float
    arm_w: float
    lever: float
    gap: float
    tolerance: float
    pad_t: float
    pad_w: float
    jaw_t: float
    jaw_w: float
    post_r: float
    post_w: float
    screw_gap: float
    base_hole: float
    tap: float
    shaft: float
    standoff: float
    dummy_wall: float
    bolt_span: float
    lateral: float
    dx_target: float

    @property
    def base(self):
        return self.d+self.back_gap


FULL = Fixture('整机',247,251,66,22,16,282,280,74,2,105,34,78,1.35,.12,.8,6,
               2.5,16,132,8,4,4.5,3.3,4.5,11,3,8,8,2)
MODEL = Fixture('模型',28,28,13,2.2,1.6,39,39,14.1,.30,12.3,7.5,8.8,.16,.035,.10,.90,
                .30,2.6,17.2,2.2,.65,.85,.62,1.15,2.0,.8,1.36,2,.5)


def box(limits):
    (x0,y0,z0),(x1,y1,z1) = limits
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,cq.Vector(x0,y0,z0))


def centered(x0,x1,y,z,w,h):
    return ((x0,y-w/2,z-h/2),(x1,y+w/2,z+h/2))


def axial(x0,x1,y,z,diameter):
    return cq.Solid.makeCylinder(diameter/2,x1-x0,cq.Vector(x0,y,z),cq.Vector(1,0,0))


def radial(x0,x1,r0,r1,t,axis,sign):
    mid=sign*(r0+r1)/2
    extent=r1-r0
    return centered(x0,x1,mid,0,extent,t) if axis==1 else centered(x0,x1,0,mid,t,extent)


def x_clearance(s):
    return s.sheet_x-s.sheet_t/2-s.gap-s.pad_t-s.jaw_t-s.d


def items(s):
    solids = []
    boxes = []
    def add(name,shape,kind,limits):
        solids.append((name,shape,kind))
        boxes.extend((name,kind,l) for l in limits)

    # Inert, open-front calibration shell with flat peripheral face datum.
    # The rear wall carries the threaded holes, so a live transmitter stays sealed.
    outer=centered(0,s.d,0,0,s.w,s.h)
    void=centered(-1,s.d-s.dummy_wall,0,0,s.w-2*s.dummy_wall,s.h-2*s.dummy_wall)
    dummy=box(outer).cut(box(void))
    plate1=centered(s.sheet_x-s.sheet_t/2,s.sheet_x+s.sheet_t/2,0,0,2*s.reach,s.arm_w)
    plate2=centered(s.sheet_x-s.sheet_t/2,s.sheet_x+s.sheet_t/2,0,0,s.arm_w,2*s.reach)
    sheet=box(plate1).fuse(box(plate2)).clean()
    for y in (-s.bolt_span,s.bolt_span):
        for z in (-s.bolt_span,s.bolt_span):
            dummy=dummy.cut(axial(s.d-s.dummy_wall-.1,s.d+.1,y,z,s.tap if s.title=='整机' else .8))
            sheet=sheet.cut(axial(s.sheet_x-s.sheet_t,s.sheet_x+s.sheet_t,y,z,s.shaft))
            spacer=axial(s.d,s.sheet_x-s.sheet_t/2,y,z,s.standoff).cut(axial(s.d-.1,s.sheet_x,y,z,s.shaft))
            add(f"spacer_{y}_{z}",spacer,'moving',[centered(s.d,s.sheet_x-s.sheet_t/2,y,z,s.standoff,s.standoff)])
    add('inert_test_body',dummy,'moving',[outer])
    add('cross_follower',sheet,'moving',[plate1,plate2])
    base_bounds=centered(s.base,s.base+s.mount_t,0,0,s.mount_y,s.mount_z)
    base=box(base_bounds)
    for axis in (1,2):
        for sign in (-1,1):
            g=s.gap
            xfront=s.sheet_x-s.sheet_t/2-g
            xrear=s.sheet_x+s.sheet_t/2+g
            fpad=radial(xfront-s.pad_t,xfront,s.lever-s.pad_w/2,s.lever+s.pad_w/2,s.pad_w,axis,sign)
            rpad=radial(xrear,xrear+s.pad_t,s.lever-s.pad_w/2,s.lever+s.pad_w/2,s.pad_w,axis,sign)
            f_arm=radial(xfront-s.pad_t-s.jaw_t,xfront-s.pad_t,s.lever-s.pad_w/2,
                         s.post_r+s.post_w/2,s.jaw_w,axis,sign)
            r_arm=radial(xrear+s.pad_t,xrear+s.pad_t+s.jaw_t,s.lever-s.pad_w/2,
                         s.post_r+s.post_w/2,s.jaw_w,axis,sign)
            bridge=radial(xfront-s.pad_t-s.jaw_t,s.base,s.post_r-s.post_w/2,
                          s.post_r+s.post_w/2,s.jaw_w,axis,sign)
            jaw=box(bridge).fuse(box(f_arm)).fuse(box(r_arm)).clean()
            for u in (-s.screw_gap,s.screw_gap):
                y,z=(sign*s.post_r,u) if axis==1 else (u,sign*s.post_r)
                base=base.cut(axial(s.base-.1,s.base+s.mount_t+.1,y,z,s.base_hole))
                tap_depth=min(s.base-(xfront-s.pad_t-s.jaw_t)-.06*s.base_hole,
                              1.6*(4 if s.title=="整机" else .8))
                jaw=jaw.cut(axial(s.base-tap_depth,s.base+.1,y,z,s.tap))
            label=f'{axis}_{sign}'
            add('C_jaw'+label,jaw,'fixed',[f_arm,r_arm,bridge])
            add('wear_pad_F'+label,box(fpad),'fixed',[fpad])
            add('wear_pad_R'+label,box(rpad),'fixed',[rpad])
    add('reaction_board',base,'fixed',[base_bounds])
    return solids,boxes


def generate(s):
    parts, boxes=items(s)
    asm=cq.Assembly(name="M10_fixture")
    for name,shape,kind in parts:
        assert shape.isValid() and len(shape.Solids())==1, name
        asm.add(shape,name=name,color=cq.Color('#dc9661' if kind=='moving' else '#57849a'))
    path=ROOT/(s.title+'_M10双向限位台架.step')
    asm.export(str(path))
    reopened=importers.importStep(str(path)).solids().vals()
    assert len(reopened)==len(parts) and all(p.isValid() for p in reopened)
    # Check all pairs geometrically, including intended zero-volume mating faces.
    overlaps=[]
    for i,(a,a_shape,_) in enumerate(parts):
        aa=a_shape.BoundingBox()
        for b,b_shape,_ in parts[i+1:]:
            bb=b_shape.BoundingBox()
            if any(min(getattr(aa,k+'max'),getattr(bb,k+'max'))-
                   max(getattr(aa,k+'min'),getattr(bb,k+'min'))<=1e-6 for k in 'xyz'):
                continue
            v=a_shape.intersect(b_shape).Volume()
            if v>1e-5:overlaps.append([a,b,v])
    assert not overlaps, overlaps
    assert abs(sum(p.Volume() for p in reopened)-sum(p.Volume() for _,p,_ in parts))<.002
    return {"STEP毫米实体数":len(reopened),"所有回读实体有效":True,"名义非零体积干涉":overlaps,
            "盒背至最近固定前颚_mm":x_clearance(s),"固定反力板放大外廓_YZ_mm":[s.mount_y,s.mount_z],
            "孔说明":"基板为通孔，叉根小孔为攻丝底孔。采购螺钉、夹具工作台及外部手动位姿台另配。"}

if __name__=='__main__':
    stats={s.title:generate(s) for s in (FULL,MODEL)}
    (ROOT/'STEP回读与零位干涉.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    print(stats)
