"""Live OAK-D Pro PoE to local USB-UART bench fixture. Boot and link-loss state is stop."""
import argparse,datetime,json,time
from pathlib import Path
import cv2 as cv
import numpy as np
from perception import Vision,decide,depth_hazard,overlay
def pipeline():
    import depthai as dai
    p=dai.Pipeline()
    color=p.create(dai.node.ColorCamera);color.setBoardSocket(dai.CameraBoardSocket.CAM_A)
    color.setResolution(dai.ColorCameraProperties.SensorResolution.THE_1080_P);color.setIspScale(1,3);color.setFps(12)
    stereo=p.create(dai.node.StereoDepth);stereo.setLeftRightCheck(True);stereo.setDepthAlign(dai.CameraBoardSocket.CAM_A)
    stereo.setOutputSize(640,360)
    for socket,link in [(dai.CameraBoardSocket.CAM_B,stereo.left),(dai.CameraBoardSocket.CAM_C,stereo.right)]:
        cam=p.create(dai.node.MonoCamera);cam.setBoardSocket(socket);cam.setResolution(dai.MonoCameraProperties.SensorResolution.THE_400_P);cam.setFps(12);cam.out.link(link)
    sync=p.create(dai.node.Sync);sync.setSyncThreshold(datetime.timedelta(milliseconds=35))
    color.isp.link(sync.inputs['rgb']);stereo.depth.link(sync.inputs['depth'])
    out=p.create(dai.node.XLinkOut);out.setStreamName('pair');sync.out.link(out.input)
    return p
def bench_sample(port,seq,telemetry=None):
    port.reset_input_buffer();port.write(f'Q {seq}\n'.encode());line=port.readline().split()
    if len(line)<3 or line[0]!=b'R' or line[1]!=str(seq).encode():return None
    if telemetry is not None and len(line)>3:telemetry['state_gap_mm_current_A_rpm']=line[3].decode(errors='replace')
    try:mm=int(line[2])
    except ValueError:return None
    return mm/1000 if 30<=mm<=4500 else None
def main():
    import depthai as dai,serial
    ap=argparse.ArgumentParser();ap.add_argument('--port',required=True);ap.add_argument('--ip',required=True)
    ap.add_argument('--mount',required=True,help='measured camera height, down angle and bumper offset JSON')
    ap.add_argument('--ring',action='store_true',help='enable ten-head FT232H range fixture; required for motion requests');ap.add_argument('--output',default='live.jsonl');ap.add_argument('--preview-jpg',help='optional latest overlay file')
    args=ap.parse_args();cal=json.loads(Path(args.mount).read_text())
    keys=('height_m','pitch_deg','bumper_forward_m')
    if not all(np.isfinite(cal[k]) for k in keys) or not .2<cal['height_m']<3 or not -10<cal['pitch_deg']<60 or not 0<=cal['bumper_forward_m']<3:raise ValueError('mount dimensions out of range')
    from ring import Ring,gate
    from hud import dashboard
    vision=Vision();ring=Ring() if args.ring else None
    with serial.Serial(args.port,115200,timeout=.10,write_timeout=.2) as port:
        port.write(b'S\n')
        try:
            with dai.Device(pipeline(),dai.DeviceInfo(args.ip)) as dev,open(args.output,'a',buffering=1) as log:
                K=np.array(dev.readCalibration().getCameraIntrinsics(dai.CameraBoardSocket.CAM_A,640,360))
                q=dev.getOutputQueue('pair',1,False);seq=0;last_hold=0
                while True:
                    sample=q.tryGet()
                    if sample is None:
                        if time.monotonic()-last_hold>.22:
                            port.write(b'S\n');last_hold=time.monotonic()
                            log.write(json.dumps({'t':time.time(),'action':'HOLD_NO_FRAME'})+'\n')
                        time.sleep(.01);continue
                    rgb=sample['rgb'];depth=sample['depth'];image=rgb.getCvFrame()
                    mm=depth.getFrame()
                    if image.shape[:2]!=(360,640) or mm.shape!=(360,640):raise ValueError('RGB/depth alignment size')
                    r=vision.run(image);blocked=depth_hazard(mm,K,**{k:cal[k] for k in keys})
                    seq=(seq+1)%1000000;tool={};dist=bench_sample(port,seq,tool)
                    age=max((dai.Clock.now()-msg.getTimestamp()).total_seconds() for msg in [rgb,depth])
                    action=decide(r,dist,age,blocked)
                    sector_data=ring.snapshot() if ring else {}
                    ring_state=gate(sector_data,time.monotonic(),cal.get('ground_m',.20))
                    if action in ('FOLLOW','SWEEP') and ring_state!='CLEAR':action=ring_state
                    port.write((f'C {seq} {action}\n').encode());last_hold=time.monotonic()
                    log.write(json.dumps(dict(t=time.time(),age=age,range_m=dist,depth=blocked,action=action,leaves=len(r[2]),tag_ids=[i for i,_ in r[4]],ring=ring_state,sector_samples=sector_data,tool=tool))+'\n')
                    if args.preview_jpg:cv.imwrite(args.preview_jpg,dashboard(overlay(image,r),mm,action,sector_data,tool,time.monotonic()))
        finally:
            port.write(b'S\n')
            if ring:ring.close()
if __name__=='__main__':main()
