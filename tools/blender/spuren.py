"""Spuren der Crew: Die Biber sichern ihre Fluchtstrecke wie eine angemeldete Baustelle.
Roter Zurrgurt, Schnalle, helle Bissstelle und Schiene sind die vier Zeichen. Vorderseite zeigt nach -y."""
from kit import *


def zurr(c, rx, ry, b=.055, d=.018, tilt=(0, 0, 0), n=20):
    """Flacher Gurt rund um eine senkrechte Achse"""
    R = Euler(tilt).to_matrix()
    return loft([Vector(c) + R @ Vector((rx * math.cos(a), ry * math.sin(a), 0)) for a in [6.2832 * i / n for i in range(n)]], b, "belt", seg=6, closed=True, flat=(d / b, 1), ref=(0, 0, 1))


def gurt(pts, b=.055, d=.018, ref=(0, 1, 0)):
    return loft(pts, b, "belt", seg=8, flat=(d / b, 1), ref=ref)


def schnalle(c, s=.2, rot=(0, 0, 0)):
    """Die Riesenschnalle der Crew, nur kleiner"""
    R = Euler(rot).to_matrix()
    box(c, (s, s * .30, s * .82), "steel", rot=rot, r=.45, seg=2), box(Vector(c) + R @ Vector((0, -s * .13, 0)), (s * .56, s * .16, s * .42), "dark", rot=rot, r=.4, seg=1), box(Vector(c) + R @ Vector((0, -s * .20, 0)), (s * .34, s * .14, s * .24), "red", rot=rot, r=.5, seg=1)


def spaene(n, r, z=.02):
    for _ in range(n):
        a = rnd.uniform(0, 6.28)
        q = rnd.uniform(.4, 1) * r
        box((q * math.cos(a), q * math.sin(a), z), (.15, .07, .03), "bite", rot=(rnd.uniform(-.2, .2), 0, rnd.uniform(0, 3)), seg=1)


def verband(r, z0, z1, yaw=0.0, n=3):
    """Schienen aus Latten rund um eine genagte Stelle, zwei Gurte, eine Schnalle"""
    for i in range(n):
        a = yaw + i * 6.2832 / n + .5
        box(((r + .03) * math.cos(a), (r + .03) * math.sin(a), (z0 + z1) / 2), (.045, .10, z1 - z0), "plank", rot=(0, 0, a), r=.4, seg=1)
    for z in (z0 + .10, z1 - .10):
        zurr((0, 0, z), r + .065, r + .065, .035, .012, n=14)
    schnalle(((r + .10) * math.sin(yaw), -(r + .10) * math.cos(yaw), z1 - .10), .13, (0, 0, yaw))


def stamm(k, genagt):
    if genagt:
        loft([(0, 0, -.2), (0, 0, .02), (.01, 0, .16), (.01, 0, .30)], [.24, .20, .155, .145], "trunk", seg=12), loft([(.01, 0, .28), (.02, 0, .37), (.03, 0, .45), (.03, 0, .53), (.03, 0, .62)], [.143, .095, .058, .09, .135], "bite", seg=12, caps=False)
        loft([(.03, 0, .60), (.04, 0, .85), (0, 0, 1.5)], [.137, .125, .10], "trunk", seg=12), verband(.135, .16, .80, .6 + k), spaene(7, .55)
    else:
        loft([(0, 0, -.2), (0, 0, .02), (.03, 0, .22), (.05, 0, .7), (0, 0, 1.5)], [.24, .20, .145, .125, .10], "trunk", seg=12)
    for i in range(4):
        a = i * 1.6 + k + .4
        loft([(.05 * math.cos(a), .05 * math.sin(a), .20), (.20 * math.cos(a), .20 * math.sin(a), .03), (.33 * math.cos(a), .33 * math.sin(a), -.09)], [.07, .065, .03], "trunk", seg=7)


def baum(kind, k):
    """Variante 2 ist angenagt und fachgerecht verbunden"""
    A = Asset(f"{kind}{k}")
    stamm(k, k == 2)
    if kind == "pine":
        n, bend = (4, 5, 5)[k], (.16, -.12, .30)[k]
        for i in range(n):
            f = i / (n - 1)
            r0, zz, nu, ph = 1.05 * (1 - f) ** .8 + .24, (1.12, 1.12, 1.24)[k] + f * 1.78, 26, rnd.uniform(0, 6)
            cx, tl = bend * f * f, rnd.uniform(-.07, .07)
            vs, fs = [], []
            prof = ((.55, .02), (1.0, -.13), (1.04, .02), (.86, .22), (.50, .52), (.20, .80), (.02, .98))
            for rr, hh in prof:
                for j in range(nu):
                    a = 6.2832 * j / nu
                    w = abs(math.sin(a * 3.5 + ph))
                    q = r0 * rr * (1 + .17 * w * rr + .10 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, i + k * 5))))
                    vs.append((cx + q * math.cos(a) + hh * bend * .5 * f, q * math.sin(a), zz + hh * (1 - .25 * f) - .16 * w * rr + tl * math.cos(a + i) * rr * 2))
            for r_ in range(len(prof) - 1):
                fs += [(r_ * nu + j, r_ * nu + (j + 1) % nu, (r_ + 1) * nu + (j + 1) % nu, (r_ + 1) * nu + j) for j in range(nu)]
            raw(vs, fs, "leaf")
    else:
        parts = []
        for i in range(10):
            a, f = i * 2.4 + k, i / 9
            d, r_ = .66 * math.sin(math.pi * (f * .8 + .1)), rnd.uniform(.42, .64) * (1.12 - .35 * f)
            parts.append(ell((d * math.cos(a) + .12 * k * f, d * math.sin(a), 1.35 + f * (1.2 + .2 * k)), (r_, r_, r_ * .86), "leaf2", lump=.34))
        merge(parts, ("leaf2", "leaf3", "leaf2")[k], .085, 2, 900)
    return ao(A.part(), .9)


def kissen(k):
    """Felskissen: liegen in Lagen am Hang wie gestapelte Polster"""
    A = Asset(f"kissen{k}")
    w = (1.75, 1.35, 1.0)[k]
    ell((0, 0, 0), (w, .85, .52), "kissen", .82, e2=.72, lump=.30, nu=18, nv=9)
    if k == 0:
        ell((w * .72, .1, -.10), (.8, .62, .40), "kissen", .85, e2=.75, lump=.3, nu=14, nv=8)
    return ao(A.part(), .9, ground=False)


def tafel(name, zeilen, w, h, size, lean=.04, pfosten=2, pfeil=0, hoch=1.35):
    """Handgemalte Tafel aus ungleichen Latten, am Rand angebissen"""
    A = Asset(name)
    n, size = max(2, round(h / .30)), min(size, (w - .26) / (.70 * max(map(len, zeilen))))   # Schrift bleibt auf dem Brett
    for i in range(n):
        z = hoch - h / 2 + (i + .5) * h / n
        box((rnd.uniform(-.05, .05), -.06, z), (w + rnd.uniform(-.10, .10), .07, h / n * .96), "post", rot=(0, lean + rnd.uniform(-.012, .012), 0), r=.4, seg=2)
    for q in ((-.55, 0) if pfosten == 1 else (-.34, .34)):
        if pfosten == 1 and q:
            continue
        x = q * w
        loft([(x, .02, -.3), (x + .02, .02, hoch), (x + .03, .02, hoch + h / 2 + .10)], [.075, .065, .06], "trunk", seg=9), loft([(x + .03, .02, hoch + h / 2 + .08), (x + .04, .02, hoch + h / 2 + .26)], [.062, .01], "bite", seg=8)
    for s, i in ((1, n - 1), (-1, 0)):   # abgenagte Enden: helle, ausgefranste Zähne statt Sägeschnitt
        z = hoch - h / 2 + (i + .5) * h / n
        for q in (-1, 0, 1):
            L = rnd.uniform(.05, .15)
            loft([(s * (w / 2 - .06), -.06, z + q * h / n * .30 - s * (w / 2) * math.sin(lean)), (s * (w / 2 + .03), -.06, z + q * h / n * .30 - s * (w / 2) * math.sin(lean)), (s * (w / 2 + .03 + L), -.06, z + q * h / n * .26 - s * (w / 2) * math.sin(lean))], [h / n * .17, h / n * .15, .008], "bite", seg=8, ref=(0, 0, 1), flat=(.30, 1))
    m = len(zeilen)
    for i, t in enumerate(zeilen):
        text(t, (0, -.105, hoch + ((m - 1) / 2 - i) * size * 1.12), size, "ink", .02, rot=-lean)
    if pfeil:
        x, z = 0, hoch - h / 2 - .20
        box((x - pfeil * .14, -.05, z), (.72, .06, .12), "belt", r=.4), raw([(x + pfeil * a, y, z + b) for y in (-.09, -.01) for a, b in ((.20, -.18), (.52, 0), (.20, .18))], [(0, 1, 2), (2, 1, 0), (5, 4, 3), (3, 4, 5), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0), (1, 4, 3, 0), (2, 5, 4, 1), (0, 3, 5, 2)], "belt")
    spaene(3, .5)
    return ao(A.part(), .7)


def helm(c, s=1.0, rot=None):
    c = Vector(c)
    ell(c + Vector((0, 0, .10 * s)), (.21 * s, .22 * s, .15 * s), "hat", nu=18, nv=10), ell(c + Vector((0, -.03 * s, .03 * s)), (.27 * s, .30 * s, .03 * s), "hat", nu=18, nv=6), loft([c + Vector((0, .20 * s * math.cos(a), (.10 + .155 * math.sin(a)) * s)) for a in [math.pi * i / 8 for i in range(9)]], .028 * s, "vest", seg=7)


def spuren():
    out = [baum("pine", k) for k in range(3)] + [baum("puff", k) for k in range(3)] + [kissen(k) for k in range(3)]

    def fin(A, *a, **k):
        A.part()
        out.append(ao(A, *a, **k))

    A = Asset("felsgurt")   # Der Fels könnte wegrollen. Er wurde gesichert.
    ell((0, 0, .52), (1.12, .86, .74), "rock", .8, lump=.34, nu=22, nv=13)
    for y, w in ((-.30, 1.0), (.26, .98)):
        gurt([(1.62 * math.copysign(1, math.cos(a)) if i in (0, 14) else 1.22 * w * math.cos(a) * (1 + .05 * math.sin(a)), y, 0.02 if i in (0, 14) else .50 + .86 * w * math.sin(a)) for i in range(15) for a in [math.pi * i / 14]], .085, .02)
        for s in (-1, 1):
            loft([(s * 1.52, y, -.15), (s * 1.70, y, .30)], [.055, .06], "trunk", seg=8), ell((s * 1.71, y, .32), (.065, .065, .04), "bite", nu=10, nv=6)
    schnalle((.30, -.34, 1.30), .30, (-.95, 0, 0))
    box((-1.02, -1.18, .62), (.92, .06, .46), "post", rot=(0, -.06, 0), r=.4), loft([(-1.02, -1.13, -.2), (-1.02, -1.13, .72)], .05, "trunk", seg=8), text("FELS.", (-1.02, -1.215, .73), .17, depth=.02, rot=.06), text("GESICHERT.", (-1.02, -1.215, .53), .115, depth=.02, rot=.06)
    fin(A, .8)

    A = Asset("mast")   # Angenagter Leitungsmast mit Verband, steht leicht schief
    loft([(0, 0, -.3), (0, 0, .55)], [.18, .165], "trunk", seg=12), loft([(0, 0, .52), (.01, 0, .72), (.02, 0, .88), (.03, 0, 1.05), (.04, 0, 1.24)], [.165, .10, .07, .11, .155], "bite", seg=12, caps=False)
    loft([(.04, 0, 1.22), (.16, 0, 3.4), (.34, 0, 6.4)], [.155, .14, .10], "trunk", seg=10), box((.30, 0, 5.8), (2.0, .14, .15), "trunk", rot=(0, .05, 0))
    for q in (-.85, .85):
        ell((.30 + q, 0, 5.98 - q * .05), (.07, .07, .11), "post", nu=10, nv=6)
    verband(.17, .30, 1.46, .35, 4), spaene(8, .7)
    fin(A)

    A = Asset("spule")   # Gurt am laufenden Meter
    for y in (-.36, .36):
        loft([(0, y - .05, .78), (0, y + .05, .78)], .78, "plank", seg=26, ref=(0, 0, 1)), ring((0, y, .78), .76, .05, "rail", (0, 1, 0), 26, 7)
        for i in range(5):
            a = i * 1.2566
            ell((.52 * math.cos(a), y + math.copysign(.07, y), .78 + .52 * math.sin(a)), (.05, .03, .05), "steel", nu=8, nv=6)
    loft([(0, -.30, .78), (0, .30, .78)], .60, "belt", seg=26, ref=(0, 0, 1))
    gurt([(-.60, 0, .80), (-.68, 0, .40), (-.92, 0, .08), (-1.35, 0, .03), (-1.72, .05, .03)], .14, .025), schnalle((-1.86, .06, .07), .34, (-1.45, 0, 1.57))
    for s in (-1, 1):
        box((s * .62, 0, .08), (.30, .95, .16), "plank2", rot=(0, s * -.35, 0))
    fin(A, .7)

    A = Asset("stativ")   # Vermessung: vorschriftsmässig, zu klein für den Boden
    for i in range(3):
        a = i * 2.0944 + .52
        loft([(.52 * math.cos(a), .52 * math.sin(a), 0), (.07 * math.cos(a), .07 * math.sin(a), 1.18)], [.03, .042], "plank", seg=8), loft([(.44 * math.cos(a), .44 * math.sin(a), .20), (.39 * math.cos(a), .39 * math.sin(a), .33)], .044, "red", seg=8)
    loft([(0, 0, 1.15), (0, 0, 1.24)], [.12, .11], "steel", seg=14), box((0, 0, 1.36), (.20, .26, .22), "truck", r=.4), loft([(0, .16, 1.38), (0, -.24, 1.38), (0, -.27, 1.38)], [.065, .075, .09], "dark", seg=14, ref=(0, 0, 1)), ell((0, -.275, 1.38), (.07, .02, .07), "glass", nu=14, nv=8)
    loft([(0, 0, 1.15), (0, 0, .42)], .008, "sack", seg=5), loft([(0, 0, .44), (0, 0, .36), (0, 0, .24)], [.05, .055, .008], "steel", seg=10), helm((0, .02, 1.46), .85)
    fin(A, .6)

    A = Asset("pause")   # Pausenplatz: Baumstumpf als Tisch, Plan, Kannen, zwei Hocker
    loft([(0, 0, -.05), (0, 0, .06), (0, 0, .50)], [.52, .46, .42], "trunk", seg=18), ell((0, 0, .595), (.37, .37, .014), "bite", nu=20)
    box((-.04, -.02, .618), (.56, .40, .014), "paper", rot=(0, 0, .2), r=.5), loft([(-.24, -.10, .63), (-.06, .02, .63), (.06, -.05, .63), (.18, .08, .63)], .013, "red", seg=6)
    loft([(.20, .22, .58), (.20, .22, .85), (.20, .22, .93)], [.075, .075, .05], "steel", seg=14), loft([(.20, .22, .92), (.20, .22, 1.0)], [.06, .05], "red", seg=12)
    loft([(-.26, .20, .58), (-.26, .20, .69)], [.05, .06], "cream", seg=14), ring((-.33, .20, .64), .035, .012, "cream", (0, 1, 0), 12, 6)
    for x, y in ((-.95, -.25), (.88, .30)):
        loft([(x, y, -.05), (x, y, .30)], [.26, .22], "trunk", seg=14), ell((x, y, .35), (.19, .19, .012), "bite", nu=16)
    helm((.88, .30, .355), .95), spaene(6, 1.0)
    fin(A, .6)

    A = Asset("zaunflick")   # Durchfahren, geflickt, für gut befunden
    for i in range(6):
        x, c = -1.5 + i * .6, i in (2, 3)
        box((x, 0, .5 + .04 * (i % 2) - (.08 if c else 0)), (.34, .09, 1.02), "post" if not c else "plank", rot=(rnd.uniform(-.03, .03), (.20 if i == 2 else -.16) if c else rnd.uniform(-.05, .05), 0), r=.6)
    for z in (.3, .75):
        loft([(-1.7, .08, z), (-.25, .08, z - .05), (.25, .08, z + .05), (1.7, .08, z)], .055, "rail", seg=8)
    zurr((0, .03, .50), .62, .14, .07, .016), schnalle((.02, -.13, .50), .24)
    box((0, .16, .52), (1.5, .06, .16), "plank2", rot=(0, .12, 0))
    fin(A)

    A = Asset("stuetze")   # Hausecke, fachgerecht abgestützt. Wand steht bei y = +1,9
    for x in (-.55, .55):
        loft([(x, -.10, .12), (x, 1.78, 3.05)], .11, "rail", seg=10), box((x, -.16, .09), (.36, .55, .18), "plank2", rot=(.12, 0, 0)), ell((x, -.42, .14), (.24, .17, .13), "sack", nu=14, nv=8, lump=.2)
    box((0, 1.80, 3.02), (1.7, .16, .42), "plank", r=.3), loft([(-.55, .72, 1.42), (.55, .92, 1.72)], .07, "rail", seg=8), loft([(.55, .72, 1.42), (-.55, .92, 1.72)], .07, "rail", seg=8)
    gurt([(-.72, .66, 1.50), (0, .60, 1.52), (.72, .66, 1.50)], .06, .02, (0, 0, 1)), schnalle((.0, .55, 1.52), .22, (-.55, 0, 0))
    fin(A, .8)

    A = Asset("absperrung")   # Bruecke zu: Bock, Latte, Lampe, Gurt
    for s in (-1, 1):
        for q in (-.34, .34):
            loft([(s * 1.5, q, -.05), (s * 1.5, q * .1, 1.02)], .06, "rail", seg=8)
    for z, t in ((.92, .02), (.50, -.03)):
        for i in range(8):
            box((-1.66 + i * .475, -.02, z + t * (i - 3.5) * .4), (.49, .09, .24), "red" if i % 2 else "post", r=.3, seg=1)
    zurr((-1.5, 0, .72), .13, .16, .05, .014), zurr((1.5, 0, .72), .13, .16, .05, .014), schnalle((1.5, -.19, .72), .2), ell((0, 0, 1.14), (.11, .09, .12), "rlamp"), box((0, 0, 1.04), (.2, .14, .06), "dark")
    fin(A)

    for t in (("tafel0", ["FLUCHTWEG", "FREIHALTEN"], 2.0, .80, .27), ("tafel1", ["BITTE LANGSAM", "FLIEHEN"], 2.35, .82, .23), ("tafel2", ["LADUNG", "SICHERN.", "WIRKLICH."], 1.55, 1.05, .25), ("tafel3", ["BAUM", "ANGEMELDET"], 1.25, .62, .16), ("tafel4", ["BRÜCKE", "MACHT PAUSE"], 1.8, .80, .23), ("tafel5", ["UMWEG.", "GEWOLLT."], 1.5, .78, .25), ("tafel6", ["BRÜCKE TRÄGT.", "MEISTENS."], 1.9, .80, .21)):
        out.append(tafel(*t, lean=rnd.choice((-1, 1)) * rnd.uniform(.025, .06), pfosten=1 if t[0] == "tafel3" else 2, hoch=1.0 if t[0] == "tafel3" else 1.4))
    return out
