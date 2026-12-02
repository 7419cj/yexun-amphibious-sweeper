"""USB installer for the classic 4MB ESP32-WROOM CP2102 board."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
import venv

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
CACHE=Path.home()/".yexun-esp32"/"v125"
URL="https://micropython.org/resources/firmware/ESP32_GENERIC-20250415-v1.25.0.bin"
FIRMWARE_SHA="1eb1a88473e32aa6a4d45dc1b5b6ad40bc1f06128e7aa8548e438cfa4633da1b"
VENDOR_SHA="928ccbe81b32eea16f424a32c8e89449beb36a51d3d2a94605f1528dc6523282"
FILES=[(HERE/"boot.py","boot.py"),(HERE/"field.py","field.py"),(HERE/"vendor"/"vl53l0x.py","vl53l0x.py"),
       (HERE/"board_io.py","board_io.py"),(HERE.parent/"sweep_policy.py","sweep_policy.py"),(HERE/"main.py","main.py")]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def ensure_tools():
    exe=CACHE/"venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    if not exe.is_file():venv.create(str(CACHE/"venv"),with_pip=True)
    cmd=[str(exe),"-c","from importlib.metadata import version; assert version('mpremote')=='1.25.0' and version('esptool')=='4.8.1'"]
    if subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
        subprocess.run([str(exe),"-m","pip","install","mpremote==1.25.0","esptool==4.8.1"],check=True)
    return str(exe)

def checked_image(source):
    if source is None:
        source=CACHE/URL.rsplit("/",1)[-1]
        if not source.exists() or digest(source)!=FIRMWARE_SHA:
            CACHE.mkdir(parents=True,exist_ok=True)
            with urllib.request.urlopen(URL,timeout=40) as response:
                contents=response.read(3000000)
            if hashlib.sha256(contents).hexdigest()!=FIRMWARE_SHA:
                raise ValueError("official firmware digest differs")
            with tempfile.NamedTemporaryFile(dir=CACHE,delete=False) as out:out.write(contents)
            Path(out.name).replace(source)
    if digest(source)!=FIRMWARE_SHA:raise ValueError("firmware SHA-256 mismatch")
    return source

def validate_payload():
    if digest(HERE/"vendor/vl53l0x.py")!=VENDOR_SHA:raise ValueError("vendored VL53L0X differs")
    for source,_ in FILES:compile(source.read_bytes(),str(source),"exec")
    print("6 files checked; board classic ESP32, v1.25.0, boot starts with outputs LOW.")

def choose_port(exe,explicit):
    if explicit:return explicit
    cmd="import json;from serial.tools.list_ports import comports;print(json.dumps([p.device for p in comports() if (p.vid,p.pid)==(0x10c4,0xea60)]))"
    ports=json.loads(subprocess.check_output([exe,"-c",cmd],text=True))
    if len(ports)!=1:
        raise ValueError("CP2102 ports %s. Connect one board with a USB data cable, or pass --port COM4 / --port /dev/ttyUSB0."%ports)
    return ports[0]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("install","update","selftest","arm","disarm","check","jog"),nargs="?",default="install")
    p.add_argument("--port")
    p.add_argument("--firmware",type=Path)
    p.add_argument("--config",type=Path)
    p.add_argument("--samples",type=int,default=12)
    p.add_argument("--channel",choices=("left","right","brush"))
    p.add_argument("--power",type=float)
    p.add_argument("--duration-ms",type=int,default=300)
    opt=p.parse_args()
    if opt.action=="jog" and (not opt.config or not opt.channel or opt.power is None):
        raise ValueError("jog requires --config, --channel, --power")
    validate_payload()
    if opt.action=="check":
        if opt.config:
            from field import validate
            validate(json.loads(opt.config.read_text(encoding="utf-8")))
            print("Calibration format and policy envelope OK; bench preflight still required.")
        if opt.firmware:print("firmware SHA-256 OK",checked_image(opt.firmware))
        return
    if opt.action=="arm":
        from field import validate
        if not opt.config:raise ValueError("arm requires --config YOUR_LOCAL_JSON")
        validate(json.loads(opt.config.read_text(encoding="utf-8")))
    exe=ensure_tools()
    port=choose_port(exe,opt.port)
    def remote(*a):
        subprocess.run([exe,"-m","mpremote","connect",port,*map(str,a)],check=True)
    def off():
        remote("exec","from machine import Pin; import os; Pin(16,Pin.OUT,value=0); Pin(27,Pin.OUT,value=0); f=open('site.json','w'); f.write('{}'); f.close(); 'site.previous' in os.listdir() and os.remove('site.previous')")
    if opt.action=="install":
        img=checked_image(opt.firmware)
        subprocess.run([exe,"-m","esptool","--chip","esp32","--port",port,"--baud","460800",
                        "write_flash","-z","0x1000",str(img)],check=True)
        time.sleep(2)
    remote("exec","import sys,os; assert sys.implementation.name=='micropython' and sys.implementation.version[:3]==(1,25,0) and os.uname().sysname=='esp32' and 'ESP32 module' in os.uname().machine, os.uname()")
    if opt.action=="disarm":
        off()
        print("Bench lock saved.")
    if opt.action in ("install","update"):
        off()
        pairs={}
        for source,target in FILES:
            remote("fs","cp",source,":"+target)
            pairs[target]=digest(source)
        verify="""import hashlib,binascii
for path,expected in EXPECTED.items():
    h=hashlib.sha256()
    with open(path,'rb') as f:
        while True:
            b=f.read(2048)
            if not b:break
            h.update(b)
    assert binascii.hexlify(h.digest()).decode()==expected,path
print('Device file hashes OK; BENCH_LOCK')
"""
        remote("exec",verify.replace("EXPECTED",repr(pairs)))
        remote("exec","import main; main.selftest(4)")
    elif opt.action=="selftest":
        if not 1<=opt.samples<=1200:raise ValueError("samples must be 1..1200")
        remote("exec","import main; main.selftest(%d)"%opt.samples)
    elif opt.action=="jog":
        remote("exec","import main; main.prepare_arm()")
        remote("fs","cp",opt.config,":bench.pending")
        remote("exec","import main; main.bench_pulse('bench.pending',%r,%r,%r)"%(opt.channel,opt.power,opt.duration_ms))
    elif opt.action=="arm":
        remote("exec","import main; main.prepare_arm()")
        remote("fs","cp",opt.config,":site.pending")
        remote("exec","import main; main.store_profile('site.pending')")
        print("Saved. Power off, disconnect USB and return to marked launch with selector centred.")
    print("Done. Any restart begins with bridge and brush disabled.")

if __name__=="__main__":
    try:main()
    except (ValueError,TypeError,KeyError,IndexError,OSError,subprocess.CalledProcessError) as e:
        print("STOP:",e,file=sys.stderr)
        sys.exit(1)
