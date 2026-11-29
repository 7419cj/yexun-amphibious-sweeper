"""Intel Open Image Denoise for Cycles photographic rasters. Keeps raw renders in local cache."""
from pathlib import Path
import os,sys,cv2,numpy as np,shutil,subprocess,hashlib
M=Path(__file__).resolve().parents[1]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
exe=os.getenv('OIDN_DENOISE') or shutil.which('oidnDenoise')
if not exe:raise SystemExit('Set OIDN_DENOISE to the oidnDenoise executable.')
for folder in sys.argv[1:] or ['终图']:
    cache=M/'_cache'/'photography'/folder;cache.mkdir(parents=True,exist_ok=True)
    for p in sorted((M/folder).glob('*.jpg')):
        raw=cache/p.name;mark=raw.with_suffix('.sha256')
        if mark.exists() and digest(p)==mark.read_text():continue
        shutil.copyfile(p,raw);im=cv2.imread(str(raw)).astype(np.float32)/255
        src=cache/'input.pfm';dst=cache/'result.pfm';cv2.imwrite(str(src),im)
        subprocess.run([exe,'--ldr',str(src),'--srgb','-o',str(dst),'--threads','3','--affinity','0'],check=True,stdout=subprocess.DEVNULL)
        clean=cv2.imread(str(dst),cv2.IMREAD_UNCHANGED)
        result=np.clip(clean*.975+im*.025,0,1)
        cv2.imwrite(str(p),np.uint8(result*255+.5),[cv2.IMWRITE_JPEG_QUALITY,94])
        mark.write_text(digest(p))
