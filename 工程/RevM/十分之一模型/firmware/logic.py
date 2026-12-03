"""Controller logic shared between MicroPython and host validation."""
def drive(f, l, yaw):
    vals=(f-l-yaw,f+l+yaw,f+l-yaw,f-l+yaw)
    scale=max(100,max(abs(v) for v in vals))
    return tuple(round(v*100/scale) for v in vals)

class Boat:
    def __init__(self):
        self.stop()
    def stop(self):
        self.armed=False
        self.wheels=(0,0,0,0)
        self.pumps=(0,0)
        self.brush=0
    def command(self,line,ok,water):
        fields=line.split()
        try:
            if not fields or not ok or fields==['STOP']:
                self.stop()
                return False
            if fields==['ARM']:
                self.stop()
                self.armed=True
                return True
            if not self.armed: return False
            cmd=fields[0]
            vals=[int(v) for v in fields[1:]]
            if cmd=='L' and not water and len(vals)==4 and all(abs(v)<=100 for v in vals) and vals[3]>=0:
                self.wheels=drive(*vals[:3])
                self.pumps=(0,0)
                self.brush=vals[3]
                return True
            if cmd=='W' and water and len(vals)==2 and all(0<=v<=100 for v in vals):
                self.wheels=(0,0,0,0)
                self.brush=0
                self.pumps=tuple(vals)
                return True
        except ValueError:
            pass
        self.stop()
        return False

class Dock:
    """Call step every 20 ms. Manual start edge, physical home confirmations."""
    def __init__(self):
        self.phase='idle'
        self.count=0
        self.previous=True
    def step(self,start,home,out,level,tipped,ok):
        edge=start and not self.previous
        self.previous=start
        if not ok or home and out or level and tipped:
            self.phase='fault'
        old=self.phase
        if self.phase=='idle' and edge:
            self.phase='extract' if home and level else 'fault'
        elif self.phase=='extract':
            if not level:self.phase='fault'
            elif out:self.phase='tip'
        elif self.phase=='tip':
            if not out:self.phase='fault'
            elif tipped:self.phase='dwell'
        elif self.phase=='dwell':
            if not out or not tipped:self.phase='fault'
            elif self.count>=50:self.phase='return_level'
        elif self.phase=='return_level':
            if not out:self.phase='fault'
            elif level:self.phase='insert'
        elif self.phase=='insert':
            if not level:self.phase='fault'
            elif home:self.phase='idle'
        self.count=0 if self.phase!=old else self.count+1
        if self.phase in ('extract','insert') and self.count>6000 or self.phase in ('tip','return_level') and self.count>250:
            self.phase='fault'
        motor={'extract':1,'insert':-1}.get(self.phase,0)
        tilt=None if self.phase=='fault' else (120 if self.phase in ('tip','dwell') else 0)
        return motor,tilt
