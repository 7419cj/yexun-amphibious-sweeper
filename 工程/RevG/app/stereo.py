"""Real rectified Middlebury stereo pair. Estimate disparity without using the reference."""
from pathlib import Path
import json,re
import cv2 as c,numpy as np
from perception import ROOT
def evaluate():
    d=ROOT/'assets/stereo';cfg=(d/'calib.txt').read_text()
    left=c.imread(str(d/'im0.png'));right=c.imread(str(d/'im1.png'));h,w=left.shape[:2]
    size=(w//4,h//4);s=size[0]/w
    l,r=[c.resize(v,size,interpolation=c.INTER_AREA) for v in (left,right)]
    gr=[c.cvtColor(v,c.COLOR_BGR2GRAY) for v in (l,r)]
    def match(im1,im2,minimum):
        m=c.StereoSGBM_create(minDisparity=minimum,numDisparities=80,blockSize=5,P1=200,P2=800,uniquenessRatio=10,speckleWindowSize=70,speckleRange=2,disp12MaxDiff=1)
        return m.compute(im1,im2).astype(np.float32)/16
    dl=match(*gr,0);dr=match(gr[1],gr[0],-80)
    yy,xx=np.indices(dl.shape);xr=np.clip(np.rint(xx-dl).astype(int),0,size[0]-1)
    valid=(dl>0)&(xx>=dl)&(dr[yy,xr]<0)&(abs(dl+dr[yy,xr])<1.5)
    fx=float(re.search(r'cam0=\[([\d.]+)',cfg)[1])*s; b=float(re.search(r'baseline=([\d.]+)',cfg)[1])*.001
    d0=float(re.search(r'doffs=([\d.]+)',cfg)[1])*s
    depth=b*fx/(dl+d0)
    with (d/'disp0.pfm').open('rb') as f:
        assert f.readline().strip()==b'Pf';W,H=map(int,f.readline().split());scale=float(f.readline())
        gt=np.flipud(np.fromfile(f,dtype='<f4' if scale<0 else '>f4').reshape(H,W))  # Middlebury disparity samples are already in pixels.
    gt=c.resize(gt,size,interpolation=c.INTER_NEAREST)*s
    validref=np.isfinite(gt)&(gt>0);both=valid&validref;zref=b*fx/(gt+d0)
    roi=(xx>size[0]*.51)&(xx<size[0]*.57)&(yy>size[1]*.53)&(yy<size[1]*.59)&both
    cm=c.applyColorMap(np.clip((5-depth)/3*255,0,255).astype('uint8'),c.COLORMAP_TURBO);cm[~valid]=[30,33,38]
    pt=(int(size[0]*.51),int(size[1]*.53));other=(int(size[0]*.57),int(size[1]*.59))
    for im in [cm,l]:c.rectangle(im,pt,other,(255,255,255),2)
    for n,img in [('depth_map',cm),('stereo_left',l),('stereo_right',r)]:c.imwrite(str(ROOT/'checks'/(n+'.jpg')),img)
    err=np.abs(depth[both]-zref[both])
    res={'size':size,'stereo':'rectified photographs, Motorcycle-perfect','valid_pair_fraction':round(float(both.sum()/validref.sum()),4),'median_abs_depth_error_mm':round(float(np.median(err)*1000),2),'p90_abs_depth_error_mm':round(float(np.quantile(err,.90)*1000),2),'roi_estimate_m':round(float(np.median(depth[roi])),3),'roi_reference_m':round(float(np.median(zref[roi])),3),'roi_valid_pixels':int(roi.sum()),'scaled_fx_px':round(fx,3),'baseline_mm':round(b*1000,3),'offset_px':round(d0,4)}
    (ROOT/'checks/stereo.json').write_text(json.dumps(res,indent=2));print(res)
if __name__=='__main__':evaluate()
