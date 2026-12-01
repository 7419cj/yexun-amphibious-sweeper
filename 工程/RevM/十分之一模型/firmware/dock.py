"""Second ESP32-S3, MicroPython. Separate shore power and hard actuator cutoff."""
from machine import Pin,PWM
import time
from logic import Dock
inputs=[Pin(n,Pin.IN,Pin.PULL_DOWN) for n in (4,5,6,7,8,9)]
a,b,en=[Pin(n,Pin.OUT,value=0) for n in (10,11,12)]
servo=PWM(Pin(13),freq=50,duty_u16=0)
logic=Dock()
# First run unloaded; set endpoint pulses after measuring actual shaft angles.
HOME_US,TIP_US=1000,2000
try:
    while True:
        motor,angle=logic.step(*(p.value() for p in inputs))
        en.off();a.value(motor>0);b.value(motor<0);en.value(bool(motor))
        servo.duty_u16(0 if angle is None else round((TIP_US if angle else HOME_US)*65535/20000))
        time.sleep_ms(20)
finally:
    en.off();a.off();b.off();servo.duty_u16(0)
