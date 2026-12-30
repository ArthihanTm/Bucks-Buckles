"""Landschaft, Bauten und Requisiten. Vorderseite zeigt nach -y (im Spiel +z)."""
from kit import *


def tree(kind, k):
    A = Asset(f"{kind}{k}")
    # Stamm mit Wurzelansatz: er ist das Hindernis und muss von der Strasse aus zu sehen sein
    loft([(0, 0, -.2), (0, 0, .02), (.03, 0, .22), (.05, 0, .7), (0, 0, 1.5)], [.24, .20, .145, .125, .10], "trunk", seg=12)
    for i in range(4):
        a = i * 1.6 + k + .4
        loft([(.05 * math.cos(a), .05 * math.sin(a), .20), (.20 * math.cos(a), .20 * math.sin(a), .03), (.33 * math.cos(a), .33 * math.sin(a), -.09)], [.07, .065, .03], "trunk", seg=7)
    if kind == "pine":
        n = 4 + k
        for i in range(n):
            f = i / (n - 1)
            r0, zz, nu, ph = 1.05 * (1 - f) ** .8 + .24, .98 + f * 1.86, 26, rnd.uniform(0, 6)
            vs, fs = [], []
            prof = ((.55, .02), (1.0, -.12), (1.03, .02), (.86, .22), (.50, .52), (.20, .80), (.02, .98))
            for rr, hh in prof:
                for j in range(nu):
                    a = 6.2832 * j / nu
                    w = abs(math.sin(a * 3.5 + ph))
                    q = r0 * rr * (1 + .13 * w * rr + .07 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, i + k * 5))))
                    vs.append((q * math.cos(a), q * math.sin(a), zz + hh * (1 - .25 * f) - .12 * w * rr))
            for r_ in range(len(prof) - 1):
                fs += [(r_ * nu + j, r_ * nu + (j + 1) % nu, (r_ + 1) * nu + (j + 1) % nu, (r_ + 1) * nu + j) for j in range(nu)]
            raw(vs, fs, "leaf")
    else:
        parts = []
        for i in range(10):
            a, f = i * 2.4 + k, i / 9
            d, r_ = .64 * math.sin(math.pi * (f * .8 + .1)), rnd.uniform(.42, .62) * (1.1 - .35 * f)
            parts.append(ell((d * math.cos(a), d * math.sin(a), 1.35 + f * 1.3), (r_, r_, r_ * .92), "leaf2", lump=.32))
        merge(parts, "leaf2" if k == 0 else "leaf3", .085, 2, 900)
    return ao(A.part(), .9)


def natur():
    out = [tree("pine", 0), tree("pine", 1), tree("puff", 0), tree("puff", 1)]
    for k in range(3):
        A = Asset(f"rock{k}")
        ell((0, 0, .18), (.62, .5 - k * .06, .40 + k * .08), "rock", .75, lump=.5, nu=16, nv=10)
        if k:
            ell((.5, .2, .08), (.30, .26, .20), "rock", .75, lump=.4, nu=12, nv=8)
        out.append(ao(A.part()))
    A = Asset("bush")
    merge([ell((.45 * math.cos(i * 2.4) * (i / 7) ** .5, .45 * math.sin(i * 2.4) * (i / 7) ** .5, .24), (rnd.uniform(.32, .48),) * 3, "leaf2", lump=.35) for i in range(7)], "leaf2", .07, 2, 520)
    out.append(ao(A.part(), .5))
    A = Asset("stump")
    loft([(0, 0, -.1), (0, 0, .32)], [.38, .28], "trunk", seg=14), loft([(0, 0, .30), (0, 0, .50), (.02, 0, .78)], [.285, .17, .03], "bite", seg=12)
    for i in range(5):
        box((rnd.uniform(-.7, .7), rnd.uniform(-.7, .7), .02), (.16, .07, .03), "bite", rot=(0, 0, rnd.uniform(0, 3)))
    out.append(ao(A.part()))
    A = Asset("corn")   # zwei Halme mit flachen, überhängenden Blättern; steht zu Hunderten
    for s in range(2):
        x, y, h = .17 * math.cos(s * 3.1 + .5), .17 * math.sin(s * 3.1 + .5), 1.55 + .28 * s
        loft([(x, y, -.1), (x + .04, y, h)], [.038, .022], "leaf3", seg=4, caps=False)
        vs, fs = [], []
        for i in range(6):
            a, z = i * 2.4 + s, .28 + i * h * .145
            d, q = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
            L = .62 - .05 * i
            for t_, up, w in ((0, 0, .035), (.35, .24, .075), (.72, .16, .06), (1, -.10, .006)):
                p = Vector((x, y, z)) + d * L * t_ + Vector((0, 0, up))
                vs += [p - q * w, p + q * w]
            o = i * 8
            for k in range(3):
                e = o + k * 2
                fs.append((e + 2, e + 3, e + 1, e))   # einseitig, Oberseite nach oben: das Material zeigt beide Seiten gleich hell
        raw(vs, fs, "leaf2" if s else "leaf3")
        ell((x + .08, y, h * .60), (.06, .06, .15), "straw", nu=6, nv=5)
        loft([(x + .04, y, h - .02), (x + .05, y, h + .20)], [.045, .006], "straw", seg=5)
    out.append(ao(A.part(), .5))
    A = Asset("wolke")
    merge([ell(((i / 9 - .5) * 6, rnd.uniform(-.5, .5), .4), (r_, r_ * .8, r_ * .8), "cloud") for i in range(10) for r_ in [.55 + .85 * math.sin(math.pi * i / 9) * rnd.uniform(.8, 1.1)]], "cloud", .16, 3, 700)
    out.append(ao(A.part(), 1.2, ground=False))
    A = Asset("boat")
    pts = [(-1.9 + 3.8 * t / 12, 0, .30 * abs(t / 6 - 1) ** 2.2) for t in range(13)]
    rad = [.05 + .78 * math.sin(math.pi * (t + .4) / 12.8) ** .65 for t in range(13)]
    loft(pts, rad, "bank2", seg=22, flat=(1, .62)), loft([(p[0] * .9, 0, p[2] + .30) for p in pts], [q * .84 for q in rad], "dark", seg=22, flat=(1, .3))
    for q in (-.6, .5):
        box((q, 0, .50), (.3, 1.35, .09), "plank")
    out.append(ao(A.part()))
    return out


def requisiten():
    out = []
    def fin(A, *a, **k):
        A.part()
        out.append(ao(A, *a, **k))
    A = Asset("rail")   # 2,3 m Feld, Nullpunkt in Feldmitte auf Fahrbahnhöhe + 0,55
    for y in (-1.15,):
        loft([(0, y, -.95), (.02, y, 0), (0, y, .58), (0, y, .64)], [.19, .175, .165, .10], "rail", seg=14)
        for z in (0, .44):
            ring((0, y, z), .185, .035, "sack", (0, 0, 1), 14, 6)
    for z in (0, .44):
        loft([(0, -1.3, z), (0, 0, z - .03), (0, 1.3, z)], [.08, .095, .08], "rail", seg=10)
    fin(A, .6, ground=False)
    A = Asset("railstub")
    loft([(0, -1.15, -.95), (0, -1.15, -.25), (0, -1.15, -.20)], [.21, .20, .19], "rail", seg=14), loft([(0, -1.15, -.22), (.01, -1.15, -.08), (.03, -1.15, .04), (.05, -1.15, .18)], [.195, .13, .08, .02], "bite", seg=10)
    for _ in range(6):
        box((rnd.uniform(.1, 1.0), rnd.uniform(-1.2, .8), -.53), (.15, .07, .03), "bite", rot=(0, 0, rnd.uniform(0, 3)))
    fin(A, .6, ground=False)
    A = Asset("hazard")
    for q in range(4):
        ell((0, 0, 1.35 * (q + .5) / 4), (.30, .30, .175), "red" if q % 2 else "post", 1, e2=.35, nu=22, nv=10)
    ell((0, 0, 1.36), (.24, .24, .07), "red")
    fin(A)
    A = Asset("fence")
    for i in range(6):
        x = -1.5 + i * .6
        box((x, 0, .5 + .04 * (i % 2)), (.34, .09, 1.02), "post", rot=(0, rnd.uniform(-.05, .05), 0), r=.6), ell((x, 0, 1.02 + .04 * (i % 2)), (.17, .045, .15), "post", .9)
    for z in (.3, .75):
        box((0, .08, z), (3.4, .07, .12), "rail")
    fin(A)
    A = Asset("fencebit")
    for i in range(6):
        loft([(-1.5 + i * .6, 0, -.1), (-1.5 + i * .6, 0, .14), (-1.48 + i * .6, 0, .30)], [.13, .11, .02], "bite", seg=8)
    fin(A)
    A = Asset("crate")
    box((0, 0, .5), (1.0, 1.0, .92), "plank2", r=.12)
    for s in (-1, 1):
        for z in (.12, .9):
            box((0, s * .52, z), (1.12, .08, .16), "plank"), box((s * .52, 0, z), (.08, 1.12, .16), "plank")
        box((0, s * .53, .5), (.14, .06, 1.1), "plank", rot=(0, .75, 0))
    fin(A)
    A = Asset("barrel")
    loft([(0, 0, 0), (0, 0, .06), (0, 0, .52), (0, 0, .98), (0, 0, 1.04)], [.42, .45, .455, .45, .42], "steel", seg=24)
    for z in (.08, .36, .68, .98):
        ring((0, 0, z), .452, .025, "truck", (0, 0, 1), 24, 6)
    ell((0, 0, 1.03), (.37, .37, .02), "dark")
    fin(A)
    A = Asset("bale")
    loft([(-.62, 0, .92), (-.58, 0, .92), (.58, 0, .92), (.62, 0, .92)], [.80, .92, .92, .80], "straw", seg=26, ref=(0, 0, 1))
    for x in (-.3, .3):
        ring((x, 0, .92), .925, .02, "belt", (1, 0, 0), 26, 6)
    fin(A)
    A = Asset("silo")
    loft([(0, 0, 0), (0, 0, 6.6)], [2.1, 2.1], "bank", seg=30), ell((0, 0, 6.6), (2.2, 2.2, 1.5), "bank2")
    for z in (1.2, 2.8, 4.4, 6.0):
        ring((0, 0, z), 2.12, .06, "steel", (0, 0, 1), 30, 6)
    for i in range(12):
        box((1.1, -1.95, .5 + i * .5), (.5, .07, .07), "steel")
    fin(A, 1.4)
    A = Asset("cart")
    box((0, 0, .85), (1.7, 2.7, .14), "plank"), box((-.85, 0, 1.12), (.1, 2.7, .42), "plank2"), box((.85, 0, 1.12), (.1, 2.7, .42), "plank2"), box((0, 1.35, 1.12), (1.75, .1, .42), "plank2")
    for s in (-1, 1):
        ring((s * .98, 0, .55), .46, .07, "rail", (1, 0, 0), 22, 8)
        for i in range(4):
            a = i * .785
            box((s * .98, 0, .55), (.06, .9, .08), "rail", rot=(a, 0, 0))
        loft([(s * .5, -1.35, .85), (s * .4, -2.3, .3)], .05, "rail", seg=8)
    for i in range(9):
        ell((rnd.uniform(-.55, .55), rnd.uniform(-1, 1), 1.12), (.34, .34, .28), "leaf3" if i % 3 else "bank2", lump=.2)
    fin(A)
    A = Asset("logs")
    for z, xs in ((.28, (-.56, 0, .56)), (.76, (-.28, .28)), (1.22, (0,))):
        for x in xs:
            loft([(x, -1.65, z), (x, 1.65, z)], .27, "trunk", seg=14), ell((x, -1.70, z), (.22, .05, .22), "bite"), ell((x, 1.70, z), (.22, .05, .22), "bite")
    fin(A)
    A = Asset("milk")
    for x, y in ((-.25, -.5), (.25, -.1), (-.2, .4)):
        loft([(x, y, 0), (x, y, .62), (x, y, .80), (x, y, .86), (x, y, 1.02), (x, y, 1.04)], [.25, .26, .15, .14, .17, .12], "steel", seg=18)
    fin(A)
    A = Asset("pole")
    loft([(0, 0, -.3), (.05, 0, 2.6), (0, 0, 6.4)], [.17, .15, .10], "trunk", seg=10), box((0, 0, 5.8), (2.0, .14, .15), "trunk")
    for q in (-.85, .85):
        ell((q, 0, 5.98), (.07, .07, .11), "post", nu=10, nv=6)
    fin(A)
    A = Asset("hebel")
    box((0, 0, .06), (.9, .6, .14), "steel", r=.5), box((0, 0, .30), (.42, .34, .4), "red", r=.5)
    A.part("body")
    loft([(0, 0, .4), (0, 0, 1.25)], .04, "steel", seg=10), ell((0, 0, 1.32), (.13, .13, .13), "red")
    A.part("arm", (0, 0, .4), "body")
    out.append(ao(A))
    A = Asset("weiche")
    loft([(0, 0, 0), (0, 0, 1.55)], .06, "trunk", seg=10), ell((0, 0, 1.58), (.09, .09, .07), "red")
    A.part("body")
    box((.42, 0, 1.25), (.86, .07, .30), "mail", r=.6), raw([(x, y, z) for y in (-.035, .035) for x, z in ((.80, 1.02), (1.12, 1.25), (.80, 1.48))], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "red")
    A.part("arm", (0, 0, 1.25), "body")
    out.append(ao(A))
    A = Asset("kegel")
    loft([(0, 0, .04), (0, 0, .30), (0, 0, .62), (0, 0, .78)], [.20, .145, .075, .035], "red", seg=16), box((0, 0, .03), (.50, .50, .06), "dark", r=.5), loft([(0, 0, .34), (0, 0, .50)], [.145, .108], "post", seg=16)
    fin(A)
    A = Asset("schranke")
    for s in (-1, 1):
        for q in (-.35, .35):
            loft([(s * 1.1, q, 0), (s * 1.1, 0, 1.0)], .05, "steel", seg=8)
    for i in range(6):
        box((-1.25 + i * .5, 0, .95), (.52, .08, .30), "red" if i % 2 else "post", r=.3)
    ell((-1.1, 0, 1.2), (.12, .08, .12), "rlamp"), ell((1.1, 0, 1.2), (.12, .08, .12), "rlamp")
    fin(A)
    A = Asset("feder")   # Fahne am Tor
    loft([(0, 0, 0), (0, 0, 3.0)], .05, "trunk", seg=8)
    A.part("body")
    vs, fs = [], []
    for j in range(5):
        for i in range(9):
            vs.append((i * .16, .10 * math.sin(i * .9), 2.2 + j * .16 * (1 - i * .06)))
    raw(vs, [(j * 9 + i, j * 9 + i + 1, j * 9 + i + 10, j * 9 + i + 9) for j in range(4) for i in range(8)] + [(j * 9 + i + 9, j * 9 + i + 10, j * 9 + i + 1, j * 9 + i) for j in range(4) for i in range(8)], "red")
    A.part("tuch", (0, 0, 2.5), "body")
    out.append(ao(A, ground=False))
    return out


def tresortuer(name, c):
    A = Asset(name)   # Rahmen, Tür schwenkt um die linke Angel
    ring((0, 0, 0), 1.18, .20, "steel", (0, 1, 0), 34, 12), ell((0, .22, 0), (1.12, .10, 1.12), "black", nu=34)
    for i in range(12):
        ell((1.18 * math.cos(i * .5236), -.18, 1.18 * math.sin(i * .5236)), (.06, .05, .06), "dark", nu=8, nv=6)
    A.part("body")
    loft([(0, -.05, 0), (0, -.10, 0), (0, -.24, 0), (0, -.30, 0)], [1.04, 1.08, 1.06, .92], "steel", seg=36), ring((0, -.32, 0), .74, .05, c, (0, 1, 0), 30, 8)
    ell((0, -.36, 0), (.20, .10, .20), c)
    for i in range(3):
        a = i * 1.0472
        loft([(.48 * math.cos(a), -.42, .48 * math.sin(a)), (-.48 * math.cos(a), -.42, -.48 * math.sin(a))], .045, "steel", seg=8)
    ring((0, -.42, 0), .48, .045, "steel", (0, 1, 0), 26, 8)
    for q in (-1, 1):   # Zahnemblem
        box((q * .10, -.33, .60), (.16, .05, .26), "tooth", r=.6)
    A.part("tuer", (-1.12, -.1, 0), "body")
    return ao(A, .6, ground=False)


def bank():
    A = Asset("bank")   # Nullpunkt: Boden Mitte, Front bei y = -3,4
    b = lambda c, s, m, r=.18, **k: box(c, s, m, r=r, **k)
    b((0, .2, 2.7), (9.0, 6.0, 5.4), "bank", .12), b((0, -.2, .15), (10, 7.6, .5), "rock", .5)
    for i, x in enumerate((-3.95, -2.55, 5.0 - .55)):
        t = (.05, -.06, .07)[i]
        loft([(x + t * q / 8, -3.35, .4 + .52 * q) for q in range(9)], [.36 + .15 * math.sin(math.pi * q / 8) for q in range(9)], "bank", seg=20), b((x, -3.35, .5), (1.05, 1.05, .28), "bank", .5), b((x + t, -3.35, 4.65), (1.05, 1.05, .28), "bank", .5)
    b((0, -.4, 5.35), (10.2, 7.4, .7), "bank", .5)
    vs = [(x, y, z) for y in (-4.2, 3.6) for x, z in ((-5.5, 5.6), (5.5, 5.6), (.15, 8.2))]
    o = raw(vs, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "bank2")
    m = o.modifiers.new("b", "BEVEL")
    m.width, m.segments, m.limit_method = .38, 3, "NONE"
    ell((.05, -4.16, 6.55), (.62, .12, .62), "steel"), box((-.08, -4.28, 6.52), (.26, .05, .5), "tooth", r=.6), box((.20, -4.28, 6.52), (.26, .05, .5), "tooth", r=.6)
    b((0, -4.12, 5.35), (7.6, .12, .56), "mail", .5), text("SMALL TOWN SAVINGS", (0, -4.2, 5.35), .46)
    for x in (-3.2,):
        b((x, -2.84, 2.6), (1.1, .16, 1.9), "glass", .5), b((x, -2.9, 1.55), (1.4, .26, .18), "bank", .5)
    # Sammelbecken: führt vom Tresor an den Hang, teilt sich an der Weiche
    b((0, -5.2, 1.15), (3.2, 4.0, .22), "plank", .4)
    for q in (-1, 1):
        b((q * 1.6, -4.7, 1.55), (.16, 3.0, .95), "plank2", .4)
        for y in (-3.9, -6.6):
            loft([(q * 1.3, y, -.6), (q * 1.3, y, 1.1)], .13, "rail", seg=10)
    b((0, -7.1, 1.5), (.9, .16, .75), "plank2", .4)
    A.part("body")
    return ao(A, 1.6)


def muehle():
    A = Asset("mill")
    b = lambda c, s, m, r=.18, **k: box(c, s, m, r=r, **k)
    b((0, 0, 1.2), (6.0, 6.4, 3.0), "rock", .16), b((0, 0, 3.9), (6.3, 6.6, 3.0), "plank", .10), b((0, 0, 2.62), (6.6, 6.9, .3), "rail", .5)
    vs = [(x, y, z) for y in (-3.9, 3.9) for x, z in ((-3.9, 5.1), (3.9, 5.1), (0, 8.4))]
    o = raw(vs, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "bank2")
    m = o.modifiers.new("b", "BEVEL")
    m.width, m.segments, m.limit_method = .35, 3, "NONE"
    for s in (-1, 1):
        for x in (-2, 0, 2):
            b((x, s * 3.36, 4.0), (.2, .14, 2.7), "rail", .4)
    b((-1.0, -3.4, 4.0), (1.0, .16, 1.2), "glass", .5), b((1.2, -3.3, 1.1), (1.4, .25, 2.2), "rail", .4), ell((1.6, -3.46, 1.1), (.08, .06, .08), "steel")
    loft([(-1.6, 1, 6.6), (-1.6, 1, 8.6)], [.42, .38], "rock", seg=14)
    loft([(3.0, 0, 1.1), (4.9, 0, 1.1)], .22, "rail", seg=12)
    A.part("body")
    for x in (3.55, 4.65):
        ring((x, 0, 1.1), 2.9, .15, "rail", (1, 0, 0), 32, 8), ring((x, 0, 1.1), .55, .12, "rail", (1, 0, 0), 16, 8)
        for i in range(8):
            a = i * .7854
            loft([(x, .5 * math.cos(a), 1.1 + .5 * math.sin(a)), (x, 2.9 * math.cos(a), 1.1 + 2.9 * math.sin(a))], .10, "rail", seg=8)
    for i in range(16):
        a = i * .3927
        box((4.1, 2.75 * math.cos(a), 1.1 + 2.75 * math.sin(a)), (1.15, .62, .10), "plank", rot=(a, 0, 0))
    A.part("rad", (4.1, 0, 1.1), "body")
    return ao(A, 1.4, solo=("rad",))


def biberform(c, s, m="fur", belly="furl"):
    """Grobe, aufgeblasene Biberform für Attrappen."""
    c = Vector(c)
    p = lambda x, y, z: c + Vector((x, y, z)) * s
    ell(p(0, 0, .42), (.42 * s, .38 * s, .42 * s), m), ell(p(0, -.02, .92), (.33 * s, .31 * s, .30 * s), m), ell(p(0, -.14, .40), (.32 * s, .27 * s, .30 * s), belly), ell(p(0, -.26, .84), (.19 * s, .14 * s, .13 * s), belly)
    ell(p(0, -.39, .90), (.07 * s, .05 * s, .05 * s), "black")
    for q in (-1, 1):
        box(p(q * .05, -.35, .70), (.085 * s, .05 * s, .17 * s), "tooth", r=.5), ell(p(q * .12, -.26, 1.03), (.09 * s, .06 * s, .11 * s), "white"), ell(p(q * .11, -.315, 1.02), (.026 * s, .015 * s, .032 * s), "black", nu=10, nv=8), ell(p(q * .24, 0, 1.16), (.08 * s, .05 * s, .08 * s), m)


def figuren():
    out = []
    A = Asset("mascot")
    box((0, 0, .1), (1.6, 1.6, .3), "dark", r=.8), biberform((0, 0, .2), 2.6)
    A.part("body")
    for q in (-1, 1):   # beide Arme zeigen in dieselbe, falsche Richtung
        loft([(q * .85, -.1, 1.9), (q * .5 + 1.0, -.35, 2.1 + q * .12), (q * .3 + 2.1, -.3, 2.2 + q * .2)], [.24, .22, .26], "fur", seg=14), ell((q * .3 + 2.35, -.3, 2.22 + q * .2), (.30, .16, .22), "glove")
    A.part("arme", (0, 0, 1.9), "body")
    out.append(ao(A, 1.0))
    A = Asset("scarecrow")
    loft([(0, 0, -.2), (0, 0, 1.6)], .08, "trunk", seg=10), loft([(-1.2, 0, 1.75), (1.2, 0, 1.75)], .07, "trunk", seg=10), biberform((0, 0, 1.0), 1.25, "straw", "sack")
    loft([(0, 0, 1.28), (0, 0, 1.75)], [.56, .50], "truck", seg=22, flat=(1, .95))
    for q in (-1, 1):
        for i in range(5):
            loft([(q * 1.15, 0, 1.75), (q * 1.45, (i - 2) * .09, 1.68 + (i % 2) * .12)], .02, "straw", seg=5)
    A.part("body")
    ell((0, 0, 2.52), (.30, .30, .20), "hat"), ell((0, -.02, 2.44), (.38, .42, .04), "hat"), loft([(0, .29 * math.cos(a), 2.52 + .21 * math.sin(a)) for a in [math.pi * i / 10 for i in range(11)]], .04, "vest", seg=8)
    A.part("hut", (0, 0, 2.42), "body")
    out.append(ao(A, .8))
    A = Asset("pipehead")   # Grosses Umleitungsrohr der Bankgesellschaft
    loft([(0, 3, 1.6), (0, 0, 1.6), (0, -.1, 1.6)], [1.7, 1.7, 1.95], "steel", seg=30), ell((0, -.15, 1.6), (1.6, .1, 1.6), "black", nu=30), ring((0, -.12, 1.6), 1.85, .18, "blue", (0, 1, 0), 30, 10)
    box((0, .6, 3.7), (2.6, .12, .9), "mail", r=.4), box((0, .55, 3.7), (2.0, .08, .16), "ink"), ell((1.95, 0, 2.6), (.3, .3, .3), "blue")
    out.append(ao(A.part(), 1.2))
    A = Asset("tor")   # Einfahrt des Verstecks: zwei schiefe Stämme, ein Brett, ein Pfeil am Boden
    for q in (-1, 1):
        loft([(q * 5.2, 0, -.3), (q * 5.1, .1, 2.6), (q * 4.95, 0, 5.4)], [.46, .40, .34], "trunk", seg=14), loft([(q * 4.95, 0, 5.3), (q * 4.95, 0, 5.7), (q * 4.97, 0, 6.2)], [.35, .2, .03], "bite", seg=10)
    loft([(-5.4, 0, 5.0), (0, .05, 5.25), (5.4, 0, 4.95)], [.28, .32, .28], "trunk", seg=12), box((0, -.25, 4.55), (4.6, .16, 1.0), "mail", r=.4), text("KEIN VERSTECK", (0, .85, 4.55), .5, back=True), text("KEIN VERSTECK", (0, -.35, 4.55), .5, rot=-.02), box((0, .75, 4.55), (4.6, .16, 1.0), "mail", r=.4)
    for q in (-1.9, 1.9):
        loft([(q, -.1, 5.2), (q, -.22, 4.95)], .03, "steel", seg=6), ell((q, -.36, 4.55), (.06, .04, .06), "steel", nu=10, nv=6)
    for q in (-1, 1):
        ell((q * 4.4, -.35, 3.6), (.18, .18, .26), "lamp"), loft([(q * 4.4, -.35, 3.85), (q * 4.4, -.35, 4.1), (q * 4.95, 0, 4.2)], .03, "dark", seg=6)
    out.append(ao(A.part(), 1.2))
    return out


def heim():
    out = []
    b = lambda c, s, m, r=.2, **k: box(c, s, m, r=r, **k)
    A = Asset("werkstatt")
    b((0, 1, 2.2), (8, 6, 4.4), "plank", .08), b((0, -2.06, 1.7), (4.2, .2, 3.3), "dark", .3)
    vs = [(x, y, z) for y in (-2.9, 4.6) for x, z in ((-4.6, 4.2), (4.6, 4.2), (-.4, 6.9))]
    o = raw(vs, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "truck")
    m = o.modifiers.new("b", "BEVEL")
    m.width, m.segments, m.limit_method = .3, 3, "NONE"
    b((0, -3.1, 3.75), (3.8, .14, .8), "mail", .5), text("WERKSTATT", (0, -3.19, 3.75), .5, rot=.02), loft([(-2.15, -2.15, 0), (-2.15, -2.15, 3.5), (2.15, -2.15, 3.5), (2.15, -2.15, 0)], .14, "cream", seg=10)
    b((3.0, -2.6, .5), (1.6, .8, 1.0), "plank2"), b((3.0, -2.6, 1.05), (1.8, 1.0, .12), "rail", .5), ring((-3.1, -2.5, .5), .34, .17, "tire", (0, 0, 1), 20, 10), ring((-3.1, -2.5, .82), .34, .17, "tire", (0, 0, 1), 20, 10)
    loft([(3.2, -2.6, 1.1), (3.2, -2.6, 1.5)], [.12, .16], "red", seg=12)
    out.append(ao(A.part(), 1.6))
    A = Asset("schiefhaus")
    for i, (z, w, t, mm) in enumerate(((1.3, 5.0, .05, "sand"), (3.7, 4.4, -.09, "rose"), (5.7, 3.4, .10, "mint"))):
        b((.25 * i * (-1) ** i, 0, z), (w, w * .85, 2.3), mm, .14, rot=(0, t, 0))
        for x in (-1, 1):
            b((x * w * .24 + .25 * i * (-1) ** i, -w * .43, z + .15), (.9, .14, 1.0), "glass", .5, rot=(0, t, 0))
        b((.2 * i, 0, z + 1.2), (w + .5, w * .85 + .5, .22), "rail", .6, rot=(0, t, 0))
    vs = [(x, y, z) for y in (-2.1, 2.1) for x, z in ((-2.2, 6.9), (2.5, 7.1), (.4, 9.2))]
    o = raw(vs, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "bank2")
    m = o.modifiers.new("b", "BEVEL")
    m.width, m.segments, m.limit_method = .3, 3, "NONE"
    b((0, -2.2, .9), (1.2, .2, 1.9), "bank2", .4), loft([(2.6, -1.2, 0), (2.2, -1.2, 5.4)], .12, "rail", seg=10), loft([(-3.0, .8, 0), (-2.0, .8, 4.6)], .13, "rail", seg=10), loft([(-1.2, .6, 7.2), (-1.3, .6, 9.4)], [.32, .28], "rock", seg=12)
    out.append(ao(A.part(), 1.6))
    A = Asset("grosstresor")   # viel zu gross für sehr wenig Geld, vorne offen
    for q in (-1, 1):
        b((q * 2.9, 0, 2.4), (.5, 4.4, 4.8), "steel", .4)
    b((0, 2.1, 2.4), (6, .4, 4.8), "steel", .4), b((0, 0, 4.8), (6.4, 4.8, .5), "steel", .5), b((0, 0, .08), (5.6, 4.2, .2), "dark", .4)
    A.part("body")
    b((1.5, 0, 0), (3.0, .5, 4.6), "steel", .5), ring((1.5, -.3, 0), .8, .08, "red", (0, 1, 0), 26, 8), ell((1.5, -.32, 0), (.24, .14, .24), "red")
    for i in range(3):
        a = i * 1.0472
        loft([(1.5 + .8 * math.cos(a), -.36, .8 * math.sin(a)), (1.5 - .8 * math.cos(a), -.36, -.8 * math.sin(a))], .06, "steel", seg=8)
    P = A.part("tuer", (0, 0, 0), "body").parts[-1]
    P["V"], P["pivot"] = P["V"] + np.array((-2.9, -2.3, 2.4), np.float32), Vector((-2.9, -2.3, 2.4))
    out.append(ao(A, 1.6))
    A = Asset("kartenbrett")
    for q in (-1, 1):
        loft([(q * 1.5, 0, 0), (q * 1.45, 0, 2.7)], .09, "trunk", seg=10)
    b((0, 0, 1.7), (3.0, .12, 1.7), "plank", .3), b((-.1, -.08, 1.7), (2.5, .04, 1.35), "paper", .4)
    loft([(-1.0, -.12, 1.3), (-.5, -.12, 1.9), (.1, -.12, 1.5), (.6, -.12, 2.0), (.95, -.12, 1.75)], .025, "red", seg=6), b((-1.0, -.12, 1.28), (.22, .05, .18), "bank2", .5), b((.95, -.12, 1.75), (.2, .05, .3), "blue", .5), ell((.6, -.13, 2.02), (.05, .04, .05), "red")
    out.append(ao(A.part(), .8))
    A = Asset("statue")
    b((0, 0, .5), (2.6, 2.6, 1.0), "rock", .3), b((0, 0, 1.3), (1.9, 1.9, .7), "bank", .3), b((0, -.98, 1.3), (1.4, .08, .42), "mail", .5), biberform((0, .1, 1.6), 2.5, "steel", "steel")
    loft([(-.8, 0, 3.0), (-1.1, -.4, 4.0), (-.9, -.5, 4.8)], [.24, .2, .18], "steel", seg=12)
    out.append(ao(A.part(), 1.2))
    A = Asset("biberbau")
    for i in range(70):
        a, f = i * 2.4, (i / 70) ** .7
        r_, z = 5.2 * f, 3.6 * (1 - f * f)
        p = Vector((r_ * math.cos(a), r_ * math.sin(a), z))
        d = Vector((math.cos(a + rnd.uniform(-.7, .7)), math.sin(a + rnd.uniform(-.7, .7)), -.5 * f)).normalized()
        loft([p - d * 1.2, p + d * 1.3], [rnd.uniform(.16, .26), rnd.uniform(.12, .2)], rnd.choice(["trunk", "rail", "plank2"]), seg=8)
    ell((0, 0, .6), (4.6, 4.6, 2.9), "soil", nu=26), b((0, -4.7, 1.2), (1.9, .4, 2.4), "bank2", .5), ell((.55, -4.95, 1.2), (.1, .08, .1), "steel"), loft([(1.4, .5, 3.2), (1.4, .5, 5.2)], [.4, .34], "steel", seg=12)
    for q in (-2.4, 2.4):
        ell((q, -4.0, 1.9), (.5, .25, .5), "lamp")
    out.append(ao(A.part(), 1.4))
    A = Asset("glas")
    loft([(0, 0, 0), (0, 0, .1), (0, 0, .7), (0, 0, .85), (0, 0, .95)], [.30, .36, .36, .28, .30], "glass", seg=22)
    out.append(ao(A.part()))
    A = Asset("urkunde")
    b((0, 0, 0), (1.3, .08, .95), "rail", .4), b((0, -.05, 0), (1.08, .03, .74), "paper", .3), ell((.32, -.08, -.2), (.13, .03, .13), "red"), b((0, -.07, .2), (.7, .01, .07), "ink"), b((-.08, -.07, .05), (.8, .01, .03), "ink"), b((-.12, -.07, -.05), (.7, .01, .03), "ink")
    out.append(ao(A.part(), ground=False))
    A = Asset("leine")   # Wäscheleine mit drei Warnwesten und einer Socke
    for q in (-1, 1):
        loft([(q * 2.7, 0, -.2), (q * 2.74, 0, 1.2), (q * 2.6, 0, 2.5)], [.13, .11, .09], "trunk", seg=10), loft([(q * 2.6, -.4, 2.3), (q * 2.6, .4, 2.34)], .055, "rail", seg=8)
    sag = lambda x: 2.32 - .26 * (1 - (x / 2.6) ** 2)
    loft([(-2.6 + i * .52, 0, sag(-2.6 + i * .52)) for i in range(11)], .018, "sack", seg=6)
    for x, r in ((-1.55, .06), (-.15, -.05), (1.2, .08)):
        z = sag(x)
        loft([(x + r * .2, 0, z - .02), (x + r * .6, 0, z - .28), (x + r, .02, z - .62), (x + r * 1.2, .05, z - .92)], [.34, .40, .43, .45], "vest", seg=20, flat=(1, .24), ref=(0, 1, 0))
        for d in (.42, .66):
            ring((x + r * d, .02, z - d), .425, .045, "cream", (0, 0, 1), 22, 8) if False else loft([(x + r * d, .02, z - d + .05), (x + r * d, .02, z - d - .05)], [.435, .44], "cream", seg=20, flat=(1, .26), ref=(0, 1, 0))
        for s in (-.2, .2):
            b((x + s, 0, z + .03), (.05, .07, .16), "plank", .5)
    z = sag(2.15)
    loft([(2.15, 0, z), (2.16, 0, z - .34), (2.12, .02, z - .46), (1.95, .02, z - .52)], [.085, .08, .10, .07], "blue", seg=10), b((2.15, 0, z + .03), (.05, .07, .16), "plank", .5)
    out.append(ao(A.part(), .8))
    A = Asset("feuer")   # Feuerstelle mit Pfanne
    for i in range(9):
        a = i * math.tau / 9
        ell((math.cos(a) * .72, math.sin(a) * .72, .10), (.21, .17, .16 + .03 * (i % 3)), "rock", lump=.12)
    ell((0, 0, .03), (.6, .6, .06), "black")
    for i in range(4):
        a = i * math.pi / 4 + .2
        loft([(math.cos(a) * -.5, math.sin(a) * -.5, .08), (math.cos(a) * .5, math.sin(a) * .5, .30)], .075, "trunk", seg=9)
    for i in range(3):
        a = i * math.tau / 3
        loft([(math.cos(a) * .82, math.sin(a) * .82, .0), (math.cos(a) * .05, math.sin(a) * .05, 1.55)], .035, "steel", seg=7)
    loft([(0, 0, 1.5), (0, 0, .86)], .018, "dark", seg=6), loft([(0, 0, .48), (0, 0, .54), (0, 0, .74), (0, 0, .86)], [.16, .28, .34, .33], "dark", seg=20), ell((0, 0, .84), (.30, .30, .04), "leaf"), loft([(.12, .05, .8), (.26, .12, 1.2)], .025, "plank", seg=7)
    out.append(ao(A.part(), .6))
    A = Asset("sofa")   # Vom Sperrmüll, federt noch
    b((0, 0, .36), (2.1, .95, .40), "truck", .6), b((0, -.42, .78), (2.1, .28, .86), "truck", .8)
    for q in (-1, 1):
        b((q * 1.05, .02, .56), (.30, 1.0, .62), "truck", .9), ell((q * .5, .1, .62), (.50, .44, .15), "mail", .6), b((q * .9, .36, .08), (.12, .12, .2), "trunk", .4)
    b((-.55, -.26, .86), (.42, .05, .34), "sack", .4, rot=(.12, 0, .1)), loft([(.7, .3, .72 + .05 * (i % 2)) if i == 0 else (.7 + .06 * math.cos(i * 1.7), .3 + .06 * math.sin(i * 1.7), .70 + i * .035) for i in range(9)], .016, "steel", seg=6)
    out.append(ao(A.part(), .8))
    return out


if __name__ == "__main__":
    write(ROOT / "public/models/welt.bbm", natur() + requisiten() + [bank(), muehle(), tresortuer("tresor", "red"), tresortuer("tresor2", "blue")] + figuren() + heim())
