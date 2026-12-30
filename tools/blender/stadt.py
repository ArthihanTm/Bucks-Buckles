"""Downtown: krumme Häuser, Hochbank, Parkhaus, Waschsalon, Baustelle und Strassenmöbel. Vorderseite zeigt nach -y."""
from kit import *

def b(c, s, m, r=.18, seg=None, rot=None):
    """Dünne Leisten brauchen keine runden Ecken aus vielen Flächen"""
    return box(c, s, m, r=r, rot=rot, seg=seg or (1 if min(s) < .36 or sorted(s)[1] < .5 else 2))


def krumm(A, H, lean=.0, bauch=.05, kopf=.05, dreh=0.0):
    """Bauchige, leicht verdrehte Fassaden statt gerader Klötze. Unten bleibt alles auf der Grundfläche."""
    for p in A.parts:
        V = p["V"]
        t = np.clip(V[:, 2] / H, 0, 1.3)
        k = 1 + kopf * t ** 2 + bauch * np.sin(np.pi * np.clip(t, 0, 1))
        a = dreh * t
        x, y = V[:, 0] * k, V[:, 1] * k
        V[:, 0] = x * np.cos(a) - y * np.sin(a) + lean * t ** 1.6
        V[:, 1] = x * np.sin(a) + y * np.cos(a)
        p["pivot"].x += 0
    return A


def fenster(x, y, z, w, h, rahmen="mail", licht=False, laden=None, kasten=False, side=0):
    """Fenster mit dickem Rahmen. side: 0 vorn, 1 rechts, -1 links"""
    def q(c, s, m, r=.4, seg=None):
        if side:
            c, s = (side * -c[1], side * c[0], c[2]), (s[1], s[0], s[2])
        b(c, s, m, r, seg=seg)
    tilt = rnd.uniform(-.04, .04)
    q((x, y - .02, z), (w + .3, .26, h + .3), rahmen, .5)
    q((x, y - .13, z + tilt), (w, .12, h), "lamp" if licht else "glass", .5)
    q((x, y - .19, z), (.09, .08, h), rahmen, .5, 1), q((x, y - .19, z + h * .12), (w, .08, .09), rahmen, .5, 1)
    q((x, y - .24, z - h / 2 - .2), (w + .5, .42, .16), rahmen, .5)
    if laden:
        for s in (-1, 1):
            q((x + s * (w / 2 + .34), y - .06, z), (.42, .14, h + .12), laden, .4)
    if kasten:
        q((x, y - .42, z - h / 2 - .02), (w + .2, .36, .3), "plank2", .3)
        for i in range(4):
            c = (x + (i - 1.5) * w * .26, y - .45, z - h / 2 + .24)
            ell((side * -c[1], side * c[0], c[2]) if side else c, (.18, .16, .17), "leaf2" if i % 2 else "leaf3", lump=.3, nu=8, nv=6)
            if i % 2:
                ell((side * -c[1] - .05, side * c[0], c[2] + .16) if side else (c[0], c[1] - .05, c[2] + .16), (.08, .08, .08), "red", nu=7, nv=5)


def markise(x, y, z, w, a, c, tief=1.0):
    n = max(4, round(w / .5))
    for i in range(n):
        xx = x - w / 2 + (i + .5) * w / n
        loft([(xx, y, z + .55), (xx, y - tief * .55, z + .38), (xx, y - tief, z + .05), (xx, y - tief - .02, z - .16)], [w / n * .56] * 3 + [w / n * .5], a if i % 2 else c, seg=6, flat=(1, .16), ref=(1, 0, 0))


def dachkram(z, w, d):
    for _ in range(2):
        x, y = rnd.uniform(-w * .32, w * .32), rnd.uniform(-d * .1, d * .3)
        b((x, y, z + .75), (.8, .8, 1.5), "bank2", .2), b((x, y, z + 1.55), (1.0, 1.0, .2), "bank", .5), loft([(x, y, z + 1.6), (x + .05, y, z + 2.1)], [.18, .22], "red", seg=10)
    x = rnd.uniform(-w * .2, w * .2)
    loft([(x, 0, z), (x + .05, 0, z + 2.3)], .045, "steel", seg=6)
    for i in range(3):
        loft([(x - .6 + i * .1, 0, z + 1.5 + i * .3), (x + .65 - i * .1, 0, z + 1.55 + i * .3)], .03, "steel", seg=5)


def reklame(side, zeilen, bild=""):
    """Verblasste Wandreklame auf einer Seitenwand, 5,4 x 4,6 m. Der Putz platzt auch hier ab."""
    X = side * 4.42
    b((X, 0, 6.5), (.05, 5.5, 4.7), "werbtinte", .2, 1), b((X + side * .012, 0, 6.5), (.05, 5.2, 4.4), "werbhell", .2, 1)
    def fleck(y, z, w, h, m="werbtinte", r=.5):
        b((X + side * .03, side * y, z), (.05, w, h), m, r, 1)
    if bild == "zahn":     # zwei Nagezähne mit Glanz, das Gütezeichen der Innenstadt
        for s in (-1, 1):
            fleck(s * .56, 7.35, 1.14, 1.9), b((X + side * .045, side * s * .56, 7.35), (.05, .94, 1.7), "werbhell", .5, 1)
        fleck(0, 8.42, 2.9, .3)
    elif bild == "tresor":
        ell((X, 0, 7.45), (.075, 1.0, 1.0), "werbtinte", nu=20, nv=8), ell((X + side * .012, 0, 7.45), (.08, .78, .78), "werbhell", nu=20, nv=8), ell((X + side * .02, 0, 7.45), (.085, .3, .3), "werbtinte", nu=14, nv=8)
        for i in range(3):
            a = i * math.pi / 3 + .3
            loft([(X + side * .06, -math.cos(a) * .62, 7.45 - math.sin(a) * .62), (X + side * .06, math.cos(a) * .62, 7.45 + math.sin(a) * .62)], .07, "werbtinte", seg=5)
    elif bild == "gurt":
        for z, w in ((8.05, 4.4), (6.95, 4.4)):
            fleck(0, z, w, .34, r=.2)
        fleck(0, 7.5, 1.7, 1.7, r=.3), b((X + side * .045, 0, 7.5), (.05, 1.2, 1.2), "werbhell", .3, 1), b((X + side * .06, 0, 7.5), (.05, .3, 1.5), "werbtinte", .4, 1)
    elif bild == "stamm":
        loft([(X, 0, 8.6), (X, 0, 7.9), (X, 0, 7.5), (X, 0, 7.1), (X, 0, 6.4)], [.62, .5, .16, .5, .7], "werbtinte", seg=10, flat=(.06, 1), ref=(1, 0, 0))
    n = len(zeilen)
    for i, (s, g) in enumerate(zeilen):
        text(s, (X + side * .05, 0, (5.75 if n > 1 else 5.4) - i * .78), g, "werbtinte", side=side, rot=.012)


def haus(name, wand, dach, rahmen, akzent, art, schild=None, werbung=None):
    """9 x 6,8 m Grundfläche, rund 12 m hoch. Fünf Dachformen, damit sich keine Zeile gleicht."""
    rnd.seed(hash_(name))
    A = Asset(name)
    H = 10.6
    b((0, 0, H / 2), (8.8, 6.6, H), wand, .06, seg=2), b((0, 0, .45), (9.1, 6.9, 1.0), "concrete", .3)
    b((0, 0, 3.35), (9.05, 6.85, .3), rahmen, .5)
    for i in range(2):
        z = 5.0 + i * 3.0
        for j, x in enumerate((-2.9, 0, 2.9)):
            fenster(x, -3.3, z, 1.25, 1.7, rahmen, licht=rnd.random() < .22, laden=akzent if art in (0, 3) else None, kasten=rnd.random() < .35)
        for s in (-1, 1):
            if not (werbung and s == werbung[0]):
                fenster(0, -4.4, z, 1.2, 1.6, rahmen, laden=None, side=s)
        if i == 0:
            b((0, 0, 6.55), (8.95, 6.75, .16), rahmen, .5)
    for z in (5.0, 8.0):   # Rückseite: schlichter, aber nicht blind
        for x in (-2.2, 2.2):
            b((x, 3.32, z), (1.4, .2, 1.7), rahmen, .4), b((x, 3.42, z), (1.1, .1, 1.4), "glass", .4), b((x, 3.5, z - .95), (1.7, .4, .14), rahmen, .5)
    if werbung:
        reklame(*werbung)
    # Erdgeschoss
    b((-2.6, -3.36, 1.35), (1.55, .3, 2.7), rahmen, .3), b((-2.6, -3.5, 1.3), (1.2, .16, 2.3), akzent, .3), ell((-2.2, -3.62, 1.25), (.08, .08, .08), "steel", nu=8, nv=6), b((-2.6, -3.9, .12), (1.9, 1.1, .24), "concrete", .4)
    fenster(1.3, -3.3, 1.95, 3.0, 1.5, rahmen)
    if schild:
        b((1.3, -3.56, 3.35), (4.4, .2, .72), akzent, .4), text(schild, (1.3, -3.68, 3.35), .42, "mail", rot=.02)
        markise(1.3, -3.42, 2.75, 3.9, "mail", akzent, .9)
    else:
        loft([(-1.55, -3.6, 2.5), (-1.55, -3.95, 2.62), (-1.55, -4.0, 2.4)], [.05, .05, .05], "dark", seg=6), ell((-1.55, -4.0, 2.25), (.16, .16, .2), "lamp", nu=10, nv=8)
    b((0, 0, H + .05), (9.5, 7.3, .42), rahmen, .5)
    if art in (0, 2):
        o = raw([(x, y, z) for y in (-3.5, 3.5) for x, z in ((-4.6, H + .15), (4.6, H + .15), (.5 if art else -.3, H + 3.0))], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], dach)
        m = o.modifiers.new("b", "BEVEL")
        m.width, m.segments, m.limit_method = .35, 3, "NONE"
        ell((0, -3.42, H + 1.15), (.6, .14, .6), rahmen, nu=16, nv=8), ell((0, -3.5, H + 1.15), (.44, .12, .44), "glass", nu=16, nv=8)
    elif art == 1:   # Tonnendach
        rund = [(math.cos(math.pi * k / 16) * 3.5, H + .1 + math.sin(math.pi * k / 16) * 2.7) for k in range(17)]
        raw([(x, y, z) for x in (-4.44, -1.5, 1.5, 4.44) for y, z in rund], [(c * 17 + k, c * 17 + k + 17, c * 17 + k + 18, c * 17 + k + 1) for c in range(3) for k in range(16)], dach)
        for s in (-1, 1):   # gemauerter Giebel schliesst die Tonne ab
            bogen = [(s * 4.46, math.cos(a) * 3.52, H + .1 + math.sin(a) * 2.72) for a in (math.pi * k / 16 for k in range(17))]
            raw([(s * 4.46, 0, H + .1)] + bogen, [((0, k + 1, k + 2) if s > 0 else (0, k + 2, k + 1)) for k in range(16)], wand)
            loft([(x * .995, y, z) for x, y, z in bogen], .13, rahmen, seg=8), ell((s * 4.48, 0, H + 1.5), (.12, .55, .55), rahmen, nu=16, nv=8), ell((s * 4.54, 0, H + 1.5), (.12, .4, .4), "glass", nu=16, nv=8)
        fenster(0, -2.75, H + 1.35, 1.3, 1.2, rahmen, licht=True), b((0, -2.4, H + 2.2), (2.1, 1.6, .24), dach, .5)
    elif art == 3:   # Wassertank
        for x, y in ((-.9, -.7), (.9, -.7), (-.9, .9), (.9, .9)):
            loft([(x * 1.15 + 1.4, y * 1.1, H + .1), (x + 1.4, y, H + 1.4)], .09, "rail", seg=7)
        loft([(1.4, .1, H + 1.3), (1.4, .1, H + 1.45), (1.45, .1, H + 3.0), (1.5, .1, H + 3.1), (1.5, .1, H + 3.9)], [1.4, 1.5, 1.42, 1.56, .08], "plank2", seg=20)
        for zz in (1.8, 2.6):
            ring((1.42, .1, H + zz), 1.46, .05, "steel", (0, 0, 1), 24, 6)
        b((-2.4, .6, H + .8), (2.2, 2.4, 1.6), dach, .2)
    else:            # Flachdach mit Zinnen und Wäsche
        for x in (-4.3, -1.45, 1.45, 4.3):
            b((x, -3.2, H + .7), (1.5, .5, 1.0), wand, .4)
        for x in (-3.4, 3.4):
            loft([(x, .4, H), (x, .4, H + 2.0)], .07, "rail", seg=7)
        loft([(-3.4, .4, H + 1.9), (0, .4, H + 1.6), (3.4, .4, H + 1.9)], .025, "dark", seg=5)
        for i, mm in enumerate(("cloud", akzent, "cloud", "mint", "rose")):
            b((-2.4 + i * 1.2, .4, H + 1.12 - .04 * (i % 2)), (.85, .07, .95), mm, .5)
    if art != 1:
        dachkram(H + (1.0 if art in (0, 2) else .2), 7, 5)
    A.part("body")
    return krumm(ao(A, 1.5), H, lean=rnd.uniform(-.28, .28), bauch=rnd.uniform(.015, .04), kopf=rnd.uniform(.0, .035), dreh=rnd.uniform(-.02, .02))


def hash_(s):
    return sum((i + 1) * ord(c) for i, c in enumerate(s))


def laden(name, wand, dach, akzent, schild, ding):
    """10 x 7,2 m, 7 m hoch: Geschäft mit grosser Scheibe und einem viel zu grossen Ding auf dem Dach."""
    rnd.seed(hash_(name))
    A = Asset(name)
    b((0, 0, 2.6), (9.8, 7.0, 5.2), wand, .1, seg=3), b((0, 0, .3), (10.1, 7.3, .7), "concrete", .3), b((0, 0, 5.3), (10.4, 7.6, .5), dach, .5)
    for x, w in ((-2.9, 3.2), (2.9, 3.2)):
        b((x, -3.5, 1.85), (w + .4, .3, 2.5), "cream", .3), b((x, -3.62, 1.85), (w, .16, 2.1), "glass", .3)
        for i in range(3):
            b((x + (i - 1) * .95, -3.72, 1.2 + .1 * (i % 2)), (.6, .1, .55 + .2 * (i % 2)), (akzent, "cream", "sack")[i], .5)
    b((0, -3.5, 1.45), (1.7, .3, 2.9), "cream", .3), b((0, -3.64, 1.4), (1.35, .16, 2.5), akzent, .3), b((0, -3.72, 1.8), (.8, .1, .9), "glass", .4), ell((.45, -3.78, 1.2), (.08, .08, .08), "steel", nu=8, nv=6)
    markise(0, -3.6, 3.15, 9.2, akzent, "mail", 1.25)
    b((0, -3.75, 4.45), (7.6, .3, 1.15), "mail", .45), text(schild, (0, -3.92, 4.42), .78, "ink", rot=.015)
    if ding == "brot":
        ell((.4, -.4, 7.0), (2.6, 1.3, 1.25), "bite", .9)
        for i in range(4):
            loft([(-1.0 + i * .95 - .3, -1.3, 7.6), (-1.0 + i * .95 + .1, -.4, 8.28), (-1.0 + i * .95 + .5, .5, 7.7)], [.1, .17, .1], "cream", seg=8)
    elif ding == "schuh":
        loft([(-1.8, 0, 6.5), (-1.0, 0, 6.6), (.3, 0, 6.6), (1.6, 0, 6.35), (2.4, 0, 6.2)], [.8, .95, .95, .85, .45], "rose", seg=18), loft([(-1.35, 0, 6.8), (-1.4, 0, 8.6)], [.85, .95], "rose", seg=18), ring((-1.4, 0, 8.6), .85, .17, "cream", (0, 0, 1), 24, 8), b((.2, 0, 5.75), (5.0, 1.9, .36), "cream", .6)
        for i in range(3):
            loft([(-.35 + i * .5, -.75, 7.2 - i * .12), (-.1 + i * .5, 0, 7.62 - i * .16), (-.35 + i * .5, .75, 7.2 - i * .12)], .08, "white", seg=7)
    elif ding == "uhr":
        for q in (-1, 1):
            loft([(q * .9, 0, 5.4), (q * .5, 0, 6.2)], .14, "steel", seg=8)
        ell((0, 0, 7.4), (1.6, .5, 1.6), "red"), ell((0, -.28, 7.4), (1.32, .32, 1.32), "cream"), b((.0, -.62, 7.75), (.16, .06, .85), "ink", .5), b((.3, -.62, 7.35), (.75, .06, .16), "ink", .5)
        for q in (-1, 1):
            ell((q * 1.05, 0, 8.9), (.62, .5, .5), "steel")
    else:           # Fisch, sieht erstaunt aus
        loft([(-2.6, 0, 7.0), (-1.4, 0, 7.05), (.2, 0, 7.1), (1.4, 0, 7.0), (2.0, 0, 6.95)], [.18, .75, 1.15, .95, .4], "blue", seg=20, flat=(1, .7), ref=(0, 0, 1)), loft([(-2.5, 0, 7.0), (-3.2, 0, 7.6), (-3.6, 0, 8.2)], [.2, .5, .1], "navy", seg=10, flat=(1, .25)), loft([(-2.5, 0, 7.0), (-3.2, 0, 6.5), (-3.5, 0, 6.0)], [.2, .5, .1], "navy", seg=10, flat=(1, .25))
        ell((1.15, -.62, 7.4), (.34, .22, .34), "white"), ell((1.22, -.82, 7.42), (.14, .1, .16), "black"), ring((2.15, 0, 6.95), .28, .12, "rose", (1, 0, 0), 16, 8), loft([(0, 0, 5.4), (0, 0, 6.2)], .16, "steel", seg=8)
    b((3.4, 1.6, 5.9), (1.6, 1.4, .9), "steel", .25)
    A.part("body")
    return krumm(ao(A, 1.4), 6, lean=rnd.uniform(-.1, .1), bauch=.025, kopf=.03)


def hochhaus():
    rnd.seed(5)
    A = Asset("hochhaus")
    for i, (w, z0, h, m) in enumerate(((10.2, 0, 8, "putzsand"), (9.4, 8, 7.4, "putzrose"), (8.2, 15.4, 5.6, "putzsand"))):
        b((.12 * i, 0, z0 + h / 2), (w, w, h), m, .07), b((.12 * i, 0, z0 + h - .05), (w + .6, w + .6, .45), "bank2", .5)
        for z in range(int(h // 2.5)):
            zz = z0 + 1.7 + z * 2.45
            for side in (0, 1, -1):
                for x in (-.31, 0, .31):
                    q = x * w + .12 * i
                    c, s = ((q, -w / 2 - .02, zz), (1.7, .2, 1.45)) if side == 0 else ((side * (w / 2 + .02) + .12 * i, x * w, zz), (.2, 1.7, 1.45))
                    b(c, s, "lamp" if rnd.random() < .16 else "glass", .4)
    loft([(.3, 0, 21), (.35, 0, 22.2), (.35, 0, 23.0)], [2.6, 1.6, .3], "plum", seg=20), loft([(.35, 0, 22.8), (.4, 0, 26)], [.12, .03], "steel", seg=7), ell((.4, 0, 26), (.2, .2, .2), "red", nu=8, nv=6)
    A.part("body")
    return krumm(ao(A, 1.8), 21, lean=.5, bauch=.03, kopf=-.03)


def hochbank():
    A = Asset("hochbank")   # Nullpunkt: Boden Mitte. Front y = -3,4
    b((0, .3, 5.6), (11.6, 6.2, 11.2), "bank", .08), b((0, 0, .2), (12.6, 7.4, .8), "rock", .4), b((0, 0, 11.2), (12.8, 7.6, .7), "bank2", .5), b((0, 0, 12.1), (9.6, 5.6, 1.3), "bank", .25), b((0, 0, 12.85), (10.4, 6.2, .4), "bank2", .5)
    for i, x in enumerate((-5.1, -3.6, -2.2, 5.2)):
        t = (.04, -.06, .05, -.05)[i]
        loft([(x + t * q / 8, -3.3, .6 + 1.0 * q) for q in range(9)], [.38 + .13 * math.sin(math.pi * q / 8) for q in range(9)], "bank", seg=18), b((x, -3.3, .75), (1.1, 1.1, .3), "bank", .5), b((x + t, -3.3, 8.9), (1.1, 1.1, .32), "bank", .5)
    b((0, -3.2, 9.6), (12.0, 1.6, 1.2), "bank2", .4), b((0, -4.02, 9.62), (7.2, .16, .92), "mail", .5), text("HOCHBANK", (0, -4.12, 9.6), .8, "ink")
    for x in (-4.35, -2.9):
        for z in (3.0, 6.2):
            b((x, -2.86, z), (.8, .2, 2.0), "glass", .5)
    for x in (.3, 2.6, 4.2):
        b((x, -2.86, 6.6), (1.1, .2, 2.2), "glass", .5), b((x, -3.0, 5.4), (1.4, .34, .2), "bank2", .5)
    for s in (-1, 1):
        for y in (-1.2, 1.6):
            for z in (3, 6.4):
                b((s * 5.84, y, z), (.2, 1.0, 2.0), "glass", .5)
    # Dachfigur: ein Tresor als Krone, mit einer sehr kleinen Münze
    ell((0, -.2, 14.4), (1.6, 1.1, 1.5), "steel", .8), ell((0, -1.0, 14.4), (1.05, .42, 1.05), "bank2"), ring((0, -1.42, 14.4), .5, .1, "steel", (0, 1, 0), 22, 8)
    for i in range(3):
        a = i * 2.094 + .4
        loft([(0, -1.44, 14.4), (.62 * math.cos(a), -1.46, 14.4 + .62 * math.sin(a))], .07, "steel", seg=6)
    # Sammelbecken an der Hangkante
    b((-.35, -5.35, .82), (3.6, 4.4, .24), "plank", .4)
    for q, y0, L in ((-1, -4.6, 2.8), (1, -4.2, 2.2)):
        b((-.35 + q * 1.8, y0, 1.3), (.18, L, 1.0), "plank2", .4)
    for q in (-1, 1):
        loft([(-.35 + q * 1.5, -7.2, -2.0), (-.35 + q * 1.5, -7.1, .75)], .14, "rail", seg=10)
    A.part("body")
    return krumm(ao(A, 1.8), 40, lean=0, bauch=0, kopf=0)


def parkhaus():
    """Offenes Parkhaus, 14,8 x 22 m, Ausfahrt vorn links bei x = -5. Links hängen die Rampen."""
    A = Asset("parkhaus")
    for i in range(4):
        z = i * 3.0
        if i:
            b((0, 0, z), (14.8, 22, .5), "concrete", .3)
        if i < 3 or True:
            for s in (-1, 1):
                b((s * 7.2, 0, z + .85), (.36, 21.4, .95), "concrete" if i % 2 else "sand", .4)
            if i:
                b((0, -10.8, z + .85), (14.4, .36, .95), "concrete" if i % 2 else "sand", .4)
            b((0, 10.8, z + .85), (14.4, .36, .95), "concrete", .4)
        if i < 3:
            for x in (-6.7, -1.9, 2.4, 6.7):
                for y in (-10.2, -3.4, 3.4, 10.2):
                    if x == -6.7 and y == -10.2 and i == 0:
                        x = -7.0
                    loft([(x, y, z), (x, y, z + 3)], [.32, .28], "bank2", seg=10)
    b((2.4, -10.9, 1.5), (9.0, .3, 3.0), "concrete", .2), b((-5.0, -10.95, 3.05), (5.4, .5, .5), "red", .4), text("AUSFAHRT", (-5.0, -11.24, 3.05), .4, "mail")
    b((0, 9, 1.5), (14, .3, 3), "dark", .2)
    # angedeutete Wagen auf den Decks: nur Dächer und Hauben schauen hervor
    for i, (x, y, z, m) in enumerate(((-5.2, -6, 3.2, "rose"), (-5.0, 1, 3.2, "mint"), (5.0, -7, 3.2, "sand"), (-5.1, -3, 6.2, "plum"), (4.9, 2, 6.2, "rose"), (5.1, -8, 9.2, "mint"), (-4.8, 5, 9.2, "sand"), (-5.0, -8.2, 9.2, "blue"))):
        ell((x, y, z + .75), (1.6, .85, .55), m, .8, nu=16, nv=10), ell((x - .15, y, z + 1.25), (.9, .74, .45), m, .8, nu=14, nv=9), ell((x + .52, y, z + 1.28), (.32, .62, .3), "glass", .8, nu=10, nv=7)
    # Rampendeck links, auf das die Betonrinne trifft
    b((-9.2, -2.2, 7.35), (4.4, 6.6, .4), "concrete", .3)
    for y in (-4.8, .4):
        loft([(-10.8, y, 0 if y < 0 else 2), (-10.8, y, 7.2)], .3, "bank2", seg=12), loft([(-8.2, y, 0 if y < 0 else 2), (-8.2, y, 7.2)], .3, "bank2", seg=12)
    b((-9.2, .95, 7.95), (4.4, .3, 1.0), "sand", .4)
    # Schild
    loft([(6.4, -11.4, 9.0), (6.4, -11.4, 13.6)], .2, "steel", seg=10), b((5.6, -11.5, 13.2), (3.2, .34, 3.2), "blue", .3), text("P", (5.6, -11.7, 13.15), 2.6, "mail"), b((0, -11.05, 10.1), (8.6, .3, 1.3), "mail", .4), text("NUR KURZ PARKEN", (0, -11.22, 10.1), .74, "ink")
    A.part("body")
    return ao(A, 1.8)


def waschsalon():
    """Nullpunkt bei (-15, 0, -8,6). Links der gemauerte Teil, rechts die offene Halle auf 2,45 m, durch die das Gold rutscht."""
    A = Asset("waschsalon")
    b((0, 0, 4.2), (5.0, 9.2, 8.4), "putzmint", .1), b((0, 0, .4), (5.3, 9.5, .9), "concrete", .3), b((0, 0, 8.45), (5.6, 9.8, .45), "cream", .5)
    for z in (2.2, 5.6):
        fenster(0, -4.6, z, 2.4, 1.7, "mail", licht=z > 5), fenster(1.4, -2.5, z, 1.4, 1.6, "mail", side=-1), fenster(-1.6, -2.5, z, 1.4, 1.6, "mail", side=-1)
    # Halle x 2,6 .. 13,1, y -4,2 .. 4,5
    b((7.85, .15, 2.36), (10.6, 9.0, .3), "mail", .3), b((6.1, 4.55, 4.75), (7.2, .4, 4.9), "mint", .15), b((13.0, 4.55, 5.0), (.5, .4, 5.2), "mint", .3), b((11.3, 4.55, 7.0), (3.4, .4, 1.0), "mint", .3)
    ring((11.7, 4.5, 5.3), 1.15, .2, "steel", (0, 1, 0), 26, 10)
    for i in range(7):   # Fliesen
        b((2.9 + i * 1.02, 4.32, 3.15), (.9, .1, 1.1), "blue" if i % 2 else "cream", .3)
    # Maschinen
    for i in range(5):
        x = 3.6 + i * 1.32
        b((x, 3.55, 3.22), (1.2, 1.3, 1.5), "white", .2), b((x, 2.92, 3.8), (1.0, .1, .22), "steel", .4), ring((x, 2.88, 3.12), .36, .08, "steel", (0, 1, 0), 20, 8), ell((x, 2.9, 3.12), (.3, .08, .3), "glass", nu=14, nv=8)
        ell((x - .3, 2.84, 3.8), (.06, .06, .06), "red", nu=6, nv=5)
        if i % 2:
            b((x + .1, 3.5, 4.15), (.7, .5, .36), ("rose", "sack")[i // 2 % 2], .6)
    ell((3.6 + 2 * 1.32, 2.5, 2.95), (.3, .3, .5), "white", lump=.3)
    # Vorderkante: niedrige Brüstung und der Rahmen des grossen Fensters, links offen für die Rutsche
    b((5.2, -4.2, 2.85), (5.2, .36, .8), "mint", .3), b((12.6, -4.2, 2.85), (1.0, .36, .8), "mint", .4)
    for x in (2.75, 7.7, 13.0):
        loft([(x, -4.2, 2.4), (x, -4.2, 8.0)], .2, "cream", seg=10)
    b((7.85, -4.2, 7.75), (10.9, .5, .5), "cream", .5), b((7.85, 4.5, 7.75), (10.9, .5, .5), "cream", .5)
    for x in (5.2, 7.85, 10.5):
        loft([(x, -4.2, 7.9), (x, 4.5, 7.9)], .1, "steel", seg=7)
    b((7.7, -4.6, 8.75), (9.0, .4, 1.6), "blue", .4), text("WASCHSALON", (7.7, -4.84, 8.72), 1.05, "mail")
    for i in range(3):
        ell((2.5 + i * .35, -4.7, 9.3 + i * .5), (.34 - i * .07,) * 3, "cloud", nu=10, nv=8)
    # Wäscheleine quer durch die Halle
    loft([(3, 1.6, 6.9), (7.8, 1.4, 6.4), (12.8, 1.6, 6.9)], .025, "dark", seg=5)
    for i, m in enumerate(("cloud", "red", "cloud", "blue", "cloud")):
        x = 4.2 + i * 1.5
        b((x, 1.45, 6.0 - .1 * (i % 2)), (.75, .08, .8), m, .5)
    A.part("body")
    return ao(A, 1.4)


def strassenmoebel():
    out = []
    A = Asset("schlagbaum")
    b((-1.72, .1, .55), (.5, .6, 1.1), "red", .3), ell((-1.72, .1, 1.18), (.16, .16, .14), "lamp", nu=10, nv=7)
    for i in range(6):
        b((-1.3 + i * .55, 0, .98), (.56, .16, .3), "red" if i % 2 else "mail", .3)
    b((1.75, 0, .5), (.2, .3, 1.0), "steel", .4), b((.1, -.02, .62), (1.3, .1, .4), "mail", .5), text("BITTE", (.1, -.09, .62), .28)
    out.append(ao(A.part()))
    A = Asset("palette")
    for k in range(3):
        for i in range(4):
            b((-.52 + i * .35 + .03 * (k % 2), 0, .22 + k * .27), (.27, 1.4, .07), "plank", .4)
        for y in (-.55, 0, .55):
            b((.0, y, .12 + k * .27), (1.35, .16, .13), "rail", .3)
    out.append(ao(A.part()))
    A = Asset("bauzaun")
    for z in (.45, .82, 1.2):
        b((0, 0, z), (3.5, .1, .26), "red" if z == .82 else "mail", .4)
    for i in range(5):
        b((-1.4 + i * .7, -.055, .45), (.3, .06, .28), "red", .3), b((-1.4 + i * .7, -.055, 1.2), (.3, .06, .28), "red", .3)
    for s in (-1, 1):
        loft([(s * 1.4, 0, 0), (s * 1.4, 0, 1.45)], .07, "steel", seg=8), b((s * 1.4, 0, .08), (.3, .9, .16), "bank2", .5), ell((s * 1.4, 0, 1.55), (.13, .13, .15), "lamp", nu=10, nv=8)
    out.append(ao(A.part()))
    A = Asset("rohre")
    for x, z in ((-.42, .4), (.42, .4), (0, 1.1)):
        loft([(x, -1.7, z), (x, 1.7, z)], .38, "concrete", seg=18), ring((x, -1.7, z), .32, .08, "bank2", (0, 1, 0), 20, 8), ell((x, -1.68, z), (.29, .1, .29), "dark", nu=14, nv=6)
    out.append(ao(A.part()))
    A = Asset("container")
    b((0, 0, 1.3), (2.6, 6.0, 2.5), "blue", .1)
    for i in range(9):
        for s in (-1, 1):
            b((s * 1.3, -2.6 + i * .65, 1.3), (.12, .3, 2.2), "blue", .5, seg=1)
    b((-.6, -3.02, 1.3), (1.1, .1, 2.2), "navy", .3), b((.6, -3.02, 1.3), (1.1, .1, 2.2), "navy", .3), loft([(-.15, -3.12, .4), (-.15, -3.12, 2.2)], .05, "steel", seg=6)
    out.append(ao(A.part()))
    A = Asset("muell")
    b((0, 0, .62), (1.15, 1.1, 1.05), "leaf3", .3), b((0, -.02, 1.2), (1.25, 1.22, .18), "leaf3", .6, rot=(.06, 0, 0)), ell((.45, .75, .42), (.42, .36, .44), "dark", lump=.25, nu=12, nv=9), ell((-.35, .8, .34), (.34, .32, .36), "navy", lump=.25, nu=12, nv=9)
    for x in (-.42, .42):
        ell((x, -.45, .1), (.07, .12, .12), "tire", nu=8, nv=6)
    b((.1, -.6, .8), (.5, .06, .36), "mail", .5)
    out.append(ao(A.part()))
    A = Asset("einkaufswagen")
    for z, w, d in ((.55, .62, .9), (.78, .7, 1.02), (1.0, .78, 1.12)):
        for s in (-1, 1):
            loft([(s * w / 2, -d / 2, z), (s * w / 2, d / 2, z)], .028, "steel", seg=6), loft([(-w / 2, s * d / 2, z), (w / 2, s * d / 2, z)], .028, "steel", seg=6)
    for x in (-.24, 0, .24):
        loft([(x, -.45, .55), (x, .45, .55)], .02, "steel", seg=5), loft([(x, -.45, .55), (x * 1.25, -.56, 1.0)], .02, "steel", seg=5)
    loft([(-.36, .62, 1.12), (.36, .62, 1.12)], .05, "red", seg=8)
    for x in (-.28, .28):
        for y in (-.4, .4):
            loft([(x, y, .14), (x, y, .55)], .03, "steel", seg=6), ell((x, y, .1), (.04, .1, .1), "tire", nu=8, nv=6)
    ell((0, -.1, .82), (.28, .34, .22), "sack", lump=.2, nu=12, nv=8)
    out.append(ao(A.part()))
    A = Asset("laterne")
    loft([(0, 0, 0), (0, 0, .3), (0, 0, .5), (.03, 0, 3.6), (.0, -.35, 4.25), (0, -.95, 4.35)], [.26, .24, .12, .09, .08, .07], "navy", seg=10), ell((0, -1.0, 4.22), (.34, .34, .2), "navy", nu=14, nv=8), ell((0, -1.0, 4.08), (.25, .25, .18), "lamp", nu=12, nv=8)
    out.append(ao(A.part(), .5))
    A = Asset("ampel")
    loft([(0, 0, 0), (0, 0, .25), (0, 0, 3.0)], [.2, .1, .08], "steel", seg=9), b((0, 0, 3.55), (.5, .42, 1.35), "dark", .35)
    for i, m in enumerate(("rlamp", "lamp", "leaf2")):
        ell((0, -.22, 3.95 - i * .4), (.15, .08, .15), m, nu=12, nv=7), loft([(-.17, -.3, 4.0 - i * .4), (0, -.36, 4.12 - i * .4), (.17, -.3, 4.0 - i * .4)], .03, "dark", seg=5)
    out.append(ao(A.part(), .4))
    A = Asset("hydrant")
    loft([(0, 0, 0), (0, 0, .1), (0, 0, .16), (0, 0, .72), (0, 0, .86), (0, 0, 1.0)], [.32, .32, .22, .22, .26, .10], "red", seg=16), ell((0, 0, 1.02), (.09, .09, .09), "steel", nu=8, nv=6)
    for s in (-1, 1):
        loft([(s * .18, 0, .6), (s * .36, 0, .6)], .1, "steel", seg=10)
    ell((0, -.24, .56), (.13, .1, .13), "steel", nu=10, nv=7)
    out.append(ao(A.part(), .3))
    A = Asset("kuebel")
    b((0, 0, .36), (1.5, 1.0, .72), "plank2", .25), merge([ell((-.45 + i * .3, .1 * (-1) ** i, .95 + .12 * (i % 2)), (.36,) * 3, "leaf2", lump=.3) for i in range(4)], "leaf2", .07, 2, 420)
    for i in range(5):
        ell((-.5 + i * .25, -.3, 1.08 + .1 * (i % 2)), (.08,) * 3, "rose", nu=7, nv=5)
    out.append(ao(A.part(), .4))
    A = Asset("sitzbank")
    for i in range(3):
        b((0, -.25 + i * .2, .5), (2.0, .16, .08), "plank", .4), b((0, .27 + i * .04, .72 + i * .2), (2.0, .08, .15), "plank", .4)
    for s in (-1, 1):
        loft([(s * .8, -.3, 0), (s * .8, -.25, .46), (s * .8, .25, .5), (s * .8, .4, 1.2)], .06, "navy", seg=7), loft([(s * .8, .3, 0), (s * .8, .22, .46)], .06, "navy", seg=7)
    out.append(ao(A.part(), .3))
    A = Asset("parkuhr")
    loft([(0, 0, 0), (0, 0, 1.15)], .06, "steel", seg=8), b((0, 0, 1.45), (.36, .26, .62), "blue", .4), ell((0, -.12, 1.6), (.13, .05, .11), "mail", nu=10, nv=6), b((0, -.13, 1.33), (.2, .04, .05), "dark", .4)
    out.append(ao(A.part(), .3))
    A = Asset("kran")
    for s in (-1, 1):
        for t in (-1, 1):
            loft([(s * .7, t * .7, 0), (s * .6, t * .6, 21)], .1, "red", seg=6)
    for i in range(10):
        z = i * 2.1
        loft([(-.7, -.7, z), (.65, -.65, z + 2.1)], .06, "red", seg=5), loft([(.7, .7, z), (-.65, .65, z + 2.1)], .06, "red", seg=5), loft([(-.7, .7, z), (-.65, -.65, z + 2.1)], .06, "red", seg=5), loft([(.7, -.7, z), (.65, .65, z + 2.1)], .06, "red", seg=5)
    b((0, 0, .3), (3, 3, .7), "concrete", .3), b((.2, 0, 21.4), (1.9, 1.9, 1.5), "cream", .3), b((1.0, -.3, 21.4), (.4, 1.2, .9), "glass", .4)
    for z in (22.0, 23.0):
        loft([(-7, 0, z if z < 23 else 22.3), (0, 0, z), (17, 0, z if z < 23 else 22.2)], .1, "red", seg=6)
    for i in range(14):
        x = -6 + i * 1.6
        h = 1.0 - abs(x) / 17 * .8
        loft([(x, 0, 22.0), (x + .8, 0, 22.0 + h)], .05, "red", seg=5), loft([(x + .8, 0, 22.0 + h), (x + 1.6, 0, 22.0)], .05, "red", seg=5)
    b((-6.0, 0, 21.2), (2.0, 1.4, 1.7), "concrete", .25), loft([(13, 0, 22), (13.1, 0, 13.5)], .04, "dark", seg=5), ring((13.1, 0, 13.1), .3, .1, "steel", (0, 1, 0), 14, 7), ell((13.1, 0, 11.8), (.9, .9, .9), "sack", lump=.2)
    out.append(ao(A.part(), 1.0))
    A = Asset("geruestwand")   # Baugerüst vor einer Hausfront
    for x in (-4.6, -1.5, 1.5, 4.6):
        for y in (-4.6, -3.75):
            loft([(x, y, 0), (x, y, 10.4)], .06, "steel", seg=6)
    for z in (2.6, 5.2, 7.8):
        b((0, -4.18, z), (9.6, .95, .12), "plank", .4), loft([(-4.7, -4.64, z + 1.0), (4.7, -4.64, z + 1.0)], .045, "steel", seg=5)
    loft([(-4.6, -4.62, 0), (-1.5, -4.62, 2.6)], .045, "steel", seg=5), loft([(1.5, -4.62, 2.6), (4.6, -4.62, 5.2)], .045, "steel", seg=5), b((-2.6, -4.75, 6.4), (3.4, .06, 2.2), "leaf3", .5), b((3.1, -4.2, 5.55), (.6, .5, .5), "red", .4)
    out.append(ao(A.part(), .6))
    A = Asset("schlauch")      # Betonmischer, dreht sich nicht mehr
    b((0, 0, .5), (1.6, 2.4, .3), "red", .4), loft([(0, -.9, 1.1), (0, -.3, 1.4), (0, .5, 1.8), (0, 1.1, 2.15)], [.5, .85, .8, .42], "sand", seg=18), ring((0, 1.12, 2.17), .4, .08, "steel", (0, .86, .5), 20, 8), ell((0, 1.05, 2.12), (.34, .16, .3), "dark", nu=12, nv=7)
    for s in (-1, 1):
        ring((s * .85, -.5, .42), .3, .14, "tire", (1, 0, 0), 18, 8)
    out.append(ao(A.part(), .5))
    A = Asset("ordner")        # Bauwagen
    b((0, 0, 1.6), (2.4, 4.6, 2.1), "red", .15), loft([(0, -2.5, 2.7), (0, 2.5, 2.7)], 1.28, "steel", seg=16, flat=(1, .35), ref=(1, 0, 0)), b((-1.22, .6, 1.7), (.1, 1.0, .8), "glass", .5), b((-1.22, -1.1, 1.4), (.1, .9, 1.7), "cream", .4), b((-1.7, -1.1, .3), (.8, .9, .3), "plank", .4)
    for y in (-1.4, 1.4):
        for s in (-1, 1):
            ring((s * 1.0, y, .42), .3, .13, "tire", (1, 0, 0), 18, 8)
    out.append(ao(A.part(), .6))
    A = Asset("portal")        # Tunnel, aus dem der Verkehr kommt und in dem er verschwindet
    P = [(-5.6, 0, -.6), (-5.6, 0, 2.6), (-4.0, 0, 4.9), (0, 0, 6.0), (4.0, 0, 4.9), (5.6, 0, 2.6), (5.6, 0, -.6)]
    loft([(0, .3, 1.2), (0, 9, 1.2)], [5.4, 5.4], "dark", seg=28, flat=(1, .85), ref=(1, 0, 0)), loft(P, .75, "rock", seg=12)
    for i in range(9):
        a = math.pi * (i + .5) / 9
        b((5.9 * math.cos(a), -.35, 1.6 + 4.4 * math.sin(a)), (1.3, .9, 1.2), "bank", .35, rot=(0, -a + math.pi / 2, 0))
    b((0, 2.0, 7.0), (17, 3.4, 1.6), "rock", .35), b((0, -.2, 7.3), (4.0, .3, .9), "blue", .4), text("STADTTUNNEL", (0, -.38, 7.3), .5, "mail")
    out.append(ao(A.part(), 1.6))
    # Requisiten für die Gags
    A = Asset("socke")
    loft([(0, 0, .42), (0, 0, .30), (0, 0, .12), (0, -.05, .03), (0, -.16, .0), (0, -.26, .01)], [.085, .08, .08, .088, .08, .05], "cloud", seg=14), ring((0, 0, .42), .082, .02, "red", (0, 0, 1), 18, 6), ring((0, 0, .37), .084, .012, "blue", (0, 0, 1), 18, 6)
    out.append(ao(A.part(), .1, ground=False))
    A = Asset("automat")       # Parkscheinautomat für das Armaturenbrett
    b((0, 0, .11), (.2, .14, .22), "blue", .35), b((0, -.075, .15), (.13, .02, .05), "mail", .5), b((0, -.08, .06), (.12, .03, .02), "dark", .4)
    out.append(ao(A.part(), .1, ground=False))
    A = Asset("schildblatt")   # drehendes Werbeschild mit Ausleger
    b((0, 0, .1), (4.7, .3, 2.5), "red", .3), b((0, 0, .1), (4.3, .38, 2.1), "mail", .3)
    for back in (False, True):
        y = .22 if back else -.22
        text("GRATIS", (0, y, .55), .85, "red", back=back), text("KOMMT AUF DICH ZU", (0, y, -.35), .34, "ink", back=back)
    loft([(0, 0, -2.2), (0, 0, 1.6)], .16, "steel", seg=12), ell((0, 0, 1.7), (.3, .3, .3), "lamp", nu=12, nv=9), b((0, 0, -2.0), (1.0, 1.0, .5), "bank2", .4)
    out.append(ao(A.part(), .6))
    return out


if __name__ == "__main__":
    write(ROOT / "public/models/stadt.bbm", [
        haus("haus_ziegel", "ziegel", "plum", "mail", "navy", 0, None, (1, (("TRESORE", .84), ("MEISTENS DICHT", .5)), "tresor")), haus("haus_rose", "putzrose", "plum", "mail", "plum", 1, "NUDELN", (-1, (("ZAHNARZT", .8), ("FÜR GROSSE FÄLLE", .44)), "zahn")),
        haus("haus_sand", "putzsand", "bank2", "mail", "leaf3", 3, None, (1, (("GURTE", 1.05), ("SOLANGE ES HÄLT", .47)), "gurt")), haus("haus_pflaume", "putzplum", "bank2", "sand", "mint", 4, "KNÖPFE", (-1, (("HOLZ", 1.15), ("IST EIN SNACK", .54)), "stamm")), haus("haus_mint", "putzmint", "bank2", "mail", "plum", 2, "TEE", (1, (("ZAHNARZT", .8), ("AUCH NACHTS", .56)), "zahn")),
        laden("laden_mint", "putzsand", "mint", "leaf3", "BROT & RAT", "brot"), laden("laden_rose", "putzrose", "plum", "plum", "LINKE SCHUHE", "schuh"), laden("laden_sand", "putzsand", "bank2", "navy", "UHREN, UNGEFÄHR", "uhr"),
        hochhaus(), hochbank(), parkhaus(), waschsalon()] + strassenmoebel())
