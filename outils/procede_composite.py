"""simplexe-genimg, variante composite pour Simplexe I (version 1.1.0 : 1.0.0 plusieurs formes et arêtes fines ; 1.1.0 arêtes
larges sous un voile adouci, arêtes cachées). Le reste est le script du procédé, tel que le skill le donne.

simplexe-genimg : une forme géométrique quelconque, traitée selon le procédé simplexe.

Usage :
  python3 simplexe_genimg.py --forme triangle --sortie image.svg
  python3 simplexe_genimg.py --points "100,100 900,120 860,900 140,880" --sortie image.svg
Options : --fuite a,b,c (poids barycentriques), --profondeur 5, --graine 1858,
          --rotation -20, --eclats 900, --taille 1024, --legende "les flambettes"
          (sans --legende, la nuit est tirée au hasard selon la graine).
"""
import argparse
import math
import random

H = 0.8660


# ------------------------------------------------------------------ formes
def forme_nommee(nom, n=1024):
    c, r = n / 2, n * 0.34
    def regulier(k, depart=-90):
        return [(c + r * math.cos(math.radians(depart + 360 * i / k)),
                 c + 0.03 * n + r * math.sin(math.radians(depart + 360 * i / k))) for i in range(k)]
    if nom == "triangle":
        return [(n * .5, n * .186), (n * .793, n * .695), (n * .207, n * .695)]
    if nom == "carre":
        return regulier(4, -45)
    if nom == "pentagone":
        return regulier(5)
    if nom == "hexagone":
        return regulier(6)
    if nom == "cercle":   # polygonisé, un peu irrégulier : la main, pas le compas
        rng = random.Random(7)
        return [(x + rng.uniform(-4, 4), y + rng.uniform(-4, 4)) for x, y in regulier(19)]
    if nom == "etoile":
        pts = []
        for i in range(10):
            rr = r if i % 2 == 0 else r * 0.45
            a = math.radians(-90 + 36 * i)
            pts.append((c + rr * math.cos(a), c + 0.03 * n + rr * math.sin(a)))
        return pts
    raise SystemExit("forme inconnue : %s" % nom)


def triangulation(poly):
    """Découpe en oreilles : toute forme se ramène à des simplexes."""
    pts = list(poly)
    if aire(pts) < 0:
        pts.reverse()
    out = []
    while len(pts) > 3:
        for i in range(len(pts)):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
            if croix(a, b, c) <= 0:
                continue
            if any(dans(p, a, b, c) for p in pts if p not in (a, b, c)):
                continue
            out.append((a, b, c))
            del pts[i]
            break
        else:
            break
    out.append(tuple(pts[:3]))
    return out


def aire(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) / 2


def croix(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def dans(p, a, b, c):
    return croix(a, b, p) >= 0 and croix(b, c, p) >= 0 and croix(c, a, p) >= 0


# ------------------------------------------------------------------ la fractale
class Procede:
    def __init__(self, poids=(0.23, 0.515, 0.255), profondeur=5, graine=1858):
        s = sum(poids)
        self.al, self.be, self.ga = (p / s for p in poids)
        self.prof = profondeur
        self.rng = random.Random(graine)
        self.ampl = {1: 16, 2: 24, 3: 34, 4: 40}

    def pied(self, p, q, wp, wq):
        return ((wp * p[0] + wq * q[0]) / (wp + wq), (wp * p[1] + wq * q[1]) / (wp + wq))

    def fuite(self, t):
        a, b, c = t
        return (self.al * a[0] + self.be * b[0] + self.ga * c[0], self.al * a[1] + self.be * b[1] + self.ga * c[1])

    def enfants(self, t):
        """Le point de fuite décide : les côtés sont coupés aux pieds des céviennes qui
        passent par lui ; le triangle de ces pieds est vidé, les trois autres recommencent."""
        a, b, c = t
        ab, bc, ca = (self.pied(a, b, self.al, self.be), self.pied(b, c, self.be, self.ga),
                      self.pied(c, a, self.ga, self.al))
        return [(a, ab, ca), (ab, b, bc), (ca, bc, c)]

    def arbre(self, base):
        """Niveaux de la fractale ; chaque triangle tourne au hasard autour de son centre
        et entraîne ses descendants."""
        niv = {0: [(base, [])]}
        for k in range(1, self.prof + 1):
            niv[k] = []
            for t, ch in niv[k - 1]:
                for e in self.enfants(t):
                    ang = self.rng.uniform(-self.ampl.get(k, 0), self.ampl.get(k, 0)) if k in self.ampl else 0
                    niv[k].append((e, ch + [(centre(e), ang)]))
        return niv


def centre(t):
    return (sum(p[0] for p in t) / 3, sum(p[1] for p in t) / 3)


def tourne(p, c, deg):
    r = math.radians(deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(r) - y * math.sin(r), c[1] + x * math.sin(r) + y * math.cos(r))


def applique(p, ch):
    for c, a in reversed(ch):
        p = tourne(p, c, a)
    return p


def tri(t, ch):
    return [applique(p, ch) for p in t]


def pts(t):
    return " ".join("%.1f,%.1f" % p for p in t)


def le_long(p, q, i, n):
    return (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)


# ------------------------------------------------------------------ la chromation
# Chaque nuit vient d'une figure des Légendes rustiques (George Sand, 1858).
# teinte en degrés (0 rouge, 60 jaune, 120 vert, 200 bleu-vert, 260 violet), saturation et
# luminosité de 0 à 1 (modèle TSL).
NUITS = {
    "les laveuses de nuit":   dict(sol=(190, .22, .075), lune=(185, .10, .66), image=(175, .06, .76), brume=(180, .10, .80), flamme=(56, .62, .83)),
    "le meneu' de loups":     dict(sol=(150, .20, .065), lune=(120, .08, .60), image=(95, .07, .75), brume=(110, .10, .78), flamme=(40, .72, .76)),
    "la Grand'Bête":          dict(sol=(28, .24, .060), lune=(35, .10, .58), image=(38, .08, .72), brume=(30, .09, .74), flamme=(24, .78, .70)),
    "les flambettes":         dict(sol=(172, .25, .060), lune=(160, .08, .62), image=(150, .05, .76), brume=(160, .08, .78), flamme=(48, .85, .80)),
    "le moine des étangs":    dict(sol=(255, .14, .070), lune=(250, .08, .64), image=(240, .05, .74), brume=(260, .08, .78), flamme=(68, .60, .78)),
    "les fades":              dict(sol=(200, .12, .090), lune=(195, .07, .72), image=(190, .04, .80), brume=(200, .06, .84), flamme=(52, .45, .86)),
    "les morts qui reviennent": dict(sol=(210, .06, .070), lune=(210, .04, .70), image=(200, .03, .78), brume=(210, .04, .82), flamme=(62, .40, .88)),
}


def tsl(h, s_, l):
    import colorsys
    r_, g, b = colorsys.hls_to_rgb((h % 360) / 360, l, s_)
    return "#%02X%02X%02X" % (round(r_ * 255), round(g * 255), round(b * 255))


def chromation(rng, legende=None):
    """Tire une nuit, la fait varier, puis la ramène dans la tension du Berry :
    - la nuit est lourde : le sol reste sous 10 % de luminosité, presque sans couleur ;
    - une seule chaleur : la flambette est la seule couleur saturée, entre 20° et 70° ;
    - tout le reste est froid ou neutre, et sa teinte est tirée vers celle du sol ;
    - l'image argentique reste claire (au moins 0,6 de luminosité d'écart avec le sol) et grise.
    """
    nom = legende or rng.choice(sorted(NUITS))
    n_ = {k: list(v) for k, v in NUITS[nom].items()}
    for k, v in n_.items():                                    # la variation
        v[0] += rng.uniform(-14, 14)
        v[1] *= rng.uniform(.8, 1.2)
        v[2] += rng.uniform(-.03, .03)
    sol, lune, image, brume, fl = (n_[k] for k in ("sol", "lune", "image", "brume", "flamme"))
    sol[2] = min(sol[2], .10); sol[1] = min(sol[1], .28)          # la nuit lourde
    fl[0] = max(20, min(70, fl[0])); fl[1] = max(fl[1], .4)        # une seule chaleur
    for v in (lune, image, brume):                                 # le reste, froid ou neutre
        v[1] = min(v[1], .12)
        v[0] = v[0] + (sol[0] - v[0]) * .35
    image[2] = max(image[2], sol[2] + .6)
    return nom, {
        "nuit": [tsl(sol[0], sol[1], sol[2] * 1.35), tsl(*sol), tsl(sol[0], sol[1], sol[2] * .7)],
        "lune": tsl(*lune), "image": tsl(*image), "encre": tsl(sol[0], .1, .05),
        "clair": tsl(image[0], .2, .94), "craie": tsl(brume[0], .1, .82), "bord": tsl(brume[0], .14, .86),
        "brume": [tsl(*brume), tsl(brume[0], brume[1], brume[2] - .05), tsl(brume[0], brume[1] * .7, brume[2] + .05)],
        "brume_trait": tsl(brume[0], brume[1], brume[2] + .04),
        "flamme": tsl(*fl), "brume_chaude": tsl(fl[0], fl[1] * .45, .81), "trait_chaud": tsl(fl[0], fl[1] * .5, .84),
    }


# ------------------------------------------------------------------ l'aura
def aura(rng, n, centre_):
    """D'où vient la lumière, si elle vient : absente, fixe en un point tiré au hasard,
    ou errante (étirée dans le sens de sa dérive). Jamais un coin imposé."""
    u = rng.random()
    if u < .25:
        return {"mode": "absente"}
    a = rng.uniform(0, 2 * math.pi)
    d = rng.uniform(.3, .62) * n
    sx, sy = centre_[0] + d * math.cos(a), centre_[1] + d * math.sin(a)
    sx, sy = min(max(sx, -.1 * n), 1.1 * n), min(max(sy, -.1 * n), 1.1 * n)
    return {"mode": "errante" if u > .62 else "fixe", "x": sx, "y": sy,
            "r": rng.uniform(.28, .5) * n, "force": rng.uniform(.18, .38),
            "derive": rng.uniform(0, 360), "etirement": rng.uniform(2.2, 4.0)}


def defs_aura(A, C, n, centre_):
    if A["mode"] == "absente":   # pas de lune : la lumière de l'image est égale et faible
        return ('<radialGradient id="nLune"><stop offset="0" stop-color="#000000" stop-opacity="0"/></radialGradient>'
                '<linearGradient id="mJour"><stop offset="0" stop-color="#3A3A3A"/><stop offset="1" stop-color="#3A3A3A"/></linearGradient>')
    t = ""
    if A["mode"] == "errante":   # étirée le long de sa dérive, comme une lueur qui passe
        t = ' gradientTransform="translate(%.0f %.0f) rotate(%.0f) scale(%.2f 1) translate(%.0f %.0f)"' % (
            A["x"], A["y"], A["derive"], A["etirement"], -A["x"], -A["y"])
    lune = ('<radialGradient id="nLune" gradientUnits="userSpaceOnUse" cx="%.0f" cy="%.0f" r="%.0f"%s>'
            '<stop offset="0" stop-color="%s" stop-opacity="%.2f"/><stop offset="0.45" stop-color="%s" stop-opacity="%.2f"/>'
            '<stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>') % (
        A["x"], A["y"], A["r"], t, C["lune"], A["force"], C["lune"], A["force"] * .3, C["lune"])
    ox, oy = centre_[0] + (centre_[0] - A["x"]) * .8, centre_[1] + (centre_[1] - A["y"]) * .8
    jour = ('<linearGradient id="mJour" gradientUnits="userSpaceOnUse" x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f">'
            '<stop offset="0" stop-color="#FFFFFF"/><stop offset="0.55" stop-color="#3A3A3A"/><stop offset="1" stop-color="#000000"/></linearGradient>') % (
        A["x"], A["y"], ox, oy)
    return lune + jour


# ------------------------------------------------------------------ le rendu
DEFS_FIXES = """
<filter id="sMain" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves="3" seed="13" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="16" xChannelSelector="R" yChannelSelector="G" result="d"/><feTurbulence type="fractalNoise" baseFrequency="0.4" numOctaves="2" seed="2" result="f"/><feDisplacementMap in="d" in2="f" scale="3" xChannelSelector="R" yChannelSelector="G"/></filter>
<filter id="sBord" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.022" numOctaves="3" seed="31" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="22" xChannelSelector="R" yChannelSelector="G" result="d"/><feGaussianBlur in="d" stdDeviation="0.8"/></filter>
<filter id="sBave" x="-80%" y="-80%" width="260%" height="260%"><feTurbulence type="fractalNoise" baseFrequency="0.12" numOctaves="2" seed="6" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="10" xChannelSelector="R" yChannelSelector="G" result="d"/><feGaussianBlur in="d" stdDeviation="1.4"/></filter>
<filter id="nFlamme" x="-300%" y="-300%" width="700%" height="700%"><feGaussianBlur in="SourceGraphic" stdDeviation="5" result="h"/><feMerge><feMergeNode in="h"/><feMergeNode in="h"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="nRonge" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.006 0.009" numOctaves="4" seed="44"/><feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  3.4 0 0 0 -1.15"/></filter>
<filter id="bTorsion" x="-15%" y="-15%" width="130%" height="130%"><feTurbulence type="fractalNoise" baseFrequency="0.0032 0.0055" numOctaves="2" seed="58" result="n1"/><feDisplacementMap in="SourceGraphic" in2="n1" scale="95" xChannelSelector="R" yChannelSelector="G" result="d1"/><feTurbulence type="fractalNoise" baseFrequency="0.011 0.006" numOctaves="2" seed="1858" result="n2"/><feDisplacementMap in="d1" in2="n2" scale="48" xChannelSelector="G" yChannelSelector="B" result="d2"/><feTurbulence type="turbulence" baseFrequency="0.024" numOctaves="2" seed="7" result="n3"/><feDisplacementMap in="d2" in2="n3" scale="16" xChannelSelector="B" yChannelSelector="R" result="d3"/><feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="1" seed="3" result="f"/><feDisplacementMap in="d3" in2="f" scale="4" xChannelSelector="G" yChannelSelector="R"/></filter>
<linearGradient id="nNuit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%(nuit0)s"/><stop offset="0.55" stop-color="%(nuit1)s"/><stop offset="1" stop-color="%(nuit2)s"/></linearGradient>
<radialGradient id="mLocal"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0.95"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>
<filter id="nRongeDoux" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency="0.006 0.009" numOctaves="4" seed="44"/><feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  2.2 0 0 0 -0.25"/></filter>
<mask id="kRongeDoux" maskUnits="userSpaceOnUse" x="0" y="0" width="%(n)d" height="%(n)d"><rect x="0" y="0" width="%(n)d" height="%(n)d" filter="url(#nRongeDoux)"/></mask>
<mask id="kRonge" maskUnits="userSpaceOnUse" x="0" y="0" width="%(n)d" height="%(n)d"><rect x="0" y="0" width="%(n)d" height="%(n)d" filter="url(#nRonge)"/></mask>
"""


def recursion():
    out = ['<polygon id="f0" points="0.5,0 1,%.4f 0,%.4f" vector-effect="non-scaling-stroke"/>' % (H, H)]
    for k in range(1, 7):
        out.append('<g id="f%d"><use href="#f%d" transform="translate(0.25 0) scale(0.5)"/>'
                   '<use href="#f%d" transform="translate(0 %.4f) scale(0.5)"/>'
                   '<use href="#f%d" transform="translate(0.5 %.4f) scale(0.5)"/></g>' % (k, k - 1, k - 1, H / 2, k - 1, H / 2))
    return "\n".join(out)


def motif(id_, s, niv, rot, col):
    h = s * H
    return ('<pattern id="%s" width="%g" height="%g" patternUnits="userSpaceOnUse" patternTransform="rotate(%g)">'
            '<g fill="%s"><use href="#f%d" transform="scale(%g)"/><use href="#f%d" transform="translate(%g %g) scale(%g)"/>'
            '<use href="#f%d" transform="translate(%g %g) scale(%g)"/></g></pattern>') % (
        id_, s, 2 * h, rot, col, niv, s, niv, s / 2, h, s, niv, -s / 2, h, s)


def flambette(x, y, r, o, rng, col):
    t = max(5.0, r * 7.5)
    return ('<use href="#f%d" transform="translate(%.1f %.1f) rotate(%.0f) translate(%.1f %.1f) scale(%.1f)" '
            'fill="%s" opacity="%.2f"/>') % (3 if t < 14 else 4, x, y, rng.uniform(-180, 180), -t / 2, -t * 0.577, t, col, o)


def construire(polys, poids, profondeur, graine, rotation, n_eclats, n=1024, legende=None, pivot=None, aretes=(), aretes_cachees=()):
    """Variante composite (Simplexe I, origine) : plusieurs formes à la fois, la première donnant le pivot.
    aretes : polygones dont les côtés sont tracés à la craie comme les contours du premier niveau (les arêtes d'un
    solide, qui ne se disloquent pas : elles tiennent le décor). Elles sont tracées à part, plus larges, avec un halo,
    sous un voile plus doux que celui de l'image (il les ronge encore, mais moins) ; aretes_cachees : les arêtes de l'arrière
    du solide, en pointillés fins, comme on dessine un solide transparent."""
    poly = polys[0]
    bases = [t for p in polys for t in triangulation(p)]
    # une forme à beaucoup de côtés descend moins profond : au plus ~1 500 fragments
    profondeur = min(profondeur, max(2, int(math.log(1500 / len(bases), 3))))
    P = Procede(poids, profondeur, graine)
    rng = P.rng
    nom_nuit, C = chromation(random.Random(graine * 31), legende)
    A = aura(random.Random(graine * 17), n, (n / 2, n / 2))
    principal = max(bases, key=lambda t: abs(croix(*t)))
    D = P.fuite(principal)                         # le point de fuite principal
    cx, cy = pivot if pivot else (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
    arbres = [P.arbre(b) for b in bases]
    # 1. ce qui reste de la fractale : la découpe de l'image
    clip = "\n".join('<polygon points="%s"/>' % pts(tri(t, ch)) for a in arbres for t, ch in a[profondeur])
    # 2. ombres locales autour de chaque point de fuite
    ombres = "".join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#mLocal)"/>' % (
        *applique(P.fuite(t), ch), math.sqrt(abs(croix(*t)) / 2) * 0.55) for a in arbres for k in (1, 2, 3) if k in a for t, ch in a[k])
    # 3. perspectives : l'éventail de chaque base, puis ceux du premier niveau
    fans = []
    for a in arbres:
        for k, (m, w, o) in enumerate([(6, 1.5, .32), (4, 1.0, .2)]):
            for t, ch in a[k]:
                F = applique(P.fuite(t), ch)
                tt = tri(t, ch)
                bouts = [le_long(tt[j], tt[(j + 1) % 3], i, m) for j in range(3) for i in range(m)]
                fans.append('<path d="%s" stroke-width="%s" stroke-opacity="%s"/>' % (
                    " ".join("M%.1f %.1f L%.1f %.1f" % (F[0], F[1], x, y) for x, y in bouts), w, o))
    # 4. contours des divisions, interrompus
    contours = []
    for k, (w, o, tirets) in zip((1, 2), [(2.2, .9, "90 26 210 14 60 80 140 40"), (1.3, .45, "30 22 70 60 12 34")]):
        d = " ".join("M%.1f %.1f L%.1f %.1f L%.1f %.1f Z" % tuple(c for p in tri(t, ch) for c in p) for a in arbres for t, ch in a[k])
        contours.append('<path stroke-dasharray="%s" d="%s" stroke-width="%s" stroke-opacity="%s"/>' % (tirets, d, w, o))
    trace = lambda qs: " ".join("M%.1f %.1f " % q[0] + " ".join("L%.1f %.1f" % p for p in q[1:]) + " Z" for q in qs)
    solide = ""
    if aretes or aretes_cachees:
        solide = ('<g mask="url(#kRongeDoux)"><g fill="none" stroke="%s" stroke-linejoin="round" stroke-linecap="round" filter="url(#sMain)">'
                  '<path d="%s" stroke-width="1.3" stroke-dasharray="14 12" stroke-opacity="0.5"/>'
                  '<path d="%s" stroke-width="9" stroke-opacity="0.14" filter="url(#sBave)"/>'
                  '<path d="%s" stroke-width="3.6" stroke-dasharray="260 16 420 10 180 22" stroke-opacity="0.95"/></g></g>') % (
            C["craie"], trace(aretes_cachees), trace(aretes), trace(aretes))
    # 5. le bord de la forme : de la craie qui s'efface
    bord = " ".join("M%.1f %.1f L%.1f %.1f" % (*q[i], *q[(i + 1) % len(q)]) for q in polys for i in range(len(q)))
    # 6. flambettes : quelques points de fuite locaux et quelques points du bord, dispersés sans pesanteur
    lieux = []
    for a in arbres:
        for k in (1, 2, 3):
            if k not in a:
                continue
            for t, ch in rng.sample(a[k], min(len(a[k]), {1: 1, 2: 2, 3: 2}[k])):
                lieux.append((applique(P.fuite(t), ch), {1: 2.8, 2: 1.8, 3: 1.2}[k], rng.uniform(.4, .85)))
    for q in polys:
        for i in range(len(q)):
            lieux.append((le_long(q[i], q[(i + 1) % len(q)], rng.uniform(.1, .9), 1), rng.uniform(1, 2.4), rng.uniform(.35, .75)))
    lieux = rng.sample(lieux, min(28, len(lieux)))     # composite : les flambettes se répartissent sur toutes les formes
    flam, traines = [], []
    for (x, y), r, o in lieux:
        a = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(25, 95)
        nx, ny = x + dist * math.cos(a), y + dist * math.sin(a)
        L, a2 = rng.uniform(26, 70), a + math.pi + rng.uniform(-.6, .6)
        bx, by = nx + L * math.cos(a2), ny + L * math.sin(a2)
        traines.append('<path d="M%.1f %.1f Q %.1f %.1f %.1f %.1f" stroke-width="%.1f" stroke-opacity="%.2f"/>' % (
            nx, ny, (nx + bx) / 2 + rng.uniform(-18, 18), (ny + by) / 2 + rng.uniform(-18, 18), bx, by, max(.5, r * .45), min(.45, o * .5)))
        flam.append(flambette(nx, ny, r, o, rng, C["flamme"]))
    for _ in range(5):
        x, y = rng.uniform(.15 * n, .86 * n), rng.uniform(.14 * n, .88 * n)
        flam.append(flambette(x, y, rng.uniform(.7, 1.6), rng.uniform(.25, .55), rng, C["flamme"]))
    flam.append(flambette(D[0], D[1], 5.5, 1, rng, C["flamme"]))    # la seule lueur fixe
    # 7. la brume : éclats de Sierpiński cisaillés, plus denses autour des flambettes
    def page(p):
        return tourne(p, (cx, cy), rotation)
    def eclat(x, y, taille, aplat, chaud, poids_):
        niv = rng.choice([2, 3, 3, 4, 4, 5, 5])
        t = 'translate(%.0f %.0f) rotate(%.0f) skewX(%.0f) scale(%.1f %.1f)' % (
            x, y, rng.uniform(-180, 180), rng.uniform(-42, 42), taille * rng.uniform(.9, 2.0), taille * rng.uniform(.22, .85))
        if aplat:
            col = C["brume_chaude"] if chaud else rng.choice(C["brume"])
            return '<use href="#f%d" transform="%s" fill="%s" opacity="%.3f"/>' % (niv, t, col, rng.uniform(.05, .14) * poids_)
        col = C["trait_chaud"] if chaud else C["brume_trait"]
        return '<use href="#f%d" transform="%s" fill="none" stroke="%s" stroke-width="%.1f" opacity="%.2f"/>' % (
            niv, t, col, rng.uniform(.4, 1.0), min(.55, rng.uniform(.14, .34) * poids_))
    def bande():
        u = rng.random()
        if u < .45: return rng.uniform(.66 * n, 1.02 * n)
        if u < .75: return rng.uniform(.47 * n, .68 * n)
        if u < .92: return rng.uniform(.25 * n, .49 * n)
        return rng.uniform(-.02 * n, .27 * n)
    fond = [eclat(rng.uniform(-.1 * n, n), bande(), rng.choice([24, 36, 50, 70, 100, 140, 200, 280]), i % 5 < 3, False, 1)
            for i in range(int(n_eclats * .7))]
    centres = [page(l[0]) for l in lieux] + [page(D)]
    for i in range(int(n_eclats * .3)):
        x, y = centres[i % len(centres)]
        d, a = abs(rng.gauss(0, 40)), rng.uniform(0, 2 * math.pi)
        fond.append(eclat(x + d * math.cos(a), y + d * math.sin(a), rng.choice([10, 16, 24, 34, 50]), i % 3 != 0, True, 1.6))
    devant = [eclat(rng.uniform(.12 * n, .88 * n), rng.uniform(.3 * n, .94 * n), rng.choice([30, 45, 70, 100, 150]),
                    rng.random() < .6, False, .6) for _ in range(44)]

    defs = "\n".join([recursion(),
                      motif("gGros", 72, 6, 0, C["encre"]), motif("gMoyen", 26, 5, 9, C["encre"]),
                      motif("gFin", 9, 4, -13, C["encre"]), motif("gClair", 15, 4, 21, C["clair"]),
                      DEFS_FIXES.replace("%(n)d", str(n)).replace("%(nuit0)s", C["nuit"][0]).replace("%(nuit1)s", C["nuit"][1]).replace("%(nuit2)s", C["nuit"][2]),
                      defs_aura(A, C, n, (cx, cy)),
                      '<radialGradient id="mNoir" gradientUnits="userSpaceOnUse" cx="%.0f" cy="%.0f" r="330"><stop offset="0" stop-color="#FFFFFF"/><stop offset="0.35" stop-color="#9A9A9A"/><stop offset="0.8" stop-color="#202020"/><stop offset="1" stop-color="#000000"/></radialGradient>' % D,
                      '<radialGradient id="mMoyen" gradientUnits="userSpaceOnUse" cx="%.0f" cy="%.0f" r="400"><stop offset="0" stop-color="#FFFFFF"/><stop offset="0.6" stop-color="#B0B0B0"/><stop offset="1" stop-color="#404040"/></radialGradient>' % D,
                      '<linearGradient id="mOmbre" gradientUnits="userSpaceOnUse" x1="%d" y1="%d" x2="%d" y2="%d"><stop offset="0" stop-color="#000000"/><stop offset="0.6" stop-color="#202020"/><stop offset="1" stop-color="#C8C8C8"/></linearGradient>' % (.24 * n, .22 * n, .76 * n, .7 * n),
                      '<mask id="kNoir" maskUnits="userSpaceOnUse" x="0" y="0" width="%d" height="%d"><rect width="%d" height="%d" fill="url(#mNoir)"/>%s</mask>' % (n, n, n, n, ombres),
                      ''.join('<mask id="k%s" maskUnits="userSpaceOnUse" x="0" y="0" width="%d" height="%d"><rect width="%d" height="%d" fill="url(#m%s)"/></mask>' % (k, n, n, n, n, k) for k in ("Moyen", "Jour", "Ombre")),
                      '<clipPath id="sForme">\n%s\n</clipPath>' % clip])
    plein = 'x="0" y="0" width="%d" height="%d"' % (n, n)
    return """<svg xmlns="http://www.w3.org/2000/svg" width="%(n)d" height="%(n)d" viewBox="0 0 %(n)d %(n)d" role="img" aria-label="Image du procédé simplexe — %(nuit)s, aura %(aura)s">
<defs>
%(defs)s
</defs>
<rect %(plein)s fill="url(#nNuit)"/>
<rect %(plein)s fill="url(#nLune)"/>
<g filter="url(#bTorsion)">
%(fond)s
</g>
<g transform="rotate(%(rot)g %(cx).1f %(cy).1f)">
<g mask="url(#kRonge)"><g filter="url(#sBord)"><g clip-path="url(#sForme)">
<rect %(plein)s fill="%(image)s"/>
<rect %(plein)s fill="url(#gFin)" opacity="0.5"/>
<rect %(plein)s fill="url(#gMoyen)" mask="url(#kMoyen)" opacity="0.8"/>
<rect %(plein)s fill="url(#gGros)" mask="url(#kNoir)" opacity="0.95"/>
<rect %(plein)s fill="url(#gMoyen)" mask="url(#kOmbre)" opacity="0.6"/>
<rect %(plein)s fill="url(#gClair)" mask="url(#kJour)" opacity="0.85"/>
<g stroke="%(encre)s" stroke-linecap="round" filter="url(#sMain)">
%(fans)s
</g>
</g></g></g>
<g mask="url(#kRonge)"><g fill="none" stroke="%(craie)s" stroke-linejoin="round" filter="url(#sMain)" opacity="0.8">
%(contours)s
</g></g>
%(solide)s
<g mask="url(#kRonge)"><g fill="none" stroke="%(couleur_bord)s" stroke-linecap="round" filter="url(#sMain)" opacity="0.5">
<path d="%(bord)s" stroke-width="2.6" stroke-dasharray="150 46 60 120 22 70 90 160"/>
</g></g>
<g fill="none" stroke="%(flamme)s" stroke-linecap="round" filter="url(#sBave)">
%(traines)s
</g>
<g filter="url(#nFlamme)">
%(flam)s
</g>
</g>
<g filter="url(#bTorsion)" pointer-events="none">
%(devant)s
</g>
</svg>
""" % dict(n=n, defs=defs, plein=plein, fond="\n".join(fond), rot=rotation, cx=cx, cy=cy, fans="\n".join(fans),
           contours="\n".join(contours), solide=solide, bord=bord, traines="\n".join(traines), flam="\n".join(flam), devant="\n".join(devant),
           couleur_bord=C["bord"], image=C["image"], encre=C["encre"], craie=C["craie"], flamme=C["flamme"], nuit=nom_nuit, aura=A["mode"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--forme", default="triangle")
    ap.add_argument("--points", help='"x,y x,y …" dans un carré de --taille de côté')
    ap.add_argument("--fuite", default="0.23,0.515,0.255")
    ap.add_argument("--profondeur", type=int, default=5)
    ap.add_argument("--graine", type=int, default=1858)
    ap.add_argument("--rotation", type=float, default=-20)
    ap.add_argument("--eclats", type=int, default=900)
    ap.add_argument("--taille", type=int, default=1024)
    ap.add_argument("--legende", help="une nuit de NUITS ; sinon tirée au hasard")
    ap.add_argument("--sortie", default="simplexe.svg")
    a = ap.parse_args()
    poly = [tuple(map(float, p.split(","))) for p in a.points.split()] if a.points else forme_nommee(a.forme, a.taille)
    svg = construire(poly, tuple(map(float, a.fuite.split(","))), a.profondeur, a.graine, a.rotation, a.eclats, a.taille, a.legende)
    open(a.sortie, "w", encoding="utf-8").write(svg)
    print("écrit :", a.sortie, "(%d Ko)" % (len(svg) // 1024))
