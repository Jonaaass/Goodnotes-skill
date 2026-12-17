"""Handschrift-Bibliothek: Proben laden -> vektorisieren -> Vektor-PDF (A4, mm)."""
import numpy as np, cv2, random, math, pickle, re
from PIL import Image
from scipy import ndimage as nd
from skimage.morphology import skeletonize
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm

# ---------- Vorlage-Geometrie (mm), identisch zu vorlage.py ----------
V_CHARS_ALT=list("ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜ")+list("abcdefghijklmnopqrstuvwxyzäöüß")+list("0123456789")+list(".,:;-–()/%+=×?!€„“")   # 87 Zeichen (alte Vorlage)
V_CHARS_NEU=list("'*|π≠≈≤≥<>·→[]{}√∞∈&°")   # 21 Zeichen, werden hinten angehängt: alte Bögen bleiben lesbar
V_CHARS=V_CHARS_ALT+V_CHARS_NEU                  # Seite A: 108 Zeichen
V_CHARS_B=list("±÷⇒⇔∫Σ∂∪∩∅∉⊂ℝℕℤℚ∀∃∧∨¬⊥∥∠≡")+list("Δαβγδεθλμνρστφ")+list("ωΩ∝≪≫∇Å‰")+list("ηψξχΦΓΘΛΠ")+list('~&"')   # Seite B: Ergänzungszeichen Mathe/Physik
V_CHARS_B=[c for i,c in enumerate(V_CHARS_B) if c not in V_CHARS_B[:i]]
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
        if res==1 and ch in 'aeomnrsuvwxzcABDEHKLMNRSTUVWXZαεσνω': pens.append(pen_width_px(a))
    # abgeleitete Zeichen aus Vektorkonturen
    def derive(src,sx,sy,dy):
        G=g[src]; cs=[np.c_[c[:,0]*sx, G.base+(c[:,1]-G.base)*sy] for c in G.cs]
        return Glyph('',cs,G.w*sx,G.base+dy)
    if 'O' in g and '0' not in g: g['0']=derive('O',.85,.85,0)
    if 'B' in g and 'ß' not in g:
        t=derive('B',1.05,1.05,0); t.cs=[c+np.array([0,5]) for c in t.cs]; g['ß']=t
    return FontSet(name,g,xh,float(np.median(pens)) if pens else 4.0)

def xheight_from(heights): return float(np.median(heights))

def sheet_kind(img_path):
    """'A' (Hauptseite) oder 'B' (Ergänzungszeichen) an den zwei Markierungsquadraten oben rechts; ohne Markierung (alte Bögen) 'A'."""
    im=np.array(Image.open(img_path).convert('L')).astype(float); pxmm=im.shape[1]/210.0
    def dark(xm,ym): r=int(1.2*pxmm); cx,cy=int(xm*pxmm),int(ym*pxmm); return im[cy-r:cy+r,cx-r:cx+r].mean()<150
    return 'B' if dark(190.0+1.75,10.0+1.75) and dark(196.0+1.75,10.0+1.75) else 'A'

def load_vorlage_sheet(img_path,name,dpi=None,chars=None):
    """Goodnotes-Export der ausgefüllten Vorlage (PDF->PNG oder Bild) -> FontSet. Zellenraster bekannt. Seite A/B wird erkannt."""
    if chars is None: chars=V_CHARS_B if sheet_kind(img_path)=='B' else V_CHARS
    im=Image.open(img_path).convert('L'); W,H=im.size
    pxmm=W/210.0
    A=np.clip((205-np.array(im).astype(float))/165,0,1); masks={}; xhs=[]
    for n,ch in enumerate(chars):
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
        if ch in 'acemnouαεσνω': xhs.append((ys.max()-ys.min()))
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
SUP=0.62; FR=0.78; NB='\u00a0'
CMDS={'bruch':2,'frac':2,'binom':2,'wurzel':1,'vek':1,'bar':1}
KIND={'bruch':'frac','frac':'frac','binom':'binom','wurzel':'sqrt','vek':'vec','bar':'bar'}
def _grp(w,i,o='{',c='}'):
    d=0; j=i
    while j<len(w):
        if w[j]==o: d+=1
        elif w[j]==c:
            d-=1
            if d==0: return w[i+1:j],j+1
        j+=1
    return w[i+1:],len(w)
def protect(t):
    """Leerzeichen innerhalb von Markup (\\bruch{..}{..}, ^(..), _(..)) schützen, damit der Zeilenumbruch sie nicht trennt."""
    out=[]; i=0; n=len(t)
    while i<n:
        c=t[i]
        m=re.match(r'\\([a-z]+)',t[i:]) if c=='\\' else None
        if m and m.group(1) in CMDS:
            name=m.group(1); j=i+m.end()
            if name=='wurzel' and j<n and t[j]=='[':
                e=t.find(']',j); j=n if e<0 else e+1
            for _k in range(CMDS[name]):
                if j<n and t[j]=='{': _a,j=_grp(t,j)
            out.append(t[i:j].replace(' ',NB)); i=j; continue
        if c in '^_' and i+1<n and t[i+1]=='(':
            _a,j=_grp(t,i+1,'(',')'); out.append(t[i:j].replace(' ',NB)); i=j; continue
        out.append(c); i+=1
    return ''.join(out)
_PC={}
def parse(w):
    """Wort -> Knoten: ('c',z) ('sup',k) ('sub',k) ('frac',Z,N) ('binom',n,k) ('sqrt',idx,k) ('bar',k) ('vec',k).
    Hochzahl x^2 x^-1 e^x e^(-2x); tiefgestellt x_0 x_(max); \\bruch{Z}{N}; \\binom{n}{k}; \\wurzel{x} \\wurzel[3]{x}; \\vek{AB}; \\bar{A}."""
    if w in _PC: return _PC[w]
    nodes=[]; i=0; n=len(w)
    while i<n:
        c=w[i]
        m=re.match(r'\\([a-z]+)',w[i:]) if c=='\\' else None
        if m and m.group(1) in CMDS:
            name=m.group(1); j=i+m.end(); idx=None
            if name=='wurzel' and j<n and w[j]=='[':
                e=w.find(']',j); e=n if e<0 else e; idx=parse(w[j+1:e]); j=e+1
            args=[]
            for _k in range(CMDS[name]):
                if j<n and w[j]=='{': a,j=_grp(w,j); args.append(parse(a))
                else: args.append([])
            kd=KIND[name]
            nodes.append(('sqrt',idx,args[0]) if kd=='sqrt' else (kd,args[0]) if kd in('bar','vec') else (kd,args[0],args[1])); i=j
        elif c in '^_':
            j=i+1
            if j>=n: break
            if w[j]=='(': tok,i=_grp(w,j,'(',')')
            else:
                mm=re.match(r'[-–+]?(\d+|[A-Za-zÄÖÜäöüßα-ωΑ-Ω])',w[j:]); tok=mm.group(0) if mm else w[j]; i=j+len(tok)
            nodes.append(('sup' if c=='^' else 'sub',parse(tok)))
        else: nodes.append(('c',c)); i+=1
    _PC[w]=nodes; return nodes
def is_tall(nodes):
    for n in nodes:
        if n[0] in('frac','binom'): return True
        if n[0] in('sup','sub','bar','vec') and is_tall(n[1]): return True
        if n[0]=='sqrt' and is_tall(n[2]): return True
    return False
def needed_chars(txt):
    """Alle Zeichen, die wirklich gezeichnet werden (Markup abgezogen)."""
    out=set()
    def walk(ns):
        for n in ns:
            t=n[0]
            if t=='c':
                if n[1]!=NB: out.add(n[1])
            elif t in('sup','sub','bar','vec'): walk(n[1])
            elif t in('frac','binom'): walk(n[1]); walk(n[2])
            elif t=='sqrt':
                out.add('√'); walk(n[2])
                if n[1]: walk(n[1])
            if t=='binom': out.update('()')
    for line in txt.split('\n'):
        if line.startswith('## '): line=line[3:]
        elif line.startswith('# '): line=line[2:]
        elif line.startswith('- '): line=line[2:]
        for w in protect(line).split(' '): walk(parse(w))
    return out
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
    LK=1.0
    def wword(s,w,size): return s.nw(parse(w),size)
    def X(s,size): return s.w.xh_mm*size
    def cw(s,ch,size): return s.WS*size if ch==NB else s.adv(ch,size)
    def gm(s,ch):
        """(Höhe über, Tiefe unter Grundlinie) des Zeichens in mm bei Größe 1"""
        d=s.__dict__.setdefault('_gm',{})
        if ch in d: return d[ch]
        fs=[f for f in s.w.sets if ch in f.g]; r=(0.0,0.0)
        if fs:
            f=fs[0]; G=f.g[ch]; ps=[c for c in G.cs] or list(getattr(G,'strokes',[]))
            if ps:
                ys=np.concatenate([p[:,1] for p in ps]); r=(float((G.base-ys.min())*s.w.mmpp(f)),float((ys.max()-G.base)*s.w.mmpp(f)))
        d[ch]=r; return r
    def hgt(s,nodes,size):
        X=s.X(size); h=0.0
        for n in nodes:
            t=n[0]
            if t=='c': v=s.gm(n[1])[0]*size
            elif t=='sup': v=1.0*X+s.hgt(n[1],size*SUP)
            elif t=='sub': v=s.hgt(n[1],size*SUP)-0.35*X
            elif t in('bar','vec'): v=s.hgt(n[1],size)+0.45*X
            elif t=='sqrt': v=s.hgt(n[2],size)+0.5*X
            else: v=0.85*X+s.hgt(n[1],size*FR)
            h=max(h,v)
        return h
    def nw(s,nodes,size): return sum(s.n1w(n,size) for n in nodes)
    def n1w(s,n,size):
        t=n[0]; X=s.X(size)
        if t=='c': return s.cw(n[1],size)
        if t in('sup','sub'): return s.nw(n[1],size*SUP)
        if t=='frac': return max(s.nw(n[1],size*FR),s.nw(n[2],size*FR))+0.5*X
        if t=='binom': return max(s.nw(n[1],size*.85),s.nw(n[2],size*.85))+2*s.adv('(',size*1.7)+0.3*X
        if t in('bar','vec'): return s.nw(n[1],size)
        if t=='sqrt': return s.adv('√',size)+s.nw(n[2],size)+0.2*X+(s.nw(n[1],size*.55)*.8 if n[1] else 0)
    def nd(s,nodes,x,yb,size):
        for n in nodes: x=s.n1d(n,x,yb,size)
        return x
    def up(s,yb,v): return yb-v*s.LK
    def n1d(s,n,x,yb,size):
        t=n[0]; X=s.X(size)
        if t=='c':
            if n[1]!=NB: s.glyph(n[1],x,yb,size)
            return x+s.cw(n[1],size)
        if t=='sup': return s.nd(n[1],x,s.up(yb,1.0*X),size*SUP)
        if t=='sub': return s.nd(n[1],x,s.up(yb,-0.35*X),size*SUP)
        if t=='frac':
            fs=size*FR; N,D=n[1],n[2]; wn,wd=s.nw(N,fs),s.nw(D,fs); w=max(wn,wd); pad=0.25*X; ax=0.55*X; hD=s.hgt(D,fs)
            s.nd(N,x+pad+(w-wn)/2,s.up(yb,ax+0.3*X),fs)
            s.nd(D,x+pad+(w-wd)/2,s.up(yb,ax-0.3*X-hD),fs)
            s.line(x+0.05*X,s.up(yb,ax),x+w+2*pad-0.05*X,s.up(yb,ax))
            return x+w+2*pad
        if t=='binom':
            fs=size*.85; N,K=n[1],n[2]; wn,wk=s.nw(N,fs),s.nw(K,fs); w=max(wn,wk); ax=0.55*X; hK=s.hgt(K,fs)
            h,d=s.gm('('); lift=ax-(h-d)/2*size*1.7; pw=s.adv('(',size*1.7)
            s.glyph('(',x,s.up(yb,lift),size*1.7); x+=pw+0.15*X
            s.nd(N,x+(w-wn)/2,s.up(yb,ax+0.15*X),fs); s.nd(K,x+(w-wk)/2,s.up(yb,ax-0.15*X-hK),fs); x+=w+0.15*X
            s.glyph(')',x,s.up(yb,lift),size*1.7); return x+pw
        if t=='sqrt':
            idx,inner=n[1],n[2]
            if idx: wi=s.nw(idx,size*.55); s.nd(idx,x,s.up(yb,s.gm('√')[0]*size*0.75),size*.55); x+=wi*.8
            rw=s.adv('√',size); s.glyph('√',x,yb,size); xi=x+rw; wi=s.nw(inner,size)
            yl=max(s.gm('√')[0]*size,s.hgt(inner,size)+0.2*X)
            s.nd(inner,xi,yb,size); s.line(x+rw*0.85,s.up(yb,yl),xi+wi+0.15*X,s.up(yb,yl)); return xi+wi+0.2*X
        if t in('bar','vec'):
            w=s.nw(n[1],size); yl=s.hgt(n[1],size)+0.3*X
            s.nd(n[1],x,yb,size)
            if t=='bar': s.line(x,s.up(yb,yl),x+w-0.1*X,s.up(yb,yl))
            else:
                s.line(x+0.1*X,s.up(yb,yl),x+w,s.up(yb,yl)); s.line(x+w-0.5*X,s.up(yb,yl+0.3*X),x+w,s.up(yb,yl)); s.line(x+w-0.5*X,s.up(yb,yl-0.3*X),x+w,s.up(yb,yl))
            return x+w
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
    def word(s,wd,x,yb,size): return s.nd(parse(wd),x,yb,size)
    def line(s,x0,y0,x1,y1):
        r=s.w.rng; n=max(2,int(math.hypot(x1-x0,y1-y0)/6)+1)
        pts=[(x0+(x1-x0)*i/n,y0+(y1-y0)*i/n+(r.uniform(-.1,.1) if 0<i<n else 0)) for i in range(n+1)]
        s.c.setStrokeColorRGB(*s.w.color); s.c.setLineWidth(s.w.pen_mm*mm); s.c.setLineCap(1); s.c.setLineJoin(1)
        p=s.c.beginPath(); p.moveTo(pts[0][0]*mm,(H_MM-pts[0][1])*mm)
        for a,b in pts[1:]: p.lineTo(a*mm,(H_MM-b)*mm)
        s.c.drawPath(p,stroke=1,fill=0)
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
        text=protect(text)
        lines=s.wrap(text,s.X1-x-ind,size)
        tl=[any(is_tall(parse(wd)) for wd in l) for l in lines]; ex=2*sum(tl)
        s.need(2*len(lines)+ex+2*keep if keep else (2*len(lines)+ex if len(lines)<=2 else 4+(2 if any(tl[:2]) else 0)))
        for i,l in enumerate(lines):
            if s.row>s.MAXROW: s.new()
            if tl[i]: s.row+=1
            yb=s.row*5.0
            if bullet and i==0: s.glyph('-',x+.3,yb,1.0)
            xe=x+ind
            for j,wd in enumerate(l): xe=s.word(wd,xe,yb,size)+(s.WS*size if j<len(l)-1 else 0)
            if under and i==len(lines)-1: s.underline(x+ind,xe-s.WS*size,yb)
            s.row+=2
            if tl[i]: s.row+=1
    def gap(s,r=1): s.row+=r
    def H1(s,t):
        if s.row>3: s.gap(1)
        s.put(t,1.3,under=True,keep=2)
    def H2(s,t): s.put(t,1.1,keep=2)
    def B(s,t): s.put(t,1.0,bullet=True)
    def save(s): s.c.save()
