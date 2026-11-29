from machine import Pin,ADC,PWM,I2C
from time import ticks_ms,ticks_diff
from gap_core import Gap
class Instrument:
    def __init__(self,c):
        if not all(isinstance(v,(int,float)) for v in (c.ADC_AT_18,c.ADC_AT_42,c.TRIP_A,c.MIN_RPM)) or abs(c.ADC_AT_18-c.ADC_AT_42)<1500 or c.TRIP_A<=0 or c.MIN_RPM<=0:raise ValueError('calibrate gap_config')
        self.c=c;self.g=Gap(c.TRIP_A,c.MIN_RPM)
        self.a=Pin(11,Pin.OUT,value=0);self.b=Pin(12,Pin.OUT,value=0)
        self.p=PWM(Pin(13));self.p.freq(16000);self.p.duty_u16(0)
        self.upper=Pin(14,Pin.IN,Pin.PULL_UP);self.lower=Pin(15,Pin.IN,Pin.PULL_UP)
        self.pot=ADC(26);self.bus=I2C(0,sda=Pin(16),scl=Pin(17),freq=400000)
        self.bus.writeto_mem(0x40,0,b'\x39\x9f')
        self.encoder=Pin(10,Pin.IN,Pin.PULL_UP);self.count=0
        self.encoder.irq(handler=self.pulse,trigger=Pin.IRQ_FALLING)
        self.origin=ticks_ms();self.prev=self.origin;self.sample=self.origin;self.elapsed=0;self.old=0;self.rpm=0;self.data='IDLE,0,0,0';self.last=(0,0)
    def pulse(self,_):self.count=(self.count+1)%1000000
    def step(self,now,on):
        dt=ticks_diff(now,self.prev)
        if dt<20 and on:return self.last
        self.prev=now;self.elapsed+=max(0,dt)
        period=ticks_diff(now,self.sample)
        if period>=400:
            n=self.count;self.rpm=((n-self.old)%1000000)*60000/(period*6);self.old=n;self.sample=now
        read=int.from_bytes(self.bus.readfrom_mem(0x40,1,2),'big')
        if read&0x8000:read-=65536
        amps=abs(read)*.00001/.1  # 10 µV/count and a 0.1 ohm shunt.
        c=self.c;adc=self.pot.read_u16();mm=18+24*(adc-c.ADC_AT_18)/(c.ADC_AT_42-c.ADC_AT_18)
        state,speed,axis=self.g.step(self.elapsed,on,amps,self.rpm,mm,self.upper.value(),self.lower.value(),350<adc<65185)
        self.a.value(axis>0);self.b.value(axis<0);self.p.duty_u16(44000 if axis else 0)
        self.data='%s,%.1f,%.3f,%.1f'%(state,mm,amps,self.rpm)
        self.last=(speed,axis);return self.last
