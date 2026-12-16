"""Alte freie Schriftprobe (5 Zeilen A-P / Q-Ü / a-p / q-ü / 1-9, Karo-Blatt) -> FontSet (mit selbst gezeichneten Satzzeichen)."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from hwlib import from_masks
TEXT=["ABCDEFGHIJKLMNOP","QRSTUVWXYZÄÖÜ","abcdefghijklmnop","qrstuvwxyzäöüß"[:-1],"123456789"]
DESC=set("JPgjpqy49")
def build(path,name='alt'):
    im=np.array(Image.open(path).convert('L')).astype(float)
    alpha=np.clip((165-im)/110,0,1); ink=alpha>0.5
    lab,n=nd.label(nd.binary_dilation(ink,iterations=2))
    comps=[]
    for i,o in enumerate(nd.find_objects(lab)):
        b=[o[1].start,o[0].start,o[1].stop,o[0].stop]; a=(b[2]-b[0])*(b[3]-b[1])
        if a>4: comps.append(dict(box=b,ids=[i+1],area=a))
    big=[c for c in comps if c['area']>=320]; small=[c for c in comps if c['area']<320]
    for s in small:
        cx=(s['box'][0]+s['box'][2])/2; best=None
        for c in big:
            b=c['box']
            if b[0]-12<=cx<=b[2]+12 and b[1]>=s['box'][3]-10:
                gap=b[1]-s['box'][3]
                if gap<45 and (best is None or gap<best[0]): best=(gap,c)
        c=best[1]; c['ids']+=s['ids']; bb=c.get('ubox',c['box']); sb=s['box']
        c['ubox']=[min(bb[0],sb[0]),min(bb[1],sb[1]),max(bb[2],sb[2]),max(bb[3],sb[3])]
    rows=[[] for _ in range(5)]
    for c in big:
        cy=(c['box'][1]+c['box'][3])/2
        rows[0 if cy<210 else 1 if cy<400 else 2 if cy<535 else 3 if cy<680 else 4].append(c)
    masks={}; hs=[]
    for r,(cs,t) in enumerate(zip(rows,TEXT)):
        cs.sort(key=lambda c:c['box'][0]); assert len(cs)==len(t),(r,len(cs),len(t))
        med=int(np.median([c['box'][3] for c,ch in zip(cs,t) if ch not in DESC]))
        for c,ch in zip(cs,t):
            ub=c.get('ubox',c['box']); M=2; x0,y0,x1,y1=ub[0]-M,ub[1]-M,ub[2]+M,ub[3]+M
            sub=alpha[y0:y1,x0:x1]*np.isin(lab[y0:y1,x0:x1],c['ids'])
            masks[ch]=((sub*255).astype(np.uint8),(med if ch in DESC else c['box'][3])-y0,1)
            if r in(2,3) and ch in 'acemnou': hs.append(c['box'][3]-c['box'][1])
    xh=float(np.median(hs))
    # Satzzeichen mit 4facher Auflösung zeichnen (scharf)
    S=4; x=xh
    def make(fn,w,top,bot):
        img=Image.new('L',(w*S,(top+bot)*S),0); d=ImageDraw.Draw(img)
        P=lambda px,py:(px*S,(py+top)*S)
        def line(pts,wd=4.5):
            d.line([P(*p) for p in pts],fill=255,width=int(wd*S),joint='curve')
            for p in(pts[0],pts[-1]):
                a,b=P(*p); r=wd*S/2; d.ellipse((a-r,b-r,a+r,b+r),fill=255)
        def dot(px,py,r=4.2): a,b=P(px,py); d.ellipse((a-r*S,b-r*S,a+r*S,b+r*S),fill=255)
        def circ(px,py,r,wd=4.5): a,b=P(px,py); d.ellipse((a-r*S,b-r*S,a+r*S,b+r*S),outline=255,width=int(wd*S))
        def arc(bx,s,e,wd=4.5): d.arc((bx[0]*S,(bx[1]+top)*S,bx[2]*S,(bx[3]+top)*S),s,e,fill=255,width=int(wd*S))
        fn(line,dot,circ,arc); return (np.array(img),top*S,S)
    F={'.':(lambda l,d,c,a:d(5,-3.5),12,10,6),
       ',':(lambda l,d,c,a:(d(5,-3.5),l([(6,-1),(2,12)])),12,10,18),
       ':':(lambda l,d,c,a:(d(5,-3.5),d(5,-x*.7)),12,40,6),
       ';':(lambda l,d,c,a:(d(5,-x*.7),d(5,-3.5),l([(6,-1),(2,12)])),12,40,18),
       '-':(lambda l,d,c,a:l([(2,-x*.45),(24,-x*.5)]),28,30,6),
       '–':(lambda l,d,c,a:l([(2,-x*.45),(40,-x*.52)]),44,30,6),
       '(':(lambda l,d,c,a:a((10,-62,34,22),105,255),38,70,26),
       ')':(lambda l,d,c,a:a((-2,-62,22,22),-75,75),38,70,26),
       '/':(lambda l,d,c,a:l([(3,10),(25,-62)]),32,70,16),
       '%':(lambda l,d,c,a:(c(11,-50,8),c(38,-10,8),l([(40,-62),(8,4)])),54,70,10),
       '+':(lambda l,d,c,a:(l([(2,-24),(32,-24)]),l([(17,-39),(17,-9)])),36,42,12),
       '=':(lambda l,d,c,a:(l([(2,-14),(32,-14)]),l([(2,-30),(32,-30)])),36,40,8),
       '×':(lambda l,d,c,a:(l([(2,-34),(28,-10)]),l([(2,-10),(28,-34)])),32,40,8),
       '→':(lambda l,d,c,a:(l([(2,-22),(46,-22)]),l([(36,-32),(47,-22),(36,-12)])),52,40,8),
       '?':(lambda l,d,c,a:(a((4,-62,28,-28),170,400),l([(16,-27),(16,-18)]),d(16,-3.5)),34,70,6),
       '!':(lambda l,d,c,a:(l([(6,-62),(6,-18)]),d(6,-3.5)),14,70,6)}
    for ch,(fn,w,t,b) in F.items(): masks[ch]=make(fn,w,t,b)
    return from_masks(name,masks,xh)
