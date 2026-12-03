"""ESP32-S3 DevKitC-1, MicroPython. Copy as main.py together with logic.py."""
import sys,select,time
from machine import Pin,PWM,I2C
from logic import Boat
from calibration import ANGLE_ZERO,ANGLE_2P4,SHUNT_OHM,AIR_READY_REQUIRED,RUN_OK_PIN
def pwm(pin):return PWM(Pin(pin),freq=12000,duty_u16=0)
state=Boat()
standby=Pin(16,Pin.OUT,value=0)
wheels=[(Pin(a,Pin.OUT,value=0),Pin(b,Pin.OUT,value=0),pwm(c))
        for a,b,c in ((4,5,12),(6,7,13),(8,9,14),(10,11,15))]
aux=[pwm(n) for n in (17,18,21)]
okpin,leakdry,water=[Pin(n,Pin.IN,Pin.PULL_DOWN) for n in (RUN_OK_PIN,39,40)]
air_ready=Pin(41,Pin.IN,Pin.PULL_DOWN) if AIR_READY_REQUIRED else None
bus=I2C(0,sda=Pin(1),scl=Pin(2),freq=100000)
poll=select.poll()
poll.register(sys.stdin,select.POLLIN)
def outputs():
    if not state.armed:standby.off()
    for (a,b,p),v in zip(wheels,state.wheels):
        if (a.value(),b.value())!=(int(v>0),int(v<0)):p.duty_u16(0)
        a.value(v>0);b.value(v<0);p.duty_u16(abs(v)*65535//100)
    for p,v in zip(aux,(state.brush,)+state.pumps):p.duty_u16(v*65535//100)
    standby.value(state.armed and not water.value())
def gap_pulse(us):
    # PCA9685 ch0, 50 Hz nominal oscillator. Calibration is individual.
    ticks=round(us*4096/20000)
    bus.writeto_mem(0x40,6,bytes((0,0,ticks&255,ticks>>8)))
def setup_gap():
    bus.writeto_mem(0x40,0,b'\x10')
    bus.writeto_mem(0x40,0xfe,bytes((121,)))
    bus.writeto_mem(0x40,0,b'\x20')
    time.sleep_ms(2)
    bus.writeto_mem(0x40,6,b'\0\0\0\x10')
gap_present=0x40 in bus.scan()
if gap_present:setup_gap()
last=time.ticks_ms()
mode=water.value()
line=''
try:
    while True:
        now=time.ticks_ms()
        safe=bool(okpin.value() and leakdry.value() and
                  (not water.value() or air_ready is None or air_ready.value()))
        if not safe or mode!=water.value() or time.ticks_diff(now,last)>500:state.stop()
        mode=water.value()
        outputs()
        if not state.armed and gap_present:bus.writeto_mem(0x40,6,b'\0\0\0\x10')
        if poll.poll(0):
            ch=sys.stdin.read(1)
            if ch in ('\n','\r') and line:
                if line=='ANGLE':
                    try:
                        if not bus.readfrom_mem(0x36,0x0b,1)[0]&0x20:print('MAGNET?')
                        else:
                            raw=int.from_bytes(bus.readfrom_mem(0x36,0x0c,2),'big')&4095
                            print('ANGLE_RAW',raw)
                            if ANGLE_ZERO is not None and ANGLE_2P4 is not None:
                                arc=(ANGLE_2P4-ANGLE_ZERO+2048)%4096-2048
                                if arc:print('GAP_MM_EST',2.4*((raw-ANGLE_ZERO+2048)%4096-2048)/arc)
                    except OSError:print('AS5600?')
                elif line=='POWER':
                    try:
                        # INA219 at 0x41; 0x40 is reserved for the PCA9685.
                        volts=(int.from_bytes(bus.readfrom_mem(0x41,2,2),'big')>>3)*.004
                        raw=int.from_bytes(bus.readfrom_mem(0x41,1,2),'big')
                        shunt=(raw-65536 if raw&32768 else raw)*.00001
                        print('BUS_V',volts,'SHUNT_V',shunt)
                        if SHUNT_OHM and SHUNT_OHM>0:print('AMP',shunt/SHUNT_OHM)
                    except OSError:print('INA219?')
                elif line.startswith('G ') and state.armed and safe and not mode and gap_present:
                    state.wheels=(0,0,0,0);state.brush=0;outputs()
                    try:
                        us=int(line[2:])
                        if not 1100<=us<=1900:raise ValueError()
                        gap_pulse(us);last=now
                    except ValueError:state.stop()
                elif state.command(line,safe,mode):last=now
                line=''
            elif ch and ch not in ('\n','\r'):
                line+=ch
                if len(line)>48:state.stop();line=''
        time.sleep_ms(1)
finally:
    state.stop();outputs()
    if gap_present:bus.writeto_mem(0x40,6,b'\0\0\0\x10')
