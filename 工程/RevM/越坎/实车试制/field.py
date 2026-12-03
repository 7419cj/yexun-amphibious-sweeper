"""20 ms bench supervisor I/O contract. Non-safety control, all contacts energise-to-permit."""
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from control import Crossing

@dataclass(frozen=True)
class Sample:
    mm: tuple
    top: tuple
    bottom: tuple
    power_ok: bool
    dry_land: bool
    dock_clear: bool
    stopped: bool
    brush_stopped: bool
    path_clear: bool
    rear_clear: bool
    request: bool
    reset: bool
    fresh: bool = True

@dataclass(frozen=True)
class Output:
    extend: tuple=(False,)*4
    retract: tuple=(False,)*4
    creep: bool=False
    sweep_permit: bool=False
    phase: str='disabled'

class Supervisor:
    def __init__(self,clock):
        self.clock=clock
        self.sequence=Crossing(clock)
        self.armed=False
        self.reset_last=True
        self.request_last=True
        self.last=None
        self.runtime=[]

    def scan(self,s):
        now=self.clock()
        reset_edge=s.reset and not self.reset_last
        request_edge=s.request and not self.request_last
        self.reset_last,self.request_last=s.reset,s.request
        elapsed=0 if self.last is None else now-self.last
        self.last=now
        valid=(len(s.mm)==len(s.top)==len(s.bottom)==4 and all(isfinite(v) and -1<=v<=41 for v in s.mm))
        if valid:
            valid=all(not (high and low) and (not high or v>=38) and (not low or v<=2)
                      for v,high,low in zip(s.mm,s.top,s.bottom))
        healthy=(s.fresh and 0<=elapsed<=.1 and s.power_ok and s.dry_land and s.dock_clear
                 and valid and max(s.mm)-min(s.mm)<=2)
        if not healthy:
            self.armed=False
        if reset_edge and healthy and s.stopped and s.brush_stopped and not s.request and all(s.bottom):
            self.sequence=Crossing(self.clock)
            self.armed=True
        if not self.armed:
            return Output()
        command=self.sequence.tick(s.mm,request=request_edge,stopped=s.stopped,brush_stopped=s.brush_stopped,
                                   path_clear=s.path_clear,rear_clear=s.rear_clear)
        phase=command.phase
        inconsistent=((phase in ('cross','brake') and not all(s.top)) or
                      (phase in ('release','ready') and not all(s.bottom)) or
                      (phase in ('lower','raise') and not (s.stopped and s.brush_stopped)))
        if phase=='fault' or inconsistent:
            self.armed=False
            return Output(phase='fault')
        ext=tuple(phase=='raise' and not high and v<=min(s.mm)+.65 for v,high in zip(s.mm,s.top))
        ret=tuple(phase=='lower' and not low and v>=max(s.mm)-.65 for v,low in zip(s.mm,s.bottom))
        # Conservative common budget across four actuators, 20% in a sliding 20 min.
        while self.runtime and self.runtime[0][0]<=now-1200:
            self.runtime.pop(0)
        if any(ext+ret):
            self.runtime.append((now,max(.02,elapsed)))
            if sum(duration for _,duration in self.runtime)>239:
                self.armed=False
                return Output(phase='duty_fault')
        return Output(ext,ret,any(command.wheels_rad_s),command.sweep_enabled,phase)
