"""Alles, was in der Kleinstadt und im Versteck steht. Die Formen liegen nach Handwerk getrennt:
natur.py (Pflanzen, Fels), spuren.py (Schilder, Masten, Zäune), requis.py (Requisiten, Tresore, Figuren),
klein.py (Bank und Mühle), versteck.py (Heim der Crew). Bauen: python tools/blender/bauen.py welt"""
import klein, natur, requis, spuren, versteck
from kit import einzeln

BAU = natur.NATUR + spuren.SPUREN + requis.REQUIS + [(klein.bank,), (klein.muehle,)] + versteck.VERSTECK
DETAIL = {}
for m in (natur, spuren, requis, klein, versteck):
    DETAIL.update(getattr(m, "DETAIL", {}))
OHNE_FERN = tuple(f for m in (natur, spuren, requis, klein, versteck) for f in getattr(m, "OHNE_FERN", ()))
