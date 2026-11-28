"""Reuse Rev M's LDR OIDN post-process. All intermediate and final paths stay in this edition."""
from pathlib import Path
import sys
R=Path(__file__).resolve().parents[1]
if len(sys.argv)==1:sys.argv.extend(['预览','渲染'])
source=(R.parent/'源程序/finish_photos.py').read_text()
exec(compile(source,'Rev M OIDN post-process','exec'),{'__file__':__file__})
