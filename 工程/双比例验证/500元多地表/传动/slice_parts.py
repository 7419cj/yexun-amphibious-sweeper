"""Use the same 35% PETG, 4-wall Cura profile as the nearby fixed chassis."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'车端'))
import slice_carrier
if __name__=='__main__':
    slice_carrier.ROOT=HERE
    slice_carrier.main()
    (HERE/'车端零件切片估算.csv').replace(HERE/'打印件切片估算.csv')
