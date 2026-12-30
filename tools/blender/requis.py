"""Requisiten am Weg: Geländer, Zäune, Kisten, Tresore, Hebel, Figuren."""
from bau import *
from kit import _R
from natur import nagung


def gelaender():
    """2,3-m-Feld, Nullpunkt Feldmitte auf Fahrbahnhöhe + 0,55: Pfosten gebeilt, Holme mit Seil gebunden"""
    A = Asset("rail")
    y = -1.15
    drehteil([(.185, -.95), (.175, 0), (.168, .56), (.135, .64), (0, .66)], "rail", 8, (0, y, 0), ton=.45, crease=28), drehteil([(.136, .636), (.10, .668), (0, .675)], "bite", 8, (0, y, 0), ton=.6)
    for z, s in ((0, 1), (.44, 2)):
        rundholz((.02, -1.36, z), (-.02, 1.32, z + .015), .085, .078, "rail", 8, biege=-.02, seed=s, ast=1 if s == 2 else 0)
        seilring((0, y, z), .178, "garn", .020, 3)
    return ao(A.part(), .6, ground=False)


def gelaenderrest():
    A = Asset("railstub")
    drehteil([(.19, -.95), (.18, -.22)], "rail", 8, (0, -1.15, 0), ton=.45, crease=28), nagespitze((0, -1.15, -.23), .178, .42, (.12, 0, 1), 4, 9)
    R = rs("rest")
    with lage((.55, -.3, -.55)):
        for _ in range(7 if DET[0] >= 1 else 0):
            a, x, y = R.uniform(0, 6.28), R.uniform(-.5, .5), R.uniform(-.9, 1.0)
            strang([(x - .07 * math.cos(a), y - .07 * math.sin(a), .01), (x, y, .04), (x + .07 * math.cos(a), y + .07 * math.sin(a), .01)], [.5, 1, .35], "bite", flach=(.07, .016), up=(0, 0, 1), ton=R.uniform(.3, 1))
    return ao(A.part(), .6, ground=False)


def poller():
    A = Asset("hazard")
    pr = [(.27, 0), (.30, .03)]
    for q in range(4):
        z = .04 + .33 * q
        drehteil([(.275, z), (.302, z + .03), (.306, z + .165), (.302, z + .30), (.275, z + .33)], "red" if q % 2 else "post", 16, ton=.5)
    drehteil([(.275, 1.36), (.29, 1.38), (.24, 1.45), (0, 1.47)], "red", 16, ton=.5), drehteil([(.36, 0), (.36, .05), (.30, .07)], "iron", 16, ton=.4)
    return ao(A.part())


def zaunrest():
    A = Asset("fencebit")
    for i in range(6):
        x, h = -1.5 + i * .6, .16 + .05 * (i * 7 % 3)
        blech([(-.15, -.1), (.15, -.1), (.15, h), (.08, h + .05), (.03, h - .02), (-.03, h + .09), (-.08, h), (-.15, h + .06)], 1, -.025, .025, "post", .008, M=np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, 0]])), relief((x, -.026, h - .02), (.27, .012, .09), "bite", .004)
    return ao(A.part())


def kiste():
    """1-m-Kiste: jede Seite aus drei Brettern, Eckleisten, Eisenwinkel, ein Brett geflickt"""
    A = Asset("crate")
    klotz((0, 0, .5), (.90, .90, .88), "dunkel", None, 0)
    for k, (s, l) in enumerate(seiten(.94, .94).items()):
        with l:
            for i in range(3):
                relief((rnd.uniform(-.008, .008), -.01, .06 + .305 * (i + .5)), (.98, .05, .292), "holzhell" if k == 0 and i == 1 else "plank2", .010, rnd.uniform(-.006, .006), ton=rnd.uniform(.1, .9))
            for q in (-1, 1):
                relief((q * .455, -.045, .5), (.13, .05, 1.0), "plank", .012, ton=rnd.uniform(.2, .8)), relief((0, -.043, .5 + q * .435), (.78, .046, .13), "plank", .012, ton=rnd.uniform(.2, .8))
                for z in (.10, .90):
                    schraube((q * .455, -.072, z), (0, -1, 0), .018, "nagel", "iron")
            relief((0, -.042, .5), (.12, .044, .98), "plank", .012, .72 if k % 2 else -.72, ton=.5)
    for x in range(3):
        brett((-.33 + x * .33, -.49, .97), (-.33 + x * .33, .49, .97), .32, .05, "plank2" if x != 2 else "plank", ton=rnd.uniform(.1, .9), biss=[(.06, 1, .07)] if x == 2 else None)
    with lage((0, -.532, .0)):
        text("DEFINITIV", (0, 0, .60), .13, "ink", .006, rot=.04), text("STEINE", (0, 0, .43), .17, "ink", .006, rot=.03)
    return ao(A.part())


def tonne():
    """Blechtonne mit Sicken, Spannring, Beule und Rostnasen"""
    A = Asset("barrel")
    def rost_(P):
        return np.clip(.46 + .32 * (rausch(P, 2.6, 5) > .30) * np.clip(1 - P[:, 2] * 1.1, 0, 1) + .10 * rausch(P, 5, 2), 0, 1)
    d = drehteil([(.40, 0), (.435, .015), (.44, .05), (.425, .07), (.425, .33), (.450, .36), (.425, .39), (.425, .65), (.450, .68), (.425, .71), (.425, .97), (.44, .985), (.445, 1.02), (.425, 1.04), (.395, 1.04), (.39, 1.0), (0, 1.0)], "navy", 22, ton=.5, crease=30)
    V = d["V"]
    e = np.exp(-(((V - np.array((.30, -.32, .55), F)) / np.array((.20, .20, .17), F)) ** 2).sum(1))
    d["V"] = V - np.stack([V[:, 0], V[:, 1], V[:, 2] * 0], 1) * (e * .20)[:, None]
    d["K"] = rost_(d["V"]).astype(F)
    drehteil([(.44, .945), (.465, .95), (.465, .985), (.44, .99)], "iron", 22, ton=.4), klotz((0, -.475, .967), (.09, .05, .06), "iron", None, .01), drehteil([(.055, 0), (.055, .03), (.04, .035), (0, .035)], "iron", 10, (.2, .12, 1.0)), relief((0, -.438, .52), (.26, .012, .20), "mail", .004), text("LEER?", (0, -.449, .52), .062, "ink", .005)
    return ao(A.part())


def ballen():
    """Rundballen: gewickelte Lagen an den Stirnseiten, Halme stehen ab, Gurt statt Netz"""
    A = Asset("bale")
    nah = DET[0] >= 1
    d = drehteil([(0, -.60), (.30, -.625), (.62, -.60), (.80, -.615), (.90, -.55), (.925, -.40), (.915, 0), (.93, .40), (.90, .55), (.80, .615), (.62, .60), (.30, .625), (0, .60)], "straw", 26, (0, 0, .92), (1, 0, 0), ton=.5, crease=60)
    V = d["V"]
    d["V"] = V + d["N"] * (.030 * rausch(V, 3.2, 2) + .014 * rausch(V, 9, 4))[:, None]
    d["V"][:, 2] = np.maximum(d["V"][:, 2], .012)
    if nah:
        R = rs("halm")
        for s in (-1, 1):   # Spirale der Wicklung
            strang([(s * (.625 - .02 * abs(t - .5)), (.10 + .70 * t) * math.cos(t * 15), .92 + (.10 + .70 * t) * math.sin(t * 15)) for t in np.linspace(0, 1, 38)], .022, "straw", 4, ton=.25, ende="plan")
        V, N, T = [], [], []
        for _ in range(130):
            a, x, l = R.uniform(0, 6.283), R.uniform(-.60, .60), R.uniform(.07, .19)
            n = np.array((0, math.cos(a), math.sin(a)))
            p = np.array((x, 0, .92)) + n * .905
            if p[2] < .06:
                continue
            t = n * R.uniform(.25, .8) + np.array((R.uniform(-1, 1), -n[2] * R.uniform(-1, 1), n[1] * R.uniform(-1, 1)))
            t /= np.linalg.norm(t)
            w = np.cross(t, n) * .009
            k = len(V)
            V += [p - w, p + w, p + t * l]
            N += [n, n, n]
            T += [(k, k + 1, k + 2), (k, k + 2, k + 1)]
        teil(V, N, T, "straw", K=.7)
    for x in (-.31, .30):
        strang([(x + .01 * math.sin(a * 3), .935 * math.cos(a), max(.014, .92 + .935 * math.sin(a))) for a in np.linspace(0, 6.283, 25)[:-1]], 1, "belt", flach=(.075, .016), up=lambda p: (0, p[1], p[2] - .92), closed=True)
    schnalle_((.30, -.965, 1.02), .24, FRONT)
    return ao(A.part())


def silo():
    """Futtersilo aus Holzdauben mit Eisenreifen, Blechhaube, Leiter"""
    A = Asset("silo")
    n = 26 if DET[0] >= 1 else 12
    for i in range(n):
        a = 6.283185 * (i + .5) / n
        relief((2.06 * math.sin(a), -2.06 * math.cos(a), 3.35), (2 * 2.1 * math.sin(math.pi / n) - (.018 if DET[0] >= 1 else 0), .12, 6.5 + .04 * (i % 3)), "holzgrau" if i % 5 else "plank2", .015, A=_R((0, 0, a)), ton=rnd.uniform(0, 1))
    drehteil([(2.03, .2), (2.03, 6.5)], "dunkel", n)
    for z in (.7, 1.7, 2.8, 4.1, 5.5):
        drehteil([(2.12, z - .045), (2.155, z - .04), (2.155, z + .04), (2.12, z + .045)], "iron", 26, ton=.4)
        klotz((.4, -2.17, z), (.20, .12, .12), "iron", (0, 0, .19), .015)
    drehteil([(2.30, 6.50), (2.34, 6.54), (2.28, 6.60), (1.75, 7.25), (.95, 7.80), (.30, 8.02), (.30, 8.22), (.42, 8.24), (.36, 8.36), (0, 8.46)], "bank2", 18, crease=24, ton=.55)
    for i in range(10 if DET[0] >= 1 else 0):   # Falze
        a = 6.283 * i / 10
        strang([(r * math.cos(a), r * math.sin(a), z + .02) for r, z in ((2.30, 6.58), (1.76, 7.25), (.96, 7.80), (.32, 8.02))], .030, "bank2", 4, ton=.4, ende="plan")
    drehteil([(2.42, -.2), (2.40, .24), (2.30, .30), (2.0, .30)], "feldstein", 20, crease=35)
    for q in (-.24, .24):
        brett((1.12 + q, -2.02, .1), (1.12 + q, -2.02, 6.9), .07, .06, "rail", up=(.5, -1, 0))
    for i in range(14 if DET[0] >= 1 else 5):
        z = .45 + i * (.46 if DET[0] >= 1 else 1.3)
        brett((.86, -2.08, z), (1.38, -2.04, z + rnd.uniform(-.02, .02)), .05, .04, "rail", up=(0, -1, 0))
    with lage((0, 0, 0), -.45):
        relief((0, -2.17, 1.2), (1.0, .10, 1.7), "bank2", .02), relief((0, -2.23, 1.2), (.09, .05, 1.75), "bank2", .01, .52), relief((.38, -2.25, 1.2), (.05, .06, .26), "iron", .01)
    return ao(A.part(), 1.4)


def karren():
    """Marktkarren mit Kürbissen und Kohl: Speichenräder, Stützbein, Deichsel"""
    A = Asset("cart")
    bohlen(-.80, .80, -1.35, 1.35, .82, 7, ("plank", "plank2"), .05, nagel=(-.7, .7), biss=(3,))
    for q in (-1, 1):
        brett((q * .55, -2.35, .34), (q * .62, 1.40, .76), .10, .10, "rail", up=(0, 0, 1))
        for k in range(2):
            brett((q * .84, -1.36, .96 + k * .20), (q * .84, 1.36, .97 + k * .20), .185, .045, ("plank2", "plank")[k], up=(q, 0, 0), n=2)
        for y in (-1.2, 0, 1.2):
            klotz((q * .885, y, 1.02), (.05, .09, .46), "rail", None, .012)
        rad_((q * 1.0, .05, .56), .56, .09)
        strang([(q * .53, -2.36, .335), (q * .53, -2.62, .32)], [.055, .045], "garn", 7)
    for k in range(2):
        brett((-.84, 1.37, .96 + k * .20), (.84, 1.37, .97 + k * .20), .185, .045, ("plank", "plank2")[k], up=(0, 1, 0))
    strang([(-1.05, .05, .56), (1.05, .05, .56)], .05, "iron", 7), klotz((0, .05, .68), (1.5, .14, .18), "rail")
    R = rs("ernte")
    for i, (x, y) in enumerate(((-.48, -.95), (.05, -1.0), (.5, -.75), (-.35, -.35), (.28, -.18), (-.55, .28), (.0, .42), (.52, .45), (-.3, .95), (.32, 1.0))):
        if i % 3 == 2:   # Kohl
            pflanze((x, y, 1.08), .27, "leaf3", 14, None, i, -.3)
        else:   # Kürbis mit Rippen und Stiel
            r = R.uniform(.21, .28)
            d = drehteil([(0, -.62), (.55, -.60), (.92, -.28), (1.0, .06), (.86, .42), (.45, .60), (.12, .52), (0, .50)], "leder" if i % 2 else "bank2", 18, (0, 0, 0), crease=80, ton=.5)
            V = d["V"]
            a = np.arctan2(V[:, 1], V[:, 0])
            V = V * np.stack([1 - .10 * np.abs(np.sin(a * 4.5))] * 2 + [np.ones(len(V))], 1) * r
            d["V"] = (V + np.array((x, y, .85 + r * .62))).astype(F)
            strang([(x, y, .85 + r * 1.1), (x + .02, y, .85 + r * 1.35), (x + .07, y + .02, .85 + r * 1.5)], [.032, .022, .026], "leaf3", 5, ton=.3)
    return ao(A.part())


def holzstoss():
    A = Asset("logs")
    s = 0
    for z, xs in ((.27, (-.57, 0, .56)), (.75, (-.29, .28)), (1.21, (.01,))):
        for x in xs:
            s += 1
            d = rnd.uniform(-.14, .14)
            rundholz((x, -1.66 + d, z), (x + rnd.uniform(-.02, .02), 1.64 + d, z), .275 - .01 * (s % 3), .255, "trunk", 11, seed=s, ast=2)
    for y in (-.95, .95):
        P = [(-.87, y, .03), (-.88, y, .27), (-.62, y, .80), (-.30, y, 1.38), (.02, y, 1.50), (.33, y, 1.36), (.62, y, .80), (.86, y, .27), (.86, y, .03)]
        strang(P, 1, "belt", flach=(.10, .018), up=lambda p: (p[0], 0, p[2] - .3), sm=2)
    schnalle_((-.80, -.95, .56), .26, np.array(((0, .45, -.89), (-1, 0, 0), (0, .89, .45))))
    for q in (-1, 1):
        for y in (-1.2, 1.2):
            klotz((q * .90, y, .16), (.10, .12, .52), "plank2", (0, q * -.12, 0), .014)
    return ao(A.part())


def milchkannen():
    A = Asset("milk")
    for i, (x, y, k) in enumerate(((-.25, -.5, 0), (.25, -.1, 0), (-.2, .42, 1))):
        with lage((x, y, 0), i * 1.3, A=None):
            drehteil([(.225, 0), (.25, .02), (.25, .05), (.24, .07), (.255, .30), (.25, .56), (.225, .66), (.150, .77), (.135, .82), (.135, .87), (.165, .93), (.175, .945), (.165, .955)], "steel", 18, crease=34, ton=.45 + .1 * i)
            for z in (.10, .52):
                drehteil([(.248, z - .02), (.262, z - .012), (.262, z + .012), (.248, z + .02)], "steel", 18, ton=.35)
            for q in (-1, 1):
                strang([(q * .16, 0, .80), (q * .27, 0, .84), (q * .28, 0, .70), (q * .22, 0, .62)], .016, "iron", 6, sm=2)
            if not k:
                drehteil([(.17, .93), (.185, .95), (.17, .99), (.06, 1.02), (.05, 1.06), (.075, 1.08), (0, 1.09)], "steel", 16, ton=.6)
            else:
                drehteil([(.15, .93), (0, .925)], "paper", 14)
                drehteil([(0, .01), (.17, 0), (.185, .02), (.17, .06), (.06, .09), (.05, .13), (.075, .15), (0, .16)], "steel", 16, (.36, -.10, .16), (.9, -.1, .45), ton=.6)
    return ao(A.part())


def hebel():
    """Tresorhebel auf Betonsockel, mit Schutzbügel und Schutzkappe für maximale Ernsthaftigkeit"""
    A = Asset("hebel")
    klotz((0, 0, .05), (.95, .66, .14), "concrete", None, .03), klotz((0, 0, .135), (.78, .50, .03), "iron", None, .008)
    klotz((0, 0, .28), (.42, .34, .28), "red", None, .035, verj=.86), relief((0, -.172, .27), (.24, .02, .10), "mail", .004), text("JETZT", (0, -.185, .27), .065, "ink", .005)
    for q in (-1, 1):
        drehteil([(0, 0), (.12, 0), (.12, .04), (.06, .05), (0, .05)], "iron", 14, (q * .17, 0, .40), (q, 0, 0), ton=.4)
        for y in (-.18, .18):
            schraube((q * .32, y, .15), (0, 0, 1), .028)
    streifen = [(-.40 + i * .16, -.331, .05) for i in range(6)]
    for i, p in enumerate(streifen if DET[0] >= 1 else ()):
        relief(p, (.075, .008, .15), "red", 0, .5)
    A.part("body")
    strang([(0, 0, .40), (0, 0, 1.14)], [.040, .032], "chrome", 10, ende="plan"), drehteil([(.034, .92), (.052, .94), (.052, 1.10), (.034, 1.12)], "dark", 10), drehteil([(0, 1.12), (.075, 1.135), (.13, 1.22), (.138, 1.30), (.11, 1.39), (.05, 1.43), (0, 1.435)], "red", 16, crease=80, ton=.5), klotz((0, 0, .40), (.13, .13, .13), "iron", None, .02)
    A.part("arm", (0, 0, .4), "body")
    return ao(A)


def weiche():
    """Weichenpfosten mit drehbarem Pfeilbrett"""
    A = Asset("weiche")
    rundholz((0, 0, -.1), (0, 0, 1.52), .075, .062, "trunk", 8, enden="", seed=3), nagespitze((0, 0, 1.51), .064, .16, seg=8, reihen=3)
    for a in (.5, 2.6, 4.7):
        with lage((.16 * math.cos(a), .16 * math.sin(a), -.02)):
            plastik(ei((0, 0, .03), (.13, .11, .09)).disp(lambda P: F(.02) * rausch(P, 9, a), .02), "feldstein", .03, 50)
    seilring((0, 0, 1.02), .068, "garn", .012, 3)
    A.part("body")
    blech([(.02, 1.10), (.78, 1.09), (.80, 1.00), (1.13, 1.25), (.80, 1.49), (.79, 1.40), (.02, 1.41), (.05, 1.32), (.01, 1.25), (.05, 1.18)], 1, -.10, -.055, "mail", .010, ton=.5), blech([(.72, 1.13), (.85, 1.12), (1.04, 1.25), (.85, 1.38), (.72, 1.37)], 1, -.106, -.099, "red", .002)
    text("GELD", (.40, -.108, 1.25), .19, "ink", .01, rot=.01)
    blech([(.72, 1.13), (.85, 1.12), (1.04, 1.25), (.85, 1.38), (.72, 1.37)], 1, -.056, -.049, "red", .002), text("GELD", (.40, -.047, 1.25), .19, "ink", .01, back=True)
    drehteil([(.080, 1.19), (.092, 1.20), (.092, 1.30), (.080, 1.31)], "iron", 12, ton=.4), schraube((0, -.092, 1.25), (0, -1, 0), .030)
    A.part("arm", (0, 0, 1.25), "body")
    return ao(A)


def kegel():
    """Leitkegel: weiche Fusskante, Reflexstreifen, einmal angeknabbert"""
    A = Asset("kegel")
    klotz((0, 0, .03), (.50, .50, .06), "dark", None, .022)
    d = drehteil([(.205, .055), (.195, .08), (.150, .30), (.085, .62), (.050, .765), (.040, .79), (.028, .79), (.030, .70), (0, .68)], "red", 18, crease=40, ton=.5)
    drehteil([(.152, .335), (.119, .495)], "reflect", 18), drehteil([(.095, .60), (.070, .715)], "reflect", 18)
    if DET[0] >= 1:
        zahnspur((.118, -.118, .19), (.7, -.7, .2), (.7, .7, 0), .030)
    return ao(A.part())


def schranke():
    """Bock mit rot-weisser Latte und zwei Lampen"""
    from spuren import bock, streifenbrett, lampe_
    A = Asset("schranke")
    bock(-1.1, 1.05, .38), bock(1.1, 1.05, .38), streifenbrett(-1.52, 1.54, .93, .96, .30, n=6), streifenbrett(-1.40, 1.36, .52, .48, .16, n=6)
    for q in (-1.1, 1.1):
        lampe_((q, -.02, 1.06), "rlamp", 1.05)
    return ao(A.part())


def fahne():
    """Fahne am Tor: Stoff mit Saum, Falten, aufgenähten Zähnen"""
    A = Asset("feder")
    strang([(0, 0, -.1), (.01, 0, 1.6), (0, 0, 3.05)], [.055, .048, .038], "trunk", 8), drehteil([(.05, 0), (.075, .05), (.05, .11), (0, .13)], "chrome", 10, (0, 0, 3.04))
    A.part("body")
    nx, nz = (15, 5) if DET[0] >= 1 else (7, 3)
    U, Z = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nz))
    X, Y = 1.32 * U, .11 * np.sin(U * 8.4 + Z * .7) * U ** .6
    H = 2.20 + .66 * Z * (1 - U * .38) + .12 * U - .03 * np.cos(U * 8) * U
    V = np.stack([X, Y, H], -1).reshape(-1, 3)
    P = [(j * nx + i, j * nx + i + 1, j * nx + i + nx + 1, j * nx + i + nx) for j in range(nz - 1) for i in range(nx - 1)]
    fertig(V - (0, .006, 0), P, "belt", crease=80, ton=.5), fertig(V + (0, .006, 0), [p[::-1] for p in P], "belt", crease=80, ton=.45)
    at = lambda u, z: (1.32 * u, .11 * math.sin(u * 8.4 + z * .7) * u ** .6, 2.20 + .66 * z * (1 - u * .38) + .12 * u - .03 * math.cos(u * 8) * u)
    for s in (-1, 1):
        for q in (0, 1):
            c = [at(.30 + q * .13 + a, .5 + b) for a, b in ((0, .24), (0, -.24), (.055, -.30), (.11, -.24), (.11, .24))]
            fertig(np.array(c) + (0, s * .012, 0), [tuple(range(5)) if s < 0 else tuple(range(4, -1, -1))], "garn", ton=.6)
    for z in (.05, .95):
        seilring((0, 0, 2.22 + z * .62), .046, "garn", .010, 2)
    A.part("tuch", (0, 0, 2.5), "body")
    return ao(A, ground=False)


def tresortuer(name, c):
    """Rundtür im Mauerring: Stahlscheibe in drei Stufen, Riegelbolzen, Speichenrad, Zahlenschloss, dickes Scharnier"""
    A = Asset(name)
    seg = 36
    drehteil([(1.02, -.06), (1.05, -.17), (1.12, -.24), (1.30, -.24), (1.37, -.19), (1.38, -.02), (1.38, .22), (1.02, .22)], "iron", seg, axis=(0, 1, 0), zu=True, crease=30, ton=.62)
    drehteil([(1.06, -.16), (0, -.159)], "black", 24, axis=(0, -1, 0)), drehteil([(1.03, .14), (0, .14)], "iron", 24, axis=(0, 1, 0), ton=.4)
    for i in range(12):
        a = i * .5236 + .13
        schraube((1.21 * math.cos(a), -.24, 1.21 * math.sin(a)), (0, -1, 0), .052, "sechs")
    for i in range(16 if DET[0] >= 1 else 0):   # Wechsel aus Lack und Stahl auf dem Ring
        a = i * .3927
        relief((1.335 * math.sin(a), -.225, 1.335 * math.cos(a)), (.20, .03, .06), c, .006, a, ton=.5)
    for z in (-.36, .36):   # Scharnierlager
        klotz((-1.30, -.27, z), (.36, .20, .26), "steel", None, .035, ton=.5), drehteil([(.085, -.15), (.095, -.13), (.095, .13), (.085, .15), (0, .15)], "chrome", 12, (-1.16, -.36, z), ton=.5)
    A.part("body")
    drehteil([(.94, .10), (1.00, .06), (1.015, -.12), (.985, -.17), (.90, -.18), (.885, -.23), (.86, -.25), (.70, -.25), (.685, -.205), (.665, -.20), (.46, -.20), (.445, -.25), (.42, -.27), (0, -.27)], "steel", seg, axis=(0, 1, 0), crease=26, ton=.55)
    drehteil([(.665, -.196), (.665, -.214), (.465, -.214), (.465, -.196)], c, seg, axis=(0, 1, 0), ton=.5)   # Emailring
    for i in range(10):   # Riegelbolzen stehen über den Rand
        a = i * .6283 + .31
        d = np.array((math.cos(a), 0, math.sin(a)))
        drehteil([(.052, 0), (.052, .13), (.040, .15), (0, .15)], "chrome", 9, d * .93 + (0, -.06, 0), d, ton=.6)
        schraube(tuple(d * .78 + (0, -.25, 0)), (0, -1, 0), .034, "rund")
    for z in (-.36, .36):   # Bandeisen
        klotz((-.80, -.27, z), (.66, .07, .17), "iron", None, .02, ton=.7), klotz((-1.10, -.31, z), (.18, .14, .17), "iron", None, .03, ton=.7)
        for x in (-.95, -.66):
            schraube((x, -.31, z), (0, -1, 0), .034)
    # Speichenrad mit fünf Griffen
    drehteil([(.13, -.26), (.13, -.36), (.10, -.39), (.10, -.46), (.075, -.49), (0, -.50)], "chrome", 16, axis=(0, 1, 0), ton=.5, crease=30)
    drehteil([(.335 + .030 * math.cos(b), -.42 + .030 * math.sin(b)) for b in np.linspace(0, 6.283, 9)[:-1]], "chrome", 28, axis=(0, 1, 0), zu=True, crease=80, ton=.6)
    for i in range(5):
        a = i * 1.2566 + .5
        d = np.array((math.cos(a), 0, math.sin(a)))
        strang([d * .08 + (0, -.42, 0), d * .46 + (0, -.42, 0)], [.026, .020], "chrome", 7, ende="plan", ton=.5), drehteil([(.020, 0), (.036, .02), (.040, .09), (.030, .13), (0, .14)], c, 9, d * .43 + (0, -.42, 0), d, ton=.5)
    # Zahlenschloss und Zahnemblem
    drehteil([(.12, -.25), (.12, -.29), (.09, -.30), (.085, -.35), (0, -.355)], "dark", 18, (.0, 0, -.565), (0, 1, 0), ton=.5)
    for i in range(10 if DET[0] >= 1 else 0):
        a = i * .6283
        relief((.105 * math.sin(a), -.296, -.565 + .105 * math.cos(a)), (.010, .008, .022), "white", 0, a)
    for q in (-1, 1):
        blech([(q * .055 + a, .565 + b) for a, b in ((-.045, .105), (.045, .105), (.045, -.075), (.03, -.10), (-.03, -.10), (-.045, -.075))], 1, -.262, -.205, "tooth", .010)
    A.part("tuer", (-1.12, -.1, 0), "body")
    return ao(A, .6, ground=False)


# Figuren ---------------------------------------------------------------------------------------------------
def biberform(s=1.0, k=.05):
    """Grobe Biberfigur als eine Form: Birne, Backen, Schnauze, Ohren. Höhe rund 1,25"""
    f = ei((0, .02, .36), (.36, .32, .38)).u(ei((0, .0, .86), (.32, .29, .28)), .14)
    f = f.u(ei((0, -.24, .78), (.17, .15, .125)), .07)
    for q in (-1, 1):
        f = f.u(ei((q * .15, -.19, .74), (.13, .12, .115)), .05).u(ei((q * .235, .04, 1.12), (.085, .045, .085)), .03).cut(ei((q * .235, -.015, 1.12), (.050, .025, .050)), .02)
        f = f.u(ei((q * .17, -.12, .06), (.13, .20, .075)), .05)
    return f.sc(s) if s != 1 else f


def bibergesicht(s=1.0, m_auge=("white", "black"), zahn="tooth", nase="black", schiel=.0, lid=None):
    for q in (-1, 1):
        eik(np.array((q * .105, -.255, .945)) * s, (.074 * s, .050 * s, .090 * s), m_auge[0]), eik(np.array((q * .092 + schiel, -.298, .938)) * s, (.030 * s, .016 * s, .040 * s), m_auge[1])
        relief(np.array((q * .040, -.335, .665)) * s, (.070 * s, .040 * s, .15 * s), zahn, .014 * s)
        strang([np.array((q * .05, -.30, 1.045 - .02)) * s, np.array((q * .11, -.305, 1.075)) * s, np.array((q * .175, -.265, 1.03)) * s], [.022 * s, .030 * s, .016 * s], lid or "braue", 6, sm=2)
    eik(np.array((0, -.385, .845)) * s, (.062 * s, .040 * s, .042 * s), nase)


def eik(c, r, m, nu=14, nv=8, ton=.5):
    d = drehteil([(0, -1)] + [(math.cos(t), math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, nv + 1)[1:-1]] + [(0, 1)], m, nu, (0, 0, 0), crease=90, ton=ton)
    r = np.array(r, F)
    d["V"], n = d["V"] * r + np.asarray(c, F), d["N"] / r
    d["N"] = n / np.linalg.norm(n, axis=1)[:, None]
    return d


def paddel(c, L, w, d, m="tail", tief=.02, knick=.25):
    """Biberschwanz mit Rautenmuster, c Ansatz, zeigt nach +y"""
    f = platte([(-w * .30, 0), (w * .30, 0), (w * .48, L * .35), (w * .50, L * .62), (w * .36, L * .88), (0, L), (-w * .36, L * .88), (-w * .50, L * .62), (-w * .48, L * .35)], 2, -d / 2, d / 2, d * .4)
    f = f.disp(lambda P: F(tief) * (np.minimum(np.abs(((P[:, 0] + P[:, 1]) / (w * .22)) % 1 - .5), np.abs(((P[:, 0] - P[:, 1]) / (w * .22)) % 1 - .5)) * 2 - .5), tief)
    with lage(c, A=_R((knick, 0, 0))):
        plastik(f, m, w * .045, 700, ab=.03)


def maskottchen():
    """Aufblasbarer Werbebiber der Bank: beide Arme zeigen in dieselbe, falsche Richtung"""
    A = Asset("mascot")
    klotz((0, 0, .08), (1.7, 1.7, .26), "blue", None, .05), klotz((0, 0, .23), (1.45, 1.45, .06), "mail", None, .02)
    for a in (.785, 2.356, 3.927, 5.498):   # Abspannung
        strang([(1.05 * math.cos(a), 1.05 * math.sin(a), 1.35), (1.55 * math.cos(a), 1.55 * math.sin(a), .02)], .014, "garn", 4), drehteil([(.03, 0), (.03, .16), (0, .18)], "iron", 6, (1.55 * math.cos(a), 1.55 * math.sin(a), 0))
    f = biberform(2.6)
    nahte = lambda P: F(-.030) * np.exp(-(np.abs(P[:, 0]) / .035) ** 2) + F(-.022) * np.exp(-((P[:, 2] - 1.55) / .05) ** 2)   # Schweissnähte der Hülle
    with lage((0, 0, .25)):
        plastik(f.disp(nahte, .04), "leder", .075, 2600, ab=.06, ton=lambda P, N: .55 - .2 * np.clip(-N[:, 2], 0, 1)), bibergesicht(2.6, schiel=.02)
        plastik(ei((0, -.40, .98), (.72, .55, .74)).i(f.off(.022)), "cream", .07, 500, ab=.05), paddel((0, .70, .35), 1.7, 1.25, .30, "tail", .03, .30)
        helm_((0, .02, 2.86), 2.9, math.pi, -.05, "hatrot"), blech([(-.55, 1.86), (0, 1.76), (.55, 1.86), (.50, 1.70), (0, 1.58), (-.50, 1.70)], 1, -.62, -.50, "belt", .02)
    A.part("body")
    for q in (-1, 1):
        a, b, c = np.array((q * .78, -.10, 1.95)), np.array((q * .40 + 1.05, -.62 - .10 * q, 2.10 + q * .14)), np.array((q * .28 + 1.95, -.58, 2.24 + q * .24))
        plastik(rohr([a, b, c], [.25, .22, .19], .1).u(ei(c + (.18, 0, .02), (.27, .17, .22)), .06), "leder", .06, 420, ab=.05)
        with lage(c + np.array((.22, 0, .02))):
            plastik(ei((.06, 0, 0), (.28, .19, .23)).u(rohr([(.20, -.02, .08), (.62, -.02, .12)], [.095, .080], .05), .05).u(rohr([(.10, -.05, .15), (.12, -.10, .34)], [.08, .06], .04), .05), "glove", .05, 420, ab=.04)
    A.part("arme", (0, 0, 1.9), "body")
    return ao(A, 1.0)


def vogelscheuche():
    """Vogelscheuche in Warnweste: Jutekopf mit Knopfaugen, Strohbüschel, echter Helm"""
    A = Asset("scarecrow")
    rundholz((0, .10, -.25), (0, .08, 2.1), .075, .06, "trunk", 8, seed=1, ast=2), rundholz((-1.25, .06, 1.72), (1.25, .06, 1.80), .058, .050, "trunk", 7, seed=2)
    plastik(ei((0, 0, 2.18), (.30, .28, .30)).u(rohr([(0, 0, 1.84), (0, 0, 1.98)], [.17, .14], .05), .06).disp(lambda P: F(.025) * rausch(P, 5, 3), .03), "sack", .035, 620, ab=.04, ton=lambda P, N: .5 + .3 * rausch(P, 3, 1)), seilring((0, 0, 1.87), .155, "garn", .018, 3)
    for q in (-1, 1):   # Knopfaugen, eines grösser
        r = .062 if q < 0 else .046
        drehteil([(r, 0), (r, .02), (r * .8, .028), (r * .7, .018), (0, .018)], "dark", 12, (q * .115, -.262, 2.23), (q * .25, -1, .1))
        relief((q * .045, -.285, 2.045), (.075, .03, .13), "tooth", .012)
    naht([(-.17, -.245, 2.10), (-.05, -.29, 2.12), (.07, -.29, 2.11), (.18, -.24, 2.13)], "ink", .035, .02, .010, n=(0, -1, 0))
    f = ei((0, .02, 1.12), (.48, .37, .44)).u(ei((0, .02, 1.52), (.40, .31, .36)), .14).disp(lambda P: F(.030) * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 6 + P[:, 2] * 3), .035).i(eben((0, 0, .98), (0, 0, -1)), .02).i(eben((0, 0, 1.80), (0, 0, 1)), .06)
    plastik(f, "vest", .045, 900, ab=.04)
    for z in (1.12, 1.36):
        strang([(( .515 - (z - 1) * .07) * math.cos(a), (.515 - (z - 1) * .07) * .79 * math.sin(a) + .02, z) for a in np.linspace(0, 6.283, 21)[:-1]], 1, "reflect", flach=(.09, .014), up=lambda p: (p[0], p[1], 0), closed=True)
    R = rs("stroh")
    for c, d in [((q * 1.18, .06, 1.76), (q, 0, -.25)) for q in (-1, 1)] + [((0, .03, .98), (0, 0, -1))]:
        for i in range(13 if DET[0] >= 1 else 5):
            e = np.array(d) + R.normal(0, .42, 3) * (1, .8, .6)
            e /= np.linalg.norm(e)
            strang([np.array(c), np.array(c) + e * .20, np.array(c) + e * .36 - (0, 0, .05)], [.020, .024, .006], "straw", 4, ende="plan", ton=R.uniform(.2, .8))
    for q in (-1, 1):   # Ärmel
        strang([(q * .32, .05, 1.70), (q * .75, .05, 1.70), (q * 1.08, .06, 1.72)], [.15, .13, .15], "vest", 9, ende="plan", sm=2), seilring((q * 1.10, .06, 1.755), .07, "garn", .016, 2, (1, 0, 0))
    A.part("body")
    helm_((0, .02, 2.38), 1.42, math.pi - .2, -.10)
    A.part("hut", (0, 0, 2.42), "body")
    return ao(A, .8)


def rohrkopf():
    """Umleitungsrohr der Bankgesellschaft: genieteter Flansch, Handrad, Schild"""
    A = Asset("pipehead")
    drehteil([(1.52, 3), (1.70, 3), (1.70, .35), (1.92, .30), (1.95, .24), (1.95, -.06), (1.90, -.12), (1.60, -.12), (1.54, -.05), (1.52, .4)], "steel", 28, (0, 0, 1.6), (0, 1, 0), crease=30, ton=.5), drehteil([(1.55, 0), (0, 0)], "black", 24, (0, .6, 1.6), (0, -1, 0)), drehteil([(1.53, 2.8), (0, 2.8)], "iron", 24, (0, 0, 1.6), (0, 1, 0), ton=.4)
    drehteil([(1.945, .22), (1.99, .18), (1.99, .02), (1.945, -.02)], "blue", 28, (0, 0, 1.6), (0, 1, 0), ton=.5)
    for i in range(14):
        a = i * .4488
        schraube((1.75 * math.cos(a), -.12, 1.6 + 1.75 * math.sin(a)), (0, -1, 0), .075, "sechs")
    for y in (1.3, 2.4):
        drehteil([(1.70, y - .10), (1.78, y - .09), (1.78, y + .09), (1.70, y + .10)], "iron", 28, (0, 0, 1.6), (0, 1, 0), ton=.5)
    for q in (-1, 1):
        klotz((q * 1.05, 1.4, .10), (.7, 2.6, .55), "concrete", (0, q * .25, 0), .06)
    for q in (-.9, .9):
        strang([(q, .75, 3.0), (q, .75, 3.7)], .05, "iron", 7)
    tafelbrett([("UMLEITUNG", .42, .18), ("AUCH FÜR IHR GELD", .19, -.20)], 0, 3.78, 2.8, .92, .4, "mail", .68, .02, "ink", rand="blue", frei=True)
    with lage((1.80, .8, 2.7), A=_R((0, .8, 0))):
        strang([(0, 0, 0), (0, 0, .5)], .07, "iron", 8), drehteil([(.30 + .035 * math.cos(b), .5 + .035 * math.sin(b)) for b in np.linspace(0, 6.283, 7)[:-1]], "red", 18, zu=True, crease=80)
        for a in (0, 1.57):
            strang([(.3 * math.cos(a), .3 * math.sin(a), .5), (-.3 * math.cos(a), -.3 * math.sin(a), .5)], .025, "red", 5)
    return ao(A.part(), 1.2)


def boot():
    """Ruderboot aus Planken, umgedreht gehört es einem Biber"""
    A = Asset("boat")
    n = 15 if DET[0] >= 1 else 7
    def spant(t):   # Halbbreite, Kielhöhe, Bordhöhe
        u = 2 * t - 1
        return .68 * (1 - abs(u) ** 2.6) ** .7 * (1 if u < 0 else 1) + .02, .02 + .30 * abs(u) ** 3.2, .52 + .20 * u * u
    st = np.linspace(.0, 1, n)
    for s in (-1, 1):
        for k in range(4):   # vier Plankengänge, geklinkert
            V = []
            for t in st:
                w, z0, z1 = spant(t)
                for f in (k / 4, (k + 1.12) / 4):
                    a = min(1, f) * math.pi / 2
                    V.append(((t - .5) * 3.8, s * (w * math.sin(a) ** .8 + .035 * (1 - (f * 4 - k)) + .02), z0 + (z1 - z0) * (1 - math.cos(a))))
            V = np.array(V)
            P = [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) if s < 0 else (i * 2 + 1, i * 2 + 3, i * 2 + 2, i * 2) for i in range(n - 1)]
            fertig(V, P, ("blue", "mail", "blue", "post")[k], crease=60, ton=.5 + .04 * (k % 2)), fertig(V - (0, s * .03, 0), [p[::-1] for p in P], "plank2", crease=60, ton=.3)
        strang([((t - .5) * 3.8, s * (spant(t)[0] + .02), spant(t)[2] + .02) for t in st], .038, "rail", 6)
    for x, w in ((-.8, .50), (.25, .58), (1.15, .42)):
        brett((x, -w - .04, .42), (x, w + .04, .42), .24, .04, "plank")
    brett((-1.9, 0, .10), (-1.98, 0, .82), .09, .07, "rail", up=(0, 1, 0)), brett((1.88, 0, .12), (1.95, 0, .80), .09, .07, "rail", up=(0, 1, 0))
    for s in (-1, 1):
        strang([(-.55, s * .15, .50), (1.45, s * .30, .60)], .026, "holzhell", 6), blech([(0, -.05), (.52, -.09), (.60, 0), (.52, .09), (0, .05)], 2, -.012, .012, "holzhell", .006, M=np.array([[1, 0, 0, 1.40], [0, 1, 0, s * .30], [0, 0, 1, .60]]))
    return ao(A.part(), .6)


REQUIS = [(gelaender,), (gelaenderrest,), (poller,), (zaunrest,), (kiste,), (tonne,), (ballen,), (silo,), (karren,), (holzstoss,), (milchkannen,), (hebel,), (weiche,), (kegel,), (schranke,), (fahne,), (tresortuer, "tresor", "red"), (tresortuer, "tresor2", "blue"), (maskottchen,), (vogelscheuche,), (rohrkopf,), (boot,)]
