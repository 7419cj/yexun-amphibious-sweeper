"""Small joint-bilateral light-noise filter; CAD edges, labels and alpha are preserved."""
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter
import sys
p=Path(__file__).parent
for name in sys.argv[1:]:
 path=p/(name+'.png');im=Image.open(path)
 x=np.asarray(im.convert('RGB'),dtype=np.float32)
 # Edge-aware guided filter; the rendered luminance is the guide for each colour.
 from scipy.ndimage import uniform_filter
 grey=x[:,:,0]*.22+x[:,:,1]*.71+x[:,:,2]*.07
 filt=lambda a:uniform_filter(a,size=5,mode='nearest')
 mg=filt(grey);var=np.maximum(0,filt(grey*grey)-mg*mg)
 rgb=np.empty_like(x)
 for c in range(3):
  val=x[:,:,c];mv=filt(val);cov=filt(grey*val)-mg*mv
  slope=cov/(var+65.);inter=mv-slope*mg
  rgb[:,:,c]=.12*val+.88*(filt(slope)*grey+filt(inter))
 rgb=np.uint8(np.clip(rgb,0,255)+.5)
 new=Image.fromarray(rgb)
 if im.mode=='RGBA':new.putalpha(im.getchannel('A'))
 new.save(path)
