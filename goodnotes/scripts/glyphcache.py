"""Fertig ausgewertete Schriftproben: Bögen (PDF/PNG) einmal auswerten, als JSON speichern, später direkt laden.
JSON-Format 'hw-sets-1': {"format","sets":[{"name","xh","pen","glyphs":{zeichen:{"w","base","cs","strokes"}}}]}
(cs = Konturen, strokes = Skelett-Striche, beides in Proben-px; Grundlinie bei y=base)."""
import os,sys,json,glob,subprocess,tempfile
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from hwlib import load_vorlage_sheet,FontSet,Glyph
from gnstrokes import glyph_strokes
R=lambda a:[[round(float(x),2),round(float(y),2)] for x,y in a]
def to_dict(fs):
    g={}
    for ch,G in fs.g.items():
        g[ch]={'w':round(float(G.w),2),'base':round(float(G.base),2),'cs':[R(c) for c in G.cs],'strokes':[R(p) for p in (G.strokes if hasattr(G,'strokes') else glyph_strokes(G))]}
    return {'name':fs.name,'xh':round(float(fs.xh),2),'pen':round(float(fs.pen),3),'glyphs':g}
def save_json(sets,path):
    json.dump({'format':'hw-sets-1','sets':[to_dict(f) for f in sets]},open(path,'w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
def from_dict(d):
    g={}
    for ch,v in d['glyphs'].items():
        G=Glyph(ch,[np.array(c,float) for c in v.get('cs',[])],v['w'],v.get('base',0.0))
        G.strokes=[np.array(p,float) for p in v['strokes']]; g[ch]=G
    return FontSet(d['name'],g,d.get('xh',1.0),d.get('pen',4.0))
def load_json(path):
    d=json.load(open(path,encoding='utf8'))
    return [from_dict(s) for s in d['sets']]     # auch Mitschrift-JSON (xh=1, Grundlinie 0) lädt; dann ohne Konturen (nur .goodnotes)
def pdf_pages(path,dpi=200):
    tmp=tempfile.mkdtemp(prefix='bogen_'); subprocess.run(['pdftoppm','-r',str(dpi),'-png',path,os.path.join(tmp,'s')],check=True)
    return sorted(glob.glob(os.path.join(tmp,'s*.png')))
def load_any(path):
    """.json = fertige Sets, .pdf = alle Seiten als Bögen, Bild = ein Bogen -> Liste FontSet"""
    e=os.path.splitext(path)[1].lower(); b=os.path.splitext(os.path.basename(path))[0]
    if e=='.json': return load_json(path)
    if e=='.pdf': return [load_vorlage_sheet(p,'%s-%d'%(b,i+1)) for i,p in enumerate(pdf_pages(path))]
    return [load_vorlage_sheet(path,os.path.basename(path))]
