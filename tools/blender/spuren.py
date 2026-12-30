"""Spuren der Crew: Die Biber sichern ihre Fluchtstrecke wie eine angemeldete Baustelle.
Roter Zurrgurt, Schnalle, helle Bissstelle und Schiene sind die vier Zeichen. Vorderseite zeigt nach -y."""
from bau import *
from kit import _R
from natur import nagung


def tafel(name, zeilen, w, h, size, pfosten=2, hoch=1.35, lean=None):
    """Handgemalte Tafel aus ungleichen Latten, ein Ende abgenagt, auf angespitzten Pfosten"""
    A = Asset(name)
    R = rs(name)
    lean = lean if lean is not None else R.choice((-1, 1)) * R.uniform(.025, .06)
    n, size = max(2, round(h / .30)), min(size, (w - .26) / (.70 * max(map(len, zeilen))))
    for q in ((0,) if pfosten == 1 else (-.34, .34)):
        x = q * w
        rundholz((x, .045, -.3), (x + .03, .045, hoch + h / 2 + .04), .062, .052, "trunk", 7, enden="", seed=int(q * 9)), nagespitze((x + .03, .045, hoch + h / 2 + .03), .055, .17, seg=7, reihen=3)
    with lage((0, 0, hoch), A=_R((0, lean, 0))):
        for i in range(n):
            z, l, r = -h / 2 + (i + .5) * h / n, -w / 2 - R.uniform(0, .10), w / 2 + R.uniform(0, .10)
            brett((l, -.045, z), (r, -.045, z + R.uniform(-.012, .012)), h / n - .018, .045, ("post", "post", "cream")[R.randint(3)], up=(0, -1, 0), n=3, bogen=R.uniform(0, .005), fase=.010, schief=(R.uniform(-.03, .03), R.uniform(-.03, .03)), biss=[(.985, 1, .10), (.90, -1, .06)] if i == n - 1 else ([(.03, -1, .09)] if i == 0 else None), ton=R.uniform(.44, .56))
            for q in ((0,) if pfosten == 1 else (-.34, .34)):
                for k in (-.05, .05):
                    schraube((q * w + k * .7, -.070, z + k), (0, -1, 0), .014, "nagel", "iron")
    m = len(zeilen)
    for i, t in enumerate(zeilen):
        text(t, (0, -.080, hoch + ((m - 1) / 2 - i) * size * 1.12), size, "ink", .012, rot=-lean)
    spaene(3, .5, seed=int(w * 10))
    return ao(A.part(), .6)


def mast():
    """Angenagter Leitungsmast mit Verband, steht leicht schief"""
    A = Asset("mast")
    rundholz((0, 0, -.3), (0, 0, .56), .185, .168, "trunk", 10, enden="", seed=1), plastik(nagung(.166, .156, .54, 1.24, .062, (.015, 0), 6, 2), "bite", .017, 760, ab=.03, ton=.6)
    strang([(.03, 0, 1.22), (.10, 0, 2.6), (.20, 0, 4.2), (.34, 0, 6.42)], [.156, .142, .124, .10], "trunk", 9, ende="plan", ton=.5), drehteil([(.115, 0), (.115, .03), (0, .09)], "iron", 9, (.34, 0, 6.41), ton=.4)
    traverse(.30, .05)
    for z in (2.0, 2.45, 2.9, 3.35):   # Steigeisen
        q = 1 if int(z * 10) % 2 else -1
        strang([(.06 + (z - 1.2) * .045, 0, z), (.06 + (z - 1.2) * .045 + q * .24, -.02, z), (.06 + (z - 1.2) * .045 + q * .25, -.02, z + .05)], .013, "iron", 5)
    verband(.165, .34, 1.44, .35, 4), spaene(9, .75, seed=4)
    return ao(A.part())


from natur import verband  # noqa: E402  (gleiche Verbände wie an den Bäumen)


def traverse(x, kipp=0.0):
    """Querholz mit Streben und Porzellanisolatoren bei x ±0,85"""
    with lage((x, -.10, 5.8), A=_R((0, kipp, 0))):
        brett((-1.02, 0, 0), (1.02, 0, 0), .15, .12, "rail", up=(0, -1, 0), n=2, bogen=.012, fase=.014), schraube((0, -.062, 0), (0, -1, 0), .035)
        for q in (-1, 1):
            strang([(q * .52, .02, -.05), (0, .06, -.42)], 1, "iron", flach=(.04, .012), up=(0, -1, 0))
            strang([(q * .85, .10, .02), (q * .85, .10, .12)], .016, "iron", 5), drehteil([(.034, .08), (.066, .10), (.040, .135), (.064, .155), (.036, .19), (.044, .22), (.030, .255), (0, .262)], "hat", 9, (q * .85, .10, 0), ton=.5)


def stange_():
    """Leitungsmast, gerade und unversehrt"""
    A = Asset("pole")
    strang([(0, 0, -.3), (.03, 0, 1.6), (.02, .01, 3.8), (0, 0, 6.42)], [.175, .155, .13, .10], "trunk", 9, ende="plan", ton=.5), drehteil([(.115, 0), (.115, .03), (0, .09)], "iron", 9, (0, 0, 6.41), ton=.4)
    traverse(0)
    strang([(.10, -.14, .2), (.11, -.13, 2.2), (.09, -.11, 5.7)], .012, "iron", 4), relief((0, -.165, 1.62), (.16, .03, .22), "blue", .008)
    return ao(A.part())


def spule():
    """Gurt am laufenden Meter: Kabeltrommel aus Brettern"""
    A = Asset("spule")
    nah = DET[0] >= 1
    for s in (-1, 1):
        y = s * .36
        n = 7
        for i in range(n):   # Scheibe aus Brettern, rund gesägt
            a, b = -.78 + 1.56 * i / n + .008, -.78 + 1.56 * (i + 1) / n - .008
            h = lambda x: math.sqrt(max(.0009, .78 ** 2 - x * x))
            pts = [(a, .78 - h(a)), ((a + b) / 2, .78 - h((a + b) / 2)), (b, .78 - h(b)), (b, .78 + h(b)), ((a + b) / 2, .78 + h((a + b) / 2)), (a, .78 + h(a))]
            blech(pts, 1, y - .03, y + .03, ("plank", "plank2", "holzhell")[(i + (s > 0)) % 3], .010, ton=rnd.uniform(0, 1))
        for z in (.42, 1.14):
            brett((-.60, y + s * .05, z), (.60, y + s * .05, z), .15, .04, "rail", up=(0, s, 0), fase=.010)
        for a in np.linspace(0, 6.283, 6)[:-1]:
            schraube((.42 * math.cos(a), y + s * .034, .78 + .42 * math.sin(a)), (0, s, 0), .034)
        drehteil([(.14, 0), (.14, .04), (.06, .05), (.06, .02), (0, .02)], "iron", 12, (0, y + s * .03, .78), (0, s, 0), ton=.35)
    drehteil([(.60, -.30), (.615, -.15), (.60, -.02), (.62, .10), (.60, .30)], "belt", 24, (0, 0, .78), (0, 1, 0), ton=.5)
    for i in range(3 if nah else 0):   # Wickel
        strang([(.622 * math.cos(a), -.15 + i * .15 + .02 * math.sin(a * 2), .78 + .622 * math.sin(a)) for a in np.linspace(0, 6.283, 17)[:-1]], 1, "belt", flach=(.135, .014), up=lambda p: (p[0], 0, p[2] - .78), closed=True, ton=.35 + i * .15)
    strang([(-.60, 0, .82), (-.70, 0, .44), (-.92, 0, .10), (-1.32, .02, .02), (-1.74, .06, .02)], 1, "belt", flach=(.14, .018), up=lambda p: (-.4, 0, .6) if p[2] < .2 else (-1, 0, .1), sm=3), schnalle_((-1.90, .07, .05), .36, ((0, -1, 0), (1, 0, 0), (0, 0, 1)))
    for s in (-1, 1):   # Keile
        blech([(0, 0), (.40, 0), (0, .24)] if s > 0 else [(0, 0), (0, .24), (-.40, 0)], 1, -.46, .46, "plank2", .012, M=np.array([[1, 0, 0, s * .44], [0, 1, 0, 0], [0, 0, 1, 0]]), ton=.3)
    return ao(A.part(), .7)


def stativ():
    """Vermessung: vorschriftsmässig, zu klein für den Boden"""
    A = Asset("stativ")
    for i in range(3):
        a = i * 2.0944 + .52
        d = np.array((math.cos(a), math.sin(a), 0))
        q = np.array((-d[1], d[0], 0))
        for s in (-1, 1):
            brett(d * .40 + q * s * .028 + (0, 0, .30), d * .08 + q * s * .040 + (0, 0, 1.14), .040, .022, "holzhell", up=q)
        brett(d * .52 + (0, 0, .0), d * .30 + (0, 0, .56), .038, .024, "red", up=q), drehteil([(.030, 0), (.024, .05), (0, -.05)][::-1], "iron", 6, d * .515 + (0, 0, .02), d * -.35 + (0, 0, 1)), klotz(d * .375 + (0, 0, .36), (.09, .05, .05), "iron", (0, 0, a + 1.57), .008)
    drehteil([(0, 1.13), (.125, 1.13), (.13, 1.15), (.115, 1.18), (.06, 1.19), (.06, 1.24), (.09, 1.25), (0, 1.25)], "iron", 14, ton=.4)
    klotz((0, .02, 1.36), (.20, .26, .20), "truck", None, .02), klotz((0, .02, 1.475), (.12, .16, .03), "dark"), drehteil([(.05, -.16), (.055, .10), (.066, .20), (.080, .22), (.080, .27), (.066, .27), (.066, .24), (0, .24)], "dark", 14, (0, -.02, 1.37), (0, -1, 0), ton=.5), drehteil([(.066, 0), (0, .012)], "glass", 12, (0, -.265, 1.37), (0, -1, 0))
    for s in (-1, 1):
        drehteil([(.034, 0), (.034, .03), (.026, .036), (0, .036)], "chrome", 9, (s * .10, .03, 1.36), (s, 0, 0))
    strang([(0, 0, 1.13), (0, 0, .44)], .006, "garn", 4), drehteil([(0, .24), (.050, .36), (.052, .40), (.022, .44), (0, .44)], "chrome", 10)
    helm_((0, .03, 1.49), .82, .5, .06)
    return ao(A.part(), .5)


def pause():
    """Pausenplatz: Baumstumpf als Tisch, Plan, Kannen, zwei Hocker"""
    A = Asset("pause")
    def hocker(x, y, r, h, seed):
        rundholz((x, y, -.05), (x, y, h), r * 1.14, r, "trunk", 12, enden="", seed=seed)
        drehteil([(r, 0), (r * .94, .014), (0, .018)], "bite", 12, (x, y, h - .004), ton=.5)
    hocker(0, 0, .44, .585, 1), hocker(-.95, -.25, .22, .34, 2), hocker(.88, .30, .22, .34, 3)
    brett((-.32, -.06, .612), (.24, .02, .612), .40, .010, "paper", n=4, bogen=.012, dreh=.05, up=(0, 0, 1)), strang([(-.24, -.10, .632), (-.06, .02, .634), (.06, -.05, .634), (.18, .08, .632)], .010, "red", 5, sm=2)
    drehteil([(.070, 0), (.078, .02), (.078, .24), (.050, .31), (.050, .33), (0, .33)], "blue", 14, (.20, .24, .60), ton=.5), drehteil([(.080, .06), (.082, .07), (.082, .09), (.080, .10)], "chrome", 14, (.20, .24, .60)), drehteil([(.060, .33), (.062, .40), (.05, .43), (0, .43)], "cream", 12, (.20, .24, .60)), strang([(.28, .24, .80), (.34, .24, .78), (.34, .24, .68), (.28, .24, .66)], .012, "chrome", 5, sm=2)
    for x, y, m in ((-.26, .22, "hat"), (-.10, .32, "hatrot")):
        drehteil([(0, .004), (.046, 0), (.052, .10), (.044, .10), (.040, .02), (0, .02)], m, 12, (x, y, .60), ton=.5), drehteil([(.043, .075), (0, .076)], "trunk", 10, (x, y, .60)), strang([(x - .05, y, .67), (x - .085, y, .66), (x - .085, y, .63), (x - .05, y, .62)], .008, m, 5, sm=2)
    helm_((.88, .30, .355), .95, -.6, .10), spaene(8, 1.05, seed=2)
    return ao(A.part(), .5)


def zaunlatte(x, h, m="post", kipp=0.0, w=.30, ton=None, biss=False, y=0.0):
    """Latte mit gesägter Spitze"""
    c = [(-w / 2, 0), (w / 2, 0), (w / 2, h - w * .42), (w * .10, h), (-w * .10, h), (-w / 2, h - w * .42)]
    if biss:
        c = [(-w / 2, 0), (w / 2, 0), (w / 2, h * .62), (w * .30, h * .60), (w * .24, h * .68), (w * .05, h * .66), (-w * .02, h * .75), (-w * .24, h * .72), (-w / 2, h * .82)]
    s, k = math.sin(kipp), math.cos(kipp)
    blech([(a * k + b * s, -a * s + b * k) for a, b in c], 1, -.025, .025, m, .010, M=np.array([[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, 0]]), ton=rnd.uniform(.40, .60) if ton is None else ton)
    if biss:
        pass


def zaun(flick=False):
    """3,4 m Lattenzaun. flick: durchfahren, geflickt, für gut befunden"""
    A = Asset("zaunflick" if flick else "fence")
    for i in range(7):
        x, b = -1.5 + i * .5, flick and i in (3, 4)
        zaunlatte(x, 1.06 + .05 * (i % 3), "holzhell" if b else "post", (.16 if i == 3 else -.13) if b else rnd.uniform(-.045, .045), .28 + rnd.uniform(-.02, .03), biss=not flick and i == 5)
        for z in (.30, .75):
            schraube((x + rnd.uniform(-.03, .03), -.026, z), (0, -1, 0), .016, "nagel", "iron")
    for z in (.30, .75):
        if flick:
            brett((-1.7, .055, z), (-.12, .055, z - .05), .11, .055, "rail", up=(0, 1, 0), schief=(0, .05)), brett((.05, .075, z + .06), (1.7, .055, z), .11, .055, "rail", up=(0, 1, 0), schief=(.05, 0))
        else:
            brett((-1.7, .055, z), (1.7, .055, z + .01), .11, .055, "rail", up=(0, 1, 0), n=3, bogen=.015)
    if flick:
        brett((-.85, .12, .44), (.85, .12, .62), .17, .045, "plank2", up=(0, 1, 0), biss=[(.96, 1, .07)])
        strang([(.52 * math.copysign(abs(math.cos(a)) ** .5, math.cos(a)) + .12, .045 + .135 * math.sin(a), .53 + .02 * math.cos(a)) for a in np.linspace(0, 6.283, 17)[:-1]], 1, "belt", flach=(.085, .016), up=lambda p: (p[0] - .12, (p[1] - .045) * 8, 0), closed=True), schnalle_((.12, -.115, .53), .25, FRONT)
        spaene(4, .7, seed=5)
    return ao(A.part())


def stuetze():
    """Hausecke, fachgerecht abgestützt. Wand steht bei y = +1,9"""
    A = Asset("stuetze")
    for x, s in ((-.55, 1), (.55, 2)):
        rundholz((x, -.12, .10), (x + .02, 1.76, 3.02), .115, .10, "trunk", 9, seed=s, ast=2)
        klotz((x, -.10, .07), (.40, .62, .14), "plank2", (0, 0, .06 * s), .02), blech([(0, 0), (.34, 0), (0, .20)], 0, x - .14, x + .14, "holzhell", .012, M=np.array([[1, 0, 0, 0], [0, 1, 0, -.42], [0, 0, 1, .13]]))
        with lage((x + .02, -.52, .02), A=_R((0, .0, s))):
            plastik(ei((0, 0, .11), (.27, .17, .12)).disp(lambda P: F(.02) * rausch(P, 7, s), .02), "sack", .03, 150, ab=.04), seilring((.17, 0, .11), .07, "garn", .012, 2, (1, 0, 0))
    for i, z in enumerate((2.86, 3.10)):
        brett((-.92, 1.80, z), (.92, 1.80, z + .02 * i), .225, .07, ("plank", "holzhell")[i], up=(0, -1, 0), biss=[(.97, -1, .08)] if i else None, schief=(.02, .03))
    brett((-.64, .60, 1.34), (.66, .86, 1.70), .14, .045, "plank", up=(0, -1, .6)), brett((.64, .62, 1.34), (-.66, .88, 1.70), .14, .045, "plank2", up=(0, -1, .6))
    P = [(-.68, .74, 1.50), (-.55, .60, 1.44), (0, .62, 1.47), (.55, .60, 1.44), (.68, .74, 1.50), (.56, .90, 1.56), (0, .88, 1.55), (-.56, .90, 1.56)]
    strang(P, 1, "belt", flach=(.085, .016), up=lambda p: (p[0], (p[1] - .75) * 3, 0), closed=True, sm=2), schnalle_((.0, .575, 1.47), .26, FRONT)
    return ao(A.part(), .8)


def bock(x, h=1.02, b=.36, m="rail"):
    for q in (-1, 1):
        brett((x, q * b, -.05), (x, q * .05, h), .10, .075, m, up=(1, 0, 0), fase=.012, schief=(.02, .0))
    brett((x + .05, -b * .72, .30), (x + .05, b * .72, .30), .09, .035, "plank2", up=(1, 0, 0))


def streifenbrett(x0, x1, z0, z1, w=.23, y=-.05, n=7, a="red", b="post", t=.045):
    """Rot-weisse Latte: das Brett ist durchgehend, die Streifen sind aufgemalt und schräg"""
    brett((x0, y, z0), (x1, y, z1), w, t, b, up=(0, -1, 0), fase=.010, ton=.5)
    L, k = x1 - x0, (z1 - z0) / (x1 - x0)
    for i in range(n):
        u = x0 + L * (i + .2) / n
        d = L / n * .50
        o = w * .30
        for q in (-1, 1):   # beide Seiten: auch wer von hinten kommt, muss die Sperre erkennen
            yy = y + q * (t / 2 + .003)
            V = [(u - o, yy, z0 + (u - x0) * k - w / 2 + .010), (u + d - o, yy, z0 + (u - x0) * k - w / 2 + .010), (u + d + o, yy, z0 + (u - x0) * k + w / 2 - .010), (u + o, yy, z0 + (u - x0) * k + w / 2 - .010)]
            V = [(min(max(p[0], x0 + .012), x1 - .012), p[1], p[2]) for p in V]
            fertig(V, [(0, 1, 2, 3) if q < 0 else (3, 2, 1, 0)], a, ton=.5)


def lampe_(c, m="rlamp", s=1.0):
    """Baustellenleuchte mit Käfig und Griff"""
    c = np.asarray(c, float)
    klotz(c + (0, 0, .04 * s), (.20 * s, .13 * s, .09 * s), "dark", None, .012), drehteil([(.075 * s, -.05 * s), (.085 * s, -.03 * s), (.085 * s, .03 * s), (.075 * s, .05 * s)], "dark", 12, c + (0, 0, .175 * s), (0, 1, 0), zu=False), drehteil([(0, -.055 * s), (.062 * s, -.045 * s), (.070 * s, 0), (.062 * s, .045 * s), (0, .055 * s)], m, 12, c + (0, 0, .175 * s), (0, 1, 0))
    strang([c + (-.05 * s, 0, .25 * s), c + (-.04 * s, 0, .30 * s), c + (.04 * s, 0, .30 * s), c + (.05 * s, 0, .25 * s)], .009 * s, "iron", 5, sm=2)


def absperrung():
    """Brücke zu: Böcke, Latten, Lampe, Gurt"""
    A = Asset("absperrung")
    bock(-1.5), bock(1.5)
    streifenbrett(-1.86, 1.84, .86, .96, .24), streifenbrett(-1.84, 1.86, .56, .46, .22)
    for q in (-1.5, 1.5):
        strang([(q + .10 * math.cos(a), .0 + .14 * math.sin(a), .72) for a in np.linspace(0, 6.283, 11)[:-1]], 1, "belt", flach=(.06, .014), up=lambda p, q=q: (p[0] - q, p[1], 0), closed=True)
    schnalle_((1.5, -.165, .72), .22, FRONT), lampe_((0, -.04, 1.02), "rlamp", 1.15), sack_((-1.05, .32, 0), .8, .7, seed=6)
    return ao(A.part())


TAFELN = [("tafel0", ["FLUCHTWEG", "FREIHALTEN"], 2.0, .80, .27, 2, 1.4), ("tafel1", ["BITTE LANGSAM", "FLIEHEN"], 2.35, .82, .23, 2, 1.4), ("tafel2", ["LADUNG", "SICHERN.", "WIRKLICH."], 1.55, 1.05, .25, 2, 1.4), ("tafel3", ["BAUM", "ANGEMELDET"], 1.25, .62, .16, 1, 1.0), ("tafel4", ["BRÜCKE", "MACHT PAUSE"], 1.8, .80, .23, 2, 1.4), ("tafel5", ["UMWEG.", "GEWOLLT."], 1.5, .78, .25, 2, 1.4), ("tafel6", ["BRÜCKE TRÄGT.", "MEISTENS."], 1.9, .80, .21, 2, 1.4)]
SPUREN = [(tafel, *t) for t in TAFELN] + [(mast,), (stange_,), (spule,), (stativ,), (pause,), (zaun, True), (zaun,), (stuetze,), (absperrung,)]
