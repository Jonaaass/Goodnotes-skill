#!/usr/bin/env python3
"""Text -> Handschrift als scharfes Vektor-PDF (DIN A4, Karo 5 mm), Zeichen zufällig aus mehreren Proben.
Aufruf:  python3 write_handschrift.py inhalt.txt ausgabe.pdf --vorlage probe1.png probe2.png --alt altprobe.jpg [--xh 4.0] [--pen 0.5] [--seed 1]
Inhalt: '# ' Überschrift (unterstrichen), '## ' Zwischenüberschrift, '- ' Aufzählung, leere Zeile = Abstand, sonst Absatz.
Proben: --vorlage = Goodnotes-Export (PNG, ganze A4-Seite) der ausgefüllten Schriftprobe-Vorlage; --alt = alte freie Probe (JPG)."""
import sys,os,argparse,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hwlib import *
ap=argparse.ArgumentParser(); ap.add_argument('inhalt'); ap.add_argument('aus')
ap.add_argument('--vorlage',nargs='*',default=[]); ap.add_argument('--proben',nargs='*',default=[],help='PDF (alle Seiten), Bild oder fertige Glyphen-JSON'); ap.add_argument('--alt',nargs='*',default=[])
ap.add_argument('--xh',type=float,default=4.0,help='x-Höhe in mm. Standard 4,0 (Wunsch des Nutzers: Schrift immer 4 mm)'); ap.add_argument('--pen',type=float,default=0.5)
ap.add_argument('--seed',type=int,default=None); ap.add_argument('--no-karo',action='store_true')
a=ap.parse_args()
sets=[load_vorlage_sheet(p,os.path.basename(p)) for p in a.vorlage]
import glyphcache
sets+=[s for p in a.proben for s in glyphcache.load_any(p)]
if a.alt:
    import legacy_sample
    sets+= [legacy_sample.build(p,os.path.basename(p)) for p in a.alt]
assert sets,'keine Proben angegeben'
# Zeichen prüfen
txt=open(a.inhalt,encoding='utf8').read()
allc=set().union(*[set(f.g) for f in sets])
bad=sorted(needed_chars(txt)-allc-set('-'))
if bad: print('WARNUNG fehlende Zeichen:',bad); sys.exit(1)
d=Doc(a.aus,Writer(sets,xh_mm=a.xh,pen_mm=a.pen,seed=a.seed),karo=not a.no_karo)
for line in txt.split('\n'):
    if line.startswith('## '): d.H2(line[3:])
    elif line.startswith('# '): d.H1(line[2:])
    elif line.startswith('- '): d.B(line[2:])
    elif line.strip()=='' : d.gap(1)
    else: d.put(line.strip())
d.save(); print('fertig',a.aus,'Proben:',[f.name for f in sets])
