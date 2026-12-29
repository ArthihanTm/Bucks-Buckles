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
    loft([(0, -.01, z) for z in (.285, .292, .352, .36)], [.40, .422, .418, .40], "belt", seg=34, flat=(1, 1.0), tag="hips", caps=False)
    for (w, h, d), y, m, e in (((.125, .10, .03), .425, "steel", .4), ((.092, .067, .03), .438, "dark", .4), ((.062, .042, .03), .452, "red", .5)):
        ell((0, y, .33), (w, d, h), m, e, tag="hips")
    # Paddelschwanz mit Rautenmuster
    vs, fs, nn = [], [], 18
    for side in (1, -1):
        for j in range(nn + 1):
            for i in range(nn + 1):
                a, b = i / nn * 2 - 1, j / nn * 2 - 1
                x, y = a * math.sqrt(1 - b * b / 2), b * math.sqrt(1 - a * a / 2)
                th = .055 * max(0, 1 - x * x - y * y) ** .4
                gro = 0 if side < 0 else -.012 * max(max(0, math.cos((x * 6 + y * 4.4) * 1.5)) ** 8, max(0, math.cos((x * 6 - y * 4.4) * 1.5)) ** 8)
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


def geraete():
    out = []
    # Kelle: flache Münze mit Kerbe, so gross wie der Oberkörper
    A = Asset("kelle")
    loft([(0, 0, -.16), (0, 0, .30)], [.026, .030], "trunk", seg=12), loft([(0, 0, .28), (0, 0, .44)], [.036, .030], "steel", seg=12)
    ell((0, 0, .70), (.27, .028, .29), "steel", .8, nu=30), ell((0, .012, .70), (.215, .028, .235), "steel", .8, nu=28), ell((0, 0, 1.005), (.07, .05, .055), "steel", nu=14)
    ell((0, 0, -.17), (.045, .045, .03), "red")
    out.append(ao(A.part()))
    A = Asset("schaufel")
    loft([(0, 0, -.35), (0, 0, .42)], [.026, .028], "trunk", seg=12), loft([(-.09, 0, -.36), (.09, 0, -.36)], .028, "red", seg=10)
    o = ell((0, 0, .68), (.21, .05, .30), "steel", .75, nu=30)
    for v in o.data.vertices:
        v.co.y += .9 * v.co.x ** 2 - .10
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
    # Münze mit Zahnprägung, grob und fein
    for name, seg in (("muenze", 14), ("muenze_fein", 30)):
        A = Asset(name)
        prof = [(0, .030), (.112, .030), (.118, .025), (.126, .025), (.132, .032), (.154, .032), (.168, .021), (.171, 0), (.168, -.021), (.154, -.032), (.132, -.032), (.126, -.025), (.118, -.025), (.112, -.030), (0, -.030)] if seg > 20 else [(0, .030), (.136, .031), (.154, .030), (.170, .016), (.170, -.016), (.154, -.030), (.136, -.031), (0, -.030)]
        vs, fs = [], []
        for r_, z in prof:
            vs += [(r_ * math.cos(6.2832 * i / seg), r_ * math.sin(6.2832 * i / seg), z) for i in range(seg)]
        for k in range(len(prof) - 1):
            fs += [(k * seg + i, (k + 1) * seg + i, (k + 1) * seg + (i + 1) % seg, k * seg + (i + 1) % seg) for i in range(seg)]
        raw(vs, fs, "gold")
        for q in (-1, 1):
            for sg in (-1, 1):
                if seg > 20:
                    box((q * .032, -.004, sg * .033), (.05, .118, .014), "gold", r=.5, seg=2)
                else:   # Zähne als schlichte Platten, davon liegen Tausende herum
                    x0, x1, y0, y1, z0, z1 = q * .032 - .024, q * .032 + .024, -.062, .056, sg * .026, sg * .037
                    f = [(4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
                    raw([(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], f if sg > 0 else [g[::-1] for g in f], "gold")
        A.part()
        out.append(ao(A, .2, ground=False))
    # Dritte Stufe für den Strom: Tausende auf einmal, 68 Dreiecke
    A = Asset("muenze_mini")
    vs, fs, seg = [], [], 10
    for r_, z in [(.13, .030), (.142, .043), (.168, 0), (.142, -.043), (.13, -.030)]:
        vs += [(r_ * math.cos(6.2832 * i / seg), r_ * math.sin(6.2832 * i / seg), z) for i in range(seg)]
    for k in range(4):
        fs += [(k * seg + i, (k + 1) * seg + i, (k + 1) * seg + (i + 1) % seg, k * seg + (i + 1) % seg) for i in range(seg)]
    fs += [tuple(range(seg)), tuple(range(5 * seg - 1, 4 * seg - 1, -1))]
    raw(vs, fs, "gold")
    A.part()
    out.append(ao(A, .2, ground=False))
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
    A = Asset("haufen")
    o = ell((0, 0, 0), (.55, .55, .24), "goldfill", nu=22)
    for v in o.data.vertices:
        v.co.z = max(0, v.co.z * (1.1 + .25 * noise.noise(v.co * 6)))
    for i in range(46):
        a, d = i * 2.4, .56 * math.sqrt((i + .5) / 46)
        z = .245 * math.sqrt(max(0, 1 - (d / .58) ** 2)) + .02
        ell((d * math.cos(a), d * math.sin(a), z), (.125, .125, .032), "gold", e2=.5, rot=(rnd.gauss(0, .35), rnd.gauss(0, .35), 0), nu=14, nv=6)
    out.append(ao(A.part()))
    return out


if __name__ == "__main__":
    b = biber()
    write(ROOT / "public/models/crew.bbm", [b] + geraete(), {"biber": skin})
    (ROOT / "src/render/bones.json").write_text(json.dumps({n: [p, round(x, 4), round(z, 4), round(-y, 4)] for n, (p, x, y, z) in BONES.items()}))
