"""Goodnotes-6-Dokument (.goodnotes, ZIP) mit echten Strichen erzeugen. Vorlage: eine in Goodnotes erzeugte 1-Seiten-Datei (Karo A4).
Reverse-engineered aus einer Beispieldatei: notes/<seite> = Folge von (Kopf-Nachricht, Strich-Nachricht), jeweils mit Längenpräfix.
Strich = Startpunkt + k quadratische Bézier-Segmente (Kontrollpunkt, Endpunkt); Einheit = PDF-pt * 29.3333/16 (1.8333)."""
import struct, zipfile, random, uuid, io
import lz4.block
UNIT=29.33333396911621/16     # Seiteneinheiten pro PDF-pt (A4 595.28pt -> 1091.35)
SCHEMA=b'tpl\x00'
SCHEMA_STR=b'vuA(v)A(S(uu))A(S(uuuu))vA(f)\x00'
CONST8=8360439705494331624

def varint(n):
    if n<128: return bytes((n,))      # Schnellweg: die meisten Werte sind klein
    out=bytearray()
    while True:
        b=n&0x7f; n>>=7
        if n: out.append(b|0x80)
        else: out.append(b); return bytes(out)
def tag(f,w): return varint((f<<3)|w)
def f_var(f,v): return tag(f,0)+varint(v)
def f_len(f,b): return tag(f,2)+varint(len(b))+b
def f_f32(f,x): return tag(f,5)+struct.pack('<f',x)

def quad_from_polyline(p):
    """p: Liste (x,y) mind. 2 Punkte -> (P0, [(ctrl,end),...]) mit Mittelpunkt-Glättung wie Goodnotes."""
    if len(p)==1: p=[p[0],(p[0][0]+0.35,p[0][1]+0.05)]
    p0=p[0]; segs=[]
    n=len(p)
    if n==2:
        m=((p[0][0]+p[1][0])/2,(p[0][1]+p[1][1])/2); return p0,[(m,p[1])]
    for i in range(1,n-1):
        e=((p[i][0]+p[i+1][0])/2,(p[i][1]+p[i+1][1])/2); segs.append((p[i],e))
    last=((segs[-1][1][0]+p[-1][0])/2,(segs[-1][1][1]+p[-1][1])/2)
    segs.append((last,p[-1]))
    return p0,segs

def stroke_raw(width,p0,segs):
    k=len(segs); N=k+1
    d=b'\x02\x00'+struct.pack('<f',width)+struct.pack('<I',N)+b'\x00\x00'+b'\x01\x00'*N+b'\x00\x00'
    d+=struct.pack('<ff',*p0)+struct.pack('<I',k)
    for c,e in segs: d+=struct.pack('<ffff',c[0],c[1],e[0],e[1])
    d+=b'\x01\x00\x00\x00'+b'\x00\x00'
    total=len(SCHEMA)+4+len(SCHEMA_STR)+len(d)
    return SCHEMA+struct.pack('<I',total)+SCHEMA_STR+d

def blob_of(raw):
    comp=lz4.block.compress(raw,mode='default',store_size=False)
    return b'bv41'+struct.pack('<II',len(raw),len(comp))+comp+b'bv4$'

def stroke_messages(uid,counter,idx,width,p0,segs,color,rng):
    R=rng.getrandbits(32); R2=rng.getrandbits(32)
    ids=f_var(1,2)+f_var(2,R)
    head=f_len(1,uid.encode())+f_len(2,ids)+f_var(8,CONST8)+f_var(9,counter)+f_var(14,5381)+f_var(16,24)
    col=f_f32(1,color[0])+f_f32(2,color[1])+f_f32(3,color[2])+f_f32(4,color[3])
    z=(f_var(1,idx) if idx else b'')+f_var(2,R2)
    body=(f_len(1,uid.encode())+f_len(2,blob_of(stroke_raw(width,p0,segs)))+f_len(4,col)+f_len(6,b'')
          +f_len(7,f_len(1,z))+f_len(9,b'')+f_len(15,ids)+f_len(20,b'')+f_var(21,24))
    msg=f_len(7,body)
    return varint(len(head))+head+varint(len(msg))+msg

def build_note(strokes,width=2.6,color=(28/255,28/255,36/255,1.0),counter0=1503037,seed=1):
    """strokes: Liste von Polylinien [(x,y),...] in Seiteneinheiten."""
    rng=random.Random(seed); out=bytearray()
    for i,poly in enumerate(strokes):
        p0,segs=quad_from_polyline(poly)
        out+=stroke_messages(str(uuid.UUID(int=rng.getrandbits(128),version=4)).upper(),counter0+i,i,width,p0,segs,color,rng)
    return bytes(out)

def write_goodnotes(template,out,strokes,thumb_jpg=None,**kw):
    zin=zipfile.ZipFile(template); note=[n for n in zin.namelist() if n.startswith('notes/') and not n.endswith('/')][0]
    zout=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED)
    for it in zin.infolist():
        if it.is_dir(): continue
        data=zin.read(it.filename)
        if it.filename==note: data=build_note(strokes,**kw)
        elif it.filename=='thumbnail.jpg' and thumb_jpg: data=thumb_jpg
        zout.writestr(it,data) if False else zout.writestr(it.filename,data)
    zout.close()


# ---------------- Mehrseitige Dokumente ----------------
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def _rv(b,i):
    r=0;s=0
    while True:
        c=b[i];i+=1;r|=(c&0x7f)<<s;s+=7
        if not c&0x80: return r,i
def _parse(b):
    i=0;out=[]
    while i<len(b):
        k,i=_rv(b,i);f,w=k>>3,k&7
        if w==0: v,i=_rv(b,i)
        elif w==1: v=b[i:i+8];i+=8
        elif w==5: v=b[i:i+4];i+=4
        else:
            l,i=_rv(b,i); v=b[i:i+l]; i+=l
        out.append((f,w,v))
    return out
def _enc(fields):
    o=b''
    for f,w,v in fields:
        if w==0: o+=f_var(f,v)
        elif w==2: o+=f_len(f,v)
        else: o+=tag(f,w)+v
    return o
def _events(b):
    i=0;ms=[]
    while i<len(b):
        L,i=_rv(b,i); ms.append(b[i:i+L]); i+=L
    return ms
def _hexinc(u):
    return u[:-1]+'0123456789ABCDEF'[('0123456789ABCDEF'.index(u[-1])+1)%16]
_B62='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
def _clock(rng,n=1): return f_var(1,n)+f_var(2,rng.getrandbits(32))

def write_goodnotes_multi(template,out,pages,seed=7,**kw):
    """pages: Liste von Strich-Listen (je Seite). Seite 1 ersetzt die Seite der Vorlage, weitere werden angelegt."""
    rng=random.Random(seed)
    zin=zipfile.ZipFile(template); names=zin.namelist()
    note0=[n for n in names if n.startswith('notes/')][0]; note0_id=note0.split('/')[1]
    ev=_events(zin.read('index.events.pb'))
    # Vorlage-Nachrichten finden
    def typ(m): return _parse(m)[1][0]
    m54=[m for m in ev if typ(m)==54][0]; m102=[m for m in ev if typ(m)==102][0]
    base54=_parse(_parse(m54)[1][2]); base102=_parse(_parse(m102)[1][2])
    page_id0=[v for f,w,v in base54 if f==2][0].decode()
    key0=_parse([v for f,w,v in base54 if f==4][0])[0][2].decode()
    files={}      # name -> bytes
    new_ev=[]; new_notes=[]
    ctr=max([v for f,w,v in base54 if f==14]+[v for f,w,v in base102 if f==14])
    ts=[v for f,w,v in base54 if f==10][0]; ts=struct.unpack('<d',ts)[0]
    for k,st in enumerate(pages):
        if k==0:
            files['notes/'+note0_id]=build_note(st,counter0=1503037,seed=seed,**kw); continue
        while True:
            pid=str(uuid.UUID(int=rng.getrandbits(128),version=4)).upper()
            if pid[-1] in '02468ACE': break
        nid=_hexinc(pid)
        files['notes/'+nid]=build_note(st,counter0=1503037+k*50000,seed=seed+k,**kw)
        files['search/'+nid]=bytes.fromhex('0410011a00')
        new_notes.append(nid)
        key=key0+_B62[(k//62)%62]+_B62[k%62]
        ctr+=1; ts+=37.5
        f=[]
        for a,b,c in base54:
            if a==2: c=pid.encode()
            elif a==3:
                pp=_parse(c); c=_enc([(1,2,pp[0][2]),(2,2,_clock(rng))])
            elif a==4: c=_enc([(1,2,key.encode()),(2,2,_clock(rng))])
            elif a==10: c=struct.pack('<d',ts)
            elif a==11: c=str(uuid.UUID(int=rng.getrandbits(128),version=4)).upper().encode()
            elif a==14: c=ctr
            f.append((a,b,c))
        new_ev.append(f_len(1,pid.encode())+f_len(54,_enc(f)))
        ctr+=1; ts+=11.2
        f=[]
        for a,b,c in base102:
            if a==1: c=nid.encode()
            elif a==10: c=struct.pack('<d',ts)
            elif a==11: c=str(uuid.UUID(int=rng.getrandbits(128),version=4)).upper().encode()
            elif a==14: c=ctr
            f.append((a,b,c))
        new_ev.append(f_len(1,nid.encode())+f_len(102,_enc(f)))
    evb=zin.read('index.events.pb')+b''.join(varint(len(m))+m for m in new_ev)
    idx_notes=zin.read('index.notes.pb'); idx_search=zin.read('index.search.pb')
    for nid in new_notes:
        e=f_len(1,nid.encode())+f_len(2,('notes/'+nid).encode()); idx_notes+=varint(len(e))+e
        e=f_len(1,nid.encode())+f_len(2,('search/'+nid).encode()); idx_search+=varint(len(e))+e
    zo=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED)
    for n in names:
        if n.endswith('/'): continue
        d=zin.read(n)
        if n=='index.events.pb': d=evb
        elif n=='index.notes.pb': d=idx_notes
        elif n=='index.search.pb': d=idx_search
        elif n in files: d=files.pop(n)
        elif n=='search/'+note0_id: d=bytes.fromhex('0410011a00')
        zo.writestr(n,d)
    for n,d in files.items(): zo.writestr(n,d)
    zo.close()
