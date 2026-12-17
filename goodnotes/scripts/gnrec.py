import sys,math,pickle,numpy as np; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hwlib import *; from gnpage import strokes_of, MM
class Rec(Doc):
    """Wie Doc, nimmt aber Striche statt PDF auf. Grundlinien werden auf das 5,644-mm-Karo der Goodnotes-Vorlage gelegt."""
    PITCH=16*25.4/72
    LK=5.0/PITCH   # Anhebungen in mm bleiben echte mm (ymap streckt Zeilenwerte)
    def __init__(s,writer):
        s.w=writer; s.karo=False; s.pages=[]; s.LS=1.5*writer.xh_mm/40.0; s.WS=28*writer.xh_mm/40.0
        s.X0,s.X1,s.MAXROW=10.0,200.0,49; s.new(first=True)
    def new(s,first=False): s.pages.append([]); s.row=3
    def ymap(s,y): return y*s.PITCH/5.0-s.PITCH+5.46
    def glyph(s,ch,x,yb,size):
        w=s.w; f=w.pick(ch); G=f.g[ch]; k=w.mmpp(f)*size*w.rng.uniform(.96,1.04)
        ang=math.radians(w.rng.uniform(-2.5,2.5)); ca,sa=math.cos(ang),math.sin(ang)
        yb=s.ymap(yb)+w.rng.uniform(-.12,.12)
        for p in strokes_of(f,ch):
            X=p[:,0]*k; Y=(p[:,1]-G.base)*k
            xr=X*ca+Y*sa; yr=-X*sa+Y*ca
            s.pages[-1].append([((x+a)*MM,(yb+b)*MM) for a,b in zip(xr,yr)])
        return G.w*w.mmpp(f)*size
    def line(s,x0,y0,x1,y1):
        r=s.w.rng; n=max(2,int(math.hypot(x1-x0,y1-y0)/6)+1)
        s.pages[-1].append([((x0+(x1-x0)*i/n)*MM,(s.ymap(y0+(y1-y0)*i/n)+(r.uniform(-.1,.1) if 0<i<n else 0))*MM) for i in range(n+1)])
    def underline(s,x0,x1,yb):
        r=s.w.rng; n=max(2,int((x1-x0)/8)); yb=s.ymap(yb)
        s.pages[-1].append([((x0+(x1-x0)*i/n)*MM,(yb+1.4+r.uniform(-.12,.12)+0.3*i/n)*MM) for i in range(n+1)])
