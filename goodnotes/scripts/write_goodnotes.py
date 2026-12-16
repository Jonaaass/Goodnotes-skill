#!/usr/bin/env python3
"""Text -> .goodnotes-Datei mit Handschrift als echten Strichen (Goodnotes 6), mehrere Karoseiten.
Aufruf: python3 write_goodnotes.py inhalt.txt ausgabe.goodnotes --vorlage p1.png p2.png ... [--alt sample.jpg] [--xh 3.0] [--seed 1] [--pen 2.334]
Inhaltsformat wie bei write_handschrift.py. Benötigt: pip install lz4 --break-system-packages"""
import sys,os,argparse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hwlib import *
from gnrec import Rec
import gnwrite
ap=argparse.ArgumentParser(); ap.add_argument('inhalt'); ap.add_argument('aus')
ap.add_argument('--vorlage',nargs='*',default=[]); ap.add_argument('--alt',nargs='*',default=[])
ap.add_argument('--xh',type=float,default=3.0); ap.add_argument('--pen',type=float,default=2.334,help='Strichbreite in Goodnotes-Einheiten (Original-Pencil 2.334)')
ap.add_argument('--seed',type=int,default=1)
ap.add_argument('--template',default=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','leere-karoseite.goodnotes'))
a=ap.parse_args()
sets=[load_vorlage_sheet(p,os.path.basename(p)) for p in a.vorlage]
if a.alt:
    import legacy_sample
    sets+=[legacy_sample.build(p,os.path.basename(p)) for p in a.alt]
assert sets,'keine Proben angegeben'
txt=open(a.inhalt,encoding='utf8').read()
allc=set().union(*[set(f.g) for f in sets])|{' ','\n','#'}
bad=sorted(set(txt)-allc-set('-'))
if bad: print('WARNUNG fehlende Zeichen:',bad); sys.exit(1)
d=Rec(Writer(sets,xh_mm=a.xh,seed=a.seed))
for line in txt.split('\n'):
    if line.startswith('## '): d.H2(line[3:])
    elif line.startswith('# '): d.H1(line[2:])
    elif line.startswith('- '): d.B(line[2:])
    elif line.strip()=='': d.gap(1)
    else: d.put(line.strip())
gnwrite.write_goodnotes_multi(a.template,a.aus,d.pages,width=a.pen)
print('fertig',a.aus,'Seiten:',len(d.pages),'Striche:',sum(len(p) for p in d.pages),'Proben:',[f.name for f in sets])
