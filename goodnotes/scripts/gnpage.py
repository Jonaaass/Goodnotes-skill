"""Hilfen: Striche aus Glyphen (Skelett) und Umrechnung mm -> Goodnotes-Seiteneinheiten."""
import numpy as np
from gnstrokes import glyph_strokes
from gnwrite import UNIT
MM=72/25.4*UNIT   # mm -> Seiteneinheiten (1 pt = 1.8333 Einheiten)
_cache={}
def strokes_of(fs,ch):
    if hasattr(fs.g[ch],'strokes'): return fs.g[ch].strokes
    k=(fs.name,ch)
    if k not in _cache: _cache[k]=glyph_strokes(fs.g[ch])
    return _cache[k]
