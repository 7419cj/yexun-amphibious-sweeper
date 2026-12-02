"""Classic ESP32 pin and register layer. Values here precede field calibration."""
import time
from math import atan2, pi, sqrt
from machine import ADC, I2C, Pin, PWM
from vl53l0x import VL53L0X
from field import wheels

HSHUT=(4,13,14)
TOF=(0x30,0x31,0x32)
QMC=0x0d
INA=0x40

def i16(lo,hi):
    n=lo+(hi<<8)
    return n-65536 if n&0x8000 else n

def adc(gpio):
    a=ADC(Pin(gpio))
    a.atten(ADC.ATTN_11DB)
    a.width(ADC.WIDTH_12BIT)
    return a

class Outputs:
    def __init__(self):
        self.enable=Pin(16,Pin.OUT,value=0)
        self.brush=PWM(Pin(27,Pin.OUT,value=0),freq=1000,duty_u16=0)
        self.pwm=[PWM(Pin(p,Pin.OUT,value=0),freq=1000,duty_u16=0) for p in (32,33)]
        self.direction=[(Pin(p,Pin.OUT,value=0),Pin(q,Pin.OUT,value=0)) for p,q in ((18,19),(25,26))]
        self.previous=(0,0)

    def stop(self):
        self.enable.off()
        self.brush.duty_u16(0)
        for pwm in self.pwm:pwm.duty_u16(0)
        self.previous=(0,0)

    def apply(self,v,w,brush,c):
        if not (v or w):
            self.stop()
            return
        commands=wheels(v,w,c)
        # Coast through polarity changes before writing the opposite bridge state.
        if any(a*b < 0 for a,b in zip(commands,self.previous)):
            self.stop()
            time.sleep_ms(4)
        for power,pwm,(a,b) in zip(commands,self.pwm,self.direction):
            a.value(int(power>0))
            b.value(int(power<0))
            pwm.duty_u16(int(min(1.,abs(power))*65535))
        self.enable.on()
        self.brush.duty_u16(int(c["brush_pwm"]*65535) if brush and c["medium"]=="land" else 0)
        self.previous=commands

class Sensors:
    def __init__(self):
        self.mode=adc(34)
        self.leak=adc(39)
        self.bump=[Pin(n,Pin.IN) for n in (35,36)]
        self.hall=Pin(17,Pin.IN)
        self.pulses=0
        self.last_pulse=None
        self.hall.irq(trigger=Pin.IRQ_FALLING,handler=self._pulse)
        self.bus=I2C(0,sda=Pin(21),scl=Pin(22),freq=100000,timeout=20000)
        self.tof=[]
        self.hush=[Pin(p,Pin.OPEN_DRAIN,value=0) for p in HSHUT]
        time.sleep_ms(5)
        if 0x29 in self.bus.scan():raise ValueError("XSHUT wiring: 0x29 alive with all held low")
        for pin,addr in zip(self.hush,TOF):
            pin.value(1) # Release to local sensor pull-up, never drive 3.3V into XSHUT.
            time.sleep_ms(10)
            dev=VL53L0X(self.bus,io_timeout_ms=100)
            dev.set_address(addr)
            self.tof.append(dev)
        found=self.bus.scan()
        if 0x29 in found or any(a not in found for a in TOF+(QMC,INA)):
            raise ValueError("I2C incomplete: "+str(found))
        if self.bus.readfrom_mem(QMC,0x0d,1)[0]!=0xff:
            raise ValueError("QMC5883L ID (HMC/QMC variants incompatible)")
        self.bus.writeto_mem(QMC,0x0b,b'\x01')
        self.bus.writeto_mem(QMC,0x09,b'\x19') # OSR512, range 8G, ODR 100Hz, continuous.
        self.bus.writeto_mem(INA,0,b'\x39\x9f') # 32V/320mV 12bit shunt+bus continuous.
        if self.bus.readfrom_mem(INA,0,2)!=b'\x39\x9f':raise ValueError("INA219 config/readback")
        for dev in self.tof:
            dev.start_continuous(50)
            time.sleep_ms(8)
        self.seen=[None]*3
        self.acq=[None]*3
        self.ranges=[None]*3

    def _pulse(self,pin):
        now=time.ticks_ms()
        if self.last_pulse is None or time.ticks_diff(now,self.last_pulse)>4:
            self.last_pulse=now
            self.pulses=(self.pulses+1)&0x3fffffff

    def read(self):
        # A cached status marked ready may predate a stalled loop. Its earliest
        # returned acquisition uses the prior acknowledgement minus one 50ms frame.
        for i,a in enumerate(TOF):
            if self.bus.readfrom_mem(a,0x13,1)[0]&7:
                data=self.bus.readfrom_mem(a,0x14,12)
                status=(data[0]>>3)&15
                mm=(data[10]<<8)|data[11]
                self.ranges[i]=mm/1000. if status==11 and 35<=mm<=1450 else None
                self.bus.writeto_mem(a,0x0b,b'\x01')
                self.acq[i]=self.seen[i]
                self.seen[i]=time.ticks_ms()
        q=self.bus.readfrom_mem(QMC,6,1)[0]
        mag=None
        if q&1:
            b=self.bus.readfrom_mem(QMC,0,6)
            if not q&2:mag=(i16(b[0],b[1]),i16(b[2],b[3]),i16(b[4],b[5]))
        b=self.bus.readfrom_mem(INA,1,2)
        shunt=i16(b[1],b[0])
        u=self.bus.readfrom_mem(INA,2,2)
        bus=(u[0]<<8)|u[1]
        if bus&1 or not bus&2 or abs(shunt)>=31999:shunt=None
        now=time.ticks_ms()
        age=max([time.ticks_diff(now,a)+50 if a is not None else 1000000 for a in self.acq])
        pulse_age=time.ticks_diff(now,self.last_pulse)/1000. if self.last_pulse is not None else 99999.
        return dict(mode_adc=self.mode.read(),leak_adc=self.leak.read(),bump=[p.value() for p in self.bump],
                    mag=mag,shunt_raw=shunt,brush_bus_v=(bus>>3)*.004,pulse_age=pulse_age,pulses=self.pulses,
                    ranges=self.ranges[:],age_ms=age)

def heading(mag,c):
    if mag is None:return 0.,False
    x=(mag[0]-c["compass_offset"][0])*c["compass_scale"][0]
    y=(mag[1]-c["compass_offset"][1])*c["compass_scale"][1]
    norm=sqrt(x*x+y*y)
    return c["yaw_sign"]*atan2(y,x)+c["yaw_zero_deg"]*pi/180.,c["field_norm"][0]<=norm<=c["field_norm"][1]
