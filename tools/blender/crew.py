"""Ausrüstung der Biber und die Biberdollar. Die Biber selbst stehen in biber.py."""
from biber import *


def muenze(name, kerben, d, R=.17, fein=False, grob=False, mittel=False):
    """Eine Münze liegt in der Ebene, d ist die halbe Dicke. kerben: Rillen im Rand, jede ist echte Geometrie."""
    A = Asset(name)
    # Rand: je Rille zwei Punkte aussen und zwei innen, damit die Rillen auch aus dem Fahrerblick lesbar bleiben
    if grob:
        W = [(6.2832 * i / kerben, 1.0) for i in range(kerben)]
    elif mittel:   # Zickzack statt Zahnflanken, gleiche Rillenzahl
        W = [(6.2832 * (i + o) / kerben, f) for i in range(kerben) for o, f in ((0, 1.0), (.5, .90))]
    else:
        W = [(6.2832 * (i + o) / kerben, f) for i in range(kerben) for o, f in ((-.29, 1.0), (.29, 1.0), (.41, .928), (.59, .928))]
    n = len(W)
    def reihe(r, z, tief=0.0):
        return [(r * (1 - (1 - f) * tief) * math.cos(a), r * (1 - (1 - f) * tief) * math.sin(a), z) for a, f in W]
    def band(ringe, m, deckel=False):
        vs, fs = [p for q in ringe for p in q], []
        for k in range(len(ringe) - 1):
            fs += [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for i in range(n)]
        if deckel:
            fs += [tuple(range(n)), tuple(range(len(ringe) * n - 1, (len(ringe) - 1) * n - 1, -1))]
        return raw(vs, fs, m)
    f = R * .74   # Innenfeld
    if grob:
        band([reihe(R * .80, d), reihe(R, d * .55), reihe(R, -d * .55), reihe(R * .80, -d)], "gold")
        for s in (1, -1):
            q = [(f * 1.06 * math.cos(a), f * 1.06 * math.sin(a), s * (d + .001)) for a, _ in W]
            raw(q, [tuple(range(n)) if s > 0 else tuple(range(n - 1, -1, -1))], "goldfill")
    elif mittel:
        # Aussen volle Rillenzahl, innen ein Achtzehneck: dazwischen ein Fächerring
        k2 = kerben; I = lambda r, z: [(r * math.cos(6.2832 * i / k2), r * math.sin(6.2832 * i / k2), z) for i in range(k2)]
        # Jede Flanke hat eigene Punkte, damit die Kante der Rille hart bleibt und nicht glattgebügelt wird
        r, vs, fs = [reihe(R * .90, d), reihe(R, d * .66, 1), reihe(R, -d * .66, 1), reihe(R * .90, -d)], [], []
        for i in range(n):
            o = len(vs); vs += [q[(i + e) % n] for q in r for e in (0, 1)]
            fs += [(o + 2 * k, o + 2 * k + 2, o + 2 * k + 3, o + 2 * k + 1) for k in range(3)]
        raw(vs, fs, "gold")
        for s in (1, -1):
            u = lambda q: q if s > 0 else q[::-1]
            vs, fs = I(f * 1.06, s * d * .97) + reihe(R * .90, s * d), []
            for i in range(k2):
                j, a0, a1, a2 = (i + 1) % k2, k2 + 2 * i, k2 + 2 * i + 1, k2 + (2 * i + 2) % n
                fs += [u((i, a0, a1)), u((i, a1, j)), u((j, a1, a2))]
            raw(vs, fs, "gold")
            raw(I(f * 1.06, s * d * .97) + I(f, s * d * .54), [u((k2 + i, i, (i + 1) % k2, k2 + (i + 1) % k2)) for i in range(k2)], "gold")
            raw(I(f * 1.02, s * d * .54), [u(tuple(range(k2)))], "goldfill")
    else:
        for s in (1, -1):
            r = [reihe(f, s * d * .52), reihe(f * 1.03, s * d * .60), reihe(f * 1.06, s * d * .96), reihe(R * .88, s * d), reihe(R * .955, s * d * .93, .55), reihe(R, s * d * .70, 1), reihe(R, 0, 1)]
            band(r if s > 0 else r[::-1], "gold")
            k = [reihe(f * 1.04, s * d * .52), [(0, 0, s * d * .56)] * 1]
            vs = k[0] + k[1]
            raw(vs, [(n, i, (i + 1) % n) if s > 0 else (n, (i + 1) % n, i) for i in range(n)], "goldfill")
    # Prägung: Schneidezähne unter einer Lippe
    for s in (1, -1):
        for q in (-1, 1):
            if fein:
                pass
            else:
                z0, z1 = (d * .9, d * 1.16) if grob else (d * .45, d * .92)
                x0, x1, y0, y1, u = q * .036 - .031, q * .036 + .031, -.076, .062, .010
                P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                I = [(x0 + u, y0 + u), (x1 - u, y0 + u), (x1 - u, y1 - u), (x0 + u, y1 - u)]
                fs = [(4, 5, 6, 7)] + ([] if grob else [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)])
                raw([(x, y, s * z0) for x, y in P] + [(x, y, s * z1) for x, y in I], fs if s > 0 else [g[::-1] for g in fs], "gold")
    A.part()
    return ao(A, .12, ground=False)


def biberdollar(name):
    """Schaumünze: ein Biber von vorn als Hochrelief, Perlkranz, gefräster Rand, vom Zählen blank geriebene Kanten"""
    A = Asset(name)
    R, d = .17, .052
    n = 30
    k = .0052
    scheibe = dreh([(0, -d), (R * .90, -d), (R, -d * .62), (R, d * .62), (R * .90, d), (0, d)], 2)
    feld = zyl((0, 0, d), R * .74, d * .62, 2, .006)
    feld2 = zyl((0, 0, -d), R * .74, d * .62, 2, .006)
    def rand(P):
        a, r = np.arctan2(P[:, 1], P[:, 0]), np.hypot(P[:, 0], P[:, 1])
        return (np.clip(np.cos(a * n) * 1.6, -1, 1) * .5 - .5) * F(.0125) * np.clip((r - R * .88) / (R * .08), 0, 1)
    m = scheibe.disp(rand).cut(feld, k).cut(feld2, k)
    z = d * .69
    kopf = ei((0, .018, z), (.078, .066, .016)).u(ei((.050, -.004, z), (.044, .036, .017)).mir(), .012).u(ei((.060, .072, z), (.022, .022, .014)).mir(), .008)
    kopf = kopf.cut(ei((.030, .040, z + .017), (.015, .018, .010)).mir(), .004).u(kugel((.030, .038, z + .009), .0065).mir())
    kopf = kopf.u(ei((.022, -.004, z + .010), (.028, .019, .012)).mir(), .006).u(ei((0, .016, z + .017), (.017, .011, .009)), .004)
    kopf = kopf.u(quader((.0135, -.046, z + .006), (.0245, .058, .020), .006).mir(), .0015)
    perl = S(lambda P: np.sqrt((np.hypot(P[:, 0], P[:, 1]) - R * .665) ** 2 + ((np.mod(np.arctan2(P[:, 1], P[:, 0]) / 6.283185 * 40 + .5, 1) - .5) * 6.283185 * R * .665 / 40) ** 2 + (P[:, 2] - z) ** 2).astype(F) - F(.0068), (-R, -R, z - .01), (R, R, z + .01))
    m = m.u(kopf, .004).u(perl, .002).u(kopf.rot(0, math.pi, 0), .004).u(perl.rot(0, math.pi, 0), .002)
    plastik(m, "gold", .0036, 5200, ton=.5, ab=.0065, glatt=.0022)
    # Vertiefung und Abrieb folgen der Prägung selbst: Grund bernstein, Relief nach oben heller, Rand und Stege blank
    d0 = CUR[-1]
    r, h = np.hypot(d0["V"][:, 0], d0["V"][:, 1]), np.abs(d0["V"][:, 2])
    relief = .20 + .50 * np.clip((h - d * .70) / (d * .30), 0, 1)
    kranz = .36 + .16 * np.clip((r - (R - .0125)) / .0125, 0, 1) + .20 * np.clip((h - d * .62) / (d * .38), 0, 1)
    d0["W"] = np.where(r < R * .735, relief, kranz).astype(F)
    A.part()
    return ao(A, .10, ground=False)


def scheibenrand(r, biss=(), n=56):
    """Kreis in der Ebene (x, z) mit Bissspuren zweier Schneidezähne: biss = [(Winkel, Tiefe)]"""
    o = []
    for k in range(n):
        a, q = 6.283185 * k / n, 1.0
        for b, t in biss:
            w = abs(math.atan2(math.sin(a - b), math.cos(a - b)))
            if w < .30:
                q = min(q, 1 - t * (1 - (abs(w - .15) / .15) ** 2 * .5))
        o.append((r * q * math.cos(a), r * q * math.sin(a)))
    return o


def geldsack(tris=3000):
    """Praller Sack mit Nähten, Flicken und zugebundenem Hals, .90 hoch"""
    s0 = ei((0, 0, .27), (.405, .385, .285)).u(ei((.03, .0, .14), (.40, .39, .15)), .10).u(rohr([(0, 0, .48), (.01, 0, .60), (.015, 0, .67)], [.20, .125, .108], .05), .12)
    kr_ = S(lambda P: (np.abs(np.hypot(P[:, 0] - .02, P[:, 1]) - np.interp(P[:, 2], [.66, .72, .82, .90], [.105, .120, .205, .235]) * (1 + .13 * np.cos(np.arctan2(P[:, 1], P[:, 0]) * 7 + .6))) * .72 - .012).astype(F), (-.32, -.3, .655), (.36, .3, .885))
    kr_ = kr_.i(S(lambda P: (np.abs(P[:, 2] - .765 - .018 * np.cos(np.arctan2(P[:, 1], P[:, 0]) * 7 + .6)) - .108).astype(F), (-.4, -.4, .62), (.4, .4, .92)), .012)
    def falten(P):
        a, z = np.arctan2(P[:, 1], P[:, 0]), P[:, 2]
        return (.020 * np.cos(a * 11 + np.sin(z * 9)) * np.exp(-((z - .60) / .11) ** 2) + .012 * rausch(P, 7, 3) + .012 * np.cos(a * 5 + 1) * np.exp(-((z - .08) / .07) ** 2)).astype(F)
    s0 = s0.disp(falten, .02).u(kr_, .03).i(eben((0, 0, .004), (0, 0, -1)), .02)
    plastik(s0, "sack", .0125, tris, ab=.026, ton=.5, lip=1.3)
    for k, (z, r) in enumerate(((.655, .017), (.683, .016))):
        strang([(.015 + .124 * math.cos(a), .124 * math.sin(a), z + .008 * math.sin(a * 2 + k)) for a in np.linspace(0, 6.283, 19)[:-1]], r, "belt", 7, closed=True)
    strang([(.10, .09, .675), (.17, .16, .62), (.19, .20, .53)], [.013, .012, .010], "belt", 6, sm=3), strang([(.08, .10, .665), (.09, .20, .63), (.06, .27, .56)], [.013, .012, .010], "belt", 6, sm=3)
    fl = [auf(s0, (.62 * math.cos(w), .62 * math.sin(w), z), (-math.cos(w), -math.sin(w), 0), .006) for w, z in ((1.25, .20), (1.62, .185), (1.66, .37), (1.28, .385))]
    fertig([p for p in fl] + [auf(s0, (0, .7, .285), (0, -1, 0), .016)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "plank", crease=80)
    clear_last = CUR.pop()
    teil(clear_last["V"], clear_last["N"], clear_last["T"], "vestfutter")
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
        naht([fl[a] + (0, .006, 0), fl[b] + (0, .006, 0)], "garn", .026, .016, .004, n=(0, 1, .1))
    return s0


def geraete():
    out = []
    fertigteil = lambda A, *a, **k: out.append(ao(A.part(), *a, **k))
    # Winkerkelle aus Email, so gross wie der Oberkörper, oben angenagt
    A = Asset("kelle")
    P = [(0, 0, -.185), (.002, 0, -.10), (0, 0, .02), (-.002, 0, .16), (0, 0, .30), (0, 0, .43)]
    strang(P, [.033, .030, .0275, .0275, .030, .033], "stiel", 12, sm=3)
    for k in range(9):   # Griffband, schräg gewickelt
        z = -.115 + k * .026
        strang([(.0325 * math.cos(a), .0325 * math.sin(a), z + .010 * a / 6.283) for a in np.linspace(0, 6.283, 13)], 1, "sack", flach=(.027, .005), up=lambda p: (p[0], p[1], 0), ende="plan", ton=.35 + .3 * (k % 2))
    drehteil([(0, -.215), (.030, -.213), (.047, -.200), (.049, -.186), (.036, -.172), (.032, -.166)], "hatrot", 14, ton=.5)
    strang([(.030 * math.cos(a) , 0, -.232 + .024 * math.sin(a)) for a in np.linspace(0, 6.283, 13)[:-1]], .0055, "steel", 6, closed=True)
    drehteil([(.034, .335), (.046, .340), (.050, .352), (.048, .395), (.052, .404), (.052, .418), (.044, .430), (.044, .500), (.030, .515)], "steel", 14, ton=.5)
    for a in (.3, 3.4):
        schraube((.049 * math.cos(a), .049 * math.sin(a), .374), (math.cos(a), math.sin(a), 0), .009, "schlitz")
    biss = [(1.95, .17), (1.42, .07)]
    T = lambda r, b=(): [(x, z + .74) for x, z in scheibenrand(r, b)]
    blech(T(.275, biss), 1, -.021, .021, "hatrot", .008, ton=.5)
    for s in (-1, 1):
        y = lambda a, b: (a, b) if s > 0 else (-b, -a)
        blech(T(.212, [(1.95, .10)]), 1, *y(.018, .0265), "hat", .003, ton=.5)
        strang([(x, s * .0215, z) for x, z in T(.252, [(1.95, .18), (1.42, .06)])], .0065, "hatrot", 6, closed=True, ton=.5)
        blech(T(.088), 1, *y(.024, .0345), "hatrot", .004, ton=.5)
        for q in (-1, 1):   # Zahnpaar als Firmenzeichen
            klotz((q * .0315, s * .038, .728 + .004 * q), (.054, .014, .100), "tooth", (0, q * .04, 0), .010)
        strang([(-.076, s * .036, .782), (-.040, s * .040, .800), (0, s * .038, .784), (.040, s * .040, .800), (.076, s * .036, .782)], [.007, .011, .008, .011, .007], "hatrot", 7, sm=3)
        for a in (.55, 2.55, 3.9, 5.5):
            schraube((.232 * math.cos(a), s * .019, .74 + .232 * math.sin(a)), (0, s, 0), .0115, "schlitz" if a < 3 else "sechs")
        blech([(-.034, .470), (.034, .470), (.034, .548), (.018, .566), (-.018, .566), (-.034, .548)], 1, *y(.018, .032), "steel", .004, ton=.5)
        for z in (.492, .536):
            schraube((0, s * .032, z), (0, s, 0), .0095, "sechs")
    fertigteil(A)
    A = Asset("schaufel")   # Stechschaufel: Blatt mit Falz und Trittkante, Erde an der Schneide
    strang([(0, 0, -.33), (.003, 0, -.18), (0, 0, .0), (-.003, 0, .20), (0, 0, .42)], [.027, .0255, .026, .028, .031], "stiel", 12, sm=3)
    for s in (-1, 1):
        strang([(s * .092, 0, -.372), (s * .080, 0, -.335), (s * .040, 0, -.285), (s * .012, 0, -.235)], [.020, .019, .021, .024], "steel", 9, sm=3)
    strang([(-.095, 0, -.376), (-.03, 0, -.379), (.03, 0, -.379), (.095, 0, -.376)], [.021, .026, .026, .021], "hatrot", 11, sm=2, ton=.5)
    drehteil([(.030, -.262), (.034, -.258), (.034, -.205), (.029, -.198)], "steel", 12, ton=.4)
    drehteil([(.032, .300), (.040, .306), (.041, .400), (.038, .420)], "steel", 12, ton=.5)
    for z in (.325, .378):
        schraube((0, -.040, z), (0, -1, 0), .0095, "rund"), schraube((0, .040, z), (0, 1, 0), .0095, "rund")
    def mitte(x, v):
        return .85 * x ** 2 * (1 - .4 * v) - .045 + .05 * (1 - v) ** 3 + .30 * np.clip(v - .72, 0, 1) ** 2
    def breite(v):
        return .19 * (1 - .10 * v) * (1 - np.clip((v - .62) / .38, 0, 1) ** 2.4 * .86) * (.88 + .12 * np.clip(v * 7, 0, 1))
    def blatt(P):
        v = np.clip((P[:, 2] - .45) / .50, 0, 1)
        w = breite(v)
        rippe = .016 * np.exp(-(P[:, 0] / .030) ** 2) * np.clip(1 - v * 1.5, 0, 1) + .005 * np.cos(P[:, 0] * 44) * np.clip(.6 - v, 0, 1)
        dz = np.abs(P[:, 1] - mitte(P[:, 0], v) + rippe) - (.0085 - .0035 * v)
        dx = np.abs(P[:, 0]) - w
        dq = np.maximum(.45 - P[:, 2], P[:, 2] - .95)
        return (np.maximum(np.maximum(dz * .82, dx * .8), dq)).astype(F)
    bl = S(blatt, (-.2, -.1, .44), (.2, .12, .96))
    tritt = rohr([(-.166, -.012, .452), (-.10, .0, .452), (-.045, .0, .456)], .0125).mir()
    hals = kapsel((0, 0, .36), (0, -.018, .56), .036, .024)
    bl = bl.u(tritt, .010).u(hals, .022)
    def rost(P, N):
        v = (P[:, 2] - .45) / .5
        return np.clip(.5 - .38 * np.clip((v - .62) * 3, 0, 1) + .1 * rausch(P, 14), 0, 1)
    plastik(bl, "steel", .0066, 1500, ab=.012, ton=rost, lip=1.3)
    for k, (x, z) in enumerate(((.05, .90), (-.07, .86), (.0, .93), (-.03, .80), (.095, .80))):
        eikorp((x, mitte(np.float64(x), (z - .45) / .5) - .010 * (-1) ** k, z), (.030, .010, .022), "soil", 9, 6)
    fertigteil(A)
    A = Asset("erde")
    k = ei((0, .02, 0), (.15, .09, .19)).u(ei((.07, .06, .09), (.08, .06, .08)), .03).u(ei((-.07, .06, -.08), (.08, .055, .07)), .03).disp(lambda P: fbm(P, 11, 3) * F(.036), .03)
    plastik(k, "soil", .016, 520, ab=.03)
    for p, r in (((.05, .10, .02), .034), ((-.06, .08, .08), .026), ((.02, .09, -.11), .022)):
        plastik(quader(p, (r * 2, r * 1.7, r * 1.5), r * .3, (p[0] * 9, 1, p[2] * 7)), "rock", r * .35, 60)
    strang([(-.02, .08, .12), (-.03, .13, .20), (-.06, .13, .26)], [.006, .005, .002], "leaf2", 4, ende="plan"), strang([(-.01, .08, .12), (.01, .13, .19), (.05, .15, .22)], [.006, .005, .002], "leaf2", 4, ende="plan")
    fertigteil(A)

    # Je Biber ein Erkennungsteil, auf den Leib geschneidert ----------------------------------------------------
    f0 = form(0)
    clear()
    A = Asset("krawatte")   # Prokurist: sauber gebunden, mit Nadel, hängt über den Westenrand
    n = 17
    Z = np.linspace(.652, .418, n)
    B = np.interp(-Z, [-.652, -.62, -.53, -.465, -.440, -.418], [.019, .023, .036, .052, .050, .002])
    Y = np.array([max(f0.auf((x, .8, z), (0, -1, 0))[0][1] for x in np.linspace(-w - .004, w + .004, 9)) for z, w in zip(Z, B)]) + .004
    for _ in range(3):   # Stoff spannt über Kanten, statt ihnen zu folgen
        Y = np.maximum(Y, np.r_[Y[0], (Y[:-2] + Y[2:]) / 2, Y[-1]])
    am = lambda x, z, h=0.: np.array((x, float(np.interp(-z, -Z, Y)) + h, z))
    vs, ps = [], []
    for z, w in zip(Z, B):
        for x, e in ((-1, .001), (-.62, .007), (0, .010 + .003 * math.sin(z * 60)), (.62, .007), (1, .001)):
            vs.append(am(x * w, z, e))
    for r in range(n - 1):
        for c in range(4):
            a = r * 5 + c
            ps.append((a, a + 1, a + 6, a + 5))
    for r in range(n):   # Rückseite schliesst die Kante
        for x in (-1, 1):
            vs.append(am(x * B[r] * .9, Z[r], -.007))
    o = n * 5
    for r in range(n - 1):
        ps += [(r * 5, r * 5 + 5, o + r * 2 + 2, o + r * 2), (r * 5 + 4, o + r * 2 + 1, o + r * 2 + 3, r * 5 + 9), (o + r * 2, o + r * 2 + 2, o + r * 2 + 3, o + r * 2 + 1)]
    fertig(vs, ps, "stoffnavy", crease=70, ton=.5)
    p = am(0, .652, .006)
    kn = quader(p + np.array((0, .008, 0)), (.050, .034, .042), .011).disp(lambda P: (P[:, 2] - p[2]) * F(.22) + np.sin(P[:, 0] * 90 + P[:, 2] * 60) * F(.0011))
    plastik(kn, "stoffnavy", .005, 260)
    for k in range(4):   # Regimentsstreifen
        z = .606 - k * .042
        a, b = [am(s * float(np.interp(-(z + s * .012), -Z, B)) * .97, z + s * .012, .0045) for s in (-1, 1)]
        strang([a, am(0, z, .0138), b], 1, "hatrot", flach=(.010, .003), up=(0, 1, 0), sm=3, ende="plan")
    z = .500
    strang([am(x, z, .013) for x in (-.040, 0, .036)], .0036, "gold", 6), eikorp(am(0, z, .0165), (.010, .005, .010), "gold", 10, 6)
    fertigteil(A, .25)
    A = Asset("bleistift")   # hinter dem Ohr, angespitzt mit den Zähnen
    a, b = np.array((.212, -.215, .992)), np.array((.246, .050, 1.018))
    q = (b - a) / np.linalg.norm(b - a)
    strang([a, a + q * .27], .0165, "hatrot", 6, ende="plan", ton=.5), strang([a + q * .27, a + q * .285, a + q * .322], [.0168, .013, .0045], "bite", 7, ende="plan", ton=.4), strang([a + q * .318, a + q * .336], [.0052, .001], "dark", 6, ende="plan")
    strang([a - q * .012, a + q * .016], .0178, "chrome", 9, ende="plan"), strang([a - q * .036, a - q * .010], [.0145, .0165], "skin", 9)
    for k in (.10, .13, .155):
        eikorp(a + q * k + np.array((.0130, 0, .008)), (.0065, .008, .005), "bite", 7, 5)
    fertigteil(A)
    A = Asset("gehoer")   # Klatscher: Gehörschutz, er ist sich selbst zu laut
    bg = [(.300 * math.cos(a), -.02, .930 + .300 * math.sin(a)) for a in np.linspace(.06, math.pi - .06, 19)]
    strang(bg, 1, "dark", flach=(.046, .013), up=lambda p: (p[0], 0, p[2] - .93)), strang([(x * .975, y, .93 + (z - .93) * .975) for x, y, z in bg[4:15]], 1, "leder", flach=(.056, .020), up=lambda p: (p[0], 0, p[2] - .93))
    naht([(x * 1.026, y + .018, .93 + (z - .93) * 1.026) for x, y, z in bg[4:15]], "garn", .016, .012, .0022, n=lambda c: (c[0], 0, c[2] - .93))
    for s in (-1, 1):
        k = ei((s * .318, -.02, .905), (.050, .098, .118)).i(eben((s * .292, 0, 0), (-s, 0, 0)), .012)
        k = k.u(ring((s * .342, -.02, .905), .070, .006, 0, 1.2), .006).u(quader((s * .362, -.02, .905), (.014, .050, .060), .006), .006)
        plastik(k, "hatrot", .0070, 620, ton=.5, ab=.012)
        plastik(S(lambda P, s=s: ring_ei(P, s), (s * .28 - .04, -.15, .76), (s * .28 + .04, .11, 1.05)), "leder", .0070, 380, ton=.3, ab=.012)
        strang([(s * .306, -.02, 1.045), (s * .322, -.02, 1.005), (s * .330, -.02, .965)], .0085, "steel", 7, sm=2)
        for q in (-1, 1):
            klotz((s * .3705, -.02 + q * .0085, .905), (.006, .0145, .030), "tooth", fase=.002)
    for d in CUR:   # auf Helm und Ohren der Skulptur angepasst
        d["V"][:] = (d["V"] - (0, -.02, .93)) * (.805, .80, .735) + (0, -.108, .966)
        d["N"][:] = d["N"] / (.805, .80, .735)
        d["N"] /= np.linalg.norm(d["N"], axis=1)[:, None]
    fertigteil(A)
    A = Asset("becher")   # Gleichmut: angeschlagener Emailbecher am Gurt, noch halb voll
    c = (.392, -.150, .232)
    drehteil([(0, .0), (.052, .0), (.060, .006), (.066, .05), (.074, .12), (.079, .148), (.084, .152), (.084, .158), (.076, .158), (.070, .12), (.060, .05), (0, .045)], "mint", 20, c, ton=.5, crease=44)
    drehteil([(.0775, .147), (.0865, .149), (.0865, .1595), (.0765, .1595)], "blue", 20, c, ton=.5, zu=True)
    drehteil([(.071, .121), (0, .121)], "trunk", 16, c)
    strang([(c[0] + .070, c[1], c[2] + .128), (c[0] + .112, c[1], c[2] + .124), (c[0] + .122, c[1], c[2] + .086), (c[0] + .102, c[1], c[2] + .050), (c[0] + .066, c[1], c[2] + .044)], .0092, "mint", 8, sm=4, ton=.5)
    strang([(c[0] - .06, c[1], c[2] + .20), (c[0] - .058, c[1] + .02, c[2] + .12), (c[0] - .07, c[1], c[2] + .06)], 1, "belt", flach=(.030, .008), up=(1, 0, 0), sm=3)
    fertigteil(A)
    A = Asset("rolle")   # Pfropf: Klebebandrolle am Gurt, ein Streifen hängt lose
    c = np.array((.372, -.105, .262))
    A3 = (1, 0, 0)
    drehteil([(.052, -.034), (.100, -.034), (.103, -.030), (.103, .030), (.100, .034), (.052, .034)], "sack", 26, c, A3, ton=.55, zu=True, crease=50)
    drehteil([(.044, -.036), (.054, -.036), (.054, .036), (.044, .036)], "stiel", 18, c, A3, ton=.4, zu=True)
    for r in (.066, .078, .090):
        for s in (-1, 1):
            strang([c + np.array((s * .0342, r * math.cos(a), r * math.sin(a))) for a in np.linspace(0, 6.283, 21)[:-1]], .0014, "stiel", 4, closed=True)
    strang([c + np.array((0, .1035 * math.cos(a), .1035 * math.sin(a))) for a in (1.6, 1.1, .6, .2)] + [c + (0, .118, -.05), c + (.006, .108, -.105)], 1, "sack", flach=(.064, .004), up=lambda p: p - c, sm=3, ende="plan", ton=.75)
    strang([c + (0, .0, .06), c + (-.045, .0, .085), c + (-.075, 0, .06)], .0085, "steel", 7, sm=3)
    fertigteil(A)
    A = Asset("klemmbrett")
    blech([(-.17, -.22), (.17, -.22), (.17, .205), (.155, .22), (-.155, .22), (-.17, .205)], 1, -.010, .008, "stiel", .004)
    for k, (dx, w) in enumerate(((.006, .02), (0, -.012), (-.004, .004))):
        klotz((dx, .0105 + k * .0022, -.012), (.292, .0018, .372), "paper", (0, w, 0), .0005)
    klotz((0, .020, .190), (.150, .014, .040), "steel", fase=.004), strang([(-.046, .030, .200), (-.040, .046, .232), (.040, .046, .232), (.046, .030, .200)], .0075, "steel", 7, sm=2)
    for i in range(5):
        y = .108 - i * .056
        klotz((.028, .0165, y), (.168 - .05 * (i % 3), .0012, .0095), "ink", fase=.0003), klotz((-.098, .0165, y), (.026, .0012, .026), "ink", fase=.0003), klotz((-.098, .0172, y), (.019, .0012, .019), "paper", fase=.0003)
        if i < 3:   # abgehakt, natürlich
            strang([(-.107, .0185, y), (-.099, .0185, y - .009), (-.081, .0185, y + .016)], .0026, "hatrot", 5, ende="plan")
    strang([(.075 + .044 * math.cos(a), .0175, -.148 + .044 * math.sin(a)) for a in np.linspace(0, 6.283, 17)[:-1]], .0035, "hatrot", 5, closed=True), text("OK", (.075, .0178, -.148), .036, "hatrot", .002, back=True, rot=.2)
    strang([(-.15, .012, .214), (-.176, .03, .15), (-.166, .028, .06)], .0028, "garn", 5, sm=3), strang([(-.166, .028, .065), (-.164, .028, -.06)], .0075, "blue", 6), strang([(-.164, .028, -.058), (-.1635, .028, -.076)], [.0065, .001], "dark", 6, ende="plan")
    fertigteil(A)
    A = Asset("plan")   # Bauplan mit Eselsohren und Kaffeerand, aufgerollte Kanten
    vs, ps, nx, nz = [], [], 14, 6
    for s in (1, -1):
        for j in range(nz + 1):
            for i in range(nx + 1):
                x, z = (i / nx - .5) * .62, (j / nz - .5) * .42
                y = .010 * math.cos(x * 15) + .006 * math.sin(z * 19 + x * 4) + (.05 * max(0, abs(x) - .24) / .07) ** 2 * 14 * .1
                vs.append((x, y + s * .0025, z))
    w = nx + 1
    m = w * (nz + 1)
    for s in (0, 1):
        for j in range(nz):
            for i in range(nx):
                a = s * m + j * w + i
                ps.append((a, a + w, a + w + 1, a + 1)[::1 if s == 0 else -1])
    fertig(vs, ps, "paper", crease=80)
    yy = lambda x, z: .010 * math.cos(x * 15) + .006 * math.sin(z * 19 + x * 4)
    for s in (-1, 1):
        for r, k in ((.018, 0), (.012, 1)):
            strang([(s * (.315 + .006 * k), .010, z) for z in (-.212, 0, .212)], r, "paper", 10, ende="plan", ton=.4 + .3 * k)
    L = lambda pts, f=1, r=.0045, mm="hatrot": strang([(x, yy(x, z) + f * .0055, z) for x, z in pts], r, mm, 5, sm=2)
    L([(-.24, .13), (-.10, .12), (.0, .03), (-.12, -.06), (.02, -.13), (.18, -.12)]), L([(.165, -.085), (.20, -.12), (.165, -.155)])
    for x0, z0, bx, bz in ((-.20, -.12, .09, .06), (.17, .10, .11, .08), (.02, .15, .07, .04)):
        L([(x0 - bx / 2, z0 - bz / 2), (x0 + bx / 2, z0 - bz / 2)], 1, .0024, "blue"), L([(x0 + bx / 2, z0 - bz / 2), (x0 + bx / 2, z0 + bz / 2)], 1, .0024, "blue"), L([(x0 + bx / 2, z0 + bz / 2), (x0 - bx / 2, z0 + bz / 2)], 1, .0024, "blue"), L([(x0 - bx / 2, z0 + bz / 2), (x0 - bx / 2, z0 - bz / 2)], 1, .0024, "blue")
    L([(-.255, .16), (-.215, .10)], 1, .006), L([(-.255, .10), (-.215, .16)], 1, .006)
    L([(-.05 + .034 * math.cos(a), -.15 + .034 * math.sin(a)) for a in np.linspace(0, 5.6, 14)], 1, .0022, "trunk")
    # Rückseite: ein Pfeil nach oben, damit man sieht, dass der Plan verkehrt gehalten wird
    blech([(-.022, -.15), (.022, -.15), (.022, .05), (.10, .05), (0, .175), (-.10, .05), (-.022, .05)], 1, -.0155, -.006, "hatrot", .002)
    text("TOP", (.19, -.012, .10), .075, "blue", .004, rot=.06), text("BANK", (-.20, -.012, -.12), .055, "blue", .004, rot=-.05)
    fertigteil(A)
    A = Asset("schnalle")   # Sicherheitsgurt: absichtlich viel zu gross, vorne ist +y
    o = [(-.165, -.118), (-.150, -.135), (.150, -.135), (.165, -.118), (.165, .095), (.128, .135), (-.128, .135), (-.165, .095)]
    blech(o, 1, -.040, .036, "chrome", .014, ton=.6), blech([(x * .72, z * .70) for x, z in o], 1, .030, .048, "dark", .006)
    blech([(-.074, -.048), (.074, -.048), (.082, -.036), (.082, .036), (.072, .048), (-.072, .048), (-.082, .036), (-.082, -.036)], 1, .044, .078, "red", .012, ton=.5)
    text("PRESS", (0, .0785, .004), .040, "cream", .003, back=True)
    for s in (-1, 1):   # Bügel für das Band und zwei Zähne, weil auch die Schnalle zur Crew gehört
        strang([(s * .160, 0, -.092), (s * .215, 0, -.086), (s * .226, 0, 0), (s * .215, 0, .086), (s * .160, 0, .092)], .017, "chrome", 9, sm=4, ton=.5)
        plastik(quader((s * .0345, .020, -.150), (.064, .044, .100), .012).disp(lambda P: (P[:, 2] + .150) * F(-.06)), "tooth", .0085, 240, ab=.012)
        for z in (-.098, .098):
            schraube((s * .135, .036, z * .95), (0, 1, 0), .0135, "schlitz")
        strang([(s * .150, -.044, z) for z in (-.10, 0, .10)], .006, "steel", 5)
    schweiss([(-.10, .036, .118), (-.02, .038, .120), (.05, .036, .117)], .007)
    fertigteil(A, .3)
    A = Asset("stempel")
    drehteil([(0, -.004), (.050, -.004), (.050, .012), (.047, .014)], "dark", 18), drehteil([(.050, .012), (.053, .016), (.053, .036), (.046, .044), (.026, .056), (.018, .075), (.019, .092), (.030, .112), (.036, .132), (.032, .152), (.016, .163), (0, .164)], "stiel", 18, crease=50)
    drehteil([(.0235, .056), (.028, .060), (.026, .070), (.0205, .070)], "gold", 16, ton=.5)
    fertigteil(A)
    A = Asset("pfeil")   # Navigator hält ihn aus dem Fenster: zwei Bretter, eines falsch herum angefangen
    strang([(0, 0, 0), (.004, 0, .35), (0, 0, .80)], [.030, .028, .031], "stiel", 10, sm=3)
    f = [(-.31, .845), (.22, .835), (.215, .672), (.63, .955), (.235, 1.235), (.225, 1.070), (-.305, 1.055), (-.25, .95)]
    blech(f, 1, -.030, .030, "hatrot", .008, ton=.5)
    for s in (-1, 1):
        y = (.029, .036) if s > 0 else (-.036, -.029)
        blech([(-.22, .905), (.27, .900), (.27, .810), (.51, .955), (.27, 1.100), (.27, 1.005), (-.215, 1.000)], 1, *y, "cream", .003, ton=.4)
        klotz((0, s * .040, .905), (.080, .014, .20), "plank2", (0, .05, 0)), schraube((.0, s * .047, .85), (0, s, 0), .012, "sechs"), schraube((.0, s * .047, .965), (0, s, 0), .011, "schlitz")
    fertigteil(A)
    for nm, k, fl in (("sauger", 1.0, (1, 1)), ("sauger_breit", 1.75, (1.35, .8))):   # Klemmtrichter aus Blech mit Gummilippe
        A = Asset(nm)
        R = .20 if k == 1 else .36
        L = .34 if k == 1 else .44
        pr = [(0, -.155), (.060, -.155), (.074, -.150), (.078, -.02), (.088, .02), (.100, L * .55), (R * .92, L * .94), (R, L), (R - .012, L), (R * .84, L * .92), (.080, L * .52)]
        def fla(o):
            for d in CUR[o:]:
                d["V"][:, 0] *= 1 + (fl[0] - 1) * np.clip(d["V"][:, 1] / L, 0, 1)
                d["V"][:, 2] *= 1 + (fl[1] - 1) * np.clip(d["V"][:, 1] / L, 0, 1)
        o = len(CUR)
        drehteil(pr, "steel", 22, (0, 0, 0), (0, 1, 0), ton=.5, crease=42)
        drehteil([(R - .018, L - .016), (R + .016, L - .020), (R + .030, L), (R + .022, L + .024), (R - .004, L + .026), (R - .016, L + .010)], "rubber", 24, (0, 0, 0), (0, 1, 0), crease=70, zu=True)
        drehteil([(.080 + (R * .84 - .080) * .18, L * .59), (0, L * .59)], "dunkel", 16, (0, 0, 0), (0, 1, 0))   # Schlund
        for a in np.linspace(0, 6.283, 9)[:-1]:
            u = np.array((math.cos(a), 0, math.sin(a)))
            strang([u * .078 + (0, .03, 0), u * (.104) + (0, L * .55, 0), u * (R * .95) + (0, L * .93, 0)], .0055, "steel", 5, sm=2)
        fla(o)
        for y in (-.125, -.045):
            drehteil([(.078, y - .012), (.085, y - .010), (.085, y + .010), (.078, y + .012)], "hatrot", 18, (0, 0, 0), (0, 1, 0), ton=.5), klotz((0, y, .090), (.026, .020, .018), "steel")
        strang([(0, -.10, -.08), (0, -.09, -.15), (0, -.005, -.155), (0, .02, -.085)], .014, "dark", 8, sm=3)
        fertigteil(A)
    # Biberdollar: dicke Scheibe mit gefrästem Rand. Nah ein Relief, im Strom schlichtere Fassungen
    out += [muenze("muenze", 18, .052), muenze("muenze_mittel", 18, .052, mittel=True), biberdollar("muenze_fein"), muenze("muenze_grob", 9, .052, grob=True), muenze("muenze_mini", 14, .052, grob=True)]
    A = Asset("tasse")   # Kaffeetasse mit Zahnabdruck im Rand
    drehteil([(0, 0), (.052, 0), (.060, .006), (.076, .06), (.084, .13), (.088, .152), (.086, .157), (.080, .155), (.074, .12), (.05, .03), (0, .03)], "post", 22, ton=.5, crease=45), drehteil([(.078, .134), (0, .134)], "trunk", 18)
    strang([(.082, 0, .125), (.128, 0, .118), (.134, 0, .072), (.106, 0, .040), (.070, 0, .038)], [.012, .0125, .0125, .012, .012], "post", 8, sm=4, ton=.5)
    for s in (-1, 1):
        klotz((s * .014, -.0785, .078), (.024, .008, .036), "hatrot", (-.12, 0, 0), .003)
    drehteil([(.0885, .147), (.0905, .152), (.0885, .158)], "blue", 22, ton=.5)
    fertigteil(A)
    A = Asset("sack")   # Geldsack: prall, Nähte, Flicken, zugebundener Hals
    s0 = geldsack()
    text("$", (-.14, float(auf(s0, (-.14, .8, .27), (0, -1, 0), 0)[1]) + .002, .27), .20, "ink", .022, back=True)
    fertigteil(A)
    A = Asset("trage")
    for s in (-1, 1):
        strang([(s * .5, -1.5, .5), (s * .505, -.6, .488), (s * .5, .6, .49), (s * .5, 1.5, .5)], [.037, .034, .034, .037], "stiel", 10, sm=3)
        for y in (-1.38, 1.38):
            strang([(s * .5, y - .10, .5), (s * .5, y + .10, .5)], .044, "leder", 10)
    vs, ps, nx, ny = [], [], 8, 12
    for q in (1, -1):
        for j in range(ny + 1):
            for i in range(nx + 1):
                x, y = i / nx * 2 - 1, j / ny * 2 - 1
                vs.append((x * .53, y * 1.0, .53 - .09 * (1 - x * x) * (1 - .35 * y ** 4) + q * .008 + .006 * math.sin(y * 17 + x * 3)))
    w, m = nx + 1, (nx + 1) * (ny + 1)
    for q in (0, 1):
        for j in range(ny):
            for i in range(nx):
                a = q * m + j * w + i
                ps.append((a, a + 1, a + w + 1, a + w)[::1 if q == 0 else -1])
    fertig(vs, ps, "sack", crease=80, ton=.5)
    for y in (-.55, .55):
        strang([(-.55, y, .535), (-.25, y, .475), (.25, y, .475), (.55, y, .535)], 1, "belt", flach=(.07, .010), up=(0, 0, 1), sm=4)
    fertigteil(A)
    A = Asset("stapler")   # für genau einen Dollar
    k = quader((0, -.25, .56), (1.02, 1.35, .46), .09).u(quader((0, -.80, .86), (1.0, .50, .62), .14), .10).cut(quader((0, .22, .92), (.72, .62, .34), .06), .04).cut(alle([zyl((s * .55, y, .27), .235, .5, 0, .02) for s in (-1, 1) for y in (-.72, .42)]), .03)
    plastik(k, "bank2", .02, 2600, ab=.03, ton=.5, lang=.22)
    klotz((0, -.12, .93), (.52, .44, .12), "leder", fase=.035), klotz((0, -.38, 1.18), (.52, .12, .44), "leder", (.12, 0, 0), .035)
    for s in (-1, 1):
        for y, r in ((-.72, .20), (.42, .23)):
            reifen((s * .50, y, r), r, .16, s, "tire", "cream", 5)
        blech([(-.07, 0), (.07, 0), (.07, 2.30), (-.07, 2.30)], 1, -.035, .035, "iron", .01, M=np.array([[1, 0, 0, s * .40], [0, 1, 0, .66], [0, 0, 1, .06]]))
        strang([(s * .30, .74, .62), (s * .30, .74, .10), (s * .30, 1.72, .07)], 1, "steel", flach=(.13, .042), up=(0, 1, 1)), strang([(s * .46, -1.0, 1.08), (s * .46, -.95, 1.70), (s * .46, -.80, 2.20), (s * .46, .30, 2.20), (s * .46, .50, 1.55), (s * .45, .52, .80)], .030, "iron", 8, sm=3)
    for z in (.62, 1.30, 2.24):
        klotz((0, .66, z), (.88, .06, .10), "iron")
    klotz((0, .73, .62), (.80, .05, .16), "iron"), strang([(0, .60, .10), (0, .60, 2.1)], .035, "chrome", 9)
    for i in range(7):
        klotz((-.42 + i * .14, -.25, 2.225), (.05, 1.15, .03), "iron")
    strang([(0, .28, .80), (0, .18, 1.12)], .02, "dark", 7), strang([(.15 * math.cos(a), .15 + .06 * math.sin(a), 1.15 + .14 * math.sin(a)) for a in np.linspace(0, 6.283, 17)[:-1]], .018, "dark", 7, closed=True)
    text("MAX. 1", (0, -1.075, .92), .17, "cream", .012), klotz((0, -1.055, .56), (.60, .02, .07), "reflect")
    drehteil([(.055, 0), (.055, .02), (.045, .03), (.045, .09), (.03, .11), (0, .115)], "hatrot", 14, (0, -.70, 2.24))
    fertigteil(A)
    return out


def ring_ei(P, s):
    """Ohrpolster: ovaler Wulst"""
    y, z = (P[:, 1] + .02) / .84, (P[:, 2] - .905)
    return ((np.hypot(np.hypot(y, z) - .086, P[:, 0] - s * .282) - .022) * .9).astype(F)


BAU = [(biber, i) for i in range(4)] + [(geraete,)]
DETAIL, OHNE_FERN = {"biber": .30}, (geraete,)
GELENKE = {f"biber{i}{f}": skin for i in range(4) for f in ("", "_fern")}


def nachher():
    """Gelenklagen für src/render/beaver.ts: Elternteil, Lage, bei Händen dazu die Ruhedrehung"""
    from mathutils import Matrix
    C = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
    def dreh(n):
        q = Matrix((C @ DREH[n] ).tolist()).to_quaternion()
        return [round(v, 5) for v in (q.x, q.y, q.z, q.w)]
    (ROOT / "src/render/bones.json").write_text(json.dumps({n: [p, round(float(x), 4), round(float(z), 4), round(float(-y), 4), *(dreh(n) if n in DREH else [])] for n, (p, x, y, z) in BONES.items()}))
    # Augen je Figur: Mitte (rechtes Auge) und Radius, darum drehen Pupille und Lid
    (ROOT / "src/render/augen.json").write_text(json.dumps([[*(round(float(v), 4) for v in (lambda c: (c[0], c[2], -c[1]))(augmitte(q, 1))), round(AUGR * q["auge"], 4)] for q in ART]))
