#!/usr/bin/env python3
"""Findet die leeren Antwortfelder (Tabellenzellen, Kästen) in einem Arbeitsblatt-PDF und schreibt ein Gerüst für write_arbeitsblatt.py.
Aufruf: python3 felder_erkennen.py blatt.pdf [--aus antworten-geruest.json]
Ausgabe: Liste der Felder je Seite (Rahmen in pt, Ursprung oben links) mit Beschriftung (Zelle links vom Feld oder Text darüber),
ungefährer Kapazität, und Aufgaben (1.) 2.) ...), zu denen KEIN Feld gefunden wurde (dort beim Nutzer nachfragen, wo die Antwort hin soll).
Das Gerüst enthält je Feld "label" und leere "punkte": die Antworten trägt Claude dort ein. Benötigt pdfplumber."""
import sys,re,json,argparse,itertools
import pdfplumber
ap=argparse.ArgumentParser(); ap.add_argument('pdf'); ap.add_argument('--aus'); ap.add_argument('--toleranz',type=float,default=2.0)
a=ap.parse_args(); TOL=a.toleranz; MM=25.4/72

def lines_of(page):
    H=[];V=[]
    for e in page.edges:
        if e['orientation']=='h' and e['x1']-e['x0']>=3: H.append([round((e['top']+e['bottom'])/2,1),e['x0'],e['x1']])
        elif e['orientation']=='v' and e['bottom']-e['top']>=3: V.append([round((e['x0']+e['x1'])/2,1),e['top'],e['bottom']])
    return merge(H),merge(V)
def merge(L):
    """Linien auf gleicher Höhe/Spalte (Toleranz) zu durchgehenden Segmenten vereinigen."""
    L=sorted(L); out=[]
    for pos,s,e in L:
        for o in out:
            if abs(o[0]-pos)<=TOL and s<=o[2]+TOL and e>=o[1]-TOL:
                o[1]=min(o[1],s); o[2]=max(o[2],e); break
        else: out.append([pos,s,e])
    return out
def covered(lines,pos,s,e):
    """Ist die Strecke s..e auf Position pos durch Linien (fast) lückenlos belegt?"""
    segs=sorted((l[1],l[2]) for l in lines if abs(l[0]-pos)<=TOL)
    cur=s
    for x0,x1 in segs:
        if x0<=cur+TOL: cur=max(cur,x1)
    return cur>=e-TOL
def cells(page):
    H,V=lines_of(page); xs=sorted({round(v[0]) for v in V}); ys=sorted({round(h[0]) for h in H}); out=[]
    ux=[]; 
    for x in xs:
        if not ux or x-ux[-1]>TOL: ux.append(x)
    uy=[]
    for y in ys:
        if not uy or y-uy[-1]>TOL: uy.append(y)
    for xa,xb in itertools.combinations(ux,2):
        for ya,yb in itertools.combinations(uy,2):
            if xb-xa<20 or yb-ya<14: continue
            if not(covered(H,ya,xa,xb) and covered(H,yb,xa,xb) and covered(V,xa,ya,yb) and covered(V,xb,ya,yb)): continue
            # minimal: keine durchgehende Linie im Inneren
            inner=any(ya+TOL<h[0]<yb-TOL and h[1]<=xa+TOL*2 and h[2]>=xb-TOL*2 for h in H) or any(xa+TOL<v[0]<xb-TOL and v[1]<=ya+TOL*2 and v[2]>=yb-TOL*2 for v in V)
            if not inner: out.append((xa,ya,xb,yb))
    return out
def words_in(words,r,pad=1.5):
    x0,y0,x1,y1=r
    return [w for w in words if w['x0']>=x0-pad and w['x1']<=x1+pad and w['top']>=y0-pad and w['bottom']<=y1+pad]
def text_of(ws):
    ws=sorted(ws,key=lambda w:(round(w['top']/4),w['x0'])); return ' '.join(w['text'] for w in ws)
res=[];aufgaben=[]
with pdfplumber.open(a.pdf) as pdf:
    for pn,page in enumerate(pdf.pages,1):
        words=page.extract_words(); cs=cells(page); felder=[]
        for c in cs:
            if words_in(words,c): continue                      # Zelle mit Text = Beschriftung/Überschrift, kein Antwortfeld
            felder.append(c)
        felder.sort(key=lambda c:(c[1],c[0]))
        lab_last=None
        for k,c in enumerate(felder,1):
            x0,y0,x1,y1=c; label=None
            for d in cs:                                        # Beschriftung: Zelle links in derselben Zeile
                if abs(d[1]-y0)<=TOL and abs(d[3]-y1)<=TOL and abs(d[2]-x0)<=TOL:
                    t=text_of(words_in(words,d)); 
                    if t: label=t
            if not label:                                       # sonst Text direkt darüber (nicht in Zellen)
                above=[w for w in words if w['bottom']<=y0+1 and w['bottom']>=y0-70 and not any(words_in([w],d) for d in cs)]
                if above:
                    last=max(w['bottom'] for w in above); label=text_of([w for w in above if w['bottom']>=last-28])[:160]
                else: label=lab_last or ''
            lab_last=label
            wmm=(x1-x0)*MM; hmm=(y1-y0)*MM
            res.append({'id':'s%df%d'%(pn,k),'seite':pn,'rect':[x0,y0,x1,y1],'label':label,'breite_mm':round(wmm),'hoehe_mm':round(hmm),
                        'zeilen_bei_2mm':int((hmm-4)//(2.0*2.45)),'zeichen_bei_2mm':int(((hmm-4)//(2.0*2.45))*((wmm-5)/(2.0*0.8)))})
        for w in page.extract_text_lines():
            m=re.match(r'\s*(\d+)\s*[.)]\)?\s*(.*)',w['text'])
            if m and re.match(r'\s*\d+\.\)',w['text']): aufgaben.append({'seite':pn,'y':w['top'],'nr':m.group(1),'text':w['text'][:100]})
# Aufgaben ohne Feld: zwischen Aufgabe und nächster Aufgabe (seitenübergreifend) muss ein Feld liegen
allpos=sorted([(t['seite'],t['y']) for t in aufgaben]+[(10**6,0)])
ohne=[]
for i,t in enumerate(aufgaben):
    s0=(t['seite'],t['y']); nxt=[p for p in allpos if p>s0][0]
    if not any(s0<(f['seite'],f['rect'][1])<nxt for f in res): ohne.append('%s.) %s'%(t['nr'],t['text'][3:]))
print('Felder:',len(res))
for f in res: print(' %-6s S.%d  %3dx%3d mm  ~%d Zeilen / ~%d Zeichen bei 2 mm  | %s'%(f['id'],f['seite'],f['breite_mm'],f['hoehe_mm'],f['zeilen_bei_2mm'],f['zeichen_bei_2mm'],f['label'][:70]))
if ohne:
    print('AUFGABEN OHNE FELD (nachfragen, wo die Antwort hin soll):'); [print('  ',o) for o in ohne]
if a.aus:
    json.dump({'boxen':[{'id':f['id'],'label':f['label'],'seite':f['seite'],'rect':f['rect'],'punkte':[]} for f in res],'aufgaben_ohne_feld':ohne},open(a.aus,'w',encoding='utf8'),ensure_ascii=False,indent=1)
    print('Gerüst geschrieben:',a.aus)
