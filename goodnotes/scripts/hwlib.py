"""Handschrift-Bibliothek: Proben laden -> vektorisieren -> Vektor-PDF (A4, mm)."""
import numpy as np, cv2, random, math, pickle, re
from PIL import Image
from scipy import ndimage as nd
from skimage.morphology import skeletonize
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm

# ---------- Vorlage-Geometrie (mm), identisch zu vorlage.py ----------
V_CHARS=list("ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜ")+list("abcdefghijklmnopqrstuvwxyzäöüß")+list("0123456789")+list(".,:;-–()/%+=×?!€„“")
V_COLS,V_CW,V_CH,V_X0,V_TOP,V_BASE=12,15.0,25.0,15.0,45.0,15.0   # Zellenoberkante erste Zeile: 45 mm von oben

def alpha_of(gray): return np.clip((165-gray.astype(float))/110,0,1)

def vectorize(a8,res=1,scale=4,thr=110):
    """a8: Alpha-Maske uint8 -> Liste Konturen (N,2) in Maske-px/res. Scharfe Vektorkanten."""
    up=cv2.resize(a8,None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC)
    up=cv2.GaussianBlur(up,(0,0),scale*0.5)
    b=(up>thr).astype(np.uint8)*255
    cs,_=cv2.findContours(b,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
    out=[]
    for c in cs:
        if len(c)<4: continue
        c=cv2.approxPolyDP(c,1.0,True)[:,0,:].astype(float)
        if len(c)>=3: out.append((c+0.5)/(scale*res))
    return out

def pen_width_px(a8):
    m=a8>127
    sk=skeletonize(m)
    return m.sum()/max(1,sk.sum())

class Glyph:
    def __init__(s,ch,contours,w,base): s.ch,s.cs,s.w,s.base=ch,contours,w,base   # Einheit: Proben-px

class FontSet:
    """Eine Schriftprobe -> Glyphen + mm pro px + Strichbreite."""
    def __init__(s,name,glyphs,xh_px,pen_px):
        s.name,s.g,s.xh,s.pen=name,glyphs,xh_px,pen_px

def from_masks(name,masks,xh,thr=110):
    """masks: {ch:(alpha uint8, baseline_row, res)}"""
    g={}; pens=[]
    for ch,(a,b,res) in masks.items():
        cs=vectorize(a,res,thr=thr); g[ch]=Glyph(ch,cs,a.shape[1]/res,b/res)
        if res==1 and ch in 'aeomnrsuvwxzcABDEHKLMNRSTUVWXZ': pens.append(pen_width_px(a))
    # abgeleitete Zeichen aus Vektorkonturen
    def derive(src,sx,sy,dy):
        G=g[src]; cs=[np.c_[c[:,0]*sx, G.base+(c[:,1]-G.base)*sy] for c in G.cs]
        return Glyph('',cs,G.w*sx,G.base+dy)
    if 'O' in g and '0' not in g: g['0']=derive('O',.85,.85,0)
    if 'B' in g and 'ß' not in g:
        t=derive('B',1.05,1.05,0); t.cs=[c+np.array([0,5]) for c in t.cs]; g['ß']=t
    return FontSet(name,g,xh,float(np.median(pens)) if pens else 4.0)

def xheight_from(heights): return float(np.median(heights))

def load_vorlage_sheet(img_path,name,dpi=None):
    """Goodnotes-Export der ausgefüllten Vorlage (PDF->PNG oder Bild) -> FontSet. Zellenraster bekannt."""
    im=Image.open(img_path).convert('L'); W,H=im.size
    pxmm=W/210.0
    A=np.clip((205-np.array(im).astype(float))/165,0,1); masks={}; xhs=[]
    for n,ch in enumerate(V_CHARS):
        r,k=divmod(n,V_COLS)
        x0=(V_X0+k*V_CW-1.0)*pxmm; x1=(V_X0+(k+1)*V_CW+1.0)*pxmm
        y0=(V_TOP+r*V_CH-1.0)*pxmm; y1=(V_TOP+(r+1)*V_CH+1.0)*pxmm
        sub=A[int(y0):int(y1),int(x0):int(x1)].copy()
        ink=sub>0.5
        lab,n_=nd.label(nd.binary_dilation(ink,iterations=2))
        if n_==0: continue
        # nur Komponenten behalten, die >= 15 % der größten Fläche haben (Staub weg)
        sizes=nd.sum(ink,lab,range(1,n_+1)); keep=[i+1 for i,sz in enumerate(sizes) if sz>=0.04*max(sizes)]
        sub=sub*np.isin(lab,keep)
        ys,xs=np.where(sub>0.15)
        if len(xs)==0: continue
        cx0,cx1=max(0,xs.min()-2),xs.max()+3; cy0,cy1=max(0,ys.min()-2),min(sub.shape[0],ys.max()+3)
        crop=(sub[cy0:cy1,cx0:cx1]*255).astype(np.uint8)
        base=(V_BASE+1.0)*pxmm-cy0          # Grundlinie liegt 15 mm unter Feldoberkante (+1 mm Rand)
        masks[ch]=(crop,base,1)
        if ch in 'acemnou': xhs.append((ys.max()-ys.min()))
    return from_masks(name,masks,xheight_from(xhs) if xhs else 40.0,thr=85)

# ---------- Rendering ----------
W_MM,H_MM=210.0,297.0
class Writer:
    def __init__(s,sets,xh_mm=3.0,pen_mm=0.45,seed=None,color=(28/255,28/255,36/255)):
        s.sets=sets; s.xh_mm=xh_mm; s.pen_mm=pen_mm; s.color=color
        s.rng=random.Random(seed); s.last={}
    def pick(s,ch):
        c=[f for f in s.sets if ch in f.g]
        if len(c)>1:                       # nie zweimal dieselbe Probe hintereinander für dasselbe Zeichen
            c=[f for f in c if f is not s.last.get(ch)] or c
        f=s.rng.choice(c); s.last[ch]=f; return f
    def mmpp(s,f): return s.xh_mm/f.xh
    def width(s,ch,size=1.0):
        f=[f for f in s.sets if ch in f.g][0]; return f.g[ch].w*s.mmpp(f)*size
class Doc:
    def __init__(s,path,writer,karo=True):
        s.c=canvas.Canvas(path,pagesize=(W_MM*mm,H_MM*mm),pageCompression=1); s.c.setTitle('Handschrift'); s.w=writer; s.karo=karo
        s.LS=1.5*writer.xh_mm/40.0; s.WS=28*writer.xh_mm/40.0
        s.X0,s.X1,s.MAXROW=10.0,200.0,57; s.new(first=True)
    def new(s,first=False):
        if not first: s.c.showPage()
        s.row=3
        if s.karo:
            s.c.setStrokeColorRGB(.8,.8,.8); s.c.setLineWidth(.25)
            for i in range(43): s.c.line(i*5*mm,0,i*5*mm,H_MM*mm)
            for j in range(60): s.c.line(0,(H_MM-j*5)*mm,W_MM*mm,(H_MM-j*5)*mm)
    def adv(s,ch,size): return s.w.width(ch,size)+s.LS*size
    def wword(s,w,size): return sum(s.adv(c,size) for c in w)
    def glyph(s,ch,x,yb,size):
        w=s.w; f=w.pick(ch); G=f.g[ch]; k=w.mmpp(f)*size*w.rng.uniform(.96,1.04)
        ang=math.radians(w.rng.uniform(-2.5,2.5)); ca,sa=math.cos(ang),math.sin(ang)
        yb+=w.rng.uniform(-.12,.12)
        p=s.c.beginPath()
        for cn in G.cs:
            X=(cn[:,0])*k; Y=(cn[:,1]-G.base)*k            # relativ zu Grundlinie links, y nach unten
            xr=X*ca+Y*sa; yr=-X*sa+Y*ca
            px=(x+xr)*mm; py=(H_MM-(yb+yr))*mm
            p.moveTo(px[0],py[0])
            for a,b in zip(px[1:],py[1:]): p.lineTo(a,b)
            p.close()
        extra=max(0.0,w.pen_mm-f.pen*w.mmpp(f))*size**0.5
        s.c.setFillColorRGB(*w.color); s.c.setStrokeColorRGB(*w.color); s.c.setLineWidth(extra*mm); s.c.setLineJoin(1)
        s.c.drawPath(p,stroke=1 if extra>0.01 else 0,fill=1,fillMode=0)
        return G.w*w.mmpp(f)*size
    def word(s,wd,x,yb,size):
        for ch in wd: s.glyph(ch,x,yb,size); x+=s.adv(ch,size)
        return x
    def underline(s,x0,x1,yb):
        r=s.w.rng; n=max(2,int((x1-x0)/8)); pts=[(x0+(x1-x0)*i/n, yb+1.4+r.uniform(-.12,.12)+0.3*i/n) for i in range(n+1)]
        s.c.setStrokeColorRGB(*s.w.color); s.c.setLineWidth(s.w.pen_mm*1.1*mm); s.c.setLineCap(1)
        p=s.c.beginPath(); p.moveTo(pts[0][0]*mm,(H_MM-pts[0][1])*mm)
        for a,b in pts[1:]: p.lineTo(a*mm,(H_MM-b)*mm)
        s.c.drawPath(p,stroke=1,fill=0)
    def need(s,rows):
        if s.row+rows-2>s.MAXROW: s.new()
    def wrap(s,text,width,size):
        lines=[];cur=[];cw=0
        for w in text.split(' '):
            ww=s.wword(w,size); add=ww+(s.WS*size if cur else 0)
            if cur and cw+add>width*.985: lines.append(cur);cur=[w];cw=ww
            else: cur.append(w);cw+=add
        lines.append(cur); return lines
    def put(s,text,size=1.0,bullet=False,under=False,keep=0):
        x=s.X0; ind=5.0 if bullet else 0
        lines=s.wrap(text,s.X1-x-ind,size)
        s.need(2*len(lines)+2*keep if keep else (2*len(lines) if len(lines)<=2 else 4))
        for i,l in enumerate(lines):
            if s.row>s.MAXROW: s.new()
            yb=s.row*5.0
            if bullet and i==0: s.glyph('-',x+.3,yb,1.0)
            xe=x+ind
            for j,wd in enumerate(l): xe=s.word(wd,xe,yb,size)+(s.WS*size if j<len(l)-1 else 0)
            if under and i==len(lines)-1: s.underline(x+ind,xe-s.WS*size,yb)
            s.row+=2
    def gap(s,r=1): s.row+=r
    def H1(s,t):
        if s.row>3: s.gap(1)
        s.put(t,1.3,under=True,keep=2)
    def H2(s,t): s.put(t,1.1,keep=2)
    def B(s,t): s.put(t,1.0,bullet=True)
    def save(s): s.c.save()
