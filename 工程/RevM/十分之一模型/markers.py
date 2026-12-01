"""Generate and decode an A4 sheet of two 54 mm 4x4 fiducials."""
from pathlib import Path
import cv2
import numpy as np
import fitz
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
root=Path(__file__).resolve().parent
path=root/'ArUco_54mm.pdf'
dictionary=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
pdf=canvas.Canvas(str(path),pagesize=A4)
pdf.drawString(18*mm,276*mm,'YEXUN   /   DICT_4X4_50   /   PRINT AT 100%')
for marker,y,label in [(0,181,'VEHICLE'),(1,89,'DOCK')]:
    pixels=cv2.aruco.generateImageMarker(dictionary,marker,60)
    for i in range(6):
        for j in range(6):
            if pixels[i*10+5,j*10+5]==0:
                pdf.rect((70+j*9)*mm,(y+(5-i)*9)*mm,9*mm,9*mm,stroke=0,fill=1)
    pdf.drawString(70*mm,(y-11)*mm,f'{label}   ID {marker}   54 mm')
pdf.line(70*mm,45*mm,120*mm,45*mm)
pdf.drawString(70*mm,38*mm,'50 mm scale check')
pdf.showPage();pdf.save()
with fitz.open(path) as doc:
    pix=doc[0].get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY)
    _,ids,_=cv2.aruco.ArucoDetector(dictionary).detectMarkers(np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width))
    assert ids is not None and sorted(ids.ravel().tolist())==[0,1]
