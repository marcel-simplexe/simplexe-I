"""La courbe de Peano, ramenée à une forme fermée pour le procédé simplexe.

La courbe (un chemin, pas une surface) est tracée par L-système, puis épaissie en ruban :
le contour du ruban est le polygone que le procédé découpe en simplexes.
Le tracé est un peu irrégulier : la main, pas la règle.
Usage : python3 peano_points.py [ordre] [taille]  -> imprime "x,y x,y …"
"""
import random
import sys

from shapely.geometry import LineString
from shapely.geometry.polygon import orient


def peano(ordre):
    s = "X"
    regles = {"X": "XFYFX+F+YFXFY-F-XFYFX", "Y": "YFXFY-F-XFYFX+F+YFXFY"}
    for _ in range(ordre):
        s = "".join(regles.get(c, c) for c in s)
    x, y, dx, dy = 0, 0, 0, 1
    chemin = [(0, 0)]
    for c in s:
        if c == "F":
            x, y = x + dx, y + dy
            chemin.append((x, y))
        elif c == "+":
            dx, dy = -dy, dx
        elif c == "-":
            dx, dy = dy, -dx
    return chemin


def ruban(ordre=2, n=1024, demi_largeur=0.3, graine=7):
    ch = peano(ordre)
    mx, my = min(p[0] for p in ch), min(p[1] for p in ch)
    ch = [(x - mx, y - my) for x, y in ch]
    cote = 3 ** ordre
    assert max(max(p) for p in ch) == cote - 1
    pas = n * 0.62 / (cote - 1)
    ox = oy = (n - pas * (cote - 1)) / 2
    ch = [(ox + x * pas, oy + y * pas) for x, y in ch]
    poly = LineString(ch).buffer(pas * demi_largeur, cap_style=2, join_style=2)
    poly = orient(poly.simplify(0.5), 1.0)
    rng = random.Random(graine)
    return [(x + rng.uniform(-3, 3), y + rng.uniform(-3, 3)) for x, y in list(poly.exterior.coords)[:-1]]


if __name__ == "__main__":
    ordre = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 1024
    print(" ".join("%.1f,%.1f" % p for p in ruban(ordre, n)))
