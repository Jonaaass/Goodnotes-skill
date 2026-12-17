#!/usr/bin/env python3
"""Bögen einmal auswerten und als JSON ablegen. Aufruf: python3 build_sets.py bogen.pdf [mehr.pdf/png ...] --out schrift-glyphen.json
Danach schreiben write_goodnotes.py / write_handschrift.py direkt mit --proben schrift-glyphen.json (ohne Rastern und Ausschneiden)."""
import sys,os,argparse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import glyphcache
ap=argparse.ArgumentParser(); ap.add_argument('quellen',nargs='+'); ap.add_argument('--out',default='schrift-glyphen.json'); a=ap.parse_args()
sets=[s for q in a.quellen for s in glyphcache.load_any(q)]
glyphcache.save_json(sets,a.out)
print('gespeichert',a.out,'| Bögen:',len(sets),'| Zeichen pro Bogen:',[len(s.g) for s in sets])
allc=set().union(*[set(s.g) for s in sets]); from hwlib import V_CHARS, V_CHARS_B
fehl=[c for c in V_CHARS+V_CHARS_B if c not in allc]
print('fehlende Zeichen in allen Bögen:',''.join(fehl) or 'keine')
