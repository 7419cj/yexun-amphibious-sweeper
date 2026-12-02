"""Deployment settings, usable unchanged on MicroPython and the host validator."""
from math import isfinite

def between(x, lo, hi):
    return type(x) in (int, float) and isfinite(x) and lo <= x <= hi

def pair(values, low, high):
    return len(values) == 2 and all(between(v, low, high) for v in values)

def validate(c):
    if c.get("commissioned") is not True or c.get("medium") not in ("land", "water"):
        raise ValueError("commissioned / medium")
    mode = c["mode_adc"]
    if len(mode) != 3:
        raise ValueError("mode_adc: land / centre / water")
    previous = -1
    for window in mode:
        if not pair(window, 0, 4095) or window[1] <= window[0] or previous >= window[0]:
            raise ValueError("mode_adc windows")
        previous = window[1]
    wet, dry, unplugged = c["leak_adc"]
    if not all(between(i, 0, 4095) for i in (wet,dry,unplugged)) or min(dry-wet,unplugged-dry)<120:
        raise ValueError("leak_adc: highest wet/short, typical dry, lowest open")
    if not pair(c["compass_offset"], -32767,32767) or not pair(c["compass_scale"], .1,10):
        raise ValueError("compass_offset/scale")
    if not pair(c["field_norm"], 1,60000) or c["field_norm"][1] <= c["field_norm"][0]:
        raise ValueError("field_norm")
    if c["yaw_sign"] not in (-1,1) or not between(c["yaw_zero_deg"],-360,360):
        raise ValueError("yaw axes")
    if c["medium"]=="land" and (not between(c["jam_limit_a"],.01,3.0) or not between(c["brush_pwm"],.03,.85)):
        raise ValueError("brush thresholds")
    if not between(c["shunt_ohm"],.095,.105) or not between(c["track_m"],.025,.60):
        raise ValueError("shunt or track")
    if not between(c["pwm_cap"],.1,.85) or not pair(c["speed_at_cap_m_s"],.02,1.0):
        raise ValueError("speed_at_cap_m_s or pwm_cap")
    if not pair(c["pwm_start"],0,c["pwm_cap"]-.02) or any(s not in (-1,1) for s in c["polarity"]) or len(c["polarity"])!=2:
        raise ValueError("pwm_start / polarity")
    # The navigation source assumes radial front/left/right optics. Each medium
    # gets a measured rotation centre. Incompatible geometry remains bench-only.
    measured=c["beam_xy_m"]
    angles=c["beam_yaw_deg"]
    if len(measured)!=3 or len(angles)!=3:raise ValueError("measure all 3 optical centres and bearings")
    for xy,ideal,angle,nominal in zip(measured,((.055,0),(0,.045),(0,-.045)),angles,(0,90,-90)):
        if len(xy)!=2 or not all(between(xy[i],ideal[i]-.003,ideal[i]+.003) for i in (0,1)):
            raise ValueError("optical centre outside radial-policy tolerance; mode held")
        if not between(angle,nominal-.5,nominal+.5):
            raise ValueError("optical bearing outside policy tolerance; mode held")
    if not pair(c["size_m"],.70,3.0) or not c["goals_m"] or len(c["goals_m"])>24:
        raise ValueError("bounded rectangular test area")
    for p in [c["launch_m"]]+c["goals_m"]:
        if len(p)!=2 or not all(between(p[i],.29,c["size_m"][i]-.29) for i in (0,1)):
            raise ValueError("launch / goals: footprint clearance")
    if not isinstance(c.get("record"),str) or not c["record"].strip():
        raise ValueError("physical trial record")
    return c

def mode_of(raw, windows):
    for name, (lo,hi) in zip(("land","centre","water"),windows):
        if lo <= raw <= hi: return name
    return "invalid"

def leak_alarm(raw, readings):
    wet,dry,opened = readings
    return not ((wet+dry)/2 < raw < (dry+opened)/2)

class StartGate:
    """Each run needs a new centre dwell, even after watchdog reset."""
    def __init__(self, medium):
        self.medium=medium
        self.centre_since=None
        self.primed=False
        self.active=False
        self.locked=False

    def update(self,t,mode,fault):
        if fault or (self.active and mode!=self.medium):
            self.locked=True
        if self.locked:return False
        if mode=="centre":
            if self.centre_since is None:self.centre_since=t
            if t-self.centre_since>=1.0:self.primed=True
        elif mode==self.medium and self.primed:
            self.active=True
        else:
            self.primed=False
            self.centre_since=None
        return self.active

def wheels(v,w,c):
    targets=(v-w*c["track_m"]*.5,v+w*c["track_m"]*.5)
    fractions=[target/speed for target,speed in zip(targets,c["speed_at_cap_m_s"])]
    scale=max(1.,abs(fractions[0]),abs(fractions[1]))
    result=[]
    for f,start,sign in zip(fractions,c["pwm_start"],c["polarity"]):
        duty=(start+(c["pwm_cap"]-start)*abs(f)/scale) if abs(f)>1e-5 else 0
        result.append(duty*sign*(1 if f>=0 else -1))
    return result
