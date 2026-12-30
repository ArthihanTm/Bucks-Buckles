"""Downtown: fünf Hausformen, drei Läden, Hochhaus, Hochbank, Parkhaus, Waschsalon. Jede Silhouette steht für sich. Front zeigt nach -y."""
from bau import *
from kit import _R
from requis import eik, bibergesicht


def hash_(s):
    return sum((i + 1) * ord(c) for i, c in enumerate(s))


def flaechen(w, d, z0, z1, m, loch, c=(0, 0, 0), ecken=None, seed=0, tief=.20, raster=1.5):
    """Vier Wände mit ihren Öffnungen, dazu Ecksteine. loch: {Seite: [(x, z, w, h)]}"""
    for s, l in seiten(w, d, c).items():
        with l:
            b = (w if s in ("vorn", "hinten") else d) / 2
            wand(-b, b, z0, z1, m, [q for q in loch.get(s, ()) if q[1] - q[3] / 2 > z0 - .16 and q[1] + q[3] / 2 < z1 + .05], tief, seed + len(s), raster=raster)
            if ecken:
                for q in (-1, 1):
                    ecksteine(q * b, z0 + .1, z1 - .1, ecken, .62, seed=seed + len(s) + q, s=-q)


def gesims(w, d, z, m="bank", h=.34, vor=.30, c=(0, 0, 0), zahn=0, stufen=2):
    """Umlaufendes Gesims in Stufen, darunter Konsolen in Zahnform"""
    for i in range(stufen if DET[0] >= 1 else 1):
        k = (i + 1) / stufen if DET[0] >= 1 else 1
        hh = h / stufen if DET[0] >= 1 else h
        klotz((c[0], c[1], z + hh * (i + .5) if DET[0] >= 1 else z + h / 2), (w + vor * 2 * k, d + vor * 2 * k, hh * 1.04), m, None, .025 if DET[0] >= 1 else 0, ton=.5 + .08 * i)
    if zahn and DET[0] >= 1:
        for s, l in seiten(w, d, c).items():
            if s == "hinten":
                continue
            with l:
                b = (w if s == "vorn" else d) / 2
                n = max(3, int(round(b * 2 / zahn)))
                for i in range(n):
                    x = -b + b * 2 * (i + .5) / n
                    relief((x, -.07, z - .13), (zahn * .44, .17, .27), m, .035, ton=rnd.uniform(.45, .7), verj=.8)


def klapp(x, z, w, h, m="steel", offen=.0):
    """Rolltor aus Blechlamellen, unten Griffleiste. offen: 0…1"""
    z0 = z - h / 2 + h * offen
    n = max(4, int((h * (1 - offen)) / .17)) if DET[0] >= 1 else 1
    fertig([(x - w / 2, .16, z - h / 2), (x + w / 2, .16, z - h / 2), (x + w / 2, .16, z + h / 2), (x - w / 2, .16, z + h / 2)], [(0, 1, 2, 3)], "dunkel")
    for i in range(n):
        hh = (h * (1 - offen)) / n
        relief((x, .08, z0 + hh * (i + .5)), (w, .07, hh * .96), m, .018, ton=rnd.uniform(.4, .6))
    relief((x, .03, z0 + .05), (w, .08, .11), "iron", .012), relief((x, .0, z0 + .16), (.34, .06, .05), "chrome", .01)


def schaufenster(x, z, w, h, rahmen="post", ware=(), licht=False, sockel_="navy", tief=.45, felder=3, seed=0):
    """Ladenfenster mit Auslage: Kämpfer mit Oberlichtern, Brüstung mit Kassetten, Ware auf einem Podest"""
    nah = DET[0] >= 1
    if not nah:
        relief((x, -.03, z), (w + .2, .10, h + .2), rahmen, 0), relief((x, -.07, z + .1), (w - .1, .06, h - .5), "stube" if licht else "glass", 0), relief((x, -.07, z - h / 2 + .15), (w, .08, .36), sockel_, 0)
        return
    zb = z - h / 2
    fertig([(x - w / 2, tief, zb), (x + w / 2, tief, zb), (x + w / 2, tief, zb + h), (x - w / 2, tief, zb + h)], [(0, 1, 2, 3)], "ladenwand", ton=.5)
    fertig([(x - w / 2, 0, zb), (x - w / 2, tief, zb), (x - w / 2, tief, zb + h), (x - w / 2, 0, zb + h), (x + w / 2, 0, zb), (x + w / 2, tief, zb), (x + w / 2, tief, zb + h), (x + w / 2, 0, zb + h)], [(3, 2, 1, 0), (4, 5, 6, 7), (7, 6, 2, 3)], "holzgrau", ton=.3)
    klotz((x, .25, zb + .20), (w, .5, .42), sockel_, None, .012)
    for i in range(felder):   # Brüstung
        u = x - w / 2 + w * (i + .5) / felder
        relief((u, -.02, zb + .21), (w / felder - .10, .05, .30), sockel_, .02, ton=.62)
    for i in range(felder + 1):
        relief((x - w / 2 + w * i / felder, -.02, z + .1), (.085 if 0 < i < felder else .15, .12, h - .2), rahmen, .014)
    for zz, b in ((zb + .46, .10), (zb + h - .50, .08), (zb + h - .05, .14)):
        relief((x, -.03, zz), (w + .1, .14, b), rahmen, .014)
    for i in range(felder * 2):   # Oberlichter
        relief((x - w / 2 + w * (i + .5) / (felder * 2), .03, zb + h - .27), (w / (felder * 2) - .06, .02, .34), "stube" if licht or i % 5 == 1 else "glass", 0)
    R = rs("regal", x, seed)   # Regal an der Rückwand, halb leer geräumt
    for zz in (zb + .42 + (h - .95) * .52,):
        relief((x, tief - .10, zz), (w - .06, .20, .035), "rail", .006)
        u = x - w / 2 + R.uniform(.1, .3)
        while u < x + w / 2 - .25:
            b, g = R.uniform(.10, .22), R.uniform(.12, .30)
            relief((u + b / 2, tief - .10, zz + .02 + g / 2), (b, .13, g), ("rose", "mint", "paper", "leder", "plum")[int(R.uniform(0, 4.99))], .012, ton=R.uniform(.2, .8))
            u += b + R.uniform(.02, .34)
    for i, f in enumerate(ware):
        with lage((x - w / 2 + w * (i + .5) / len(ware), .24, zb + .42)):
            f()


def kringel(m="kruste", r=.16):
    drehteil([(r + .062 * math.cos(a), .20 + .062 * math.sin(a)) for a in np.linspace(0, 6.283, 9)[:-1]], m, 14, axis=(0, 1, 0), c=(0, -.2, .22), zu=True, crease=80)


def laib(m="kruste"):
    d = eik((0, 0, .12), (.26, .14, .13), m, 14, 8)
    for i in range(3):
        relief((-.12 + i * .12, -.115, .19), (.03, .03, .11), "haut" if m == "kruste" else "cream", .008, .5)


def schuh(m="rose", s=1.0, sohle="cream"):
    """Stiefel: Schaft, Kappe, Sohle, Schnürung"""
    with lage((0, 0, 0), A=np.eye(3) * s):
        k = len(CUR)
        f = rohr([(-.16, 0, .52), (-.17, 0, .28), (-.14, 0, .16)], [.115, .105, .115], .03).u(rohr([(-.14, 0, .15), (.05, 0, .13), (.20, 0, .10)], [.115, .10, .095], .03), .05)
        plastik(f.i(eben((0, 0, .035), (0, 0, -1)), .01).i(eben((0, 0, .55), (0, 0, 1)), .02), m, .030 if s < 2 else .022, 420 if s < 2 else 1500, ab=.06)
        drehteil([(.118, .535), (.135, .55), (.135, .585), (.10, .59), (.095, .52), (0, .50)], sohle, 14, (-.16, 0, 0))
        blech([(-.29, 0), (.28, 0), (.33, .03), (.30, .055), (-.29, .055)], 1, -.12, .12, sohle, .015), blech([(-.29, -.06), (-.10, -.06), (-.06, 0), (-.29, 0)], 1, -.10, .10, "dark", .012)
        for i in range(4):
            z = .20 + i * .075
            strang([(-.055 - i * .012, -.075, z), (-.035 - i * .012, 0, z + .02), (-.055 - i * .012, .075, z)], .013, "white", 4)
    for d in CUR[k:]:
        d["N"] = d["N"] / np.maximum(np.linalg.norm(d["N"], axis=1), 1e-6)[:, None]


def wecker(s=1.0, m="red"):
    """Wecker mit zwei Glocken, geht nach dem Mond"""
    with lage((0, 0, 0), A=np.eye(3) * s):
        k = len(CUR)
        drehteil([(0, .16), (.20, .16), (.245, .12), (.255, .02), (.255, -.10), (.235, -.14), (.215, -.14), (.21, -.10), (0, -.10)][::1], m, 22 if s < 2 else 34, (0, 0, .30), (0, 1, 0), crease=35)
        drehteil([(.212, .105), (0, .106)], "cream", 22, (0, 0, .30), (0, -1, 0)), drehteil([(.208, -.135), (.250, -.150), (.262, -.13), (.255, -.10)], "chrome", 26, (0, 0, .30), (0, 1, 0))
        for i in range(12 if s > 2 or True else 0):
            a = i * .5236
            relief((.178 * math.sin(a), -.108, .30 + .178 * math.cos(a)), (.014 if i % 3 else .024, .008, .036), "ink", 0, a)
        relief((.035, -.114, .355), (.022, .008, .15), "ink", .003, .55), relief((.055, -.118, .285), (.016, .008, .13), "red", .003, 1.9), drehteil([(.022, 0), (.022, .02), (0, .024)], "chrome", 8, (0, -.112, .30), (0, -1, 0))
        for q in (-1, 1):
            with lage((q * .16, 0, .55), A=_R((0, q * .5, 0))):
                drehteil([(0, .012), (.108, .010), (.115, 0), (.112, .035), (.085, .085), (.04, .11), (0, .115)], "chrome", 16, crease=60), drehteil([(.02, .11), (.03, .125), (0, .15)], m, 8)
            strang([(q * .12, .02, .10), (q * .20, .02, .0)], [.032, .022], "chrome", 7)
        strang([(-.10, 0, .64), (0, 0, .73), (.10, 0, .64)], .016, "chrome", 6, sm=2), strang([(0, 0, .52), (0, 0, .61)], .012, "iron", 5), drehteil([(0, -.025), (.03, 0), (0, .025)], "iron", 7, (0, 0, .62), (1, 0, 0))
    for d in CUR[k:]:
        d["N"] = d["N"] / np.maximum(np.linalg.norm(d["N"], axis=1), 1e-6)[:, None]


def knopf(r=.16, m="rose"):
    drehteil([(0, .01), (r * .66, .0), (r * .74, .03), (r * .92, .035), (r, .0), (r, -.03), (0, -.03)][::-1], m, 16, (0, -.1, r + .02), (0, -1, 0), crease=40)
    for q in (-1, 1):
        for s in (-1, 1):
            drehteil([(r * .11, .012), (0, .013)], "dark", 6, (q * r * .24, -.105, r + .02 + s * r * .24), (0, -1, 0))


def kanne(s=1.0, m="mint"):
    """Teekanne mit Tülle, Henkel und Deckel"""
    with lage((0, 0, 0), A=np.eye(3) * s):
        k = len(CUR)
        drehteil([(0, .0), (.13, .0), (.14, .02), (.20, .10), (.215, .19), (.17, .28), (.10, .325), (.10, .34), (.115, .345), (.09, .375), (.03, .39), (.025, .41), (.045, .43), (.03, .455), (0, .46)], m, 20, crease=45), drehteil([(.212, .155), (.222, .165), (.222, .195), (.210, .21)], "cream", 20)
        strang([(.18, 0, .13), (.27, 0, .17), (.31, 0, .27), (.37, 0, .33)], [.055, .042, .030, .034], m, 9, sm=2, ende="plan"), strang([(-.17, 0, .26), (-.28, 0, .28), (-.32, 0, .19), (-.26, 0, .10), (-.18, 0, .10)], .022, m, 7, sm=2)
    for d in CUR[k:]:
        d["N"] = d["N"] / np.maximum(np.linalg.norm(d["N"], axis=1), 1e-6)[:, None]


def ausleger(x, z, tief, f, m="iron"):
    """Nasenschild an der Fassade: Eisenarm mit Schnecke, daran hängt f"""
    strang([(x, 0, z), (x, -tief - .12, z)], .026, m, 6), strang([(x, 0, z - .55), (x, -tief * .30, z - .42), (x, -tief * .72, z - .04)], .018, m, 5, sm=2), relief((x, -.02, z - .25), (.10, .04, .80), m, .01)
    strang([(x, -tief * .30 + .10 * math.cos(a) * (1 - a / 9), z - .18 + .10 * math.sin(a) * (1 - a / 9)) for a in np.linspace(0, 6.5, 10)], .012, m, 4) if DET[0] >= 1 else None
    with lage((x, -tief * .72, z)):
        for q in (-.12, .12):
            strang([(0, q, 0), (0, q, -.16)], .010, m, 4)
        f()


def reklame(zeilen, bild):
    """Verblasste Wandreklame, auf die Wand gemalt, 5,2 x 4,6 m um z = 6,5"""
    def feld(x, z, w, h, m="werbtinte", r=0.0, y=-.030):
        relief((x, y, z), (w, .012, h), m, .004, r)
    feld(0, 6.5, 5.3, 4.7), feld(0, 6.5, 5.05, 4.45, "werbhell", 0, -.034)
    Y = -.040
    def scheibe(x, z, r, m, y=Y):
        drehteil([(r, 0), (0, .002)], m, 22 if DET[0] >= 1 else 12, (x, y, z), (0, -1, 0))
    def form(p, m, y=Y):
        blech(p, 1, y - .006, y, m, 0)
    if bild == "zahn":
        for s in (-1, 1):
            form([(s * .54 + a, 7.45 + b) for a, b in ((-.50, .85), (.50, .85), (.50, -.70), (.36, -.95), (-.36, -.95), (-.50, -.70))], "werbtinte"), form([(s * .54 + a, 7.45 + b) for a, b in ((-.40, .85), (.40, .85), (.40, -.64), (.28, -.84), (-.28, -.84), (-.40, -.64))], "werbhell", Y - .006), feld(s * .54 - .20, 7.55, .09, .9, r=.06, y=Y - .014)
        feld(0, 8.34, 2.7, .22, y=Y - .012)
    elif bild == "tresor":
        scheibe(0, 7.45, 1.02, "werbtinte"), scheibe(0, 7.45, .84, "werbhell", Y - .005), scheibe(0, 7.45, .62, "werbtinte", Y - .010), scheibe(0, 7.45, .50, "werbhell", Y - .015)
        for i in range(3):
            feld(0, 7.45, .10, 1.3, r=i * 1.047 + .3, y=Y - .022)
        scheibe(0, 7.45, .20, "werbtinte", Y - .030)
    elif bild == "gurt":
        feld(0, 7.5, 4.6, .62), feld(0, 7.72, 4.6, .05, "werbhell", y=Y - .008), feld(0, 7.28, 4.6, .05, "werbhell", y=Y - .008), feld(0, 7.5, 1.7, 1.6, y=Y - .010), feld(0, 7.5, 1.3, 1.2, "werbhell", y=Y - .018), feld(0, 7.5, .62, .62, y=Y - .026)
    elif bild == "stamm":
        form([(-.72, 6.42), (.72, 6.42), (.62, 7.05), (.17, 7.45), (.52, 7.85), (.60, 8.62), (-.56, 8.62), (-.52, 7.85), (-.17, 7.45), (-.62, 7.05)], "werbtinte")
        for q in (-1, 1):
            feld(q * .92, 7.45, .34, .10, r=q * .5)
    n = len(zeilen)
    for i, (s, g) in enumerate(zeilen):
        text(s, (0, Y - .004, (5.78 if n > 1 else 5.4) - i * .80), g, "werbtinte", .004, rot=.012)


def rueckseite(z, xs=(-2.2, 2.2), rahmen="post", w=1.2, h=1.5):
    return [(x, zz, w, h) for zz in z for x in xs]


def fensterreihe(L, rahmen, bank="bank", **k):
    for i, (x, z, w, h) in enumerate(L):
        fenster(x, z, w, h, rahmen, bank, licht=rnd.random() < .20, vorhang=rnd.choice(("paper", "paper", "rose", "sand", None)), **k)


def gelaender(x0, x1, y0, y1, z, h=.95, m="iron", n=9):
    """Balkongitter vorn und an beiden Seiten"""
    P = [(x0, y1, z + h), (x0, y0, z + h), (x1, y0, z + h), (x1, y1, z + h)]
    for a, b in zip(P, P[1:]):
        strang([a, b], .030, m, 5), strang([(a[0], a[1], z + .10), (b[0], b[1], z + .10)], .018, m, 4)
    for i in range(n + 1 if DET[0] >= 1 else 3):
        x = x0 + (x1 - x0) * i / (n if DET[0] >= 1 else 2)
        strang([(x, y0, z), (x, y0 - (.07 if DET[0] >= 1 else 0), z + h * .35), (x, y0, z + h)], .014, m, 4, sm=2 if DET[0] >= 1 else 0)
    for y in np.linspace(y0, y1, 4)[1:] if DET[0] >= 1 else ():
        for x in (x0, x1):
            strang([(x, y, z), (x, y, z + h)], .014, m, 4)


def schluss(A, name, H, reach=1.5):
    A.part("body")
    R = rs("krumm", name)
    return krumm(ao(A, reach), H, lean=R.uniform(-.26, .26), bauch=R.uniform(.012, .030), kopf=R.uniform(.0, .025), dreh=R.uniform(-.018, .018))


def haus_ziegel():
    """Altes Lagerhaus: Backstein, grosse Bogenfenster, Rolltor, Feuerleiter, Wassertank auf dem Dach"""
    A = Asset("haus_ziegel")
    rnd.seed(31)
    H, nah = 10.4, DET[0] >= 1
    og = [(x, z, 1.75, 2.05) for z in (5.0, 8.15) for x in (-2.85, 0, 2.85)]
    lo = {"vorn": og + [(-2.75, 1.50, 2.5, 2.7), (.25, 1.42, 1.15, 2.4), (2.75, 1.75, 1.9, 1.7)], "links": [(0, z, 1.5, 1.9) for z in (5.0, 8.15)], "hinten": rueckseite((5.0, 8.15))}
    flaechen(8.8, 6.6, .3, H, "ziegel", lo, ecken="ziegel", seed=5)
    klotz((0, 0, .20), (9.1, 6.9, .62), "concrete", None, .04, ton=.4)
    for s, l in seiten(8.8, 6.6).items():
        with l:
            b = 4.4 if s in ("vorn", "hinten") else 3.3
            for z, h, v in ((3.32, .16, .09), (3.18, .10, .05), (6.62, .14, .08)):   # Bänder aus vorgezogenen Ziegeln
                relief((0, -v / 2, z), (b * 2 + v * 2, v, h), "ziegel", .012, ton=.35)
            if nah and s in ("vorn", "rechts", "links"):   # Zahnfries unter der Traufe
                for i in range(int(b * 2 / .42)):
                    relief((-b + .21 + i * .42, -.06, H - .30), (.20, .14, .30), "ziegel", .012, ton=rnd.uniform(.3, .7))
                for x in ((-1.43, 1.43) if s == "vorn" else ()):   # Lisenen
                    relief((x, -.06, 6.9), (.36, .14, 6.5), "ziegel", .015, ton=.5)
                for x, z in ((-3.9, 3.95), (3.9, 3.95), (-1.43, 6.95), (1.43, 6.95)) if s == "vorn" else ((-2.6, 3.95), (2.6, 6.95)):   # Ankerplatten
                    drehteil([(.17, 0), (.17, .03), (.05, .05), (0, .055)], "iron", 10, (x, -.10, z), (0, -1, 0), ton=.3)
            if s in ("vorn", "links", "hinten"):
                for x, z, w, h in lo[s]:
                    if z > 3.4:
                        fenster(x, z, w, h, "navy" if s != "hinten" else "post", "bank", rnd.random() < .22, None, False, None, (2, 3) if s == "vorn" else (1, 2), None, bogen=False)
                        if nah and s != "hinten":
                            for i in range(7):   # Rollschicht als Bogen
                                a = (i - 3) * .155
                                R_ = (w + .2) / (2 * math.sin(.155 * 3.5))
                                relief((x + R_ * math.sin(a), -.05 - (.03 if i == 3 else 0), z + h / 2 + .14 + R_ * (math.cos(a) - math.cos(.155 * 3.5))), (R_ * .155 - .015, .10, .34 + (.08 if i == 3 else 0)), "bank" if i == 3 else "ziegel", .015, a, ton=rnd.uniform(.35, .7))
            if s == "rechts":
                reklame([("TRESORE", .86), ("MEISTENS DICHT", .46)], "tresor")
            if s == "vorn":
                klapp(-2.75, 1.50, 2.5, 2.7, "steel", .30), relief((-2.75, -.05, 2.98), (2.95, .20, .26), "iron", .02)
                for q in (-1.42, 1.42):
                    relief((-2.75 + q, -.06, 1.45), (.20, .20, 2.8), "iron", .02), relief((-2.75 + q, -.18, .55), (.26, .06, .9), "red", .01)
                klotz((-3.2, .5, .62), (.7, .6, .6), "plank", (0, 0, .2), .012), klotz((-2.35, .55, .55), (.8, .6, .45), "plank2", (0, 0, -.1), .012), relief((-2.75, -.36, .22), (2.7, .5, .30), "concrete", .03)
                tuer(.25, .22, 1.15, 2.4, "navy", "post", "fuellung", True), fenster(2.75, 1.75, 1.9, 1.7, "navy", "bank", True, None, False, "bank", (2, 1), None, gitter=True)
                with lage((.25, -.32, 2.98)):
                    strang([(0, .3, .1), (0, 0, .16), (0, -.02, 0)], .022, "iron", 5, sm=2), drehteil([(.04, .02), (.16, -.10), (.17, -.12), (.03, -.03)], "navy", 12, (0, -.02, 0)), eik((0, -.02, -.11), (.06, .06, .07), "lamp", 8, 5)
                # Feuerleiter im Zickzack
                for z in (3.95, 7.10):
                    for i in range(5 if nah else 1):
                        brett((-1.35, -.18 - i * .155, z), (4.05, -.18 - i * .155, z), .125 if nah else .72, .03, "iron", fase=.006, up=(0, 0, 1)) if nah else relief((1.35, -.45, z), (5.4, .75, .05), "iron", 0)
                    for x in (-1.2, 1.4, 3.9):
                        strang([(x, 0, z - .75), (x, -.78, z - .03)], .028, "iron", 4)
                    gelaender(-1.35, 4.05, -.82, -.02, z, .92, "iron", 12)
                for z0, z1, xa, xb in ((3.98, 7.10, .1, 3.0),):
                    for y in (-.32, -.72):
                        brett((xa, y, z0 + .02), (xb, y, z1), .16, .035, "iron", up=(0, 1, 0), fase=.006)
                    for i in range(11 if nah else 0):
                        t = (i + .5) / 11
                        klotz((xa + (xb - xa) * t, -.52, z0 + (z1 - z0) * t + .04), (.27, .38, .03), "iron", None, .005)
                    strang([(xa, -.74, z0 + .92), (xb, -.74, z1 + .85)], .020, "iron", 4)
                for q in (3.35, 3.75):
                    strang([(q, -.70, 2.55), (q, -.70, 3.95)], .022, "iron", 4)
                for i in range(4 if nah else 0):
                    strang([(3.35, -.70, 2.65 + i * .33), (3.75, -.70, 2.65 + i * .33)], .016, "iron", 4)
                pflanze((-.95, -.45, 4.22), .24, "leaf2", 16, "hatrot", 3), drehteil([(.15, 3.97), (.20, 4.20), (.17, 4.20), (.16, 4.12), (0, 4.12)], "dachrot", 10, (-.95, -.45, 0))
    # Attika, Tank, Aufzugshaus
    gesims(8.8, 6.6, H - .02, "ziegel", .30, .16)
    for s, l in seiten(8.9, 6.7).items():
        with l:
            b = 4.45 if s in ("vorn", "hinten") else 3.35
            relief((0, .10, H + .62), (b * 2, .30, .74), "ziegel", .015, ton=.5, frei=True), relief((0, .10, H + 1.03), (b * 2 + .16, .44, .13), "bank", .025, ton=.5, frei=True)
            if s == "vorn":
                blech([(-1.5, H + 1.0), (1.5, H + 1.0), (1.25, H + 1.45), (.55, H + 1.85), (-.55, H + 1.85), (-1.25, H + 1.45)], 1, -.06, .26, "ziegel", .03), zahnzeichen((0, -.07, H + 1.32), .36, "bank", "tooth")
    fertig([(-4.3, -3.2, H + .30), (4.3, -3.2, H + .30), (4.3, 3.2, H + .30), (-4.3, 3.2, H + .30)], [(0, 1, 2, 3)], "concrete", ton=.3)
    for x, y in ((.6, -.7), (2.6, -.7), (.6, 1.3), (2.6, 1.3)):
        rundholz((x, y, H + .25), (1.6 + (x - 1.6) * .86, .3 + (y - .3) * .86, H + 1.75), .09, .08, "rail", 7, enden="", seed=int(x * 9))
    for a, b_ in (((.6, -.7), (2.6, -.7)), ((2.6, -.7), (2.6, 1.3)), ((2.6, 1.3), (.6, 1.3)), ((.6, 1.3), (.6, -.7))):
        brett((*a, H + .5), (*b_, H + 1.5), .10, .05, "rail", up=(a[1] - b_[1], b_[0] - a[0], 0))
    klotz((1.6, .3, H + 1.78), (2.7, 2.7, .12), "plank2", None, .02)
    n = 18 if nah else 9
    for i in range(n):
        a = 6.283185 * (i + .5) / n
        relief((1.6 + 1.20 * math.sin(a), .3 - 1.20 * math.cos(a), H + 2.72), (2 * 1.24 * math.sin(math.pi / n) - .012, .08, 1.78 + .03 * (i % 3)), "plank" if i % 4 else "holzgrau", .010, A=_R((0, 0, a)), ton=rnd.uniform(0, 1))
    for z in (2.02, 2.60, 3.35):
        drehteil([(1.245, z - .03), (1.27, z - .025), (1.27, z + .025), (1.245, z + .03)], "iron", 20, (1.6, .3, H), ton=.35)
    drehteil([(1.42, 3.56), (1.45, 3.60), (.08, 4.35), (.10, 4.42), (0, 4.50)], "steel", 16, (1.6, .3, H), crease=20, ton=.4), drehteil([(0, 3.52), (1.42, 3.56)][::-1], "dunkel", 16, (1.6, .3, H))
    klotz((-2.4, 1.0, H + .95), (2.0, 2.0, 1.4), "ziegel", None, .02), klotz((-2.4, 1.0, H + 1.70), (2.3, 2.3, .13), "bank", None, .02), relief((-2.4, -.02, H + .85), (.8, .06, 1.15), "navy", .012)
    kamin(-3.6, 2.4, H + .2, H + 2.1, .55, "ziegel", 2, .03)
    return schluss(A, "ziegel", H)


def haus_rose():
    """Nudelhaus: rosa Putz, Erker über zwei Geschosse, Tonnendach mit Gaube und Laden unten"""
    A = Asset("haus_rose")
    rnd.seed(47)
    H, nah = 9.9, DET[0] >= 1
    og = [(x, z, 1.1, 1.75) for z in (4.95, 7.95) for x in (-3.35, 3.35)]
    lo = {"vorn": og + [(-2.85, 1.42, 1.15, 2.4), (1.2, 1.65, 4.6, 2.5)], "rechts": [(x, z, 1.1, 1.65) for z in (4.95, 7.95) for x in (-1.4, 1.4)], "hinten": rueckseite((4.95, 7.95))}
    flaechen(8.8, 6.6, .3, H, "putzrose", lo, ecken="bank", seed=9)
    klotz((0, 0, .20), (9.1, 6.9, .62), "concrete", None, .04, ton=.4)
    gesims(8.8, 6.6, 3.28, "bank", .22, .16), gesims(8.8, 6.6, H - .05, "bank", .40, .34, zahn=.62)
    for s, l in seiten(8.8, 6.6).items():
        with l:
            if s == "links":
                reklame([("ZAHNARZT", .82), ("FÜR GROSSE FÄLLE", .41)], "zahn")
            else:
                fensterreihe([q for q in lo[s] if q[1] > 3.4], "post", laden="plum" if s == "vorn" else None, bogen=s != "hinten")
            if s != "vorn":
                continue
            # Erker: drei Seiten, Kupferhaube, unten Konsole
            E = [(-1.75, 0), (-1.15, -.72), (1.15, -.72), (1.75, 0)]
            for a, b_ in zip(E, E[1:]):
                d = np.array((b_[0] - a[0], b_[1] - a[1]))
                L = np.linalg.norm(d)
                with lage(((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2, 0), math.atan2(d[1], d[0])):
                    fe = [(0, z, L - .44, 1.75) for z in (4.95, 7.70)] if L < 1.5 else [(x, z, .92, 1.75) for z in (4.95, 7.70) for x in (-.56, .56)]
                    wand(-L / 2, L / 2, 3.75, 9.0, "putzrose", fe, .12, raster=2)
                    for q in fe:
                        fenster(*q, "post", "bank", rnd.random() < .3, fasche="cream", sprossen=(1, 1), tief=.12, vorhang="paper", kasten=q[1] < 6 and L > 1.5 and q[0] < 0)
                    relief((0, -.03, 6.32), (L - .1, .07, .62), "cream", .03), relief((0, -.03, 9.0), (L + .10, .16, .24), "bank", .03), relief((0, -.03, 3.80), (L + .08, .14, .22), "bank", .03)
                    if L > 1.5:
                        for q in (-.56, .56):
                            drehteil([(.13, 0), (.15, .02), (.10, .045), (0, .05)], "rose", 12, (q, -.06, 6.32), (0, -1, 0))
            hb = [(1.85, .04), (1.22, -.82), (-1.22, -.82), (-1.85, .04)]
            fertig([(x, y, 9.08) for x, y in hb] + [(x * .72, y * .62 + .02, 9.42) for x, y in hb] + [(x * .2, .02, 9.66) for x, y in hb], [(i + 1, i, i + 4, i + 5) for i in range(3)] + [(i + 5, i + 4, i + 8, i + 9) for i in range(3)], "dachplum", crease=20)
            fertig([(-1.75, 0, 3.72), (-1.15, -.72, 3.72), (1.15, -.72, 3.72), (1.75, 0, 3.72), (-.9, 0, 3.32), (.9, 0, 3.32)], [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5)][::1], "bank", crease=20)
            tuer(-2.85, .22, 1.15, 2.4, "plum", "post", "fuellung", True, schild_=None)
            schaufenster(1.2, 1.65, 4.6, 2.5, "post", (lambda: (drehteil([(.12, 0), (.22, .16), (.26, .20), (.20, .20), (0, .17)], "blue", 14), [strang([(-.14 + i * .05, -.02, .19), (-.10 + i * .05, .02, .30 + .02 * (i % 2)), (-.02 + i * .04, 0, .19)], .016, "straw", 4, sm=2) for i in range(6)]), lambda: [strang([(-.2 + i * .05, 0, .0), (-.2 + i * .055, 0, .62)], .014, "straw", 4) for i in range(8)], lambda: (drehteil([(.14, 0), (.20, .34), (.17, .34), (.16, .30), (0, .30)], "steel", 14), eik((0, 0, .30), (.17, .17, .10), "straw", 12, 6))), True, "plum", seed=1)
            relief((1.2, -.10, 3.12), (4.9, .22, .62), "plum", .03), relief((1.2, -.20, 3.12), (4.6, .04, .44), "plum", .02, ton=.65), text("NUDELN", (1.2, -.235, 3.12), .46, "mail", .02)
            markise(1.2, -.18, 2.78, 4.7, "mail", "plum", .92)
            # Nasenschild: Schüssel mit Stäbchen
            ausleger(-1.95, 3.95, .85, lambda: (drehteil([(.13, -.62), (.15, -.60), (.31, -.36), (.34, -.30), (.30, -.29), (0, -.33)], "red", 16), [strang([(-.2 + i * .08, -.06 * (i % 2), -.31), (-.16 + i * .08, .04, -.20), (-.10 + i * .08, 0, -.31)], .022, "straw", 5, sm=2) for i in range(5)], strang([(-.05, .08, -.32), (.24, .02, .10)], .014, "holzhell", 4), strang([(.03, .08, -.32), (.31, .02, .08)], .014, "holzhell", 4)))
    # Tonnendach aus Blechbahnen, gemauerte Giebel, Gaube
    R_, hh = 3.42, 2.75
    fl = lambda a: (math.cos(a) * R_, H + .30 + math.sin(a) * hh)
    k = 14 if nah else 7
    for j in range(8 if nah else 1):
        n = 8 if nah else 1
        x0, x1 = -4.36 + 8.72 * j / n, -4.36 + 8.72 * (j + 1) / n - (.02 if nah else 0)
        V = [(x, *fl(math.pi * i / k)) for x in (x0, x1) for i in range(k + 1)]
        fertig(V, [(i + 1, i + k + 2, i + k + 1, i) for i in range(k)], "dachplum", crease=60, ton=.35 + .3 * (j * 7 % 5) / 5)
        if nah and j:
            strang([(x0 - .01, *fl(math.pi * i / 10)) for i in range(11)], .045, "dachplum", 5, ton=.3)
    for s in (-1, 1):
        bogen = [(math.cos(a) * 3.52, H + .28 + math.sin(a) * 2.92) for a in np.linspace(0, math.pi, 15 if nah else 8)]
        with lage((s * 4.36, 0, 0), math.pi / 2 * s):
            blech([(3.52, H + .1)] + bogen[1:-1] + [(-3.52, H + .1)], 1, -.10, .12, "putzrose", .02)
            strang([(x, -.02, z) for x, z in bogen], .13, "bank", 6, ton=.5)
            drehteil([(.56, 0), (.74, .0), (.74, .06), (.56, .06)], "bank", 18, (0, -.10, H + 1.55), (0, -1, 0), zu=True), drehteil([(.56, .01), (0, .012)], "glass", 18, (0, -.10, H + 1.55), (0, -1, 0)), relief((0, -.13, H + 1.55), (.06, .05, 1.1), "post", .008), relief((0, -.13, H + 1.55), (1.1, .05, .06), "post", .008)
    with lage((0, -2.95, 0)):
        klotz((0, 1.0, H + 1.45), (1.9, 2.2, 1.6), "putzrose", None, .02), fenster(0, H + 1.45, 1.15, 1.15, "post", "bank", True, fasche="cream", tief=-.08), relief((0, -.16, H + .72), (2.1, .3, .14), "bank", .02)
        if nah:
            strang([(1.1 * math.cos(a), 1.0, H + 2.20 + .55 * math.sin(a)) for a in np.linspace(0, math.pi, 9)], 1, "dachplum", flach=(2.5, .10), up=lambda p: (p[0], 0, p[2] - H - 2.0), ende="plan")
        else:
            klotz((0, 1.0, H + 2.4), (2.2, 2.4, .3), "dachplum", None, 0)
        blech([(1.0 * math.cos(a), H + 2.2 + .5 * math.sin(a)) for a in np.linspace(0, math.pi, 9)], 1, -.09, .0, "cream", .01)
    kamin(-3.2, 1.6, H + 1.6, H + 4.2, .62, "ziegel", 2, -.03), kamin(3.4, -1.0, H + 2.0, H + 3.7, .5, "ziegel", 1, .04)
    return schluss(A, "rose", H)


def haus_sand():
    """Eckhaus mit Turm: Sandputz, runder Erkerturm mit Kegeldach, zwei Balkone, steiles Mansarddach"""
    A = Asset("haus_sand")
    rnd.seed(13)
    H, nah = 9.4, DET[0] >= 1
    og = [(x, z, 1.15, 2.1) for z in (4.85, 7.75) for x in (-.55, 2.6)]
    lo = {"vorn": og + [(-.55, 1.42, 1.2, 2.4), (2.55, 1.75, 2.2, 1.75)], "links": [(1.0, z, 1.1, 1.75) for z in (4.85, 7.75)], "hinten": rueckseite((4.85, 7.75))}
    flaechen(8.8, 6.6, .3, H, "putzsand", lo, seed=21)
    klotz((0, 0, .20), (9.1, 6.9, .62), "feldstein", None, .04, ton=.4)
    for s, l in seiten(8.8, 6.6).items():
        with l:
            b = 4.4 if s in ("vorn", "hinten") else 3.3
            for i in range(5 if nah and s in ("vorn", "links", "rechts") else 0):   # Bossen im Erdgeschoss
                z = .74 + i * .54
                for x0, x1 in ([(-2.4, -1.35), (.25, 1.25), (3.85, b)] if s == "vorn" and z < 2.8 else [(-b, b)] if s != "vorn" else [(-2.4, b)]):
                    relief(((x0 + x1) / 2, -.03, z), (x1 - x0 - .02, .08, .50), "putzsand", .03, ton=rnd.uniform(.4, .65))
            relief((0, -.06, 3.30), (b * 2 + .16, .16, .24), "bank", .03)
            if s == "rechts":
                reklame([("GURTE", 1.1), ("SOLANGE ES HÄLT", .46)], "gurt")
            elif s != "vorn":
                fensterreihe(lo[s], "post", laden="leaf3" if s == "links" else None)
            else:
                for x, z, w, h in og:
                    fenster(x, z, w, h, "post", "bank", rnd.random() < .3, None, fasche="bank", bogen=True, sprossen=(1, 2))
                tuer(-.55, .22, 1.2, 2.4, "leaf3", "bank", "fuellung", True), fenster(2.55, 1.75, 2.2, 1.75, "post", "bank", True, None, True, "bank", (2, 1))
                for z, x0, x1 in ((3.62, 1.55, 3.75), (6.52, -1.65, 3.75)):   # Balkone
                    klotz(((x0 + x1) / 2, -.42, z), (x1 - x0, .92, .17), "bank", None, .035, ton=.5)
                    for x in np.arange(x0 + .25, x1, 1.05):
                        blech([(0, 0), (.0, -.42), (-.12, -.40), (-.55, -.10), (-.62, 0)][::1], 0, x - .09, x + .09, "bank", .02, M=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, z - .08]]), ton=.5)
                    gelaender(x0 + .06, x1 - .06, -.82, -.02, z + .08, .92, "iron", 9 if x1 - x0 < 3 else 16)
                    for x in (x0 + .5, x1 - .6):
                        drehteil([(.15, 0), (.20, .22), (.17, .22), (.16, .16), (0, .16)], "dachrot", 9, (x, -.55, z + .09)), pflanze((x, -.55, z + .44), .27, "leaf2", 16, ("rose", "hatrot")[int(x) % 2], int(x * 9 + z), .4)
                strang([(1.75, -.75, 7.35), (2.7, -.79, 7.28), (3.6, -.75, 7.35)], .010, "garn", 4)
                for i, m in enumerate(("cloud", "red", "cloud")):   # Wäsche am oberen Balkon
                    relief((2.1 + i * .55, -.76, 7.02), (.42, .03, .52), m, .01, rnd.uniform(-.05, .05))
    gesims(8.8, 6.6, H - .05, "bank", .42, .34, zahn=.70)
    # Runder Turm an der linken Vorderecke
    T, r = (-3.35, -2.35), 1.42
    drehteil([(0, .0), (r + .16, .0), (r + .16, .60), (r + .02, .66), (r, 3.18), (r + .14, 3.24), (r + .14, 3.40), (r, 3.46), (r, 6.30), (r + .09, 6.36), (r + .09, 6.50), (r, 6.56), (r, 9.85), (r + .16, 9.95), (r + .30, 10.18), (r + .30, 10.30), (0, 10.3)], "putzsand", 26 if nah else 14, (*T, 0), crease=30, ton=.5)
    for z in (1.85, 4.85, 7.75):
        for a in (-1.25, -.42, .42) if nah else (-.9, .1):
            with lage((T[0] + r * math.sin(a), T[1] - r * math.cos(a), 0), a):
                w = .72
                relief((0, .02, z), (w + .26, .14, 1.95), "bank", .03), relief((0, -.06, z), (w, .04, 1.65), "stube" if (z > 7 and a > 0) else "glass", 0), relief((0, -.085, z), (.05, .04, 1.65), "post", .006), relief((0, -.085, z + .25), (w, .04, .05), "post", .006), relief((0, -.09, z - .95), (w + .34, .22, .11), "bank", .02)
    m_ = 9 if nah else 5   # Kegeldach aus Schindelringen, Spitze gekrümmt
    for i in range(m_):
        t0, t1 = i / m_, (i + 1) / m_
        kr = lambda t: (.26 * t ** 3, .02)
        rr = lambda t: (r + .42) * (1 - t) ** .86 + .03
        d = drehteil([(rr(t0) + .05, 10.26 + 3.3 * t0 - .05), (rr(t1), 10.26 + 3.3 * t1)], "dachblau", 20 if nah else 12, (T[0] + kr(t0)[0], T[1], 0), crease=20, ton=.35 + .3 * (i % 2))
    drehteil([(.05, 0), (.13, .10), (.05, .22), (.03, .5), (0, .75)], "chrome", 9, (T[0] + .25, T[1], 13.5))
    # Mansarddach mit zwei Gauben
    a0, a1 = [(-4.75, -3.55), (4.75, -3.55), (4.75, 3.55), (-4.75, 3.55)], [(-3.75, -2.55), (3.75, -2.55), (3.75, 2.55), (-3.75, 2.55)]
    for i in range(4):
        p, q = np.array((*a0[i], H + .38)), np.array((*a0[(i + 1) % 4], H + .38))
        c, e = np.array((*a1[i], H + 2.45)), np.array((*a1[(i + 1) % 4], H + 2.45))
        u = (q - p) / np.linalg.norm(q - p)
        up = c - p - u * np.dot(c - p, u)
        L = np.linalg.norm(q - p)
        if nah and i != 2:
            n = 6
            for j in range(n):   # Schindelreihen, nach oben schmaler
                t0, t1 = j / n, (j + 1.12) / n
                f = 1.0 / L
                x0 = np.dot(c - p, u)
                l, r_ = p + up * t0 + u * x0 * t0, q + up * t0 - u * x0 * t0
                nn = np.cross(u, up / np.linalg.norm(up))
                cnt = max(4, int(np.linalg.norm(r_ - l) / .50))
                for z in range(cnt):
                    a_, b_ = l + (r_ - l) * (z + .015) / cnt, l + (r_ - l) * (z + .985) / cnt
                    h_ = up * (t1 - t0) * rnd.uniform(.96, 1.03)
                    o = nn * rnd.uniform(.05, .08)
                    k_ = rnd.uniform(.3, .7)
                    fertig([a_ + o, b_ + o, b_ + h_ + nn * .012, a_ + h_ + nn * .012, a_, b_], [(0, 1, 2, 3), (4, 5, 1, 0)], "dachblau", ton=k_)
        fertig([p, q, e, c], [(0, 1, 2, 3)], "dachblau" if not nah or i == 2 else "dunkel", ton=.4)
    klotz((0, 0, H + 2.52), (7.8, 5.4, .22), "bank", None, .04), fertig([(-3.7, -2.5, H + 2.64), (3.7, -2.5, H + 2.64), (3.7, 2.5, H + 2.64), (-3.7, 2.5, H + 2.64)], [(0, 1, 2, 3)], "concrete", ton=.3)
    for x in (.1, 2.7):
        with lage((x, -3.35, 0)):
            klotz((0, .7, H + 1.25), (1.35, 1.5, 1.5), "cream", None, .02), fenster(0, H + 1.25, .85, 1.1, "post", "bank", x < 1, fasche=None, tief=-.08, vorhang="paper")
            blech([(-.85, H + 1.95), (.85, H + 1.95), (0, H + 2.60)], 1, -.16, 1.2, "dachblau", .03)
    kamin(1.6, 1.4, H + 2.4, H + 4.3, .62, "ziegel", 2, .02), kamin(-1.9, 1.7, H + 2.4, H + 3.8, .5, "ziegel", 1, -.05)
    return schluss(A, "sand", H)


def haus_pflaume():
    """Kaufmannshaus: pflaumenblauer Putz, Treppengiebel, hohe schmale Fenster, Kranbalken und Riesenknöpfe"""
    A = Asset("haus_pflaume")
    rnd.seed(23)
    H, nah = 9.6, DET[0] >= 1
    og = [(x, 4.95, 1.0, 1.9) for x in (-3.3, -1.1, 1.1, 3.3)] + [(x, 7.85, 1.0, 1.7) for x in (-3.3, -1.1, 1.1, 3.3)]
    lo = {"vorn": og + [(3.05, 1.42, 1.15, 2.4), (-1.05, 1.65, 4.6, 2.5)], "rechts": [(x, z, 1.05, 1.65) for z in (4.95, 7.85) for x in (-1.4, 1.4)], "hinten": rueckseite((4.95, 7.85))}
    flaechen(8.8, 6.6, .3, H, "putzplum", lo, ecken="sand", seed=33)
    klotz((0, 0, .20), (9.1, 6.9, .62), "concrete", None, .04, ton=.4)
    gesims(8.8, 6.6, 3.28, "sand", .22, .14)
    for s, l in seiten(8.8, 6.6).items():
        with l:
            b = 4.4 if s in ("vorn", "hinten") else 3.3
            relief((0, -.05, 6.45), (b * 2 + .1, .12, .15), "sand", .02)
            if s == "links":
                reklame([("HOLZ", 1.2), ("IST EIN SNACK", .52)], "stamm")
            else:
                fensterreihe([q for q in lo[s] if q[1] > 3.4], "sand", "sand", laden="mint" if s == "vorn" else None, art="brett", fasche="sand" if s != "vorn" else None)
            if s == "vorn":
                tuer(3.05, .22, 1.15, 2.4, "mint", "sand", "fuellung", True)
                schaufenster(-1.05, 1.65, 4.6, 2.5, "sand", (lambda: knopf(.26, "rose"), lambda: (knopf(.17, "blue"), None), lambda: knopf(.30, "red"), lambda: knopf(.20, "cream")), False, "mint", felder=4)
                relief((-1.05, -.10, 3.12), (4.9, .22, .62), "mint", .03), text("KNÖPFE", (-1.05, -.225, 3.12), .46, "mail", .02)
                markise(-1.05, -.18, 2.78, 4.7, "mail", "mint", .92, zerr=.10)
                for x, z, r, m in ((-3.9, 3.95, .30, "red"), (1.95, 3.98, .22, "cream")):   # Knöpfe an der Wand, mit Faden
                    with lage((x, -.02, z - r)):
                        knopf(r, m)
    # Staffelgiebel vorn und hinten
    st = [(4.4, 0), (4.4, .85), (3.45, .85), (3.45, 1.65), (2.5, 1.65), (2.5, 2.45), (1.55, 2.45), (1.55, 3.25), (.72, 3.25), (.72, 3.75)]
    for s, y in (("vorn", -3.3), ("hinten", 3.3)):
        with lage((0, y, 0), WAND[s]):
            P = [(x, H + z) for x, z in st] + [(-x, H + z) for x, z in reversed(st)]
            blech(P, 1, -.02, .34, "putzplum", 0, ton=.5)
            for x, z, w in ((3.92, .85, 1.0), (2.97, 1.65, 1.0), (2.02, 2.45, 1.0), (1.13, 3.25, .92)):
                for q in (-1, 1):
                    klotz((q * x, .16, H + z + .06), (w, .56, .14), "sand", None, .025, ton=rnd.uniform(.4, .7))
            klotz((0, .16, H + 3.81), (1.62, .56, .14), "sand", None, .025), drehteil([(.06, 0), (.18, .12), (.20, .24), (.12, .38), (0, .42)], "sand", 10, (0, .16, H + 3.88))
            if s == "vorn":
                relief((0, -.05, H + 1.05), (1.25, .10, 1.55), "sand", .03), relief((0, -.09, H + 1.05), (1.0, .06, 1.3), "mint", .015), relief((0, -.13, H + 1.05), (.07, .05, 1.3), "mint", .01), relief((0, -.13, H + 1.05), (1.0, .05, .09), "iron", .008)
                for x in (-2.0, 2.0):
                    drehteil([(.34, 0), (.48, 0), (.48, .06), (.34, .06)], "sand", 16, (x, -.02, H + 1.0), (0, -1, 0), zu=True), drehteil([(.34, .01), (0, .012)], "glass", 16, (x, -.02, H + 1.0), (0, -1, 0)), relief((x, -.05, H + 1.0), (.05, .04, .66), "sand", .006), relief((x, -.05, H + 1.0), (.66, .04, .05), "sand", .006)
                zahnzeichen((0, -.04, H + 2.75), .34, "sand", "tooth")
                brett((0, .4, H + 2.15), (0, -1.0, H + 2.20), .16, .18, "rail", up=(1, 0, 0)), strang([(0, -.92, H + 2.1), (0, -.92, H + .35)], .016, "garn", 4)
                with lage((0, -.92, H + .02)):   # Der Knopf hängt noch am Kran
                    drehteil([(0, .03), (.24, .02), (.27, .06), (.34, .06), (.37, .0), (.37, -.06), (0, -.06)][::-1], "red", 20, axis=(0, -1, 0), crease=40)
                    strang([(0, 0, .33), (-.10, -.07, .10)], .012, "garn", 4), strang([(0, 0, .33), (.10, -.07, .10)], .012, "garn", 4)
    with lage((0, 0, 0)):
        satteldach(8.2, 6.0, H - .05, 3.05, "dachrot", (0, 0), (.25, -.02), 0, "biber", 41, 1, .10, .56, .50)
    kamin(-1.9, 1.2, H + 1.4, H + 4.0, .62, "ziegel", 2, .03)
    with lage((2.55, -.2, H + 1.25)):   # Dachluke mit Katze, die eigentlich ein Biber ist
        klotz((0, 0, .32), (1.0, 1.1, .7), "sand", None, .02), relief((0, -.56, .36), (.72, .04, .46), "lamp", 0), klotz((0, 0, .72), (1.2, 1.35, .10), "dachrot", (0, .16, 0), .02)
    return schluss(A, "pflaume", H)


def haus_mint():
    """Teehaus: jedes Geschoss kragt weiter aus, Fachwerk in Mint, steiles Walmdach, Teekanne als Schild"""
    A = Asset("haus_mint")
    rnd.seed(59)
    H, nah = 9.6, DET[0] >= 1
    # Erdgeschoss aus Feldstein, Obergeschosse aus Fachwerk
    lo = {"vorn": [(-2.75, 1.42, 1.15, 2.35), (1.15, 1.65, 4.2, 2.4)], "links": [(0, 1.9, .9, .9)]}
    flaechen(8.5, 6.2, .3, 3.25, "bank", lo, seed=51)
    klotz((0, 0, .20), (8.9, 6.6, .62), "feldstein", None, .04, ton=.4)
    for s, l in seiten(8.5, 6.2).items():
        with l:
            b = 4.25 if s in ("vorn", "hinten") else 3.1
            R = rs("fs", s)
            for r in range(5 if nah and s != "hinten" else 0):   # Quader
                z, x = .72 + r * .52, -b
                while x < b - .05:
                    w = min(R.uniform(.6, 1.15), b - x)
                    w = b - x if b - x - w < .3 else w
                    if not any(abs(x + w / 2 - q[0]) < (w + q[2]) / 2 + .02 and abs(z - q[1]) < (.5 + q[3]) / 2 for q in lo.get(s, ())):
                        relief((x + w / 2, -.02, z), (w - .025, .09, .49), "bank", .035, R.uniform(-.01, .01), ton=R.uniform(.3, .75))
                    x += w
            if s == "links":
                fenster(0, 1.9, .9, .9, "post", "rail", fasche="rail", gitter=True)
            if s == "vorn":
                tuer(-2.75, .22, 1.15, 2.35, "plum", "rail", "bretter")
                schaufenster(1.15, 1.65, 4.2, 2.4, "rail", (lambda: kanne(1.0, "mint"), lambda: [drehteil([(.10, 0), (.12, .02), (.12, .22), (.10, .24), (0, .24)], m, 10, (-.18 + i * .18, 0, .25 * j)) for i, m in enumerate(("red", "blue", "leaf3")) for j in range(2)], lambda: kanne(.85, "rose")), True, "plum")
                relief((1.15, -.12, 3.05), (4.4, .22, .56), "plum", .03), text("TEE", (1.15, -.245, 3.05), .46, "mail", .02), markise(1.15, -.22, 2.72, 4.3, "mail", "plum", .90)
    for g, (z0, z1, w, d) in enumerate(((3.25, 6.45, 9.0, 6.6), (6.45, H, 9.45, 7.0))):
        c = (0, (6.6 - d) / 2 * .3, 0)
        fe = {"vorn": [(x, z0 + 1.62, 1.05, 1.5) for x in (-3.0, -1.0, 1.0, 3.0)], "links": [(x, z0 + 1.62, 1.0, 1.4) for x in (-1.5, 1.5)], "hinten": [(x, z0 + 1.62, 1.1, 1.4) for x in (-2.2, 2.2)]}
        flaechen(w, d, z0, z1, "putzmint", fe, c, seed=60 + g, tief=.14)
        for s, l in seiten(w, d, c).items():
            with l:
                b = (w if s in ("vorn", "hinten") else d) / 2
                relief((0, -.05, z0 + .12), (b * 2 + .20, .20, .28), "rail", .025, ton=.4), balken((-b, z1 - .12), (b, z1 - .12), .20, .11)
                if s == "rechts":
                    if g == 1:
                        with lage((0, .02, 0)):
                            reklame([("ZAHNARZT", .82), ("AUCH NACHTS", .52)], "zahn")
                    for x in (-b + .10, b - .10):
                        balken((x, z0 + .2), (x, z1 - .2), .18, .10)
                    continue
                xs = {"vorn": (-b + .10, -2.0, 0, 2.0, b - .10), "links": (-b + .10, 0, b - .10), "hinten": (-b + .10, 0, b - .10)}[s]
                for x in xs:
                    balken((x, z0 + .2), (x, z1 - .2), .18, .10)
                balken((-b, z0 + .80), (b, z0 + .80), .15, .09) if s != "hinten" else None
                if nah and s == "vorn":
                    for i, x in enumerate((-3.0, -1.0, 1.0, 3.0)):   # Brüstungsfelder: Andreaskreuz und Raute im Wechsel
                        if (i + g) % 2:
                            balken((x - .85, z0 + .30), (x + .85, z0 + .72), .11, .07), balken((x - .85, z0 + .72), (x + .85, z0 + .30), .11, .07)
                        else:
                            for q in (-1, 1):
                                balken((x + q * .42, z0 + .28), (x, z0 + .73), .10, .07) if q < 0 else balken((x + .42, z0 + .28), (x, z0 + .73), .10, .07)
                    for i in range(9):
                        klotz((-b + .3 + (b * 2 - .6) * i / 8, .10, z0 - .10), (.15, .60, .17), "rail", None, .016, ton=rnd.uniform(.2, .8))
                for i, q in enumerate(fe.get(s, ())):
                    fenster(*q, "post", "rail", rnd.random() < .22, "plum" if s == "vorn" and g == 0 else None, s == "vorn" and i in (0, 2) and g == 1, "rail", tief=.14, art="brett", schief=.05 if i == 3 else 0)
    # Nasenschild: Teekanne
    with lage((0, -3.35, 0)):
        ausleger(-1.35, 3.95, 1.0, _kannenschild)
    # Walmdach: First quer, unten weit, mit Gauben
    satteldach(9.6, 7.1, H + .02, 3.5, "dachrot", (0, (6.6 - 7.0) / 2 * .3), (.50, .42), 0, "biber", 71, 1, .20, .72, .60, quer=True)
    for s, x in (("rechts", 4.78), ("links", -4.78)):
        with lage((x, 0, 0), WAND[s]):
            giebel(-3.5, 3.5, H + .02, H + 3.45, "holzgrau", 0, -.02, "schalung" if nah and s == "rechts" else "putz", 3)
            fenster(0, H + 1.35, 1.0, 1.2, "post", "rail", s == "links", fasche="rail", tief=-.10, vorhang="paper")
    for x in (-2.4, .3, 2.9):   # Schleppgauben
        with lage((x, -3.05, 0)):
            klotz((0, .75, H + .95), (1.25, 1.6, 1.0), "rail", None, .02), fenster(0, H + .98, .82, .72, "post", "rail", x > 2, fasche=None, tief=-.08, vorhang=None), brett((0, -.32, H + 1.46), (0, 1.75, H + 1.98), 1.62, .09, "dachrot", up=(0, -.25, 1), fase=.02)
    kamin(-1.0, 1.0, H + 2.3, H + 4.7, .70, "ziegel", 3, .02)
    return schluss(A, "mint", H)


def _kannenschild():
    k = len(CUR)
    kanne(1.6, "plum")
    for d in CUR[k:]:   # hängt am Haken, zeigt längs zur Strasse
        V, N = d["V"].copy(), d["N"].copy()
        d["V"], d["N"] = np.stack([V[:, 1], V[:, 0], V[:, 2] - .92], 1), np.stack([N[:, 1], N[:, 0], N[:, 2]], 1)
        d["T"] = d["T"][:, ::-1]


HAEUSER = [(haus_ziegel,), (haus_rose,), (haus_sand,), (haus_pflaume,), (haus_mint,)]


def laden_mint():
    """BROT & RAT: Bäckerei mit geschwungenem Giebel, Backofenkamin und einem Laib, der mehr wiegt als das Haus"""
    A = Asset("laden_mint")
    rnd.seed(3)
    H, nah = 5.0, DET[0] >= 1
    lo = {"vorn": [(-2.75, 1.60, 3.4, 2.5), (0.0, 1.42, 1.4, 2.4), (2.75, 1.60, 3.4, 2.5)], "links": [(-1.5, 2.2, 1.4, 1.5), (1.5, 2.2, 1.4, 1.5)], "rechts": [(-1.5, 2.2, 1.4, 1.5), (1.5, 2.2, 1.4, 1.5)], "hinten": [(-2.4, 2.2, 1.3, 1.4), (2.4, 2.2, 1.3, 1.4)]}
    flaechen(9.8, 7.0, .3, H, "putzsand", lo, ecken="ziegel", seed=71)
    klotz((0, 0, .18), (10.1, 7.3, .60), "concrete", None, .04, ton=.4)
    for s, l in seiten(9.8, 7.0).items():
        with l:
            if s != "vorn":
                fensterreihe(lo[s], "post", bogen=s != "hinten")
                continue
            schaufenster(-2.75, 1.60, 3.4, 2.5, "rail", (lambda: laib(), lambda: kringel(), lambda: laib("haut")), True, "mint", seed=1), schaufenster(2.75, 1.60, 3.4, 2.5, "rail", (lambda: kringel(), lambda: [laib()], lambda: kringel("haut")), True, "mint", seed=2)
            tuer(0, .22, 1.4, 2.4, "mint", "rail", "fuellung", True, schild_="OFFEN")
            relief((0, -.10, 3.10), (9.2, .20, .34), "rail", .03, ton=.4), markise(0, -.18, 2.86, 9.1, "mint", "mail", 1.15)
            # Geschwungener Giebel mit Schriftfeld
            P = [(-4.9, 4.9), (4.9, 4.9), (4.9, 5.6), (4.1, 5.75), (3.5, 6.15), (2.6, 6.25), (1.7, 6.75), (0, 7.0), (-1.7, 6.75), (-2.6, 6.25), (-3.5, 6.15), (-4.1, 5.75), (-4.9, 5.6)]
            blech(P, 1, -.04, .30, "putzsand", .03, ton=.55)
            strang([(x, .10, z + .06) for x, z in P[2:]], .11, "ziegel", 6, ton=.5)
            relief((0, -.10, 4.62), (7.4, .16, 1.12), "rail", .04, ton=.4), relief((0, -.17, 4.62), (7.1, .06, .88), "mail", .02), text("BROT & RAT", (0, -.215, 4.62), .80, "ink", .024, rot=.012)
            for x in (-3.2, 0, 3.2):
                strang([(x, .0, 5.35), (x, -.42, 5.45), (x, -.50, 5.32)], .022, "iron", 5, sm=2), drehteil([(.04, 5.34), (.15, 5.22), (.16, 5.20), (.03, 5.28)], "navy", 10, (x, -.50, 0))
            for q in (-1, 1):   # Ähren im Giebel
                for i in range(6 if nah else 2):
                    strang([(q * (.35 + i * .17), -.06, 6.12 + .05 * i), (q * (.52 + i * .17), -.09, 6.32 + .02 * i)], [.05, .015], "straw", 5, ton=.6)
                strang([(q * .1, -.06, 5.98), (q * 1.5, -.06, 6.36)], .022, "straw", 4)
    fertig([(-4.7, -3.2, H + .1), (4.7, -3.2, H + .1), (4.7, 3.4, H + .1), (-4.7, 3.4, H + .1)], [(0, 1, 2, 3)], "concrete", ton=.3)
    for s, l in seiten(9.8, 7.0).items():
        if s != "vorn":
            with l:
                b = 4.9 if s == "hinten" else 3.5
                relief((0, .10, H + .15), (b * 2, .32, .60), "putzsand", .02, frei=True), relief((0, .08, H + .48), (b * 2 + .15, .46, .13), "ziegel", .02, frei=True)
    # Der Laib
    klotz((.3, .3, 5.35), (4.6, 2.6, .24), "plank2", None, .03)
    for x in (-1.5, 2.1):
        klotz((x, .3, 5.2), (.3, 2.8, .3), "rail", None, .03)
    f = ei((.3, .3, 6.55), (2.65, 1.35, 1.28)).disp(lambda P: F(-.17) * np.exp(-(np.minimum(np.abs(((P[:, 0] - .4 * P[:, 1]) / 1.02) % 1 - .5) * 1.02, 1) / .13) ** 2) * np.clip((P[:, 2] - 6.5) / .8, 0, 1) + F(.03) * rausch(P, 2.5, 2), .2)
    plastik(f, "kruste", .11 if nah else .3, 1700, ab=.12, ton=lambda P, N: np.clip(.62 - .38 * np.exp(-(np.abs(((P[:, 0] - .4 * P[:, 1]) / 1.02) % 1 - .5) * 1.02 / .16) ** 2) * (N[:, 2] > .1), 0, 1))
    strang([(.3 + 2.45 * math.cos(a) * .0, .3 + 1.40 * math.cos(a), 6.45 + 1.33 * math.sin(a)) for a in np.linspace(-1.2, math.pi + 1.2, 13)], 1, "belt", flach=(.22, .03), up=lambda p: (0, p[1] - .3, p[2] - 6.45)), schnalle_((.3, -.98, 7.02), .50, ((1, 0, 0), (0, .42, -.91), (0, .91, .42)))
    kamin(-3.9, 1.9, 5.0, 8.2, .9, "ziegel", 1, .0)
    A.part("body")
    return krumm(ao(A, 1.4), 6, lean=.08, bauch=.022, kopf=.025)


def laden_rose():
    """LINKE SCHUHE: Schuster mit drei Rundbogen, abgetreppter Attika und einem Stiefel auf dem Dach, natürlich links"""
    A = Asset("laden_rose")
    rnd.seed(7)
    H, nah = 5.2, DET[0] >= 1
    lo = {"vorn": [(-2.95, 1.55, 2.6, 2.4), (.0, 1.55, 2.6, 2.4), (3.15, 1.42, 1.3, 2.4)], "links": [(0, 2.2, 1.5, 1.5)], "rechts": [(-1.5, 2.2, 1.3, 1.5), (1.5, 2.2, 1.3, 1.5)], "hinten": [(-2.4, 2.2, 1.3, 1.4), (2.4, 2.2, 1.3, 1.4)]}
    flaechen(9.8, 7.0, .3, H, "putzrose", lo, ecken=None, seed=81)
    klotz((0, 0, .18), (10.1, 7.3, .60), "concrete", None, .04, ton=.4)
    for s, l in seiten(9.8, 7.0).items():
        with l:
            b = 4.9 if s in ("vorn", "hinten") else 3.5
            for q in (-1, 1):   # Eckpfeiler
                relief((q * (b - .22), -.06, 2.75), (.50, .16, 4.9), "bank", .03, ton=.5), relief((q * (b - .22), -.10, 5.15), (.62, .24, .26), "bank", .03)
            if s != "vorn":
                fensterreihe(lo[s], "plum", laden="plum" if s == "links" else None)
                relief((0, .10, H + .30), (b * 2, .32, .80), "putzrose", .02), relief((0, .08, H + .74), (b * 2 + .15, .46, .13), "bank", .02)
                continue
            schaufenster(-2.95, 1.55, 2.6, 2.4, "plum", (lambda: schuh("bank2"), lambda: schuh("navy")), False, "plum", felder=2), schaufenster(.0, 1.55, 2.6, 2.4, "plum", (lambda: schuh("mint"), lambda: schuh("bank2")), True, "plum", felder=2)
            tuer(3.15, .22, 1.3, 2.4, "plum", "bank", "fuellung", True)
            for x in (-2.95, 0, 3.15):   # gewölbte Einzelmarkisen
                w = 2.9 if x < 1 else 1.9
                n = 6 if x < 1 else 4
                for i in range(n):
                    x0, x1 = x - w / 2 + w * i / n, x - w / 2 + w * (i + 1) / n
                    A_ = np.linspace(0, math.pi / 2, 6 if nah else 3)
                    V = [(u, -.08 - 1.0 * math.sin(a), 2.80 + .72 * math.cos(a)) for u in (x0, x1) for a in A_] + [(x0, -1.09, 2.56), (x1, -1.09, 2.56)]
                    k = len(A_)
                    fertig(V, [(j, j + 1, j + k + 1, j + k) for j in range(k - 1)] + [(k - 1, 2 * k, 2 * k + 1, 2 * k - 1)], "plum" if i % 2 else "mail", crease=70, ton=.5), fertig(np.array(V) + (0, .012, -.012), [(j + k, j + k + 1, j + 1, j) for j in range(k - 1)] + [(2 * k - 1, 2 * k + 1, 2 * k, k - 1)], "plum" if i % 2 else "mail", crease=70, ton=.3)
                for q in (-1, 1):
                    blech([(-.08, 2.80), (-1.08, 2.80), (-.95, 3.10), (-.70, 3.34), (-.36, 3.48), (-.08, 3.52)], 0, x + q * w / 2 - .01, x + q * w / 2 + .01, "plum", 0)
            # Attika in Stufen, darauf die Schrift aus einzelnen Buchstaben
            blech([(-4.9, 5.0), (4.9, 5.0), (4.9, 5.75), (3.7, 5.75), (3.7, 6.25), (2.2, 6.25), (2.2, 6.65), (-2.2, 6.65), (-2.2, 6.25), (-3.7, 6.25), (-3.7, 5.75), (-4.9, 5.75)], 1, -.05, .30, "putzrose", .02, ton=.55)
            for x0, x1, z in ((-4.95, -3.65, 5.78), (3.65, 4.95, 5.78), (-3.75, -2.15, 6.28), (2.15, 3.75, 6.28), (-2.25, 2.25, 6.68)):
                relief(((x0 + x1) / 2, .08, z), (x1 - x0, .48, .14), "bank", .025)
            relief((0, -.09, 4.55), (8.4, .12, 1.0), "plum", .03, ton=.45), relief((0, -.15, 4.98), (8.4, .06, .07), "cream", .01), relief((0, -.15, 4.12), (8.4, .06, .07), "cream", .01), text("LINKE SCHUHE", (0, -.16, 4.55), .74, "mail", .03)
            for q in (-1, 1):   # Fussabdrücke gehen in dieselbe Richtung
                for i in range(3):
                    relief((q * 1.15 + i * .42 - .4, -.06, 5.72 + .16 * (i % 2)), (.13, .02, .26), "plum", .01, .5)
    fertig([(-4.7, -3.2, H + .1), (4.7, -3.2, H + .1), (4.7, 3.4, H + .1), (-4.7, 3.4, H + .1)], [(0, 1, 2, 3)], "concrete", ton=.3)
    with lage((-.2, .5, 5.35), A=_R((0, -.03, .06))):
        klotz((.3, 0, .06), (4.8, 2.6, .22), "plank2", None, .03), schuh("bank2", 5.6, "cream") if nah else schuh("bank2", 5.6, "cream")
    for x, y in ((-1.9, -1.6), (-1.9, 2.4), (.6, 2.2)):   # Abspannung
        strang([(-1.1, .5, 8.1), (x * 1.7, y, 5.4)], .02, "iron", 4)
    A.part("body")
    return krumm(ao(A, 1.4), 6, lean=-.07, bauch=.022, kopf=.025)


def laden_sand():
    """UHREN, UNGEFÄHR: Backsteinladen mit Uhrturm-Attika, der Wecker obendrauf klingelt seit 1961"""
    A = Asset("laden_sand")
    rnd.seed(17)
    H, nah = 4.9, DET[0] >= 1
    lo = {"vorn": [(-3.0, 1.55, 2.9, 2.4), (3.0, 1.55, 2.9, 2.4), (0, 1.42, 1.5, 2.4)], "links": [(-1.6, 2.2, 1.2, 1.7), (0, 2.2, 1.2, 1.7), (1.6, 2.2, 1.2, 1.7)], "rechts": [(0, 2.2, 1.5, 1.5)], "hinten": [(-2.4, 2.2, 1.3, 1.4), (2.4, 2.2, 1.3, 1.4)]}
    flaechen(9.8, 7.0, .3, H, "ziegel", lo, ecken="bank", seed=91)
    klotz((0, 0, .18), (10.1, 7.3, .60), "concrete", None, .04, ton=.4)
    gesims(9.8, 7.0, H - .05, "bank", .34, .26, zahn=.58)
    for s, l in seiten(9.8, 7.0).items():
        with l:
            b = 4.9 if s in ("vorn", "hinten") else 3.5
            relief((0, .10, H + .55), (b * 2 - .1, .30, .66), "ziegel", .015, ton=.5, frei=True), relief((0, .10, H + .92), (b * 2 + .10, .44, .12), "bank", .025, frei=True)
            if s != "vorn":
                fensterreihe(lo[s], "navy", bogen=True)
                continue
            schaufenster(-3.0, 1.55, 2.9, 2.4, "navy", (lambda: wecker(1.0, "red"), lambda: wecker(.8, "blue"), lambda: wecker(1.05, "cream")), True, "navy"), schaufenster(3.0, 1.55, 2.9, 2.4, "navy", (lambda: wecker(.85, "cream"), lambda: wecker(1.1, "navy")), False, "navy")
            for q in (-1, 1):   # Säulen am Eingang
                drehteil([(.20, .2), (.20, .42), (.14, .48), (.13, 2.55), (.20, 2.62), (.20, 2.78)], "bank", 12, (q * 1.05, -.16, 0), crease=35)
            tuer(0, .22, 1.5, 2.4, "navy", "bank", "fuellung", True)
            for q in (-1, 1):
                markise(q * 3.0, -.06, 2.80, 3.0, "navy", "mail", 1.05)
            relief((0, -.14, 2.98), (2.7, .34, .30), "bank", .03), blech([(-1.35, 3.12), (1.35, 3.12), (0, 3.78)], 1, -.26, .0, "bank", .03), drehteil([(.20, 0), (.24, .02), (.24, .05), (.19, .06), (.18, .03), (0, .03)], "navy", 16, (0, -.26, 3.36), (0, -1, 0)), drehteil([(.18, .032), (0, .034)], "cream", 14, (0, -.26, 3.36), (0, -1, 0))
            relief((0, -.16, 4.30), (8.2, .18, .96), "navy", .03), relief((0, -.25, 4.30), (7.9, .05, .74), "mail", .02), text("UHREN, UNGEFÄHR", (0, -.285, 4.30), .62, "ink", .024, rot=.018)
            blech([(-1.9, 5.7), (1.9, 5.7), (1.6, 6.15), (-1.6, 6.15)], 1, -.10, .4, "bank", .03)
    fertig([(-4.7, -3.2, H + .3), (4.7, -3.2, H + .3), (4.7, 3.4, H + .3), (-4.7, 3.4, H + .3)], [(0, 1, 2, 3)], "concrete", ton=.3)
    with lage((0, -.6, 5.95), A=_R((0, .07, 0))):
        wecker(5.6, "red")
    for q in (-1, 1):   # Eisengestell
        for y in (-1.3, .5):
            strang([(q * 1.7, y, 5.2), (q * .8, -.6, 6.35)], .07, "iron", 6)
    klotz((0, -.5, 5.6), (4.0, 2.2, .16), "iron", None, .03), klotz((3.4, 1.7, 5.75), (1.5, 1.3, .9), "steel", None, .05), drehteil([(.42, 0), (.46, .02), (.46, .10), (.10, .12), (0, .12)], "iron", 16, (3.4, 1.7, 6.2)), strang([(3.0, 1.1, 5.4), (2.2, .4, 5.4), (2.0, .3, 5.25)], .08, "steel", 7, sm=2)
    A.part("body")
    return krumm(ao(A, 1.4), 6, lean=.05, bauch=.020, kopf=.025)


def hochhaus():
    """Art-déco-Turm. Der Fächer an der Spitze ist ein Biberschwanz, das gibt nur niemand zu"""
    A = Asset("hochhaus")
    rnd.seed(5)
    nah = DET[0] >= 1
    stufen = ((10.2, 0, 8.2, "putzsand", 4), (8.9, 8.2, 7.2, "putzsand", 3), (7.3, 15.4, 5.4, "putzsand", 3))
    for i, (w, z0, h, m, n) in enumerate(stufen):
        for s, l in seiten(w, w).items():
            with l:
                b = w / 2
                fertig([(-b, 0, z0), (b, 0, z0), (b, 0, z0 + h), (-b, 0, z0 + h)], [(0, 1, 2, 3)], m, ton=.5)
                if s == "hinten" and not nah:
                    continue
                for k in range(n + 1):   # Lisenen laufen durch und enden als Zinne
                    x = -b + .28 + (b * 2 - .56) * k / n
                    d = .46 if k in (0, n) else .34
                    relief((x, -.10, z0 + h / 2 + .22), (d, .24, h + .44), "bank", .03, ton=.55)
                    if nah:
                        relief((x, -.20, z0 + h - .35), (d * .6, .12, 1.1), "sand", .02, ton=.55), relief((x, -.10, z0 + h + .52), (d * .7, .20, .30), "bank", .03, verj=.6)
                r = int(h // 2.4)
                f = (b * 2 - .56) / n
                for zi in range(r):
                    zz = z0 + (1.55 if i else 1.75) + zi * 2.42
                    if i == 0 and zi == 0 and s == "vorn":
                        continue
                    for k in range(n):
                        x = -b + .28 + f * (k + .5)
                        ww = f - .72
                        relief((x, -.02, zz), (ww, .05, 1.55), "stube" if rnd.random() < .16 else "glass", 0)
                        if nah:
                            relief((x, -.05, zz), (.07, .06, 1.55), "navy", 0), relief((x, -.05, zz + .3), (ww, .06, .06), "navy", 0)
                            relief((x, -.05, zz - 1.16), (ww, .10, .62), "dachblau", .025, ton=rnd.uniform(.35, .6))
                            for q in (-1, 0, 1):   # Fächer im Brüstungsfeld
                                relief((x + q * ww * .14, -.11, zz - 1.13), (.06, .03, .40), "bank", .006, q * .35)
                        elif zi:
                            relief((x, -.05, zz - 1.16), (ww, .10, .62), "dachblau", 0)
                relief((0, .15, z0 + h + .10), (b * 2 + .10, .5, .34), "bank", .03)
        fertig([(-w / 2, -w / 2, z0 + h + .05), (w / 2, -w / 2, z0 + h + .05), (w / 2, w / 2, z0 + h + .05), (-w / 2, w / 2, z0 + h + .05)], [(0, 1, 2, 3)], "concrete", ton=.5)
    klotz((0, 0, .20), (10.6, 10.6, .62), "feldstein", None, .05, ton=.4)
    with lage((0, -5.1, 0)):   # Portal
        relief((0, -.14, 1.75), (4.6, .32, 3.5), "bank", .05), relief((0, -.30, 1.45), (2.6, .12, 2.7), "navy", .02)
        for q in (-1, 1):
            relief((q * .64, -.36, 1.40), (1.12, .06, 2.35), "stube", 0), relief((q * .64, -.40, 1.40), (.06, .05, 2.35), "chrome", .01), relief((q * .10, -.42, 1.30), (.05, .06, .7), "chrome", .01)
            drehteil([(.16, .5), (.20, .55), (.24, 1.1), (.10, 1.15), (0, 1.15)], "stube", 10, (q * 1.85, -.36, 1.3)), pflanze((q * 2.6, -.75, 1.35), .48, "leaf3", 22, None, q + 3), drehteil([(.26, 0), (.36, .75), (.30, .75), (.28, .65), (0, .65)], "navy", 12, (q * 2.6, -.75, .3))
        for i in range(7 if nah else 3):   # Fächer über der Tür
            a = (i - (3 if nah else 1)) * (.36 if nah else .8)
            relief((1.05 * math.sin(a), -.36, 2.85 + .95 * math.cos(a) - .5), (.24, .10, .95), ("chrome", "navy")[i % 2], .02, a)
        relief((0, -.40, 3.62), (4.8, .60, .22), "bank", .04), text("SOLIDE AG", (0, -.72, 3.62), .19, "ink", .01)
    # Spitze: gestufte Trommel, Fächer aus Schwanzschuppen, Laterne
    z = 20.85
    drehteil([(2.75, 0), (2.80, .15), (2.6, .4), (2.6, 1.2), (2.75, 1.3), (2.75, 1.5), (2.0, 1.6), (1.9, 2.4), (2.0, 2.5), (1.2, 2.7), (0, 2.7)], "bank", 20 if nah else 10, (0, 0, z), crease=24, ton=.5)
    for i in range(12 if nah else 0):
        a = i * .5236
        relief((2.62 * math.sin(a), -2.62 * math.cos(a), z + .80), (.62, .06, .62), "stube" if i % 3 else "glass", 0, A=_R((0, 0, a)))
    for a in (0, 1.5708, 3.1416, 4.7124):
        with lage((0, 0, z + 1.5), a):
            P = [(-.95, 0), (.95, 0), (1.30, .85), (1.18, 1.9), (.70, 2.65), (0, 2.95), (-.70, 2.65), (-1.18, 1.9), (-1.30, .85)]
            blech([(x * .86, zz) for x, zz in P], 1, -1.95, -1.72, "dachblau", .05, ton=.5)
            for i in range(5 if nah else 0):
                for j in range(3):
                    x = (j - 1) * .52 + (.26 if i % 2 else 0)
                    if abs(x) < .95 - abs(i - 2) * .06:
                        relief((x, -1.99, .42 + i * .46), (.34, .07, .34), "chrome", .02, .785)
    drehteil([(.62, 4.0), (.70, 4.1), (.55, 4.3), (.50, 5.0), (.66, 5.1), (.40, 5.45), (.09, 5.6), (.05, 6.6), (0, 6.7)], "chrome", 14, (0, 0, z - 1.3), crease=30), eik((0, 0, z + 5.45), (.24, .24, .24), "rlamp", 10, 7)
    for w_, zt in ((4.7, 8.3), (4.0, 15.5)):   # Pflanzen auf den Rücksprüngen
        for q in (-1, 1):
            for p in (-1, 1):
                pflanze((q * w_, p * w_, zt + .42), .42, "leaf3", 16, None, int(w_ * 10 + q + p * 2), .5)
    A.part("body")
    return krumm(ao(A, 1.8), 21, lean=.5, bauch=.03, kopf=-.03)


def hochbank():
    """HOCHBANK: Tempel des Geldes. Säulen mit Zahnkapitell, Giebel mit einer sehr kleinen Münze, Tresor als Krone"""
    A = Asset("hochbank")
    rnd.seed(29)
    H, nah = 10.4, DET[0] >= 1
    c = (0, .3, 0)
    lo = {"vorn": [(-4.35, 6.4, .95, 2.3), (-2.9, 6.4, .95, 2.3), (-4.35, 2.55, .95, 2.4), (-2.9, 2.55, .95, 2.4), (.1, 6.7, 1.25, 2.5), (2.3, 6.7, 1.25, 2.5), (4.35, 6.7, .95, 2.5)], "links": [(x, z, 1.2, 2.4) for z in (3.0, 7.0) for x in (-1.6, 1.4)], "rechts": [(x, z, 1.2, 2.4) for z in (3.0, 7.0) for x in (-1.4, 1.6)], "hinten": [(x, 7.0, 1.2, 2.2) for x in (-3.5, 0, 3.5)]}
    flaechen(11.6, 6.2, .3, H, "bank", lo, c, seed=101, raster=2)
    klotz((0, 0, .10), (12.8, 7.6, .75), "feldstein", None, .06, ton=.45), klotz((0, -.1, .44), (12.3, 7.2, .18), "bank", None, .04)
    for s, l in seiten(11.6, 6.2, c).items():
        with l:
            b = 5.8 if s in ("vorn", "hinten") else 3.1
            R = rs("quader", s)
            for r in range(8 if nah and s != "hinten" else 0):   # Quadersockel
                z, x = .78 + r * .56, -b
                while x < b - .05:
                    w = min(R.uniform(.85, 1.5), b - x)
                    w = b - x if b - x - w < .4 else w
                    q_ = lo[s] + ([(0, 1.82, 3.0, 3.0), (3.1, 1.72, 2.8, 2.8)] if s == "vorn" else [])
                    if not any(abs(x + w / 2 - q[0]) < (w + q[2]) / 2 + .10 and abs(z - q[1]) < (.56 + q[3]) / 2 + .06 for q in q_):
                        relief((x + w / 2, -.03, z), (w - .03, .12, .53), "bank", .045, ton=R.uniform(.35, .7))
                    x += w
            relief((0, -.08, 5.18), (b * 2 + .2, .20, .22), "bank", .04)
            for x, z, w, h in lo[s]:
                fenster(x, z, w, h, "navy", "bank", rnd.random() < .25, None, False, "bank", (1, 3), None, gitter=z < 4, bogen=z > 5 and s != "hinten")
    # Ringe für die beiden Tresore
    for x, zc, r in ((0, .4 + 1.42, 1.42), (3.1, .4 + 1.32, 1.28)):
        with lage((x, -2.8, zc)):
            if not nah:
                drehteil([(r, 0), (r, .22), (r + .40, .22), (r + .40, 0)], "sand", 18, axis=(0, -1, 0), ton=.5)
            for i in range(16 if nah else 0):
                a = 6.283185 * (i + .5) / 16
                relief(((r + .20) * math.sin(a), -.10, (r + .20) * math.cos(a)), (6.283 * (r + .20) / 16 - .03, .26, .44 + (.10 if i in (7, 8, 0, 15) else 0)), "sand", .035, a, ton=rnd.uniform(.35, .6))
    tafelbrett("TRESOR", 0, 4.42, 2.3, .62, .40, "navy", -2.86, 0, "cream", 1, "bank"), tafelbrett([("AUCH KEIN", .22, .12), ("TRESOR", .22, -.15)], 3.1, 4.28, 1.9, .70, .22, "navy", -2.86, .03, "cream", 1, "bank")
    # Säulen: Schwellung, Kanneluren, Kapitell aus Nagezähnen
    for i, x in enumerate((-5.1, -3.6, -2.2, 5.2)):
        with lage((x, -3.3, 0), A=_R((0, (.008, -.012, .010, -.010)[i], 0))):
            klotz((0, 0, .68), (1.12, 1.12, .28), "bank", None, .04), drehteil([(.52, .82), (.56, .90), (.52, 1.0), (.46, 1.04)], "bank", 20)
            ks = 20 if nah else 10
            zz = np.linspace(1.02, 8.35, 6 if nah else 3)
            rr = [.40 + .075 * math.sin(math.pi * (z - 1) / 9.5 + .25) - .010 * (z - 1) for z in zz]
            V = [(r * (1 - (.085 if nah and k % 2 else 0)) * math.cos(6.283185 * k / ks), r * (1 - (.085 if nah and k % 2 else 0)) * math.sin(6.283185 * k / ks), z) for z, r in zip(zz, rr) for k in range(ks)]
            fertig(V, [(j * ks + k, j * ks + (k + 1) % ks, (j + 1) * ks + (k + 1) % ks, (j + 1) * ks + k) for j in range(len(zz) - 1) for k in range(ks)], "bank", crease=28, ton=.55)
            drehteil([(.36, 8.30), (.42, 8.34), (.40, 8.42), (.36, 8.46), (.44, 8.72), (.56, 8.86)], "bank", 18)
            klotz((0, 0, 8.96), (1.18, 1.18, .22), "bank", None, .04)
            for a in (0, 1.5708, -1.5708):
                for q in (-1, 1):
                    with lage((0, 0, 0), a):
                        blech([(q * .17 + u, v) for u, v in ((-.14, 8.86), (.14, 8.86), (.14, 8.54), (.10, 8.46), (-.10, 8.46), (-.14, 8.54))], 1, -.60, -.44, "tooth", .025)
    # Gebälk mit Schrift, Giebel darüber
    klotz((0, -3.15, 9.32), (12.1, 1.65, .52), "bank", None, .04), klotz((0, -3.22, 9.98), (12.3, 1.65, .82), "bank2", None, .035, ton=.45), relief((0, -4.08, 9.98), (7.3, .10, .74), "mail", .03), text("HOCHBANK", (0, -4.15, 9.98), .74, "ink", .04)
    for q in (-1, 1):
        for i in range(3 if nah else 1):
            drehteil([(.24, 0), (.27, .03), (.27, .06), (.20, .07), (.19, .04), (0, .04)], "chrome", 14, (q * (4.15 + i * .72), -4.05, 9.98), (0, -1, 0))
    gesims(11.9, 6.6, 10.42, "bank", .42, .44, (0, .0, 0), zahn=.72)
    with lage((0, -3.42, 0)):
        blech([(-6.1, 10.86), (6.1, 10.86), (0, 13.1)], 1, .0, .9, "bank", .04, ton=.5)
        for q in (-1, 1):
            strang([(q * 6.35, .30, 10.98), (0, .30, 13.24)], 1, "bank", flach=(1.5, .26), up=(q * .35, 0, 1), ton=.6)
        blech([(-4.7, 11.06), (4.7, 11.06), (0, 12.75)], 1, -.02, .02, "bank2", .02, ton=.4)
        from klein import WETTERBIBER
        for q in (-1, 1):   # Zwei Biber verehren eine sehr kleine Münze
            with lage((q * 1.32, 0, 9.92), A=np.diag((-q * 1.02, 1, 1.02))):
                k = len(CUR)
                blech([(x, z) for x, z in WETTERBIBER], 1, -.16, .0, "bank", .05, ton=.6)
                for d in CUR[k:]:
                    if q > 0:
                        d["T"] = d["T"][:, ::-1]
        drehteil([(0, .05), (.13, .05), (.17, .06), (.18, 0), (.18, -.02)][::-1], "gold", 16, (0, -.16, 11.92), (0, -1, 0))
    klotz((0, .4, 11.75), (9.6, 5.0, 1.7), "bank", None, .04), klotz((0, .4, 12.68), (10.0, 5.4, .24), "bank", None, .04)
    # Krone: Tresorwürfel, die Tür steht einen Spalt offen
    with lage((0, .3, 12.8), A=_R((0, .05, .0))):
        klotz((0, 0, 1.45), (3.3, 2.5, 2.9), "steel", None, .16, ton=.5)
        for q in (-1, 1):
            for z in (.35, 2.55):
                klotz((q * 1.62, 0, z), (.20, 2.62, .34), "iron", None, .03)
            drehteil([(.30, -.22), (.32, -.1), (.20, .04), (.20, .1)], "iron", 12, (q * 1.2, -.7, 0))
        drehteil([(1.08, -.02), (1.18, -.10), (1.30, -.10), (1.34, -.02), (1.34, .1)], "iron", 26, (0, -1.24, 1.45), (0, 1, 0)), drehteil([(1.06, .0), (0, .0)][::1], "black", 20, (0, -1.27, 1.45), (0, -1, 0))
        with lage((-1.12, -1.36, 1.45), -.42):
            drehteil([(1.02, .06), (1.05, -.05), (1.0, -.16), (.72, -.18), (.70, -.13), (.40, -.13), (.38, -.20), (0, -.20)], "bank2", 26, (1.08, 0, 0), (0, 1, 0), crease=28)
            drehteil([(.44 + .045 * math.cos(b), -.36 + .045 * math.sin(b)) for b in np.linspace(0, 6.283, 7)[:-1]], "chrome", 20, (1.08, 0, 0), (0, 1, 0), zu=True, crease=80)
            for i in range(3):
                a = i * 1.0472 + .4
                strang([(1.08 + .52 * math.cos(a), -.36, .52 * math.sin(a)), (1.08 - .52 * math.cos(a), -.36, -.52 * math.sin(a))], .032, "chrome", 6)
            drehteil([(.10, -.2), (.10, -.40), (0, -.42)], "chrome", 12, (1.08, 0, 0), (0, 1, 0))
        strang([(0, 0, 2.9), (0, 0, 4.6)], .05, "steel", 7), blech([(.05, 3.75), (1.25, 3.85), (1.05, 4.12), (1.30, 4.40), (.05, 4.50)], 1, -.02, .02, "bank2", 0)
    # Fahnen zwischen den Säulen und Lampen
    for x in (1.2, 3.5):
        strang([(x - .55, -3.02, 9.0), (x + .55, -3.02, 9.0)], .035, "chrome", 6)
    for x in (-5.85, 5.95):
        with lage((x, -3.75, .55)):
            drehteil([(.30, 0), (.30, .12), (.14, .22), (.10, .5), (.08, 1.7), (.16, 1.78), (.16, 1.84)], "navy", 12), eik((0, 0, 2.08), (.25, .25, .26), "lamp", 12, 8), drehteil([(.10, 2.30), (.04, 2.38), (0, 2.45)], "navy", 8)
    from klein import becken
    becken(-.35, -3.2, -7.45, .82, 3.6, .95, pf=((-1, (-3.35, -5.85)), (1, (-3.2, -5.15))))
    for q in (-1, 1):
        rundholz((-.35 + q * 1.5, -7.25, -2.4), (-.35 + q * 1.48, -7.12, .66), .17, .14, "trunk", 9, enden="", seed=q + 6, ast=1), brett((-.35 + q * 1.5, -7.0, -1.3), (-.35 + q * 1.5, -5.4, .62), .16, .07, "plank2", up=(q, 0, 0))
    A.part("body")
    return krumm(ao(A, 1.8), 40, lean=0, bauch=0, kopf=0)


def wagen_(c, yaw, m, L=3.6):
    """Parkierter Wagen fürs Deck: als eine Form, Räder und Scheiben eingelassen"""
    with lage(c, yaw):
        f = ei((0, 0, .62), (L * .52, .86, .42)).u(quader((0, 0, .52), (L * .92, 1.58, .5), .22), .12).u(ei((-.15, 0, 1.08), (L * .29, .70, .46)), .10)
        plastik(f, m, .10 if DET[0] >= 1 else .2, 420, ab=.08)
        for q in (-1, 1):
            for x in (-L * .30, L * .30):
                drehteil([(0, .10), (.17, .10), (.20, .08), (.33, .08), (.34, -.06), (0, -.06)][::-1], "tire", 12, (x, q * .76, .34), (0, q, 0))
            drehteil([(.13, 0), (.14, .03), (.10, .05), (0, .06)], "lamp", 9, (L * .49, q * .52, .66), (1, 0, 0)), klotz((-L * .49, q * .55, .66), (.06, .16, .22), "rlamp", None, .01)
            blech([(-.80, .92), (.62, .92), (.36, 1.38), (-.62, 1.38)], 1, q * .60 - .06, q * .60 + .06, "glass", .02, M=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]]))
        klotz((L * .50, 0, .42), (.12, 1.55, .14), "chrome", None, .03), klotz((-L * .50, 0, .42), (.12, 1.55, .14), "chrome", None, .03)
        blech([(-.52, .92), (.52, .92), (.42, 1.36), (-.42, 1.36)], 0, .60, .74, "glass", .02), blech([(-.50, .94), (.50, .94), (.40, 1.34), (-.40, 1.34)], 0, -1.02, -.90, "glass", .02)


def parkhaus():
    """Offenes Parkhaus, 14,8 x 22 m, Ausfahrt vorn links bei x = -5. Links hängen die Rampen."""
    A = Asset("parkhaus")
    rnd.seed(37)
    nah = DET[0] >= 1
    for i in range(4):
        z = i * 3.0
        if i:
            klotz((0, 0, z), (14.8, 22, .42), "concrete", None, .04, ton=.5), klotz((0, -10.95, z), (15.0, .30, .56), "concrete", None, .05, ton=.65), klotz((7.35, 0, z), (.30, 22.2, .56), "concrete", None, .05, ton=.6), klotz((-7.35, 0, z), (.30, 22.2, .56), "concrete", None, .05, ton=.6)
        for s, l in seiten(14.4, 21.6).items():   # Brüstungen aus Fertigteilen, oben ein Rohr, unten Farbstreifen
            if s == "vorn" and not i:
                continue
            with l:
                b = 7.2 if s in ("vorn", "hinten") else 10.8
                n = 5 if s in ("vorn", "hinten") else 7
                for k in range(n if nah else 1):
                    w = b * 2 / (n if nah else 1)
                    x = -b + w * (k + .5)
                    relief((x, 0, z + .78), (w - .06, .30, .84), "bank" if i % 2 else "concrete", .03, ton=rnd.uniform(.4, .7)), relief((x, .30, z + .78), (w - .06, .02, .84), "concrete", 0, A=_R((0, 0, math.pi)))
                    if nah and s != "hinten":
                        relief((x, -.16, z + .78), (w - .5, .04, .50), "concrete" if i % 2 else "bank", .025, ton=.35)
                        for q in (-1, 1):
                            strang([(x + q * w * .38, 0, z + 1.2), (x + q * w * .38, 0, z + 1.42)], .03, "iron", 5)
                strang([(-b + .1, 0, z + 1.44), (b - .1, 0, z + 1.44)], .045, "red" if i == 3 else "navy", 6)
        if i < 3:
            for x in (-6.7, -1.9, 2.4, 6.7):
                for y in (-10.2, -3.4, 3.4, 10.2):
                    xx = -7.0 if x == -6.7 and y == -10.2 and i == 0 else x
                    if nah:
                        drehteil([(.36, 0), (.36, .16), (.27, .22), (.25, 2.2), (.44, 2.62), (.62, 2.78), (.62, 2.80)], "concrete", 8, (xx, y, z + .2 * (i > 0)), crease=30, ton=.55, um=True)
                        if y < 0:
                            drehteil([(.275, .45), (.285, .46), (.285, 1.05), (.275, 1.06)], "red" if x < 0 else "blue", 8, (xx, y, z + .2 * (i > 0)), crease=30)
                    else:
                        drehteil([(.30, 0), (.27, 2.4), (.5, 2.8)], "concrete", 6, (xx, y, z), crease=30)
    # Erdgeschoss vorn: Mauer mit Kassenhaus, Ausfahrt frei
    with lage((2.4, -10.9, 0)):
        relief((0, 0, 1.4), (9.0, .34, 2.8), "concrete", .04, frei=True), relief((0, -.17, .34), (9.0, .08, .68), "feldstein", .03)
        for i, m in enumerate(("bank2", "mail", "navy")):   # Farbstreifen laufen zur Ausfahrt
            relief((0, -.18, 1.30 + i * .20), (9.0, .02, .16), m, 0)
        for x in (-2.6, .4, 3.2):
            relief((x, -.19, 2.25), (1.7, .06, .46), "dunkel", .02), [relief((x - .7 + j * .28, -.22, 2.25), (.07, .05, .46), "iron", .01) for j in range(6 if nah else 0)]
    for q in (-7.45, -2.45):   # Pfosten der Ausfahrt mit Warnstreifen und Schramme
        klotz((q, -10.95, 1.45), (.36, .46, 2.9), "concrete", None, .05)
        for j in range(4):
            relief((q, -11.19, .5 + j * .5), (.37, .02, .22), "red", 0, .35)
    klotz((-5.0, -10.98, 3.12), (5.5, .55, .62), "red", None, .05), text("AUSFAHRT", (-5.0, -11.28, 3.12), .42, "mail", .03)
    for q in (-6.6, -3.4):
        strang([(q, -11.1, 2.82), (q, -11.1, 2.46)], .018, "iron", 4)
    streifen = [(-6.7 + i * .5, 2.42) for i in range(8)]
    klotz((-5.0, -11.1, 2.40), (3.6, .12, .20), "mail", (0, .02, 0), .02), [relief((x, -11.17, z), (.20, .02, .19), "red", 0, .5) for x, z in streifen]
    fertig([(-7, 8.85, 0), (7, 8.85, 0), (7, 8.85, 3), (-7, 8.85, 3)], [(0, 1, 2, 3)], "dunkel", ton=.3)
    fertig([(-7.3, -10.8, .02), (7.3, -10.8, .02), (7.3, 10.8, .02), (-7.3, 10.8, .02)], [(0, 1, 2, 3)], "concrete", ton=.3)
    for y in (-7, -1, 5):   # Neonröhren unter den Decks
        for z in (2.70, 5.72, 8.72):
            klotz((-4.4, y, z), (.12, 1.6, .06), "stube", None, 0)
    for x, y, z, a, m in ((-4.9, -8.6, 3.21, .06, "rose"), (-4.8, 1, 3.21, -.05, "mint"), (4.9, -8.4, 3.21, 3.2, "sand"), (-4.8, -8.3, 6.21, .03, "plum"), (4.9, 2, 6.21, 3.05, "rose"), (4.8, -8.5, 9.21, 3.10, "mint"), (-4.8, 5, 9.21, .05, "sand"), (-4.7, -8.2, 9.21, .22, "blue")):
        wagen_((x, y, z), a, m)
    # Rampendeck links, auf das die Betonrinne trifft
    klotz((-9.2, -2.2, 7.35), (4.4, 6.6, .40), "concrete", None, .05), klotz((-9.2, -5.42, 7.35), (4.5, .24, .52), "concrete", None, .04, ton=.7)
    for y in (-4.8, .4):
        for x in (-10.8, -8.2):
            drehteil([(.42, 0 if y < 0 else 2), (.42, .3 if y < 0 else 2.3), (.28, .5 if y < 0 else 2.5), (.26, 6.4), (.55, 7.0), (.55, 7.15)], "concrete", 8, (x, y, 0), crease=30, ton=.5, um=True)
    klotz((-9.2, .95, 7.98), (4.4, .28, .95), "bank", None, .03), strang([(-11.3, .95, 8.62), (-7.1, .95, 8.62)], .045, "red", 6), [strang([(x, .95, 8.4), (x, .95, 8.62)], .03, "iron", 5) for x in (-11.0, -9.2, -7.4)]
    # Schild und Schriftzug, Treppenturm hinten rechts
    strang([(6.4, -11.3, 8.8), (6.4, -11.3, 14.6)], .14, "iron", 8), strang([(4.8, -11.3, 11.7), (6.4, -11.3, 11.4)], .05, "iron", 5), klotz((5.5, -11.45, 13.2), (3.0, .34, 3.0), "blue", (0, .035, 0), .10), text("P", (5.5, -11.63, 13.15), 2.5, "mail", .05, rot=-.035)
    klotz((-.2, -11.12, 10.15), (8.7, .20, 1.15), "mail", (0, .012, 0), .03), text("NUR KURZ PARKEN", (-.2, -11.235, 10.15), .72, "ink", .03, rot=-.012)
    klotz((5.0, 8.4, 10.6), (3.4, 4.2, 3.0), "bank2", None, .04), klotz((5.0, 8.4, 12.2), (3.8, 4.6, .24), "concrete", None, .03), relief((5.0, 6.29, 10.3), (1.1, .06, 2.1), "navy", .02), relief((3.9, 6.29, 11.3), (.7, .05, .9), "stube", .0)
    A.part("body")
    return ao(A, 1.8)


def waschsalon():
    """Nullpunkt bei (-15, 0, -8,6). Links der gemauerte Teil, rechts die offene Halle auf 2,45 m, durch die das Gold rutscht."""
    A = Asset("waschsalon")
    rnd.seed(41)
    nah, H = DET[0] >= 1, 8.3
    lo = {"vorn": [(0, 5.8, 3.2, 1.9), (-1.1, 1.75, 1.7, 1.7), (1.25, 1.42, 1.2, 2.4)], "links": [(x, z, 1.4, 1.7) for z in (2.3, 5.9) for x in (-2.6, .8)], "hinten": [(0, 5.9, 1.4, 1.7)]}
    flaechen(5.0, 9.2, .3, H, "putzmint", lo, ecken="bank", seed=111)
    klotz((0, 0, .20), (5.3, 9.5, .62), "concrete", None, .04, ton=.4), gesims(5.0, 9.2, H - .05, "cream", .40, .30, zahn=.62)
    for s, l in seiten(5.0, 9.2).items():
        with l:
            b = 2.5 if s in ("vorn", "hinten") else 4.6
            relief((0, -.05, 4.05), (b * 2 + .1, .14, .22), "cream", .03), relief((0, .10, H + .62), (b * 2, .30, .52), "putzmint", .02, frei=True), relief((0, .10, H + .92), (b * 2 + .1, .44, .12), "cream", .025, frei=True)
            if s == "vorn":
                fenster(0, 5.8, 3.2, 1.9, "post", "bank", True, None, True, "cream", (3, 1)), fenster(-1.1, 1.75, 1.7, 1.7, "post", "bank", False, None, False, "cream", (1, 1), "blue"), tuer(1.25, .22, 1.2, 2.4, "blue", "cream", "fuellung", True)
                markise(.0, -.06, 2.95, 4.6, "blue", "mail", .95)
            elif s != "rechts":
                fensterreihe(lo[s], "post", laden="blue" if s == "links" else None, fasche="cream")
    # Halle x 2,6 .. 13,1, y -4,2 .. 4,5: Boden, Rückwand mit Fliesen, Rundfenster fürs Rohr
    klotz((7.85, .15, 2.36), (10.6, 9.0, .30), "mail", None, .03, ton=.5)
    for i in range(6 if nah else 0):   # Schachbrett am Boden
        for j in range(5):
            if (i + j) % 2:
                fertig([(2.75 + i * 1.72, -4.1 + j * 1.72, 2.516), (4.47 + i * 1.72, -4.1 + j * 1.72, 2.516), (4.47 + i * 1.72, -2.38 + j * 1.72, 2.516), (2.75 + i * 1.72, -2.38 + j * 1.72, 2.516)], [(0, 1, 2, 3)], "blue", ton=.5)
    klotz((6.1, 4.55, 4.85), (7.2, .36, 5.1), "putzmint", None, .02), klotz((13.0, 4.55, 5.0), (.5, .36, 5.4), "putzmint", None, .02), klotz((11.3, 4.55, 7.1), (3.4, .36, .9), "putzmint", None, .02)
    drehteil([(1.10, -.10), (1.16, -.24), (1.36, -.24), (1.42, -.10), (1.42, .12), (1.10, .12)], "steel", 28, (11.7, 4.5, 5.3), (0, 1, 0), zu=True, crease=30), [schraube((11.7 + 1.26 * math.cos(a), 4.26, 5.3 + 1.26 * math.sin(a)), (0, -1, 0), .06) for a in np.linspace(0, 6.283, 11)[:-1]]
    for i in range(14 if nah else 0):   # Fliesenspiegel
        for j in range(3):
            relief((2.85 + i * .50, 4.33, 2.78 + j * .46), (.475, .05, .435), ("cream", "blue", "cream", "mail")[(i * 2 + j * 3) % 4], .012, ton=rnd.uniform(.4, .6))
    if not nah:
        relief((6.2, 4.33, 3.2), (7.0, .06, 1.3), "blue", 0)
    for i in range(5):   # Waschmaschinen: Trommel, Bullauge, Drehknöpfe, eine schäumt
        with lage((3.6 + i * 1.32, 2.92, 2.51), A=_R((0, (.0, .02, 0, -.05, 0)[i], 0))):
            klotz((0, .62, .78), (1.20, 1.2, 1.44), "white" if i != 3 else "cream", None, .05), klotz((0, .02, 1.34), (1.14, .08, .24), "steel", None, .015), klotz((0, .62, .05), (1.1, 1.1, .12), "dark", None, .01)
            drehteil([(.42, 0), (.44, .03), (.42, .09), (.32, .10), (.30, .04)], "chrome", 20, (0, .02, .66), (0, -1, 0), crease=35), drehteil([(.31, .05), (.24, .09), (0, .12)], "glass", 16, (0, .02, .66), (0, -1, 0), crease=70)
            for x, r, m in ((-.42, .055, "red"), (-.26, .04, "dark"), (.38, .075, "chrome")):
                drehteil([(r, 0), (r * .9, .04), (0, .045)], m, 10, (x, -.02, 1.34), (0, -1, 0))
            relief((.06, -.022, 1.34), (.30, .01, .12), "stube" if i != 3 else "rlamp", 0)
            if i % 2:
                plastik(ei((0, .5, 1.62), (.40, .32, .16)).disp(lambda P, i=i: F(.06) * rausch(P, 5, i), .07), ("rose", "sack")[i // 2 % 2], .07, 160, ab=.06)
            if i == 3:
                klotz((-.3, .25, .02), (.2, .3, .12), "holzhell", None, .01)
    for i, (x, y, r) in enumerate(((6.1, 2.55, .34), (6.45, 2.35, .24), (5.85, 2.25, .20), (6.3, 2.1, .15), (5.6, 2.5, .22), (6.75, 2.6, .17))):   # Schaum
        eik((x, y, 2.5 + r * .55), (r, r, r * .85), "cloud", 11, 7)
    # Vorderkante: Brüstung und Rahmen, links offen für die Rutsche
    for x, w in ((5.2, 5.2), (12.6, 1.0)):
        klotz((x, -4.2, 2.86), (w, .34, .72), "putzmint", None, .02), klotz((x, -4.22, 3.26), (w + .1, .50, .12), "cream", None, .025)
    for x in (2.75, 7.7, 13.0):
        drehteil([(.24, 2.45), (.24, 2.75), (.16, 2.85), (.15, 7.0), (.24, 7.2), (.24, 7.5)], "cream", 12, (x, -4.2, 0), crease=30, ton=.5)
        if x < 13:
            strang([(x + .1, -4.2, 6.6), (x + .55, -4.2, 7.25), (x + 1.1, -4.2, 7.48)], .05, "cream", 6, sm=2)
        if x > 3:
            strang([(x - .1, -4.2, 6.6), (x - .55, -4.2, 7.25), (x - 1.1, -4.2, 7.48)], .05, "cream", 6, sm=2)
    klotz((7.85, -4.2, 7.74), (10.9, .44, .48), "cream", None, .03), klotz((7.85, 4.5, 7.74), (10.9, .44, .48), "cream", None, .03), klotz((13.05, .15, 7.74), (.36, 8.9, .44), "cream", None, .03)
    for x in (4.2, 6.4, 8.6, 10.8):   # Dachbinder aus Eisen
        strang([(x, -4.1, 7.62), (x, 4.4, 7.62)], .05, "iron", 5), strang([(x, -4.1, 7.95), (x, .15, 8.7), (x, 4.4, 7.95)], .055, "iron", 5)
        for y in np.linspace(-2.8, 3.2, 5 if nah else 0):
            strang([(x, y, 7.62), (x, y + .6, 8.55 - abs(y + .6) * .15)], .025, "iron", 4)
    for i in range(6 if nah else 3):   # Glasdach, einzelne Scheiben fehlen
        n = 6 if nah else 3
        x0, x1 = 2.7 + 10.4 * i / n, 2.7 + 10.4 * (i + 1) / n
        for q in (-1, 1):
            if (i, q) == (4, -1) or (not nah and i == 2 and q < 0):
                continue
            V = [(x0 + .05, q * 4.5 + .15, 7.98), (x1 - .05, q * 4.5 + .15, 7.98), (x1 - .05, .15, 8.80), (x0 + .05, .15, 8.80)]
            fertig(V, [(0, 1, 2, 3) if q < 0 else (3, 2, 1, 0)], "glass", ton=.5), fertig(np.array(V) - (0, 0, .04), [(3, 2, 1, 0) if q < 0 else (0, 1, 2, 3)], "glass", ton=.4)
            strang([(x1, q * 4.5 + .15, 7.99), (x1, .15, 8.82)], .035, "cream", 4)
    klotz((7.9, .15, 8.86), (10.6, .24, .14), "cream", None, .02)
    # Schild mit Seifenblasen
    klotz((7.7, -4.55, 8.80), (9.2, .30, 1.5), "blue", (0, .012, 0), .08), klotz((7.7, -4.72, 8.80), (8.9, .06, 1.24), "navy", (0, .012, 0), .03), text("WASCHSALON", (7.7, -4.77, 8.78), 1.0, "mail", .05, rot=-.012)
    for q in (-3.6, 0, 3.6):
        strang([(7.7 + q, -4.4, 9.4), (7.7 + q, -3.6, 8.2)], .04, "iron", 5)
    for i, (x, z, r) in enumerate(((3.0, 9.55, .36), (3.45, 10.0, .25), (3.1, 10.45, .19), (3.6, 10.7, .13), (12.4, 9.6, .30), (12.8, 10.05, .20))):
        eik((x, -4.6, z), (r, r, r), "cloud" if i % 3 else "mint", 14, 9)
    # Wäscheleine quer durch die Halle
    sag = lambda x: 6.55 + .35 * ((x - 7.9) / 4.9) ** 2
    strang([(x, 1.5, sag(x)) for x in np.linspace(3, 12.8, 9)], .02, "garn", 4)
    for i, m in enumerate(("cloud", "red", "cloud", "blue", "cloud", "rose")):
        x, nx = 4.1 + i * 1.4, 7 if nah else 3
        U, T = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(0, 1, 4 if nah else 2))
        V = np.stack([x + U * (.36 + .03 * T), 1.5 + .05 * np.sin(U * 5 + i) * (T + .3), sag(x) - (.7 + .15 * (i % 2)) * T - .02 * np.cos(U * 4)], -1).reshape(-1, 3)
        P = [(b * nx + a, b * nx + a + 1, b * nx + a + nx + 1, b * nx + a + nx) for b in range(len(T) - 1) for a in range(nx - 1)]
        fertig(V - (0, .008, 0), [p[::-1] for p in P], m, crease=80, ton=.5), fertig(V + (0, .008, 0), P, m, crease=80, ton=.4)
        for q in (-.25, .25):
            klotz((x + q, 1.5, sag(x) + .02), (.04, .06, .15), "holzhell", None, 0)
    A.part("body")
    return ao(A, 1.4)


GROSS = [(laden_mint,), (laden_rose,), (laden_sand,), (hochhaus,), (hochbank,), (parkhaus,), (waschsalon,)]


# Strassenmöbel ---------------------------------------------------------------------------------------------
def schlagbaum():
    A = Asset("schlagbaum")
    klotz((-1.72, .1, .06), (.66, .74, .14), "concrete", None, .03), klotz((-1.72, .1, .60), (.46, .54, 1.0), "red", None, .05), klotz((-1.72, .1, 1.13), (.54, .62, .10), "iron", None, .025), relief((-1.72, -.175, .72), (.30, .02, .34), "steel", .008), relief((-1.72, -.19, .80), (.20, .02, .08), "stube", 0), relief((-1.72, -.19, .62), (.16, .02, .03), "dark", 0)
    drehteil([(.10, 1.17), (.12, 1.19), (.12, 1.24), (.08, 1.33), (0, 1.35)], "rlamp", 10, (-1.72, .1, 0)), drehteil([(.17, -.12), (.18, -.10), (.18, .10), (.17, .12), (0, .12)], "iron", 14, (-1.50, 0, .98), (0, -1, 0))
    brett((-1.62, -.02, .98), (1.86, -.02, .955), .25, .10, "mail", up=(0, -1, 0), fase=.018, n=3, bogen=-.010, ton=.5)
    for i in range(6):
        x = -1.22 + i * .55
        blech([(x - .10, .87), (x + .15, .87), (x + .25, 1.075), (x, 1.075)], 1, -.082, -.068, "red", .002, ton=.5)
    klotz((1.78, 0, .06), (.40, .46, .12), "concrete", None, .025), strang([(1.78, 0, .1), (1.78, 0, .84)], .055, "steel", 8), strang([(1.66, 0, 1.05), (1.66, 0, .86), (1.90, 0, .86), (1.90, 0, 1.05)], .035, "iron", 6)
    for x in (-.35, .55):
        strang([(x, -.03, .86), (x, -.04, .76)], .010, "iron", 4)
    klotz((.1, -.045, .60), (1.30, .045, .36), "mail", (0, .03, 0), .012), text("BITTE", (.1, -.075, .60), .27, "ink", .008, rot=-.03)
    return ao(A.part())


def palette():
    A = Asset("palette")
    R = rs("palette")
    for k in range(3):
        with lage((R.uniform(-.03, .03), R.uniform(-.03, .03), k * .275), R.uniform(-.05, .05)):
            for y in (-.60, 0, .60):
                for x in (-.56, 0, .56):
                    klotz((x, y, .115), (.16, .14, .10), "rail", None, .010, ton=R.uniform(.2, .8))
                brett((-.68, y, .035), (.68, y, .035), .14, .03, "plank2")
            for i in range(5):
                x = -.56 + i * .28
                brett((x, -.72 + R.uniform(-.02, .02), .185), (x, .72, .185), .20, .035, ("plank", "holzgrau", "plank2")[R.randint(3)], biss=[(.04, 1, .08)] if (k, i) == (2, 4) else None)
                for y in (-.60, 0, .60):
                    schraube((x, y, .203), (0, 0, 1), .014, "nagel", "iron") if k == 2 else None
    return ao(A.part())


def bauzaun():
    """Drei Latten zum Mitnehmen"""
    from spuren import streifenbrett, lampe_
    A = Asset("bauzaun")
    for s in (-1, 1):
        klotz((s * 1.4, 0, .08), (.30, .95, .16), "dark", None, .04), strang([(s * 1.4, 0, .1), (s * 1.4, 0, 1.50)], .045, "steel", 8), drehteil([(.05, 0), (.05, .03), (0, .04)], "iron", 8, (s * 1.4, 0, 1.49)), lampe_((s * 1.4, 0, 1.50), "rlamp", .95)
        for z in (.45, .82, 1.20):
            klotz((s * 1.4, -.02, z), (.12, .14, .07), "iron", None, .01)
    streifenbrett(-1.76, 1.74, 1.21, 1.19, .24, -.09, 7), brett((-1.74, -.09, .82), (1.75, -.09, .83), .22, .045, "post", up=(0, -1, 0), n=2, biss=[(.97, 1, .08)]), streifenbrett(-1.74, 1.77, .44, .46, .24, -.09, 7)
    text("UMLEITUNG", (0, -.118, .825), .15, "ink", .006)
    return ao(A.part())


def rohre():
    A = Asset("rohre")
    for i, (x, z, d) in enumerate(((-.43, .40, 0), (.43, .40, .10), (0, 1.13, -.12))):
        drehteil([(.30, 1.7), (.385, 1.7), (.385, -1.25), (.44, -1.30), (.44, -1.70), (.42, -1.73), (.34, -1.73), (.30, -1.55), (.30, 1.7)][:-1], "concrete", 20, (x, d, z), (0, 1, 0), zu=True, crease=30, ton=.4 + .1 * i), drehteil([(.30, 1.2), (0, 1.2)], "black", 14, (x, d, z), (0, -1, 0)), drehteil([(.30, 1.3), (0, 1.3)], "black", 14, (x, d, z), (0, 1, 0))
    for y in (-.9, .9):
        for q in (-1, 1):
            blech([(0, 0), (.26, 0), (0, .22)] if q > 0 else [(0, 0), (0, .22), (-.26, 0)], 1, y - .09, y + .09, "plank2", .012, M=np.array([[1, 0, 0, q * .80], [0, 1, 0, 0], [0, 0, 1, 0]]))
        brett((-1.05, y, -.01), (1.05, y, -.01), .16, .06, "rail")
    P = [(-.80, .5, .14), (-.86, .5, .46), (-.44, .5, 1.20), (0, .5, 1.55), (.44, .5, 1.20), (.86, .5, .46), (.80, .5, .14)]
    strang(P, 1, "belt", flach=(.09, .016), up=lambda p: (p[0], 0, p[2] - .5), sm=2)
    return ao(A.part())


def container():
    """Seecontainer: gewelltes Blech, Eckbeschläge, Türen mit Stangen, einmal angefahren"""
    A = Asset("container")
    W, L, H0, H1 = 2.52, 5.96, .10, 2.52
    nah = DET[0] >= 1
    for s, l in seiten(W, L).items():
        if s == "vorn":
            continue
        with l:
            b = (W if s == "hinten" else L) / 2 - .12
            n = int(b * 2 / .28) if nah else 6
            X, Y = [], []
            for i in range(n):
                w = b * 2 / n
                x = -b + w * i
                for t, y in ((0, 0), (.30, 0), (.42, .07), (.88, .07)):
                    X.append(x + w * t), Y.append(y)
            X.append(b), Y.append(0)
            zz = np.linspace(H0 + .12, H1 - .12, 4 if nah else 2)
            V = [(x, y + .03 + (.16 * math.exp(-((x - .9) / .5) ** 2 - ((z - 1.0) / .45) ** 2) if s == "rechts" else 0), z) for z in zz for x, y in zip(X, Y)]
            k = len(X)
            fertig(V, [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(len(zz) - 1) for i in range(k - 1)], "blue", crease=30, ton=.5)
    for x in (-1, 1):
        for y in (-1, 1):
            klotz((x * (W / 2 - .06), y * (L / 2 - .06), (H0 + H1) / 2), (.16, .16, H1 - H0), "blue", None, .02, ton=.42)
            for z in (H0, H1):
                klotz((x * (W / 2 - .07), y * (L / 2 - .07), z), (.24, .24, .20), "iron", None, .025)
        for z in (H0 + .02, H1 - .02):
            klotz((x * (W / 2 - .05), 0, z), (.13, L - .2, .17), "blue", None, .02, ton=.42)
    for y in (-1, 1):
        for z in (H0 + .02, H1 - .02):
            klotz((0, y * (L / 2 - .05), z), (W - .2, .13, .17), "blue", None, .02, ton=.42)
    klotz((0, 0, H1 - .03), (W - .15, L - .15, .05), "blue", None, 0, ton=.55), klotz((0, 0, .06), (W - .3, L - .3, .1), "dunkel", None, 0)
    with lage((0, -L / 2, 0)):   # Türen
        for q in (-1, 1):
            relief((q * .56, .02, 1.31), (1.09, .07, 2.18), "navy", .02), relief((q * .56, -.02, 1.75), (.92, .05, .95), "navy", .03, ton=.6), relief((q * .56, -.02, .72), (.92, .05, .80), "navy", .03, ton=.6)
            for x in (.22, .86):
                strang([(q * x, -.09, .24), (q * x, -.09, 2.40)], .026, "steel", 6)
                for z in (.30, 1.30, 2.32):
                    klotz((q * x, -.07, z), (.12, .06, .10), "iron", None, .012)
            klotz((q * .22 + q * .16, -.12, 1.05), (.38, .035, .05), "steel", (0, q * -.05, 0), .008)
        relief((.62, -.05, 1.95), (.62, .02, .28), "mail", .006), text("FRISCHE LUFT", (.62, -.066, 1.95), .085, "ink", .005)
    with lage((W / 2, 0, 0), math.pi / 2):
        text("SCHWERE LUFT", (.2, -.012, 1.75), .52, "mail", .01)
    return ao(A.part())


def muell():
    """Müllcontainer mit Klappdeckel, Säcken daneben und einer alten Zahnbürste"""
    A = Asset("muell")
    blech([(-.52, .16), (.52, .16), (.60, 1.10), (-.60, 1.10)], 0, -.56, .56, "leaf3", .04, ton=.5)
    for q in (-1, 1):
        for x in (-.28, .28):
            relief((x, -.545 - .035 * 1, .66), (.10, .05, .82), "leaf3", .015, ton=.65)
        klotz((q * .60, 0, .98), (.07, .98, .11), "iron", None, .015), strang([(q * .64, -.25, .80), (q * .74, -.25, .80), (q * .74, .25, .80), (q * .64, .25, .80)], .022, "iron", 6)
        for y in (-.36, .36):
            drehteil([(0, .05), (.10, .05), (.11, .03), (.11, -.03), (0, -.05)][::1], "tire", 10, (q * .40, y, .11), (1, 0, 0)), klotz((q * .40, y, .19), (.13, .10, .06), "iron", None, .008)
    klotz((0, .02, 1.15), (1.22, 1.16, .08), "leaf3", (.0, 0, 0), .03), klotz((-.30, -.02, 1.26), (.60, 1.16, .07), "leaf3", (.10, .03, 0), .025, ton=.6), relief((.12, -.60, .74), (.50, .02, .34), "mail", .006), text("NUR", (.12, -.615, .82), .12, "ink", .005), text("HOLZ", (.12, -.615, .68), .14, "ink", .005)
    for c, r, s, m in (((.45, .82, 0), 1.0, 1, "dark"), ((-.38, .86, 0), .85, 2, "navy")):
        with lage(c, s * 1.3, np.eye(3) * r):
            plastik(ei((0, 0, .28), (.38, .33, .32)).u(rohr([(0, 0, .52), (.03, 0, .70), (.10, .02, .76)], [.13, .05, .09], .03), .08).i(eben((0, 0, .01), (0, 0, -1)), .03).disp(lambda P, s=s: F(.05) * rausch(P, 4.5, s) + F(.018) * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 9), .07), m, .05, 340, ab=.05)
    klotz((.72, -.35, .16), (.34, .30, .30), "sack", (0, 0, .3), .02), relief((.62, -.51, .26), (.2, .02, .1), "paper", 0)
    return ao(A.part())


def einkaufswagen():
    A = Asset("einkaufswagen")
    nah = DET[0] >= 1
    e = lambda t, z: ((-1 if t in (0, 3) else 1) * (.27 + (z - .5) * .16), (-.42 - (z - .5) * .26) if t in (0, 1) else (.46 + (z - .5) * .20), z)
    for z in (.50, .62, .75, .88, 1.02) if nah else (.50, 1.02):
        strang([e(t, z) for t in range(4)], .018 if z in (.50, 1.02) else .010, "chrome", 5, closed=True)
    for t in range(4):
        a, b, c, d = e(t, .5), e((t + 1) % 4, .5), e(t, 1.02), e((t + 1) % 4, 1.02)
        for i in range(6 if nah else 2):
            u = i / (6 if nah else 2)
            strang([np.array(a) * (1 - u) + np.array(b) * u, np.array(c) * (1 - u) + np.array(d) * u], .009 if u else .016, "chrome", 4)
    for i in range(5 if nah else 0):
        x = -.2 + i * .1
        strang([(x, -.40, .5), (x, .44, .5)], .009, "chrome", 4)
    for q in (-1, 1):
        strang([(q * .30, .56, 1.02), (q * .30, .66, 1.12), (q * .28, .52, .46), (q * .27, .44, .20), (q * .27, -.40, .20)], .018, "chrome", 6, sm=2)
        for y in (-.38, .42):
            klotz((q * .27, y, .15), (.05, .07, .09), "iron", None, .01), drehteil([(0, .028), (.065, .028), (.07, .015), (.07, -.015), (0, -.028)][::1], "tire", 10, (q * .27, y + .03, .07), (1, 0, 0))
    strang([(-.33, .67, 1.12), (.33, .67, 1.12)], .030, "red", 9, ende="rund")
    sack_((-.06, -.08, .50), .72, .4, "sack", 0, 4), drehteil([(.07, 0), (.07, .24), (.04, .30), (.04, .33), (0, .33)], "blue", 10, (.18, .22, .51)), klotz((.10, -.28, .64), (.20, .10, .26), "red", (0, .1, .2), .01)
    return ao(A.part())


def laterne():
    """Gaslaterne auf modern: Gussfuss mit Zahnkranz, geschwungener Arm, Schirm"""
    A = Asset("laterne")
    drehteil([(.27, 0), (.28, .06), (.24, .10), (.23, .34), (.17, .42), (.15, .50), (.105, .58), (.10, 1.05), (.13, 1.08), (.13, 1.13), (.09, 1.17), (.075, 3.35), (.11, 3.40), (.11, 3.46), (.06, 3.52), (.05, 3.62), (0, 3.66)], "navy", 12, crease=34, ton=.5)
    for i in range(8 if DET[0] >= 1 else 0):
        a = i * .785398
        relief((.232 * math.sin(a), -.232 * math.cos(a), .22), (.10, .03, .20), "navy", .015, A=_R((0, 0, a)), ton=.65)
    strang([(0, .06, 3.40), (0, -.02, 3.85), (0, -.30, 4.22), (0, -.68, 4.36), (0, -1.0, 4.34)], [.052, .050, .046, .042, .038], "navy", 8, sm=3)
    strang([(0, -.05, 3.46), (0, -.20, 3.72), (0, -.40, 3.78), (0, -.50, 3.92), (0, -.42, 4.02), (0, -.34, 3.95)], .018, "navy", 5, sm=2) if DET[0] >= 1 else None
    drehteil([(.21, -.06), (.36, -.08), (.38, -.06), (.34, .02), (.20, .12), (.09, .17), (.09, .23), (.05, .26), (0, .27)], "navy", 16, (0, -1.0, 4.14), crease=40), drehteil([(0, -.24), (.13, -.21), (.20, -.12), (.21, -.05)], "lamp", 14, (0, -1.0, 4.14), crease=70), drehteil([(.35, -.075), (.20, -.05)][::1], "white", 14, (0, -1.0, 4.14))
    relief((0, -.115, 1.62), (.17, .02, .24), "mail", .006), relief((0, -.13, 1.62), (.12, .01, .03), "red", 0)
    strang([(.098 * math.cos(a), .098 * math.sin(a), 2.35) for a in np.linspace(0, 6.283, 9)[:-1]], 1, "belt", flach=(.09, .014), up=lambda p: (p[0], p[1], 0), closed=True)
    return ao(A.part(), .5)


def ampel():
    A = Asset("ampel")
    drehteil([(.20, 0), (.21, .05), (.16, .10), (.13, .26), (.08, .32), (.068, 3.0), (.10, 3.04), (.10, 3.10), (0, 3.12)], "steel", 12, crease=34), klotz((0, .02, 3.55), (.46, .34, 1.32), "dark", None, .06), klotz((0, .02, 4.24), (.54, .44, .07), "dark", None, .025), klotz((0, .18, 3.55), (.66, .035, 1.50), "navy", None, .03)
    for i, m in enumerate(("rlamp", "stube", "leaf2")):
        z = 3.95 - i * .40
        drehteil([(.155, 0), (.165, .02), (.150, .03)], "iron", 14, (0, -.15, z), (0, -1, 0)), drehteil([(.148, .015), (.10, .05), (0, .065)], m, 14, (0, -.15, z), (0, -1, 0), crease=70)
        V = [(.17 * math.sin(a), y, z + .17 * math.cos(a)) for y in (-.15, -.36) for a in np.linspace(-1.5, 1.5, 8)]
        fertig(V, [(j + 8, j + 9, j + 1, j) for j in range(7)], "dark", crease=60), fertig(np.array(V) * 1.0 - (0, 0, .008), [(j, j + 1, j + 9, j + 8) for j in range(7)], "dark", crease=60)
    klotz((0, -.10, 1.15), (.16, .10, .24), "mail", None, .015), drehteil([(.035, 0), (.03, .02), (0, .022)], "red", 9, (0, -.15, 1.12), (0, -1, 0))
    return ao(A.part(), .4)


def hydrant():
    A = Asset("hydrant")
    drehteil([(.32, 0), (.32, .07), (.24, .09), (.21, .13), (.205, .60), (.26, .63), (.27, .67), (.26, .71), (.235, .73), (.22, .84), (.15, .94), (.07, .98), (.07, 1.04), (.055, 1.07), (0, 1.08)], "red", 18, crease=36, ton=.5)
    for i in range(6):
        a = i * 1.0472
        schraube((.275 * math.cos(a), .275 * math.sin(a), .07), (0, 0, 1), .03)
    for d in ((1, 0, 0), (-1, 0, 0), (0, -1, 0)):
        k = 1.25 if d[1] else 1
        drehteil([(.09 * k, .18), (.105 * k, .20), (.105 * k, .30), (.125 * k, .31), (.125 * k, .37), (.05, .385), (.045, .43), (0, .435)], "steel" if d[1] else "chrome", 12, (0, 0, .48), d, crease=34)
    strang([(.0, -.30, .60), (.05, -.27, .70), (.04, -.22, .76)], .010, "iron", 4), relief((0, -.21, .28), (.16, .02, .11), "mail", .004)
    return ao(A.part(), .3)


def kuebel():
    """Pflanzkübel aus Balken, an einer Ecke kostet jemand"""
    A = Asset("kuebel")
    for k in range(3):
        z = .13 + k * .235
        for q in (-1, 1):
            brett((-.78 - .04 * (k % 2), q * .46, z), (.78 + .04 * (k % 2), q * .46, z), .225, .09, ("plank2", "plank")[k % 2], up=(0, q, 0), biss=[(.97, 1, .12), (.90, 1, .08)] if k == 2 and q < 0 else None), brett((q * .74, -.42, z), (q * .74, .42, z), .225, .09, ("plank", "plank2")[k % 2], up=(q, 0, 0))
    klotz((0, 0, .62), (1.40, .84, .06), "soil", None, 0)
    for i, (x, y, r, m, b) in enumerate(((-.44, .06, .36, "leaf2", "rose"), (.02, .12, .44, "leaf3", None), (.46, -.02, .34, "leaf2", "hatrot"), (-.12, -.24, .24, "leaf", "paper"), (.30, .26, .28, "leaf2", None))):
        pflanze((x, y, .66 + r * .72), r, m, 26, b, i)
    return ao(A.part(), .4)


def sitzbank():
    A = Asset("sitzbank")
    for i in range(4):
        brett((-1.0, -.30 + i * .145, .485 + .012 * (i == 0)), (1.0, -.30 + i * .145, .485 + .012 * (i == 0)), .128, .045, ("plank", "plank2")[i % 2], biss=[(.03, -1, .07)] if i == 0 else None)
    for i in range(3):
        brett((-1.0, .24 + i * .045, .68 + i * .17), (1.0, .24 + i * .045, .68 + i * .17), .145, .045, ("plank2", "plank")[i % 2], up=(0, -1, .25))
    for s in (-1, 1):   # Gussfüsse mit Schnecke
        x = s * .78
        strang([(x, -.38, .03), (x, -.30, .10), (x, -.24, .30), (x, -.30, .44), (x, .14, .45), (x, .26, .60), (x, .40, 1.14)], [.040, .036, .032, .036, .036, .034, .026], "navy", 7, sm=3), strang([(x, .36, .03), (x, .28, .10), (x, .20, .30), (x, .12, .44)], [.040, .036, .032, .034], "navy", 7, sm=2), strang([(x, -.24, .22), (x, .22, .22)], .020, "navy", 5)
        strang([(x, -.36, .46), (x, -.40, .66), (x, -.30, .74), (x, .20, .74), (x, .32, .82)], .026, "navy", 6, sm=2)
    return ao(A.part(), .3)


def parkuhr():
    A = Asset("parkuhr")
    drehteil([(.15, 0), (.15, .03), (.07, .05), (.055, .09), (.05, 1.08), (.075, 1.10), (.075, 1.15), (0, 1.16)], "steel", 10, crease=34)
    blech([(-.17, 1.16), (.17, 1.16), (.19, 1.40), (.19, 1.58)] + [(.19 * math.cos(a), 1.58 + .19 * math.sin(a)) for a in np.linspace(.3, math.pi - .3, 7)] + [(-.19, 1.58), (-.19, 1.40)], 1, -.12, .12, "blue", .03, ton=.5)
    drehteil([(.13, 0), (.14, .015), (.12, .025), (.115, .01), (0, .01)], "chrome", 16, (0, -.12, 1.59), (0, -1, 0)), drehteil([(.112, .012), (0, .014)], "mail", 14, (0, -.12, 1.59), (0, -1, 0)), relief((.02, -.14, 1.62), (.014, .008, .09), "red", 0, .5), relief((0, -.125, 1.32), (.18, .02, .06), "dark", .006), drehteil([(.04, 0), (.035, .03), (0, .032)], "chrome", 9, (.08, -.12, 1.42), (0, -1, 0)), klotz((.08, -.16, 1.42), (.10, .02, .025), "chrome", (0, .6, 0), .004)
    return ao(A.part(), .3)


def kran():
    """Turmdrehkran, 21 m, am Haken hängt ein Sack, von dem niemand etwas weiss"""
    A = Asset("kran")
    nah = DET[0] >= 1
    klotz((0, 0, .32), (3.0, 3.0, .74), "concrete", None, .06), klotz((0, 0, .78), (1.9, 1.9, .22), "iron", None, .03)
    for x, y in ((-1.05, -1.05), (1.05, -1.05), (-1.05, 1.05), (1.05, 1.05)):
        klotz((x, y, 1.02), (.75, .75, .62), "concrete", (0, 0, .03 * x), .04, ton=.6)
    w = lambda z: .70 - .08 * z / 21
    for s in (-1, 1):
        for t in (-1, 1):
            strang([(s * w(0), t * w(0), .7), (s * w(21), t * w(21), 20.8)], .085, "red", 6)
    n = 10
    for i in range(n):
        z0, z1 = .9 + i * 2.0, .9 + (i + 1) * 2.0
        a, b = w(z0), w(z1)
        for k in range(4):
            p = [(-1, -1), (1, -1), (1, 1), (-1, 1)][k]
            q = [(1, -1), (1, 1), (-1, 1), (-1, -1)][k]
            strang([(p[0] * a, p[1] * a, z0), (q[0] * b, q[1] * b, z1)] if (i + k) % 2 else [(q[0] * a, q[1] * a, z0), (p[0] * b, p[1] * b, z1)], .045, "red", 4, ende="plan")
            if nah or i % 3 == 0:
                strang([(p[0] * b, p[1] * b, z1), (q[0] * b, q[1] * b, z1)], .04, "red", 4, ende="plan")
    if nah:
        for q in (-.2, .2):
            strang([(q, .45, .9), (q, .42, 20.6)], .025, "iron", 4)
        for i in range(32):
            strang([(-.2, .45, 1.2 + i * .6), (.2, .45, 1.2 + i * .6)], .016, "iron", 4, ende="plan")
    drehteil([(.95, 20.75), (1.05, 20.80), (1.05, 21.05), (.95, 21.1), (0, 21.1)], "iron", 18, crease=30)
    klotz((.95, -.9, 21.55), (1.3, 1.5, 1.7), "cream", None, .08, ton=.5), klotz((.95, -1.66, 21.7), (1.05, .06, 1.0), "glass", None, .03), klotz((1.61, -.9, 21.7), (.06, 1.1, 1.0), "glass", None, .03), klotz((.95, -.9, 22.45), (1.5, 1.7, .10), "iron", None, .03), text("HÖHER", (.95, -1.70, 21.02), .24, "ink", .01)
    # Ausleger: Dreigurt, Gegenausleger mit Gewichten, Turmspitze mit Abspannung
    for y in (-.45, .45):
        strang([(-7, y, 21.35), (17, y, 21.35)], .07, "red", 5)
    strang([(-.6, 0, 22.45), (17, 0, 22.0)], .075, "red", 5)
    m = 14
    for i in range(m):
        x0, x1 = -.6 + 17.4 * i / m, -.6 + 17.4 * (i + 1) / m
        zt = lambda x: 22.45 - .45 * (x + .6) / 17.6
        for y in (-.45, .45):
            strang([(x0, y, 21.35), ((x0 + x1) / 2, 0, zt((x0 + x1) / 2)), (x1, y, 21.35)], .035, "red", 4, ende="plan")
        if nah:
            strang([(x0, -.45, 21.35), (x1, .45, 21.35)], .03, "red", 4, ende="plan")
    for s in (-1, 1):
        strang([(s * .45, 0, 21.2), (0, 0, 24.6)], .075, "red", 5)
    for p in ((9.5, 0, 22.2), (-6.4, 0, 21.4)):
        strang([(0, 0, 24.5), p], .028, "iron", 4)
    for i in range(3):
        klotz((-6.4 + i * .62, 0, 20.75), (.54, 1.5, 1.5), "concrete", (0, .03 * (i - 1), 0), .05, ton=.4 + .1 * i)
    drehteil([(0, 24.5), (.10, 24.55), (.12, 24.65), (.08, 24.8), (0, 24.85)], "rlamp", 9)
    klotz((13.05, 0, 21.15), (.9, .8, .22), "iron", None, .03)
    for q in (-.2, .2):
        strang([(13.05 + q, 0, 21.1), (13.05 + q * .5, 0, 13.6)], .018, "dark", 4)
    klotz((13.05, 0, 13.45), (.42, .24, .5), "red", None, .05), strang([(13.05, 0, 13.2), (13.05, 0, 12.98), (13.20, 0, 12.84), (13.08, 0, 12.70), (12.94, 0, 12.80)], .05, "iron", 7, sm=2)
    with lage((13.05, 0, 10.85)):
        sack_((0, 0, 0), 2.6, .3, "sack", 0, 9, "belt")
    return ao(A.part(), 1.0)


def geruestwand():
    """Fassadengerüst mit Netz, Leitern, Brettern und Farbeimern"""
    from spuren import streifenbrett
    A = Asset("geruestwand")
    nah = DET[0] >= 1
    for x in (-4.6, -1.5, 1.5, 4.6):
        for y in (-4.62, -3.75):
            strang([(x, y, .05), (x, y, 10.4)], .05, "steel", 7), klotz((x, y, .04), (.34, .34, .07), "plank2", (0, 0, .2 * x), .01)
        for z in (2.45, 5.05, 7.65) if nah else ():
            strang([(x, -4.7, z), (x, -3.68, z)], .04, "steel", 5), klotz((x, -4.62, z), (.13, .13, .13), "iron", None, .012), klotz((x, -3.75, z), (.13, .13, .13), "iron", None, .012)
    for k, z in enumerate((2.55, 5.15, 7.75)):
        for i in range(3):
            y = -4.52 + i * .32
            for j, (a, b) in enumerate(((-4.85, -1.4), (-1.65, 1.65), (1.4, 4.9))):
                if (k, j) == (1, 1) and i == 1:
                    continue
                brett((a, y, z + .03 * (j % 2)), (b, y, z + .03 * (j % 2)), .30, .05, ("plank", "holzgrau", "plank2")[(i + j + k) % 3], n=2 if nah else 1, bogen=-.03, biss=[(.96, 1, .09)] if (k + i + j) % 4 == 0 else None)
        for h in (.50, 1.0):
            strang([(-4.75, -4.64, z + h), (4.75, -4.64, z + h)], .035, "steel", 5)
        brett((-4.75, -4.70, z + .12), (4.75, -4.70, z + .12), .17, .03, "plank2", up=(0, -1, 0))
    for (x0, z0), (x1, z1) in (((-4.6, .1), (-1.5, 2.5)), ((1.5, 2.6), (4.6, 5.1)), ((-4.6, 5.2), (-1.5, 7.7))):
        strang([(x0, -4.72, z0), (x1, -4.72, z1)], .035, "steel", 5)
    for x, z in ((.5, 0), (3.6, 2.6), (-.6, 5.2)):   # Leitern
        for q in (-.2, .2):
            brett((x + q, -4.30, z + .1), (x + q + .35, -4.02, z + 3.0), .07, .045, "holzhell", up=(1, 0, 0))
        for i in range(8 if nah else 0):
            t = (i + .5) / 8
            strang([(x - .2 + .35 * t, -4.30 + .28 * t, z + .1 + 2.9 * t), (x + .2 + .35 * t, -4.30 + .28 * t, z + .1 + 2.9 * t)], .02, "holzhell", 5, ende="plan")
    # Netz mit Falten und Schriftband
    nx, nz = (13, 5) if nah else (5, 3)
    U, T = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nz))
    V = np.stack([-4.55 + 3.0 * U, -4.74 - .09 * np.sin(U * 9.4) * (.4 + T) - .05 * np.sin(T * 3.14), 7.62 - 2.3 * T - .10 * np.sin(U * 9.4 + 1) * T], -1).reshape(-1, 3)
    P = [(b * nx + a, b * nx + a + 1, b * nx + a + nx + 1, b * nx + a + nx) for b in range(nz - 1) for a in range(nx - 1)]
    fertig(V, [p[::-1] for p in P], "leaf3", crease=80, ton=.5), fertig(V + (0, .012, 0), P, "leaf3", crease=80, ton=.35)
    tafelbrett([("HIER ENTSTEHT", .30, .18), ("VERMUTLICH ETWAS", .24, -.18)], 3.05, 3.25, 2.9, .78, .3, "mail", -4.74, .02, "ink", rand="red", frei=True)
    for x, z, m in ((2.7, 5.2, "red"), (3.1, 5.2, "blue"), (-3.2, 2.6, "white")):
        drehteil([(.13, 0), (.15, .28), (.16, .30), (.14, .30), (.135, .24), (0, .24)], "steel", 12, (x, -4.2, z)), drehteil([(.136, .243), (0, .246)], m, 12, (x, -4.2, z)), strang([(x - .15, -4.2, z + .28), (x, -4.24, z + .42), (x + .15, -4.2, z + .28)], .010, "iron", 4)
    return ao(A.part(), .6)


def schlauch():
    """Betonmischer, dreht sich nicht mehr"""
    A = Asset("schlauch")

    for q in (-1, 1):
        brett((q * .55, -1.15, .46), (q * .55, 1.15, .46), .13, .10, "red", up=(q, 0, 0)), strang([(q * .58, .75, .46), (q * .52, .30, 1.55)], .065, "red", 7), strang([(q * .58, -.55, .46), (q * .52, .15, 1.50)], .055, "red", 7)
        with lage((q * .82, -.5, .42)):
            drehteil([(.20, -.10), (.23, -.12), (.38, -.12), (.42, -.08), (.42, .08), (.38, .12), (.23, .12), (.20, .10)], "tire", 18, axis=(1, 0, 0), zu=True, crease=34), drehteil([(0, -.05), (.21, -.05), (.21, .05), (0, .05)], "red", 12, axis=(1, 0, 0))
        strang([(q * .55, 1.1, .46), (q * .55, 1.15, .0)], .05, "iron", 6), klotz((q * .55, 1.15, .02), (.22, .22, .05), "iron", None, .01)
    klotz((0, -1.05, .46), (1.2, .14, .14), "red", None, .02), klotz((0, 1.05, .46), (1.2, .14, .14), "red", None, .02), strang([(0, -1.1, .46), (0, -1.75, .40)], .05, "iron", 7), drehteil([(.05, 0), (.10, .03), (.05, .12), (0, .13)], "iron", 10, (0, -1.75, .36))
    t = np.array((0, .72, .62))
    t /= np.linalg.norm(t)
    drehteil([(0, -1.05), (.30, -1.02), (.72, -.62), (.84, -.18), (.84, .12), (.80, .22), (.62, .62), (.46, .95), (.48, 1.0), (.42, 1.0), (.40, .90), (.0, .55)], "sand", 24, (0, .16, 1.55), t, crease=30, ton=.55), drehteil([(.845, -.10), (.89, -.08), (.89, .04), (.845, .06)], "iron", 24, (0, .16, 1.55), t, crease=30)
    drehteil([(.42, .92), (0, .90)], "concrete", 16, (0, .16, 1.55), t, ton=.4)
    plastik(ei((0, 1.32, .02), (.50, .40, .13)).disp(lambda P: F(.07) * rausch(P, 4, 3), .08), "concrete", .07, 200, ab=.04, ton=.3)
    klotz((-.75, .1, 1.0), (.34, .5, .46), "steel", None, .05), strang([(-.93, -.1, 1.05), (-1.02, -.1, 1.2)], .04, "iron", 7)
    return ao(A.part(), .5)


def ordner():
    """Bauwagen der Crew: Bretterwände, Tonnendach, Tür mit Treppe, Ofenrohr"""
    A = Asset("ordner")
    nah = DET[0] >= 1
    W, L = 2.4, 4.6
    klotz((0, 0, .62), (2.3, 4.7, .16), "rail", None, .02), strang([(0, -2.3, .58), (0, -3.1, .42)], .06, "iron", 7), drehteil([(.05, 0), (.10, .03), (.06, .14), (0, .15)], "iron", 9, (0, -3.1, .38))
    for s, l in seiten(W, L).items():
        with l:
            b = (W if s in ("vorn", "hinten") else L) / 2
            fertig([(-b, .02, .7), (b, .02, .7), (b, .02, 2.62), (-b, .02, 2.62)], [(0, 1, 2, 3)], "red", ton=.4)
            n = int(b * 2 / .29) if nah else 1
            for i in range(n):
                relief((-b + b * 2 * (i + .5) / n, -.02, 1.66), (b * 2 / n - .014, .05, 1.92), "red", .012, ton=rnd.uniform(.35, .65))
            for q in (-1, 1):
                relief((q * (b - .06), -.05, 1.66), (.14, .08, 1.98), "cream", .015)
            relief((0, -.05, .76), (b * 2, .08, .14), "cream", .015), relief((0, -.05, 2.58), (b * 2, .08, .14), "cream", .015)
            if s == "links":
                tuer(1.1, .74, .9, 1.7, "cream", "post", "bretter", tief=-.06, stufe_=False), fenster(-.75, 1.75, 1.1, .8, "post", "rail", True, "blue", True, "cream", tief=-.06, art="brett")
            if s == "rechts":
                fenster(0, 1.75, 1.3, .8, "post", "rail", False, None, False, "cream", tief=-.06), tafelbrett([("PAUSE", .30, 0)], -1.5, 1.75, 1.1, .5, .3, "mail", -.08, .05)
    A_ = np.linspace(0, math.pi, 11 if nah else 6)   # Tonnendach aus Blech, Rippen
    V = [(1.36 * math.cos(a), y, 2.60 + .62 * math.sin(a)) for y in (-2.5, 2.5) for a in A_]
    k = len(A_)
    fertig(V, [(j, j + k, j + k + 1, j + 1) for j in range(k - 1)], "steel", crease=70, ton=.45), fertig(np.array(V) * (1, 1, 1) - (0, 0, .04), [(j + 1, j + k + 1, j + k, j) for j in range(k - 1)], "dunkel", crease=70)
    for y in np.linspace(-2.45, 2.45, 7 if nah else 3):
        strang([(1.38 * math.cos(a), y, 2.60 + .64 * math.sin(a)) for a in A_], .030, "steel", 5)
    for y in (-2.32, 2.32):
        blech([(1.25 * math.cos(a), 2.60 + .56 * math.sin(a)) for a in A_], 1, y - .02, y + .02, "red", .0)
    strang([(.55, 1.3, 2.95), (.55, 1.3, 3.75)], .09, "iron", 9, ende="plan"), drehteil([(.19, 3.80), (.18, 3.83), (0, 3.93)], "iron", 10, (.55, 1.3, 0)), drehteil([(.10, 3.70), (.03, 3.85)], "iron", 6, (.55, 1.3, 0))
    for y in (-1.4, 1.4):
        rad_((1.02, y, .42), .42, .12, "rail", 6), rad_((-1.02, y, .42), .42, .12, "rail", 6), strang([(-1.0, y, .42), (1.0, y, .42)], .045, "iron", 6)
    for i in range(3):   # Treppe vor der Tür (links)
        brett((-1.42 - i * .24, -1.62, .56 - i * .20), (-1.42 - i * .24, -.62, .56 - i * .20), .24, .05, ("plank", "plank2")[i % 2])
    for y in (-1.60, -.64):
        brett((-1.28, y, .66), (-2.02, y, .04), .15, .05, "rail", up=(0, 1, 0))
    return ao(A.part(), .6)


def portal():
    """Tunnel, aus dem der Verkehr kommt und in dem er verschwindet: Keilsteinbogen, Stützmauer, Laternen"""
    A = Asset("portal")
    nah = DET[0] >= 1
    bog = lambda r, a: (r * math.cos(a) * 1.0, 1.2 + r * .86 * math.sin(a))
    A_ = np.linspace(-.12, math.pi + .12, 19 if nah else 11)
    k = len(A_)
    # Röhre: kurzer Steinring, dann Dunkel. Weiter hinten liegt schon der Berg, der sonst hell in der Öffnung stünde
    B = [bog(5.4, a) for a in A_]
    B = [(B[0][0], -.6)] + B + [(B[-1][0], -.6)]
    for y0, y1, m, t in ((-.05, .55, "feldstein", .1), (.55, 1.30, "dark", .3)):
        fertig([(x, y, z) for y in (y0, y1) for x, z in B], [(j, j + 1, j + k + 3, j + k + 2) for j in range(k + 1)], m, crease=60, ton=t)
    fertig([(x * 1.01, 1.25, z) for x, z in B], [tuple(range(k + 2))], "black")
    # Stirnmauer mit Öffnung: als Ringstreifen vom Bogen zum Rand
    O = [(max(-8.6, min(8.6, 11.5 * math.cos(a))), min(7.6, 1.2 + 11.5 * math.sin(a)) if math.sin(a) > 0 else -.6) for a in A_]
    I = [bog(5.4, a) for a in A_]
    V = [(x, -.05, z) for x, z in I] + [(x, -.05, z) for x, z in O]
    fertig(V, [(j, j + k, j + k + 1, j + 1) for j in range(k - 1)], "feldstein", crease=30, ton=.35)
    if nah:   # Quader auf der Mauer
        R = rs("portal")
        for r in range(12):
            z, x = -.30 + r * .66, -8.6
            while x < 8.5:
                w = min(R.uniform(.9, 1.7), 8.6 - x)
                m = x + w / 2
                if ((abs(m) + w / 2 - .3) / 6.0) ** 2 + (max(0, z - 1.0) / 5.3) ** 2 > 1.0 and not (abs(m) < 2.5 and z > 6.4):
                    a = min(((abs(m) - w / 2) / 6.35) ** 2 + (max(0, z - .8) / 5.5) ** 2, 9)
                    if a > .97:
                        relief((m, -.10, z), (w - .04, .18 + R.uniform(0, .08), .62), "feldstein", .06, R.uniform(-.01, .01), ton=R.uniform(.25, .9))
                x += w
    n = 17 if nah else 9
    for i in range(n):   # Keilsteine
        a = math.pi * (i + .5) / n
        x, z = bog(5.85, a)
        s = i == n // 2
        relief((x, -.30, z), (math.pi * 5.7 / n - .05, .75 + (.25 if s else 0), 1.0 + (.35 if s else .12 * (i % 2))), "bank", .06, math.pi / 2 - a, ton=R.uniform(.35, .7) if nah else .5)
    for q in (-1, 1):
        klotz((q * 5.75, -.30, .4), (1.15, .8, 2.1), "bank", None, .06), klotz((q * 8.7, .2, 3.4), (1.0, 1.3, 8.6), "feldstein", None, .10, ton=.4), klotz((q * 8.7, .2, 7.85), (1.4, 1.7, .4), "bank", None, .06)
        with lage((q * 6.9, -.55, 3.3)):
            strang([(0, .4, .35), (0, -.05, .42), (0, -.12, .28)], .03, "iron", 5, sm=2), drehteil([(.05, .28), (.22, .14), (.23, .10), (.10, .10)], "iron", 10, (0, -.12, 0)), drehteil([(0, -.22), (.12, -.20), (.16, .10)], "lamp", 10, (0, -.12, 0))
    klotz((0, .25, 7.75), (17.6, 1.2, .42), "bank", None, .06), klotz((0, 2.4, 7.4), (17.0, 4.0, .9), "feldstein", None, .10, ton=.3)
    klotz((0, -.20, 8.36), (5.0, .20, .92), "blue", (0, .012, 0), .04), klotz((0, -.31, 8.36), (4.75, .04, .72), "navy", (0, .012, 0), .02), text("STADTTUNNEL", (0, -.35, 8.36), .52, "mail", .03, rot=-.012)
    for x in (-6, -3.4, 3.2, 6.1):
        pflanze((x, .1, 8.05), .55, "leaf3", 18, None, int(x * 9), .6)
    return ao(A.part(), 1.6)


# Requisiten für die Gags ---------------------------------------------------------------------------------
def socke():
    A = Asset("socke")
    strang([(0, 0, .40), (0, 0, .28), (0, .005, .14), (0, -.03, .055), (0, -.14, .035), (0, -.26, .035)], [.078, .074, .076, .082, .074, .052], "cloud", 12, sm=2, ton=.5, wulst=lambda s, w: 1 + .03 * math.sin(s * 60))
    drehteil([(.080, .34), (.092, .35), (.092, .42), (.084, .43), (.066, .43), (.064, .36)], "red", 14, crease=50), drehteil([(.079, .29), (.082, .295), (.082, .315), (.079, .32)], "blue", 14)
    for i in range(9 if DET[0] >= 1 else 0):   # Rippen am Bund
        a = i * .698
        relief((.093 * math.sin(a), -.093 * math.cos(a), .385), (.012, .006, .07), "red", 0, A=_R((0, 0, a)), ton=.35)
    drehteil([(.030, 0), (0, .012)], "rose", 8, (.01, -.30, .040), (0, -1, 0)), naht([(-.05, -.24, .075), (0, -.25, .085), (.05, -.24, .075)], "blue", .02, .012, .005, n=(0, -.4, 1))
    return ao(A.part(), .1, ground=False)


def automat():
    """Parkscheinautomat für das Armaturenbrett"""
    A = Asset("automat")
    klotz((0, 0, .11), (.20, .14, .22), "blue", None, .018), klotz((0, 0, .225), (.215, .155, .018), "navy", None, .006), relief((0, -.072, .165), (.14, .012, .062), "dark", .004), relief((0, -.080, .165), (.12, .004, .042), "stube", 0), text("0:01", (0, -.083, .165), .032, "ink", .002)
    relief((-.045, -.074, .10), (.045, .010, .012), "chrome", .002), drehteil([(.016, 0), (.014, .010), (0, .011)], "red", 9, (.05, -.071, .10), (0, -1, 0)), relief((0, -.074, .048), (.12, .014, .028), "dark", .003), brett((0, -.085, .046), (0, -.135, .020), .085, .002, "paper", up=(0, -.3, 1), n=2, bogen=.006)
    return ao(A.part(), .1, ground=False)


def schildblatt():
    """Drehendes Werbeschild mit Ausleger, das die Gasse sperrt"""
    A = Asset("schildblatt")
    P = [(-2.35, -1.02), (2.35, -1.02), (2.35, 1.02), (1.95, 1.22), (.9, 1.26), (.0, 1.48), (-.9, 1.26), (-1.95, 1.22), (-2.35, 1.02)]
    blech([(x, z + .1) for x, z in P], 1, -.15, .15, "red", .05, ton=.5)
    for s in (-1, 1):
        blech([(x * .93, z * .90 + .1) for x, z in P], 1, -.19 if s < 0 else .15, -.15 if s < 0 else .19, "mail", .015)
        n = 22 if DET[0] >= 1 else 0   # Glühbirnen am Rand
        U = np.array(P + P[:1])
        D = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(U, axis=0), axis=1))])
        for i in range(n):
            t = D[-1] * (i + .5) / n
            x, z = np.interp(t, D, U[:, 0]) * .965, np.interp(t, D, U[:, 1]) * .95 + .1
            drehteil([(.055, 0), (.05, .035), (0, .06)], "stube" if i % 4 else "dark", 7, (x, s * .152, z), (0, s, 0), crease=70)
        text("GRATIS", (0, s * .20, .58), .92, "red", .03, back=s > 0), text("KOMMT AUF DICH ZU", (0, s * .20, -.36), .34, "ink", .02, back=s > 0)
    strang([(0, 0, -2.1), (0, 0, 1.75)], .13, "steel", 12), drehteil([(.20, -1.02), (.20, -.88), (.13, -.84)], "iron", 14), drehteil([(.13, 1.50), (.20, 1.55), (.20, 1.66), (.12, 1.72), (.12, 1.80), (.24, 1.90), (.27, 2.05), (.18, 2.22), (0, 2.27)], "rlamp", 14, crease=50)
    klotz((0, 0, -2.0), (1.05, 1.05, .46), "concrete", None, .06), klotz((0, 0, -1.74), (.62, .62, .08), "iron", None, .015)
    for x, y in ((-.24, -.24), (.24, -.24), (-.24, .24), (.24, .24)):
        schraube((x, y, -1.70), (0, 0, 1), .045)
    return ao(A.part(), .6)


MOEBEL = [(schlagbaum,), (palette,), (bauzaun,), (rohre,), (container,), (muell,), (einkaufswagen,), (laterne,), (ampel,), (hydrant,), (kuebel,), (sitzbank,), (parkuhr,), (kran,), (geruestwand,), (schlauch,), (ordner,), (portal,), (socke,), (automat,), (schildblatt,)]
BAU = HAEUSER + GROSS + MOEBEL
DETAIL = {}
OHNE_FERN = (socke, automat)
