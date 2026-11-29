from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from pathlib import Path
from perception import DICT,ROOT
import cv2 as cv
def make():
    c=Canvas(str(ROOT/'checks/Station_07_A4.pdf'),pagesize=(210*mm,297*mm))
    a=cv.aruco.generateImageMarker(DICT,7,8)
    c.setFont('Helvetica-Bold',20);c.drawString(22*mm,261*mm,'YEXUN   /   STATION 07')
    for y,row in enumerate(a):
        for x,v in enumerate(row):
            if v==0:c.rect((45+15*x)*mm,(93+15*(7-y))*mm,15*mm,15*mm,fill=1,stroke=0)
    c.setFont('Helvetica',12);c.drawString(22*mm,46*mm,'tag36h11  /  ID 7   -   Print A4 at 100%. Black square 120 mm.')
    c.line(22*mm,34*mm,72*mm,34*mm);c.drawString(22*mm,27*mm,'50 mm check');c.save()
if __name__=='__main__':make()
