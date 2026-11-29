import cv2 as cv,numpy as np
from ring import SECTORS
def dashboard(rgb,depth,action,sectors,tool,now):
    h,w=rgb.shape[:2];v=depth.astype('float32')*.001
    tint=cv.applyColorMap(np.clip((5-v)/4.7*255,0,255).astype('uint8'),cv.COLORMAP_TURBO);tint[v<=0]=(34,34,34)
    mask=(v>0)&(v<12);roi=v[h//2-6:h//2+7,w//2-6:w//2+7];roi=roi[(roi>0)&(roi<12)]
    label='center {:.2f} m'.format(float(np.median(roi))) if roi.size else 'center UNKNOWN'
    cv.drawMarker(tint,(w//2,h//2),(255,255,255),cv.MARKER_CROSS,14,1)
    cv.putText(tint,label,(12,32),cv.FONT_HERSHEY_SIMPLEX,.66,(255,255,255),2)
    bar=np.zeros((142,2*w,3),'uint8');bar[:]=[28,24,19]
    cv.putText(bar,action+'   |   '+tool.get('state_gap_mm_current_A_rpm','NO GAP TELEMETRY'),(12,25),0,.56,(236,235,214),1,cv.LINE_AA)
    for i,name in enumerate(SECTORS):
        d=sectors.get(name);msg=f'{name}: {d[0]:.2f} m' if d and 0<=now-d[1]<=1.8 else name+': ?'
        cv.putText(bar,msg,(12+(i%5)*(2*w//5),61+39*(i//5)),0,.5,(130,240,225),1,cv.LINE_AA)
    return np.vstack([np.hstack([rgb,tint]),bar])
