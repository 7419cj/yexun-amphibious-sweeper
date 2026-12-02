"""Synthetic, reproducible dock-target test with the actual RevG ID decoder."""
import csv
import json
from itertools import product
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

here = Path(__file__).resolve().parent
if len(sys.argv) > 1:
    app = Path(sys.argv[1])
else:
    app = here.parents[1]/"RevG"/"app"
sys.path.insert(0,str(app.resolve()))
from perception import tags, DICT

target = cv.aruco.generateImageMarker(DICT,7,240)
source = np.float32([[0,0],[239,0],[239,239],[0,239]])
camera = np.array([[520.,0.,320.],[0.,520.,240.],[0.,0.,1.]])
summary = {}
with (here/"回站标签检测.csv").open("w",encoding="utf-8-sig",newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["比例","方案","黑方边长_mm","距离_mm","偏角_deg","高斯模糊_sigma_px","曝光偏移_px","正确ID7","最短投影边_px"])
    for name, ranges, sizes in [("1:1",[600,1200,2000,3000],[120,180]),("1:10",[100,200,350,600],[12,30])]:
        summary[name] = {}
        for idx,size in enumerate(sizes):
            side = size/2
            samples = []
            square = np.float64([[-side,-side,0],[side,-side,0],[side,side,0],[-side,side,0]])
            for dist,angle,blur,offset in product(ranges,[0,25,45],[0,0.9,1.5],[0,-55]):
                proj,_ = cv.projectPoints(square,np.array([0.,np.radians(angle),0.]),np.array([7.,3.,float(dist)]),camera,None)
                quad = proj.reshape(4,2).astype("float32")
                # Oversample before rasterization to include pixel-scale loss at long range.
                warp = cv.getPerspectiveTransform(source,quad*2)
                frame = cv.warpPerspective(target,warp,(1280,960),flags=cv.INTER_LINEAR,borderValue=255)
                frame = cv.resize(frame,(640,480),interpolation=cv.INTER_AREA)
                if blur:
                    frame = cv.GaussianBlur(frame,(0,0),blur)
                frame = np.clip(frame.astype(np.int16)+offset,0,255).astype(np.uint8)
                decoded = any(tag==7 for tag,corners in tags(frame))
                edge = min(np.linalg.norm(quad[i]-quad[(i+1)%4]) for i in range(4))
                samples.append((dist,decoded))
                writer.writerow([name,("A0候选","放大标签")[idx],size,dist,angle,blur,offset,int(decoded),round(float(edge),3)])
            summary[name][str(size)] = {"总数":len(samples),"识别":sum(int(ok) for _,ok in samples),
                "各距离识别数":{str(z):sum(int(ok) for dist,ok in samples if dist==z) for z in ranges}}
summary["条件"] = "RevG perception.tags / AprilTag36h11 ID7；640×480，fx=fy=520 px；每档距离18个合成场景。原工程整机打印标签120 mm，12 mm为模型等比假设。实际相机后向视场、标签角点定位误差及污损反光待实测。"
(here/"回站标签检测.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(summary)
