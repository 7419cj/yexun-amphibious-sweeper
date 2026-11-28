"""Ten optical range heads on two address-strapped TCA9548A multiplexers and FT232H.
Isolate the second mux before selecting the first: all sensors have address 0x29."""
import os,threading,time
SECTORS=('front','front_left','left','rear_left','rear','rear_right','right','front_right','up','down')
def gate(values,now,ground_m=.20):
    for name in SECTORS:
        value=values.get(name)
        if value is None:return 'HOLD_RING_'+name
        distance,ts=value
        if not (0<=now-ts<=1.8 and .04<=distance<=4):return 'HOLD_RING_'+name
        if name=='down':
            if not ground_m-.08<=distance<=ground_m+.10:return 'STOP_EDGE'
        elif distance<(.30 if name=='up' else 1.20 if name in ('front','front_right','front_left') else .65):return 'STOP_'+name.upper()
    return 'CLEAR'
class Ring:
    def __init__(self):
        os.environ.setdefault('BLINKA_FT232H','1')
        import board,adafruit_vl53l1x
        self.bus=board.I2C();self.values={};self.lock=threading.Lock();self.done=threading.Event()
        self.sensors=[]
        for idx in range(10):
            self.select(idx)
            sensor=adafruit_vl53l1x.VL53L1X(self.bus);sensor.distance_mode=2;sensor.timing_budget=50
            self.sensors.append(sensor)
        self.thread=threading.Thread(target=self.poll,daemon=True);self.thread.start()
    def select(self,i):
        b=self.bus
        while not b.try_lock():time.sleep(.001)
        try:
            b.writeto(0x70,b'\0');b.writeto(0x71,b'\0')
            b.writeto(0x70+i//8,bytes([1<<(i%8)]))
        finally:b.unlock()
    def poll(self):
        try:
            while not self.done.is_set():
                for idx,(name,sensor) in enumerate(zip(SECTORS,self.sensors)):
                    if self.done.is_set():break
                    self.select(idx);sensor.start_ranging()
                    try:
                        deadline=time.monotonic()+.135
                        while not sensor.data_ready and time.monotonic()<deadline:time.sleep(.002)
                        cm=sensor.distance if sensor.data_ready else None
                        sensor.clear_interrupt()
                        with self.lock:self.values[name]=(cm/100,time.monotonic()) if cm is not None else None
                    finally:sensor.stop_ranging()
        except Exception:
            with self.lock:self.values.clear()
    def snapshot(self):
        with self.lock:return self.values.copy()
    def close(self):self.done.set();self.thread.join(2)
