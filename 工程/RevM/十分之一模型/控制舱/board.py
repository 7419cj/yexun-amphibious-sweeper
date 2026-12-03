"""Build the low-current harness adapter with the KiCad 9 pcbnew Python module."""
from pathlib import Path
import csv
import pcbnew as k
ROOT=Path(__file__).resolve().parent
board=k.BOARD()
def point(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def footprint(lib,part,ref,x,y,angle=0):
    f=k.FootprintLoad('/usr/share/kicad/footprints/'+lib+'.pretty',part)
    f.SetFPID(k.LIB_ID(lib,part))
    f.SetReference(ref)
    f.SetValue(part)
    f.SetPosition(point(x,y))
    f.SetOrientationDegrees(angle)
    f.Reference().SetVisible(False)
    board.Add(f)
    return f
def line(layer,a,b,width):
    s=k.PCB_SHAPE();s.SetShape(k.SHAPE_T_SEGMENT)
    s.SetStart(point(*a));s.SetEnd(point(*b));s.SetWidth(k.FromMM(width))
    s.SetLayer(layer);board.Add(s)
nets={}
def net(name):
    if name not in nets:
        n=k.NETINFO_ITEM(board,name);board.Add(n);nets[name]=n
    return nets[name]
def track(name,a,b,layer=k.F_Cu):
    s=k.PCB_TRACK(board);s.SetStart(point(*a));s.SetEnd(point(*b))
    s.SetLayer(layer);s.SetWidth(k.FromMM(.4));s.SetNet(net(name));board.Add(s)
def label(word,x,y):
    t=k.PCB_TEXT(board);t.SetText(word);t.SetPosition(point(x,y));t.SetTextSize(point(1,1))
    t.SetTextThickness(k.FromMM(.16));t.SetLayer(k.F_SilkS);board.Add(t)
outline=[(0,0),(62,0),(62,44),(0,44),(0,0)]
for a,b in zip(outline,outline[1:]):line(k.Edge_Cuts,a,b,.05)
for i,(x,y) in enumerate([(4,4),(58,4),(4,40),(58,40)],1):
    footprint('MountingHole','MountingHole_2.2mm_M2','H'+str(i),x,y)
groups=[
    list(zip([4,5,12,6,7,13,8,9,14,10,11,15,16],
             'FL_IN1 FL_IN2 FL_PWM FR_IN1 FR_IN2 FR_PWM RL_IN1 RL_IN2 RL_PWM RR_IN1 RR_IN2 RR_PWM STBY'.split())),
    list(zip([17,18,21,1,2,42,39,40,41,'GND','3V3'],
             'BRUSH JET_L JET_R SDA SCL RUN_OK DRY_OK WATER READY GND VLOGIC'.split()))]
rows=[]
for g,group in enumerate(groups):
    top,bot=((8,15),(27,34))[g]
    refs=('J1','J2') if g==0 else ('J3','J4')
    hs=[footprint('Connector_PinHeader_2.54mm',f'PinHeader_1x{len(group):02d}_P2.54mm_Vertical',r,12,y,90) for r,y in zip(refs,(top,bot))]
    for i,(gpio,name) in enumerate(group):
        x=12+i*2.54
        for h in hs:
            p=h.FindPadByNumber(str(i+1));p.SetNet(net(name))
            assert (p.GetPosition()-point(x,top if h==hs[0] else bot)).EuclideanNorm()<10
        track(name,(x,top),(x,bot))
        rows.append([refs[0],i+1,gpio,refs[1],i+1,name])
    for ref,y in zip(refs,(top,bot)):label(ref,6.8,y)
    label('1',12,top-2.8)
# Four permission inputs get local fail-low bias to a common ground rail.
for i,name in enumerate(('RUN_OK','DRY_OK','WATER','READY')):
    x=12+(5+i)*2.54
    f=footprint('Resistor_SMD','R_0603_1608Metric','R'+str(i+1),x,38,-90)
    f.SetValue('10k')
    pads=sorted(f.Pads(),key=lambda p:p.GetPosition().y)
    for p,n in zip(pads,(name,'GND')):p.SetNet(net(n))
    track(name,(x,34),(x,k.ToMM(pads[0].GetPosition().y)))
    track('GND',(x,k.ToMM(pads[1].GetPosition().y)),(x,40))
    track('GND',(x,40),(x+2.54,40))
track('GND',(12+9*2.54,40),(12+9*2.54,34))
label('YEXUN  S3  SIGNAL  A1',31,21)
k.SaveBoard(str(ROOT/'signal.kicad_pcb'),board)
with (ROOT/'线束.csv').open('w',newline='') as out:
    w=csv.writer(out);w.writerow(['主控侧排针','脚','DevKit丝印GPIO或电源','外设侧排针','脚','信号']);w.writerows(rows)
