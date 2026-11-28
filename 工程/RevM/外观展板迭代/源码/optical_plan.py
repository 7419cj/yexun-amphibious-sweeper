"""Project the shell mesh, then draw nominal horizontal optical windows at installed positions."""
from pathlib import Path
import cv2 as cv,numpy as np,math
R=Path(__file__).resolve().parents[1];C=R/'_cache';D=R/'图解';D.mkdir(exist_ok=True)
tri=np.load(C/'hullplan.npy');hw=np.zeros((610,650),np.uint8);px=235
for f in tri:cv.fillConvexPoly(hw,np.rint(f*px+[305,305]).astype('int32'),1)
cont,_=cv.findContours(hw,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
def xy(q):
    x,y=q;return (125+x*69,103+y*69)
def coords(pts):return ' '.join(f'{x:.1f},{y:.1f}' for x,y in pts)
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 390 213">']
for c in cont:
    if cv.contourArea(c)<250:continue
    p=(cv.approxPolyDP(c,1.5,True).reshape(-1,2)-305)/px
    svg.append(f'<polygon points="{coords(map(xy,p))}" fill="#e7e6d8" stroke="#536c68" stroke-width="1.8"/>')
def sector(x,y,angle,half,r,fill,stroke):
    points=[(x,y)]+[(x+r*math.cos(angle+t),y+r*math.sin(angle+t)) for t in np.linspace(-half,half,9)]
    svg.append(f'<polygon points="{coords(points)}" fill="{fill}" fill-opacity=".46" stroke="{stroke}" stroke-width="1.3"/>')
cx,cy=xy((.646,0))
for j in range(8):
    a=math.pi*j/4;sector(cx+5.4*math.cos(a),cy+5.4*math.sin(a),a,math.atan(math.tan(math.radians(13.5))/math.sqrt(2)),60,'#81b7ac','#44716e')
x,y=xy((.338,0));sector(x,y,math.pi,math.radians(40),100,'#eba67b','#a86a45')
svg.append(f'<circle cx="{cx}" cy="{cy}" r="5" fill="#244a47"/><circle cx="{x}" cy="{y}" r="3" fill="#a55334"/>')
svg.append('<g font-family="Noto Sans CJK SC" fill="#25443f" font-size="18"><text x="8" y="108">艏</text><text x="249" y="69">八向水平</text><text x="249" y="105">前向双目</text><text x="249" y="155">上、下独立</text></g><path d="M222 62h19" stroke="#44716e" stroke-width="4"/><path d="M222 98h19" stroke="#b46745" stroke-width="4"/><path d="M230 132v32m-5-25 5-7 5 7m-10 18 5 7 5-7" fill="none" stroke="#586d68" stroke-width="1.6"/></svg>')
(D/'感知俯视图.svg').write_text(''.join(svg))
