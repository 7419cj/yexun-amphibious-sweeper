"""Timed roller/throat state machine. Clock argument is monotonically accumulated ms."""
class Gap:
    def __init__(self,trip_a,min_rpm):
        self.trip=trip_a;self.minrpm=min_rpm;self.state='IDLE';self.since=0;self.bad=None;self.tries=0;self.good=None
    def go(self,state,t):
        self.state=state;self.since=t;self.bad=None;self.good=None
    def step(self,t,enable,current,rpm,mm,top,bottom,healthy=True):
        def out(roller=0,axis=0):return (self.state,roller,axis)
        if self.state=='FAULT':return out()
        if not enable:self.go('IDLE',t);return out()
        if not healthy or not 13<=mm<=47 or current<0 or rpm<0 or (top and bottom):
            self.go('FAULT',t);return out()
        if self.state=='IDLE':self.go('SET',t)
        if self.state in ('WAIT_OPEN','WAIT_CLOSE'):
            if rpm<=5:
                if self.good is None:self.good=t
                if t-self.good>=150:self.go('OPEN' if self.state=='WAIT_OPEN' else 'CLOSE',t)
            else:self.good=None
            if t-self.since>2000:self.go('FAULT',t)
            return out()
        if self.state in ('SET','OPEN','CLOSE'):
            target=42 if self.state=='OPEN' else 18
            if abs(mm-target)<=1:
                self.go('VERIFY' if self.state=='OPEN' else 'RUN',t);return out()
            direction=1 if target>mm else -1
            if (direction>0 and top) or (direction<0 and bottom) or t-self.since>4000:
                self.go('FAULT',t);return out()
            if rpm>5:return out()
            return out(0,direction)
        if abs(mm-(42 if self.state=='VERIFY' else 18))>3:
            self.go('FAULT',t);return out()
        slow=rpm<self.minrpm
        stalled=current>=self.trip and slow
        if t-self.since>650 and stalled:
            if self.bad is None:self.bad=t
            if t-self.bad>=350:
                if self.tries:self.go('FAULT',t)
                else:self.tries+=1;self.go('WAIT_OPEN',t)
                return out()
        else:self.bad=None
        if self.state=='VERIFY' and not slow and current<self.trip:
            if self.good is None:self.good=t
            if t-self.good>=900:self.go('WAIT_CLOSE',t);return out()
        else:self.good=None
        if (self.state=='VERIFY' and t-self.since>2600) or (self.state=='RUN' and slow and t-self.since>1800 and self.bad is None):
            self.go('FAULT',t);return out()
        return out(18 if self.state=='VERIFY' else 32,0)
