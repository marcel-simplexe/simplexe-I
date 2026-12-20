"""schemas.py : les schémas de la pièce II (SVG sobres, convertis en PDF pour XeLaTeX).

Usage : python3 schemas.py DOSSIER   (écrit DOSSIER/*.svg ; rsvg-convert -f pdf en fait les PDF)
Convention : fond gris clair = appel de données externes ; tirets = calcul sans donnée externe ; trait plein = calcul.
"""
import sys
from pathlib import Path
from PIL import ImageFont

POLICE = Path(__file__).resolve().parents[2] / "fonts" / "EBGaramond-Regular.ttf"
POLICE_I = Path(__file__).resolve().parents[2] / "fonts" / "EBGaramond-Italic.ttf"
ENCRE, TRAIT, PALE, EXT = "#222", "#555", "#888", "#E9EBEF"
W = 560


def largeur(t, taille, ital=False):
    return ImageFont.truetype(str(POLICE_I if ital else POLICE), 100).getlength(t) * taille / 100


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class S:
    def __init__(self, h):
        self.h, self.o = h, []

    def texte(self, x, y, t, taille=9.5, ancre="start", ital=False, couleur=ENCRE, maxl=None):
        if maxl is not None:
            assert largeur(t, taille, ital) <= maxl + 0.5, f"trop long ({largeur(t, taille, ital):.0f} > {maxl}) : {t}"
        st = ' font-style="italic"' if ital else ""
        self.o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{taille}" text-anchor="{ancre}" fill="{couleur}"{st}>{esc(t)}</text>')

    def boite(self, x, y, w, h, titre, lignes=(), sorte="calcul", centre=True):
        fill = EXT if sorte == "externe" else "none"
        dash = ' stroke-dasharray="3 2"' if sorte == "interne" else ""
        self.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{fill}" stroke="{TRAIT}" stroke-width="0.7"{dash}/>')
        cx = x + w / 2 if centre else x + 7
        an = "middle" if centre else "start"
        n = 1 + len(lignes)
        y0 = y + h / 2 - (n - 1) * 6.2 + 3.6
        self.texte(cx, y0, titre, 10.5, an, maxl=w - 10)
        for i, l in enumerate(lignes):
            self.texte(cx, y0 + 12.4 * (i + 1) - 0.6, l, 8.8, an, ital=True, couleur="#444", maxl=w - 10)

    def fleche(self, pts, pointe=True, pale=False):
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        m = ' marker-end="url(#p)"' if pointe else ""
        self.o.append(f'<path d="{d}" fill="none" stroke="{PALE if pale else TRAIT}" stroke-width="0.7"{m}/>')

    def ligne(self, x1, y1, x2, y2, c=PALE, w=0.5, dash=""):
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}"{da}/>')

    def legende(self, y, sortes=("externe", "calcul", "interne")):
        x = 10
        noms = {"externe": "appel de données externes", "calcul": "calcul", "interne": "sans donnée externe"}
        for sorte, t in ((k, noms[k]) for k in sortes):
            fill = EXT if sorte == "externe" else "none"
            dash = ' stroke-dasharray="3 2"' if sorte == "interne" else ""
            self.o.append(f'<rect x="{x}" y="{y - 7}" width="14" height="9" rx="1.5" fill="{fill}" stroke="{TRAIT}" stroke-width="0.7"{dash}/>')
            self.texte(x + 19, y, t, 8.8, ital=True, couleur="#444")
            x += 19 + largeur(t, 8.8, True) + 22

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" viewBox="0 0 {W} {self.h}" '
                f'font-family="EB Garamond, Garamond, serif">\n'
                f'<defs><marker id="p" viewBox="0 0 8 8" refX="7.5" refY="4" markerWidth="6" markerHeight="6" orient="auto">'
                f'<path d="M0,0.8 L7.5,4 L0,7.2" fill="none" stroke="{TRAIT}" stroke-width="1"/></marker></defs>\n'
                + "\n".join(self.o) + "\n</svg>\n")


# ------------------------------------------------------------------ 1. le trajet des données
def trajet():
    s = S(262)
    s.boite(10, 14, 128, 62, "NOAA SWPC", ["vent solaire mesuré en L1", "(v, n, T, Bt, By, Bz) ; Kp"], "externe")
    s.boite(10, 96, 128, 62, "Wikipédia en français", ["modifications d'articles", "de l'heure achevée"], "externe")
    s.boite(166, 30, 132, 112, "Collecte horaire", ["GitHub Actions, collecter.py", "mesures datées de leur", "arrivée sur Terre ; monde.py :", "charge, Kp exigé, chute"])
    s.boite(326, 14, 102, 62, "donnees/", ["un fichier par heure UTC,", "état du monde compris"])
    s.boite(326, 96, 102, 62, "branche archive", ["lignes horaires, livre", "de charge, justificatifs"])
    s.boite(456, 14, 96, 62, "La page", ["chez chaque visiteur,", "rejoue l'instant − 48 h"])
    s.boite(456, 96, 96, 62, "Le journal", ["pièce III, une édition", "par jour de Paris"])
    s.fleche([(138, 45), (166, 66)]); s.fleche([(138, 127), (166, 106)])
    s.fleche([(298, 66), (326, 45)]);
    s.fleche([(377, 76), (377, 96)])
    s.fleche([(428, 45), (456, 45)]); s.fleche([(428, 127), (456, 127)])
    # l'axe du temps
    y = 200
    s.ligne(20, y, 545, y, TRAIT, 0.7)
    for x, h1, h2 in ((74, "t", "la mesure, la modification"), (232, "t + 1 h, ou plus", "selon GitHub ; rattrapage sur 72 h"), (504, "t + 48 h", "vu dans la page")):
        s.ligne(x, y - 4, x, y + 4, TRAIT, 0.7)
        s.texte(x, y - 9, h1, 9.5, "middle")
        s.texte(x, y + 16, h2, 8.8, "middle", ital=True, couleur="#444")
    s.legende(248, ("externe", "calcul"))
    return s.svg()


# ------------------------------------------------------------------ 2. le fonctionnement courant
LIGNES_NOAA = [
    ("vitesse v", ["torsion de la brume ; dérive des flambettes ;", "amplitude du mouvement des blocs"], ["tempo"]),
    ("densité n", ["opacité de la brume"], ["densité des phrases"]),
    ("température T", ["seuil du voile"], ["—"]),
    ("Bz", ["dislocation de la figure"], ["mode (avec Kp)"]),
    ("By", ["rotation de la figure"], ["—"]),
    ("Bt", ["gros grain ; craie"], ["filtre du bourdon"]),
    ("Kp", ["éclat des flambettes"], ["mode ; chien de la vielle", "quand Kp atteint 4"]),
]
LIGNES_WIKI = [
    ("article le plus modifié", ["la graine : nuit et couleurs, tirage du", "procédé, épreuve de l'heure"], ["tonique"], "de l'heure → graine"),
    ("article le plus modifié", ["le foyer, lueur froide à la place", "de l'article"], ["—"], "des dix dernières minutes"),
    ("chaque modification", ["une miniature d'épreuve à la place", "de l'article (mémoire de l'heure)"], ["une clochette"], "titre, taille, robot, création"),
]


def courant():
    xD, wD, xI, wI, xS, wS = 34, 128, 186, 222, 432, 120
    hl = 26
    rangs = [(d, i, so, None, "noaa") for d, i, so in LIGNES_NOAA] + [(d, i, so, sous, "wiki") for d, i, so, sous in LIGNES_WIKI]
    hauteurs = [hl if (len(i) == 1 and len(so) == 1 and not sous) else 34 for d, i, so, sous, g in rangs]
    y = 36
    s = S(0)
    s.texte(xD + wD / 2, 22, "Donnée", 10.5, "middle"); s.texte(xI + 2, 22, "Dans l'image", 10.5); s.texte(xS + 2, 22, "Dans le son", 10.5)
    ys = {}
    for k, ((d, img, son, sous, g), h) in enumerate(zip(rangs, hauteurs)):
        if k == len(LIGNES_NOAA):
            y += 10
        ys.setdefault(g, [y, y])
        s.boite(xD, y + 2, wD, h - 4, d, [sous] if sous else [], "externe")
        cy = y + h / 2
        s.fleche([(xD + wD, cy), (xI - 4, cy)])
        for col, x0, w, ls in ((1, xI, wI, img), (2, xS, wS, son)):
            y0 = cy - (len(ls) - 1) * 5.6 + 3.2
            for j, l in enumerate(ls):
                s.texte(x0 + 2, y0 + 11.2 * j, l, 9.3, maxl=w - 4, couleur=PALE if l == "—" else ENCRE)
        y += h
        ys[g][1] = y
        s.ligne(xD, y, W - 8, y, "#DDD", 0.5)
    s.ligne(xS - 10, 30, xS - 10, y, "#DDD", 0.5)
    for g, nom in (("noaa", "NOAA SWPC"), ("wiki", "Wikipédia")):
        a, b = ys[g]; m = (a + b) / 2
        s.o.append(f'<text x="14" y="{m:.1f}" font-size="9.5" text-anchor="middle" fill="{ENCRE}" font-style="italic" transform="rotate(-90 14 {m:.1f})">{nom}</text>')
        s.ligne(22, a + 3, 22, b - 3, PALE, 0.6)
    y += 14
    s.boite(xD, y, W - 8 - xD, 40, "Sans donnée externe", ["courbe de Peano, procédé simplexe, mille épreuves, image d'origine, corpus de Fadette ;",
                                                           "soleil de Nohant (calculé) ; inclinaison et orientation du terminal"], "interne")
    y += 40 + 22
    s.legende(y, ("externe", "interne"))
    s.h = y + 10
    return s.svg()


# ------------------------------------------------------------------ 3. l'effondrement
def effondrement():
    s = S(0)
    s.boite(10, 14, 150, 50, "Wikipédia en français", ["modifications de l'heure : n"], "externe")
    s.boite(10, 84, 150, 50, "Âge de l'ère", ["durée de référence L : 365 j,", "puis 1,5 × l'ère précédente"], "interne")
    s.boite(10, 170, 150, 50, "NOAA SWPC", ["Kp de l'heure (1 min ;", "trihoraire en secours)"], "externe")
    s.boite(186, 14, 138, 50, "Activité a", ["n / 1006, au plus 3"])
    s.boite(186, 84, 138, 50, "Charge", ["+ a / L chaque heure ;", "0 au début de l'ère"])
    s.boite(186, 150, 138, 50, "Kp exigé K", ["aucun sous la charge 1 ;", "de 8− à 5− entre 1 et 2"])
    s.boite(186, 222, 138, 58, "Kp ≥ K ?", ["et logiciel ≥ 365 jours,", "ère ≥ ère précédente"])
    s.fleche([(160, 39), (186, 39)]); s.fleche([(255, 64), (255, 84)]); s.fleche([(160, 109), (186, 109)])
    s.fleche([(255, 134), (255, 150)]); s.fleche([(255, 200), (255, 222)])
    s.fleche([(160, 195), (172, 195), (172, 251), (186, 251)])
    # la charge se lit dans l'image
    s.fleche([(324, 109), (352, 109)], pale=True)
    s.texte(358, 104, "lisible dans l'image : voile de nuit,", 8.8, ital=True, couleur="#444")
    s.texte(358, 115.5, "brumes et flambettes abaissées", 8.8, ital=True, couleur="#444")
    # la courbe du Kp exigé
    gx, gy, gw, gh = 380, 150, 150, 92          # cadre du graphe (charge 0 → 2,5 ; Kp 4 → 9)
    X = lambda c: gx + gw * c / 2.5
    Y = lambda k: gy + gh - gh * (k - 4) / 5
    s.ligne(gx, gy + gh, gx + gw, gy + gh, TRAIT, 0.6); s.ligne(gx, gy, gx, gy + gh, TRAIT, 0.6)
    for k, t in ((7.67, "8−"), (4.67, "5−")):
        s.ligne(gx, Y(k), gx + gw, Y(k), "#CCC", 0.5, "2 2"); s.texte(gx - 4, Y(k) + 3, t, 8.8, "end")
    for c in (1, 2):
        s.ligne(X(c), gy + gh, X(c), gy + gh + 3, TRAIT, 0.6); s.texte(X(c), gy + gh + 12, str(c), 8.8, "middle")
    s.texte(gx + gw / 2, gy + gh + 24, "charge", 8.8, "middle", ital=True, couleur="#444")
    s.texte(gx - 4, gy - 5, "Kp exigé", 8.8, "start", ital=True, couleur="#444")
    pts = [(1 + i / 40, 7.67 - 3 * (i / 40) ** 3) for i in range(41)] + [(2.5, 4.67)]
    s.o.append('<path d="M' + " L".join(f"{X(c):.1f},{Y(k):.1f}" for c, k in pts) + f'" fill="none" stroke="{ENCRE}" stroke-width="1"/>')
    s.o.append(f'<rect x="{gx + 0.5}" y="{gy}" width="{X(1) - gx - 0.5:.1f}" height="{gh - 0.5}" fill="#F2F2F2"/>')
    s.texte((gx + X(1)) / 2, gy + gh / 2 + 3, "aucun", 8.8, "middle", ital=True, couleur=PALE)
    # la chute et ce qu'elle laisse
    s.boite(352, 286, 104, 44, "Chute", ["240 s, vue 48 h après"])
    s.fleche([(324, 251), (338, 251), (338, 308), (352, 308)])
    ys = 362
    sorties = [("Strate", ["2 + 3x % du côté ; couleurs", "de la nuit du tirage", "(graine : Wikipédia)"]),
               ("Pesanteur résiduelle", ["1 − 0,85ⁿ après n chutes"]),
               ("Origine de l'ère suivante", ["l'image du monde au", "moment de la chute"]),
               ("Registre, justificatif", ["effondrements.json et", "pièces de la décision"])]
    xs = [10, 148, 286, 424]
    s.ligne(404, 330, 404, ys - 12, TRAIT, 0.7); s.ligne(xs[0] + 63, ys - 12, xs[3] + 63, ys - 12, TRAIT, 0.7)
    for x, (t, l) in zip(xs, sorties):
        s.fleche([(x + 63, ys - 12), (x + 63, ys)])
        s.boite(x, ys, 126, 60, t, l)
    s.texte(10, 300, "La charge, faite de l'activité de Wikipédia et de l'âge de l'ère,", 9.3, ital=True, couleur="#444")
    s.texte(10, 312, "fixe le seuil ; un orage géomagnétique (Kp de la NOAA) déclenche.", 9.3, ital=True, couleur="#444")
    y = ys + 60 + 24
    s.legende(y)
    s.h = y + 10
    return s.svg()


if __name__ == "__main__":
    d = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    for nom, f in (("schema-1-trajet", trajet), ("schema-2-courant", courant), ("schema-3-effondrement", effondrement)):
        (d / f"{nom}.svg").write_text(f(), encoding="utf-8")
        print(nom)
