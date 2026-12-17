#!/usr/bin/env python3
"""Schriftprobe-Vorlage (A4, Karo 5 mm). Aufruf: python3 vorlage.py [Seiten A=5] [Ausgabe=Schriftprobe-Vorlage.pdf] [Seiten B=3]
Seite A = 108 Hauptzeichen, Seite B = Ergänzungszeichen (Mathe/Physik, griechisch). Alles in EINER PDF: ausfüllen, als eine PDF exportieren, fertig.
Oben rechts: 1 Quadrat = Seite A, 2 Quadrate = Seite B (so erkennt hwlib.sheet_kind die Seite automatisch)."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from hwlib import V_CHARS as CHARS_A, V_CHARS_B as CHARS_B, V_CHARS_ALT
SEITEN=int(sys.argv[1]) if len(sys.argv)>1 else 5
AUS=sys.argv[2] if len(sys.argv)>2 else 'Schriftprobe-Vorlage.pdf'
SEITEN_B=int(sys.argv[3]) if len(sys.argv)>3 else 3
def dejavu():
    import matplotlib
    for p in ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',os.path.join(matplotlib.get_data_path(),'fonts/ttf/DejaVuSans.ttf')]:
        if os.path.exists(p): return p
    raise SystemExit('DejaVuSans.ttf nicht gefunden')
pdfmetrics.registerFont(TTFont('DejaVu',dejavu()))
COLS,ROWS=12,9; CW,CH=15*mm,25*mm; X0,Y0=15*mm,297*mm-45*mm   # Raster beginnt 9 Karo-Zeilen von oben
assert len(CHARS_A)<=COLS*ROWS and len(CHARS_B)<=COLS*ROWS
c=canvas.Canvas(AUS,pagesize=(210*mm,297*mm))
c.setTitle('Schriftprobe Vorlage')
def bogen(seite,von,B):
    CHARS=CHARS_B if B else CHARS_A
    c.setStrokeColorRGB(.84,.84,.84); c.setLineWidth(.25)
    for i in range(43): c.line(i*5*mm,0,i*5*mm,297*mm)
    for j in range(60): c.line(0,297*mm-j*5*mm,210*mm,297*mm-j*5*mm)
    c.setFillColorRGB(.35,.35,.4)    # Seitenmarke: 1 Quadrat = A, 2 Quadrate = B
    for q in range(2 if B else 1): c.rect((190+6*q)*mm,297*mm-13.5*mm,3.5*mm,3.5*mm,fill=1,stroke=0)
    c.setFillColorRGB(.1,.1,.15); c.setFont('Helvetica-Bold',15)
    c.drawString(15*mm,297*mm-17*mm,('Ergänzungszeichen Nr. %d von %d' if B else 'Schriftprobe Nr. %d von %d')%(seite,von))
    c.setFillColorRGB(.25,.25,.3)
    L=['Schreibe jedes Zeichen einzeln und unverbunden in sein Feld, mit dem Fuß auf die blaue Linie, so wie du normalerweise schreibst.',
     'Buchstaben mit Unterlänge (g j p q y) und Ziffern dürfen unter die Linie ragen. Das hellgraue Zeichen im Feld hat die richtige Größe und Lage: Fahre es nach, in deiner eigenen Schreibweise.',
     'In Goodnotes auf dieses PDF schreiben, alle %d Bögen und alle %d Ergänzungsseiten ausfüllen und das ganze Dokument als EINE PDF exportieren.'%(SEITEN,SEITEN_B)]
    c.setFont('Helvetica',7.6)
    for i,t in enumerate(L): c.drawString(15*mm,297*mm-(24+i*4.6)*mm,t)
    for n,ch in enumerate(CHARS):
        r,k=divmod(n,COLS); x=X0+k*CW; y=Y0-r*CH   # y = Oberkante der Zelle
        c.setStrokeColorRGB(.72,.76,.86); c.setLineWidth(.4); c.rect(x,y-CH,CW,CH,fill=0)
        c.setStrokeColorRGB(.55,.67,.95); c.setLineWidth(.8); c.line(x+1.5*mm,y-15*mm,x+CW-1.5*mm,y-15*mm)
        c.setFillColorRGB(.80,.80,.85)
        c.setFont('Helvetica' if ch in V_CHARS_ALT else 'DejaVu',27)
        c.drawCentredString(x+CW/2,y-15*mm,ch)
    c.setFillColorRGB(.45,.45,.5); c.setFont('Helvetica',7.5)
    c.drawString(15*mm,12*mm,'Zeichen je Probe: %d. Raster: 12 Spalten x 9 Zeilen, Feld 15 x 25 mm (3 x 5 Karo-Kästchen), Grundlinie 15 mm unter der Feldoberkante.'%len(CHARS))
    c.showPage()
for q in range(1,SEITEN+1): bogen(q,SEITEN,False)
for q in range(1,SEITEN_B+1): bogen(q,SEITEN_B,True)
c.save(); print(len(CHARS_A),'+',len(CHARS_B),'Zeichen,',SEITEN,'+',SEITEN_B,'Seiten ->',AUS)
