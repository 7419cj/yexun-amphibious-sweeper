from pathlib import Path
from PIL import Image
import numpy as np,subprocess,cv2,sys,os,shutil
P=Path(__file__).parent;D=P/'views';C=P/'clean_views';C.mkdir(exist_ok=True)
def denoise(src,dst):
 im=Image.open(src).convert('RGBA');pix=np.asarray(im);rgb=pix[:,:,:3].astype('float32')/255;a=pix[:,:,3:4].astype('float32')/255
 # Composite on neutral grey for the neural filter, restore the original coverage at the silhouette.
 rgb=.34*(1-a)+rgb*a;tmp=P/'cmf_in.pfm';out=P/'cmf_out.pfm'
 cv2.imwrite(str(tmp),cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR))
 exe=os.environ.get('OIDN_DENOISE') or shutil.which('oidnDenoise') or '/tmp/oidn-2.3.3.x86_64.linux/bin/oidnDenoise'
 subprocess.run([exe,'--ldr',str(tmp),'--srgb','-o',str(out),'--threads','3','--affinity','0'],check=True,stdout=subprocess.DEVNULL)
 v=cv2.cvtColor(cv2.imread(str(out),cv2.IMREAD_UNCHANGED),cv2.COLOR_BGR2RGB);v=.96*v+.04*rgb
 v=np.clip((v-(1-a)*.34)/np.maximum(a,.01),0,1)
 outpng=Image.fromarray(np.dstack([(v*255+.5).astype('uint8'),pix[:,:,3]]),'RGBA');outpng.save(dst)
for n in sys.argv[1:]:
 denoise(D/(n+'.png'),C/(n+'.png'))
 if n in ('lock','withdraw','tip'):Image.open(C/(n+'.png')).crop((264,18,848,367)).save(C/(n+'_detail.png'))
