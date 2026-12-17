#!/usr/bin/env python3
"""Arbeitsblatt-PDF + Antworten (JSON) -> .goodnotes mit dem Blatt als PDF-Hintergrund und Handschrift als echten Strichen.
Aufruf: python3 write_arbeitsblatt.py blatt.pdf antworten.json ausgabe.goodnotes --proben Handschrift-Glyphen.json [--pen 2.0] [--xh-max 3.0] [--seed 7] [--vorschau vorschau.pdf]
antworten.json: {"boxen":[{"seite":1,"rect":[x0,y0,x1,y1],"punkte":[["-","Stichpunkt"],["","Absatz"]]}]}
  seite 1-basiert; rect in PDF-pt, Ursprung oben links (so liefert es pdfplumber: x0, top, x1, bottom der Feldrahmen).
  "-" = Aufzählungsstrich, "" = Absatz. Nur Zeichen aus den Proben erlaubt (kein '…', kein '’').
WICHTIG (siehe SKILL.md, Abschnitt 3): Jedes Blatt bekommt NEUE IDs (Anhang, Datei, Vorlage); die Karo-Vorlage (Name '..._a4_1_2 - White')
wird NICHT verwendet, sonst zeigt Goodnotes das Karo statt des Blatts. Vorlagen-/Anhang-Events stammen aus assets/pdf-import-events.bin
(Export eines in Goodnotes importierten PDFs). Pro PDF-Seite ein eigener Anhang mit Einzelseiten-PDF."""
import sys,os,io,re,json,math,uuid,random,struct,hashlib,zipfile,argparse,subprocess,tempfile
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from hwlib import *
from gnrec import Rec
import gnwrite as G, glyphcache
from gnwrite import _events,_parse,_enc,varint,f_len,f_var
from pypdf import PdfReader,PdfWriter
ap=argparse.ArgumentParser(); ap.add_argument('pdf'); ap.add_argument('antworten'); ap.add_argument('aus')
ap.add_argument('--proben',nargs='+',required=True); ap.add_argument('--pen',type=float,default=2.0)
ap.add_argument('--xh-max',type=float,default=3.0); ap.add_argument('--vorschau',help='Präfix: schreibt <Präfix>-1.png, -2.png … (Striche über dem Blatt, Felder rot gestrichelt)'); ap.add_argument('--nur-vorschau',action='store_true',help='nach der Vorschau beenden, keine .goodnotes-Datei bauen'); ap.add_argument('--seed',type=int,default=7)
ap.add_argument('--template',default=os.path.join(HERE,'..','assets','leere-karoseite.goodnotes'))
ap.add_argument('--ref',default=os.path.join(HERE,'..','assets','pdf-import-events.bin'))
a=ap.parse_args()
PT=25.4/72
sets=[s for p in a.proben for s in glyphcache.load_any(p)]; allc=set().union(*[set(f.g) for f in sets])
spec=json.load(open(a.antworten,encoding='utf8'))['boxen']
src=PdfReader(a.pdf); NP=len(src.pages)
bad=set()
for b in spec:
    for k,t in b['punkte']: bad|=needed_chars(protect(t))-allc-set('-')
if bad: print('FEHLENDE ZEICHEN:',sorted(bad)); sys.exit(1)
def fits(xh,pg):
    w=Writer(sets,xh_mm=xh,pen_mm=0.33,seed=1); d=Doc(os.path.join(tempfile.gettempdir(),'_dry.pdf'),w,karo=False); P=xh*2.45
    for b in spec:
        if b['seite']-1!=pg: continue
        x0,y0,x1,y1=b['rect']; X0=x0*PT+2.5; X1=x1*PT-2.5; n=0; ind=3.5
        for k,t in b['punkte']:
            ls=d.wrap(protect(t),X1-X0-(ind if k else 0),1.0); n+=len(ls)+(0 if k else 0.5)
        if 1.9*xh+(n-1)*P+2.0>(y1-y0)*PT-4.0: return False
    return True
XH={}
for pg in range(NP):
    xh=a.xh_max
    while xh>1.6 and not fits(xh,pg): xh=round(xh-0.1,2)
    XH[pg]=xh; print('Seite',pg+1,'x-Höhe',xh,'mm',('(ZU KLEIN, Text kürzen)' if xh<1.8 else ''))
BOXREC=[]
class Rec2(Rec):
    def ymap(s,y): return y
w=Writer(sets,xh_mm=XH[0],pen_mm=0.33,seed=a.seed); d=Rec2(w)
for pg in range(NP):
    if pg>0: d.new()
    xh=XH[pg]; P=xh*2.45; w.xh_mm=xh; d.LS=1.5*xh/40.0; d.WS=28*xh/40.0
    for b in spec:
        if b['seite']-1!=pg: continue
        x0,y0,x1,y1=b['rect']; X0=x0*PT+2.5; X1=x1*PT-2.5; ind=3.5; yb=y0*PT+1.9*xh+1.2; n0=len(d.pages[-1])
        for k,t in b['punkte']:
            for i,l in enumerate(d.wrap(protect(t),X1-X0-(ind if k else 0),1.0)):
                xe=X0+(ind if k else 0)
                if k and i==0: d.glyph('-',X0+.2,yb,1.0)
                for j,wd in enumerate(l): xe=d.word(wd,xe,yb,1.0)+(d.WS if j<len(l)-1 else 0)
                yb+=P
            if not k: yb+=P*0.5
        BOXREC.append((pg,b,n0,len(d.pages[-1])))
pages=d.pages; print('Striche je Seite',[len(p) for p in pages])
# Überlauf-Prüfung: liegen alle Striche eines Felds innerhalb seines Rahmens?
UN=G.UNIT; over=0
for pg,b,n0,n1 in BOXREC:
    pts=[p for st in pages[pg][n0:n1] for p in st]
    if not pts: continue
    x0,y0,x1,y1=b['rect']; mx=max(p[0] for p in pts); my=max(p[1] for p in pts); ix=min(p[0] for p in pts); iy=min(p[1] for p in pts)
    if mx>x1*UN-1 or my>y1*UN-1 or ix<x0*UN+1 or iy<y0*UN+1: over+=1; print('ÜBERLAUF in Feld %s (Seite %d): Text kürzen oder kleiner schreiben'%(b.get('id',b.get('label','?')),pg+1))
print('Überlauf-Prüfung:','alle Felder passen' if not over else '%d Feld(er) laufen über'%over)
# Vorschau: Striche über dem gerenderten Blatt
if a.vorschau:      # schnell mit PIL (ein Zeichenaufruf je Strich), 2-fach überabgetastet und verkleinert
    from PIL import Image,ImageDraw
    tmpd=tempfile.mkdtemp(); subprocess.run(['pdftoppm','-r','220','-png',a.pdf,os.path.join(tmpd,'s')],check=True)
    pngs=sorted(f for f in os.listdir(tmpd) if f.endswith('.png'))
    for pg,fn in enumerate(pngs):
        im=Image.open(os.path.join(tmpd,fn)).convert('RGB'); k=im.width/(float(src.pages[pg].mediabox.width)*UN); dr=ImageDraw.Draw(im)
        for b in spec:
            if b['seite']-1==pg:
                x0,y0,x1,y1=[v*UN*k for v in b['rect']]; dr.rectangle([x0,y0,x1,y1],outline=(235,120,120),width=1)
        for st in pages[pg]: dr.line([(x*k,y*k) for x,y in st] if len(st)>1 else [(st[0][0]*k,st[0][1]*k)]*2,fill=(28,28,48),width=2,joint='curve')
        out='%s-%d.png'%(a.vorschau,pg+1); im.resize((im.width//2,im.height//2),Image.LANCZOS).save(out); print('Vorschau:',out)
if a.nur_vorschau: sys.exit(0)
# 1) Karo-Grundgerüst mit Strichen für alle Seiten
stage=os.path.join(tempfile.gettempdir(),'_stage.goodnotes')
G.write_goodnotes_multi(a.template,stage,pages,width=a.pen,seed=a.seed)
# 2) Hintergründe: je PDF-Seite ein Anhang + eine Vorlage, mit NEUEN IDs, im Import-Format von Goodnotes
pdfs=[]; sizes=[]
for p in src.pages:
    wr=PdfWriter(); wr.add_page(p); b=io.BytesIO(); wr.write(b); pdfs.append(b.getvalue())
    sizes.append((float(p.mediabox.width)*G.UNIT,float(p.mediabox.height)*G.UNIT))
zin=zipfile.ZipFile(stage); names=[n for n in zin.namelist() if not n.endswith('/')]
ev=_events(zin.read('index.events.pb')); ref=_events(open(a.ref,'rb').read())
typ=lambda m:_parse(m)[1][0]
UU=re.compile(rb'[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}')
r6=[m for m in ref if typ(m)==6][0]; r2=[m for m in ref if typ(m)==2][0]
u6=UU.findall(r6); RATT,RFIL,RDOC=u6[0],u6[2],u6[3]; RTPL=UU.findall(r2)[0]   # Anhang, Datei, Dokument, Vorlage im Referenz-Export

i6=[i for i,m in enumerate(ev) if typ(m)==6][0]; i2=[i for i,m in enumerate(ev) if typ(m)==2][0]
s6=UU.findall(ev[i6]); att1=s6[0]; DOC=[u for u in s6 if u!=att1][0]; tpl1=UU.findall(ev[i2])[0]
rng=random.Random(a.seed+99991)   # anderer Strom als write_goodnotes_multi, sonst kollidieren IDs
newu=lambda:str(uuid.UUID(int=rng.getrandbits(128),version=4)).upper().encode()
def v5(t): return str(uuid.uuid5(uuid.NAMESPACE_OID,t)).upper().encode()
def set_size(m,n):
    out=[]
    for f,wt,v in _parse(m):
        if f==6: v=_enc([(x,y,n if x==5 else z) for x,y,z in _parse(v)])
        out.append((f,wt,v))
    return _enc(out)
def set_dims(m,wu,hu):
    out=[]
    for f,wt,v in _parse(m):
        if f==2: v=_enc([(x,y,(_enc([(1,5,struct.pack('<f',wu)),(2,5,struct.pack('<f',hu))]) if x==8 else z)) for x,y,z in _parse(v)])
        out.append((f,wt,v))
    return _enc(out)
def fresh_evuuid(m,doc,known):      # Event-UUID (letzte UUID im Event, nicht Dokument/Anhang/Vorlage) erneuern
    ids=[u for u in UU.findall(m) if u not in known]
    for u in set(ids): m=m.replace(u,newu())
    return m
A=[];F=[];T=[];new_ev=[]
for k,(pdf,(wu,hu)) in enumerate(zip(pdfs,sizes)):
    h=hashlib.sha256(pdf).hexdigest(); att=v5('att%d%s'%(k,h)); fil=newu(); tpl=v5('tpl%d%s'%(k,h)); A.append(att);F.append(fil);T.append(tpl)
    m6=set_size(r6,len(pdf)).replace(RDOC,DOC).replace(RATT,att).replace(RFIL,fil)
    m6=fresh_evuuid(m6,DOC,{DOC,att,fil})
    m2=set_dims(r2,wu,hu).replace(RDOC,DOC).replace(RATT,att).replace(RTPL,tpl)
    m2=fresh_evuuid(m2,DOC,{DOC,att,tpl})
    new_ev+=[m6,m2]
i54=[i for i,m in enumerate(ev) if typ(m)==54]; assert len(i54)==NP,(len(i54),NP)
for k,i in enumerate(i54): ev[i]=ev[i].replace(tpl1,T[k])
for i,m in enumerate(ev):
    if att1 in m and typ(m) not in (6,2): ev[i]=m.replace(att1,A[0])
ev=[m for i,m in enumerate(ev) if i not in (i6,i2)]
pos=[i for i,m in enumerate(ev) if typ(m)==54][0]; ev[pos:pos]=new_ev
def split(b):
    o=[];i=0
    while i<len(b):
        L,j=G._rv(b,i); o.append(b[j:j+L]); i=j+L
    return o
isr=b''.join(varint(len(e))+e for e in split(zin.read('index.search.pb')) if att1 not in e); ia=b''
for att,fil in zip(A,F):
    e=f_len(1,att)+f_len(2,b'attachments/'+fil); ia+=varint(len(e))+e
    e=f_len(1,att)+f_len(2,b'search/'+att)+f_var(3,1); isr+=varint(len(e))+e
tmp=tempfile.mkdtemp(); open(os.path.join(tmp,'p.pdf'),'wb').write(pdfs[0])
subprocess.run(['pdftoppm','-jpeg','-scale-to','300','-singlefile',os.path.join(tmp,'p.pdf'),os.path.join(tmp,'t')],check=True)
thumb=open(os.path.join(tmp,'t.jpg'),'rb').read()
zo=zipfile.ZipFile(a.aus,'w',zipfile.ZIP_DEFLATED)
for n in names:
    if n.endswith(att1.decode()): continue
    dta=zin.read(n)
    if n=='index.events.pb': dta=b''.join(varint(len(m))+m for m in ev)
    elif n=='index.attachments.pb': dta=ia
    elif n=='index.search.pb': dta=isr
    elif n=='thumbnail.jpg': dta=thumb
    zo.writestr(n,dta)
for att,fil,pdf in zip(A,F,pdfs):
    zo.writestr('attachments/'+fil.decode(),pdf); zo.writestr('search/'+att.decode(),bytes.fromhex('0410011a00'))
zo.close()
assert zipfile.ZipFile(a.aus).testzip() is None
print('fertig',a.aus,'Seiten:',NP,'neue Anhang-IDs:',[x.decode() for x in A])
