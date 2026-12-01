"""RP2040 / MicroPython. Copy as main.py with inflate.py to the air controller."""
from machine import Pin,WDT
import time
from inflate import Inflate
pins=[Pin(n,Pin.IN,Pin.PULL_DOWN) for n in (2,3,4,5,6,7,8)]
left,right,ready=[Pin(n,Pin.OUT,value=0) for n in (10,11,12)]
wdt=WDT(timeout=1000)
ctl=Inflate()
# Power-up while afloat or already enabled requires a dry, disabled observation first.
seen_dry_off=False
last=time.ticks_ms()
try:
    while True:
        time.sleep_ms(20)
        now=time.ticks_ms()
        enable,wet_l,wet_r,p_l,p_r,d_l,d_r=[bool(p.value()) for p in pins]
        if not enable and not wet_l and not wet_r:seen_dry_off=True
        a,b,ok=ctl.tick(time.ticks_diff(now,last),seen_dry_off and enable,
                        wet_l and wet_r,(p_l,p_r),(d_l,d_r))
        last=now
        left.value(a);right.value(b);ready.value(ok)
        wdt.feed()
finally:
    left.off();right.off();ready.off()
