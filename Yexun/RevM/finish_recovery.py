"""Denoise the station photographs in place after the Cycles pass."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import sys

import cv2
import numpy as np

root=Path(__file__).resolve().parent
exe=os.environ.get('OIDN_DENOISE') or shutil.which('oidnDenoise')
if not exe:raise RuntimeError('Set OIDN_DENOISE to the Intel OIDN CLI path.')
with tempfile.TemporaryDirectory() as folder:
    raw=Path(folder)/'camera.pfm';clean=Path(folder)/'filtered.pfm'
    for stem in (sys.argv[1:] or ('封闭换仓站','满仓取仓口','满仓抽出','双仓横移','空仓入车','深色测距护罩','前缘导叶曲面','尾堰与收束肩面','导叶版步道作业','导叶版水面作业','导叶版整机分解','抱爪与牵引销')):
        file=root/(stem+'.jpg')
        rgb=cv2.imread(str(file)).astype(np.float32)/255
        cv2.imwrite(str(raw),rgb)
        subprocess.run([exe,'--ldr',str(raw),'--srgb','-o',str(clean),'--threads','4','--affinity','0'],check=True)
        filtered=cv2.imread(str(clean),cv2.IMREAD_UNCHANGED)
        result=np.clip(.93*filtered+.07*rgb,0,1)
        if not cv2.imwrite(str(file),np.uint8(255*result+.5),[cv2.IMWRITE_JPEG_QUALITY,96]):
            raise OSError(file)
