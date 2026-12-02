# Classic ESP32-WROOM. Hardware pull-downs on RUN, both STBY and brush gate.
from machine import Pin
for gpio in (16, 27, 32, 33, 18, 19, 25, 26):
    Pin(gpio, Pin.OUT, value=0)
