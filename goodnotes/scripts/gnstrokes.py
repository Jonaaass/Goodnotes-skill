import numpy as np, cv2
from skimage.morphology import skeletonize
from collections import defaultdict
S=4
def glyph_mask(g):
    """Glyph (Konturen in px) -> Maske S-fach, plus Offset."""
    allp=np.vstack(g.cs); x0,y0=np.floor(allp.min(0))-2; x1,y1=np.ceil(allp.max(0))+2
    W,H=int((x1-x0)*S),int((y1-y0)*S)
    m=np.zeros((H,W),np.uint8)
    # even-odd über XOR der Füllungen
    for c in g.cs:
        t=np.zeros_like(m); cv2.fillPoly(t,[np.round((c-[x0,y0])*S).astype(np.int32)],1); m^=t
    return m,(x0,y0)
NB=[(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
def skel_paths(m,spur=6*S//2):
    sk=skeletonize(m>0); pts=set(map(tuple,np.argwhere(sk)))
    def nbrs(p): return [(p[0]+a,p[1]+b) for a,b in NB if (p[0]+a,p[1]+b) in pts]
    deg={p:len(nbrs(p)) for p in pts}
    nodes={p for p,d in deg.items() if d!=2}
    seen=set(); paths=[]
    def walk(a,b):
        path=[a,b]; seen.add(frozenset((a,b)))
        while b not in nodes:
            nx=[q for q in nbrs(b) if q!=path[-2] and frozenset((b,q)) not in seen]
            if not nx: break
            q=nx[0]; seen.add(frozenset((b,q))); path.append(q); b=q
        return path
    for a in list(nodes):
        for b in nbrs(a):
            if frozenset((a,b)) in seen: continue
            paths.append(walk(a,b))
    # Schleifen ohne Knoten
    rest=[p for p in pts if any(frozenset((p,q)) not in seen for q in nbrs(p))]
    for p in rest:
        for q in nbrs(p):
            if frozenset((p,q)) not in seen: paths.append(walk(p,q))
    # Stummel (Endpunkt-zu-Kreuzung, kurz) entfernen
    out=[]
    for pa in paths:
        ends=[deg[pa[0]]==1,deg[pa[-1]]==1]
        if len(pa)<spur and sum(ends)==1 and deg.get(pa[0],0)!=0: continue
        out.append(np.array(pa,float)[:,::-1])   # (x,y)
    return out
def rdp(P,eps):
    return cv2.approxPolyDP(P.astype(np.float32).reshape(-1,1,2),eps,False)[:,0,:].astype(float)
def smooth(P,k=2):
    if len(P)<5: return P
    Q=P.copy()
    for i in range(1,len(P)-1):
        a,b=max(0,i-k),min(len(P),i+k+1); Q[i]=P[a:b].mean(0)
    return Q
def glyph_strokes(g):
    """-> Liste Polylinien in Glyph-px (gleiches Koordinatensystem wie g.cs)"""
    m,(x0,y0)=glyph_mask(g); res=[]
    for p in skel_paths(m):
        p=smooth(p,3); p=rdp(p,0.9)
        if len(p)<2: p=np.vstack([p,p+[0.5,0]])
        res.append(p/S+[x0+0.0,y0+0.0]+0.5/S)
    return res
