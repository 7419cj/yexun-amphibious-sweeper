"""Generate an inspectable point-to-point schematic for the passive adapter."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import landscape,A4
import csv
root=Path(__file__).resolve().parent
c=Canvas(str(root/'signal_wiring.pdf'),pagesize=landscape(A4))
data=list(csv.reader((root/'线束.csv').open()))[1:]
for group in ('J1','J3'):
    rows=[r for r in data if r[0]==group]
    c.setFont('Helvetica-Bold',20)
    c.drawString(44,544,'YEXUN   /   S3 signal adapter A1')
    c.setFont('Helvetica',12)
    c.drawString(44,517,'DevKitC-1 harness');c.drawString(532,517,'Peripheral harness')
    for idx,(a,i,g,b,j,name) in enumerate(rows):
        y=478-29*idx
        c.setFont('Courier',11)
        c.drawString(46,y-4,f'{g:>4}    {a}.{i}')
        c.line(151,y,526,y)
        c.drawString(538,y-4,f'{b}.{j:<2}   {name}')
        if name in ('RUN_OK','DRY_OK','WATER','READY'):
            c.circle(320,y,2,fill=1)
            c.line(320,y,334,y-10);c.line(334,y-10,375,y-10)
            c.rect(375,y-14,26,8);c.line(401,y-10,414,y-10)
            c.setFont('Helvetica',8)
            c.drawString(420,y-13,f'R{idx-4}  10k  to GND')
    c.setFont('Helvetica',10)
    c.drawString(44,58,'3.3 V signals only. J4.10 is signal ground. No actuator supply current through this board.')
    c.showPage()
c.save()
