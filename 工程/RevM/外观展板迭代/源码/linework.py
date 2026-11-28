"""Vector contours from object masks and surface normals; no generative redraw."""
import OpenEXR
import cv2 as cv,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[1];C=R/'_cache';D=R/'图解';D.mkdir(exist_ok=True)
ids=OpenEXR.File(str(next(C.glob('ids_*.exr'))),separate_channels=True).channels()['R'].pixels
channels=OpenEXR.File(str(next(C.glob('normals_*.exr'))),separate_channels=True).channels()
norm=np.stack([channels[k].pixels for k in 'ZYX'],axis=2)
mask=(ids>0).astype(np.uint8);h,w=mask.shape
def paths(m,minlen,eps):
    cs,_=cv.findContours(m.astype('uint8'),cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE);res=[]
    for c in cs:
        if cv.arcLength(c,True)<minlen:continue
        a=cv.approxPolyDP(c,eps,True).reshape(-1,2);res.append('M'+'L'.join(f'{x},{y}' for x,y in a)+'Z')
    return ''.join(res)
def path(g,stroke,width,fill='none',rule='nonzero'):
    return f'<path d="{g}" fill="{fill}" fill-rule="{rule}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"/>'
canvas=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">']
canvas.append(path(paths(mask,78,1.7),'#243a39',2.8,'#f6f0e3','evenodd'))
edges=np.zeros_like(mask)
for dx,dy in ((1,0),(0,1)):
    n=np.roll(norm,(dy,dx),(0,1));j=np.roll(ids,(dy,dx),(0,1))
    edges|=((mask>0)&((j!=ids)|(np.linalg.norm(n-norm,axis=2)>.24))).astype('uint8')
canvas.append(path(paths(edges,17,1.25),'#344644',.8,'#344644','evenodd'))
# Oblique hatch follows low-facing normals, clipped exactly to the product silhouette.
yy,xx=np.indices(mask.shape);hatch=(mask>0)&(norm[:,:,0]<.20)&(((xx+2*yy)%16)<1.9)
canvas.append(path(paths(hatch,12,1.2),'#aa8f72',.38,'#aa8f72','evenodd'))
canvas.append('</svg>');(D/'外罩形态线稿.svg').write_text(''.join(canvas))
