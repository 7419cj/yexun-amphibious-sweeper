"""A3 passive floating-lip skimmer, physical model millimetres, +X aft."""
import csv
import json
import math
from pathlib import Path

import cadquery as cq
import numpy as np
from scipy.optimize import brentq

out=Path(__file__).resolve().parent
RHO={"PETG":1.27,"PET":1.38,"EPP":.030,"SS":7.85}  # g/cm³
XH,ZH=-163.,55.
def box(a,b):
    d=np.subtract(b,a)
    return cq.Workplane("XY").box(*d).val().translate(tuple(np.array(a)+d/2))
def mirrorbox(a,b,s=1):
    return box((a[0],min(a[1]*s,b[1]*s),a[2]),(b[0],max(a[1]*s,b[1]*s),b[2]))
def ycyl(x,y1,y2,z,r):
    return cq.Solid.makeCylinder(r,abs(y2-y1),cq.Vector(x,min(y1,y2),z),cq.Vector(0,1,0))
def xcyl(y,z,x,r,l):
    return cq.Solid.makeCylinder(r,l,cq.Vector(x,y,z),cq.Vector(1,0,0))
def fuse(p):
    return p[0].fuse(*p[1:]).clean()
def xy(poly,z,h):
    return cq.Workplane("XY").polyline(poly).close().extrude(h).val().translate((0,0,z))
def xz(poly,y0,y1):
    # Normal of CadQuery XZ is -Y.
    return cq.Workplane("XZ").polyline(poly).close().extrude(y1-y0).val().translate((0,y1,0))
def posed(sh,a):
    return sh.rotate((XH,0,ZH),(XH,1,ZH),a)
def csvout(name, rows):
    with (out/name).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def pieces():
    base=[box((-129,-46,42),(-126.2,46,45))]
    for s in (-1,1):
        ear=mirrorbox((-122.4,39,40),(-120,51,56),s).cut(xcyl(s*45,48,-124,1.7,6))
        base.extend([ear,mirrorbox((-129,42.5,42),(-122.2,47.5,44.6),s),
          mirrorbox((-128.3,35,42.3),(-126.3,45,48.3),s),
          mirrorbox((-166.5,35,47),(-126.6,39.4,48.5),s),
          mirrorbox((-164.5,37.4,48),(-126.6,39.1,51.2),s),
          mirrorbox((-128.9,34.5,47.9),(-127,39,55.8),s),
          mirrorbox((-165.5,37.5,47.9),(-160.5,39.5,55.2),s),
          ycyl(XH,s*37.2,s*39.5,ZH,2.7).cut(ycyl(XH,s*35.5,s*40,ZH,1.15)),
          mirrorbox((-167,38.8,49.6),(-164,55.5,51.4),s)])
        # The projecting end of the journal crank follows a curved stop window on each bracket.
        stop=mirrorbox((-172.7,35.8,52.6),(-167.2,37.65,60.9),s)
        stops=[]
        for angle in np.linspace(-12,16,10):
            rad=math.radians(angle)
            px=XH-7*math.cos(rad)+1.7*math.sin(rad)
            pz=ZH+7*math.sin(rad)+1.7*math.cos(rad)
            stops.append(ycyl(px,s*35.5,s*38,pz,.83))
        stop=stop.cut(fuse(stops))
        base.extend([stop,mirrorbox((-171.6,37.5,52.8),(-162.6,38.35,54.4),s)])
        # Two lower saddles and outer lips per fixed float accept replaceable retaining straps.
        for x in (-162.5,-136.5):
            base += [mirrorbox((x,38.5,48.4),(x+2.5,90.2,50),s),
                     mirrorbox((x,67.8,49.8),(x+2.5,69,57.5),s),
                     mirrorbox((x,89,49.8),(x+2.5,90.2,57.5),s)]
        # Each guide terminates outside the floats; inlet fore tips at |Y| 67.
        base.append(xy([(-201,66*s),(-201,67.2*s),(-165,55.2*s),(-165,54*s)],50.8,17.2))
        # Inward-facing leaf guides end upstream of the moving floats; the 68-mm lip defines the credited width.
        base.append(xy([(-201,66*s),(-201,67.2*s),(-190.9,35.2*s),(-191.8,34.5*s)],50.8,16.7))
        # Bypass the rear float saddle above the screwdriver cylinder.
        base += [mirrorbox((-136.5,38.1,49.5),(-134,40.8,53),s),
                 mirrorbox((-136.5,39.8,51.65),(-134,51.3,53),s),
                 mirrorbox((-136.5,50.4,49.6),(-134,52,53),s)]
    carrier=fuse(base)
    for s in (-1,1):
        carrier=carrier.cut(ycyl(XH,s*31.8,s*40.3,ZH,1.15))
        # Front screw and hex-key insertion path stops at the ear face.
        tool=xcyl(s*45,48,-144,3.25,21.6)
        carrier=carrier.cut(tool)
        assert carrier.intersect(tool).Volume()<1e-6
    shell=box((-161.4,-37,48.5),(-129,37,77)).cut(box((-163,-36.2,49.3),(-129.8,36.2,78)))
    # Solid 6.5-mm lip apron closes unintended underwater bypass at the front of the basket.
    shell=shell.fuse(box((-161.4,-37,48.5),(-160.6,37,53.50)))
    for s in (-1,1):
        shell=shell.cut(mirrorbox((-162,31.5,48),(-160.45,35.8,59),s))
    rear_y=np.arange(-32,33,4)
    side_x=np.arange(-158,-131,4)
    rows_z=((50.5,59.5),(61.,74.5))
    drain_tools=[]
    for z0,z1 in rows_z:
        drain_tools += [box((-130.1,y-1.1,z0),(-128.8,y+1.1,z1)) for y in rear_y]
        for x in side_x:
            drain_tools.append(box((x-1.1,-38,z0),(x+1.1,38,z1)))
    # Four longitudinal slot banks, twelve 2.2-mm slots per bank.
    bottom=[(x,y) for x in (-158,-150,-142,-134) for y in np.arange(-33,34,6)]
    drain_tools += [box((x-2.7,y-1.1,48.2),(x+2.7,y+1.1,49.6)) for x,y in bottom]
    basket=shell.cut(cq.Compound.makeCompound(drain_tools))
    # Thin screen edge supported on the tray walls; leaf gate flexes into the basket.
    rail=box((-155.95,-36.6,52.5),(-154.95,36.6,53.6))
    clamp=box((-155.75,-36.6,71.7),(-154.98,36.6,73.2))
    basket=fuse([basket,rail,clamp])
    base_geom=[("Carrier",carrier,"PETG"),("Basket",basket,"PETG")]
    lip=xz([(-185,56.14),(-162,53.14),(-162,53.90),(-185,56.90)],-34,34)
    mov=[lip]
    floats=[]
    for s in (-1,1):
        journal=ycyl(XH,s*32,s*35.4,ZH,2.15).cut(ycyl(XH,s*31.8,s*35.6,ZH,1.15))
        crank=xz([(-171.1,55.75),(-162.8,54.2),(-162.8,56),(-170.7,57.8)],*sorted((33.7*s,35.5*s)))
        crankpin=ycyl(-170,s*35.35,s*37.3,56.7,.65)
        mov += [journal,crank,crankpin,mirrorbox((-181.4,33.55,55.95),(-179.2,34.6,60.05),s),mirrorbox((-183,33.7,59.05),(-178,40,60.15),s)]
        floats.append(mirrorbox((-189.5,40,57.8),(-171,50,71.8),s))
        base_geom.append(("Pin_"+str(s),ycyl(XH,s*31.9,s*40.1,ZH,1),"SS"))
    # Bore through the lip itself where its plate enters the inner hub; each pin is separate.
    blade=fuse(mov)
    for s in (-1,1):
        blade=blade.cut(ycyl(XH,s*31.8,s*35.6,ZH,1.15))
    sheet=box((-154.93,-35.4,53.2),(-154.73,35.4,73.2))
    for y in (-21,-7,7,21):
        sheet=sheet.cut(box((-155,y-.25,53),(-154,y+.25,70)))
    base_geom.extend([("Flexible_gate",sheet,"PET"),("Lip",blade,"PETG"),
                      ("Port_float",floats[0],"EPP"),("Starboard_float",floats[1],"EPP")])
    for side in (-1,1):
        base_geom.append(("Fixed_float_"+str(side),mirrorbox((-184,69,50),(-126,89,80),side),"EPP"))
    return base_geom,rows_z,rear_y,side_x,bottom


def main():
    parts,rows_z,rear_y,side_x,bottom=pieces()
    d={name:sh for name,sh,_ in parts}
    assert all(sh.isValid() and len(sh.Solids())==1 for _,sh,_ in parts)
    for i,(nm,q,_) in enumerate(parts):
        for name,p,_ in parts[:i]:
            overlap=q.intersect(p).Volume()
            assert overlap < .005,(nm,name,overlap)
    masses=[]
    m3=np.zeros(3)
    summed=0.
    for name,sh,mat in parts:
        g=sh.Volume()*RHO[mat]/1000
        c=np.array(sh.Center().toTuple());m3+=g*c;summed+=g
        masses.append({"件":name,"材质":mat,"CAD体积cm3":round(sh.Volume()/1000,4),"按密度估重g":round(g,4),
                       "X_mm":round(c[0],3),"Y_mm":round(c[1],3),"Z_mm":round(c[2],3)})
    csvout("水头分件质量.csv",masses)
    assembly=cq.Assembly(name="Yexun_model_passive_surface_skimmer")
    colors={"PETG":cq.Color(.17,.47,.5),"PET":cq.Color(.3,.65,.8,.65),"EPP":cq.Color(.9,.75,.48),"SS":cq.Color(.6,.64,.68)}
    for name,sh,mat in parts:
        assembly.add(sh,name=name,color=colors[mat])
    dest=out/"前置水面撇叶头_毫米.step"
    assembly.save(str(dest))
    read=cq.importers.importStep(str(dest)).val()
    assert len(read.Solids())==len(parts) and abs(read.Volume()-sum(p.Volume() for _,p,_ in parts))<.5
    for name, filename in (("Carrier","共用孔位托架与导叶臂"),("Basket","上抽开孔篮"),("Lip","浮动入水唇")):
        cq.exporters.export(d[name],str(out/(filename+".stl")),tolerance=.08,angularTolerance=.12)
    # X-axis torque arm about a transverse pin for floating deck and both real rotated floats.
    moving=[(d[name],density) for name,density in (("Lip",1.27),("Port_float",.03),("Starboard_float",.03))]
    static=[d[k] for k in ("Carrier","Basket","Flexible_gate")]
    def rocking(angle,water):
        cached=[(posed(sh,angle),density) for sh,density in moving]
        submerged=box((-240,-90,0),(-110,90,water))
        gravity=0.;buoyancy=0.;lift=0.
        for q,rho in cached:
            gravity+=q.Volume()/1000*rho*(XH-q.Center().x)
            wet=q.intersect(submerged)
            if wet.Volume()>.001:
                lift+=wet.Volume()/1000
                buoyancy+=wet.Volume()/1000*(XH-wet.Center().x)
        return buoyancy-gravity,lift
    sweep=[]
    for a in np.linspace(-12,16,15):
        solids=[posed(q,a) for q,_ in moving]
        clash=max(q.intersect(p).Volume() for q in solids for p in static)
        sweep.append((float(a),round(clash,6)))
    assert max(v for a,v in sweep)<.005,sweep
    for beyond in (-16,20):
        assert posed(d["Lip"],beyond).intersect(d["Carrier"]).Volume()>.005,beyond
    states=[]
    for wl in (54,57,58,60,62,65,67,68,71):
        f=lambda a:rocking(a,wl)[0]
        if f(-12)<0:a=-12; mode="达评估下界"
        elif f(16)>0:a=16;mode="达评估上界"
        else:a=brentq(f,-12,16,xtol=.015);mode="自由平衡"
        ang=math.radians(a); leading_z=ZH+22*math.sin(ang)+1.9*math.cos(ang)
        lift=rocking(a,wl)[1]
        states.append({"局部水面Z_mm":wl,"浮唇角_deg":round(a,3),"前缘顶Z_mm":round(leading_z,3),
          "前缘淹没_mm":round(wl-leading_z,3),"状态":mode,"可动组件排水_g":round(lift,3)})
    csvout("水位与入水唇平衡.csv",states)
    # Conservative outlet area: use only the rear panel; also report physical bottom/sides without credit.
    budget=[]
    for wl in (58,62,67):
        draft=next(r["前缘淹没_mm"] for r in states if r["局部水面Z_mm"]==wl)
        height=sum(max(0,min(wl,b)-a) for a,b in rows_z)
        back=len(rear_y)*2.2*height
        other=2*len(side_x)*2.2*height+len(bottom)*5.4*2.2
        for speed in (.10,.149,.20):
            for blockage in (0,.5,.75,.9):
                useful=back*(1-blockage)
                Q=max(0,draft)*68*speed  # mL/s (mm² times m/s)
                head=(Q*1e-6/(.6*useful*1e-6))**2/(2*9.81)*1000
                budget.append({"局部水面Z_mm":wl,"相对速度_m_s":speed,"假设堵塞率":blockage,
                  "后排湿开孔_mm2":round(back,2),"底侧湿开孔_mm2":round(other,2),"入流上界_mL_s":round(Q,3),
                  "后排有效_mm2":round(useful,3),"维持流量所需压头_mm":round(head,3),
                  "来流动压等效水头_mm":round(speed**2/2/9.81*1000,3)})
    csvout("排水孔与堵塞敏感性.csv",budget)
    outdata={"组件净估质量g":round(summed,4),"含已建金属销不含共用M3螺钉止退和胶材":"待称",
             "干重心毫米":np.round(m3/summed,3).tolist(),"姿态零件均为毫米":len(parts),"内运动扫掠检查":sweep,
             "去除平行于X取极薄表面的数值接触阈值_mm3":.005,"底网有效实际孔数":len(bottom)}
    print(json.dumps(outdata,ensure_ascii=False),flush=True)
    (out/"三维回读与质量矩.json").write_text(json.dumps(outdata,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
