"""Independent two-side, one-shot air controller. Inputs True mean confirmed."""
class Inflate:
    def __init__(self):
        self.phase='dry'
        self.wet_ms=0
        self.fill_ms=0
        self.done=[False,False]

    def tick(self,dt_ms,enabled,wet,pressure,deployed):
        if self.phase=='fault':
            return False,False,False
        if not enabled:
            if self.phase in ('filling','afloat'): self.phase='fault'
            self.wet_ms=0
            return False,False,False
        if not 0<dt_ms<=150 or len(pressure)!=2 or len(deployed)!=2:
            self.phase='fault'
            return False,False,False
        if self.phase=='dry':
            self.wet_ms=self.wet_ms+dt_ms if wet else 0
            if self.wet_ms>=1500:self.phase='filling'
        if self.phase=='filling':
            self.fill_ms+=dt_ms
            for i in range(2):
                if pressure[i] and deployed[i]:self.done[i]=True
            if not wet or self.fill_ms>=45000 or any(
                self.done[i] and not (pressure[i] and deployed[i]) for i in range(2)):
                self.phase='fault'
            elif all(self.done):self.phase='afloat'
        if self.phase=='afloat' and not (wet and all(pressure) and all(deployed)):
            self.phase='fault'
        return (self.phase=='filling' and not pressure[0] and not self.done[0],
                self.phase=='filling' and not pressure[1] and not self.done[1],
                self.phase=='afloat')
