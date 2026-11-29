"""Shared CPython/MicroPython serial framing and bench interlock."""
class Sonar:
    def __init__(self):self.buf=bytearray()
    def feed(self,data):
        self.buf.extend(data);last=None
        while len(self.buf)>=4:
            if self.buf[0]!=255:del self.buf[0];continue
            a,b,c,d=self.buf[:4]
            if (a+b+c)&255!=d:del self.buf[0];continue
            value=(b<<8)|c
            last=value if 30<=value<=4500 else -1
            del self.buf[:4]
        return last
def allow(command,query_seq,last_query_age,sonar_mm,sonar_age,held):
    parts=command.split()
    return bool(len(parts)==3 and parts[0]=='C' and parts[1]==query_seq and parts[2] in ('SWEEP','FOLLOW')
                and 0<=last_query_age<=200 and 0<=sonar_age<=400 and 1200<=sonar_mm<=4500 and held)
