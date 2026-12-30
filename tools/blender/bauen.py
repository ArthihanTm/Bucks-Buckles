"""Alle Modelle neu bauen, mehrere Prozesse nebeneinander: python tools/blender/bauen.py [crew cars welt stadt]
Jede Datei wird in Teile zerlegt, einzeln gebaut und am Ende zu einer .bbm zusammengefügt."""
import subprocess, sys, tempfile, time
from pathlib import Path

HIER, JE = Path(__file__).parent, 3
if len(sys.argv) > 3 and sys.argv[1] == "teil":   # Arbeiter: teil <modul> <nummern> <ziel>
    sys.path.insert(0, str(HIER))
    mod, nr, ziel = sys.argv[2], [int(x) for x in sys.argv[3].split(",")], sys.argv[4]
    sys.argv = [mod]
    m = __import__(mod)
    from kit import fern, packen
    import pickle
    o = []
    for i in nr:
        t, (f, *a) = time.time(), m.BAU[i]
        l = fern(f, *a, det=m.DETAIL.get(getattr(f, "__name__", ""), .34)) if f not in m.OHNE_FERN else m.einzeln(f, *a)
        o.append((i, packen(l, getattr(m, "GELENKE", None))))
        print(f"{time.time() - t:6.1f} s ", *[f"{x.name}:{sum(p['T'].size // 3 for p in x.parts)}" for x in l], flush=True)
    Path(ziel).write_bytes(pickle.dumps(o))
    sys.exit()

import json, pickle
sys.path.insert(0, str(HIER))
wahl = sys.argv[1:] or ["crew", "cars", "welt", "stadt"]
for mod in wahl:
    t = time.time()
    n = int(subprocess.run([sys.executable, "-c", f"import sys;sys.path.insert(0,{str(HIER)!r});sys.argv=['x'];import {mod};print(len({mod}.BAU))"], capture_output=True, text=True, check=True).stdout.split()[-1])
    tmp = Path(tempfile.mkdtemp())
    gr = [list(range(k, n, JE)) for k in range(min(JE, n))]
    ps = [subprocess.Popen([sys.executable, __file__, "teil", mod, ",".join(map(str, g)), str(tmp / f"{k}.pkl")]) for k, g in enumerate(gr)]
    if any([p.wait() for p in ps]):
        sys.exit(f"{mod}: ein Teil ist gescheitert")
    alle = sorted((x for k in range(len(gr)) for x in pickle.loads((tmp / f"{k}.pkl").read_bytes())), key=lambda x: x[0])
    from kit import schreiben, ROOT
    schreiben(ROOT / f"public/models/{mod}.bbm", [x[1] for x in alle])
    if mod == "crew":
        import crew
        crew.nachher()
    print(f"{mod} fertig in {time.time() - t:.0f} s", flush=True)
