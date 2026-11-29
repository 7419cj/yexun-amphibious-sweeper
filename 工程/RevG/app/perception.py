"""Front-looking LAND perception. SI metres at the decision boundary; image in BGR."""
from pathlib import Path
import cv2 as cv
import numpy as np
import onnxruntime as ort
ROOT=Path(__file__).resolve().parents[1]
PATH_CLASSES=(6,11,52,91)  # ADE20K road, sidewalk, path, dirt track
HAZARDS=(12,20,80,83,102,116,126,127)
DICT=cv.aruco.getPredefinedDictionary(cv.aruco.DICT_APRILTAG_36h11)
def tags(frame):
    corners,ids,_=cv.aruco.ArucoDetector(DICT).detectMarkers(frame)
    return [] if ids is None else [(int(k),c.reshape(4,2).round().astype(int)) for k,c in zip(ids.ravel(),corners)]
def regions(mask,minimum):
    contours,_=cv.findContours(mask.astype('uint8'),cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
    return [c for c in contours if cv.contourArea(c)>=minimum]
class Vision:
    def __init__(self,weights=ROOT/'assets/path.onnx'):
        opts=ort.SessionOptions();opts.intra_op_num_threads=3
        self.net=ort.InferenceSession(str(weights),opts,providers=['CPUExecutionProvider'])
    def run(self,frame):
        h,w=frame.shape[:2]
        rgb=cv.cvtColor(cv.resize(frame,(512,512)),cv.COLOR_BGR2RGB).astype(np.float32)/255
        rgb=(rgb-np.float32([.485,.456,.406]))/np.float32([.229,.224,.225])
        logits=self.net.run(None,{'pixel_values':rgb.transpose(2,0,1)[None]})[0][0]
        labels=cv.resize(logits.argmax(0).astype('uint8'),(w,h),interpolation=cv.INTER_NEAREST)
        ground=np.isin(labels,PATH_CLASSES).astype('uint8')
        # Only a connected patch reaching the near image band counts as a local corridor.
        _,groups,stats,_=cv.connectedComponentsWithStats(ground)
        counts=np.bincount(groups[int(h*.82):,w//5:4*w//5].ravel())
        path=np.zeros_like(ground)
        if len(counts)>1 and counts[1:].max()>.004*h*w:
            path=(groups==(1+counts[1:].argmax())).astype('uint8')
        center=[]
        for y in np.linspace(.9*h,.51*h,9).astype(int):
            px=np.where(path[y])[0]
            if len(px)<.06*w:break
            spans=np.split(px,np.flatnonzero(np.diff(px)>1)+1)
            ref=center[-1][0] if center else w/2
            spans=[s for s in spans if len(s)>.06*w]
            if not spans:break
            seg=min(spans,key=lambda s:abs(np.median(s)-ref))
            center.append((int(np.median(seg)),int(y)))
        hue,sat,value=cv.split(cv.cvtColor(frame,cv.COLOR_BGR2HSV))
        warm=((hue<=33)|(hue>=165))&(sat>=62)&(value>=48)&(path>0)
        warm[:int(h*.44)]=False
        warm=cv.morphologyEx(warm.astype('uint8'),cv.MORPH_OPEN,np.ones((3,3),'uint8'))
        leaf=[]
        for c in regions(warm,max(14,.00009*h*w)):
            x,y,b,d=cv.boundingRect(c);area=cv.contourArea(c)
            if area<.018*h*w and .20<b/d<5 and area/(b*d)>.27:leaf.append(c)
        hazards=regions(np.isin(labels,HAZARDS),max(18,.00035*h*w))
        return path,center,leaf,hazards,tags(frame)
def decide(result,near_m,age_s,depth_blocked,mode='land'):
    path,center,leaf,hazards,marks=result
    h,w=path.shape
    def central(c):
        x,y,b,d=cv.boundingRect(c)
        return x<.85*w and x+b>.15*w and y+d>.48*h
    if mode!='land':return 'HOLD_MODE'
    if not (np.isfinite(age_s) and 0<=age_s<=.60):return 'HOLD_STALE'
    if near_m is None or not np.isfinite(near_m) or not .03<=near_m<=4.50:return 'HOLD_RANGE'
    if near_m<1.2:return 'STOP_SONAR'
    if depth_blocked is None:return 'HOLD_DEPTH'
    if depth_blocked or any(central(c) for c in hazards):return 'STOP_OBJECT'
    if any(k==7 for k,_ in marks):return 'STOP_STATION'
    if len(center)<4:return 'HOLD_PATH'
    return 'SWEEP' if leaf else 'FOLLOW'
def overlay(frame,result):
    path,line,leaf,hazards,marks=result
    img=frame.copy()
    img[path>0]=(.70*img[path>0]+.30*np.array([172,212,22])).astype('uint8')
    if len(line)>1:cv.polylines(img,[np.asarray(line)],False,(222,255,97),3,cv.LINE_AA)
    cv.drawContours(img,leaf,-1,(0,147,255),2,cv.LINE_AA)
    for c in hazards:
        x,y,b,h=cv.boundingRect(c);cv.rectangle(img,(x,y),(x+b,y+h),(72,65,255),2)
    for k,c in marks:
        cv.polylines(img,[c],True,(22,244,252),3);cv.putText(img,f'ID {k}',tuple(c[0]),cv.FONT_HERSHEY_SIMPLEX,.7,(22,244,252),2)
    return img
def depth_hazard(depth,K,height_m,pitch_deg,bumper_forward_m):
    """Evaluate raised returns in the projected vehicle swept width. Too few valid samples returns unknown."""
    h,w=depth.shape;y,x=np.mgrid[0:h:3,0:w:3]
    z=depth[::3,::3].astype('float32')*.001
    lateral=(x-K[0,2])*z/K[0,0];down=(y-K[1,2])*z/K[1,1]
    pitch=np.deg2rad(pitch_deg); up=height_m-down*np.cos(pitch)-z*np.sin(pitch)
    fwd=z*np.cos(pitch)-down*np.sin(pitch)-bumper_forward_m
    roi=(y>.26*h)&(y<.90*h)&(x>.08*w)&(x<.92*w)
    if ((z>.25)&(z<15)&roi).sum()<.30*roi.sum():return None
    mask=(z>.25)&(fwd>0)&(fwd<1.5)&(abs(lateral)<1.25)&(up>.12)&(up<1.9)&roi
    return bool(regions(mask,8))
def near_leaf(frame):
    """Separate inspection view for red-brown leaves near the brush. Produces candidates only."""
    h,w=frame.shape[:2]
    hue,sat,val=cv.split(cv.cvtColor(frame,cv.COLOR_BGR2HSV))
    b,g,r=cv.split(frame.astype('int16'))
    mask=(((hue<19)|(hue>164))&(sat>64)&(r-g>20)&(r-b>27)&(val>42)).astype('uint8')
    mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5)))
    found=[]
    for c in regions(mask,.0018*h*w):
        x,y,bh,bv=cv.boundingRect(c);a=cv.contourArea(c);ha=cv.contourArea(cv.convexHull(c))
        if .27<a/max(ha,1)<.95 and .15<bh/bv<5 and a<.22*h*w:found.append(c)
    return found
