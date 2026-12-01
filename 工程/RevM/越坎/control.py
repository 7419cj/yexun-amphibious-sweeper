"""越坎台架联锁。每次调用输入当前反馈，速度单位 m/s，行程单位 mm。"""
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'RevL'))
from mecanum import wheel_speeds

@dataclass(frozen=True)
class Command:
    phase: str
    lift_target_mm: float | None
    wheels_rad_s: tuple
    sweep_enabled: bool

class Crossing:
    def __init__(self, clock=monotonic):
        self.clock = clock
        self.since = clock()
        self.phase = 'ready'

    def tick(self, feedback_mm, *, request=False, stopped=False, brush_stopped=False,
             path_clear=False, rear_clear=False, fault=False):
        previous = self.phase
        now = self.clock()
        values = tuple(feedback_mm)
        valid = len(values)==4 and all(isfinite(v) and -1 <= v <= 41 for v in values)
        timed_out = self.phase in ('raise', 'lower') and now - self.since > 8
        if fault or timed_out or not valid or max(values)-min(values)>2:
            self.phase = 'fault'
        up = valid and min(values)>=39
        down = valid and max(values)<=1
        if self.phase=='ready':
            if not down:
                self.phase='fault'
            elif request:
                self.phase='stop'
        elif self.phase=='stop' and stopped and brush_stopped:
            self.phase='raise'
        elif self.phase=='raise' and up and stopped and brush_stopped:
            self.phase='cross'
        elif self.phase=='cross':
            if not up or not brush_stopped:
                self.phase='fault'
            elif rear_clear:
                self.phase='brake'
        elif self.phase=='brake' and stopped and rear_clear:
            self.phase='lower'
        elif self.phase=='lower':
            if not stopped or not rear_clear:
                self.phase='fault'
            elif down:
                self.phase='release'
        elif self.phase=='release' and not request:
            self.phase='ready'
        if self.phase=='raise' and not (stopped and brush_stopped):
            self.phase='fault'
        if self.phase != previous:
            self.since = now
        speed=.05 if self.phase=='cross' and path_clear else 0.
        target={'raise':40,'cross':40,'brake':40,'lower':0}.get(self.phase)
        return Command(self.phase,target,wheel_speeds(speed,0,0),self.phase=='ready')
