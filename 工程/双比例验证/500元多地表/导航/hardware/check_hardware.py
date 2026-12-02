"""Host regression for real board adapters with in-memory pins and I2C. No plant data."""
import sys
if sys.implementation.name=="micropython":
    import field,sweep_policy
    p=sweep_policy.Controller((1.2,.8),(.35,.4),[(.8,.4)])
    sensor=dict(ts=0.,ranges=[.795,.355,.355],yaw=0.,compass_valid=True,brush_a=.01,brush_pulse_age=.1,
                jam_limit_a=.7,drive_ready=True,mode="land",leak=False,bumper=False,estop=False,charging=False)
    assert p.tick(.1,sensor)[3]=="DRIVE"
    sensor["leak"]=True
    assert p.tick(.14,sensor)[3]=="INTERLOCK"
    assert p.tick(.19,sensor)[3]=="INTERLOCK"
    assert field.mode_of(500,((0,100),(1300,2000),(3100,4095)))=="invalid"
    print("Unix MicroPython policy DRIVE -> latched INTERLOCK")
    sys.exit(0)
import time,types
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
clock=[0]
time.ticks_ms=lambda:clock[0]
time.ticks_diff=lambda a,b:a-b
time.sleep_ms=lambda n:clock.__setitem__(0,clock[0]+n)
class Pin:
    OUT,IN,OPEN_DRAIN,IRQ_FALLING=1,2,3,4
    def __init__(self,n,mode=None,value=0):self.n=n;self.val=value
    def value(self,*v):
        if v:self.val=v[0]
        return self.val
    def on(self):self.val=1
    def off(self):self.val=0
    def irq(self,**k):self.cb=k['handler']
class PWM:
    def __init__(self,p,**k):self.v=k['duty_u16']
    def duty_u16(self,v):self.v=v
class ADC:
    ATTN_11DB,WIDTH_12BIT=1,1
    def __init__(self,p):self.val=0
    def atten(self,x):pass
    def width(self,x):pass
    def read(self):return self.val
class Bus:
    def __init__(self,*a,**k):
        self.devices={0x40,0x0d};self.reg={};self.good=11
    def scan(self):return sorted(self.devices)
    def writeto_mem(self,a,r,v):self.reg[a,r]=v
    def readfrom_mem(self,a,r,n):
        if a==0x0d and r==0x0d:return b'\xff'
        if a==0x0d and r==6:return b'\x01'
        if a==0x0d and r==0:return bytes([100,0,246,255,0,0])
        if a==0x40 and r==1:return bytes([0,100])
        if a==0x40 and r==2:return bytes([0x38,2])
        if a in (48,49,50) and r==0x13:return b'\x07'
        if a in (48,49,50) and r==0x14:return bytes([self.good<<3]+[0]*9+[1,0xf4])
        return self.reg[a,r]
class TOF:
    def __init__(self,bus,io_timeout_ms):assert io_timeout_ms>0;self.bus=bus
    def set_address(self,addr):self.bus.devices.add(addr)
    def start_continuous(self,t):assert t==50
class WDT:
    def __init__(self,**k):pass
    def feed(self):pass
machine=types.ModuleType('machine');machine.Pin=Pin;machine.I2C=Bus;machine.PWM=PWM;machine.ADC=ADC;machine.WDT=WDT
sys.modules['machine']=machine
vl=types.ModuleType('vl53l0x');vl.VL53L0X=TOF;sys.modules['vl53l0x']=vl
import board_io,field,main
def passed(n):print("OK",n)
def rejected(f):
    try:f()
    except (TypeError,IndexError,KeyError,ValueError):return
    raise AssertionError("invalid data accepted")
c=dict(commissioned=True,record="fixture",medium="land",mode_adc=[[0,200],[1600,2050],[3700,4095]],
       leak_adc=[500,2200,4000],compass_offset=[0,0],compass_scale=[1,1],field_norm=[80,160],
       yaw_sign=1,yaw_zero_deg=0,shunt_ohm=.1,track_m=.17,polarity=[1,1],jam_limit_a=.7,brush_pwm=.32,
       beam_xy_m=[[.055,0],[0,.045],[0,-.045]],beam_yaw_deg=[0,90,-90],
       pwm_cap=.6,pwm_start=[.1,.1],speed_at_cap_m_s=[.17,.17],size_m=[1.2,.8],launch_m=[.35,.4],goals_m=[[.8,.4]])
field.validate(c)
rejected(lambda:field.validate(dict(c,leak_adc=[.1,.2,.3])))
rejected(lambda:field.validate(dict(c,mode_adc=[[0,200],[190,999],[3000,4050]])))
rejected(lambda:field.validate(dict(c,launch_m=[.1,.4])))
rejected(lambda:field.validate(dict(c,beam_xy_m=[[.055,.012],[0,.045],[0,-.045]])))
rejected(lambda:field.validate(dict(c,beam_yaw_deg=[0,92,-90])))
import json
rejected(lambda:field.validate(json.loads((HERE/'commissioning.template.json').read_text())))
assert field.mode_of(1000,c["mode_adc"])=="invalid" and field.leak_alarm(4095,c["leak_adc"]) and field.leak_alarm(0,c['leak_adc']) and not field.leak_alarm(2200,c['leak_adc'])
passed("templates/ADC/launch guards")
s=board_io.Sensors()
r=s.read()
assert s.bus.scan()==[13,48,49,50,64] and r['age_ms']>220
time.sleep_ms(50);r=s.read()
assert r['ranges']==[.5,.5,.5] and r['age_ms']==100 and r['mag']==(100,-10,0) and r['shunt_raw']==100
assert board_io.heading(r['mag'],c)[1] and not board_io.heading((1,1,0),c)[1]
s.bus.good=4;time.sleep_ms(50);r=s.read();assert r["ranges"]==[None]*3
s._pulse(None);s._pulse(None);assert s.pulses==1
time.sleep_ms(7);s._pulse(None);assert s.pulses==2
passed("3 x ToF status/age, QMC axes, INA shunt, Hall debounce")
o=board_io.Outputs();assert not o.enable.val and not o.brush.v
o.apply(.05,0,True,c);assert o.enable.val and o.brush.v>0 and all(p.v>0 for p in o.pwm)
t=clock[0];o.apply(-.05,0,False,c);assert clock[0]-t==4 and not o.brush.v
o.apply(.05,0,True,dict(c,medium="water"));assert not o.brush.v
o.stop();assert not o.enable.val and not any(p.v for p in o.pwm)
passed("bridge inhibition / reversal coast / water brush disabled")
g=field.StartGate("land")
assert not g.update(0,'land',False)
assert not g.update(1,'centre',False)
assert not g.update(1.9,'land',False)
assert not g.update(2.,'centre',False)
assert not g.update(3.1,'centre',False)
assert g.update(3.2,'land',False)
assert not g.update(3.3,'water',False) and not g.update(3.4,'land',False)
passed("manual centre dwell and latched mode change")
class OutputRecorder:
    history=[]
    def __init__(self):pass
    def stop(self):self.history.append((clock[0],False))
    def apply(self,v,w,b,c):self.history.append((clock[0],bool(v or w)))
class Samples:
    def __init__(self):
        self.n=0;self.mode=ADC(None);self.leak=ADC(None);self.bump=[Pin(35),Pin(36)]
    def read(self):
        self.n+=1
        if self.n>40:raise KeyboardInterrupt()
        self.mode.val=1800 if self.n<=23 else 100
        self.leak.val=0 if self.n==32 else 2200
        return dict(mode_adc=self.mode.read(),leak_adc=self.leak.read(),bump=[0,0],mag=[100,0,0],shunt_raw=100,
                    pulse_age=.1,ranges=[.795,.355,.355],age_ms=90)
real_site=main.site
main.site=lambda:{"land":c}
main.Sensors=Samples
main.Outputs=OutputRecorder
clock[0]=0
try:main.run()
except KeyboardInterrupt:pass
log=OutputRecorder.history
assert not any(v for t,v in log if t<1150) and any(v for t,v in log if 1150<=t<1550) and not any(v for t,v in log if t>=1550) and not log[-1][1],log
passed("real main + policy: bench to drive, first leak stops and stays latched")


from tempfile import TemporaryDirectory
import os
main.site=real_site
old_cwd=os.getcwd()
water=dict(c,medium="water")
with TemporaryDirectory() as folder:
    try:
        os.chdir(folder)
        main.preflight=lambda path:None
        for cfg in (c,water):
            main.prepare_arm()
            Path("pending").write_text(json.dumps(cfg))
            main.store_profile("pending")
        assert set(main.site())=={"land","water"}
        main.prepare_arm()
        Path("pending").write_text(json.dumps(dict(water,mode_adc=[[1,190],[1700,2000],[3800,4090]])))
        rejected(lambda:main.store_profile("pending"))
        assert main.site() is None
        main.prepare_arm()
        Path("pending").write_text(json.dumps(water))
        main.store_profile("pending")
        assert set(main.site())=={"land","water"}
    finally:os.chdir(old_cwd)
passed("add both profiles, incompatible selector fails locked, retry recovers opposite medium")
class WaterSamples(Samples):
    def read(self):
        r=super().read()
        if self.n>23:self.mode.val=3950;r["mode_adc"]=3950
        return r
class MediumRecorder(OutputRecorder):
    media=[]
    def apply(self,v,w,b,cfg):
        if v or w:self.media.append((cfg['medium'],b))
        super().apply(v,w,b,cfg)
main.site=lambda:{"land":c,"water":water}
main.Sensors=WaterSamples
main.Outputs=MediumRecorder
clock[0]=0
try:main.run()
except KeyboardInterrupt:pass
assert MediumRecorder.media and all(mode=="water" and not brush for mode,brush in MediumRecorder.media)
passed("cold start + centre selects stored water calibration, brush held OFF")
