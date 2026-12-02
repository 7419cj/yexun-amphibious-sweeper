"""On power-up stay inhibited until site data, centre dwell and inputs are valid."""
import time
import json
from math import isfinite
from machine import WDT
from board_io import Outputs, Sensors, heading
from field import StartGate, validate, mode_of, leak_alarm
from sweep_policy import Controller

def selftest(count=8):
    out=Outputs()
    out.stop()
    try:
        s=Sensors()
        print("I2C",s.bus.scan(),"RUN/brush locked; front/left/right in metres")
        for _ in range(count):
            time.sleep_ms(80)
            print(s.read())
    finally:
        out.stop()

def profiles(doc):
    if "slots" not in doc:
        single=validate(doc)
        return {single["medium"]:single}
    slots=doc["slots"]
    if not 1<=len(slots)<=2:raise ValueError("slots")
    first=None
    for medium,c in slots.items():
        validate(c)
        if medium!=c["medium"]:raise ValueError("slot medium")
        if first is None:first=c
        if first["mode_adc"]!=c["mode_adc"]:raise ValueError("both modes need the same physical selector windows")
    return slots

def site():
    try:
        with open("site.json") as f:return profiles(json.load(f))
    except (OSError,KeyError,TypeError,ValueError,IndexError) as exc:
        print("BENCH_LOCK: site configuration",exc)
        return None

def run():
    out=Outputs()
    out.stop()
    try:
        slots=site()
        if slots is None:
            selftest(4)
            return
        c=next(iter(slots.values()))
        s=Sensors()
        controller=Controller(c["size_m"],c["launch_m"],c["goals_m"])
        gate=StartGate(c["medium"])
        wdt=WDT(timeout=2000)
        last=time.ticks_ms()
        elapsed=0.
        prev_state=None
        while True:
            raw=s.read()
            now=time.ticks_ms()
            dt=time.ticks_diff(now,last)
            elapsed+=dt*.001
            last=now
            mode=mode_of(raw['mode_adc'],c["mode_adc"])
            if not gate.active and not gate.locked and mode in slots and c["medium"]!=mode:
                c=slots[mode]
                gate.medium=mode
                controller=Controller(c["size_m"],c["launch_m"],c["goals_m"])
            leak=leak_alarm(raw['leak_adc'],c['leak_adc'])
            bumper=any(raw['bump'])
            ready=gate.update(elapsed,mode,leak or bumper or dt>280 or dt<0)
            yaw,mag_ok=heading(raw['mag'],c)
            sh=raw['shunt_raw']
            # Brush supply current must be positive for the wiring shown. A negative
            # reading above zero drift indicates a reversed sensor or wiring fault.
            amps=max(0.,sh*1.e-5/c['shunt_ohm']) if sh is not None and sh>=-5 else float("nan")
            state=dict(ts=elapsed-raw['age_ms']*.001,ranges=raw['ranges'],yaw=yaw,compass_valid=mag_ok,
                       brush_a=amps,brush_pulse_age=raw['pulse_age'],jam_limit_a=c['jam_limit_a'],
                       drive_ready=ready,mode=mode,leak=leak,bumper=bumper,estop=False,charging=False)
            # Main power switch physically cuts propulsion; pack charges only outside
            # the vehicle. These two flags have no electronic feedback in this wiring.
            v,w,b,label=controller.tick(elapsed,state)
            if gate.locked:label="RESET_REQUIRED"
            # Bound compute+I/O latency and recheck physical inputs immediately before output.
            age=time.ticks_diff(time.ticks_ms(),now)
            fresh=(0<=age<=80 and age+raw['age_ms']<=220)
            interlocked=(mode!=mode_of(s.mode.read(),c['mode_adc']) or
                         leak_alarm(s.leak.read(),c['leak_adc']) or any(p.value() for p in s.bump))
            if interlocked or age>200:
                gate.locked=True
                label="RESET_REQUIRED"
            if ready and fresh and not gate.locked and isfinite(v) and isfinite(w):
                out.apply(v,w,b,c)
            else:
                out.stop()
            if label!=prev_state:
                print(round(elapsed,2),mode,label)
                prev_state=label
            wdt.feed()
            time.sleep_ms(50)
    except Exception as exc:
        out.stop()
        print("STOP / inspect and reset",repr(exc))
    finally:
        out.stop()


def preflight(path):
    """Check the proposed configuration while all power commands stay zero."""
    out=Outputs()
    out.stop()
    try:
        with open(path) as f:c=validate(json.load(f))
        s=Sensors()
        good=0
        for _ in range(10):
            time.sleep_ms(65)
            r=s.read()
            if mode_of(r["mode_adc"],c["mode_adc"])!="centre" or leak_alarm(r["leak_adc"],c["leak_adc"]) or any(r["bump"]):
                raise ValueError("centre selector / leak / NC bumper")
            if heading(r["mag"],c)[1] and r["age_ms"]<=220 and all(x is not None for x in r["ranges"]) and r["shunt_raw"] is not None:
                good+=1
        if good<5:raise ValueError("place three targets in range; verify magnetic field/current")
        from sweep_policy import plan
        import gc
        previous=c["launch_m"]
        for goal in c["goals_m"]:
            gc.collect()
            start=time.ticks_ms()
            path=plan(previous,goal,c["size_m"],())
            ms=time.ticks_diff(time.ticks_ms(),start)
            if not path or ms>65 or gc.mem_free()<12000:
                raise ValueError("empty route / planner exceeds bench latency or heap")
            previous=goal
        print("route and heap checked on this board")
        print("preflight OK; outputs remain zero")
    finally:
        out.stop()

def prepare_arm():
    # Keep previously verified opposite medium available for an atomic merge.
    # If arm fails, site.json stays locked until a complete preflight succeeds.
    out=Outputs()
    out.stop()
    old=site()
    if old is None:
        try:
            with open("site.previous") as f:old=profiles(json.load(f))
        except (OSError,ValueError,TypeError,KeyError,IndexError):old={}
    with open("site.previous","w") as f:json.dump({"slots":old},f)
    with open("site.json","w") as f:f.write("{}")

def store_profile(path):
    import os
    preflight(path)
    with open(path) as f:c=validate(json.load(f))
    with open("site.previous") as f:old=json.load(f).get("slots",{})
    old[c["medium"]]=c
    doc={"slots":old}
    profiles(doc)
    with open("site.next","w") as f:json.dump(doc,f)
    os.remove("site.json")
    os.rename("site.next","site.json")
    try:os.remove("site.previous")
    except OSError:pass
    print("Verified medium slots",list(old))

def bench_pulse(path,channel,power,duration_ms):
    """USB-only single-channel guarded pulse while measuring polarity and loaded speed."""
    from field import pair, between
    if channel not in ("left","right","brush") or not between(abs(power),.03,.65) or not 50<=duration_ms<=700:
        raise ValueError("pulse outside bench envelope")
    with open(path) as f:c=json.load(f)
    if c['medium'] not in ("land","water") or (channel=="brush" and (power<=0 or c["medium"]!="land")):
        raise ValueError("channel or medium")
    if not c.get("record"):raise ValueError("enter your bench record ID")
    # Until measured torque, water-mode tank tests use a physical stand and
    # guarded submerged propellers. The controller has no immersion sensor.
    for bounds in c["mode_adc"]:
        if not pair(bounds,0,4095):raise ValueError("measure all selector windows")
    a,b,d=c["leak_adc"]
    if not 0<=a<b<d<=4095 or min(b-a,d-b)<120:raise ValueError("measure wet/dry/open")
    if not between(c["shunt_ohm"],.095,.105) or not between(c["jam_limit_a"],.01,3.0):
        raise ValueError("brush current trip required")
    out=Outputs()
    out.stop()
    try:
        s=Sensors()
        def check():
            r=s.read()
            if mode_of(r["mode_adc"],c["mode_adc"])!=c["medium"] or any(r["bump"]) or leak_alarm(r["leak_adc"],c["leak_adc"]):
                raise ValueError("selector, bumper or leak")
            sh=r["shunt_raw"]
            if sh is None or sh < -5 or sh*1.e-5/c["shunt_ohm"]>c["jam_limit_a"]:
                raise ValueError("brush shunt")
            return r
        for _ in range(3):
            time.sleep_ms(45)
            check()
        wdt=WDT(timeout=2000)
        if channel=="brush":
            out.brush.duty_u16(int(power*65535))
        else:
            i=0 if channel=="left" else 1
            a,b=out.direction[i]
            a.value(int(power>0)); b.value(int(power<0))
            out.pwm[i].duty_u16(int(abs(power)*65535))
            out.enable.on()
        began=time.ticks_ms()
        maximum=0.
        while time.ticks_diff(time.ticks_ms(),began)<duration_ms:
            r=check()
            maximum=max(maximum,r["shunt_raw"]*1.e-5/c["shunt_ohm"])
            wdt.feed()
            time.sleep_ms(5)
        out.stop()
        print("pulse complete; brush branch peak sample A",maximum)
    finally:
        out.stop()

if __name__=="__main__":
    run()
