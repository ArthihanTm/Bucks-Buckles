"""Das Versteck: gebaut aus dem, was übrig blieb, abgestützt mit dem, was herumlag. Vorderseite zeigt nach -y."""
from bau import *
from kit import _R
from natur import nagung, moos
from requis import biberform, bibergesicht, paddel, eik


def tor():
    """KEIN VERSTECK. Zwei angespitzte Stämme, ein durchhängender Querbalken, unauffällig beleuchtet"""
    A = Asset("tor")
    for q in (-1, 1):
        x = q * 5.2
        rundholz((x + q * .06, 0, -.35), (x - q * .05, 0, 1.2), .43, .37, "trunk", 12, enden="", seed=q + 3, ast=1)
        if q < 0:   # links wurde schon probiert
            plastik(nagung(.36, .34, 1.12, 1.98, .13, (x, 0), 6, 4), "bite", .030, 900, ab=.03, ton=.6), verband(.36, .92, 2.2, .3, 4) if False else None
            for a in (.4, 2.5, 4.6):
                d = np.array((math.cos(a), math.sin(a), 0))
                brett(np.array((x, 0, .82)) + d * .40, np.array((x, 0, 2.30)) + d * .38, .17, .05, "holzhell", up=d, n=1)
            for z in (1.0, 2.12):
                gurtring((x, 0, z), .455, .085, .018, n=16)
            schnalle_((x, -.50, 2.12), .27, FRONT), rundholz((x, 0, 1.96), (x + .02, 0, 4.55), .345, .30, "trunk", 12, enden="", seed=5, ast=2)
        else:
            rundholz((x - q * .05, 0, 1.2), (x, 0, 4.55), .37, .30, "trunk", 12, enden="", seed=8, ast=3)
        nagespitze((x + (.02 if q < 0 else 0), 0, 4.54), .31, .92, reihen=5, seg=11)
        for k in range(5):
            a = k * 1.26 + q
            plastik(ei((x + .52 * math.cos(a), .52 * math.sin(a), .02), (.27, .24, .20)).disp(lambda P, k=k: F(.05) * rausch(P, 4, k + q), .05), "rock", .06, 70, ab=.03)
        for z in (4.62, 4.98):
            seilring((x, 0, z - .40), .33, "garn", .030, 3) if z < 4.7 else None
    rundholz((-6.1, -.02, 4.98), (6.15, 0, 5.02), .24, .21, "trunk", 10, biege=-.055, seed=2, n=6, ast=3)
    for q in (-1, 1):   # Seilbund über Kreuz
        for s in (-1, 1):
            strang([(q * 5.2 + .40 * math.cos(a), .40 * math.sin(a), 4.98 + s * .28 * math.cos(a)) for a in np.linspace(0, 6.283, 13)[:-1]], .035, "garn", 5, closed=True)
        strang([(q * 1.75, -.05, 4.80), (q * 1.70, -.10, 4.25)], .022, "iron", 5), strang([(q * 1.75, .05, 4.80), (q * 1.70, .06, 4.25)], .022, "iron", 5)
        with lage((q * 4.4, -.32, 4.5)):   # Laterne am Haken
            strang([(0, .20, .32), (0, .02, .36), (0, 0, .22)], .020, "iron", 5, sm=2), drehteil([(.05, .24), (.15, .15), (.16, .12), (.12, .12)], "iron", 10, ton=.4), drehteil([(.10, -.14), (.12, -.10), (.12, .10), (.10, .13)], "lamp", 10), drehteil([(0, -.20), (.13, -.19), (.13, -.14), (.05, -.13)], "iron", 10)
            for a in (.785, 2.356, 3.927, 5.498):
                strang([(.13 * math.cos(a), .13 * math.sin(a), -.15), (.13 * math.cos(a), .13 * math.sin(a), .13)], .010, "iron", 4)
    for i, (z, l, r, m) in enumerate(((4.22, -2.30, 2.22, "post"), (3.90, -2.24, 2.34, "cream"), (3.58, -2.36, 2.26, "post"))):
        brett((l, -.02, z), (r, -.02, z + .015), .305, .07, m, up=(0, -1, 0), n=3, bogen=.010, biss=[(.97, -1, .13)] if i == 2 else ([(.02, 1, .10)] if i == 0 else None), schief=(.01 * i, .02), ton=.5)
    for q in (-1.7, 1.7):
        brett((q, .045, 3.42), (q, .045, 4.38), .13, .05, "rail", up=(0, 1, 0))
        for z in (3.58, 3.90, 4.22):
            schraube((q + .03, -.058, z), (0, -1, 0), .024, "nagel", "iron")
    for b in (False, True):
        text("KEIN VERSTECK", (0, .076 if b else -.064, 3.91), .56, "ink", .012, back=b, rot=.0)
    return ao(A.part(), 1.0)


def werkstatt():
    """Scheune als Garage: Bretterwände auf Feldstein, halb offenes Tor, drinnen Werkbank und Lochwand"""
    A = Asset("werkstatt")
    W, D, H = 8.0, 6.0, 4.4
    C = (0, 1.0, 0)
    nah = DET[0] >= 1
    klotz((0, .95, .02), (8.5, 6.5, .5), "concrete", None, .05, ton=.4)
    for s, l in seiten(W, D, C).items():
        with l:
            b = (W if s in ("vorn", "hinten") else D) / 2
            sockel(-b, b, .22, .72, 0, "feldstein", .06, .7, seed=len(s)) if s != "vorn" else None
            R, x = rs("wand", s), -b
            frei = [(-2.1, 2.1, .2, 3.5)] if s == "vorn" else [(-1.6, -.4, 1.75, 2.95), (.7, 1.9, 1.75, 2.95)] if s in ("links", "rechts") else []
            netz_ = [(-b, .2, -2.1, H), (2.1, .2, b, H), (-2.1, 3.5, 2.1, H)] if s == "vorn" else [(-b, .2, b, H)]
            for a, z0, c, z1 in netz_:
                fertig([(a, .03, z0), (c, .03, z0), (c, .03, z1), (a, .03, z1)], [(0, 1, 2, 3)], "dunkel" if nah else "plank", ton=.4)
            while nah and x < b - .02:   # Deckelschalung: breite Bretter, schmale Leisten über den Fugen
                w = min(R.uniform(.30, .44), b - x)
                w = b - x if b - x - w < .2 else w
                z0 = .24 if s == "vorn" else .68
                st = [(z0, H - .05 + R.uniform(-.03, .03))]
                for a, c, u, o in frei:
                    if x + w > a + .02 and x < c - .02:
                        st = [(z0, u), (o, st[0][1])] if u > z0 + .1 else [(o, st[0][1])]
                for u, o in st:
                    relief((x + w / 2, -.005, (u + o) / 2), (w - .012, .05, o - u), "plank2" if R.uniform() < .24 else "plank", .008, R.uniform(-.004, .004), ton=R.uniform(0, 1))
                    if R.uniform() < .8:
                        relief((x + w, -.035, (u + o) / 2), (.065, .04, o - u), "plank", .008, ton=R.uniform(0, 1)) if x + w < b - .05 else None
                x += w
            for q in (-1, 1):
                relief((q * (b - .08), -.05, (H + .25) / 2), (.22, .09, H - .25), "rail", .016, ton=.5)
            relief((0, -.05, H - .10), (b * 2, .10, .22), "rail", .016)
            if s in ("links", "rechts"):
                for x in (-1.0, 1.3):
                    fenster(x, 2.35, 1.2, 1.2, "post", "rail", s == "links" and x > 0, fasche="rail", tief=.05, vorhang=None, sprossen=(1, 1), schief=.03)
    # Innenraum hinter dem Tor
    with lage((0, -1.95, 0)):
        for x0, x1, y0, y1 in ((-2.1, 2.1, 1.7, 1.7), (-2.1, -2.1, 0, 1.7), (2.1, 2.1, 1.7, 0)):
            fertig([(x0, y0, .26), (x1, y1, .26), (x1, y1, 3.5), (x0, y0, 3.5)], [(0, 1, 2, 3)], "holzgrau", ton=.2)
        fertig([(-2.1, 0, 3.5), (2.1, 0, 3.5), (2.1, 1.7, 3.5), (-2.1, 1.7, 3.5)], [(3, 2, 1, 0)], "dunkel"), fertig([(-2.1, 0, .275), (2.1, 0, .275), (2.1, 1.7, .275), (-2.1, 1.7, .275)], [(0, 1, 2, 3)], "concrete", ton=.3)
        klotz((.55, 1.25, 1.12), (2.8, .72, .10), "plank2", None, .014), klotz((-.65, 1.25, .68), (.13, .6, .8), "rail"), klotz((1.75, 1.25, .68), (.13, .6, .8), "rail"), klotz((.55, 1.3, .52), (2.4, .5, .06), "plank")
        klotz((.55, 1.62, 2.05), (2.5, .05, 1.1), "cream", None, .008)
        for x, h, m in ((-.4, .55, "red"), (-.05, .42, "steel"), (.3, .62, "chrome"), (.7, .48, "steel"), (1.1, .60, "red"), (1.5, .40, "chrome")):   # Werkzeug an der Lochwand
            strang([(x, 1.55, 2.42), (x, 1.55, 2.42 - h * .6)], .024, m, 6), klotz((x, 1.55, 2.42 - h * .8), (.10, .05, h * .35), "rail" if m == "red" else "red", None, .012), klotz((x, 1.55, 2.42), (.18, .05, .09), "iron", None, .012)
        klotz((1.3, 1.15, 1.32), (.42, .28, .30), "blue", None, .025), strang([(1.14, 1.15, 1.5), (1.2, 1.15, 1.6), (1.4, 1.15, 1.6), (1.46, 1.15, 1.5)], .015, "iron", 5, sm=2), drehteil([(.09, 0), (.10, .02), (.10, .26), (.08, .30), (0, .30)], "red", 12, (.15, 1.2, 1.17))
        with lage((.75, 1.05, 1.17)):
            klotz((0, 0, .10), (.16, .30, .20), "iron", None, .02), klotz((0, -.20, .14), (.20, .06, .14), "iron", None, .012), strang([(-.14, -.27, .10), (.14, -.27, .10)], .012, "chrome", 5)
        strang([(-1.0, .3, 3.5), (-1.0, .3, 2.85)], .010, "dark", 4), drehteil([(.05, 2.86), (.22, 2.72), (.23, 2.70), (.04, 2.80)], "blue", 14, (-1.0, .3, 0)), eik((-1.0, .3, 2.74), (.07, .07, .08), "lamp", 8, 5)
    # Torflügel: links offen vor der Wand, rechts angelehnt
    for q, x, r in ((-1, -3.05, 0), (1, 1.62, -.0)):
        with lage((x, -2.13 - (.02 if q > 0 else 0), .28), A=_R((0, .012 * q, 0))):
            w = 1.86 if q < 0 else 1.05
            for i in range(6 if q < 0 else 3):
                n = 6 if q < 0 else 3
                relief((-w / 2 + w * (i + .5) / n, 0, 1.58), (w / n - .012, .07, 3.12 + rnd.uniform(-.03, .03)), "bank2", .010, ton=rnd.uniform(.35, .65))
            for z in (.35, 1.58, 2.80):
                relief((0, -.05, z), (w - .04, .06, .19), "cream", .012, ton=.5)
            if q < 0:
                for a, b_ in ((.42, 1.5), (1.66, 2.72)):
                    balken((-w / 2 + .1, a), (w / 2 - .1, b_), .15, .06, "cream", -.045)
            for z in (.35, 2.80):
                relief((-q * (w / 2 - .30) * -1, -.09, z), (.62, .03, .07), "iron", .006)
            relief((q * -(w / 2 - .12), -.10, 1.5), (.05, .07, .34), "iron", .012)
    strang([(-4.05, -2.24, 3.52), (2.35, -2.24, 3.50)], 1, "iron", flach=(.09, .03), up=(0, -1, 0))
    for x in (-3.7, -2.4, 1.3, 1.95):
        drehteil([(0, -.03), (.08, -.03), (.08, .03), (0, .03)], "steel", 12, (x, -2.28, 3.56), (0, 1, 0))
    # Dach: Pfannen, das First hängt durch, zwei Reihen in fremder Farbe
    for q, y in (("vorn", -2.0), ("hinten", 4.0)):
        with lage((0, y, 0), WAND[q]):
            giebel(-4.05, 4.05, 4.38, 6.80, "plank", art="schalung", seed=len(q), y=-.02)
            if q == "vorn":
                relief((0, -.10, 5.45), (1.05, .08, 1.0), "bank2", .014), relief((0, -.14, 5.45), (1.2, .06, .13), "cream", .012, .75), relief((0, -.14, 5.45), (1.2, .06, .13), "cream", .012, -.75), brett((0, .3, 6.42), (0, -.95, 6.46), .15, .17, "rail", up=(1, 0, 0)), strang([(0, -.88, 6.36), (0, -.88, 5.85), (.06, -.88, 5.76), (0, -.88, 5.68), (-.07, -.88, 5.76)], .018, "iron", 5)
    satteldach(8.2, 6.2, 4.42, 2.45, "dachblau", (0, 1), (.50, .42), 0, "pfanne", 11, 2, .17, .46, .40)
    kamin(2.5, 2.4, 5.0, 7.6, .55, "ziegel", 1, .05)
    tafelbrett("WERKSTATT", .1, 4.05, 3.9, .80, .50, "mail", -2.24, .022, "ink", 2, None)
    # Davor: Reifenstapel, Fass, angefangenes Projekt
    for i, (dx, dy) in enumerate(((0, 0), (.05, -.03), (-.04, .04))):
        with lage((-3.35 + dx, -2.95 + dy, .16 + i * .27), A=_R((.03 * (i == 2), 0, i * .7))):
            drehteil([(.20, -.10), (.23, -.13), (.36, -.13), (.42, -.09), (.43, 0), (.42, .09), (.36, .13), (.23, .13), (.20, .10)], "tire", 20, zu=True, crease=35, ton=.5)
    with lage((3.35, -2.75, .0), .12):
        for x in (-.55, .55):
            brett((x, -.32, 0), (x, -.03, .78), .09, .06, "rail", up=(1, 0, 0)), brett((x, .32, 0), (x, .03, .78), .09, .06, "rail", up=(1, 0, 0))
        brett((-.80, 0, .82), (.80, 0, .82), .15, .10, "plank2"), brett((-1.0, -.05, .90), (1.05, .04, .92), .26, .04, "holzhell", biss=[(.93, 1, .10), (.86, 1, .08)]), klotz((.2, 0, .99), (.34, .11, .09), "red", (0, 0, .2), .02)
    spaene(8, .8, seed=9) if False else None
    return ao(A.part(), 1.6)


def schiefhaus():
    """Drei Geschosse aus drei Abbruchhäusern übereinander. Gegen das Umfallen: Stützen, Gurt, Zuversicht"""
    A = Asset("schiefhaus")
    nah = DET[0] >= 1
    # Erdgeschoss: Putz auf Feldstein, Tür mittig
    with lage((0, 0, 0), A=_R((0, .045, 0))):
        for s, l in seiten(5.0, 4.25).items():
            with l:
                b = 2.5 if s in ("vorn", "hinten") else 2.125
                lo = {"vorn": [(0, 1.05, 1.15, 2.05), (-1.65, 1.45, .8, .95), (1.65, 1.45, .8, .95)], "links": [(0, 1.5, 1.0, 1.0)], "rechts": [(-.6, 1.5, 1.0, 1.0)], "hinten": [(.9, 1.5, 1.0, 1.0)]}[s]
                wand(-b, b, .0, 2.45, "putzsand", lo, seed=len(s)), sockel(-b, b, -.25, .30, 0, "feldstein", .09, .62, seed=len(s))
                for x, z, w, h in lo:
                    if h > 2:
                        tuer(x, .03, w, h, "bank2", "rail", "bretter", griff_="chrome")
                    else:
                        fenster(x, z, w, h, "post", "rail", x > 1, "blue" if s == "vorn" else None, x < -1 and s == "vorn", "rail", art="brett", schief=.06 if x > 1 else 0)
                for q in (-1, 1):
                    ecksteine(q * b, .30, 2.4, "ziegel", .36, seed=len(s) + q, s=-q, breit=(.42, .28))
    klotz((0, 0, 2.50), (5.5, 4.75, .22), "rail", (0, .02, 0), .03, ton=.4)
    # Mittelgeschoss: Fachwerk in Rosa, nach links gekippt, Kiste als Erker
    with lage((-.25, 0, 2.62), A=_R((0, -.088, .03))):
        for s, l in seiten(4.4, 3.75).items():
            with l:
                b = 2.2 if s in ("vorn", "hinten") else 1.875
                lo = {"vorn": [(-1.05, 1.15, 1.0, 1.2), (1.05, 1.15, 1.0, 1.2)], "links": [(.2, 1.15, .9, 1.1)], "rechts": [(0, 1.15, .9, 1.1)], "hinten": [(0, 1.15, 1.0, 1.1)]}[s]
                wand(-b, b, 0, 2.2, "putzrose", lo, seed=4 + len(s), tief=.14)
                for x in (-b + .09, 0 if s == "vorn" else None, b - .09):
                    balken((x, .05), (x, 2.15), .17, .10) if x is not None else None
                balken((-b, 2.10), (b, 2.10), .18, .11), balken((-b, .10), (b, .10), .18, .11)
                if nah and s in ("links", "rechts"):
                    balken((-b + .12, .2), (-.5, 2.0), .13, .09)
                for x, z, w, h in lo:
                    fenster(x, z, w, h, "post", "rail", x < 0 and s == "vorn", None, x > 0 and s == "vorn", "rail", tief=.14, schief=-.05 if x > 0 else 0)
        if nah:   # Bretterflicken über dem grössten Riss
            for i in range(3):
                brett((-.42 + .02 * i, -1.99, .55 + i * .21), (.40, -1.99, .62 + i * .20), .17, .035, ("holzhell", "plank2")[i % 2], up=(0, -1, 0), fase=.007)
    klotz((.05, 0, 4.95), (4.85, 4.2, .20), "rail", (0, .015, .03), .03, ton=.4)
    # Obergeschoss: Schalung in Mint, nach rechts gekippt
    with lage((.32, 0, 5.05), A=_R((0, .10, -.04))):
        for s, l in seiten(3.4, 2.9).items():
            with l:
                b = 1.7 if s in ("vorn", "hinten") else 1.45
                fertig([(-b, .02, 0), (b, .02, 0), (b, .02, 1.95), (-b, .02, 1.95)], [(0, 1, 2, 3)], "mint", ton=.4)
                loch = s != "hinten"
                for i in range(8 if nah else 0):   # Stülpschalung waagrecht
                    z = .13 + i * .245
                    for x0, x1 in (((-b, -.52), (.52, b)) if loch and .45 < z < 1.65 else ((-b, b),)):
                        relief(((x0 + x1) / 2, -.03, z), (x1 - x0, .05, .235), "mint", .010, rnd.uniform(-.005, .005), ton=rnd.uniform(.3, .75))
                for q in (-1, 1):
                    relief((q * (b - .06), -.06, .97), (.16, .08, 1.94), "cream", .012)
                if loch:
                    fenster(0, 1.05, 1.0, 1.15, "post", "cream", s == "vorn", fasche="cream", tief=.03, vorhang="paper" if s != "links" else None)
        for q, y in (("vorn", -1.45), ("hinten", 1.45)):
            with lage((0, y, 0), WAND[q]):
                giebel(-1.78, 1.78, 1.93, 3.62, "cream", .1, art="schalung", seed=len(q), y=-.03)
        satteldach(3.5, 3.0, 1.98, 1.72, "dachrot", (0, 0), (.40, .34), .10, "biber", 21, 2, .12, .40, .34)
        kamin(-.95, .5, 2.3, 4.15, .46, "ziegel", 1, -.13)
    # Stützen, Umreifung, Regenrohr, Leiter
    rundholz((3.35, -1.35, -.2), (2.28, -1.45, 4.86), .13, .11, "trunk", 9, seed=1, ast=2), rundholz((-3.55, .8, -.2), (-2.35, .75, 4.84), .14, .11, "trunk", 9, seed=2, ast=2), rundholz((-3.4, -1.3, -.2), (-2.6, -1.3, 2.45), .11, .10, "trunk", 8, seed=3)
    for x, y in ((3.37, -1.35), (-3.57, .8), (-3.42, -1.3)):
        klotz((x, y, .02), (.62, .5, .13), "plank2", (0, 0, .2), .018)
    P = [(-2.52, -2.0, 3.55), (0, -2.12, 3.50), (2.02, -2.0, 3.45), (2.12, 0, 3.45), (2.02, 1.98, 3.45), (0, 2.08, 3.50), (-2.52, 1.96, 3.55), (-2.60, 0, 3.55)]
    strang(P, 1, "belt", flach=(.13, .02), up=lambda p: (p[0] / 2.3, p[1] / 1.9, 0), closed=True, sm=2), schnalle_((.0, -2.17, 3.50), .36, FRONT)
    for q in (-.2, .2):
        brett((1.95 + q, -2.75, -.05), (1.55 + q, -2.30, 2.55), .06, .05, "holzhell", up=(1, 0, 0), ton=.5)
    for i in range(7 if nah else 3):
        t = (i + .8) / (7.4 if nah else 3.2)
        brett((1.95 - .40 * t - .22, -2.75 + .45 * t, 2.6 * t), (1.95 - .40 * t + .22, -2.75 + .45 * t, 2.6 * t), .05, .035, "holzhell", up=(0, -1, 0))
    # Briefkasten und Fussmatte
    with lage((-1.05, -2.55, 0), .2):
        rundholz((0, 0, -.15), (0, 0, .95), .05, .045, "trunk", 7, enden=""), drehteil([(.14, -.20), (.14, .20)], "blue", 12, (0, 0, 1.08), (0, 1, 0)), klotz((0, 0, 1.0), (.28, .40, .16), "blue", None, .01), drehteil([(0, 0), (.145, 0), (.145, .012)], "navy", 12, (0, -.21, 1.08), (0, 1, 0)), klotz((.16, .05, 1.16), (.015, .04, .18), "red")
    klotz((0, -2.95, .03), (.95, .55, .04), "straw", (0, 0, .05), .01)
    return ao(A.part(), 1.6)


def grosstresor():
    """Viel zu gross für sehr wenig Geld. Tür aus einem kleineren Tresor, passt fast"""
    A = Asset("grosstresor")
    nah = DET[0] >= 1
    for q in (-1, 1):
        klotz((q * 2.9, 0, 2.45), (.56, 4.6, 4.9), "steel", None, .07, ton=.5)
        for y in (-1.6, 0, 1.6):   # aufgenietete Bänder aussen
            klotz((q * 3.20, y, 2.45), (.08, .34, 4.7), "iron", None, .016, ton=.55)
            for z in np.linspace(.35, 4.55, 6 if nah else 0):
                schraube((q * 3.245, y, z), (q, 0, 0), .055, "rund")
        klotz((q * 2.56, -2.12, 2.4), (.16, .22, 4.4), "chrome", None, .02, ton=.4)
        for y in (-1.8, 1.8):
            drehteil([(.34, -.28), (.36, -.20), (.24, -.02), (.24, .10)], "iron", 14, (q * 2.6, y, .05))
    klotz((0, 2.15, 2.45), (6.0, .44, 4.9), "steel", None, .06), klotz((0, 0, 4.92), (6.5, 4.9, .52), "steel", None, .08, ton=.55), klotz((0, 0, .09), (5.5, 4.4, .20), "iron", None, .02, ton=.3)
    klotz((0, -2.36, 4.92), (6.1, .12, .40), "red", None, .025, ton=.5), text("ERSPARTES", (0, -2.425, 4.92), .36, "mail", .012), klotz((0, -2.12, 4.58), (5.1, .2, .16), "chrome", None, .02, ton=.4)
    for x in np.linspace(-2.75, 2.75, 2 if not nah else 6):
        schraube((x, -2.43, 4.92), (0, -1, 0), .05) if abs(x) > 1.7 else None
    for x in (-1.9, 1.9):   # Zugösen vom Kran
        strang([(x + .22 * math.cos(a), 0, 5.17 + .26 * math.sin(a)) for a in np.linspace(0, math.pi, 7)], .05, "iron", 7)
    # Schliessfächer an der Rückwand, eines steht offen, eines ist ein Vorhängeschloss ohne Fach
    R = rs("fach")
    for i in range(6):
        for j in range(4):
            x, z = -2.05 + i * .82, 1.15 + j * .86
            if nah:
                if (i, j) == (4, 1):
                    relief((x, 1.93, z), (.74, .04, .78), "black", 0), klotz((x - .37, 1.62, z), (.05, .60, .74), "steel", (0, 0, .15), .012)
                    continue
                relief((x, 1.92, z), (.76, .09, .80), "steel", .022, ton=R.uniform(.3, .75)), relief((x, 1.885, z), (.60, .05, .64), ("blue", "red", "steel")[R.choice((0, 2, 2, 2, 1))], .012, ton=.5), drehteil([(.055, 0), (.055, .05), (.03, .06), (0, .06)], "chrome", 9, (x + .20, 1.86, z), (0, -1, 0))
            elif j % 2 == 0 and i % 2 == 0:
                relief((x + .4, 1.92, z + .43), (1.58, .09, 1.66), "steel", 0, ton=.4 + .1 * (i % 4))
    relief((0, 1.90, .62), (5.0, .10, .22), "iron", .02)
    A.part("body")
    T = np.array((-2.9, -2.3, 2.4))
    with lage(T):   # Tür: Blatt mit Stufen, Riegel, Speichenrad
        klotz((1.5, .02, 0), (3.0, .34, 4.5), "steel", None, .06, ton=.5), klotz((1.5, .24, 0), (2.7, .14, 4.2), "iron", None, .03, ton=.6), klotz((1.5, -.19, 0), (2.62, .10, 4.1), "steel", None, .05, ton=.62), klotz((1.5, -.26, 0), (2.1, .07, 3.5), "red", None, .045, ton=.5)
        for z in (-1.6, 0, 1.6):
            klotz((.10, -.20, z), (.62, .18, .36), "iron", None, .04, ton=.6), drehteil([(.13, -.24), (.14, -.21), (.14, .21), (.13, .24), (0, .24)], "chrome", 12, (-.10, -.12, z), ton=.5)
            drehteil([(.085, 0), (.085, .22), (.065, .25), (0, .25)], "chrome", 10, (2.95, .22, z), (1, 0, 0), ton=.6)
        for x, z in ((.62, -1.9), (.62, 1.9), (2.38, -1.9), (2.38, 1.9), (.35, 0), (2.68, 0)):
            schraube((x, -.245, z), (0, -1, 0), .055)
        drehteil([(.44, -.29), (.46, -.33), (.36, -.38), (.18, -.40), (.16, -.52), (.10, -.56), (0, -.57)], "chrome", 24, (1.5, 0, 0), (0, 1, 0), crease=30, ton=.5)
        drehteil([(.80 + .065 * math.cos(b), -.48 + .065 * math.sin(b)) for b in np.linspace(0, 6.283, 9)[:-1]], "chrome", 30, (1.5, 0, 0), (0, 1, 0), zu=True, crease=80, ton=.6)
        for i in range(5):
            a = i * 1.2566 + .3
            d = np.array((math.cos(a), 0, math.sin(a)))
            strang([np.array((1.5, -.48, 0)) + d * .12, np.array((1.5, -.48, 0)) + d * 1.02], [.05, .042], "chrome", 8, ende="plan"), drehteil([(.045, 0), (.075, .03), (.08, .14), (.05, .20), (0, .21)], "red", 10, np.array((1.5, -.48, 0)) + d * .98, d)
        zahnzeichen((1.5, -.30, 1.46), .22, "steel", "tooth")
        klotz((1.5, -.31, -1.42), (.92, .04, .34), "mail", None, .01), text("PASST FAST", (1.5, -.335, -1.42), .125, "ink", .006)
    A.part("tuer", (-2.9, -2.3, 2.4), "body")
    return ao(A, 1.6)


def kartenbrett():
    """Planungstafel: Karte, Fäden, Fotos, sehr wenig Gewissheit"""
    A = Asset("kartenbrett")
    for q in (-1, 1):
        rundholz((q * 1.52, .05, -.25), (q * 1.46, .05, 2.62), .095, .08, "trunk", 9, enden="", seed=q + 2, ast=1), nagespitze((q * 1.46, .05, 2.61), .085, .24, seg=9)
        brett((q * 1.5, .75, 0), (q * 1.48, .10, 1.5), .09, .06, "rail", up=(1, 0, 0))
    for i in range(6):
        brett((-1.56 - rnd.uniform(0, .05), -.05, .98 + i * .285), (1.56 + rnd.uniform(0, .05), -.05, .98 + i * .285 + rnd.uniform(-.01, .01)), .272, .05, ("plank", "plank2")[i % 2], up=(0, -1, 0), biss=[(.97, 1, .10)] if i == 5 else None)
    with lage((0, -.085, 0)):
        brett((-1.33, 0, 1.68), (1.12, -.004, 1.70), 1.24, .008, "paper", up=(0, -1, 0), n=5, bogen=.012, fase=0, ton=.5)
        strang([(-1.06, -.022, 1.26), (-.62, -.022, 1.88), (.02, -.022, 1.50), (.52, -.022, 1.98), (.92, -.022, 1.72)], .016, "red", 5, sm=3)
        for x, z, w, h, m in ((-.9, 1.98, .42, .24, "leaf2"), (.25, 1.24, .60, .20, "blue"), (.72, 1.32, .26, .22, "sand"), (-.35, 1.32, .30, .16, "leaf")):   # gemalte Felder auf der Karte
            relief((x, -.012, z), (w, .010, h), m, .002, rnd.uniform(-.2, .2))
        for x, z, m in ((-1.06, 1.26, "bank2"), (.92, 1.72, "red"), (.02, 1.50, "blue"), (.52, 1.98, "hat")):
            drehteil([(0, -.05), (.030, -.045), (.030, -.03), (.014, -.02), (.010, 0)][::-1], m, 9, (x, -.012, z), (0, 1, 0))
        for x, z, r, m in ((1.30, 2.12, .10, "navy"), (1.34, 1.62, -.08, "sand"), (1.28, 1.14, .05, "mint")):   # Fotos mit Faden
            relief((x, -.010, z), (.30, .012, .36), "white", .002, r), relief((x, -.017, z + .03), (.24, .008, .23), m, 0, r), strang([(x, -.02, z + .15), (.52, -.03, 1.98)], .004, "red", 3) if DET[0] >= 1 else None
        text("PLAN B", (-.72, -.020, 2.20), .16, "ink", .006, rot=.03)
        relief((-1.36, -.02, 2.30), (.36, .012, .30), "mail", .002, -.12), text("A?", (-1.36, -.032, 2.30), .17, "red", .005, rot=-.12)
    return ao(A.part(), .8)


def statue():
    """Denkmal für den ersten gelungenen Überfall. Bronze, Moos und eine Münze, die niemand herunternehmen darf"""
    A = Asset("statue")
    klotz((0, 0, .18), (3.0, 3.0, .50), "feldstein", None, .06, ton=.35)
    for s, l in seiten(2.55, 2.55).items():
        with l:
            for i in range(3):
                for j in range(2):
                    w = 2.55 / 3
                    relief((-1.275 + w * (i + .5) + (.12 if j else 0) * (i != 2), -.02, .66 + j * .44), (w - .02, .10, .42), "feldstein", .035, ton=rnd.uniform(.3, .85))
    klotz((0, 0, .90), (2.5, 2.5, .95), "feldstein", None, 0, ton=.2), klotz((0, 0, 1.44), (2.85, 2.85, .18), "concrete", None, .04, ton=.6), klotz((0, .05, 1.56), (2.2, 2.2, .14), "iron", None, .03, ton=.6)
    klotz((0, -1.33, 1.0), (1.75, .06, .62), "chrome", None, .015), text("UNSER ERSTER", (0, -1.367, 1.13), .20, "ink", .008), text("DOLLAR", (0, -1.367, .88), .24, "ink", .008)
    with lage((0, .1, 1.60)):
        s = 2.35
        f = biberform(s)
        f = f.u(rohr([np.array(p) * s for p in ((-.30, .0, .56), (-.46, -.10, .78), (-.42, -.16, 1.12), (-.38, -.16, 1.34))], [.10 * s, .085 * s, .075 * s, .06 * s], .05), .10).u(rohr([np.array(p) * s for p in ((.30, 0, .56), (.44, -.12, .42), (.30, -.27, .36))], [.10 * s, .085 * s, .075 * s], .05), .10)
        f = f.u(ei(np.array((-.38, -.17, 1.40)) * s, np.array((.10, .085, .085)) * s), .06)
        plastik(f.disp(lambda P: F(.018) * rausch(P, 6, 1), .02), "steel", .070, 3000, ab=.10, ton=lambda P, N: .45 + .25 * rausch(P, 1.2, 3)), bibergesicht(s, ("steel", "iron"), "chrome", "iron", lid="steel"), paddel((0, .62, .10), 1.35, 1.05, .22, "iron", .03, .22)
        helm_((0, .02, 1.10 * s), s * 1.10, math.pi, -.04, "steel")
        for q in (-1, 1):   # Latzhose in Bronze: Träger und Knöpfe
            strang([np.array(p) * s for p in ((q * .17, -.33, .30), (q * .18, -.335, .46), (q * .20, -.27, .60), (q * .21, -.05, .70))], 1, "iron", flach=(.15, .03), up=lambda p: (p[0] * .5, p[1], .2), sm=2), schraube(tuple(np.array((q * .18, -.345, .46)) * s + (0, -.03, 0)), (0, -1, 0), .07, "rund")
        with lage(np.array((-.38, -.19, 1.55)) * s, A=_R((0, .25, .15))):   # Die Münze
            drehteil([(0, -.05), (.30, -.05), (.32, -.07), (.37, -.07), (.38, -.04), (.38, .04), (.37, .07), (.32, .07), (.30, .05), (0, .05)], "gold", 26, axis=(0, 1, 0), ton=.5)
            for q in (-1, 1):
                blech([(q * .075 + a, b_) for a, b_ in ((-.06, .15), (.06, .15), (.06, -.10), (.04, -.15), (-.04, -.15), (-.06, -.10))], 1, -.085, .085, "gold", .012)
    return ao(A.part(), 1.2)


def biberbau():
    """Der Bau: ein Burghügel aus Ästen, in dem jemand sehr stolz wohnt"""
    A = Asset("biberbau")
    nah = DET[0] >= 1
    prof = lambda z: 4.55 * (1 - max(0, min(.999, z / 3.75)) ** 1.9) ** .62 + .25   # Halbmesser je Höhe: unten steil, oben Kuppel
    plastik(ei((0, 0, -.4), (4.35, 4.35, 3.95)).i(eben((0, 0, -.3), (0, 0, -1)), .1).disp(lambda P: F(.12) * rausch(P, .9, 3), .2), "dunkel", .36, 460, ab=.04, ton=.6)
    R, z, k = rs("bau"), .10, 0
    dz = .37 if nah else .62
    while z < 3.55:   # Ring um Ring geflochten: Stämme liegen tangential, jeder kreuzt den nächsten
        r = prof(z)
        n = max(5, int(round(6.283 * r / (1.42 if nah else 2.3))))
        for i in range(n):
            a = (i + .5 * (k % 2) + R.uniform(-.18, .18)) * 6.283185 / n
            c, s_ = math.cos(a), math.sin(a)
            if s_ < -.90 and z < 2.7:   # Eingang frei
                continue
            L, q = R.uniform(.95, 1.45) * (1 if nah else 1.4), R.uniform(.15, .25) * (1 if nah else 1.35)
            t = np.array((-s_, c, R.uniform(-.24, .24) + (.10 if (i + k) % 2 else -.10)))
            t, p = t / np.linalg.norm(t), np.array(((r + R.uniform(-.10, .12)) * c, (r + R.uniform(-.10, .12)) * s_, z + R.uniform(-.06, .06)))
            rundholz(p - t * L + np.array((c, s_, 0)) * -.18, p + t * L + np.array((c, s_, 0)) * -.02, q, q * R.uniform(.7, .9), ("trunk", "trunk", "holzgrau", "birke", "rail")[R.randint(5)], 8 if nah else 5, enden="bite" if nah or i % 2 else "", seed=i + k * 31, n=2, ast=int(R.uniform() < .3))
        z, k = z + dz * (1 - z * .075), k + 1
    for i in range(22 if nah else 10):   # Schopf: schräg gestellte Äste um die Spitze
        a = i * 6.283185 / (22 if nah else 10) + R.uniform(-.1, .1)
        d = np.array((math.cos(a), math.sin(a), 0))
        rundholz(d * R.uniform(1.6, 2.2) + (0, 0, 3.05), d * R.uniform(-.1, .35) + (0, 0, R.uniform(3.95, 4.35)), R.uniform(.12, .17), R.uniform(.07, .10), ("trunk", "holzgrau", "rail")[i % 3], 7 if nah else 5, enden="bite" if nah else "", seed=200 + i, n=1)
    for i in range(16 if nah else 7):   # Stützhölzer am Fuss, schräg angelehnt
        a = i * 6.283185 / (16 if nah else 7) + .35
        d = np.array((math.cos(a), math.sin(a), 0))
        if d[1] < -.80:
            continue
        rundholz(d * R.uniform(5.3, 5.6) + (0, 0, -.25), d * 4.1 + np.array((-d[1], d[0], 0)) * R.uniform(-.7, .7) + (0, 0, R.uniform(1.7, 2.4)), .19, .13, ("trunk", "birke")[i % 4 == 0], 8 if nah else 5, seed=300 + i, n=2, ast=1)
    for a, z in ((2.3, 2.6), (.8, 3.0), (-.35, 2.2), (3.6, 1.7), (1.5, 1.6)):   # Moos und Farn auf den Lagen
        d = np.array((math.cos(a), math.sin(a), 0)) * (prof(z) + .02) + (0, 0, z + .16)
        plastik(ei(tuple(d), (.55, .55, .17)).disp(lambda P, a=a: F(.06) * rausch(P, 6, a), .07), "leaf2", .11, 130, ab=.05), pflanze(tuple(d + (.1, 0, .12)), .34, "leaf", 10, None, int(a * 9), -.2)
    # Eingang: runde Tür in einem Rahmen aus gebogenem Stamm
    with lage((0, -4.42, 0)):
        klotz((0, .95, 1.2), (2.5, 1.6, 2.5), "dunkel", None, .3)
        P = [(-1.18, 0, -.1), (-1.26, 0, .9), (-1.12, 0, 1.85), (-.55, 0, 2.48), (.10, 0, 2.62), (.72, 0, 2.40), (1.18, 0, 1.75), (1.28, 0, .85), (1.16, 0, -.1)]
        strang(P, [.27, .24, .23, .22, .21, .22, .23, .25, .28], "trunk", 10, ende="plan", sm=2)
        pts = [(1.06 * math.cos(a), 1.32 + 1.06 * math.sin(a)) for a in np.linspace(-.35, math.pi + .35, 17)] + [(-1.0, .05), (1.0, .05)]
        blech(pts, 1, -.06, .08, "bank2", .02, ton=.5)
        for i in range(5 if nah else 0):
            relief((-.72 + i * .36, -.07, 1.24), (.022, .03, 2.1 - abs(i - 2) * .22), "dunkel", 0)
        for z in (.62, 1.86):
            blech([(-.98, z - .05), (.30, z - .04), (.45, z), (.30, z + .04), (-.98, z + .05)], 1, -.10, -.06, "iron", .008)
            for x in (-.8, -.4, 0):
                schraube((x, -.10, z), (0, -1, 0), .03, "rund")
        drehteil([(.10, 0), (.11, .03), (.05, .05), (.05, .10), (.11, .13), (.11, .19), (0, .21)], "chrome", 14, (.66, -.07, 1.22), (0, -1, 0)), drehteil([(.26, 0), (.30, .02), (.30, .05), (.24, .06)], "rail", 18, (0, -.06, 1.80), (0, -1, 0)), drehteil([(.24, .03), (0, .035)], "stube", 16, (0, -.06, 1.80), (0, -1, 0))
        for i in range(3):
            brett((-1.05 + i * .02, -.55 - i * .42, .06 - i * .03), (1.05, -.55 - i * .42, .06 - i * .03), .38, .08, ("plank", "plank2")[i % 2], biss=[(.94, -1, .09)] if i == 1 else None)
        tafelbrett("ZUHAUSE", .02, 3.05, 1.55, .42, .27, "mail", -.12, -.05, rand="rail")
        for q in (-.45, .5):
            strang([(q, -.05, 2.60), (q, -.12, 2.86)], .02, "garn", 5)
    for q, a in ((-1, -2.09), (1, -1.05)):   # runde Fenster unter Astgauben
        d = np.array((math.cos(a), math.sin(a), 0))
        with lage(d * 4.62 + (0, 0, 1.75), a + math.pi / 2):
            klotz((0, .5, 0), (1.2, 1.2, 1.2), "dunkel", None, .2)
            drehteil([(.46, -.20), (.60, -.24), (.66, -.12), (.62, .05), (.46, .05)], "rail", 18, axis=(0, 1, 0), zu=True, ton=.5), drehteil([(.48, .06), (0, .061)], "stube", 18, axis=(0, -1, 0)), relief((0, -.12, 0), (.07, .08, .96), "rail", .012), relief((0, -.12, 0), (.96, .08, .07), "rail", .012)
            for i in range(5 if nah else 2):
                t = (i - 2) if nah else (i * 4 - 2)
                rundholz((t * .30 - .1, -.55, .76 - abs(t) * .09), (t * .34, .85, 1.0 - abs(t) * .10), .10, .08, "trunk", 7, seed=i + q * 7)
    # Ofenrohr mit Hut, Fahne aus einer Socke
    strang([(1.35, .55, 2.6), (1.40, .55, 4.75)], .27, "steel", 14, ende="plan", ton=.45), drehteil([(.28, 4.15), (.32, 4.16), (.32, 4.26), (.28, 4.27)], "iron", 14, (1.38, .55, 0)), drehteil([(.52, 5.02), (.50, 5.06), (.10, 5.26), (0, 5.27)], "steel", 14, (1.40, .55, 0), ton=.4), drehteil([(0, 5.00), (.50, 5.015)][::-1], "dunkel", 14, (1.40, .55, 0))
    for a in (0, 2.09, 4.19):
        strang([(1.40 + .25 * math.cos(a), .55 + .25 * math.sin(a), 4.7), (1.40 + .30 * math.cos(a), .55 + .30 * math.sin(a), 5.08)], .018, "iron", 4)
    rundholz((-.6, .2, 3.2), (-.75, .2, 5.9), .06, .045, "trunk", 7, seed=77), strang([(-.72, .2, 5.72), (-.35, .16, 5.66), (-.02, .24, 5.6), (.10, .24, 5.32)], [.10, .11, .12, .08], "blue", 9, sm=2), strang([(-.70, .2, 5.72), (-.56, .18, 5.70)], [.115, .115], "mail", 9)
    return ao(A.part(), 1.4)


def glas():
    """Sparglas. Alle Teile bekommen im Spiel Glas als Material"""
    A = Asset("glas")
    drehteil([(0, .015), (.24, .0), (.32, .02), (.355, .08), (.36, .30), (.355, .62), (.33, .72), (.27, .79), (.262, .83), (.285, .845), (.285, .87), (.265, .88), (.262, .90), (.285, .91), (.285, .935), (.27, .95), (.24, .95), (.235, .82), (.30, .70), (.325, .60), (.325, .10), (.28, .05), (0, .045)], "glass", 28, crease=40, ton=.5)
    return ao(A.part())


def urkunde():
    A = Asset("urkunde")
    for q in (-1, 1):
        klotz((q * .60, 0, 0), (.12, .10, .98), "rail", None, .022, ton=.5), klotz((0, 0, q * .43), (1.10, .10, .12), "rail", None, .022, ton=.4)
        for r in (-1, 1):
            relief((q * .60, -.055, r * .43), (.13, .02, .13), "chrome", .006), schraube((q * .60, -.066, r * .43), (0, -1, 0), .022, "rund")
    klotz((0, .02, 0), (1.12, .04, .78), "paper", None, 0, ton=.6)
    text("PERFEKTE FLUCHT", (0, -.006, .21), .082, "ink", .006)
    for i, (x, w) in enumerate(((-.03, .78), (-.05, .74), (-.10, .62))):
        relief((x, -.003, .06 - i * .075), (w, .006, .022), "ink", 0)
    strang([(-.40, -.006, -.24), (-.33, -.006, -.18), (-.28, -.006, -.27), (-.18, -.006, -.20), (-.06, -.006, -.25)], .007, "ink", 4, sm=2)
    drehteil([(.11 * (1 + .10 * (i % 2)), 0) for i in range(1)] + [(.115, .015), (.09, .03), (.085, .022), (0, .022)], "red", 14, (.30, -.0, -.19), (0, -1, 0))
    for q in (-1, 1):
        blech([(.30 + q * .03 + a, b) for a, b in ((-.035, -.24), (.035, -.24), (.045, -.385), (0, -.355), (-.045, -.385))], 1, -.012, -.002, "red", .002)
    strang([(-.45, .02, .47), (0, .03, .66), (.45, .02, .47)], .008, "garn", 4)
    return ao(A.part(), ground=False)


def leine():
    """Wäscheleine: drei Warnwesten trocknen, eine Socke ist allein"""
    A = Asset("leine")
    for q in (-1, 1):
        rundholz((q * 2.72, 0, -.25), (q * 2.62, 0, 2.5), .115, .09, "trunk", 9, seed=q + 5, ast=2), rundholz((q * 2.62, -.45, 2.30), (q * 2.62, .45, 2.33), .055, .05, "rail", 7, seed=q)
        seilring((q * 2.63, 0, 2.30), .095, "garn", .016, 3), strang([(q * 2.66, 0, 2.2), (q * 3.35, 0, .02)], .014, "garn", 4), klotz((q * 3.35, 0, .05), (.06, .06, .24), "rail", (0, q * .5, 0), .01)
    sag = lambda x: 2.32 - .26 * (1 - (x / 2.6) ** 2)
    strang([(x, 0, sag(x)) for x in np.linspace(-2.6, 2.6, 9)], .016, "garn", 5)
    nah = DET[0] >= 1
    for j, (x, r) in enumerate(((-1.55, .06), (-.15, -.05), (1.2, .08))):   # Weste als Stoffbahn: vorn und hinten, Armlöcher, Saum
        z = sag(x)
        nx, nz = (11, 7) if nah else (5, 3)
        for s in (-1, 1):
            U, T = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, nz))
            hb = .27 + .13 * np.clip(T * 3.2, 0, 1) + .03 * T
            falte = .035 * np.sin(U * 7 + j * 2 + s) * T + .02 * np.sin(U * 13 + j)* T
            X, Y, Z = x + U * hb + r * T * T * 2, s * (.012 + .055 * T * (1 - U * U)) + falte + .06 * r * T, z - .02 - .90 * T - .02 * np.cos(U * 6 + j) * T
            V = np.stack([X, Y, Z], -1).reshape(-1, 3)
            P = [(b * nx + a, b * nx + a + 1, b * nx + a + nx + 1, b * nx + a + nx) for b in range(nz - 1) for a in range(nx - 1)]
            aussen = [p if s > 0 else p[::-1] for p in P]
            fertig(V, aussen, "vest", crease=80, ton=.5), fertig(V - (0, s * .012, 0), [p[::-1] for p in aussen], "vestfutter", crease=80, ton=.4)
            for d in (.44, .72):   # Reflexstreifen
                u = np.linspace(-1, 1, nx)
                q = lambda t: np.stack([x + u * (.40 + .03 * t) + r * t * t * 2, s * (.030 + .055 * t * (1 - u * u)) + .035 * np.sin(u * 7 + j * 2 + s) * t + .02 * np.sin(u * 13 + j) * t + .06 * r * t, z - .02 - .90 * t - .02 * np.cos(u * 6 + j) * t], -1)
                V = np.concatenate([q(d), q(d + .085)])
                fertig(V, [(a, a + 1, a + nx + 1, a + nx) if s > 0 else (a + nx, a + nx + 1, a + 1, a) for a in range(nx - 1)], "reflect", crease=80, ton=.5)
        for s in (-.2, .2):
            klotz((x + s, 0, z + .025), (.045, .06, .16), "holzhell", (0, rnd.uniform(-.15, .15), 0), .008)
    z = sag(2.15)
    strang([(2.15, 0, z), (2.16, 0, z - .34), (2.12, .02, z - .46), (1.93, .02, z - .54)], [.080, .078, .095, .06], "blue", 9, sm=2), strang([(2.15, 0, z), (2.152, 0, z - .08)], .088, "mail", 9), klotz((2.15, 0, z + .03), (.045, .06, .16), "holzhell", None, .008)
    return ao(A.part(), .8)


def feuer():
    """Feuerstelle mit Dreibein und Topf"""
    A = Asset("feuer")
    for i in range(9):
        a = i * 6.283185 / 9
        with lage((math.cos(a) * .74, math.sin(a) * .74, .07), a):
            plastik(ei((0, 0, .02), (.17, .22, .15 + .03 * (i % 3))).disp(lambda P, i=i: F(.05) * rausch(P, 5, i), .05), "rock", .045, 90, ab=.03)
    plastik(ei((0, 0, .0), (.58, .58, .10)).disp(lambda P: F(.05) * rausch(P, 6, 2), .05), "dunkel", .07, 120, ab=.02)
    for i in range(5):
        a = i * 1.2566 + .2
        rundholz((math.cos(a) * .50, math.sin(a) * .50, .06), (math.cos(a) * -.08, math.sin(a) * -.08, .40), .075, .06, "trunk", 8, enden="bite", seed=i)
    for i in range(3):
        a = i * 2.0944 + .5
        strang([(math.cos(a) * .86, math.sin(a) * .86, .0), (math.cos(a) * -.05, math.sin(a) * -.05, 1.62)], .028, "iron", 6)
    seilring((0, 0, 1.50), .055, "garn", .016, 3)
    for i in range(6 if DET[0] >= 1 else 1):   # Kette
        z = 1.42 - i * .085
        strang([(0, 0, 1.45), (0, 0, .95)], .014, "iron", 4) if DET[0] < 1 else strang([(.022 * math.cos(b) * (i % 2 == 0), .022 * math.cos(b) * (i % 2), z + .05 * math.sin(b)) for b in np.linspace(0, 6.283, 7)[:-1]], .009, "iron", 4, closed=True)
    drehteil([(0, .46), (.20, .47), (.31, .56), (.345, .70), (.325, .84), (.345, .86), (.345, .89), (.30, .89), (.305, .80), (0, .80)], "iron", 20, crease=40, ton=.4), drehteil([(.31, .83), (0, .845)], "leaf", 18)
    strang([(-.34, 0, .84), (-.30, 0, 1.0), (0, 0, 1.06), (.30, 0, 1.0), (.34, 0, .84)], .014, "iron", 5, sm=2), strang([(.10, .05, .82), (.27, .14, 1.22)], [.022, .026], "holzhell", 6)
    return ao(A.part(), .6)


def sofa():
    """Vom Sperrmüll, federt noch, einmal zu viel"""
    A = Asset("sofa")
    wulst = lambda c, r, m, rot=0, d=.02, s=0: plastik(quader(c, np.array(r) * 2, min(r) * .8).disp(lambda P: F(d) * rausch(P, 3.2, s), d), m, .05, 300, ab=.10)
    klotz((0, .02, .27), (2.0, .90, .22), "plum", None, .05, ton=.4)
    wulst((-.50, .06, .47), (.50, .44, .13), "plum", s=1), wulst((.50, .08, .455), (.50, .44, .125), "plum", s=2)
    with lage((0, .0, 0)):
        wulst((-.50, -.36, .83), (.52, .17, .36), "plum", s=3), wulst((.52, -.36, .81), (.50, .17, .34), "plum", s=4)
        for x in (-.5, .5):
            for q in (-.18, .18):
                schraube((x + q, -.18, .88), (0, 1, 0), .028, "rund", "dark")
    for q in (-1, 1):
        plastik(rohr([(q * 1.08, -.42, .62), (q * 1.08, .46, .60)], [.17, .165], .05).u(quader((q * 1.08, .02, .36), (.27, .86, .50), .06), .06), "plum", .05, 320, ab=.12)
        drehteil([(0, 0), (.13, 0), (.14, .02)][::-1], "rail", 14, (q * 1.08, .475, .60), (0, 1, 0))
        for y in (-.34, .38):
            drehteil([(.035, 0), (.05, .06), (.06, .17), (0, .17)], "rail", 8, (q * .92, y, 0))
    with lage((-.42, -.10, .80), A=_R((.30, 0, .12))):
        plastik(ei((0, 0, 0), (.27, .10, .24)).u(quader((0, 0, 0), (.46, .10, .40), .05), .05), "bank2", .04, 260, ab=.08)
    relief((.55, .515, .42), (.30, .02, .22), "sack", .01, .12) if False else None
    strang([(.68 + .065 * math.cos(i * 1.05), .22 + .065 * math.sin(i * 1.05), .56 + i * .022) for i in range(22 if DET[0] >= 1 else 8)], .012, "chrome", 5, sm=1)
    drehteil([(.0, .0), (.10, .004), (.12, .0)], "dunkel", 12, (.68, .22, .585)), brett((.92, .60, .02), (.92, -.20, .02), .30, .05, "plank2")
    return ao(A.part(), .8)


VERSTECK = [(tor,), (werkstatt,), (schiefhaus,), (grosstresor,), (kartenbrett,), (statue,), (biberbau,), (glas,), (urkunde,), (leine,), (feuer,), (sofa,)]
