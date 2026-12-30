"""Small Town: die Bank mit dem Holzgiebel, die Wassermühle und das Versteck."""
from bau import *
from kit import _R


# Umriss eines Bibers von der Seite: Paddelschwanz, runder Rücken, stumpfe Schnauze mit zwei Zähnen
WETTERBIBER = [(-1.30, 1.16), (-1.24, 1.06), (-1.04, 1.03), (-.80, 1.08), (-.62, 1.13), (-.52, 1.02), (-.40, .98), (.34, .98), (.42, 1.04), (.44, 1.14), (.58, 1.17), (.62, 1.06), (.70, 1.06), (.71, 1.18), (.86, 1.22), (.92, 1.31), (.88, 1.40), (.74, 1.45), (.66, 1.55), (.58, 1.58), (.55, 1.64), (.48, 1.64), (.46, 1.58), (.32, 1.56), (.10, 1.62), (-.18, 1.61), (-.42, 1.50), (-.60, 1.30), (-.80, 1.24), (-1.04, 1.28), (-1.22, 1.26)]


def becken(cx, y0, y1, z, w, wand_=.95, m=("plank", "plank2"), pf=(), zu=None):
    """Offenes Sammelbecken: Bodenbretter längs, verschieden lange Seitenwände, Pfosten mit Streben"""
    n = 6
    for i in range(n):
        x = cx - w / 2 + w * (i + .5) / n
        brett((x, y0 + rnd.uniform(-.04, .04), z), (x, y1 - rnd.uniform(0, .12), z), w / n - .016, .07, m[i % 2], n=2, dreh=rnd.uniform(-.015, .015), biss=[(.93, 1, .07)] if i == 4 else None)
    for y in (y0 - .3, (y0 + y1) / 2, y1 + .35):
        klotz((cx, y, z - .12), (w + .5, .17, .17), "rail", (0, 0, rnd.uniform(-.02, .02)), .018)
    for q, (a, b) in pf:
        for k in range(3):
            zz = z + .06 + (k + .5) * wand_ / 3
            brett((cx + q * w / 2, a + rnd.uniform(-.05, .05), zz), (cx + q * w / 2, b + rnd.uniform(-.10, .05), zz + rnd.uniform(-.015, .015)), wand_ / 3 - .014, .06, m[(k + 1) % 2], up=(q, 0, 0), n=2, biss=[(.95, 1, .08)] if k == 2 else None)
        for y in (a - .25, (a + b) / 2, b + .3):
            klotz((cx + q * (w / 2 + .075), y, z + wand_ * .42), (.10, .14, wand_ * 1.15), "rail", (0, rnd.uniform(-.02, .02), 0), .014)
            for k in (0, 2):
                schraube((cx + q * (w / 2 + .13), y, z + .06 + (k + .5) * wand_ / 3), (q, 0, 0), .024, "sechs")
    if zu:
        for k in range(3):
            brett((cx - zu / 2, y1, z + .06 + (k + .5) * .24), (cx + zu / 2, y1, z + .06 + (k + .5) * .24), .225, .06, m[k % 2], up=(0, -1, 0), n=1)


def bank():
    """Small Town Savings: Backstein auf Feldstein, Vorbau aus Holz, Dach aus Biberschwanzziegeln. Nullpunkt Boden Mitte, Front y = -3,4"""
    A = Asset("bank")
    W, D, H = 9.0, 6.0, 5.3
    c = (0, .2, 0)
    klotz((0, -.2, .12), (10, 7.7, .56), "feldstein", None, .06, ton=.35)
    for s, l in seiten(10, 7.7, (0, -.2, 0)).items():
        with l:
            b = 5 if s in ("vorn", "hinten") else 3.85
            sockel(-b, b, -.16, .40, 0, "feldstein", .07, .95, seed=len(s))
    loch = {"vorn": [(-3.2, 2.45, 1.15, 1.75)], "rechts": [(-1.35, 2.6, 1.15, 1.6), (1.35, 2.6, 1.15, 1.6)], "links": [(-1.35, 2.6, 1.15, 1.6), (1.35, 2.6, 1.15, 1.6)], "hinten": [(-2.6, 2.6, 1.15, 1.6), (.2, 1.62, 1.2, 2.4)]}
    for s, l in seiten(W, D, c).items():
        with l:
            b = (W if s in ("vorn", "hinten") else D) / 2
            wand(-b, b, .3, H, "ziegel", loch[s], seed=len(s))
            for q in (-1, 1):
                ecksteine(q * b, .42, H - .1, "bank", .44, seed=len(s) + q, s=-q)
            sockel(-b, b, .40, .92, 0, "feldstein", .06, .6, seed=7 + len(s))
            relief((0, -.05, H - .08), (b * 2 + .16, .14, .20), "rail", .02)
            for x, z, w, h in loch[s]:
                if s == "hinten" and h > 2:
                    tuer(x, .42, w, h, "bank2", "post", "bretter", stufe_=False)
                else:
                    fenster(x, z, w, h, "post", "bank", s == "links" and x < 0, laden="mint" if s != "hinten" else None, bogen=True, fasche="bank", schief=.07 if x > 0 and s == "rechts" else 0, gitter=s in ("vorn", "hinten"), vorhang="paper", sprossen=(1, 2))
    # Mauerblende hinter den beiden Tresoren: Quader, Ring aus Keilsteinen
    for x, r in ((0, 1.42), (3.1, 1.28)):
        with lage((x, -2.8, .22 + 1.42 if x == 0 else .22 + 1.32)):
            if DET[0] < 1:
                drehteil([(r, 0), (r, .20), (r + .33, .20), (r + .33, 0)], "bank", 18, axis=(0, -1, 0), ton=.5)
            n = 14 if DET[0] >= 1 else 0
            for i in range(n):
                a = 6.283185 * (i + .5) / n
                relief(((r + .16) * math.sin(a), -.10, (r + .16) * math.cos(a)), (6.283 * (r + .16) / n - .03, .24, .38), "bank", .03, a, ton=rnd.uniform(.35, .65))
    tafelbrett("TRESOR", 0, 4.02, 2.0, .56, .36, "mail", -2.86, -.025, "ink", 1, "bank2"), tafelbrett("KEIN TRESOR", 3.12, 3.74, 2.3, .50, .27, "mail", -2.86, .04, "ink", 1, "bank2")
    # Vorbau: gebeilte Pfosten, einer angenagt und verbunden, darauf der Träger mit dem Schild
    pfosten((-3.95, -3.35, .38), 4.5, .19, "rail", None, "feldstein", seed=1), pfosten((-2.05, -3.35, .38), 4.5, .19, "rail", 1.55, "feldstein", seed=2), pfosten((4.55, -3.35, .38), 4.5, .19, "rail", None, "feldstein", seed=3)
    brett((-4.9, -3.42, 5.02), (4.95, -3.42, 4.98), .34, .30, "rail", up=(0, -1, 0), n=4, bogen=-.03, fase=.03, ton=.4)
    for x, q in ((-3.95, 1), (4.55, -1)):
        brett((x + q * .1, -3.38, 4.05), (x + q * .72, -3.38, 4.86), .15, .13, "rail", up=(0, -1, 0), fase=.015)
    for i in range(13 if DET[0] >= 1 else 0):   # Balkenköpfe tragen das Vordach
        x = -4.7 + i * .78
        klotz((x, -3.35, 5.24), (.14, 1.9, .17), "rail", None, .015, ton=rnd.uniform(.2, .8), weg=("+z",))
    tafelbrett("SMALL TOWN SAVINGS", 0, 5.62, 8.3, .92, .58, "mail", -4.36, .008, "ink", 1, "bank2")
    # Giebel mit senkrechter Schalung, dahinter der Dachstuhl
    with lage((0, -4.02, 0)):
        giebel(-5.0, 5.0, 5.32, 8.12, "holzgrau", .12, art="schalung", seed=1)
    fertig([(-5, -4.0, 5.32), (5, -4.0, 5.32), (5, -2.7, 5.32), (-5, -2.7, 5.32)], [(3, 2, 1, 0)], "rail", ton=.3)
    with lage((0, 3.2, 0), math.pi):
        giebel(-4.6, 4.6, 5.25, 7.95, "holzgrau", -.12, art="schalung", seed=2)
    satteldach(9.3, 7.4, 5.40, 2.85, "dachrot", (0, -.45), (.62, .30), .12, seed=4, flick=1, sag=.16, b=.46, r=.40)
    # Uhr mit Zähnen, steht seit Jahren auf kurz vor Feierabend
    zahnzeichen((.12, -4.06, 6.78), .60, "chrome")
    # Rinnen: rechts hängt sie und wird von einem Gurt gehalten
    with lage((0, 0, 0), math.pi / 2):
        rinne(-4.1, 3.2, -5.34, 5.02, fall=((3.0, .4),), lose=True)
    with lage((0, 0, 0), -math.pi / 2):
        rinne(-3.2, 4.1, -5.34, 5.02, fall=((-3.0, .4),))
    if DET[0] >= 1:
        strang([(5.36, -3.4, 5.0), (5.30, -3.4, 4.76), (4.98, -3.4, 5.1), (4.90, -3.4, 5.32)], 1, "belt", flach=(.07, .014), up=(0, 1, 0), sm=3), schnalle_((5.42, -3.4, 4.98), .17, ((0, 0, 1), (0, 1, 0), (-1, 0, 0)))
    kamin(2.6, 1.7, 6.0, 8.55, .74, "ziegel", 2, .03)
    # Wetterbiber auf dem First
    with lage((.12, -2.6, 8.12)):
        strang([(0, 0, 0), (0, 0, 1.15)], .028, "iron", 6), strang([(-.62, 0, .72), (.62, 0, .72)], .018, "iron", 5)
        blech([(.58, .66), (.80, .72), (.58, .78)], 1, -.012, .012, "iron", .004)
        # Umriss: Paddelschwanz, runder Rücken, stumpfe Schnauze mit zwei Zähnen
        blech(WETTERBIBER, 1, -.022, .022, "iron", .006, ton=.35)
    # Kleinstadt: Bank zum Dösen, Blumenkübel, Öffnungszeiten, Laterne
    with lage((-3.2, -3.02, .40)):
        for i in range(3):
            brett((-.75, -.10 - i * .14, .46), (.75, -.10 - i * .14, .455), .12, .04, "plank", biss=[(.1, -1, .05)] if i == 2 else None)
        for q in (-.6, .6):
            klotz((q, -.24, .21), (.10, .42, .42), "rail", None, .012)
    for q, y in ((-4.62, -3.75), (1.55, -3.05)):
        drehteil([(0, 0), (.22, 0), (.27, .34), (.30, .36), (.30, .42), (.25, .42), (.24, .36), (0, .36)], "dachrot", 12, (q, y, .40), ton=.5), pflanze((q, y, 1.02), .32, "leaf2", 20, "rose", int(y * 9))
    with lage((-4.95, -3.35, 3.3)):
        strang([(0, 0, .35), (-.05, -.35, .42), (-.05, -.42, .25)], .022, "iron", 6, sm=3), drehteil([(.05, .22), (.12, .16), (.13, .14), (.11, .14)], "iron", 8, (-.05, -.42, 0)), drehteil([(0, -.12), (.07, -.10), (.09, .0), (.09, .14), (0, .14)], "lamp", 8, (-.05, -.42, 0))
    becken(0, -3.25, -7.15, 1.15, 3.2, .95, pf=((-1, (-3.3, -6.15)), (1, (-3.3, -6.15))), zu=.95)
    for q in (-1, 1):
        for y in (-3.95, -6.65):
            klotz((q * 1.32, y, .20), (.22, .22, 1.75), "rail", (0, q * .03, .06), .022, ton=.4), klotz((q * 1.32, y, -.52), (.46, .46, .22), "feldstein", (0, 0, .2), .04)
        brett((q * 1.32, -4.0, .28), (q * 1.32, -5.5, 1.02), .15, .06, "plank2", up=(q, 0, 0))
    return ao(A.part("body"), 1.5)


def muehle():
    """Wassermühle: Feldstein unten, vorkragendes Fachwerk oben, steiles Dach mit Aufzugsgiebel"""
    A = Asset("mill")
    B, T = 6.0, 6.4
    lo = {"vorn": [(1.3, 1.25, 1.45, 2.25), (-1.4, 1.5, .8, .8)], "rechts": [(-1.9, 1.7, .7, .7)], "links": [(0, 1.6, .9, .9)], "hinten": [(-1.2, 1.6, .9, .9)]}
    for s, l in seiten(B, T).items():
        with l:
            b = (B if s in ("vorn", "hinten") else T) / 2
            for r in range(5 if DET[0] >= 1 else 1):   # Mauer aus Feldsteinen in krummen Lagen
                z0, z1 = (-.35 + r * .60, .25 + r * .60) if DET[0] >= 1 else (-.35, 2.65)
                R = rs("feld", s, r)
                fertig([(-b, 0, z0), (b, 0, z0), (b, 0, z1), (-b, 0, z1)], [(0, 1, 2, 3)], "feldstein", ton=.15)
                x = -b - .04
                while DET[0] >= 1 and x < b:
                    w = min(R.uniform(.55, 1.25), b + .04 - x)
                    w = b + .04 - x if b - (x + w) < .25 else w
                    if not any(abs(x + w / 2 - q[0]) < (w + q[2]) / 2 - .10 and abs((z0 + z1) / 2 - q[1]) < (.6 + q[3]) / 2 - .10 for q in lo[s]):
                        relief((x + w / 2, -.05, (z0 + z1) / 2 + R.uniform(-.02, .02)), (w - .03, .16 + R.uniform(0, .07), .57), "feldstein", .055, R.uniform(-.03, .03), ton=R.uniform(.15, .9))
                    x += w
            for x, z, w, h in lo[s]:
                if h > 2:
                    tuer(x, z - h / 2, w, h, "bank2", "rail", "bretter", tief=.02, stufe_=True)
                else:
                    fenster(x, z, w, h, "post", "rail", fasche="rail", tief=.06, vorhang=None, sprossen=(1, 1))
    # Geschoss aus Fachwerk, ringsum vorkragend
    z0, z1, B2, T2_ = 2.72, 5.35, 6.5, 6.9
    lo = {"vorn": [(-1.45, 4.05, 1.15, 1.25)], "rechts": [(1.6, 4.05, 1.0, 1.15)], "links": [(-1.55, 4.05, 1.1, 1.15), (1.55, 4.05, 1.1, 1.15)], "hinten": [(1.45, 4.05, 1.1, 1.15)]}
    for s, l in seiten(B2, T2_).items():
        with l:
            b = (B2 if s in ("vorn", "hinten") else T2_) / 2
            wand(-b, b, z0, z1, "putzsand", lo[s], seed=3 + len(s), tief=.14)
            relief((0, -.06, z0 + .10), (b * 2 + .24, .22, .26), "rail", .025, ton=.4), balken((-b, z1 - .12), (b, z1 - .12), .24, .12)
            st = [-b + .10, -b * .36, b * .36, b - .10]
            for x in st:
                balken((x, z0 + .2), (x, z1 - .2), .19, .11)
            if DET[0] >= 1:
                balken((-b + .2, z0 + .3), (-b * .36 - .12, z1 - .3), .15, .10), balken((b - .2, z0 + .3), (b * .36 + .12, z1 - .3), .15, .10)
                for i in range(9):   # Balkenköpfe unter dem Vorsprung
                    klotz((-b + .3 + (b * 2 - .6) * i / 8, .02, z0 - .13), (.17, .62, .19), "rail", None, .018, ton=rnd.uniform(.2, .8))
            for x, z, w, h in lo[s]:
                fenster(x, z, w, h, "post", "rail", fasche="rail", tief=.14, licht=s == "links" and x > 0, laden="mint" if s != "rechts" else None, art="brett", kasten=s == "vorn", schief=-.06 if s == "hinten" else 0)
    for q, yy in (("vorn", -T2_ / 2), ("hinten", T2_ / 2)):
        with lage((0, yy, 0), WAND[q]):
            giebel(-3.35, 3.35, 5.35, 8.35, "plank2", art="schalung", seed=len(q), y=-.03)
            if q == "vorn":   # Luke mit Aufzug, daran ein Sack mit unklarem Inhalt
                relief((0, -.10, 6.35), (1.0, .08, 1.1), "bank2", .015), relief((0, -.15, 6.35), (.09, .05, 1.25), "bank2", .01, .72), relief((0, -.13, 6.95), (1.25, .12, .12), "rail", .015)
                brett((0, .4, 7.35), (0, -1.15, 7.42), .17, .20, "rail", up=(1, 0, 0), fase=.02)
                drehteil([(.05, -.03), (.13, -.035), (.10, 0), (.13, .035), (.05, .03)], "iron", 12, (0, -1.0, 7.22), (1, 0, 0), zu=True, ton=.4)
                strang([(0, -1.13, 7.2), (.02, -1.13, 5.9), (0, -1.13, 4.95)], .02, "sack", 5)
                sack_((0, -1.13, 4.18), 1.25, .4, seed=3)
    satteldach(6.9, 7.6, 5.32, 3.35, "dachplum", (0, 0), (.45, .28), 0, seed=9, flick=1, sag=.20, b=.46, r=.40)
    kamin(-1.6, 1.0, 6.6, 9.3, .70, "feldstein", 1, -.04)
    # Wellbock, Lager und Zulauf
    strang([(2.7, 0, 1.1), (5.05, 0, 1.1)], .20, "rail", 10, ende="plan")
    for x in (3.02, 5.02):
        drehteil([(.21, -.06), (.27, -.05), (.27, .05), (.21, .06)], "iron", 14, (x, 0, 1.1), (1, 0, 0), ton=.35)
    klotz((3.22, 0, .55), (.34, .95, .55), "rail", None, .03)
    for i in range(4):   # Gerinne von hinten über das Rad
        brett((3.55 + i * .32, 4.9, 4.42), (3.55 + i * .32, .55, 4.20), .30, .05, ("plank", "plank2")[i % 2], n=2)
    for q in (3.38, 4.82):
        for k in range(2):
            brett((q, 4.9, 4.56 + k * .21), (q, .75, 4.34 + k * .21), .20, .05, ("plank2", "plank")[k], up=(1, 0, 0), n=2, biss=[(.96, 1, .07)] if k else None)
    for y in (4.4, 2.6):
        for q in (3.45, 4.75):
            brett((q, y, -.6), (q, y, 4.3), .17, .17, "rail", up=(0, 1, 0), fase=.018)
        klotz((4.1, y, 4.10), (1.75, .16, .16), "rail", None, .016), brett((3.45, y + .1, 1.4), (4.75, y + .1, 3.6), .12, .05, "plank2", up=(0, 1, 0))
    # Mühlstein lehnt an der Wand, Säcke daneben
    with lage((2.55, -3.62, .42), A=_R((.22, 0, 0))):
        drehteil([(.10, -.10), (.62, -.10), (.66, -.06), (.66, .06), (.62, .10), (.10, .10)], "kerb", 22, axis=(0, 1, 0), zu=True, ton=.5)
        for i in range(8 if DET[0] >= 1 else 0):
            relief((.36 * math.sin(i * .7854), -.10, .36 * math.cos(i * .7854)), (.03, .02, .44), "feldstein", .004, i * .7854 + .3, ton=.1)
    for x, y, r in ((-2.45, -3.66, .3), (-1.90, -3.78, -.9), (-2.75, -4.12, 1.6)):
        sack_((x, y, -.06), 1.1, r, seed=int(-y * 100))
    A.part("body")
    # Rad: zwei Felgen aus Bohlensegmenten, Speichen, Schaufeln mit Rückenbrett
    n = 16
    for x in (3.55, 4.65):
        P = [(x, 2.72 * math.cos(6.283185 * i / 16), 1.1 + 2.72 * math.sin(6.283185 * i / 16)) for i in range(16)]
        for i in range(16):
            brett(P[i], P[(i + 1) % 16], .36, .09, ("rail", "plank2")[i % 2], up=(1, 0, 0), fase=.014, n=1)
        for i in range(8):
            a = i * .785398
            d = np.array((0, math.cos(a), math.sin(a)))
            brett(np.array((x, 0, 1.1)) + d * .30, np.array((x, 0, 1.1)) + d * 2.62, .17, .10, "rail", up=(1, 0, 0), fase=.016)
        drehteil([(.21, -.10), (.50, -.10), (.54, 0), (.50, .10), (.21, .10)], "rail", 16, (x, 0, 1.1), (1, 0, 0), ton=.4), drehteil([(.505, -.045), (.555, -.045), (.555, .045), (.505, .045)], "iron", 16, (x, 0, 1.1), (1, 0, 0), ton=.35)
    for i in range(n):
        a = i * 6.283185 / n + .1
        d, t = np.array((0, math.cos(a), math.sin(a))), np.array((0, -math.sin(a), math.cos(a)))
        c = np.array((4.1, 0, 1.1)) + d * 2.62
        brett(c - (.53, 0, 0), c + (.53, 0, 0), .56, .05, ("plank", "holzgrau", "plank2")[i % 3], up=t + d * .5, fase=.010, biss=[(.6, 1, .10)] if i == 5 else None)
    A.part("rad", (4.1, 0, 1.1), "body")
    return ao(A, 1.3, solo=("rad",))
