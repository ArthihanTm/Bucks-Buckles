"""Biber und Ausrüstung."""
from kit import *

BONES = {  # Name: (Elternteil, Ursprung x rechts, y vorwärts, z hoch)
    "hips": ("", 0, 0, .22), "spine": ("hips", 0, 0, .40), "head": ("spine", 0, .01, .66), "helmet": ("head", 0, 0, 1.06), "teeth": ("head", 0, .30, .74),
    "pupL": ("head", -.105, .285, .915), "pupR": ("head", .105, .285, .915), "lidL": ("head", -.105, .22, .915), "lidR": ("head", .105, .22, .915), "browL": ("head", -.11, .29, 1.02), "browR": ("head", .11, .29, 1.02),
    "armL": ("spine", -.27, .03, .58), "handL": ("armL", -.43, .09, .40), "armR": ("spine", .27, .03, .58), "handR": ("armR", .43, .09, .40),
    "legL": ("hips", -.16, 0, .20), "footL": ("legL", -.17, .02, .06), "legR": ("hips", .16, 0, .20), "footR": ("legR", .17, .02, .06),
    "tail1": ("hips", 0, -.27, .17), "tail2": ("tail1", 0, -.60, .11), "cheekL": ("head", -.17, .20, .79), "cheekR": ("head", .17, .20, .79),
}
SH, TH = (.27, .58), math.radians(47)   # Schulter und Drehung in die T-Haltung


def tpose(s, x, y, z):
    """Punkt um die Schulter nach aussen drehen"""
    dx, dz = s * x - SH[0], z - SH[1]
    return (s * (SH[0] + dx * math.cos(TH) - dz * math.sin(TH)), y, SH[1] + dx * math.sin(TH) + dz * math.cos(TH))


for _n, _s in (("handL", -1), ("handR", 1)):
    BONES[_n] = (BONES[_n][0],) + tpose(_s, *BONES[_n][1:])
NAMES = list(BONES)


def seg_d(P, a, b):
    a, b = np.array(a, np.float32), np.array(b, np.float32)
    ab = b - a
    t = np.clip(((P - a) @ ab) / max(1e-6, float(ab @ ab)), 0, 1)[:, None]
    return np.linalg.norm(P - (a + ab * t), axis=1)


def skin(p):
    """Gewichte aus dem Abstand zu den Gliedmassen, damit die Haut weich mitgeht."""
    V, G = p["V"], p["G"]
    s = {"hips": ((0, 0, .12), (0, 0, .34), .36), "spine": ((0, 0, .42), (0, 0, .58), .33), "head": ((0, .02, .76), (0, 0, 1.02), .28),
         "armL": (tpose(-1, -.29, .04, .555), tpose(-1, -.40, .08, .44), .10), "handL": (tpose(-1, -.43, .09, .40), tpose(-1, -.45, .12, .30), .09), "armR": (tpose(1, .29, .04, .555), tpose(1, .40, .08, .44), .10), "handR": (tpose(1, .43, .09, .40), tpose(1, .45, .12, .30), .09),
         "legL": ((-.16, 0, .17), (-.17, .01, .09), .11), "legR": ((.16, 0, .17), (.17, .01, .09), .11), "tail1": ((0, -.26, .17), (0, -.5, .13), .10), "tail2": ((0, -.62, .11), (0, -.95, .06), .12)}
    names = list(s)
    D = np.stack([(np.maximum(seg_d(V, a, b), .004) / r) ** -7 for a, b, r in s.values()], 1)
    J, W = np.zeros((len(V), 4), np.uint8), np.zeros((len(V), 4), np.float32)
    o = np.argsort(-D, 1)[:, :4]
    w = np.take_along_axis(D, o, 1)
    w /= w.sum(1, keepdims=True)
    J[:], W[:] = np.array([NAMES.index(n) for n in names])[o], w
    for i, g in enumerate(G):
        if g and g != "skin":
            J[i], W[i] = (NAMES.index(g), 0, 0, 0), (1, 0, 0, 0)
    q = np.round(W * 255)
    q[:, 0] += 255 - q.sum(1)
    return J, q / 255


def gurtweg(pts, h, d, m, tag):
    """Flaches Band entlang eines Weges auf dem Körper, die breite Seite liegt an."""
    pts = [Vector(p) for p in pts]
    vs, fs, n = [], [], len(pts)
    for k, p in enumerate(pts):
        t = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
        o = Vector((p.x, p.y, 0)).normalized()
        w = t.cross(o).normalized()
        o = w.cross(t).normalized()
        vs += [p - w * h - o * d, p - w * h * .92 + o * d, p + w * h * .92 + o * d, p + w * h - o * d]
    for k in range(n - 1):
        for i in range(3):
            fs.append((k * 4 + i, k * 4 + i + 1, (k + 1) * 4 + i + 1, (k + 1) * 4 + i))
    return raw(vs, fs, m, tag)


def biber():
    A = Asset("biber")
    prof = [(.10, .17), (.15, .30), (.22, .37), (.32, .40), (.43, .385), (.54, .345), (.65, .305), (.76, .295), (.87, .285), (.96, .25), (1.03, .185), (1.075, .09)]
    body = [loft([(0, -.01, z) for z, _ in prof], [r for _, r in prof], "fur", seg=36, flat=(1, .93))]
    body += [ell((s * .165, .165, .775), (.15, .13, .12), "fur") for s in (-1, 1)]
    body += [ell((s * .225, -.03, 1.02), (.072, .04, .075), "fur") for s in (-1, 1)]
    for s in (-1, 1):
        body += [loft([(s * .20, .02, .60), tpose(s, s * .33, .05, .52), tpose(s, s * .425, .09, .41), tpose(s, s * .44, .10, .36)], [.115, .10, .085, .075], "fur"), loft([(s * .15, 0, .22), (s * .17, .01, .06)], [.13, .095], "fur")]
    body += [loft([(0, -.24, .19), (0, -.36, .16), (0, -.48, .13)], [.14, .10, .075], "fur")]
    merge(body, "fur", .02, 9, 4600, "skin")
    ell((0, .16, .36), (.30, .25, .225), "furl", nu=26, tag="skin")
    merge([ell((0, .245, .80), (.155, .12, .105), "furl"), ell((-.085, .285, .765), (.095, .09, .085), "furl"), ell((.085, .285, .765), (.095, .09, .085), "furl")], "furl", .018, 8, 700, "head")
    ell((0, .375, .845), (.078, .055, .052), "black", .85, tag="head")
    ell((-.03, .418, .868), (.016, .01, .010), "white", tag="head")
    for s in (-1, 1):
        ell((s * .047, .345, .645), (.043, .026, .092), "tooth", .5, tag="teeth")
        ell((s * .105, .215, .915), (.092, .085, .115), "white", tag="head", nu=24)
        ell((s * .099, .293, .908), (.026, .014, .03), "black", tag="pupL" if s < 0 else "pupR")
        side = "L" if s < 0 else "R"
        # Lid: halbe Schale, klappt über das Auge
        lid = ell((s * .105, .215, .915), (.099, .092, .122), "fur", tag="lid" + side, nu=20, nv=14)
        for v in lid.data.vertices:
            if v.co.z < .985 and v.co.y > .19:
                v.co.z = max(v.co.z, .985)
        loft([(s * .19, .24, 1.028), (s * .11, .285, 1.05), (s * .035, .285, 1.035)], [.024, .034, .024], "tail", tag="brow" + side, seg=10)
        # Handschuh
        g = [ell((s * .445, .105, .315), (.068, .062, .078), "glove")]
        g += [ell((s * (.445 + q * .034), .125, .235), (.023, .026, .042), "glove", nu=10, nv=8) for q in (-1, 0, 1)] + [ell((s * .39, .155, .30), (.026, .030, .030), "glove", nu=10, nv=8)]
        for o in (merge(g, "glove", .013, 5, 520, "hand" + side), ring((s * .438, .098, .385), .074, .02, "glove", (s * .1, .1, 1), 18, 8, "hand" + side)):
            for v in o.data.vertices:
                v.co = Vector(tpose(s, *v.co))
        f = [ell((s * .175, .075, .045), (.095, .15, .05), "tail")] + [ell((s * .175 + q * .055, .215, .035), (.032, .06, .032), "tail", nu=10, nv=8) for q in (-1, 0, 1)]
        merge(f, "tail", .016, 5, 420, "foot" + side)
        loft([(s * .10, .345, .79), (s * .28, .32, .815)], [.006, .003], "tail", seg=5, tag="head"), loft([(s * .10, .345, .77), (s * .27, .325, .755)], [.006, .003], "tail", seg=5, tag="head")
    # Weste viel zu klein, Gurt mit Riesenschnalle
    loft([(0, -.01, z) for z in (.405, .42, .50, .58, .625, .635)], [.392, .405, .375, .345, .328, .315], "vest", seg=34, flat=(1, .95), tag="skin", caps=False)
    for z0, r0, z1, r1 in ((.445, .402, .475, .391), (.53, .371, .558, .36)):
        loft([(0, -.01, z0 - .004), (0, -.01, z0), (0, -.01, z1), (0, -.01, z1 + .004)], [r0 - .01, r0 + .004, r1 + .004, r1 - .01], "reflect", seg=34, flat=(1, .95), tag="skin", caps=False)
    loft([(0, -.01, z) for z in (.285, .292, .352, .36)], [.40, .422, .418, .40], "belt", seg=34, flat=(1, 1.0), tag="skin", caps=False)
    for (w, h, d), y, m, e in (((.125, .10, .03), .425, "steel", .4), ((.092, .067, .03), .438, "dark", .4), ((.062, .042, .03), .452, "red", .5)):
        ell((0, y, .33), (w, d, h), m, e, tag="hips")
    # Sicherheitsgurt wie im Auto: zwei Träger von der Schnalle über die Schultern zum Rücken, dahinter die Werkzeugplatte
    def haut(z, w, d):
        q = float(np.interp(z, [a for a, _ in prof], [b_ for _, b_ in prof])) + d
        return (q * math.cos(w), q * .95 * math.sin(w) - .01, z)
    for s in (-1, 1):
        weg = [(.355, 66), (.42, 65), (.49, 62), (.555, 56), (.610, 45), (.650, 28), (.668, 6), (.665, -16), (.640, -38), (.590, -56), (.520, -66), (.44, -72), (.36, -76)]
        pts = [haut(z, math.radians(w), .026) for z, w in weg]
        pts = [(s * x, y, z) for x, y, z in pts]
        gurtweg(pts, .036, .014, "belt", "skin")
    box((0, -.372, .505), (.25, .045, .25), "trunk", r=.5, tag="spine")
    for lean, y in ((-.62, -.405), (.74, -.465)):   # je zwei Schlaufen auf der Achse des Stiels
        ax = Vector((-math.sin(lean), 0, math.cos(lean)))
        for k in (-.085, .085):
            ring(Vector((0, y, .50)) + ax * k, .043, .013, "steel" if k > 0 else "belt", ax, 16, 8, "spine")
    # Paddelschwanz mit Rautenmuster
    vs, fs, nn = [], [], 18
    for side in (1, -1):
        for j in range(nn + 1):
            for i in range(nn + 1):
                a, b = i / nn * 2 - 1, j / nn * 2 - 1
                x, y = a * math.sqrt(1 - b * b / 2), b * math.sqrt(1 - a * a / 2)
                th = .055 * max(0, 1 - x * x - y * y) ** .4
                gro = -.014 * max(max(0, math.cos((x * 6 + y * 4.4) * 1.5)) ** 8, max(0, math.cos((x * 6 - y * 4.4) * 1.5)) ** 8)
                vs.append((.255 * y * (1 - .16 * x), -.74 + .37 * x, .09 - .04 * x * -1 + side * (th + gro)))
    w = nn + 1
    for q in (0, 1):
        for j in range(nn):
            for i in range(nn):
                k = q * w * w + j * w + i
                fs.append((k, k + 1, k + w + 1, k + w) if q else (k, k + w, k + w + 1, k + 1))
    # Umlaufrichtung: Oberseite nach oben
    raw(vs, fs, "tail", "skin")
    # Winziger Helm
    ell((0, -.005, 1.09), (.135, .15, .10), "hat", tag="helmet", nu=24)
    ell((0, .01, 1.062), (.168, .19, .020), "hat", tag="helmet", nu=26, nv=8)
    loft([(0, .135 * math.cos(a), 1.092 + .105 * math.sin(a)) for a in [math.pi * i / 10 for i in range(11)]], .021, "vest", seg=8, tag="helmet")
    for s in (-1, 1):
        loft([(s * .155, .01, 1.06), (s * .262, .05, .93), (s * .262, .11, .80), (s * .14, .20, .672), (0, .235, .655)], .010, "dark", seg=6, tag="head")
    A.part("body")
    return ao(A, .30)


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
                box((q * .036, -.018, s * d * .72), (.062, .110, d * .62), "gold", r=.55, seg=2), box((q * .040, .058, s * d * .70), (.082, .036, d * .55), "gold", rot=(0, 0, q * -.30), r=.8, seg=2)
            else:
                z0, z1 = (d * .9, d * 1.16) if grob else (d * .45, d * .92)
                x0, x1, y0, y1, u = q * .036 - .031, q * .036 + .031, -.076, .062, .010
                P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                I = [(x0 + u, y0 + u), (x1 - u, y0 + u), (x1 - u, y1 - u), (x0 + u, y1 - u)]
                fs = [(4, 5, 6, 7)] + ([] if grob else [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)])
                raw([(x, y, s * z0) for x, y in P] + [(x, y, s * z1) for x, y in I], fs if s > 0 else [g[::-1] for g in fs], "gold")
    A.part()
    return ao(A, .12, ground=False)


def geraete():
    out = []
    # Kelle: flache Münze mit Kerbe, so gross wie der Oberkörper
    A = Asset("kelle")   # Winkerkelle aus Email, oben angenagt: so gross wie der Oberkörper
    loft([(0, 0, -.18), (0, 0, .42)], [.030, .032], "trunk", seg=12), ell((0, 0, -.19), (.048, .048, .034), "red", nu=14), loft([(0, 0, .38), (0, 0, .50)], [.050, .040], "steel", seg=12)
    def scheibe(r, d, m, y=0.0, n=48):
        """Scheibe mit Bissspur zweier Schneidezähne am oberen Rand"""
        rand = []
        for k in range(n):
            a = 6.2832 * k / n + math.pi / 2
            q = 1.0
            w = abs(math.atan2(math.sin(a - 1.95), math.cos(a - 1.95)))
            if w < .30:
                q = 1 - .17 * (1 - (abs(w - .15) / .15) ** 2 * .55)
            rand.append((r * q * math.cos(a), r * q * math.sin(a)))
        vs = [(x * f, y + s * h, .74 + z * f) for s in (1, -1) for f, h in ((1, d * .45), (.97, d), (.9, d * 1.02)) for x, z in rand] + [(0, y + d, .74), (0, y - d, .74)]
        fs = []
        for s in (0, 1):
            o = s * 3 * n
            for a in range(2):
                fs += [(o + a * n + k, o + a * n + (k + 1) % n, o + (a + 1) * n + (k + 1) % n, o + (a + 1) * n + k)[::1 if s else -1] for k in range(n)]
            fs += [(o + 2 * n + k, o + 2 * n + (k + 1) % n, 6 * n + s)[::1 if s else -1] for k in range(n)]
        fs += [(k, (k + 1) % n, 3 * n + (k + 1) % n, 3 * n + k) for k in range(n)]
        return raw(vs, fs, m)
    scheibe(.275, .022, "red"), scheibe(.212, .030, "hat"), scheibe(.075, .038, "red")
    for s in (-1, 1):   # Zahnpaar als Zeichen der Firma
        for q in (-1, 1):
            box((q * .036, s * .044, .74), (.060, .016, .110), "tooth", r=.6)
    for a in (.5, 2.4, 4.0, 5.4):
        ell((.243 * math.cos(a), 0, .74 + .243 * math.sin(a)), (.013, .030, .013), "steel", nu=8, nv=6)
    out.append(ao(A.part()))
    A = Asset("schaufel")
    loft([(0, 0, -.33), (0, 0, .42)], [.027, .029], "trunk", seg=12), loft([(-.085, 0, -.37), (.085, 0, -.37)], .027, "red", seg=10)
    for s in (-1, 1):
        loft([(s * .083, 0, -.365), (s * .05, 0, -.30), (0, 0, -.25)], [.020, .020, .026], "steel", seg=8)
    loft([(0, 0, .32), (0, 0, .42), (0, -.012, .54)], [.040, .042, .028], "steel", seg=12)
    vs, fs, nx, nz = [], [], 10, 12   # Blatt: gewölbt, unten rund, an der Schneide abgenutzt
    for s in (1, -1):
        for k in range(nz + 1):
            v = k / nz
            w = .19 * (1 - .10 * v) * (1 - max(0, (v - .62) / .38) ** 2.4 * .86) * (.82 + .18 * min(1, v * 6))
            for i in range(nx + 1):
                u = i / nx * 2 - 1
                vs.append((u * w, .85 * (u * w) ** 2 * (1 - .4 * v) - .045 + .05 * (1 - v) ** 3 + s * .011, .45 + v * .50))
    m = (nx + 1) * (nz + 1)
    for s in (0, 1):
        for k in range(nz):
            for i in range(nx):
                a = s * m + k * (nx + 1) + i
                f = (a, a + 1, a + nx + 2, a + nx + 1)
                fs.append(f if s else f[::-1])
    rand = [i for i in range(nx + 1)] + [k * (nx + 1) + nx for k in range(1, nz + 1)] + [nz * (nx + 1) + i for i in range(nx - 1, -1, -1)] + [k * (nx + 1) for k in range(nz - 1, 0, -1)]
    fs += [(rand[k], rand[(k + 1) % len(rand)], m + rand[(k + 1) % len(rand)], m + rand[k]) for k in range(len(rand))]
    raw(vs, fs, "steel")
    out.append(ao(A.part()))
    A = Asset("erde")   # Klumpen auf dem Schaufelblatt
    ell((0, .02, 0), (.15, .09, .19), "soil", lump=.5, nu=16), ell((.06, .06, .08), (.08, .06, .08), "soil", lump=.4, nu=12), ell((-.07, .05, -.07), (.07, .05, .07), "rock", nu=10)
    out.append(ao(A.part()))
    # Ein Erkennungsteil je Biber
    A = Asset("krawatte")   # Prokurist: zu lang, sitzt über der Weste
    vs = [(x, y, z) for (z, w, y) in ((.655, .034, .335), (.625, .030, .352), (.50, .058, .392), (.40, .070, .425), (.345, .0, .445)) for x in (-w, w)]
    raw(vs + [(x, y + .016, z) for x, y, z in vs], [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(4)] + [(10 + 2 * k, 10 + 2 * k + 2, 10 + 2 * k + 3, 10 + 2 * k + 1) for k in range(4)], "navy"), ell((0, .345, .645), (.042, .03, .035), "navy", nu=12)
    out.append(ao(A.part()))
    A = Asset("bleistift")   # hinter dem Ohr
    loft([(.245, -.10, 1.01), (.262, .16, 1.035)], .017, "red", seg=8), loft([(.262, .16, 1.035), (.265, .20, 1.039)], [.017, .004], "bite", seg=8)
    out.append(ao(A.part()))
    A = Asset("gehoer")   # Klatscher: Gehörschutz, er ist sich selbst zu laut
    loft([(.29 * math.cos(a), -.02, .93 + .30 * math.sin(a)) for a in [math.pi * i / 14 for i in range(15)]], .024, "dark", seg=8)
    for s in (-1, 1):
        ell((s * .305, -.02, .915), (.062, .10, .115), "red", .8, nu=18), ell((s * .268, -.02, .915), (.045, .088, .10), "dark", .8, nu=16)
    out.append(ao(A.part()))
    A = Asset("becher")   # Gleichmut: Becher am Gurt
    c = (.405, -.06, .245)
    loft([(c[0], c[1], c[2] + z) for z in (0, .01, .10, .14)], [.055, .064, .080, .084], "mint", seg=16), ell((c[0], c[1], c[2] + .132), (.072, .072, .012), "trunk", nu=14, nv=6), ring((c[0] + .10, c[1], c[2] + .075), .042, .013, "mint", (0, 1, 0), 14, 6)
    out.append(ao(A.part()))
    A = Asset("rolle")   # Pfropf: Klebebandrolle am Gurt
    ring((.425, .02, .285), .085, .036, "sack", (1, 0, 0), 20, 8), ring((.425, .02, .285), .050, .014, "dark", (1, 0, 0), 16, 6)
    out.append(ao(A.part()))
    A = Asset("klemmbrett")
    box((0, 0, 0), (.34, .025, .44), "trunk", r=.3), box((0, .016, -.01), (.29, .012, .37), "paper", r=.3), box((0, .028, .19), (.14, .03, .05), "steel", r=.5)
    for i in range(4):
        box((-.02, .024, .10 - i * .07), (.20 - .04 * (i % 2), .006, .014), "ink", r=.4)
    ring((.07, .024, -.12), .045, .007, "red", (0, 1, 0), 18, 6)
    out.append(ao(A.part()))
    A = Asset("plan")
    box((0, 0, 0), (.62, .015, .42), "paper", r=.4), loft([(-.31, 0, -.2), (-.31, 0, .2)], .018, "paper", seg=10), loft([(.31, 0, -.2), (.31, 0, .2)], .018, "paper", seg=10)
    loft([(-.2, .012, .12), (.05, .012, .02), (-.12, .012, -.08), (.16, .012, -.13)], .008, "red", seg=6), ell((-.22, .012, .13), (.03, .008, .03), "ink"), box((.19, .012, -.13), (.08, .01, .05), "truck", r=.5)
    # Rückseite: ein Pfeil nach oben, damit man sieht, dass der Plan verkehrt gehalten wird
    loft([(0, -.012, -.15), (0, -.012, .05)], .022, "red", seg=8)
    raw([(x, y, z) for y in (-.022, -.006) for x, z in ((-.10, .03), (.10, .03), (0, .17))], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "red")
    box((-.21, -.012, -.12), (.12, .01, .07), "truck", r=.5), ell((.21, -.012, .10), (.045, .01, .045), "gold")
    out.append(ao(A.part()))
    A = Asset("schnalle")   # Sicherheitsgurt: absichtlich viel zu gross, vorne ist +y
    box((0, 0, 0), (.33, .085, .27), "steel", r=.45, seg=3), box((0, .038, 0), (.215, .05, .155), "dark", r=.4, seg=2), box((0, .064, 0), (.135, .045, .088), "red", r=.5, seg=2)
    for s in (-1, 1):   # Bügel für das Band und zwei Zähne, weil auch die Schnalle zur Crew gehört
        box((s * .185, 0, 0), (.055, .05, .19), "steel", r=.5, seg=2), box((s * .034, .03, -.135), (.052, .045, .085), "tooth", r=.45, seg=2)
    out.append(ao(A.part(), .3))
    A = Asset("stempel")
    loft([(0, 0, 0), (0, 0, .03), (0, 0, .05), (0, 0, .10), (0, 0, .14)], [.05, .05, .022, .02, .034], "red", seg=14)
    out.append(ao(A.part()))
    A = Asset("pfeil")   # Navigator hält ihn aus dem Fenster
    loft([(0, 0, 0), (0, 0, .75)], .03, "trunk", seg=10), box((0, 0, .95), (.62, .07, .26), "red", r=.4)
    vs = [(x, y, z) for y in (-.035, .035) for x, z in ((.22, .66), (.62, .95), (.22, 1.24))]
    raw(vs, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "red")
    box((-.02, .045, .95), (.46, .02, .09), "post", r=.4)
    out.append(ao(A.part()))
    A = Asset("sauger")
    loft([(0, -.15, .02), (0, .02, 0), (0, .22, .0), (0, .34, 0)], [.07, .09, .11, .20], "steel", seg=20), ring((0, .35, 0), .20, .03, "red", (0, 1, 0), 24, 8), ell((0, .35, 0), (.185, .02, .185), "black")
    out.append(ao(A.part()))
    A = Asset("sauger_breit")
    loft([(0, -.15, .02), (0, .02, 0), (0, .24, .0), (0, .44, 0)], [.08, .11, .17, .36], "steel", seg=24, flat=(1.35, .8)), ring((0, .45, 0), .36, .04, "red", (0, 1, 0), 28, 8), ell((0, .45, 0), (.42, .02, .28), "black")
    out.append(ao(A.part()))
    # Biberdollar: dicke Scheibe mit gefrästem Rand, erhabenem Kranz und zwei Schneidezähnen als Prägung
    out += [muenze("muenze", 18, .052), muenze("muenze_mittel", 18, .052, mittel=True), muenze("muenze_fein", 30, .052, fein=True), muenze("muenze_grob", 9, .052, grob=True), muenze("muenze_mini", 14, .052, grob=True)]
    A = Asset("tasse")
    loft([(0, 0, 0), (0, 0, .01), (0, 0, .11), (0, 0, .15)], [.055, .062, .085, .09], "post", seg=18), ring((0, 0, .15), .083, .012, "post", (0, 0, 1), 18, 6), ell((0, 0, .143), (.076, .076, .012), "trunk", nu=16, nv=6), ring((.10, 0, .08), .042, .013, "post", (0, 1, 0), 14, 6)
    out.append(ao(A.part()))
    A = Asset("sack")
    prof = [(0, .22), (.05, .33), (.18, .40), (.34, .39), (.48, .30), (.58, .17), (.64, .12), (.70, .12), (.78, .19), (.86, .22), (.90, .18)]
    loft([(.02 * math.sin(z * 6), 0, z) for z, _ in prof], [r for _, r in prof], "sack", seg=26), ring((0, 0, .67), .135, .035, "belt", (0, 0, 1), 18, 8)
    out.append(ao(A.part()))
    A = Asset("trage")
    for s in (-1, 1):
        loft([(s * .5, -1.5, .5), (s * .5, 1.5, .5)], .035, "trunk", seg=10)
    box((0, 0, .5), (1.0, 2.0, .05), "sack", r=.4)
    out.append(ao(A.part()))
    A = Asset("stapler")   # für genau einen Dollar
    box((0, -.2, .55), (1.1, 1.5, .6), "bank2"), box((0, -.8, .9), (1.0, .5, .7), "bank2"), box((0, -.1, 1.0), (.7, .55, .14), "dark", r=.5), box((0, -.42, 1.25), (.7, .12, .5), "dark", r=.5)
    for s in (-1, 1):
        for y in (-.75, .45):
            ring((s * .55, y, .26), .17, .10, "tire", (1, 0, 0), 20, 10), ell((s * .55, y, .26), (.12, .14, .14), "cream")
        loft([(s * .42, .62, .1), (s * .42, .62, 2.3)], .05, "steel", seg=10), box((s * .28, 1.15, .14), (.14, 1.1, .05), "steel", r=.3), loft([(s * .48, -1.0, 1.1), (s * .48, -.9, 2.2), (s * .48, .4, 2.2), (s * .45, .55, 1.0)], .035, "steel", seg=8)
    box((0, -.3, 2.22), (1.1, 1.3, .08), "bank2", r=.5)
    out.append(ao(A.part()))
    return out


if __name__ == "__main__":
    b = biber()
    write(ROOT / "public/models/crew.bbm", [b] + geraete(), {"biber": skin})
    (ROOT / "src/render/bones.json").write_text(json.dumps({n: [p, round(x, 4), round(z, 4), round(-y, 4)] for n, (p, x, y, z) in BONES.items()}))
