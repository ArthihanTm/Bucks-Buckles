"""Fahrzeuge. Masse passen zu src/config.ts: Radstand, Spur, Ladefläche. Jede Karosserie ist geknetet und in Bleche zerlegt, Anbauteile sind einzeln verschraubt."""
import sys
from crew import *
from kit import _R

TRIS[0] = .62
b_ = lambda *a: np.array(a, float)


# Gemeinsames ------------------------------------------------------------------------------------------
def rost(z0=.62, z1=.92, orte=(), grund=.5, staub=0.0, kraft=.36):
    """Ton für Lack: unten und an genannten Orten (Punkt, Radius, Stärke) frisst der Rost, oben liegt auf Wunsch Staub"""
    def f(P, N):
        n = .5 + .5 * rausch(P, 5, 4)
        t = grund + kraft * np.clip((z1 - P[:, 2]) / (z1 - z0), 0, 1) * (.35 + .65 * n) - staub * np.clip(N[:, 2], 0, 1) * n
        for p, r, k in orte:
            t = t + k * np.clip(1 - np.linalg.norm(P - np.array(p, F), axis=1) / r, 0, 1) * (.5 + .5 * n)
        return np.clip(t, 0, 1).astype(F)
    return f


def beule(p, r, t):
    """Delle: Verschiebung nach innen um t rund um p"""
    p = np.array(p, F)
    return lambda P: -F(t) * np.exp(-(np.linalg.norm(P - p, axis=1) / r) ** 2)


def bogen(cx, cy, cz, r, a0, a1, n=13, ax=0):
    """Kreisbogen in der Ebene quer zu ax, 0 zeigt nach vorn, 90 nach oben"""
    o = []
    for a in np.linspace(math.radians(a0), math.radians(a1), n):
        o.append((cx, cy + r * math.cos(a), cz + r * math.sin(a)) if ax == 0 else (cx + r * math.cos(a), cy, cz + r * math.sin(a)))
    return o


def scheinwerfer(c, r, n=(0, 1, 0), topf=None, m="lamp", ring_="chrome", tief=.10, lid=None):
    """Lampe mit Topf, Zierring und gewölbter Streuscheibe. lid: Schirm in dieser Farbe, wie ein halb geschlossenes Lid"""
    c = np.array(c, float)
    if topf:
        drehteil([(0, -tief * 2.0), (r * .42, -tief * 1.9), (r * .80, -tief * 1.2), (r * .98, -tief * .3), (r * .99, .0)], topf, 20, c, n, ton=.5, crease=60)
    drehteil([(r * .97, -.022), (r * 1.10, -.014), (r * 1.13, .010), (r * 1.05, .032), (r * .90, .030), (r * .86, .012)], ring_, 22, c, n, ton=.5, crease=60, zu=True)
    drehteil([(r * .88, .012), (r * .72, .034), (r * .40, .050), (0, .056)], m, 18, c, n, crease=60)
    if lid:
        A = richt(n)
        d = lid if isinstance(lid, tuple) else (lid, 0)
        vs, ps, k = [], [], 11
        for i in range(k):
            a = math.radians(10 + 160 * i / (k - 1)) + d[1]
            u = A[:, 0] * math.cos(a) + A[:, 2] * math.sin(a)
            for q, z in ((1.13, -.03), (1.20, .0), (1.17, .075), (1.12, .07), (1.09, .0)):
                vs.append(c + u * r * q + np.array(n) * z)
        for i in range(k - 1):
            for j in range(5):
                e = (j + 1) % 5
                ps.append((i * 5 + j, i * 5 + e, i * 5 + 5 + e, i * 5 + 5 + j))
        ps += [tuple(range(4, -1, -1)), tuple(range((k - 1) * 5, k * 5))]
        fertig(vs, ps, d[0], crease=50, ton=.5)


def schild(c, t, w=.46, h=.15, back=True, rot=0.0, m="cream"):
    """Nummernschild, zeigt nach hinten oder vorn"""
    s = 1 if back else -1   # back: Blick nach vorn gerichtet (sichtbar von hinten)
    c = np.array(c, float)
    klotz(c, (w, .016, h), m, (0, rot, 0), .005, ton=.45)
    strang([c + _R((0, rot, 0)) @ np.array((x * (w / 2 - .014), -s * .009, z * (h / 2 - .014))) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .0035, "ink", 4, closed=True)
    text(t, c - (0, s * .010, 0), h * .56, "ink", .006, back=not back, rot=-rot * s if back else rot)
    for x in (-1, 1):
        schraube(c + _R((0, rot, 0)) @ np.array((x * (w / 2 - .035), -s * .008, h * .30)), (0, -s, 0), .010, "schlitz")


def zahnmarke(c, n, r, grund="hatrot", rand="cream"):
    """Firmenzeichen: zwei Schneidezähne im Kreis"""
    A = richt(np.cross(n, (0, 0, 1)), n)   # Spalten: quer, längs, dick
    q, h, d = A[:, 1], np.array((0, 0, 1.)), np.array(n, float)
    c = np.array(c, float)
    drehteil([(r, 0), (r, .006), (r * .97, .010), (0, .010)], rand, 22, c, d, ton=.5), drehteil([(r * .82, .009), (r * .82, .013), (0, .013)], grund, 22, c, d, ton=.45)
    for s in (-1, 1):
        klotz(c + q * s * r * .25 + d * .016 - h * r * .10, (r * .44, r * .82, .010), "tooth", np.stack([q, h, np.cross(q, h)], 1), .004)
    strang([c + q * x * r + d * .017 + h * y * r for x, y in ((-.60, .34), (-.30, .46), (0, .34), (.30, .46), (.60, .34))], r * .055, rand, 5, sm=2, ton=.5)


def seil(pts, r=.02, m="sack", sm=4, seg=6):
    """Gedrehtes Seil"""
    P = glaetten(pts, sm)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    strang(P, r, m, seg, wulst=lambda s, w: 1 + .16 * math.cos(w * 2 - s / r * 1.1), ton=.6)


def sitzbank(x0, x1, y, z, ty=.56, h=.52, m="leder", pf=.135):
    """Sitz mit gesteppten Pfeifen, Kederkante und durchgesessener Mitte. z Oberkante der Sitzfläche"""
    cx, w = (x0 + x1) / 2, x1 - x0
    pfeife = lambda P: (np.abs(np.cos((P[:, 0] - cx) * math.pi / pf)) ** .5 - .8) * F(.016) * np.clip(1.2 - np.abs(P[:, 0] - cx) / (w / 2 - .07), 0, 1)
    k = quader((cx, y, z - .10), (w, ty, .20), .075).disp(lambda P: pfeife(P) * np.clip((P[:, 2] - z + .10) * 14, 0, 1) - .030 * np.exp(-(((np.abs(P[:, 0] - cx) - w * .27) / (w * .16)) ** 2 + ((P[:, 1] - y) / .2) ** 2)).astype(F) * (P[:, 2] > z - .1), .02)
    plastik(k, m, .013, 1000, ab=.03, ton=.5)
    yb = y - ty / 2 - .03
    l = quader((cx, yb, z + h / 2 - .04), (w, .17, h), .07).disp(lambda P: pfeife(P) * np.clip((P[:, 1] - yb) * 14, 0, 1), .02).rot(.13, 0, 0, at=(cx, yb, z))
    plastik(l, m, .013, 1000, ab=.03, ton=.5)
    t = lambda v: _R((.13, 0, 0)) @ (np.array(v) - (cx, yb, z)) + (cx, yb, z)
    e = w / 2 - .012
    strang([t(v) for v in ((cx - e, yb + .075, z + .02), (cx - e, yb + .075, z + h - .08), (cx - e + .06, yb + .070, z + h - .05), (cx + e - .06, yb + .070, z + h - .05), (cx + e, yb + .075, z + h - .08), (cx + e, yb + .075, z + .02))], .010, "garn", 6, sm=2)
    strang([(cx - e, y + ty / 2 - .02, z - .035), (cx + e, y + ty / 2 - .02, z - .035)], .010, "garn", 6)
    return t


def geldgurt(A, cx, cy, name, z=.88, s=.86):
    """Geldsack, vorschriftsmässig verzurrt: Gurte liegen auf dem Stoff auf, vorn die viel zu grosse Schnalle"""
    c = b_(cx, cy, z)
    setze("geldsack", lambda: geldsack(1500), c, np.eye(3), s)
    k = len(CUR)
    s0 = geldsack(60)
    del CUR[k:]
    haut = lambda p, d, h=.010: c + np.array(auf(s0, p, d, h)) * s
    for q in (-1, 1):   # über Kreuz von der Schnalle auf die Schultern und hinten hinunter
        P = []
        for w, h in ((-90, .30), (-90 + q * 28, .37), (-90 + q * 62, .46), (-90 + q * 105, .47), (-90 + q * 145, .36), (-90 + q * 160, .18), (-90 + q * 165, .03)):
            a = math.radians(w)
            P.append(haut((.7 * math.cos(a), .7 * math.sin(a), h), (-math.cos(a), -math.sin(a), 0)))
        strang(P, 1, "belt", flach=(.085, .014), up=lambda p: (p[0] - c[0], p[1] - c[1], .25), sm=4)
        P = []
        for w, h in ((-90 + q * 8, .28), (-90 + q * 40, .20), (-90 + q * 62, .10), (-90 + q * 72, .02)):
            a = math.radians(w)
            P.append(haut((.7 * math.cos(a), .7 * math.sin(a), h), (-math.cos(a), -math.sin(a), 0)))
        strang(P, 1, "belt", flach=(.085, .014), up=lambda p: (p[0] - c[0], p[1] - c[1], .1), sm=3)
    strang([haut((.7 * math.cos(a), .7 * math.sin(a), .30), (-math.cos(a), -math.sin(a), 0), .004) for a in np.linspace(0, 6.283, 21)[:-1]], 1, "belt", flach=(.095, .013), up=lambda p: (p[0] - c[0], p[1] - c[1], 0), closed=True)
    A.part(name, c, "body")
    q = np.array(Euler((.16, 0, 0)).to_matrix(), F)
    o = c + (0, -.365, .27)
    M = np.concatenate([q, o[:, None]], 1)
    ecke = lambda w, h, e: [(-w + e, -h), (w - e, -h), (w, -h + e), (w, h - e), (w - e, h), (-w + e, h), (-w, h - e), (-w, -h + e)]
    blech(ecke(.225, .185, .05), 1, -.045, .035, "chrome", .016, M=M, ton=.6), blech(ecke(.170, .130, .03), 1, -.062, -.03, "dark", .008, M=M), blech(ecke(.125, .078, .02), 1, -.095, -.05, "red", .012, M=M, ton=.5)
    for x in (-.19, .19):
        for h in (-.145, .145):
            schraube(o + q @ np.array((x, -.045, h)), q @ np.array((0, -1, 0.)), .016, "schlitz")
    A.part(name + "schnalle", c + (0, -.32, .29), name)


# Der Pickup -------------------------------------------------------------------------------------------
def pickup():
    A, L = Asset("pickup"), "truck"
    rad = zyl((1.27, -1.95, .50), .665, .78, 0, .02).u(zyl((1.27, 1.95, .50), .665, .78, 0, .02)).mir()
    # Fahrgestell: Längsträger, Traversen, Achsen, Blattfedern, Kardan, Auspuff
    for q in (-1, 1):
        klotz((q * .46, -.05, .67), (.11, 5.3, .15), "iron", fase=.02, ton=.3)
        for y in (-1.95, 1.95):
            for k in range(4):
                l = .62 - k * .13
                strang([(q * .80, y - l, .60 + .02 * (4 - k) * .0 + .07 * (l / .62) ** 2 - k * .022), (q * .80, y, .57 - k * .022), (q * .80, y + l, .60 + .07 * (l / .62) ** 2 - k * .022)], 1, "steel", flach=(.085, .018), up=(0, 0, 1), sm=3, ton=.2 + .1 * k)
            for d in (-.05, .05):
                strang([(q * .74, y + d, .46), (q * .74, y + d, .62), (q * .86, y + d, .62), (q * .86, y + d, .46)], .012, "iron", 6)
    for y in (-2.5, -1.1, .2, 1.3, 2.6):
        klotz((0, y, .66), (.84, .10, .11), "iron", ton=.35)
    strang([(-1.05, -1.95, .51), (-.22, -1.95, .51), (.22, -1.95, .51), (1.05, -1.95, .51)], [.055, .062, .062, .055], "iron", 10), plastik(ei((0, -1.95, .51), (.20, .19, .185)).u(kapsel((0, -1.9, .52), (0, -1.55, .58), .10, .06), .05), "iron", .02, 260, ton=.3)
    strang([(-1.05, 1.95, .50), (-.5, 1.95, .46), (.5, 1.95, .46), (1.05, 1.95, .50)], .05, "iron", 8), strang([(0, -1.6, .575), (0, .9, .66)], .042, "steel", 9)
    plastik(quader((-.76, -.62, .50), (.24, .82, .19), .085), "steel", .02, 260, ton=.35), strang([(-.60, 1.2, .52), (-.76, .4, .50), (-.76, -.2, .50)], .042, "steel", 8, sm=3)
    strang([(-.76, -1.0, .50), (-.62, -1.5, .52), (-.60, -2.2, .56), (-.72, -2.6, .50), (-.74, -2.98, .47), (-.745, -3.06, .465)], .046, "steel", 10, sm=4, ton=.3), drehteil([(.050, -.05), (.070, -.045), (.074, .04), (.062, .045), (.050, .0)], "chrome", 14, (-.745, -3.05, .466), (0, -1, 0), zu=True), drehteil([(.052, 0), (0, 0)], "dunkel", 10, (-.745, -3.06, .466), (0, -1, 0))
    strang([(-.80, -2.52, .72), (-.80, -2.55, .50), (-.72, -2.56, .43), (-.64, -2.55, .50), (-.64, -2.52, .72)], 1, "belt", flach=(.055, .010), up=lambda p: (p[0] + .72, 0, p[2] - .52), sm=3)
    # Ladefläche: Längsbretter, jedes anders, mit Schienen und Radkästen
    klotz((0, -1.35, .800), (2.20, 2.62, .05), "iron", ton=.2)
    x = -1.075
    for k, w in enumerate((.235, .19, .255, .21, .25, .20, .245, .205, .24)):
        y0 = -2.62 if k != 5 else -2.05
        bs = {1: [(.985, 1, .06)], 3: [(.02, -1, .07), (.055, -1, .05)], 6: [(.52, 1, .045)]}.get(k)
        brett((x + w / 2, y0, .861), (x + w / 2, -.08, .861), w - .010, .055, "plank2" if k % 4 != 2 else "plank", fase=.008, biss=bs, bogen=.004 * math.sin(k * 7), dreh=.010 * math.sin(k * 5), n=3, ton=(k * .37) % 1)
        for y in (-2.5, -1.35, -.2):
            if y > y0:
                schraube((x + w / 2 + .02 * math.sin(k * 3 + y), y, .889), (0, 0, 1), .015, "rund" if k % 3 else "schlitz")
        x += w
    brett((-1.075 + 1.14 + .10, -2.62, .861), (-1.075 + 1.14 + .10, -2.07, .861), .20, .055, "holzhell", ton=.8, schief=(0, .02))   # ersetztes Stück
    for s in (-1, 1):
        kasten = platte([(-2.62, .84), (-2.60, 1.00), (-2.42, 1.17), (-2.15, 1.235), (-1.75, 1.235), (-1.48, 1.17), (-1.30, 1.00), (-1.28, .84)], 0, .86, 1.15, .035).cut(rad, .01)
        plastik(kasten if s > 0 else S(lambda P: kasten(P * np.array((-1, 1, 1), F)), kasten.lo * (-1, 1, 1) - (.3, 0, 0), kasten.hi * (-1, 1, 1) + (.3, 0, 0)), L, .013, 520, ton=.60, ab=.03)
    # Bordwände: rechts gerade mit Sicken, links vom Geld ausgebeult
    sicke = lambda P: F(.014) * (np.clip(np.cos((P[:, 2] - 1.04) * 2 * math.pi / .20) * 2, -1, 1) * np.clip((1.28 - np.abs(P[:, 1] + 1.35)) * 12, 0, 1) * np.clip((.28 - np.abs(P[:, 2] - 1.12)) * 20, 0, 1))
    wand = quader((1.17, -1.36, 1.105), (.105, 2.56, .62), .022).disp(sicke, .02).cut(rad, .012)
    plastik(wand, L, .012, 2300, ab=.03, ton=rost(.78, .95, [((1.2, -1.2, .9), .4, .25)]))
    bauch = lambda P: (.135 * np.maximum(np.sin(np.clip((P[:, 1] + 2.62) / 2.56, 0, 1) * math.pi), 0) ** 1.3 * np.clip((P[:, 2] - .80) / .30, .15, 1)).astype(F)
    krumpel = lambda P: F(.016) * (1 - np.abs(rausch(P * np.array((0, 1, 1), F), 4.2, 9)) * 2.4)
    def verbiegen(P):
        Q = P.copy()
        Q[:, 0] = -(P[:, 0] + bauch(P))
        return Q
    wl = S(lambda P: wand(verbiegen(P)), (-1.42, -2.7, .75), (-1.05, -.05, 1.45)).disp(krumpel, .02)
    plastik(wl, L, .012, 3200, ab=.03, lip=1.3, ton=rost(.78, .98, [((-1.3, -1.9, 1.0), .5, .30), ((-1.35, -.7, 1.3), .25, .3)]))
    # Flicken: zwei Bleche, jedes mit den Schrauben, die gerade da waren
    for c, w, h, a, m, sch in (((-1.21, -1.28, 1.10), .66, .37, .07, "flicken", ("sechs", "schlitz", "rund", "sechs", None, "nagel")), ((-1.21, -.76, 1.21), .40, .26, -.13, "primer", ("schlitz", "sechs", "sechs", "rund", "nagel", "schlitz"))):
        n = 5
        P = [auf(wl, (-1.7, c[1] + (u - .5) * w * math.cos(a) - (v - .5) * h * math.sin(a), c[2] + (u - .5) * w * math.sin(a) + (v - .5) * h * math.cos(a)), (1, 0, 0), e) for e in (.004, .016) for v in np.linspace(0, 1, n) for u in np.linspace(0, 1, n)]
        k, f = n * n, []
        P[k + n * n - 1] = P[k + n * n - 1] + (-.05, 0, -.01)   # eine Ecke steht ab
        for v in range(n - 1):
            for u in range(n - 1):
                i = k + v * n + u
                f.append((i, i + n, i + n + 1, i + 1))
        rand = [u for u in range(n)] + [n * v + n - 1 for v in range(1, n)] + [n * (n - 1) + u for u in range(n - 2, -1, -1)] + [n * v for v in range(n - 2, 0, -1)]
        for a_, b2 in zip(rand, rand[1:] + rand[:1]):
            f.append((a_, k + a_, k + b2, b2))
        fertig(P, f, m, crease=50, ton=.56)
        for (u, v), art in zip(((.08, .12), (.5, .10), (.92, .12), (.92, .60), (.5, .90), (.08, .88)), sch):
            q = auf(wl, (-1.7, c[1] + (u - .5) * w, c[2] + (v - .5) * h + (u - .5) * w * a), (1, 0, 0), .017)
            if art:
                schraube(q, (-1, 0, .05), .020, art)
            else:
                drehteil([(.016, 0), (.016, .002), (0, .002)], "dunkel", 8, q, (-1, 0, 0))
    schweiss([auf(wl, (-1.7, y, z), (1, 0, 0), .004) for y, z in ((-2.42, 1.30), (-2.25, 1.24), (-2.12, 1.26), (-1.98, 1.19))], .012)
    # cremefarbene Kante, links mit der Beule, dazu Taschen für die Aufsatzbretter
    kante = [(-1.17 - .135 * max(0, math.sin(math.pi * u)) ** 1.3, -2.62 + 2.56 * u, 1.420 + .006 * math.sin(u * 17)) for u in np.linspace(0, 1, 12)]
    strang(kante, .052, "cream", 10, sm=2, K=[.5 + .32 * max(0, math.sin(u * 9 + 1)) ** 4 for u in np.linspace(0, 1, 23)]), strang([(1.17, -2.62, 1.42), (1.17, -1.3, 1.424), (1.17, -.06, 1.42)], .052, "cream", 10, K=[.72, .5, .5])
    for y in (-2.35, -1.35, -.35):
        for s in (-1, 1):
            bx = -s * 0 + (1.085 if s > 0 else -1.085 - (.10 if y == -1.35 else .03))
            klotz((bx, y, 1.30), (.055, .13, .20), "steel", fase=.010)
    for s, y in ((1, -.55), (1, -1.95), (-1, -.55), (-1, -1.9)):   # Zurrösen
        strang(bogen(s * 1.09 - (.08 if s < 0 else 0), y, .985, .045, 0, 330, 11), .011, "chrome", 6, closed=True)
    # Stirnwand
    st = quader((0, -.045, 1.17), (2.30, .10, .72), .03).disp(lambda P: F(.012) * np.clip(np.cos(P[:, 0] * 2 * math.pi / .38) * 2, -1, 1) * np.clip((.98 - np.abs(P[:, 0])) * 10, 0, 1) * np.clip((.27 - np.abs(P[:, 2] - 1.17)) * 14, 0, 1), .015)
    plastik(st, L, .013, 1300, ab=.03, ton=rost(.78, .95)), strang([(-1.15, -.045, 1.545), (0, -.045, 1.55), (1.15, -.045, 1.545)], .045, "cream", 9)
    # Heck: Eckpfosten, geprägte Klappe, Riegel, Ketten
    for s in (-1, 1):
        plastik(quader((s * 1.12, -2.66, 1.09), (.28, .17, .72), .045), L, .013, 420, ab=.03, ton=rost(.72, .95, [((s * 1.1, -2.7, .8), .3, .2)]))
        strang([(s * 1.17, -2.62, 1.42), (s * 1.16, -2.70, 1.425), (s * .99, -2.70, 1.425)], .048, "cream", 9, sm=2)
    kl = quader((0, -2.685, 1.10), (1.94, .085, .62), .026).cut(quader((0, -2.735, 1.10), (1.66, .045, .42), .020), .016).u(quader((0, -2.712, 1.10), (1.56, .035, .32), .015), .010)
    kl = kl.disp(beule((.62, -2.74, .93), .16, .030), 0)
    plastik(kl, L, .0105, 2400, ab=.026, ton=rost(.78, .92, [((.62, -2.74, .93), .22, .35), ((-.9, -2.72, .85), .25, .25)]))
    strang([(-.955, -2.70, 1.425), (0, -2.705, 1.430), (.955, -2.70, 1.425)], .046, "cream", 9)
    text("B&B BAU", (0, -2.7310, 1.163), .220, "paper", .012), text("MEIST LEGAL", (-.02, -2.7310, 1.010), .086, "paper", .012)   # über der abgeriebenen Prägekante
    klotz((0, -2.745, 1.345), (.30, .035, .085), "chrome", fase=.012), strang([(-.10, -2.76, 1.345), (-.09, -2.80, 1.335), (.09, -2.80, 1.335), (.10, -2.76, 1.345)], .014, "chrome", 7, sm=2)
    for s in (-1, 1):
        klotz((s * .70, -2.725, .795), (.10, .05, .13), "iron"), strang([(s * .62, -2.735, .775), (s * .78, -2.735, .775)], .026, "steel", 8), schraube((s * .70, -2.752, .835), (0, -1, 0), .014)
        klotz((s * .945, -2.765, 1.27), (.16, .030, .055), "steel", (0, s * .12, 0)), schraube((s * 1.00, -2.780, 1.263), (0, -1, 0), .017), eikorp((s * .885, -2.785, 1.285), (.022, .020, .022), "red")
        for k in range(7):   # Kette durchhängend zum Eckpfosten
            u = k / 6
            p = b_(s * (.83 + .29 * u), -2.775, 1.335 - .10 * math.sin(math.pi * u) - .02 * u)
            strang([p + _R((0, .5 - u, 0)) @ np.array((.030 * math.cos(a), .012 * math.sin(a) if k % 2 else 0, 0 if k % 2 else .016 * math.sin(a))) for a in np.linspace(0, 6.283, 9)[:-1]], .0062, "chrome", 5, closed=True)
    # hintere Kotflügel, links verbeult, rechts von einem anderen Wagen
    kf = platte([(-1.08, .60), (-1.16, .84), (-1.38, 1.09), (-1.68, 1.235), (-2.02, 1.255), (-2.36, 1.17), (-2.62, .96), (-2.74, .70), (-2.76, .56), (-2.3, .52), (-1.4, .52)], 0, 1.00, 1.47, .125)
    lippe = S(lambda P: (np.hypot(np.hypot(P[:, 1] + 1.95, P[:, 2] - .50) - .690, P[:, 0] - 1.455) - .024).astype(F), (1.42, -2.68, .5), (1.49, -1.2, 1.23))
    kf = kf.u(lippe, .05).cut(rad, .012).i(eben((0, 0, .575), (0, 0, -1)), .02)
    plastik(kf, "primer", .0125, 1500, ab=.03, ton=rost(.58, .85, kraft=.22))
    kl_ = S(lambda P: kf(P * np.array((-1, 1, 1), F)), (-1.50, -2.8, .5), (-.98, -1.0, 1.3)).disp(lambda P: beule((-1.42, -2.42, .98), .17, .07)(P) + beule((-1.45, -1.50, 1.02), .10, .025)(P), 0)
    plastik(kl_, L, .0125, 1900, ab=.03, ton=rost(.58, .95, [((-1.42, -2.42, .98), .26, .40)]))
    # Schmutzfänger mit Zahnmarke
    for s in (-1, 1):
        klotz((s * 1.23, -2.70, .42), (.40, .022, .36), "rubber" if 0 else "tire", (.10, 0, s * .03), .006), zahnmarke((s * 1.23, -2.722, .42), (0, -1, .10), .095)
        klotz((s * 1.23, -2.70, .60), (.42, .04, .03), "steel")
    # Rücklichter: links Original, rechts vom Traktor geborgt und angeklebt
    drehteil([(.105, 0), (.118, .012), (.118, .040), (.098, .062), (.090, .060)], "chrome", 20, (-1.12, -2.745, 1.12), (0, -1, 0), crease=50)
    klotz((1.12, -2.765, 1.12), (.22, .045, .30), "holzhell", (0, .06, 0)), klotz((1.12, -2.795, 1.12), (.19, .04, .25), "iron", (0, .06, 0), .012)
    for z in (1.035, 1.21):
        strang([(1.265, -2.60, z), (1.255, -2.765, z), (1.225, -2.835, z - .004), (1.03, -2.838, z + .012), (.995, -2.78, z + .010), (.985, -2.74, z + .010)], 1, "sack", flach=(.045, .006), up=lambda p: (p[0] - 1.12, p[1] + 2.68, 0), ton=.7, ende="plan")
    # Stossstange: angenagter Balken in roten Gurten
    brett((-1.13, -2.935, .625), (1.10, -2.925, .705), .215, .145, "plank", up=(0, -1, .05), fase=.022, n=6, schief=(.03, .05), bogen=.018, ton=.3, biss=[(.075, 1, .075), (.135, 1, .060), (.93, -1, .085), (.86, 1, .05), (.60, -1, .045)])
    for q in (-.62, .56):
        z = .665 + q * .036
        klotz((q, -2.80, z), (.11, .22, .13), "iron")
        strang([(q + .006 * math.sin(a * 3), -2.93 + .098 * math.copysign(abs(math.cos(a)) ** .35, math.cos(a)), z + .128 * math.copysign(abs(math.sin(a)) ** .35, math.sin(a))) for a in np.linspace(.2, 6.483, 17)[:-1]], 1, "belt", flach=(.105, .012), up=lambda p, z=z: (0, p[1] + 2.93, p[2] - z), closed=True)
        blech([(-.065, -.055), (.065, -.055), (.065, .055), (-.065, .055)], 1, -3.055, -3.028, "chrome", .008, M=np.array([[1, 0, 0, q], [0, 1, 0, 0], [0, 0, 1, z + .02]])), klotz((q, -3.058, z + .02), (.060, .016, .045), "red", fase=.005)
    for s, x0 in ((-1, -1.02), (1, .97)):   # Warnband an den Enden
        for k in range(3):
            x = x0 - s * k * .075
            strang([(x - s * .02, -3.012, .56 + (x + 1) * .036), (x + s * .02, -3.012, .765 + (x + 1) * .036)], 1, "hatrot" if k % 2 == 0 else "reflect", flach=(.072, .004), up=(0, -1, 0), ende="plan")
    schild((-.05, -3.025, .672), "NAG 1", .40, .135, rot=-.05), klotz((.80, -3.013, .628), (.22, .006, .10), "paper", (0, .10, 0), .002), text("ICH BREMSE", (.80, -3.017, .648), .030, "ink", .003, rot=-.10), text("FÜR MÜNZEN", (.80, -3.017, .610), .030, "hatrot", .003, rot=-.10)
    strang(bogen(.27, -3.05, .62, .06, -80, 200, 11), .020, "hatrot", 8, ton=.5)   # Abschlepphaken
    # Kabine: Wanne mit Wandstärke, Türen als eigene Bleche mit Spalt
    aus = quader((0, .665, 1.145), (2.12, 1.45, .80), .11).disp(lambda P: F(.030) * np.clip(1 - ((P[:, 2] - 1.2) / .42) ** 2, 0, 1) * (np.abs(P[:, 0]) > .9), .03)
    wanne = aus.cut(quader((0, .665, 1.40), (1.90, 1.24, 1.16), .07), .02)
    tuer = platte([(.17, .84), (.24, .775), (1.04, .775), (1.14, .86), (1.16, 1.12), (1.16, 1.70), (.10, 1.70), (.10, 1.10)], 0, -1.4, 1.4, .02)
    plastik(wanne.cut(tuer.off(.009), .010).cut(rad, .01), L, .0115, 2600, ab=.028, ton=rost(.72, .95, [((1.0, 1.25, .85), .35, .25)]))
    for s in (-1, 1):
        t = wanne.i(tuer, .012).i(eben((s * .85, 0, 0), (-s, 0, 0)))
        if s > 0:
            t = t.disp(beule((1.09, .45, 1.02), .15, .022), 0)
        plastik(t, L if s < 0 else "flicken", .0105, 1500, ab=.026, ton=rost(.76, .92, [((s * 1.07, .3, .8), .3, .22)]))
        zahnmarke((s * 1.088, .62, 1.17), (s, 0, 0), .165)
        for z in (.95, 1.32):   # Scharniere
            strang([(s * 1.085, 1.165, z - .05), (s * 1.085, 1.165, z + .05)], .017, "chrome", 8)
        plastik(kapsel((s * 1.125, .20, 1.385), (s * 1.125, .37, 1.385), .018).u(kapsel((s * 1.06, .205, 1.385), (s * 1.12, .205, 1.385), .015), .02).u(kapsel((s * 1.06, .365, 1.385), (s * 1.12, .365, 1.385), .015), .02), "chrome", .009, 220)
        drehteil([(.030, 0), (.030, .008), (.018, .014), (0, .014)], "chrome", 12, (s * 1.075, .20, 1.31), (s, 0, 0))
        strang([(s * 1.02, .04, 1.545), (s * 1.02, .70, 1.550), (s * 1.02, 1.30, 1.545)], .042, "cream", 9, K=[.5, .66, .5])
        strang([(s * 1.10, .02, 1.445), (s * 1.106, .7, 1.445), (s * 1.09, 1.34, 1.445)], .013, "chrome", 6)
        # Trittbrett mit Riffelbelag
        plastik(quader((s * 1.27, .0, .645), (.42, 2.20, .075), .030).cut(rad, .01), L, .015, 520, ab=.03, ton=rost(.56, .74)), klotz((s * 1.30, .70, .690), (.30, 1.00, .018), "tire", fase=.006)
        for k in range(7):
            klotz((s * 1.30, .28 + k * .14, .702), (.27, .045, .014), "tire", fase=.004)
        strang([(s * 1.02, .0, .62), (s * .55, .0, .62)], .03, "iron", 6)
    for s in (-1, 1):   # Schweller schliesst zwischen Tür und Trittbrett
        klotz((s * 1.03, .66, .72), (.10, 1.36, .12), L, fase=.02, ton=.72)
    # Tankdeckel, Werkzeugkiste und Kanister auf den Trittbrettern
    drehteil([(.070, 0), (.075, .010), (.070, .030), (.030, .040), (0, .040)], "chrome", 16, (-1.075, .10 - .06, 1.25), (-1, 0, 0)), text("NUR SPRIT", (-1.112, .62, .905), .070, "cream", .004, side=-1)
    plastik(quader((-1.30, -.55, .835), (.30, .62, .30), .022), "hatrot", .016, 420, ab=.03, ton=.55), klotz((-1.30, -.55, .915), (.315, .635, .022), "hatrot", ton=.5)
    for y in (-.75, -.35):
        klotz((-1.462, y, .905), (.022, .06, .085), "chrome")
    strang([(-1.30, -.68, .985), (-1.30, -.66, 1.03), (-1.30, -.44, 1.03), (-1.30, -.42, .985)], .014, "steel", 7, sm=2)
    plastik(quader((1.30, -.62, .92), (.20, .42, .46), .045).cut(quader((1.41, -.62, .90), (.05, .30, .32), .02), .01).u(kapsel((1.30, -.72, 1.17), (1.30, -.52, 1.17), .020), .02), "navy", .014, 620, ab=.03, ton=.56), strang([(1.40, -.86, .90), (1.41, -.62, .90), (1.40, -.38, .90)], 1, "belt", flach=(.05, .010), up=(1, 0, 0), ende="plan"), drehteil([(.034, 0), (.034, .04), (0, .045)], "chrome", 10, (1.30, -.80, 1.13), (0, -.3, 1))
    # Innenraum: Gummiboden, Bank, Armaturen, Schaltung, Lenksäule
    klotz((0, .66, .80), (1.88, 1.24, .05), "tire"), klotz((0, .55, 1.00), (1.58, .55, .36), "iron", fase=.03, ton=.2)
    t = sitzbank(-.82, .82, .58, 1.42)
    for v, w in (((.16, .36, 1.72), .3), ((.20, .355, 1.62), -.5)):   # Klebeband über dem Riss
        strang([t((v[0] - .13, v[1] + .012, v[2] - w * .1)), t((v[0] + .13, v[1] + .012, v[2] + w * .1))], 1, "sack", flach=(.050, .006), up=(0, 1, .13), ende="plan", ton=.6)
    ar = quader((0, 1.27, 1.42), (1.94, .30, .32), .08).cut(quader((0, 1.10, 1.43), (1.60, .06, .20), .02), .012)
    plastik(ar, L, .013, 1000, ab=.03, ton=.56), klotz((0, 1.135, 1.43), (1.58, .02, .19), "cream", ton=.55)
    for x, r in ((-.62, .060), (-.44, .075), (-.27, .060)):
        drehteil([(r, 0), (r * 1.15, .006), (r * 1.10, .020), (r * .95, .018), (r * .93, .008), (0, .008)], "chrome", 16, (x, 1.124, 1.43), (0, -1, 0)), drehteil([(r * .90, .010), (0, .010)], "paper", 14, (x, 1.124, 1.43), (0, -1, 0)), strang([(x, 1.110, 1.43), (x + r * .6, 1.110, 1.43 + r * .45)], .005, "hatrot", 4)
    klotz((.45, 1.118, 1.43), (.46, .018, .13), "flicken"), drehteil([(.018, 0), (.018, .02), (0, .024)], "chrome", 10, (.45, 1.11, 1.45), (0, -1, 0)), text("BONBONS", (.45, 1.108, 1.41), .040, "cream", .003)
    strang([(-.44, 1.245, 1.76), (-.44, 1.34, 1.58)], .032, "dark", 9), strang([(0, 1.0, .82), (.01, .93, 1.15), (.03, .87, 1.46)], .014, "chrome", 7, sm=2), eikorp((.03, .868, 1.49), (.036, .036, .040), "tooth")
    # Windschutzrahmen, umklappbar, mit Flügelmuttern und einem Wischer
    arch = [(-1.0, 1.45), (-1.0, 2.0), (-.985, 2.55), (-.92, 2.86), (-.74, 3.02), (-.45, 3.065), (0, 3.08), (.45, 3.065), (.74, 3.02), (.92, 2.86), (.985, 2.55), (1.0, 2.0), (1.0, 1.45)]
    wf = lambda x, z: (x * .93, 1.36 - (z - 1.45) * .10, 1.45 + (z - 1.45) * .56)
    strang([wf(x, z) for x, z in arch], .040, "cream", 9, sm=2), strang([wf(0, 1.55), wf(0, 3.08)], .020, "cream", 7), strang([(-.92, 1.36, 1.585), (0, 1.40, 1.60), (.92, 1.36, 1.585)], .045, "cream", 9, sm=2)
    for s in (-1, 1):
        drehteil([(.055, -.05), (.055, .05), (.04, .06), (0, .06)], "chrome", 12, (s * .955, 1.35, 1.60), (s, 0, 0)), klotz((s * 1.025, 1.35, 1.60), (.02, .035, .11), "chrome", (.4, 0, 0))
    strang([(-.52, 1.405, 1.63), (-.50, 1.375, 1.68), (-.20, 1.335, 1.90)], .010, "dark", 5), strang([(-.33, 1.352, 1.76), (-.05, 1.325, 1.96)], 1, "dark", flach=(.03, .008), up=(0, 1, 0))
    # Überrollbügel mit Polster, Knotenblechen, Haltegriffen und Rundumlicht
    strang([(x, .02, z) for x, z in arch], .068, "cream", 12, sm=3, K=[.5 + .3 * max(0, math.sin(k * 1.7)) ** 6 for k in range(37)]), strang([(-.97, .02, 2.12), (.97, .02, 2.12)], .045, "cream", 9)
    for s in (-1, 1):
        strang([(s * .74, .02, 3.018), (s * .45, .02, 3.066), (s * .12, .02, 3.080)], .108, "leder", 12, sm=3)
        for x, z in ((.68, 3.03), (.42, 3.068), (.18, 3.078)):
            strang([(s * x + .0 * a, .02 + .113 * math.cos(a), z + .113 * math.sin(a)) for a in np.linspace(0, 6.283, 13)[:-1]], 1, "sack", flach=(.045, .006), up=lambda p, z=z: (0, p[1] - .02, p[2] - z), closed=True, ton=.6)
        blech([(0, 0), (.17, 0), (0, .20)], 1, .005, .035, "steel", .005, M=np.array([[-s, 0, 0, s * .985], [0, 1, 0, 0], [0, 0, 1, 1.52]])) if s < 0 else blech([(0, 0), (-.17, 0), (0, .20)], 1, .005, .035, "steel", .005, M=np.array([[1, 0, 0, .985], [0, 1, 0, 0], [0, 0, 1, 1.52]]))
        klotz((s * .985, .02, 1.49), (.24, .20, .035), "steel")
        for x in (-.08, .08):
            schraube((s * .985 + x, .085, 1.508), (0, 0, 1), .020)
        strang([(s * .975, .02, 2.62), (s * .985, .02, 2.98), (s * 1.12, .02, 3.05), (s * 1.215, .02, 2.98), (s * 1.215, .02, 2.52), (s * 1.12, .02, 2.45), (s * .985, .02, 2.45)], .036, "steel", 9, sm=4, ton=.6), strang([(s * 1.217, .02, 2.62), (s * 1.217, .02, 2.86)], .050, "hatrot", 10, ton=.5)
        # Schultergurte vom Querrohr zur Bank
        strang([(s * .44, .075, 2.14), (s * .44, .14, 2.03), (s * .44, .30, 1.93), (s * .45, .42, 1.72), (s * .47, .50, 1.50)], 1, "belt", flach=(.085, .010), up=(0, .8, .5), sm=3)
        strang([(s * .44, .02 + .052 * math.cos(a), 2.12 + .052 * math.sin(a)) for a in np.linspace(0, 6.283, 13)[:-1]], 1, "belt", flach=(.085, .010), up=lambda p: (0, p[1] - .02, p[2] - 2.12), closed=True)
        klotz((s * .475, .535, 1.475), (.15, .11, .045), "chrome", (.3, 0, 0), .012), klotz((s * .475, .535, 1.500), (.07, .05, .02), "red", (.3, 0, 0), .006)
    drehteil([(.115, 0), (.120, .012), (.115, .05), (.09, .06)], "dark", 16, (.55, .02, 3.13)), drehteil([(.088, .05), (.092, .07), (.086, .17), (.06, .215), (0, .225)], "rlamp", 16, (.55, .02, 3.13), crease=60), strang([(.55, .02 + .118 * math.cos(a), 3.09 + .118 * math.sin(a)) for a in np.linspace(-3.6, .46, 11)], 1, "belt", flach=(.06, .008), up=lambda p: (0, p[1] - .02, p[2] - 3.09))
    # Vorderwagen: Haube mit Mittelgrat, Seitenbleche mit Luftschlitzen
    def hq(y):
        u = (y - 1.38) / 1.57
        e = math.sqrt(max(0, 1 - (max(0, u - .74) / .30) ** 2.4))
        o = 1.655 - .085 * u ** 1.6 - (1 - e) * .30
        return (0, (o + .72) / 2, (.90 - .17 * u) * (.62 + .38 * e), (o - .72) / 2, 5.0)
    vorn = zug(hq, 1, (1.38, 2.95)).disp(lambda P: F(.020) * np.exp(-(P[:, 0] / .045) ** 2) * np.clip((P[:, 2] - 1.4) * 8, 0, 1) - F(.012) * np.exp(-((np.abs(P[:, 0]) - .36) / .04) ** 2) * np.clip((P[:, 2] - 1.4) * 8, 0, 1) * np.clip((2.6 - P[:, 1]) * 5, 0, 1), .02)
    haube = vorn.i(eben((0, 0, 1.316), (0, 0, -1)), .014).disp(beule((.34, 2.25, 1.60), .16, .022), 0)
    plastik(haube, L, .0125, 2300, ab=.03, ton=rost(.2, .3, [((.34, 2.25, 1.60), .25, .32), ((-.5, 1.5, 1.6), .3, .2)], staub=.10))
    seite = vorn.i(eben((0, 0, 1.302), (0, 0, 1)), .010)
    for k in range(5):
        seite = seite.cut(quader((.86, 1.56 + k * .105, 1.10), (.30, .035, .22), .015, (0, 0, .5)).mir(), .012)
    plastik(seite, L, .0125, 1700, ab=.03, ton=rost(.72, 1.0)), klotz((0, 2.1, 1.05), (1.15, 1.5, .40), "dunkel", fase=.02)
    for s in (-1, 1):
        strang([(s * .895, 1.42, 1.305), (s * .84, 2.0, 1.305), (s * .775, 2.55, 1.305)], .012, "chrome", 6, sm=2), klotz((s * .80, 2.52, 1.33), (.03, .09, .13), "chrome", (0, 0, -s * .1))
        strang([(s * .83, 2.34, 1.42), (s * .87, 2.36, 1.36), (s * .855, 2.36, 1.24)], 1, "belt", flach=(.05, .010), up=(s, 0, .2)), klotz((s * .872, 2.36, 1.30), (.018, .07, .055), "chrome")   # Haubengurte
    klotz((0, 1.41, 1.625), (1.60, .12, .045), "dark", (.1, 0, 0))
    # Haubenfigur: kleine Biberkelle
    dk = auf(haube, (0, 2.60, 2.2), (0, 0, -1), 0)
    plastik(ei((0, -.02, .125), (.060, .115, .016), (-.45, 0, 0)).disp(lambda P: F(.0025) * np.cos((P[:, 0] + P[:, 1]) * 190) * np.cos((P[:, 0] - P[:, 1]) * 190)).u(rohr([(0, .07, .0), (0, .075, .055), (0, .055, .085)], [.026, .014, .018]), .02).mv(*dk), "chrome", .0068, 480, ton=.7)
    # Kühlergrill mit zwei Schneidezähnen
    gr = quader((0, 2.935, 1.075), (1.20, .15, .56), .075).cut(quader((0, 2.985, 1.075), (1.02, .20, .40), .045), .018)
    plastik(gr, "chrome", .0115, 900, ab=.028, ton=.6), klotz((0, 2.915, 1.075), (1.06, .05, .44), "dunkel")
    for x, w in ((-.43, .1), (-.33, -.05), (-.23, 0), (.23, 0), (.33, .06), (.43, -.22)):
        strang([(x, 2.965, .885), (x + w * .1, 2.985, 1.08), (x + w * .3, 2.965, 1.265)], [.020, .024, .020], "steel", 7)
    for s in (-1, 1):
        plastik(quader((s * .104, 3.000, .985), (.178, .090, .56), .034).disp(lambda P: (P[:, 2] - 1.0) * F(-.06)), "tooth", .0125, 420, ab=.03)
    # vordere Kotflügel, die Lampen sitzen darauf wie Augen
    vf = platte([(2.90, .60), (2.95, .76), (2.90, .96), (2.72, 1.13), (2.42, 1.245), (2.02, 1.275), (1.66, 1.215), (1.36, 1.03), (1.14, .82), (.98, .68), (.94, .60)], 0, .70, 1.47, .13)
    lip = S(lambda P: (np.hypot(np.hypot(P[:, 1] - 1.95, P[:, 2] - .50) - .690, P[:, 0] - 1.455) - .024).astype(F), (1.42, 1.2, .5), (1.49, 2.7, 1.23))
    vf = vf.u(lip, .05).cut(rad, .012).i(eben((0, 0, .585), (0, 0, -1)), .02)
    plastik(vf, L, .0125, 1700, ab=.03, ton=rost(.58, .9))
    vl = S(lambda P: vf(P * np.array((-1, 1, 1), F)), (-1.50, .9, .5), (-.65, 3.0, 1.35)).disp(beule((-1.35, 2.82, .92), .14, .035), 0)
    plastik(vl, L, .0125, 1700, ab=.03, ton=rost(.58, .92, [((-1.35, 2.82, .92), .25, .35)]))
    for s in (-1, 1):
        plastik(ei((s * .99, 2.62, 1.275), (.10, .16, .10)), L, .018, 120, ton=.5)
        scheinwerfer((s * .99, 2.76, 1.335), .180, (s * .03, 1, .02), L, lid=("chrome", -.10 * s if s > 0 else .18))
        drehteil([(.052, 0), (.058, .01), (.050, .03), (0, .05)], "hatrot", 12, (s * 1.28, 2.90, .92), (0, 1, .1), ton=.5)
        # Unterbodenbleche schliessen die Radhäuser nach innen
        klotz((s * .72, 1.95, .80), (.03, 1.5, .40), "dunkel")
    # vordere Stossstange: Stahl mit Delle, Haken und Seil
    vs = zug(lambda x: (2.995 + .06 * math.cos(x * 1.25) - .02, .665 + .012 * x, .062, .115, 3.2), 0, (-1.24, 1.24)).disp(lambda P: beule((-.75, 3.10, .68), .16, .05)(P) - F(.018) * np.exp(-((P[:, 2] - .665 - .012 * P[:, 0]) / .03) ** 2), .01)
    plastik(vs, "chrome", .013, 1000, ab=.03, ton=lambda P, N: np.clip(.6 - .5 * np.exp(-((P[:, 0] + .75) / .2) ** 2), 0, 1))
    for q in (-.46, .46):
        klotz((q, 2.88, .665), (.09, .26, .11), "iron"), schraube((q, 3.095, .67), (0, 1, 0), .028)
    schild((.40, 3.125, .70), "NAG 1", .34, .115, back=False, rot=.03), strang(bogen(-.12, 3.12, .62, .055, -200, 80, 11), .018, "hatrot", 8, ton=.5)
    seil([(-.12, 3.14, .565), (-.20, 3.16, .50), (-.42, 3.14, .46), (-.70, 3.12, .56), (-.74, 3.12, .74), (-.62, 3.13, .79)], .018), seil([(-.62, 3.10 + .10 * math.cos(a) * .6, .69 + .115 * math.sin(a)) for a in np.linspace(1.5, 7.6, 14)], .018, sm=2)
    # Spiegel: links original, rechts ein Handspiegel aus dem Bad
    strang([(-1.06, 1.24, 1.55), (-1.20, 1.28, 1.62), (-1.27, 1.27, 1.74)], .014, "chrome", 6, sm=3), drehteil([(0, -.045), (.07, -.040), (.105, -.015), (.110, .0), (.100, .006), (.098, .0)], "chrome", 18, (-1.29, 1.26, 1.80), (.12, -1, 0), crease=60), drehteil([(.099, .001), (0, .003)], "glass", 16, (-1.29, 1.26, 1.80), (.12, -1, 0))
    drehteil([(0, -.012), (.095, -.012), (.105, 0), (.095, .012), (.086, .012), (.084, .006)], "rose", 18, (1.27, 1.25, 1.86), (-.12, -1, 0), ton=.5), drehteil([(.086, .007), (0, .007)], "glass", 16, (1.27, 1.25, 1.86), (-.12, -1, 0)), strang([(1.262, 1.25, 1.755), (1.235, 1.25, 1.60)], [.018, .015], "rose", 7, ton=.5), strang([(1.235, 1.25, 1.62), (1.08, 1.25, 1.54)], .012, "steel", 6)
    for z in (1.60, 1.635):
        strang([(1.24 + .024 * math.cos(a), 1.25 + .024 * math.sin(a), z) for a in np.linspace(0, 6.283, 9)[:-1]], 1, "sack", flach=(.030, .005), up=lambda p: (p[0] - 1.24, p[1] - 1.25, 0), closed=True, ton=.6)
    A.part("body")
    drehteil([(.096, .015), (.090, .045), (.070, .066), (.062, .062), (.040, .078), (.032, .074), (0, .084)], "rlamp", 18, (-1.12, -2.745, 1.12), (0, -1, 0), crease=70)
    A.part("lampeL", (-1.12, -2.79, 1.12), "body")
    plastik(quader((1.12, -2.825, 1.12), (.150, .04, .205), .018, (0, .06, 0)).disp(lambda P: F(.004) * np.cos(P[:, 2] * 220)), "rlamp", .011, 200)
    A.part("lampeR", (1.12, -2.81, 1.12), "body")
    # Lenkrad: Dreispeichen, mit Klebeband geflickt
    c = b_(-.44, 1.22, 1.78)
    strang([c + (.205 * math.cos(a), 0, .205 * math.sin(a)) for a in np.linspace(0, 6.283, 25)[:-1]], .021, "dark", 8, closed=True, wulst=lambda s, w: 1 + (.10 * math.cos(s * 160) if math.cos(w) < 0 else 0))
    for a in (.35, 2.79, 4.71):
        strang([c + (.02 * math.cos(a), .012, .02 * math.sin(a)), c + (.195 * math.cos(a), 0, .195 * math.sin(a))], [.018, .013], "chrome", 6)
    drehteil([(0, -.02), (.052, -.018), (.058, 0), (.045, .024), (0, .030)], "red", 16, c, (0, -1, 0), ton=.5), strang([c + (.205 * math.cos(a), 0, .205 * math.sin(a)) for a in (.95, 1.1, 1.25)], .028, "sack", 7, ton=.6)
    A.part("lenkrad", c, "body")
    plastik(quader((.02, 1.25, 2.20), (.44, .05, .155), .024), "dark", .012, 220), klotz((.02, 1.222, 2.20), (.385, .008, .115), "glass", fase=.003), strang([(.02, 1.26, 2.20), (.02, 1.27, 2.33)], .013, "chrome", 6)
    strang([(.15, 1.235, 2.12), (.152, 1.232, 2.04)], .003, "garn", 4), klotz((.135, 1.232, 1.995), (.045, .02, .08), "tooth", (0, .1, 0), .010), klotz((.170, 1.232, 2.000), (.045, .02, .08), "tooth", (0, -.1, 0), .010)   # Milchzähne am Spiegel
    A.part("spiegel", (.02, 1.24, 2.26), "body")

    # Zubehör: erscheint erst nach dem Kauf
    def seite_(q):
        aussen = (lambda y: -.135 * max(0, math.sin(math.pi * float(np.clip((y + 2.62) / 2.56, 0, 1)))) ** 1.3) if q < 0 else (lambda y: 0)
        for z, bs, m, k in ((1.570, [(.30, -1, .05), (.36, -1, .04)], "plank", .3), (1.755, [(.80, 1, .055), (.10, 1, .04)], "holzhell" if q > 0 else "plank2", .7)):
            y0, y1 = -2.66 + .03 * k, .0
            V = brett((q * 1.18, y0, z), (q * 1.18, y1, z + .012 * (k - .5)), .155, .052, m, up=(q, 0, 0), n=6, biss=bs, ton=k, schief=(.01, .02))
            if q < 0:
                V["V"][:, 0] += [aussen(y) for y in V["V"][:, 1]]
        for y in (-2.35, -1.35, -.35):
            x = q * 1.18 + aussen(y)
            klotz((x - q * .055, y, 1.60), (.045, .10, .56), "holzgrau", fase=.008)
            for z in (1.57, 1.755):
                schraube((x + q * .027, y, z + .02), (q, 0, 0), .017, "rund"), schraube((x + q * .027, y + .02, z - .03), (q, 0, 0), .013, "nagel")
    seite_(-1)
    brett((-1.16, -2.70, 1.575), (1.16, -2.70, 1.560), .155, .050, "plank", up=(0, -1, 0), n=4, biss=[(.42, 1, .05)]), brett((-1.17, -2.70, 1.745), (1.12, -2.70, 1.765), .150, .050, "holzhell", up=(0, -1, 0), n=4, biss=[(.93, 1, .06)])
    for x in (-.8, .1, .85):
        klotz((x, -2.655, 1.62), (.09, .045, .50), "holzgrau", fase=.008), schraube((x, -2.728, 1.575), (0, -1, 0), .016, "rund"), schraube((x, -2.728, 1.755), (0, -1, 0), .016, "schlitz")
    A.part("bordwand", (0, 0, 0), "body")
    seite_(1)
    A.part("klappe", (1.24, -1.35, 1.46), "body")   # Ladeseite, hängt beim Beladen herunter
    geldgurt(A, .74, -1.95, "gurt1"), geldgurt(A, .74, -.75, "gurt2")
    return ao(A, .8, solo=("bordwand", "klappe"))


# Wagen mit fester Kabine --------------------------------------------------------------------------------
def spiegeln(s, x):
    """Form für die Seite x (±1), gebaut wird rechts"""
    if x > 0:
        return s
    m = np.array((-1, 1, 1), F)
    a, b = s.lo * m, s.hi * m
    return S(lambda P: s(P * m), np.minimum(a, b), np.maximum(a, b))


def wagen(name, umr, w, kab, wk, fs, ff, fh, c, dach, zs=None, e=.15, ek=.10, neig=.20, plan=None, R=.50, ry=(-1.15, 1.15), rz=.42, extra=None, ton=None, tris=2600, kd=.05, lip=True, nach=None):
    """Umriss der Karosserie und der Kabine in der Seitenansicht (y, z), Fenster als Ausschnitte: fs seitlich, ff vorn, fh hinten (x, z).
    extra(form) darf die Karosserie weiterformen, nach(form) baut an."""
    y1, y0 = max(p[0] for p in umr), min(p[0] for p in umr)
    pl = plan or [(w, y1 - .55), (w * .93, y1 - .22), (w * .72, y1 + .02), (-w * .72, y1 + .02), (-w * .93, y1 - .22), (-w, y1 - .55), (-w, y0 + .50), (-w * .95, y0 + .16), (-w * .80, y0 - .02), (w * .80, y0 - .02), (w * .95, y0 + .16), (w, y0 + .50)]
    b = platte(umr, 0, -w, w, e).i(platte(pl, 2, -1, 4, 0), .12)
    if extra:
        b = extra(b)
    if lip:
        for y in ry:
            b = b.u(ring((w - .015, y, rz), R + .005, .034, 0, 1.0).i(eben((0, 0, rz - .12), (0, 0, -1))).mir(), .05)
    k = platte(kab, 0, -wk, wk, ek)
    z0 = min(p[1] for p in kab)
    n = (math.cos(neig), 0, math.sin(neig))
    k = k.i(eben((wk - .015, 0, z0 + .12), n), .06).i(eben((-wk + .015, 0, z0 + .12), (-n[0], 0, n[2])), .06)
    ym = sum(p[0] for p in kab) / len(kab)
    F_ = [platte(q, 0, -3, 3, .035) for q in fs] + [platte(q, 1, ym, 4, .035) for q in ff] + [platte(q, 1, -4, ym, .035) for q in fh]
    fen = alle(F_)
    form = b.u(k, kd)
    rl = alle([zyl((w, y, rz), R - .02, .62, 0, .02) for y in ry]).mir()
    lack = form.cut(fen, .012).cut(rl, .014)
    t = ton or rost(.40, .66, kraft=.16)
    if dach and dach != c:
        zs = zs or z0 + .10
        plastik(lack.i(eben((0, 0, zs), (0, 0, 1))), c, .016, tris, ab=.035, ton=t), plastik(lack.i(eben((0, 0, zs), (0, 0, -1))), dach, .015, int(tris * .5), ab=.035, ton=.5)
    else:
        plastik(lack, c, .016, int(tris * 1.4), ab=.035, ton=t)
    plastik(k.off(-.034).i(fen.off(.02)), "glass", .022, 460, ton=.5)
    klotz((0, (y0 + y1) / 2, .40), (w * 1.5, (y1 - y0) * .84, .16), "dunkel", fase=.03)
    for y in ry:
        strang([(-w + .1, y, rz), (w - .1, y, rz)], .045, "iron", 7), klotz((0, y, .60), (w * 1.46, .72, .30), "dunkel", fase=.02)
    if nach:
        nach(form)
    return form


def griff(form, y, z, s, m="chrome"):
    p = auf(form, (s * 1.6, y, z), (-s, 0, 0), 0)
    for q in (-.055, .055):
        eikorp(p + (s * .010, q, 0), (.018, .016, .018), m, 8, 6)
    strang([p + (s * .026, -.075, 0), p + (s * .032, 0, .003), p + (s * .026, .075, 0)], .012, m, 6, sm=2)


def aussenspiegel(form, y, z, s, m="chrome", r=.062):
    p = auf(form, (s * 1.6, y, z), (-s, 0, 0), 0)
    strang([p, p + (s * .06, .03, .05), p + (s * .11, .03, .09)], .010, "chrome", 6, sm=2), drehteil([(0, -.030), (r * .75, -.022), (r, -.002), (r * .92, .006)], m, 14, p + (s * .13, .03, .11), (s * .15, -1, 0), crease=60, ton=.5), drehteil([(r * .93, .004), (0, .006)], "glass", 12, p + (s * .13, .03, .11), (s * .15, -1, 0))


def stange(y, w, z, r=.055, d=1, m="chrome", bug=.07, hoerner=(.36,), flach=1.5):
    """Stossstange: d +1 vorn, -1 hinten"""
    P = [(-w, y - d * .20, z), (-w * .96, y - d * .05, z), (-w * .7, y + d * bug * .55, z), (0, y + d * bug, z), (w * .7, y + d * bug * .55, z), (w * .96, y - d * .05, z), (w, y - d * .20, z)]
    strang(P, 1, m, flach=(r * 2.2, r * .9), up=lambda p: (p[0] * .5, d, 0), sm=3, ton=.6)
    for x in hoerner:
        for s in (-1, 1):
            strang([(s * x, y + d * (bug + .01), z - r * 1.5), (s * x, y + d * (bug + .035), z), (s * x, y + d * (bug + .01), z + r * 1.8)], [.030, .036, .024], m, 8, sm=2, ton=.6), klotz((s * x, y - d * .10, z), (.06, .30, .07), "iron")


def koffer(c, s, m, rot=(0, 0, 0), riemen=True):
    A_, c = _R(rot), np.array(c, float)
    plastik(quader((0, 0, 0), s, .035).rot(*rot).mv(*c), m, .016, 380, ab=.03, ton=.5)
    fuge(quader((0, 0, 0), s, .035).rot(*rot).mv(*c), [c + A_ @ np.array((x * s[0] / 2, y * s[1] / 2, .02)) * 1.0 for x, y in ((-1, 1.2), (-.5, 1.2), (.5, 1.2), (1, 1.2))], A_ @ np.array((0, -1, 0)), .014, "dunkel")
    if riemen:
        for q in (-.28, .28):
            h, d = s[2] / 2 + .006, s[1] / 2 + .006
            strang([c + A_ @ np.array((q * s[0], y, z)) for y, z in ((-d, -h), (0, -h), (d, -h), (d, 0), (d, h), (0, h), (-d, h), (-d, 0))], 1, "belt", flach=(.045, .008), up=lambda p: p - c, closed=True)
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                eikorp(c + A_ @ (np.array((x, y, z)) * (np.array(s) / 2 - .022)), (.034, .034, .034), "chrome", 8, 6)


def nummer(form, y, z, t, back, w=.36, h=.115):
    p = auf(form, (0, y, z), (0, 1 if back else -1, 0), .014)
    schild(p, t, w, h, back)


def kombi():
    A = Asset("car0")
    def nach(f):
        for s in (-1, 1):   # Holzverkleidung wie am Familienkombi
            x = s * .985
            for z, h in ((.905, .055), (.585, .055)):
                klotz((x, -.32, z), (.030, 2.50, h), "holzhell", fase=.008)
            for y in (-1.545, -.58, .02, .90):
                klotz((x, y, .745), (.028, .055, .27), "holzhell", fase=.008)
            for y0, y1 in ((-.565, .0), (.05, .875)):
                klotz((s * .975, (y0 + y1) / 2, .745), (.020, y1 - y0 - .03, .27), "plank", fase=.004)
            klotz((s * .975, -1.50, .845), (.020, .06, .08), "plank", fase=.004)
            griff(f, .16, .965, s), griff(f, -.48, .965, s), aussenspiegel(f, .84, 1.03, s, "rose")
            fuge(f, [(s * 1.5, .92, z) for z in (.62, .8, .95, 1.02)] , (-s, 0, 0)), fuge(f, [(s * 1.5, .02, z) for z in (.55, .7, .9, 1.03)], (-s, 0, 0)), fuge(f, [(s * 1.5, .92, .50), (s * 1.5, .5, .48), (s * 1.5, -.55, .48)], (-s, 0, 0))
            scheinwerfer(auf(f, (s * .66, 2.2, .82), (0, -1, 0), .004), .135, (0, 1, .02), None, lid=("rose", 0))
            q = auf(f, (s * .74, -2.2, .80), (0, 1, 0), .0)
            klotz(q, (.12, .05, .24), "chrome", fase=.015), klotz(q - (0, .022, -.04), (.085, .03, .11), "rlamp", fase=.010), klotz(q - (0, .022, .075), (.085, .03, .06), "hatrot", fase=.010)
        klotz((0, 1.735, .72), (.86, .05, .17), "chrome", fase=.02), klotz((0, 1.752, .72), (.78, .03, .12), "dunkel", fase=.01)
        for k in range(9):
            klotz((-.34 + k * .085, 1.768, .72), (.016, .018, .115), "chrome", fase=.004)
        stange(1.72, .92, .47), stange(-1.72, .92, .47, d=-1), nummer(f, -2.4, .62, "OMA 7", True), nummer(f, 2.4, .56, "OMA 7", False)
        fuge(f, [(-.62, 1.60, 2), (-.60, 1.1, 2), (0, 1.04, 2), (.60, 1.1, 2), (.62, 1.60, 2)], (0, 0, -1)), fuge(f, [(-.72, -2.4, .60), (-.74, -2.4, 1.0)], (0, 1, 0)), fuge(f, [(.72, -2.4, .60), (.74, -2.4, 1.0)], (0, 1, 0))
        # Dachgepäck: vier Koffer, ein Schwimmring, alles knapp verzurrt
        for s in (-1, 1):
            strang([(s * .58, .42, 1.62), (s * .58, .34, 1.74), (s * .58, -.5, 1.745), (s * .58, -1.36, 1.74), (s * .58, -1.44, 1.62)], .020, "chrome", 7, sm=3)
        for y in (.25, -.25, -.75, -1.25):
            strang([(-.60, y, 1.735), (.60, y, 1.735)], .015, "chrome", 6)
        koffer((-.20, -.05, 1.885), (.72, .50, .27), "leder", (0, 0, .06)), koffer((.36, -.72, 1.865), (.42, .74, .23), "navy", (0, 0, -.05)), koffer((-.22, -.80, 1.90), (.66, .56, .30), "mint", (0, 0, .03)), koffer((-.08, -.40, 2.145), (.60, .44, .20), "rose", (.03, .05, .28))
        g = ring((.30, -.02, 2.06), .20, .075, 2).rot(.0, -.25, 0, at=(.30, 0, 2.05))
        plastik(g, "post", .014, 460, ab=.03, ton=.5)
        for a in (.4, 1.97, 3.54, 5.11):
            m = b_(.30 + .20 * math.cos(a), -.02 + .20 * math.sin(a), 0)
            z = 2.05 + (m[0] - .30) * .25
            t = b_(math.cos(a), math.sin(a), .25 * math.cos(a))
            strang([(m[0], m[1], z) + (t * math.cos(u) + b_(0, 0, 1) * math.sin(u)) * .078 for u in np.linspace(0, 6.283, 13)[:-1]], 1, "hatrot", flach=(.075, .006), up=lambda p: np.array(p) - (m[0], m[1], z), closed=True)
    wagen("car0", [(1.68, .36), (1.74, .60), (1.68, .92), (1.12, 1.01), (.95, 1.04), (-1.64, 1.05), (-1.72, .72), (-1.68, .36)], .97, [(1.00, 1.00), (.60, 1.60), (.40, 1.655), (-1.42, 1.67), (-1.58, 1.58), (-1.68, 1.00)], .90,
          [[(.76, 1.10), (.45, 1.54), (.06, 1.56), (.06, 1.10)], [(-.02, 1.10), (-.02, 1.56), (-.58, 1.56), (-.58, 1.10)], [(-.67, 1.10), (-.67, 1.56), (-1.38, 1.555), (-1.48, 1.10)]], [[(-.70, 1.10), (.70, 1.10), (.60, 1.55), (-.60, 1.55)]], [[(-.68, 1.12), (.68, 1.12), (.58, 1.53), (-.58, 1.53)]], "rose", "rose", nach=nach)
    return ao(A.part(), .6)


def kugel_():
    A = Asset("car1")
    def extra(b):
        for y, l in ((1.15, .62), (-1.15, .60)):   # aufgesetzte Kotflügel
            b = b.u(ei((.84, y, .50), (.17, l, .46)).cut(quader((.84, y, -.12), (1, 2, .98), .02), .02).mir(), .03)   # unten auf Höhe der Stossstange gerade abgeschnitten
        return b.disp(lambda P: F(.022) * np.exp(-(P[:, 0] / .05) ** 2) * (P[:, 1] > .85) * np.clip((P[:, 2] - .7) * 6, 0, 1), .02)
    def nach(f):
        for s in (-1, 1):
            griff(f, -.22, 1.02, s), aussenspiegel(f, .70, 1.12, s, "sand"), scheinwerfer((s * .80, 1.58, .80), .145, (0, 1, .10), "sand", lid=("chrome", 0))
            fuge(f, [(s * 1.5, .62, z) for z in (.50, .8, 1.02, 1.10)], (-s, 0, 0)), fuge(f, [(s * 1.5, -.32, z) for z in (.50, .8, 1.02, 1.10)], (-s, 0, 0)), fuge(f, [(s * 1.5, .62, .50), (s * 1.5, .1, .48), (s * 1.5, -.32, .50)], (-s, 0, 0))
            drehteil([(.075, 0), (.082, .012), (.070, .030)], "chrome", 14, auf(f, (s * .72, -2.4, .74), (0, 1, 0), 0), (0, -1, .15)), drehteil([(.070, .02), (.045, .045), (0, .055)], "rlamp", 14, auf(f, (s * .72, -2.4, .74), (0, 1, 0), 0), (0, -1, .15))
            plastik(quader((s * .93, 0, .40), (.16, 1.30, .06), .025), "dark", .02, 120)
        stange(1.60, .84, .44, .040, hoerner=(.34,)), stange(-1.60, .84, .44, .040, d=-1, hoerner=(.34,)), nummer(f, -2.4, .62, "MURMEL", True, .40), nummer(f, 2.4, .55, "MURMEL", False, .38)
        for k in range(6):   # Lüftungsschlitze am Heck
            for s in (-1, 1):
                p = [auf(f, (s * x, -1.2 - k * .045, 2), (0, 0, -1), .003) for x in (.06, .22)]
                strang(p, .009, "dunkel", 5, ende="plan")
        fuge(f, [(-.46, 1.52, 2), (-.52, 1.0, 2), (-.40, .86, 2), (.40, .86, 2), (.52, 1.0, 2), (.46, 1.52, 2)], (0, 0, -1), sm=3)
        eikorp(auf(f, (0, 1.42, 2), (0, 0, -1), .01), (.02, .05, .02), "chrome", 8, 6)
        # aufgerolltes Faltdach
        strang([(-.50, -.42, 1.72), (0, -.44, 1.755), (.50, -.42, 1.72)], .070, "sack", 10, sm=3, wulst=lambda s, w: 1 + .08 * math.sin(s * 40)), plastik(platte([(-.44, -.38), (.44, -.38), (.44, .28), (-.44, .28)], 2, 1.5, 1.9, .05).i(f.shell(-.02, .006)), "dunkel", .016, 200)
        for x in (-.3, .3):
            strang([(x, -.42 + .076 * math.cos(a), 1.74 + .076 * math.sin(a)) for a in np.linspace(0, 6.283, 11)[:-1]], 1, "leder", flach=(.03, .006), up=lambda p: (0, p[1] + .42, p[2] - 1.74), closed=True)
    wagen("car1", [(1.52, .38), (1.60, .60), (1.50, .84), (1.22, 1.00), (.86, 1.10), (-.95, 1.10), (-1.32, .98), (-1.58, .70), (-1.60, .38)], .90, [(.92, 1.02), (.70, 1.36), (.40, 1.62), (.0, 1.72), (-.45, 1.70), (-.88, 1.50), (-1.22, 1.20), (-1.40, .95)], .80,
          [[(.66, 1.13), (.50, 1.38), (.24, 1.54), (-.06, 1.58), (-.06, 1.13)], [(-.15, 1.13), (-.15, 1.58), (-.44, 1.56), (-.74, 1.40), (-.92, 1.16)]], [[(-.58, 1.14), (.58, 1.14), (.50, 1.44), (.28, 1.54), (-.28, 1.54), (-.50, 1.44)]], [[(-.42, 1.22), (.42, 1.22), (.34, 1.50), (-.34, 1.50)]], "sand", "plum", e=.24, ek=.17, neig=.34, zs=1.115, extra=extra, lip=False, R=.49, nach=nach)
    return ao(A.part(), .6)


def kreuzer():
    A = Asset("car2")
    def extra(b):   # Heckflossen
        fl = platte([(-.30, .92), (-1.10, 1.06), (-1.92, 1.30), (-2.00, 1.22), (-1.90, .80), (-.3, .80)], 0, .80, .95, .045).mir()
        return b.u(fl, .05).disp(lambda P: -F(.016) * np.exp(-((P[:, 2] - .74) / .035) ** 2) * (np.abs(P[:, 0]) > .8), .01)
    def nach(f):
        for s in (-1, 1):
            strang([auf(f, (s * 1.6, y, z), (-s, 0, 0), .016) for y, z in ((1.68, .80), (1.0, .82), (0, .80), (-.6, .76), (-1.0, .66), (-1.80, .66))], 1, "chrome", flach=(.040, .016), up=(s, 0, 0), sm=2, ton=.7)
            griff(f, .06, .93, s), griff(f, -.62, .93, s), aussenspiegel(f, .74, .98, s)
            fuge(f, [(s * 1.5, .76, z) for z in (.50, .66, .82, .97)], (-s, 0, 0)), fuge(f, [(s * 1.5, -.08, z) for z in (.50, .66, .82, .97)], (-s, 0, 0)), fuge(f, [(s * 1.5, .76, .50), (s * 1.5, .1, .48), (s * 1.5, -.68, .50)], (-s, 0, 0))
            for x in (.50, .77):
                scheinwerfer(auf(f, (s * x, 2.6, .76), (0, -1, 0), .004), .105, (0, 1, 0))
            strang([auf(f, (s * .36, 2.6, .90), (0, -1, 0), .015), auf(f, (s * .64, 2.6, .925), (0, -1, 0), .025), auf(f, (s * .86, 2.6, .90), (0, -1, 0), .02)], .020, "chrome", 6, sm=2)
            p = b_(s * .875, -1.96, 1.18)   # Rakete als Rücklicht
            drehteil([(.052, -.02), (.060, .01), (.052, .035)], "chrome", 12, p, (0, -1, .1)), drehteil([(.050, .03), (.036, .08), (0, .14)], "rlamp", 12, p, (0, -1, .1)), drehteil([(.05, 0), (.055, .014), (.04, .03), (0, .034)], "rlamp", 12, auf(f, (s * .60, -2.6, .72), (0, 1, 0), 0), (0, -1, 0))
        klotz((0, 1.885, .66), (1.10, .05, .16), "dunkel", fase=.02)
        for k in range(3):
            strang([(-.56, 1.90, .60 + k * .055), (0, 1.925, .60 + k * .055), (.56, 1.90, .60 + k * .055)], .011, "chrome", 5, sm=2)
        stange(1.88, .96, .46, .062, bug=.09, hoerner=()), stange(-1.92, .96, .46, .062, d=-1, bug=.09, hoerner=())
        for s in (-1, 1):
            for y, d in ((1.95, 1), (-1.99, -1)):
                drehteil([(.060, 0), (.056, .05), (.03, .11), (0, .125)], "chrome", 12, (s * .52, y, .49), (0, d, 0), crease=60)
        nummer(f, -2.6, .60, "FLOTT", True), strang([(0, 1.80, .905), (0, 1.62, .955), (0, 1.5, .945)], [.008, .022, .008], "chrome", 6, sm=2)
        fuge(f, [(-.72, 1.72, 2), (-.74, .92, 2), (.74, .92, 2), (.72, 1.72, 2)], (0, 0, -1)), fuge(f, [(-.64, -1.88, 2), (-.66, -1.45, 2), (.66, -1.45, 2), (.64, -1.88, 2)], (0, 0, -1))
        # Wackelfigur: Zylinder auf der Hutablage bleibt draussen, dafür Blechdosen am Seil
        seil([(.20, -1.98, .42), (.24, -2.10, .22), (.20, -2.28, .10)], .010), drehteil([(0, 0), (.055, 0), (.055, .13), (.048, .13)], "steel", 12, (.20, -2.30, .06), (.2, -1, .05)), drehteil([(0, 0), (.055, 0), (.055, .13), (.048, .13)], "rose", 12, (.02, -2.22, .06), (-.5, -1, .02), ton=.5), seil([(-.05, -1.98, .42), (0, -2.08, .20), (.03, -2.20, .09)], .010)
    wagen("car2", [(1.82, .38), (1.88, .62), (1.84, .84), (1.60, .92), (.92, .98), (-1.0, .98), (-1.86, .96), (-1.94, .74), (-1.88, .38)], .96, [(1.00, .94), (.62, 1.42), (.44, 1.47), (-.78, 1.48), (-.98, 1.42), (-1.36, .94)], .86,
          [[(.78, 1.02), (.48, 1.38), (-.06, 1.39), (-.06, 1.02)], [(-.13, 1.02), (-.13, 1.39), (-.72, 1.39), (-1.04, 1.02)]], [[(-.72, 1.03), (.72, 1.03), (.62, 1.38), (-.62, 1.38)]], [[(-.68, 1.05), (.68, 1.05), (.58, 1.37), (-.58, 1.37)]], "mint", "post", e=.10, neig=.24, extra=extra, zs=1.0, nach=nach)
    return ao(A.part(), .6)


def kasten_():
    A = Asset("car3")
    def nach(f):
        for s in (-1, 1):
            griff(f, .34, 1.02, s), aussenspiegel(f, 1.02, 1.16, s, "plum", .075), scheinwerfer(auf(f, (s * .62, 2.4, .84), (0, -1, 0), .004), .140, (0, 1, .04), None, lid=("plum", .1 * s))
            fuge(f, [(s * 1.5, 1.06, z) for z in (.60, .8, 1.0, 1.10)], (-s, 0, 0)), fuge(f, [(s * 1.5, .24, z) for z in (.5, .8, 1.2, 1.82)], (-s, 0, 0)), fuge(f, [(s * 1.5, 1.02, .52), (s * 1.5, .24, .50)], (-s, 0, 0))
            for z in (.93, 1.06):   # Zierleisten
                strang([auf(f, (s * 1.6, y, z), (-s, 0, 0), .003) for y in (.18, -.6, -1.5)], 1, "chrome", flach=(.018, .010), up=(s, 0, 0))
            blech([(-1.42, 1.18), (.08, 1.18), (.08, 1.72), (-1.42, 1.72)], 0, .880 if s > 0 else -.905, .905 if s > 0 else -.880, "cream", .012, ton=.5)
            text("TEPPICHE", (s * .908, -.67, 1.50), .225, "navy", .008, side=s), text("LEISE GELIEFERT", (s * .908, -.67, 1.29), .098, "hatrot", .008, side=s)
            q = auf(f, (s * .78, -2.4, .78), (0, 1, 0), 0)
            klotz(q, (.10, .05, .22), "chrome", fase=.012), klotz(q - (0, .022, 0), (.07, .03, .17), "rlamp", fase=.010)
        klotz((0, 1.70, .70), (.70, .05, .14), "chrome", fase=.02), klotz((0, 1.715, .70), (.62, .03, .09), "dunkel", fase=.01), stange(1.68, .90, .46, .045), stange(-1.70, .90, .46, .045, d=-1)
        fuge(f, [(0, -2.4, .55), (0, -2.4, 1.2), (0, -2.4, 1.80)], (0, 1, 0)), nummer(f, -2.4, .62, "ROLLT", True)
        for s in (-1, 1):
            for z in (.80, 1.60):
                strang([(s * .86, -1.70, z - .05), (s * .86, -1.70, z + .05)], .018, "chrome", 7)
        strang([(.10, -1.715, .86), (.10, -1.735, 1.0), (.10, -1.715, 1.12)], .014, "chrome", 6, sm=2)
        # Teppichrollen auf dem Dach
        for s in (-1, 1):
            for y in (.35, -.55, -1.40):
                strang([(s * .62, y, 1.90), (s * .62, y, 2.02)], .018, "steel", 6)
        for y in (.35, -.55, -1.40):
            strang([(-.68, y, 2.02), (.68, y, 2.02)], .020, "steel", 6)
        for (x, z, r, l, m), y0 in zip(((-.38, 2.17, .15, 2.35, "vestfutter"), (.0, 2.19, .17, 2.7, "stoffnavy"), (.40, 2.165, .145, 2.2, "sack"), (.19, 2.44, .14, 2.5, "leder")), (-1.62, -1.85, -1.55, -1.72)):
            P, n = [], 22   # Spirale im Stirnbild
            strang([(x, y0, z), (x + .01, y0 + l / 2, z - .012), (x, y0 + l, z)], r, m, 14, sm=2, ende="plan", ton=.5)
            for y in (y0 - .004, y0 + l + .004):
                strang([(x + r * (1 - k / n * .85) * math.cos(k * .8), y, z + r * (1 - k / n * .85) * math.sin(k * .8)) for k in range(n)], .008, "garn", 4)
            for u in (.03, .97):
                strang([(x + (r + .004) * math.cos(a), y0 + l * u, z + (r + .004) * math.sin(a)) for a in np.linspace(0, 6.283, 15)[:-1]], 1, "garn", flach=(.05, .008), up=lambda p: (p[0] - x, 0, p[2] - z), closed=True)
        for y in (.2, -1.2):
            strang([(-.60, y, 2.02), (-.52, y, 2.26), (-.10, y, 2.40), (.16, y, 2.595), (.36, y, 2.52), (.56, y, 2.24), (.62, y, 2.02)], 1, "belt", flach=(.055, .010), up=lambda p: (p[0], 0, p[2] - 2.0), sm=3)
    wagen("car3", [(1.60, .38), (1.68, .62), (1.62, .90), (1.34, 1.06), (1.10, 1.12), (-1.62, 1.12), (-1.68, .70), (-1.66, .38)], .96, [(1.22, 1.04), (.86, 1.62), (.62, 1.86), (.36, 1.92), (-1.50, 1.94), (-1.66, 1.82), (-1.68, 1.04)], .905,
          [[(.98, 1.18), (.74, 1.56), (.58, 1.70), (.32, 1.72), (.32, 1.18)]], [[(-.70, 1.18), (.70, 1.18), (.62, 1.66), (-.62, 1.66)]], [[(-.62, 1.30), (-.08, 1.30), (-.08, 1.66), (-.58, 1.66)], [(.08, 1.30), (.62, 1.30), (.58, 1.66), (.08, 1.66)]], "plum", "plum", neig=.045, ek=.13, tris=2200, nach=nach)
    return ao(A.part(), .6)


def taxi():
    A = Asset("taxi")
    def nach(f):
        for s in (-1, 1):
            griff(f, .10, .90, s, "dark"), griff(f, -.62, .90, s, "dark"), aussenspiegel(f, .80, .98, s, "dark")
            for y in (.84, -.02):
                fuge(f, [(s * 1.5, y, z) for z in (.50, .66, .82, .98)], (-s, 0, 0))
            fuge(f, [(s * 1.5, .84, .50), (s * 1.5, .1, .48), (s * 1.5, -.60, .50)], (-s, 0, 0))
            for k in range(22):   # Karoband
                y = -1.40 + k * .13
                if abs(abs(y) - 1.15) < .47:
                    continue
                for j in (0, 1):
                    if (k + j) % 2:
                        p = auf(f, (s * 1.6, y, .735 + j * .062), (-s, 0, 0), .003)
                        klotz(p, (.008, .128, .061), "ink", fase=.002)
            q = auf(f, (s * .66, 2.4, .76), (0, -1, 0), 0)
            klotz(q, (.36, .05, .22), "chrome", fase=.02), klotz(q + (0, .020, 0), (.30, .04, .16), "lamp", fase=.02), klotz(auf(f, (s * .90, 2.4, .76), (0, -1, 0), 0), (.09, .06, .20), "hatrot", fase=.015)
            q = auf(f, (s * .70, -2.4, .76), (0, 1, 0), 0)
            klotz(q, (.40, .05, .17), "chrome", fase=.015)
            for k in range(3):
                klotz(q + ((k - 1) * .118, -.022, 0), (.105, .03, .125), "rlamp" if k != 1 else "paper", fase=.010)
        klotz((0, 1.80, .76), (.84, .04, .20), "dark", fase=.012)
        for k in range(5):
            klotz((0, 1.822, .69 + k * .036), (.82, .016, .012), "chrome", fase=.004)
        for y, d in ((1.80, 1), (-1.80, -1)):
            plastik(quader((0, y + d * .06, .47), (1.90, .16, .17), .05), "steel", .02, 260, ab=.03), klotz((0, y + d * .145, .47), (1.84, .02, .06), "dark", fase=.008)
        nummer(f, -2.4, .62, "HALT 4", True)
        fuge(f, [(-.78, 1.70, 2), (-.78, .96, 2), (.78, .96, 2), (.78, 1.70, 2)], (0, 0, -1)), fuge(f, [(-.76, -1.70, 2), (-.76, -1.16, 2), (.76, -1.16, 2), (.76, -1.70, 2)], (0, 0, -1))
        # Dachzeichen und der Kaffee, den der Fahrer oben vergessen hat
        klotz((0, -.10, 1.645), (.66, .26, .05), "dark", fase=.015), plastik(quader((0, -.10, 1.765), (.60, .20, .22), .05), "lamp", .016, 220), text("TAXI", (0, -.203, 1.765), .155, "ink", .008), text("TAXI", (0, .003, 1.765), .155, "ink", .008, back=True)
        drehteil([(0, 0), (.040, 0), (.054, .13), (.050, .13)], "paper", 14, (.46, -.45, 1.605)), drehteil([(.057, .125), (.057, .140), (.048, .155), (0, .155)], "dark", 14, (.46, -.45, 1.605)), drehteil([(.0465, .045), (.0515, .095)], "sack", 14, (.46, -.45, 1.605))
        strang([(-.60, -.95, 1.58), (-.64, -1.0, 1.95), (-.70, -1.06, 2.25)], [.008, .005, .003], "dark", 5)
    wagen("taxi", [(1.76, .38), (1.80, .60), (1.78, .90), (1.0, .97), (-1.10, .98), (-1.76, .95), (-1.80, .60), (-1.76, .38)], .97, [(1.02, .92), (.62, 1.52), (.50, 1.595), (-.78, 1.61), (-.90, 1.54), (-1.20, .92)], .88,
          [[(.80, 1.02), (.50, 1.48), (.02, 1.50), (.02, 1.02)], [(-.06, 1.02), (-.06, 1.50), (-.72, 1.50), (-.94, 1.02)]], [[(-.74, 1.03), (.74, 1.03), (.64, 1.48), (-.64, 1.48)]], [[(-.72, 1.06), (.72, 1.06), (.62, 1.48), (-.62, 1.48)]], "post", "post", e=.075, ek=.07, neig=.17, nach=nach)
    return ao(A.part(), .6)


def streife():
    """Kleiner, runder Streifenwagen unter einer viel zu grossen Dienstmütze"""
    A = Asset("streife")
    def nach(f):
        for s in (-1, 1):
            t = platte([(.70, .50), (.76, .70), (.76, 1.06), (-.34, 1.06), (-.34, .70), (-.28, .50)], 0, -2, 2, .03)
            plastik(f.shell(-.010, .008).i(t, .006).i(eben((s * .5, 0, 0), (-s, 0, 0))), "post", .014, 460, ab=.005, ton=rost(.45, .62, kraft=.2))
            griff(f, -.18, .99, s), aussenspiegel(f, .74, 1.12, s, "blue")
            q = auf(f, (s * 1.6, .21, .78), (-s, 0, 0), .010)
            drehteil([(.165, 0), (.165, .010), (.15, .016), (0, .016)], "chrome", 18, q, (s, 0, 0), ton=.6), drehteil([(.120, .015), (.120, .021), (0, .021)], "blue", 16, q, (s, 0, 0)), text("P", q + (s * .024, 0, 0), .16, "paper", .008, side=s)
            scheinwerfer((s * .60, 1.60, .80), .145, (0, 1, .06), "blue", lid=("blue", .28 * s))
            drehteil([(.085, 0), (.092, .012), (.078, .03)], "chrome", 14, auf(f, (s * .64, -2.4, .80), (0, 1, 0), 0), (0, -1, .1)), drehteil([(.078, .02), (.05, .048), (0, .056)], "rlamp", 14, auf(f, (s * .64, -2.4, .80), (0, 1, 0), 0), (0, -1, .1))
        # Rammbügel, Kühler, Funkantenne, Schlagstock
        stange(1.62, .88, .45, .050, hoerner=()), stange(-1.64, .88, .45, .050, d=-1)
        for s in (-1, 1):
            strang([(s * .34, 1.60, .42), (s * .34, 1.80, .46), (s * .34, 1.82, .74), (s * .20, 1.82, .84), (0, 1.82, .85)], .032, "dark", 8, sm=3)
        strang([(-.34, 1.82, .60), (.34, 1.82, .60)], .028, "dark", 7)
        klotz((0, 1.655, .70), (.62, .05, .18), "chrome", fase=.02), klotz((0, 1.670, .70), (.54, .03, .13), "dunkel", fase=.01)
        for k in range(6):
            klotz((-.20 + k * .08, 1.688, .70), (.014, .014, .12), "chrome", fase=.004)
        nummer(f, -2.4, .60, "POL 1", True), schild((0, 1.862, .60), "POL 1", .34, .11, False), text("POLIZEI", auf(f, (0, -2.4, .80), (0, 1, 0), .012), .125, "post", .012)
        strang([(-.72, -1.15, .95), (-.76, -1.25, 1.6), (-.86, -1.42, 2.15)], [.010, .006, .004], "dark", 5, sm=2)
        fuge(f, [(-.56, 1.50, 2), (-.60, .98, 2), (.60, .98, 2), (.56, 1.50, 2)], (0, 0, -1), sm=2)
        # Beamter: nur zwei besorgte Augen und Brauen hinter Glas
        for q in (-1, 1):
            c = b_(-.30 + q * .115, .74, 1.36)
            eikorp(c, (.095, .055, .115), "white", 16, 10), eikorp(c + (-q * .012, .050, -.015), (.026, .014, .034), "black", 10, 7)
            strang([c + (-.08, .045, .125 + q * .035), c + (0, .055, .150), c + (.08, .045, .125 - q * .035)], [.014, .022, .014], "braue", 7, sm=2)
    f = wagen("streife", [(1.56, .38), (1.63, .60), (1.54, .86), (1.24, 1.00), (.90, 1.08), (-1.0, 1.08), (-1.36, .98), (-1.58, .72), (-1.60, .38)], .93, [(.96, 1.00), (.72, 1.40), (.46, 1.68), (.20, 1.76), (-.52, 1.76), (-.86, 1.62), (-1.22, 1.00)], .84,
              [[(.70, 1.12), (.50, 1.46), (.28, 1.62), (.02, 1.64), (.02, 1.12)], [(-.08, 1.12), (-.08, 1.64), (-.54, 1.62), (-.72, 1.50), (-.90, 1.12)]], [[(-.62, 1.10), (.62, 1.10), (.54, 1.58), (-.54, 1.58)]], [[(-.56, 1.16), (.56, 1.16), (.48, 1.56), (-.48, 1.56)]], "blue", "blue", e=.20, ek=.16, neig=.24, extra=lambda b: b.disp(lambda P: F(.016) * np.exp(-((np.abs(P[:, 0]) - .30) / .05) ** 2) * (P[:, 1] > .95) * (P[:, 2] > .85), .02), nach=nach)
    A.part("body")
    # Dienstmütze: gewölbter Teller mit Keder und Falten, gewebtes Band, Kordel, Lackschirm, Wappen
    kipp = lambda P: P[:, 2] - .115 * (P[:, 1] + .1) - .03 * np.abs(P[:, 1] + .1) ** 1.6 * (P[:, 1] > 0)
    def teller(P):
        z = kipp(P) - 2.26
        r = np.hypot(P[:, 0], (P[:, 1] + .10) * 1.01)
        a = np.arctan2(P[:, 1] + .1, P[:, 0])
        falt = .022 * np.cos(a * 13 + 2 * np.sin(a * 3)) * np.clip((1.22 - r) / .4, 0, 1) * np.clip((r - .75) / .3, 0, 1) * (z < .02)
        o = np.interp(r, [0, .5, .9, 1.15, 1.27, 1.32], [.17, .185, .15, .085, .035, 0]) + .018 * np.cos(P[:, 0] * 3.4 + 1) * np.clip(1 - r, 0, 1)
        u = np.interp(r, [0, .84, 1.0, 1.2, 1.32], [-.30, -.30, -.17, -.06, 0]) + falt
        return (np.maximum(np.maximum(z - o, u - z) * .8, r - 1.32)).astype(F)
    plastik(S(teller, (-1.36, -1.46, 1.84), (1.36, 1.26, 2.66)), "stoffnavy", .020, 2200, ab=.05, ton=.75, lip=1.3)
    rand = [(1.315 * math.cos(a), -.10 + 1.30 * math.sin(a), 0) for a in np.linspace(0, 6.283, 41)[:-1]]
    strang([(x, y, 2.26 + .115 * (y + .1) + .03 * abs(y + .1) ** 1.6 * (y > 0)) for x, y, _ in rand], .026, "hatrot", 7, closed=True, ton=.5)
    if DET[0] >= 1:
        for k in range(8):   # Kappnähte auf dem Teller
            a = 6.283 * k / 8 + .2
            pts = []
            for r in (.10, .5, .9, 1.2):
                x, y = r * math.cos(a), -.10 + r * math.sin(a)
                pts.append((x, y, 2.262 + float(np.interp(r, [0, .5, .9, 1.15, 1.27], [.17, .185, .15, .085, .035])) + .018 * math.cos(x * 3.4 + 1) * max(0, 1 - r) + .115 * (y + .1) + .03 * abs(y + .1) ** 1.6 * (y > 0)))
            strang(pts, .007, "navy", 5, sm=3)
    eikorp((0, -.10, 2.44), (.07, .07, .04), "stoffnavy", 14, 8)
    drehteil([(.80, 1.83), (.885, 1.83), (.90, 1.86), (.905, 2.10), (.88, 2.13)], "navy", 36, (0, -.05, 0), ton=.5, crease=50)
    for k in range(3):
        drehteil([(.905, 1.885 + k * .075), (.916, 1.892 + k * .075), (.916, 1.925 + k * .075), (.905, 1.932 + k * .075)], "stoffnavy", 36, (0, -.05, 0), ton=.8)
    P = [(.925 * math.cos(a), -.05 + .945 * math.sin(a), 1.90 + .05 * (1 - abs(math.cos(a)))) for a in np.linspace(.12, math.pi - .12, 21)]
    for d in (0, math.pi):   # gedrehte Kordel
        strang([np.array(p) + (0, 0, .016 * math.sin(k * 1.9 + d)) for k, p in enumerate(glaetten(P, 3))], .020, "chrome", 6, ton=.7)
    for s in (-1, 1):
        drehteil([(.055, 0), (.055, .015), (.035, .035), (0, .04)], "chrome", 14, (s * .905, .10, 1.93), (s, .1, 0), ton=.7)
    def schirm(P):
        x, y = P[:, 0], P[:, 1] - .30
        z = 1.90 - .30 * np.clip(y - .25, 0, 2) ** 1.5 - .10 * np.abs(x) ** 2.2
        r = np.hypot(x / .90, y / .98)
        return (np.maximum(np.maximum(np.abs(P[:, 2] - z) - .020, (r - 1) * .9), .84 - np.hypot(x, P[:, 1] + .05))).astype(F)
    plastik(S(schirm, (-.93, .25, 1.45), (.93, 1.30, 1.95)), "black", .017, 900, ab=.03, lip=1.25)
    strang([(.895 * math.cos(a), .30 + .975 * math.sin(a), 1.905 - .30 * max(0, .975 * math.sin(a) - .25) ** 1.5 - .10 * abs(.895 * math.cos(a)) ** 2.2) for a in np.linspace(.12, math.pi - .12, 21)], .024, "black", 7)
    def wappen(k, y0, y1, m, ton=.7):
        blech([(x * k, 2.255 + (z - 2.255) * k) for x, z in ((0, 2.02), (.13, 2.10), (.18, 2.24), (.17, 2.40), (.07, 2.44), (0, 2.49), (-.07, 2.44), (-.17, 2.40), (-.18, 2.24), (-.13, 2.10))], 1, y0, y1, m, .012, ton=ton, M=np.array(Matrix.Translation((0, .885, 2.26)) @ Euler((-.12, 0, 0)).to_matrix().to_4x4() @ Matrix.Translation((0, 0, -2.26)))[:3])
    wappen(1.05, 0, .045, "chrome"), wappen(.78, .04, .062, "hatrot", .12)   # frisch poliert, die Streife nimmt sich ernst
    for s in (-1, 1):
        klotz((s * .042, .955, 2.255), (.070, .02, .15), "tooth", (-.12, 0, 0), .010)
    A.part("muetze", (0, -.05, 1.84), "body")
    for q, m in ((-1, "rlamp"), (1, "blamp")):
        c = b_(q * .34, -.95, 1.80)
        drehteil([(.13, -.14), (.14, -.12), (.14, -.075), (.12, -.06)], "chrome", 14, c), drehteil([(.118, -.07), (.122, -.02), (.108, .07), (.06, .125), (0, .135)], m, 14, c, crease=70)
        A.part("blaulicht" + ("L" if q < 0 else "R"), c, "body")
    return ao(A, .6)


def bauer(c):
    """Bauer mit Latzhose, Bart und zerfranstem Strohhut"""
    x, y, z = c
    k = ei((x, y, z + .30), (.31, .27, .36)).u(ei((x, y + .10, z + .20), (.27, .24, .24)), .10).u(kapsel((x - .14, y + .05, z + .02), (x - .20, y + .50, z - .02), .13, .11), .08).u(kapsel((x + .14, y + .05, z + .02), (x + .20, y + .50, z - .02), .13, .11), .08)
    k = k.u(kapsel((x - .20, y + .50, z - .02), (x - .21, y + .56, z - .36), .10, .085), .05).u(kapsel((x + .20, y + .50, z - .02), (x + .21, y + .56, z - .36), .10, .085), .05).disp(lambda P: F(.010) * rausch(P, 8, 5), .01)
    plastik(k, "stoffnavy", .016, 1100, ab=.03, ton=.5)
    for s in (-1, 1):
        plastik(rohr([(x + s * .24, y - .02, z + .50), (x + s * .37, y + .16, z + .28), (x + s * .17, y + .50, z + .28)], [.105, .088, .070], .04), "vestfutter", .014, 420, ab=.03, ton=.5), eikorp((x + s * .165, y + .545, z + .285), (.062, .066, .060), "haut", 12, 8)
        strang([(x + s * .14, y + .285, z + .38), (x + s * .17, y + .20, z + .60), (x + s * .14, y - .10, z + .62), (x + s * .05, y - .27, z + .40)], 1, "stoffnavy", flach=(.05, .016), up=lambda p: (p[0] - x, p[1] - y, .3), sm=3), drehteil([(.020, 0), (.016, .01), (0, .012)], "chrome", 8, (x + s * .14, y + .295, z + .40), (0, 1, .2))
        drehteil([(0, -.02), (.10, -.02), (.12, .04), (.10, .14), (.07, .2)], "trunk", 12, (x + s * .21, y + .60, z - .52), (0, -.1, 1))
    kopf = ei((x, y + .04, z + .76), (.185, .19, .20)).u(ei((x, y + .225, z + .745), (.050, .055, .045)), .02).u(ei((x, y + .15, z + .70), (.13, .10, .08)), .04)
    plastik(kopf, "haut", .013, 460, ab=.03)
    bart = ei((x, y + .13, z + .63), (.165, .125, .155)).cut(ei((x, y + .16, z + .79), (.14, .14, .085)), .02).disp(lambda P: F(.016) * np.cos(P[:, 0] * 95 + 2 * np.sin(P[:, 2] * 20)) + F(.012) * rausch(P, 14, 2), .02)
    plastik(bart, "post", .012, 620, ab=.02, ton=.5)
    for s in (-1, 1):
        eikorp((x + s * .072, y + .215, z + .805), (.018, .012, .022), "black", 8, 6), strang([(x + s * .03, y + .235, z + .85), (x + s * .08, y + .235, z + .865), (x + s * .13, y + .205, z + .845)], [.012, .018, .010], "post", 6, sm=2), eikorp((x + s * .185, y + .02, z + .76), (.03, .045, .055), "haut", 8, 6)
    def hut(P):
        q = P - np.array((x, y + .02, z + .90), F)
        a, r = np.arctan2(q[:, 1], q[:, 0]), np.hypot(q[:, 0], q[:, 1])
        R = .43 + .022 * np.cos(a * 9) * np.cos(a * 4 + 1) + .02 * np.cos(a * 23)
        h = q[:, 2] - (.06 * np.cos(a * 2) * np.clip(r * 2 - .4, 0, 1) - .05 * np.clip(r - .22, 0, 1) * 2)
        kr = np.interp(r, [0, .10, .18, .225, .24], [.20, .215, .185, .06, .0])
        return (np.maximum(np.maximum(h - np.where(r < .24, kr, 0) - .016, -.016 - h) * .72, r - R)).astype(F)
    plastik(S(hut, (x - .5, y - .5, z + .72), (x + .5, y + .52, z + 1.16)), "straw", .013, 1100, ab=.03, ton=.5, lip=1.4), strang([(x + .222 * math.cos(a), y + .02 + .222 * math.sin(a), z + .955) for a in np.linspace(0, 6.283, 17)[:-1]], 1, "hatrot", flach=(.05, .010), up=lambda p: (p[0] - x, p[1] - y - .02, .2), closed=True, ton=.5)


def traktor():
    A = Asset("tractor")
    L = "bank2"
    h = quader((0, .78, 1.18), (.62, 1.52, .52), .11).disp(lambda P: F(.018) * np.exp(-(P[:, 0] / .04) ** 2) * (P[:, 2] > 1.3), .02).cut(quader((0, 1.54, 1.16), (.44, .12, .36), .04), .015)
    for k in range(4):
        h = h.cut(quader((.31, .55 + k * .14, 1.16), (.06, .05, .22), .015).mir(), .01)
    plastik(h, L, .014, 1600, ab=.03, ton=rost(1.0, 1.15, [((.3, .3, 1.3), .3, .3)], kraft=.2)), klotz((0, 1.50, 1.16), (.42, .02, .34), "dunkel")
    for k in range(7):
        strang([(-.17 + k * .057, 1.525, 1.00), (-.17 + k * .057, 1.53, 1.32)], .010, "chrome", 5)
    plastik(quader((0, .62, .80), (.40, 1.50, .38), .05).u(quader((0, -.45, .82), (.46, .70, .52), .08), .05).u(ei((0, -.80, .85), (.30, .30, .30)), .06), "iron", .022, 900, ab=.03, ton=.4)
    for k in range(4):   # Krümmer
        strang([(.20, .30 + k * .22, .90), (.33, .30 + k * .22, .92), (.36, .34 + k * .20, .99)], .032, "steel", 7, sm=2, ton=.2)
    strang([(.36, .30, .99), (.36, .96, .99), (.35, 1.02, 1.08), (.35, 1.02, 1.9), (.35, 1.0, 2.12)], [.045, .045, .042, .040, .042], "iron", 9, sm=3, ton=.6), drehteil([(.045, 0), (.062, .02), (.062, .34), (.045, .36)], "steel", 12, (.35, 1.02, 1.45), ton=.3), drehteil([(.055, 0), (.055, .012), (0, .016)], "iron", 10, (.35, .97, 2.17), (0, -.5, 1))
    drehteil([(0, 0), (.055, 0), (.06, .05), (.035, .07), (0, .075)], "chrome", 12, (0, 1.35, 1.44)), drehteil([(.05, 0), (.05, .16), (.075, .17), (.075, .26), (.04, .29), (0, .29)], "dark", 12, (-.20, .55, 1.42))
    strang([(-.62, 1.0, .42), (-.3, 1.0, .56), (.3, 1.0, .56), (.62, 1.0, .42)], .05, "iron", 8, sm=2), klotz((0, 1.0, .64), (.16, .16, .22), "iron"), strang([(-.55, .86, .46), (.55, .86, .46)], .022, "steel", 6), strang([(-.70, -.8, .85), (.70, -.8, .85)], .085, "iron", 10)
    for s in (-1, 1):   # Kotflügel, Lampen, Trittblech
        kf = S(lambda P, s=s: (np.maximum(np.maximum(np.abs(np.hypot(P[:, 1] + .8, P[:, 2] - .85) - .955) - .016, np.abs(P[:, 0] - s * .74) - .25), .25 - (P[:, 2] - .85) - .55 * np.clip(P[:, 1] + .8, 0, 1))).astype(F), (s * .74 - .26, -1.8, .7), (s * .74 + .26, .2, 1.84))
        plastik(kf.u(S(lambda P, s=s: (np.maximum(np.maximum(np.hypot(P[:, 1] + .8, P[:, 2] - .85) - .96, np.abs(P[:, 0] - s * .485) - .015), .25 - (P[:, 2] - .85) - .55 * np.clip(P[:, 1] + .8, 0, 1))).astype(F), (s * .485 - .02, -1.8, .7), (s * .485 + .02, .2, 1.84)), .02), L, .015, 900, ab=.006, ton=rost(.95, 1.3, kraft=.22))
        scheinwerfer((s * .40, 1.30, 1.40), .10, (0, 1, 0), L), strang([(s * .30, 1.26, 1.30), (s * .38, 1.26, 1.36)], .018, "steel", 6), klotz((s * .42, -.05, .72), (.36, .62, .03), "steel"), drehteil([(.05, 0), (.045, .025), (0, .03)], "rlamp", 10, (s * .80, -1.72, 1.20), (0, -1, 0))
    # Schalensitz auf Feder, Lenksäule, Anhängebock, Milchkanne
    drehteil([(0, .0), (.14, .012), (.24, .05), (.29, .12), (.275, .125), (.22, .07), (.12, .035), (0, .03)], "steel", 18, (0, -.62, 1.38), (0, -.12, 1), ton=.4), strang([(0, -.90, 1.02), (0, -1.04, 1.2), (0, -.70, 1.36)], 1, "iron", flach=(.09, .016), up=(0, -1, .2), sm=3)
    strang([(0, .20, 1.30), (0, -.04, 1.62)], .024, "iron", 7), strang([(.19 * math.cos(a), -.05 + .19 * math.sin(a) * .80, 1.63 + .19 * math.sin(a) * .6) for a in np.linspace(0, 6.283, 21)[:-1]], .018, "dark", 7, closed=True)
    for a in (.5, 2.6, 4.71):
        strang([(0, -.05, 1.63), (.18 * math.cos(a), -.05 + .18 * math.sin(a) * .8, 1.63 + .18 * math.sin(a) * .6)], .011, "steel", 5)
    strang([(0, -1.05, .70), (0, -1.35, .62), (0, -1.55, .62)], .045, "iron", 8), strang(bogen(0, -1.60, .62, .05, 0, 360, 13)[:-1], .018, "hatrot", 7, closed=True)
    drehteil([(0, 0), (.13, 0), (.14, .02), (.14, .28), (.08, .38), (.085, .44), (.10, .45), (.10, .48), (0, .50)], "steel", 16, (.44, -.28, .74), ton=.6)
    schild((0, -1.19, 1.02), "MUH 3", .34, .12), strang([(-.17, -1.16, 1.02), (.17, -1.16, 1.02)], .012, "iron", 5), strang([(-.12, -1.17, .96), (-.12, -.95, .90)], .015, "iron", 5)
    bauer((0, -.60, 1.44))
    A.part("body")
    return ao(A, .6)


def bus():
    A = Asset("bus")
    w = 1.18
    k = quader((0, 0, 1.86), (w * 2, 6.2, 2.52), .30).disp(lambda P: F(.03) * np.clip(1 - ((P[:, 2] - 1.35) / .8) ** 2, 0, 1) * (np.abs(P[:, 0]) > .9), .03)
    fs = [[(y - .50, 1.74), (y + .50, 1.74), (y + .50, 2.52), (y - .50, 2.52)] for y in (-2.28, -1.16, -.04, 1.08)]
    fen = alle([platte(q, 0, -3, 3, .09) for q in fs] + [platte([(1.74, 1.74), (2.56, 1.74), (2.56, 2.52), (1.74, 2.52)], 0, -3, 0, .09), platte([(1.74, 1.05), (2.56, 1.05), (2.56, 2.60), (1.74, 2.60)], 0, 0, 3, .06)] + [platte([(s * .07, 1.62), (s * .98, 1.62), (s * .94, 2.50), (s * .07, 2.55)], 1, 1, 5, .07) for s in (-1, 1)] + [platte([(-.80, 1.74), (.80, 1.74), (.76, 2.40), (-.76, 2.40)], 1, -5, -1, .10)])
    rl = alle([zyl((w, y, .52), .62, .74, 0, .02) for y in (-1.95, 1.95)]).mir()
    lack = k.cut(fen, .016).cut(rl, .02)
    plastik(lack.i(eben((0, 0, 1.44), (0, 0, -1))), "mint", .028, 3600, ab=.05, ton=rost(1.4, 1.5, kraft=0)), plastik(lack.i(eben((0, 0, 1.43), (0, 0, 1))), "bank2", .028, 2200, ab=.05, ton=rost(.6, .85, kraft=.22))
    plastik(k.off(-.05).i(fen.off(.03)), "glass", .04, 900), klotz((0, 0, .62), (1.9, 5.6, .24), "dunkel", fase=.04)
    plastik(quader((0, -.05, 3.09), (1.92, 5.5, .20), .09), "post", .03, 600, ab=.05, ton=.5)
    for y in (1.4, -1.0):
        plastik(quader((0, y, 3.21), (.66, .84, .10), .04), "steel", .024, 160)
    for y in (-1.95, 1.95):
        strang([(-1.0, y, .52), (1.0, y, .52)], .07, "iron", 8), klotz((0, y, .80), (1.66, 1.20, .56), "dunkel")
    for s in (-1, 1):
        for z in (1.435, 1.60):
            P = [auf(k, (s * 2, y, z), (-s, 0, 0), .004) for y in (2.7, 1, -1, -2.7)]
            strang(P, 1, "chrome", flach=(.034, .018), up=(s, 0, 0))
        for y in (-2.28, -1.16, -.04, 1.08):   # Schiebefenster-Holm
            p = auf(k, (s * 2, y, 2.14), (-s, 0, 0), -.035)
            strang([p + (0, 0, -.38), p + (0, 0, .38)], .014, "chrome", 5)
        scheinwerfer(auf(k, (s * .82, 4, .98), (0, -1, 0), .006), .17, (0, 1, 0), lid=("bank2", 0)), drehteil([(.055, 0), (.055, .02), (0, .035)], "hatrot", 12, auf(k, (s * .50, 4, .98), (0, -1, 0), 0), (0, 1, 0), ton=.5)
        q = auf(k, (s * .86, -4, 1.10), (0, 1, 0), 0)
        for j in range(3):
            drehteil([(.075, 0), (.082, .010), (.070, .028)], "chrome", 14, q + (0, 0, (j - 1) * .19), (0, -1, 0)), drehteil([(.070, .02), (.04, .042), (0, .048)], "rlamp" if j else "hatrot", 12, q + (0, 0, (j - 1) * .19), (0, -1, 0))
        strang([(s * 1.02, 2.98, 2.45), (s * 1.24, 3.22, 2.50), (s * 1.30, 3.24, 2.34)], .018, "dark", 6, sm=2), plastik(quader((s * 1.30, 3.24, 2.12), (.17, .07, .34), .03), "dark", .016, 160), klotz((s * 1.30, 3.200, 2.12), (.13, .008, .29), "glass", fase=.002)
        strang([(s * .30, 3.115, 1.56), (s * .42, 3.135, 1.70), (s * .60, 3.10, 2.20)], .010, "dark", 5)
    # Liniennummer, Tür, Werbung für ein ganz normales Unternehmen
    plastik(quader((0, 3.02, 2.80), (1.50, .22, .30), .05), "ink", .02, 260), text("4 NIRGENDWO", (0, 3.135, 2.80), .165, "paper", .010, back=True), text("4", (0, -3.125, 2.66), .24, "paper", .010)
    for y in (1.74, 2.15, 2.56):
        strang([(1.205, y, .72), (1.205, y, 2.62)], .014, "dark", 5)
    klotz((1.19, 2.15, .72), (.05, .84, .06), "steel"), strang([(1.215, 2.06, 1.4), (1.235, 2.06, 1.7), (1.215, 2.06, 2.0)], .013, "chrome", 5, sm=2), strang([(1.215, 2.24, 1.4), (1.235, 2.24, 1.7), (1.215, 2.24, 2.0)], .013, "chrome", 5, sm=2)
    for s in (-1, 1):
        klotz((s * 1.215, -.30, 1.10), (.014, 1.96, .44), "cream", fase=.004, ton=.5), text("BIBER & SÖHNE", (s * 1.224, -.30, 1.19), .150, "hatrot", .006, side=s), text("WIR NEHMEN ALLES MIT", (s * 1.224, -.30, 1.00), .078, "ink", .006, side=s)
    stange(3.10, 1.10, .62, .075, bug=.09, hoerner=(.45,)), stange(-3.10, 1.10, .62, .075, d=-1, bug=.09, hoerner=()), schild((0, 3.215, .84), "BUS 04", .40, .13, False), schild((0, -3.125, .84), "BUS 04", .40, .13)
    klotz((0, 3.10, 1.20), (.84, .03, .26), "chrome", fase=.02)
    for j in range(5):
        klotz((0, 3.118, 1.11 + j * .045), (.78, .02, .020), "dark", fase=.004)
    for j in range(7):
        klotz((0, -3.115, 1.05 + j * .06), (.90, .02, .030), "dunkel", (.3, 0, 0), .004)
    A.part("body")
    return ao(A, .8)


# Der Transporter: ein Brotlaib auf Rädern --------------------------------------------------------------
def van():
    A, C = Asset("van"), "cream"
    rad_ = alle([zyl((1.20, y, .48), .595, .70, 0, .02) for y in (-1.55, 1.55)]).mir()
    for q in (-1, 1):
        klotz((q * .46, 0, .62), (.11, 4.9, .14), "iron", fase=.02, ton=.3)
        for y in (-1.55, 1.55):
            for k in range(3):
                l = .52 - k * .13
                strang([(q * .74, y - l, .54 + .05 - k * .022), (q * .74, y, .53 - k * .022), (q * .74, y + l, .54 + .05 - k * .022)], 1, "steel", flach=(.08, .018), up=(0, 0, 1), sm=3, ton=.2 + .1 * k)
    for y in (-1.55, 1.55):
        strang([(-.98, y, .48), (.98, y, .48)], .055, "iron", 9)
    plastik(ei((0, -1.55, .48), (.19, .18, .18)), "iron", .02, 180), plastik(quader((-.72, .1, .46), (.24, .84, .18), .08), "steel", .02, 220, ton=.35), strang([(-.72, -.3, .46), (-.62, -1.2, .52), (-.64, -2.2, .50), (-.68, -2.62, .44), (-.69, -2.78, .435)], .042, "steel", 9, sm=4, ton=.3), drehteil([(.044, -.05), (.060, -.045), (.064, .03), (.052, .035)], "chrome", 12, (-.69, -2.76, .435), (0, -1, 0), zu=True)
    # Boden: Backbleche statt Bretter wären zu ehrlich, also Bretter mit Mehlresten
    klotz((0, -1.05, .785), (2.08, 2.80, .05), "iron", ton=.2)
    x = -1.03
    for k, b in enumerate((.24, .21, .25, .20, .23, .24, .20, .24, .24)):
        brett((x + b / 2, -2.44, .845), (x + b / 2, .33, .845), b - .010, .052, "plank2" if k % 3 else "plank", fase=.008, n=3, dreh=.01 * math.sin(k * 5), biss=[(.02, 1, .05)] if k == 2 else None, ton=(k * .41) % 1)
        for y in (-2.3, -1.0, .2):
            schraube((x + b / 2, y, .872), (0, 0, 1), .014, "rund")
        x += b
    for s in (-1, 1):
        plastik(spiegeln(platte([(-2.20, .82), (-2.16, .98), (-1.95, 1.11), (-1.55, 1.15), (-1.15, 1.11), (-.94, .98), (-.90, .82)], 0, .84, 1.08, .035).cut(rad_, .01), s), C, .015, 380, ab=.03, ton=.58)
    # Seitenwände: links hoch mit Schrift, rechts niedrig mit Klappe
    sicke = lambda z0: (lambda P: -F(.012) * np.exp(-((P[:, 2] - z0) / .022) ** 2))
    wl = quader((-1.10, -1.04, 1.27), (.11, 2.86, .98), .035).cut(rad_, .012).disp(sicke(1.56), .01).disp(beule((-1.17, -2.05, 1.32), .20, .035), 0)
    plastik(wl, C, .014, 1900, ab=.03, ton=rost(.78, 1.0, [((-1.16, -2.05, 1.32), .3, .28)], kraft=.28))
    wr = quader((1.10, -1.04, 1.07), (.11, 2.86, .58), .035).cut(rad_, .012)
    plastik(wr, C, .014, 1200, ab=.03, ton=rost(.78, 1.0, kraft=.28))
    text("NUR BROT", (-1.158, -1.06, 1.345), .36, "bank2", .008, side=-1), text("FRISCH VOM DAMM", (-1.158, -1.40, 1.655), .092, "ink", .006, side=-1)
    blech([(-2.42, 1.33), (.30, 1.33), (.30, 1.265), (-2.42, 1.265)], 0, 1.152, 1.166, "bank2", .004, ton=.5), strang([(-1.10, -2.46, 1.77), (-1.10, .36, 1.77)], .040, "chrome", 8)
    for s in (-1, 1):   # Radläufe rot abgesetzt
        for y in (-1.55, 1.55):
            pf = platte([(y + .78 * math.cos(a), .50 + .74 * math.sin(a)) for a in np.linspace(-.08, math.pi + .08, 19)], 0, .96, 1.255, .075).cut(rad_, .014)
            plastik(spiegeln(pf, s), "bank2", .014, 760, ab=.03, ton=rost(.45, .75, kraft=.24))
        for y, h in ((-2.44, 0), (.37, 0)):   # tragende Säulen laufen weich ins Dach
            plastik(rohr([(s * 1.09, y, 1.05), (s * 1.09, y, 2.35), (s * 1.06, y + (.05 if y < 0 else 0), 2.72), (s * .98, y + (.12 if y < 0 else 0), 2.95)], [.075, .070, .085, .12], .03), C, .015, 420, ab=.03, ton=.5)
        plastik(rohr([(s * 1.05, 2.30, 1.55), (s * 1.02, 2.10, 2.2), (s * .97, 1.92, 2.75), (s * .92, 1.80, 2.95)], [.070, .062, .070, .10], .03), C, .014, 380, ab=.03, ton=.5)
        strang([(s * 1.10, .37, 1.92), (s * 1.27, .37, 1.95), (s * 1.31, .37, 2.05), (s * 1.31, .37, 2.50), (s * 1.27, .37, 2.60), (s * 1.10, .37, 2.63)], .034, "steel", 9, sm=3, ton=.6), strang([(s * 1.312, .37, 2.12), (s * 1.312, .37, 2.42)], .048, "hatrot", 10, ton=.5)
        plastik(quader((s * 1.20, -.0, .60), (.34, 1.56, .07), .028).cut(rad_, .01), "steel", .016, 260, ab=.03, ton=.4)
        for k in range(6):
            klotz((s * 1.23, -.42 + k * .17, .642), (.24, .05, .014), "tire", fase=.004)
    # Dach: Kruste mit drei Schnitten, wie vom Bäcker
    def laib(P):
        x, y, z = P[:, 0], P[:, 1] + .32, P[:, 2] - 2.90
        kn = .070 * np.abs(np.cos(y * math.pi / 1.18)) ** .6
        wx, wy = 1.27 + kn * .6, 2.44
        r = (np.abs(x / wx) ** 2.7 + np.abs(y / wy) ** 3.2) ** (1 / 3)
        o = .46 * np.sqrt(np.clip(1 - r ** 2.6, 0, 1)) + kn * np.clip(1.1 - r, 0, 1)
        d = np.maximum((z - o) * .62, (r - 1) * .9)
        s = np.full(len(P), 1.0, F)
        for k in (-1.35, -.35, .65, 1.6):   # schräge Schnitte, die Ränder rollen auf
            q = (y - k - .55 * x) * .876
            m = np.clip(1 - np.abs(x) / .82, 0, 1) ** .5
            d = d + (.075 * np.exp(-(q / .070) ** 2) - .030 * np.exp(-((np.abs(q) - .125) / .05) ** 2)) * m * (z > .15)
        return np.maximum(d, -z - .02).astype(F)
    def mehl(P, N):
        x, y = P[:, 0], P[:, 1] + .32
        t = np.zeros(len(P), F)
        for k in (-1.35, -.35, .65, 1.6):
            q = (y - k - .55 * x) * .876
            t = np.maximum(t, np.exp(-(q / .085) ** 4) * np.clip((1 - np.abs(x) / .82) * 4, 0, 1))
        return np.clip(.5 + .28 * t - .10 * np.clip(rausch(P, 3), 0, 1), 0, 1)
    dach = S(laib, (-1.36, -2.82, 2.86), (1.36, 2.18, 3.46))
    plastik(dach, "kruste", .022, 3800, ab=.05, ton=.5, lip=1.6)
    sch = []
    for k in (-1.35, -.35, .65, 1.6):   # helle Krume in den Schnitten
        P = [auf(dach, (x, k - .32 + .55 * x, 4), (0, 0, -1), .002) for x in (-.68, -.4, 0, .4, .68)]
        strang(P, [.3, .85, 1, .85, .3], "sack", flach=(.165, .034), up=(0, 0, 1), sm=3, ton=.75)
    rn = [(1.255 * math.copysign(abs(math.cos(a)) ** .72, math.cos(a)), -.32 + 2.42 * math.copysign(abs(math.sin(a)) ** .62, math.sin(a)), 2.885) for a in np.linspace(0, 6.283, 49)[:-1]]
    strang(rn, .048, C, 8, closed=True, ton=.5), klotz((0, -.30, 2.87), (2.1, 4.3, .03), "sack", fase=.008)
    # Heck
    hk = quader((0, -2.51, 1.19), (2.12, .12, .80), .04).cut(quader((0, -2.575, 1.19), (1.52, .05, .52), .03), .016).disp(beule((-.5, -2.57, .92), .16, .02), 0)
    plastik(hk, C, .013, 1400, ab=.03, ton=rost(.78, .98, kraft=.30)), text("B&B BROT", (0, -2.553, 1.255), .215, "bank2", .010), text("STEINHART", (0, -2.553, 1.055), .115, "ink", .010), strang([(-1.05, -2.51, 1.605), (0, -2.515, 1.61), (1.05, -2.51, 1.605)], .040, "chrome", 8)
    for s in (-1, 1):
        klotz((s * .60, -2.585, .82), (.10, .05, .11), "iron"), schraube((s * .60, -2.612, .85), (0, -1, 0), .013), drehteil([(.105, 0), (.118, .012), (.112, .036), (.095, .040)], "chrome", 18, (s * 1.0, -2.555, 1.46), (0, -1, 0), crease=50)
        klotz((s * 1.12, -2.50, .40), (.32, .02, .32), "tire", (.1, 0, 0), .006), zahnmarke((s * 1.12, -2.520, .40), (0, -1, .1), .080)
    brett((-1.02, -2.70, .60), (1.04, -2.70, .64), .19, .12, "plank2", up=(0, -1, 0), fase=.02, n=5, schief=(.04, .02), bogen=.012, ton=.6, biss=[(.10, -1, .07), (.90, 1, .08)])
    for q in (-.55, .55):
        klotz((q, -2.60, .62), (.10, .18, .12), "iron"), strang([(q, -2.70 + .085 * math.copysign(abs(math.cos(a)) ** .4, math.cos(a)), .62 + .112 * math.copysign(abs(math.sin(a)) ** .4, math.sin(a))) for a in np.linspace(.2, 6.483, 15)[:-1]], 1, "belt", flach=(.09, .012), up=lambda p: (0, p[1] + 2.70, p[2] - .62), closed=True), klotz((q, -2.805, .63), (.11, .02, .085), "chrome", fase=.008), klotz((q, -2.816, .63), (.05, .012, .035), "red", fase=.004)
    schild((0, -2.775, .62), "BROT 1", .42, .125, rot=.03)
    # Trennwand mit Durchreiche
    plastik(quader((0, .37, 1.42), (2.06, .09, 1.24), .03).cut(quader((0, .37, 1.80), (1.20, .3, .34), .05), .015), C, .018, 520, ab=.03, ton=.55), klotz((0, .33, 1.615), (1.26, .16, .035), "holzhell")
    # Fahrerhaus: offene Wanne mit rundem Bug
    um = platte([(2.60, .52), (2.70, .80), (2.68, 1.10), (2.55, 1.42), (2.34, 1.62), (2.10, 1.68), (.36, 1.68), (.36, .52)], 0, -1.10, 1.10, .16).i(platte([(1.10, 2.10), (1.02, 2.48), (.70, 2.74), (-.70, 2.74), (-1.02, 2.48), (-1.10, 2.10), (-1.10, .2), (1.10, .2)], 2, -1, 4, 0), .16)
    tub = um.cut(quader((0, 1.27, 1.62), (1.90, 1.68, 1.40), .10), .02).cut(platte([(.50, .80), (.94, .80), (1.02, 1.12), (1.02, 2.2), (.50, 2.2)], 0, -2, 2, .05), .02).cut(rad_, .012)
    plastik(tub, C, .014, 2800, ab=.03, ton=rost(.55, .85, [((.6, 2.7, .7), .3, .25)], kraft=.28)), klotz((0, 1.25, .80), (1.88, 1.70, .05), "tire")
    for s in (-1, 1):
        for y in (.50, 1.02):
            strang([(s * 1.105, y, .86), (s * 1.105, y, 1.66)], .016, "chrome", 6)
        scheinwerfer(auf(um, (s * .74, 3.4, 1.22), (0, -1, 0), .02), .195, (s * .05, 1, .06), C, lid=("bank2", -.12 * s)), drehteil([(.052, 0), (.058, .01), (.048, .03), (0, .045)], "hatrot", 12, auf(um, (s * .84, 3.4, .84), (0, -1, 0), 0), (0, 1, 0), ton=.5)
        strang([(s * 1.05, 2.16, 1.72), (s * 1.24, 2.26, 1.80), (s * 1.30, 2.24, 1.92)], .014, "chrome", 6, sm=2), drehteil([(0, -.04), (.08, -.032), (.112, -.005), (.104, .008)], "chrome", 16, (s * 1.32, 2.23, 2.02), (s * .1, -1, 0), crease=60), drehteil([(.105, .004), (0, .006)], "glass", 14, (s * 1.32, 2.23, 2.02), (s * .1, -1, 0))
    gr = quader((0, 2.665, .86), (.92, .13, .34), .06).cut(quader((0, 2.72, .86), (.78, .12, .21), .035), .014)
    plastik(gr, "chrome", .013, 520, ab=.03, ton=.6), klotz((0, 2.655, .86), (.80, .05, .24), "dunkel")
    for x in (-.31, -.22, .22, .31):
        strang([(x, 2.695, .76), (x, 2.70, .96)], .016, "steel", 6)
    for s in (-1, 1):
        plastik(quader((s * .078, 2.725, .79), (.134, .08, .38), .028), "tooth", .013, 260, ab=.03)
    zahnmarke(auf(um, (0, 3.4, 1.36), (0, -1, 0), .012), (0, 1, .35), .135)
    vs = zug(lambda x: (2.80 + .06 * math.cos(x * 1.4), .60, .060, .105, 3.0), 0, (-1.12, 1.12)).disp(beule((.6, 2.88, .62), .14, .04), .01)
    plastik(vs, "chrome", .015, 620, ab=.03, ton=.6)
    for q in (-.42, .42):
        klotz((q, 2.72, .60), (.09, .22, .10), "iron"), schraube((q, 2.915, .60), (0, 1, 0), .024)
    # Windschutzscheibe: Rahmen mit Mittelsteg, Armaturen, Bank
    strang([(-1.02, 2.33, 1.68), (0, 2.42, 1.70), (1.02, 2.33, 1.68)], .045, "dark", 8, sm=3), strang([(0, 2.40, 1.70), (0, 2.18, 2.30), (0, 1.98, 2.86)], .030, C, 8, ton=.5), strang([(-.94, 1.90, 2.82), (0, 1.99, 2.86), (.94, 1.90, 2.82)], .050, C, 8, sm=2, ton=.5)
    for s in (-1, 1):
        strang([(s * .62, 2.41, 1.74), (s * .40, 2.32, 1.98)], .010, "dark", 5), strang([(s * .60, 2.36, 1.86), (s * .22, 2.28, 2.10)], 1, "dark", flach=(.03, .008), up=(0, 1, .3))
    ar = quader((0, 2.10, 1.42), (1.90, .34, .30), .09)
    plastik(ar, "bank2", .018, 460, ab=.03, ton=.5)
    for x, r in ((-.62, .055), (-.45, .075), (-.28, .055)):
        drehteil([(r, 0), (r * 1.15, .006), (r * 1.08, .020), (r * .94, .016)], "chrome", 14, (x, 1.935, 1.44), (0, -1, 0)), drehteil([(r * .95, .006), (0, .006)], "paper", 12, (x, 1.935, 1.44), (0, -1, 0)), strang([(x, 1.925, 1.44), (x - r * .4, 1.925, 1.44 + r * .6)], .005, "hatrot", 4)
    for x in (.2, .36, .52):   # drei Brötchen auf dem Armaturenbrett
        plastik(ei((x, 2.08, 1.605), (.075, .060, .050)).disp(lambda P, x=x: -F(.014) * np.exp(-((P[:, 0] - x) / .014) ** 2) * (P[:, 2] > 1.61)), "kruste", .010, 160, ton=.5)
    klotz((0, 1.24, .96), (1.50, .50, .34), "iron", fase=.03, ton=.2), sitzbank(-.80, .80, 1.26, 1.33)
    for s in (-1, 1):
        strang([(s * .45, .46, 2.10), (s * .45, .70, 1.95), (s * .45, .98, 1.80), (s * .46, 1.12, 1.62), (s * .47, 1.20, 1.40)], 1, "belt", flach=(.085, .010), up=(0, .8, .5), sm=3), klotz((s * .475, 1.24, 1.38), (.15, .11, .045), "chrome", (.3, 0, 0), .012), klotz((s * .475, 1.24, 1.405), (.07, .05, .02), "red", (.3, 0, 0), .006)
    strang([(-.45, 1.94, 1.70), (-.45, 2.06, 1.50)], .030, "dark", 8)
    # Dachzeichen: Brezel mit viel zu kleiner Hupe
    z0 = 3.36
    br = [(-.10, .06), (-.26, .0), (-.34, .16), (-.28, .36), (-.10, .40), (.02, .26), (.14, .10), (.24, .02), (.20, .10), (.02, .30), (-.02, .30)]
    P = [(0, .10), (.12, .30), (.30, .40), (.43, .26), (.38, .06), (.16, -.04), (0, -.05), (-.16, -.04), (-.38, .06), (-.43, .26), (-.30, .40), (-.12, .30), (0, .10), (.0, .10)]
    P = [(-.27, -.02), (-.13, .13), (.04, .27), (.22, .40), (.38, .34), (.44, .17), (.34, .0), (.14, -.09), (0, -.10), (-.14, -.09), (-.34, .0), (-.44, .17), (-.38, .34), (-.22, .40), (-.04, .27), (.13, .13), (.27, -.02)]
    strang([(x * 1.05, 1.62 + (.035 if 0 < k < 4 else -.035 if 12 < k < 16 else 0), z0 + .16 + z * 1.05) for k, (x, z) in enumerate(P)], [.040, .048, .055, .062, .068, .072, .076, .085, .090, .085, .076, .072, .068, .062, .055, .048, .040], "kruste", 10, sm=4, ton=.5)
    for x, z in ((-.30, .02), (-.12, -.08), (.10, -.09), (.30, -.02), (.42, .16), (-.42, .20)):
        for d in (-.076, .076):
            klotz((x * 1.05, 1.62 + d, z0 + .18 + z * 1.05), (.022, .018, .022), "white", (x, z, 1))
    for x in (-.14, .14):
        strang([(x, 1.62, z0 - .10), (x, 1.62, z0 + .05)], .018, "steel", 6)
    drehteil([(0, 0), (.022, 0), (.024, .10), (.034, .14), (.062, .18), (.056, .18)], "chrome", 12, (.52, 1.60, 3.26), (0, 1, .05)), strang([(.52, 1.66, 3.14), (.52, 1.66, 3.25)], .010, "steel", 5)
    A.part("body")
    for q, n in ((-1, "lampeL"), (1, "lampeR")):
        c = b_(q * 1.0, -2.58, 1.46)
        drehteil([(.096, 0), (.090, .030), (.060, .052), (.034, .048), (0, .060)], "rlamp", 16, c + (0, .012, 0), (0, -1, 0), crease=70)
        A.part(n, c, "body")
    c = b_(-.45, 1.92, 1.72)
    strang([c + (.205 * math.cos(a), 0, .205 * math.sin(a)) for a in np.linspace(0, 6.283, 25)[:-1]], .020, "dark", 8, closed=True)
    for a in (0, math.pi, 4.71):
        strang([c, c + (.195 * math.cos(a), 0, .195 * math.sin(a))], .014, "chrome", 6)
    drehteil([(0, -.02), (.050, -.018), (.056, 0), (.044, .024), (0, .030)], "red", 14, c, (0, -1, 0), ton=.5)
    A.part("lenkrad", c, "body")
    kl = quader((1.10, -1.05, 1.555), (.10, 2.74, .39), .03).disp(lambda P: -F(.010) * np.exp(-((P[:, 2] - 1.66) / .02) ** 2), .01)
    plastik(kl, C, .014, 760, ab=.03, ton=rost(1.36, 1.5, kraft=.2)), blech([(-2.36, 1.50), (.26, 1.50), (.26, 1.415), (-2.36, 1.415)], 0, 1.148, 1.162, "bank2", .004, ton=.5), strang([(1.10, -2.42, 1.765), (1.10, .32, 1.765)], .036, "chrome", 8)
    for y in (-2.05, -.05):
        klotz((1.165, y, 1.44), (.03, .10, .16), "steel"), strang([(1.17, y - .06, 1.355), (1.17, y + .06, 1.355)], .022, "steel", 7), schraube((1.182, y, 1.47), (1, 0, 0), .014)
    klotz((1.165, -1.05, 1.66), (.03, .16, .06), "chrome")
    A.part("klappe", (1.21, -1.05, 1.35), "body")
    plastik(quader((0, 2.03, 2.42), (.44, .05, .155), .024), "dark", .012, 200), klotz((0, 2.002, 2.42), (.385, .008, .115), "glass", fase=.003), strang([(0, 2.05, 2.48), (0, 2.12, 2.52)], .012, "chrome", 5)
    A.part("spiegel", (0, 2.02, 2.48), "body")
    geldgurt(A, .62, -1.95, "gurt1", .87), geldgurt(A, .62, -.55, "gurt2", .87)
    return ao(A, .8)


def rad(name, r, b, felge="cream", art="strasse", kappe="chrome", stollen=18, loch=8):
    A = Asset(name)
    reifen((0, 0, 0), r, b, 1, "tire", felge, loch, stollen, art, kappe)
    return ao(A.part(), ground=False)


BAU = [(pickup,), (van,), (streife,), (kombi,), (kugel_,), (kreuzer,), (kasten_,), (taxi,), (traktor,), (bus,), (rad, "rad", .52, .42), (rad, "rad_van", .48, .36, "steel", "strasse", "bank2"), (rad, "rad_klein", .42, .28, "steel", "strasse", "chrome", 0, 6), (rad, "rad_trak", .85, .42, "cream", "grob", "bank2", 12, 8)]
DETAIL, OHNE_FERN = {}, ()
