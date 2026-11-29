from pathlib import Path
import cv2 as cv,json,sys
import numpy as np
from perception import ROOT,Vision,overlay,decide,DICT
from PIL import Image,ImageOps
def photo(name):
    im=ImageOps.exif_transpose(Image.open(ROOT/'assets'/(name+'.jpg'))).convert('RGB')
    im.thumbnail((960,660))
    return cv.cvtColor(np.array(im),cv.COLOR_RGB2BGR)
def run():
    out=ROOT/'checks';out.mkdir(exist_ok=True);vision=Vision();rows=[]
    for n in ('avenue','forest','park','person','single_leaf'):
        img=photo(n);r=vision.run(img);vis=overlay(img,r);cv.imwrite(str(out/(n+'_overlay.jpg')),vis)
        rows.append(dict(input=n,path_fraction=round(float(r[0].mean()),3),center_points=len(r[1]),leaf_candidates=len(r[2]),hazard_regions=len(r[3]),rgb_only=decide(r,None,0,None),with_test_range=decide(r,2.40,.10,False)))
    # Physical-size tag is supplied separately for printing. This test uses a projective warp.
    img=photo('avenue');mark=cv.aruco.generateImageMarker(DICT,7,240)
    mark=cv.copyMakeBorder(mark,30,30,30,30,cv.BORDER_CONSTANT,value=255)
    H=cv.getPerspectiveTransform(np.float32([[0,0],[299,0],[299,299],[0,299]]),np.float32([[330,85],[533,64],[549,253],[345,274]]))
    patch=cv.warpPerspective(mark,H,(img.shape[1],img.shape[0]),flags=cv.INTER_NEAREST)
    use=cv.warpPerspective(np.full(mark.shape,255,'uint8'),H,(img.shape[1],img.shape[0]))>0
    img[use]=cv.cvtColor(patch,cv.COLOR_GRAY2BGR)[use];r=vision.run(img)
    cv.imwrite(str(out/'tag_overlay.jpg'),overlay(img,r))
    rows.append(dict(input='projected_tag_on_avenue',tags=[n for n,c in r[4]],action=decide(r,2.4,.1,False)))
    (out/'photos.json').write_text(json.dumps(rows,indent=2));print(rows)
if __name__=='__main__':run()
