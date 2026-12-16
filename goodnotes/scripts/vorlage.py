from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
CHARS=list("ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜ")+list("abcdefghijklmnopqrstuvwxyzäöüß")+list("0123456789")+list(".,:;-–()/%+=×?!€„“")
COLS,ROWS=12,8; CW,CH=15*mm,25*mm; X0,Y0=15*mm,297*mm-45*mm   # Raster beginnt 9 Karo-Zeilen von oben
c=canvas.Canvas('Schriftprobe-Vorlage.pdf',pagesize=(210*mm,297*mm))
c.setTitle('Schriftprobe Vorlage')
# Karo 5 mm
c.setStrokeColorRGB(.84,.84,.84); c.setLineWidth(.25)
for i in range(43): c.line(i*5*mm,0,i*5*mm,297*mm)
for j in range(60): c.line(0,297*mm-j*5*mm,210*mm,297*mm-j*5*mm)
# Kopf
c.setFillColorRGB(.1,.1,.15); c.setFont('Helvetica-Bold',15); c.drawString(15*mm,297*mm-17*mm,'Schriftprobe Nr. ____')
c.setFont('Helvetica',8.5); c.setFillColorRGB(.25,.25,.3)
L=['Schreibe jedes Zeichen einzeln und unverbunden in sein Feld, mit dem Fuß auf die blaue Linie, so wie du normalerweise schreibst.',
 'Buchstaben mit Unterlänge (g j p q y) und Ziffern dürfen unter die Linie ragen. Das hellgraue Zeichen im Feld hat die richtige Größe und Lage: Fahre es nach, in deiner eigenen Schreibweise.',
 'Ideal: In Goodnotes auf dieses PDF schreiben und als PDF oder Bild exportieren. Fülle 3 bis 5 Proben aus, jede darf etwas anders aussehen.']
c.setFont('Helvetica',7.6)
for i,t in enumerate(L): c.drawString(15*mm,297*mm-(24+i*4.6)*mm,t)
for n,ch in enumerate(CHARS):
    r,k=divmod(n,COLS); x=X0+k*CW; y=Y0-r*CH   # y = Oberkante der Zelle
    c.setStrokeColorRGB(.72,.76,.86); c.setLineWidth(.4); c.rect(x,y-CH,CW,CH,fill=0)
    c.setStrokeColorRGB(.55,.67,.95); c.setLineWidth(.8); c.line(x+1.5*mm,y-15*mm,x+CW-1.5*mm,y-15*mm)
    c.setFillColorRGB(.80,.80,.85); c.setFont('Helvetica',27)
    c.drawCentredString(x+CW/2,y-15*mm,ch)
c.setFillColorRGB(.45,.45,.5); c.setFont('Helvetica',7.5)
c.drawString(15*mm,12*mm,'Zeichen je Probe: %d. Raster: 12 Spalten x 8 Zeilen, Feld 15 x 25 mm (3 x 5 Karo-Kästchen), Grundlinie 15 mm unter der Feldoberkante.'%len(CHARS))
c.save(); print(len(CHARS))
