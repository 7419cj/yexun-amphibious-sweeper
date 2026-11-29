"""Raspberry Pi Pico MicroPython. Small 6 V fixture ONLY. Hold GP6 to GND to run."""
from machine import Pin,PWM,UART,WDT
from time import ticks_ms,ticks_diff,sleep_ms
from bench_core import Sonar,allow
enable=Pin(5,Pin.OUT,value=0);a1=Pin(2,Pin.OUT,value=0);a2=Pin(3,Pin.OUT,value=0)
motor=PWM(Pin(4));motor.freq(16000);motor.duty_u16(0)
button=Pin(6,Pin.IN,Pin.PULL_UP)
host=UART(0,115200,tx=Pin(0),rx=Pin(1));sensor=UART(1,9600,tx=Pin(8),rx=Pin(9))
parser=Sonar();buf=bytearray();seq='';qtime=ticks_ms();distance=-1;stamp=ticks_ms();last=ticks_ms();run=False
instrument=None;request='';percent=22;axis=0
try:
    import gap_config
except ImportError:
    gap_config=None
if gap_config is not None and gap_config.ENABLED:
    from gap_io import Instrument
    instrument=Instrument(gap_config)
def drive(on):
    if on:
        a1.value(percent>0);a2.value(0);motor.duty_u16(int(percent*65535/100));enable.value(1)
    else:enable.value(0);motor.duty_u16(0);a1.value(0);a2.value(0)
wdt=WDT(timeout=1000)
try:
    while True:
        now=ticks_ms()
        if sensor.any():
            d=parser.feed(sensor.read() or b'')
            if d is not None:distance=d;stamp=now
        if host.any():buf.extend(host.read() or b'')
        while 10 in buf:
            j=buf.index(10);raw=bytes(buf[:j]);del buf[:j+1]
            try:line=raw.decode().strip()
            except ValueError:line=''
            items=line.split()
            if len(items)==2 and items[0]=='Q' and items[1].isdigit() and len(items[1])<=7:
                seq=items[1];qtime=now
                extra=(' '+instrument.data) if instrument else ''
                host.write(('R %s %d%s\n'%(seq,distance if ticks_diff(now,stamp)<=400 else -1,extra)).encode())
            else:
                run=allow(line,seq,ticks_diff(now,qtime),distance,ticks_diff(now,stamp),not button.value());seq='';last=now;request=items[-1] if items else ''
        if len(buf)>80:buf=bytearray();run=False;seq=''
        if button.value() or ticks_diff(now,last)>350 or ticks_diff(now,stamp)>400 or distance<1200:run=False
        if instrument:
            percent,axis=instrument.step(now,run and request=='SWEEP')
            drive(run and (percent>0 or axis!=0))
        else:drive(run)
        wdt.feed();sleep_ms(5)
finally:drive(False)
