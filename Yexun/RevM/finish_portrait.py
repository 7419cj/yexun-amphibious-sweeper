"""Post-process the untouched Cycles JPEG with Intel OIDN for print."""
from pathlib import Path
import os, shutil, subprocess, tempfile
import cv2
import numpy as np

folder=Path(__file__).resolve().parent
source=folder/'整机棚拍.jpg'
exe=os.environ.get('OIDN_DENOISE') or shutil.which('oidnDenoise')
if not exe:raise RuntimeError('Set OIDN_DENOISE to the oidnDenoise executable.')
with tempfile.TemporaryDirectory() as tmp:
    raw=Path(tmp)/'original.pfm';out=Path(tmp)/'clean.pfm'
    rgb=cv2.imread(str(source)).astype(np.float32)/255
    cv2.imwrite(str(raw),rgb)
    subprocess.run([exe,'--ldr',str(raw),'--srgb','-o',str(out),'--threads','4','--affinity','0'],check=True)
    cleaned=cv2.imread(str(out),cv2.IMREAD_UNCHANGED)
    photo=np.clip(.97*cleaned+.03*rgb,0,1)
    cv2.imwrite(str(folder/'整机棚拍终图.jpg'),np.uint8(255*photo+.5),[cv2.IMWRITE_JPEG_QUALITY,95])
