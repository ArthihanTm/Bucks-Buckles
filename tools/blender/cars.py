"""Fahrzeuge. Masse passen zu src/config.ts: Radstand, Spur, Ladefläche."""
from kit import *


def wheel(name, r, w, hub="cream", nut="steel"):
    A = Asset(name)
    pts, rr = [], r - w * .42
    loft([(0, rr * math.cos(a), rr * math.sin(a)) for a in [6.2832 * i / 30 for i in range(30)]], w * .46, "tire", seg=14, closed=True, ref=(1, 0, 0), flat=(1, 1.08))
    for i in range(15):
        a = 6.2832 * i / 15
        box((0, (r - .012) * math.cos(a), (r - .012) * math.sin(a)), (w * .78, .075, .05), "tire", rot=(a + math.pi / 2, 0, 0), r=.5, seg=1)
    ell((w * .12, 0, 0), (w * .32, r * .46, r * .46), hub), ell((w * .36, 0, 0), (w * .16, r * .17, r * .17), nut)
    for i in range(5):
        a = 6.2832 * i / 5
        ell((w * .40, r * .29 * math.cos(a), r * .29 * math.sin(a)), (.02, .022, .022), "dark", nu=8, nv=6)
    A.part()
    return ao(A, ground=False)


def sitz(x, y, z):
    box((x, y, z + .02), (.62, .55, .18), "vest", r=.6), box((x, y - .27, z + .30), (.62, .17, .62), "vest", r=.6)


def pickup():
    A = Asset("pickup")
    b = lambda c, s, m, r=.4, **k: box(c, s, m, r=r, **k)
    b((0, -1.35, .80), (2.3, 2.7, .16), "bedfloor", .3)
    for q in range(5):
        b((-.92 + q * .46, -1.35, .885), (.40, 2.5, .03), "plank2", .4)
    for q in (-1, 1):   # Radkästen innen geschlossen, Boden bis an die Wände
        ell((q * 1.06, -1.95, .60), (.20, .74, .60), "truck", .75, nu=26, nv=16)
        b((q * 1.10, -1.35, .84), (.22, 2.62, .14), "bedfloor", .5)
    n = 13
    bow = lambda q: .13 * math.sin(math.pi * q / (n - 1))
    loft([(-1.17 - bow(q), -2.62 + 2.56 * q / (n - 1), 1.12) for q in range(n)], .30, "truck", seg=22, flat=(.30, 1))
    loft([(-1.17 - bow(q), -2.64 + 2.6 * q / (n - 1), 1.41) for q in range(n)], .065, "cream", seg=12)
    b((1.17, -1.35, 1.12), (.18, 2.62, .60), "truck", .7)
    loft([(1.17, -2.64, 1.41), (1.17, -1.3, 1.42), (1.17, -.04, 1.41)], .065, "cream", seg=12)
    b((0, -2.68, 1.10), (2.42, .19, .62), "truck", .7), b((0, -2.775, 1.11), (1.62, .07, .34), "cream", .8)
    loft([(-1.17, -2.68, 1.41), (0, -2.69, 1.43), (1.17, -2.68, 1.41)], .065, "cream", seg=12)
    b((0, -2.83, 1.27), (.34, .06, .08), "steel", .8), b((0, -.04, 1.2), (2.34, .16, .72), "truck", .7)
    loft([(-.98, -2.80, .60), (-.5, -2.93, .66), (.1, -2.95, .66), (.55, -2.94, .64), (1.0, -2.80, .72)], .115, "steel", seg=14)
    loft([(.36, -2.95, .655), (.60, -2.935, .64)], .135, "sack", seg=14)
    loft([(-.72, -2.6, .50), (-.74, -2.98, .47), (-.74, -3.05, .49)], [.075, .08, .10], "dark", seg=12)
    for q in (-1, 1):
        ell((q * 1.05, -2.80, 1.12), (.125, .07, .19), "steel", .6)
        # Kotflügel als Bogen
        for y0, rr in ((-1.95, .68), (1.95, .68)):
            loft([(q * 1.10, y0 + rr * math.cos(a), .50 + rr * .92 * math.sin(a)) for a in [math.pi * (i / 12) for i in range(13)]], .17, "truck", seg=14, flat=(.7, 1.45) , ref=(1, 0, 0))
    b((0, .74, 1.10), (2.24, 1.62, .78), "truck", .5), b((0, .74, 1.49), (2.27, 1.60, .10), "cream", .9)
    arch = [(-1.0, 1.45), (-1.0, 2.0), (-.99, 2.5), (-.95, 2.80), (-.80, 2.99), (-.5, 3.06), (0, 3.08), (.5, 3.06), (.80, 2.99), (.95, 2.80), (.99, 2.5), (1.0, 2.0), (1.0, 1.45)]
    loft([(x, .02, z) for x, z in arch], .105, "cream", seg=14, ref=(0, 1, 0))
    loft([(x * .94, 1.36 + (z - 1.45) * -.10, 1.45 + (z - 1.45) * .56) for x, z in arch], .06, "cream", seg=10, ref=(0, 1, 0))
    b((0, 2.12, 1.18), (2.02, 1.5, .74), "truck", .75), b((0, 1.42, 1.60), (1.9, .24, .2), "dark", .8)
    ell((0, 2.90, 1.12), (.78, .10, .20), "dark", .6), loft([(-1.0, 2.88, .72), (0, 3.0, .70), (1.0, 2.88, .72)], .12, "steel", seg=14)
    for q in range(6):
        b((-.5 + q * .2, 2.985, 1.12), (.05, .05, .30), "steel", .8)
    for q in (-1, 1):
        ell((q * .80, 2.83, 1.22), (.21, .13, .21), "cream"), ell((q * .80, 2.90, 1.22), (.155, .10, .155), "lamp")
    sitz(-.44, .60, 1.40), sitz(.44, .60, 1.40)
    for q in (-1, 1):   # Trittbretter mit Haltegriff
        b((q * 1.30, .75, .62), (.36, 1.5, .09), "steel", .5)
        loft([(q * .98, .02, 2.55), (q * .98, .02, 3.0), (q * 1.18, .02, 3.03), (q * 1.20, .02, 2.98), (q * 1.20, .02, 2.50), (q * 1.17, .02, 2.45), (q * .95, .02, 2.46)], .05, "steel", seg=10)
    A.part("body")
    for q, nme in ((-1, "lampeL"), (1, "lampeR")):
        ell((q * 1.05, -2.835, 1.12), (.095, .07, .155), "rlamp", .6)
        A.part(nme, (q * 1.05, -2.835, 1.12), "body")
    ring((0, 0, 0), .20, .028, "dark", (0, 1, 0), 24, 8), box((0, 0, 0), (.36, .03, .05), "dark", r=.6), ell((0, 0, 0), (.06, .04, .06), "red")
    p = A.part("lenkrad").parts[-1]
    p["pivot"], p["V"] = Vector((-.44, 1.22, 1.78)), p["V"] + np.array((-.44, 1.22, 1.78), np.float32)
    p["parent"] = "body"
    box((.02, 1.24, 2.20), (.42, .05, .15), "dark", r=.7), box((.02, 1.212, 2.20), (.36, .02, .11), "glass", r=.7)
    A.part("spiegel", (.02, 1.24, 2.26), "body")
    # Zubehör: erscheint erst nach dem Kauf
    def seite(q):
        for z in (1.58, 1.76):
            box((q * 1.18, -1.35, z), (.07, 2.66, .15), "plank", r=.4)
        for y in (-2.5, -1.35, -.2):
            box((q * 1.12, y, 1.60), (.08, .12, .50), "steel", r=.4)
    seite(-1)
    for z in (1.58, 1.76):
        box((0, -2.68, z), (2.36, .07, .15), "plank", r=.4)
    A.part("bordwand", (0, 0, 0), "body")
    seite(1)
    A.part("klappe", (1.24, -1.35, 1.46), "body")   # Ladeseite, hängt beim Beladen herunter
    gurt(A, .74, -1.95, "gurt1"), gurt(A, .74, -.75, "gurt2")
    return ao(A, .8, solo=("bordwand", "klappe"))


def gurt(A, cx, cy, name, s=.86):
    """Geldsack, vorschriftsmässig verzurrt: zwei flache Gurte liegen auf dem Stoff auf, vorn die grosse Schnalle."""
    c = Vector((cx, cy, .88))
    prof = [(0, .22), (.05, .33), (.18, .40), (.34, .39), (.48, .30), (.58, .17), (.64, .12), (.70, .12), (.78, .19), (.86, .22), (.90, .18)]
    loft([c + Vector((.02 * math.sin(z * 6), 0, z * s)) for z, _ in prof], [r * s for _, r in prof], "sack", seg=24), ring(c + Vector((0, 0, .67 * s)), .13 * s, .035, "belt", (0, 0, 1), 16, 8)
    rad = lambda z: float(np.interp(z, [q for q, _ in prof], [r for _, r in prof]))
    for a, b in ((-.30, 1.0), (1.0, -.30)):   # Längsgurte von der Schnalle über die Schulter bis auf den Ladeboden
        pts = []
        for z in (.02, .10, .20, .32, .42, .52, .58):
            r, w = (rad(z) + .022) * s, math.radians(-90 + (62 if a > b else -62) * (1 - z / .72))
            pts.append(c + Vector((r * math.cos(w), r * math.sin(w), z * s)))
        n = len(pts)
        loft(pts, [.075] * n, "belt", seg=10, flat=(1, .24), ref=(0, -1, .25))
    gurtband(c + Vector((.012, 0, .30 * s)), (rad(.30) - .012) * s, .062, .024)
    A.part(name, c, "body")
    q = Euler((.18, 0, 0)).to_matrix()
    for w, off, m, e in (((.24, .055, .19), 0, "steel", .4), ((.17, .055, .125), .028, "dark", .4), ((.13, .06, .075), .050, "red", .5)):
        ell(c + Vector((0, -.375, .29)) + q @ Vector((0, -off, 0)), w, m, e, rot=q)
    A.part(name + "schnalle", c + Vector((0, -.32, .29)), name)


def gurtband(c, R, h, d, m="belt", seg=30):
    """Flaches Band rund um einen Körper: Halbmesser R, halbe Breite h, Dicke d."""
    prof = [(R, -h), (R + d, -h * .86), (R + d * 1.2, 0), (R + d, h * .86), (R, h)]
    vs = [(c[0] + r * math.cos(6.2832 * i / seg), c[1] + r * math.sin(6.2832 * i / seg), c[2] + z) for r, z in prof for i in range(seg)]
    n = len(prof)
    return raw(vs, [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for k in range(n - 1) for i in range(seg)], m)


def van():
    A = Asset("van")
    b = lambda c, s, m, r=.4, **k: box(c, s, m, r=r, **k)
    b((0, -1.05, .78), (2.2, 2.9, .16), "bedfloor", .3)
    for q in range(5):
        b((-.88 + q * .44, -1.05, .865), (.38, 2.7, .03), "plank2", .4)
    for q in (-1, 1):   # Brotlaib: Seiten mit grossem Ausschnitt, damit man das Geld sieht
        if q < 0:
            b((q * 1.10, -1.05, 1.28), (.16, 2.85, .92), "cream", .8), b((q * 1.115, -1.05, 1.36), (.16, 2.7, .20), "bank2", .8)
        else:
            b((q * 1.10, -1.05, 1.08), (.16, 2.85, .54), "cream", .8), b((q * 1.115, -1.05, 1.21), (.16, 2.7, .10), "bank2", .8)
        loft([(q * 1.06, -2.44, 1.7), (q * 1.06, -2.46, 2.5), (q * 1.02, -2.42, 2.95)], .10, "cream", seg=12), loft([(q * 1.06, .36, 1.7), (q * 1.06, .36, 2.95)], .12, "cream", seg=12)
        if q < 0:
            loft([(q * 1.10, -2.46, 1.76), (q * 1.10, .36, 1.76)], .06, "steel", seg=10)
        for y0 in (-1.55, 1.55):
            loft([(q * 1.06, y0 + .62 * math.cos(a), .47 + .60 * math.sin(a)) for a in [math.pi * (i / 12) for i in range(13)]], .15, "bank2", seg=14, flat=(.7, 1.4), ref=(1, 0, 0))
        b((q * 1.02, 1.42, 1.18), (.18, 1.7, .72), "cream", .8), loft([(q * 1.0, 2.2, 1.5), (q * .98, 2.0, 2.4), (q * .92, 1.7, 2.95)], .09, "cream", seg=12)
        loft([(q * 1.12, .36, 1.9), (q * 1.32, .36, 1.95), (q * 1.32, .36, 2.6), (q * 1.1, .36, 2.65)], .05, "steel", seg=8), b((q * 1.28, .1, .60), (.34, 1.0, .09), "steel", .5)
    b((0, -2.50, 1.20), (2.2, .16, .78), "cream", .8), b((0, .36, 1.45), (2.16, .14, 1.1), "cream", .7), ell((0, -2.6, 1.2), (.5, .04, .22), "bank2", .8)
    o = ell((0, -.30, 3.02), (1.24, 2.42, .34), "cream", .55, nu=36, nv=16)
    ell((0, -.30, 3.10), (1.05, 2.15, .32), "bank2", .6, nu=32, nv=14)
    b((0, 1.4, .80), (2.0, 1.9, .5), "cream", .5), b((0, 2.38, 1.12), (2.1, .42, .9), "cream", .85), ell((0, 2.60, 1.02), (.62, .08, .22), "dark", .6), b((0, 2.18, 1.62), (1.8, .3, .18), "dark", .8)
    loft([(-1.0, 2.6, .60), (0, 2.72, .58), (1.0, 2.6, .60)], .12, "steel", seg=14), loft([(-1.0, -2.55, .60), (0, -2.66, .58), (1.0, -2.55, .64)], .11, "steel", seg=14)
    for q in (-1, 1):
        ell((q * .78, 2.56, 1.28), (.20, .11, .20), "steel"), ell((q * .78, 2.62, 1.28), (.15, .09, .15), "lamp")
    sitz(-.45, 1.28, 1.20), sitz(.45, 1.28, 1.20)
    # peinlich kleine Hupe
    loft([(.2, 1.9, 3.36), (.2, 2.05, 3.36), (.2, 2.12, 3.36)], [.02, .03, .06], "gold" if False else "steel", seg=12)
    A.part("body")
    for q, nme in ((-1, "lampeL"), (1, "lampeR")):
        ell((q * 1.0, -2.58, 1.46), (.10, .07, .13), "rlamp", .6)
        A.part(nme, (q * 1.0, -2.58, 1.46), "body")
    ring((-.45, 1.92, 1.72), .20, .028, "dark", (0, 1, 0), 24, 8), box((-.45, 1.92, 1.72), (.36, .03, .05), "dark", r=.6)
    A.part("lenkrad", (-.45, 1.92, 1.72), "body")
    b((1.10, -1.05, 1.55), (.15, 2.72, .40), "cream", .8), b((1.115, -1.05, 1.47), (.15, 2.6, .14), "bank2", .8), loft([(1.10, -2.40, 1.76), (1.10, .30, 1.76)], .06, "steel", seg=10)
    for y in (-1.9, -.2):
        ell((1.20, y, 1.36), (.05, .14, .06), "steel", .6)
    A.part("klappe", (1.21, -1.05, 1.35), "body")
    box((0, 2.02, 2.42), (.42, .05, .15), "dark", r=.7)
    A.part("spiegel", (0, 2.02, 2.48), "body")
    gurt(A, .62, -1.95, "gurt1"), gurt(A, .62, -.55, "gurt2")
    return ao(A, .8)


def streife():
    A = Asset("streife")
    b = lambda c, s, m, r=.5, **k: box(c, s, m, r=r, **k)
    b((0, 0, .78), (1.86, 3.3, .62), "blue", .85), b((0, 0, .80), (1.90, 1.5, .52), "post", .8)
    ell((0, -.05, 1.42), (.80, 1.02, .52), "blue", .7, nu=30), ell((0, .02, 1.45), (.82, .80, .36), "glass", .6, nu=28), ell((0, .32, 1.42), (.64, .82, .32), "glass", .6, nu=28)
    for q in (-1, 1):
        ell((q * .62, 1.60, .86), (.17, .10, .17), "steel"), ell((q * .62, 1.65, .86), (.13, .08, .13), "lamp"), ell((q * .66, -1.60, .88), (.12, .08, .10), "rlamp")
        for y0 in (-1.15, 1.15):
            loft([(q * .90, y0 + .53 * math.cos(a), .42 + .50 * math.sin(a)) for a in [math.pi * (i / 10) for i in range(11)]], .12, "blue", seg=12, flat=(.7, 1.3), ref=(1, 0, 0))
        ell((q * .955, .05, .86), (.03, .22, .22), "steel", 1), ell((q * .97, .05, .86), (.03, .15, .15), "blue", 1)
    loft([(-.8, 1.68, .56), (0, 1.80, .54), (.8, 1.68, .56)], .10, "steel", seg=12), loft([(-.8, -1.64, .56), (0, -1.74, .54), (.8, -1.64, .56)], .10, "steel", seg=12)
    # Beamter: nur zwei besorgte Augen hinter Glas
    for q in (-1, 1):
        ell((-.3 + q * .10, 1.02, 1.50), (.085, .05, .10), "white"), ell((-.3 + q * .09, 1.065, 1.49), (.022, .012, .026), "black")
    A.part("body")
    # Dienstmütze von halber Wagengrösse
    loft([(0, -.05, 1.86), (0, -.05, 2.02)], [.86, .90], "navy", seg=32), loft([(0, -.05, 1.94), (0, -.05, 2.03)], [.91, .925], "steel", seg=32)
    o = ell((0, -.10, 2.28), (1.30, 1.28, .30), "blue", 1, nu=34, nv=16)
    for v in o.data.vertices:
        v.co.z += .20 * (v.co.y + .1) * .5
    o = ell((0, .74, 1.90), (.86, .52, .07), "black", .9, nu=30)
    for v in o.data.vertices:
        v.co.z -= .30 * max(0, v.co.y - .6) ** 1.5
    ell((0, .92, 2.24), (.20, .07, .24), "steel", .8), ell((0, .98, 2.24), (.12, .05, .15), "red", .8)
    A.part("muetze", (0, -.05, 1.84), "body")
    for q, m in ((-1, "rlamp"), (1, "blamp")):
        ell((q * .34, -.95, 1.80), (.15, .15, .14), m)
        A.part("blaulicht" + ("L" if q < 0 else "R"), (q * .34, -.95, 1.80), "body")
    return ao(A, .6)


def auto(name, c, roof, long=0.0, extra=None):
    A = Asset(name)
    b = lambda p, s, m, r=.5, **k: box(p, s, m, r=r, **k)
    b((0, 0, .78), (1.80, 3.3 + long, .62), c, .9), ell((0, -.10, 1.40), (.76, 1.0 + long * .4, .50), roof, .65, nu=28), ell((0, .22, 1.42), (.62, .80, .32), "glass", .6), ell((0, -.1, 1.44), (.79, .72, .30), "glass", .6)
    for q in (-1, 1):
        ell((q * .6, 1.62 + long / 2, .88), (.15, .09, .15), "lamp"), ell((q * .62, -1.62 - long / 2, .90), (.13, .07, .10), "rlamp"), ell((q * .93, .55, 1.16), (.10, .06, .08), c)
        for y0 in (-1.15, 1.15):
            loft([(q * .88, y0 + .53 * math.cos(a), .42 + .50 * math.sin(a)) for a in [math.pi * (i / 10) for i in range(11)]], .11, c, seg=12, flat=(.7, 1.3), ref=(1, 0, 0))
    loft([(-.78, 1.70 + long / 2, .54), (0, 1.80 + long / 2, .52), (.78, 1.70 + long / 2, .54)], .09, "steel", seg=10), loft([(-.78, -1.66 - long / 2, .54), (0, -1.75 - long / 2, .52), (.78, -1.66 - long / 2, .54)], .09, "steel", seg=10)
    if extra == "koffer":
        for q in (-.35, .35):
            loft([(-.62, q, 1.90), (.62, q, 1.90)], .03, "steel", seg=8)
        b((-.18, .1, 2.08), (.72, .95, .30), "plank2", .4), b((.36, -.05, 2.03), (.30, .7, .22), "truck", .5), b((0, -.1, 2.34), (.5, .5, .24), "bank2", .5)
    if extra == "taxi":
        b((0, -.1, 1.99), (.62, .24, .18), "paper", .6)
    A.part("body")
    return ao(A, .6)


def traktor():
    A = Asset("tractor")
    box((0, .55, 1.05), (.86, 1.7, .72), "bank2", r=.8), box((0, -.6, 1.0), (1.0, 1.0, .5), "bank2", r=.7), ell((0, 1.42, 1.05), (.36, .08, .30), "dark", .6)
    for q in (-1, 1):
        ell((q * .28, 1.46, 1.22), (.12, .08, .12), "lamp"), loft([(q * .70, -.55 + .82 * math.cos(a), .85 + .80 * math.sin(a)) for a in [math.pi * (.05 + .9 * i / 10) for i in range(11)]], .14, "bank2", seg=12, flat=(1.3, .6), ref=(1, 0, 0))
    loft([(.25, .95, 1.4), (.25, .95, 2.05), (.27, .90, 2.2)], [.05, .05, .07], "dark", seg=10), box((0, -.6, 1.42), (.6, .5, .16), "dark", r=.7), box((0, -.86, 1.68), (.6, .12, .5), "dark", r=.7)
    # Bauer von hinten bis vorn: nur Hut und Bart
    ell((0, -.55, 1.82), (.30, .26, .38), "truck"), ell((0, -.52, 2.30), (.22, .22, .24), "rose"), ell((0, -.40, 2.20), (.20, .14, .18), "post"), ell((0, -.52, 2.48), (.42, .42, .035), "straw"), ell((0, -.52, 2.56), (.22, .22, .16), "straw")
    ring((0, .02, 1.62), .19, .025, "dark", (0, .8, .6), 20, 8)
    A.part("body")
    return ao(A, .6)


def bus():
    A = Asset("bus")
    box((0, 0, 1.75), (2.36, 6.2, 2.4), "mint", r=.45), box((0, 0, .85), (2.4, 6.1, .55), "bank2", r=.7), box((0, 0, 3.0), (2.1, 5.8, .28), "post", r=.8)
    for y in (-2.1, -.7, .7, 2.1):
        for q in (-1, 1):
            box((q * 1.16, y, 2.12), (.09, 1.12, .86), "glass", r=.8)
    box((0, 3.08, 2.0), (1.9, .10, 1.05), "glass", r=.8), box((0, 3.1, 2.82), (1.3, .08, .26), "ink", r=.6)
    for q in (-1, 1):
        ell((q * .85, 3.12, 1.0), (.17, .08, .17), "lamp"), ell((q * .9, -3.1, 1.1), (.13, .06, .16), "rlamp")
    A.part("body")
    return ao(A, .8)


if __name__ == "__main__":
    write(ROOT / "public/models/cars.bbm", [pickup(), van(), streife(), auto("car0", "rose", "rose", extra="koffer"), auto("car1", "sand", "plum"), auto("car2", "mint", "post", .3), auto("car3", "plum", "plum"), auto("taxi", "post", "post", .2, "taxi"), traktor(), bus(),
          wheel("rad", .52, .42), wheel("rad_van", .48, .36, "steel", "bank2"), wheel("rad_klein", .42, .30, "steel", "dark"), wheel("rad_trak", .85, .42, "cream", "bank2")])
