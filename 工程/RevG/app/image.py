"""Single-image entry point; accepts JPEG/PNG from another camera."""
import argparse,json
import numpy as np,cv2 as cv
from PIL import Image,ImageOps
from perception import Vision,near_leaf,overlay,decide
def main():
    ap=argparse.ArgumentParser();ap.add_argument('image');ap.add_argument('--out',default='result.jpg');ap.add_argument('--detail',action='store_true')
    args=ap.parse_args();im=ImageOps.exif_transpose(Image.open(args.image)).convert('RGB');im.thumbnail((1280,900));frame=cv.cvtColor(np.array(im),cv.COLOR_RGB2BGR)
    if args.detail:
        cs=near_leaf(frame);cv.drawContours(frame,cs,-1,(0,189,255),3);meta={'mode':'closeup','red_brown_candidates':len(cs),'actuation':'off'}
    else:
        r=Vision().run(frame);frame=overlay(frame,r);meta={'mode':'forward','path_points':r[1],'leaf_candidates':len(r[2]),'obstacle_regions':len(r[3]),'tag_ids':[j for j,_ in r[4]],'action':decide(r,None,0,None)}
    if not cv.imwrite(args.out,frame):raise OSError(args.out)
    print(json.dumps(meta))
if __name__=='__main__':main()
