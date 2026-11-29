import json
import cv2 as cv,numpy as np
from perception import ROOT,near_leaf
from demo import photo
def run():
    img=photo('single_leaf');h,w=img.shape[:2];cs=near_leaf(img)
    annotated=img.copy();cv.drawContours(annotated,cs,-1,(0,189,255),3)
    cv.imwrite(str(ROOT/'checks/leaf_detail.jpg'),annotated)
    # Independent hand-marked extent of the central red leaf, including its thin stem.
    ref=np.array([.312,.248,.743,.841])*[w,h,w,h]
    def iou(c):
        x,y,b,d=cv.boundingRect(c);xx,yy=x+b,y+d
        inter=max(0,min(xx,ref[2])-max(x,ref[0]))*max(0,min(yy,ref[3])-max(y,ref[1]))
        return inter/(b*d+(ref[2]-ref[0])*(ref[3]-ref[1])-inter)
    out={'photo':'single_leaf','ref_xyxy_norm':[.312,.248,.743,.841],'candidate_count':len(cs),'best_box_iou':round(max(map(iou,cs),default=0),3),'gray_control_count':len(near_leaf(cv.cvtColor(cv.cvtColor(img,cv.COLOR_BGR2GRAY),cv.COLOR_GRAY2BGR)))}
    (ROOT/'checks/leaf_detail.json').write_text(json.dumps(out,indent=2));print(out)
if __name__=='__main__':run()
