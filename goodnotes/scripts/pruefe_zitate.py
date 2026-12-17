#!/usr/bin/env python3
"""Prüft Zitate und Versangaben in den Antworten gegen den Originaltext (Quelle), bevor geschrieben wird.
Aufruf: python3 pruefe_zitate.py antworten.json quelle.txt
quelle.txt: der Originaltext, EIN VERS PRO ZEILE (Leerzeile = Strophenwechsel, zählt nicht als Vers), aus einer verlässlichen Quelle (Ausgabe/Text des Nutzers).
Geprüft wird jedes Zitat in „…“ (oder "…") in den Antworten: steht es im Text? In welchem Vers? Passt die Angabe direkt dahinter ((V. 4), (V. 4 f.), (V. 10–12))?
Außerdem: Versnummern, die es im Text gar nicht gibt. Ausgabe: OK / VERS FALSCH / NICHT GEFUNDEN / ÄHNLICH (Schreibweise?). Exit-Code 1, wenn etwas nicht stimmt."""
import sys,re,json,difflib
ant=json.load(open(sys.argv[1],encoding='utf8')); src=[l.rstrip('\n') for l in open(sys.argv[2],encoding='utf8') if l.strip()]
def norm(s):
    s=s.lower().replace('ß','ss').replace('ſ','s').replace('/',' ')
    s=re.sub(r"[^a-zäöüß0-9 ]",' ',s); return re.sub(r'\s+',' ',s).strip()
nl=[norm(l) for l in src]; N=len(src)
flat='';owner=[]
for i,l in enumerate(nl):
    for ch in l+' ': flat+=ch; owner.append(i+1)
QUOTE=re.compile(r'[„"“](.+?)[“”"]\s*(\(\s*V\.?\s*([^)]*)\))?')
def refrange(txt):
    out=[]
    for m in re.finditer(r'(\d+)\s*(?:[–-]\s*(\d+)|(ff?)\.)?',txt):
        a=int(m.group(1)); b=int(m.group(2)) if m.group(2) else (a+1 if m.group(3)=='f' else (a+2 if m.group(3)=='ff' else a)); out.append((a,b))
    return out
bad=0; total=0
for box in ant['boxen']:
    for k,t in box['punkte']:
        for m in QUOTE.finditer(t):
            q=norm(m.group(1)); 
            if len(q)<4: continue
            total+=1; pos=flat.find(q); shown=m.group(1)[:50]
            if pos>=0:
                lines=sorted(set(owner[pos:pos+len(q)])); ref=refrange(m.group(3)) if m.group(3) else []
                if not ref: print('OK (ohne Versangabe)  „%s“ steht in V. %s'%(shown,'–'.join(map(str,[lines[0],lines[-1]])) if len(lines)>1 else lines[0])); continue
                if any(a<=lines[0]<=b or a<=lines[-1]<=b for a,b in ref) or any(lines[0]<=a and b<=lines[-1] for a,b in ref): print('OK  „%s“ V. %s'%(shown,lines[0] if len(lines)==1 else '%d–%d'%(lines[0],lines[-1])))
                else: bad+=1; print('VERS FALSCH  „%s“ steht in V. %s, angegeben: V. %s'%(shown,lines[0] if len(lines)==1 else '%d–%d'%(lines[0],lines[-1]),m.group(3).strip()))
            else:
                best=max(range(N),key=lambda i:difflib.SequenceMatcher(None,q,nl[i]).ratio()) if N else 0
                r=max(difflib.SequenceMatcher(None,q,nl[i]).ratio() for i in range(N)) if N else 0
                if r>=0.8: print('ÄHNLICH (Schreibweise?)  „%s“ ~ V. %d: %s'%(shown,best+1,src[best])); bad+=1
                else: bad+=1; print('NICHT GEFUNDEN  „%s“ (nächster Treffer V. %d: %s)'%(shown,best+1,src[best][:50]))
        for m in re.finditer(r'V\.\s*([\d,\s–\-f.]+)',t):
            for a,b in refrange(m.group(1)):
                if a>N or b>N: bad+=1; print('VERS GIBT ES NICHT  V. %d–%d (Text hat %d Verse)'%(a,b,N))
print('Zitate geprüft:',total,'| Probleme:',bad); sys.exit(1 if bad else 0)
