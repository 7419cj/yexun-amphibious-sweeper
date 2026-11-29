"""Prototype closed-cell reserve blocks. Cut and install before welding the compartment closure."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
M=Path(__file__).resolve().parents[1];sys.path.insert(0,str(M.parent/'RevF/release'))
import cadquery as cq
from bodywork import tank
def blocks():
    inner=tank(12)
    for j,(lo,hi) in enumerate(((-1004,-393),(-387,307),(313,930))):
        for side in (-1,1):
            # Open longitudinal inspection well for probe, and clearance to inner walls, bulkheads and covers.
            shape=cq.Workplane('XY').box(hi-lo-22,116,555).val().translate(((lo+hi)/2,side*87,510))
            # A structural aft collar lies at x=550; maintain a slot through both block halves.
            if j==2:shape=shape.cut(cq.Workplane().box(16,500,700).val().translate((550,0,510)))
            yield j,side,inner.intersect(shape)
