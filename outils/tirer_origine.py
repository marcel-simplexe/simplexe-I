"""Simplexe I : l'origine. Cent tirages du procédé simplexe, chacun sur la courbe de Peano et un solide de Platon.

Chaque tirage k (1 à 100) a pour graine 1857 + k (la première est 1858, l'année des Légendes rustiques) et pour
solide le k-ième de la suite tétraèdre, cube, octaèdre, dodécaèdre, icosaèdre (vingt tirages chacun). Le solide est
tourné au hasard selon la graine, projeté avec une légère perspective, et ses faces visibles sont triangulées ; le
ruban de Peano est celui de la page. Les deux formes passent ensemble dans le procédé (variante composite) ; les arêtes
visibles du solide sont tracées à la craie, larges et auréolées, sous un voile plus doux, et ses arêtes cachées en
pointillés fins.

Usage :
  python3 tirer_origine.py svg  DOSSIER            écrit les 100 SVG et manifeste.json
  python3 tirer_origine.py png  DOSSIER [i j]      rend les SVG i à j en PNG (Chrome sans tête, Playwright)
Les tirages se refont à l'identique : même graine, même image.
"""

VERSION = "1.4.0"
# Versions : 1.0.0 orientations libres ; 1.1.0 solides emboîtés selon Kepler, tremblement de 5° ; 1.2.0 tremblement de 1,2° ; 1.3.0 arêtes fines ; 1.4.0 arêtes larges et auréolées, arêtes cachées (série retenue).
import json
import math
import os
import random
import re
import sys

import numpy as np
from scipy.spatial import ConvexHull

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import procede_composite as pc  # noqa: E402

N = 1024
DATE = "2026-12-05"
PHI = (1 + 5 ** .5) / 2
PEANO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "peano_ruban.json")))
PIVOT = ((min(p[0] for p in PEANO) + max(p[0] for p in PEANO)) / 2, (min(p[1] for p in PEANO) + max(p[1] for p in PEANO)) / 2)


def sommets(nom):
    if nom == "tétraèdre":
        return [(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]
    if nom == "cube":
        return [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    if nom == "octaèdre":
        return [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    if nom == "icosaèdre":
        v = []
        for a in (-1, 1):
            for b in (-PHI, PHI):
                v += [(0, a, b), (a, b, 0), (b, 0, a)]
        return v
    if nom == "dodécaèdre":
        v = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        for a in (-1 / PHI, 1 / PHI):
            for b in (-PHI, PHI):
                v += [(0, a, b), (a, b, 0), (b, 0, a)]
        return v
    raise ValueError(nom)


SOLIDES = ["tétraèdre", "cube", "octaèdre", "dodécaèdre", "icosaèdre"]


def faces(V):
    """Faces du solide convexe : les triangles de l'enveloppe, regroupés par plan."""
    V = np.array(V, float)
    h = ConvexHull(V)
    plans = {}
    for s, eq in zip(h.simplices, h.equations):
        cle = tuple(np.round(eq, 5))
        plans.setdefault(cle, set()).update(s.tolist())
    out = []
    for eq, idx in plans.items():
        P = V[list(idx)]
        c = P.mean(0)
        n = np.array(eq[:3])
        u = P[0] - c
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        ang = [math.atan2(np.dot(p - c, w), np.dot(p - c, u)) for p in P]
        out.append((n, [list(idx)[i] for i in np.argsort(ang)]))
    return out


def rotation_au_hasard(rng):  # gardée pour mémoire : premier essai, orientations libres
    """Quaternion uniforme (méthode de Shoemake)."""
    u1, u2, u3 = rng.random(), rng.random(), rng.random()
    q = (math.sqrt(1 - u1) * math.sin(2 * math.pi * u2), math.sqrt(1 - u1) * math.cos(2 * math.pi * u2),
         math.sqrt(u1) * math.sin(2 * math.pi * u3), math.sqrt(u1) * math.cos(2 * math.pi * u3))
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


# Les cinq solides sont emboîtés dans l'ordre du Mysterium cosmographicum de Kepler (1596) : octaèdre, icosaèdre,
# dodécaèdre, tétraèdre, cube, de l'intérieur vers l'extérieur. Les rayons de Kepler (chaque solide circonscrit à
# la sphère inscrite du suivant) iraient de 1 à 8,2 ; ils sont resserrés (puissance 0,35) pour tenir dans l'image.
# Les cinq partagent une même orientation, et chaque tirage la fait trembler d'un peu plus d'un degré : vingt tirages du
# même solide se superposent alors dans la fusion, comme la courbe, au lieu de s'y dissoudre.
RATIO_KEPLER = {"octaèdre": 1.0, "icosaèdre": 1.2584, "dodécaèdre": 1.2584 ** 2, "tétraèdre": 3 * 1.2584 ** 2,
                "cube": 3 * 1.2584 ** 2 * 3 ** .5}
R_CUBE = .46 * N
ORIENTATION = (22.0, 31.0, 8.0)          # degrés autour de x, y, z


def matrice(ax, ay, az):
    ax, ay, az = (math.radians(v) for v in (ax, ay, az))
    X = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    Y = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    Z = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
    return Z @ Y @ X


def solide_projete(nom, rng):
    V = np.array(sommets(nom), float)
    V /= np.linalg.norm(V, axis=1).max()                   # rayon circonscrit 1
    M = matrice(*(o + rng.uniform(-1.2, 1.2) for o in ORIENTATION))
    W = V @ M.T
    R = R_CUBE * (RATIO_KEPLER[nom] / RATIO_KEPLER["cube"]) ** .35 * rng.uniform(.996, 1.004)
    ox, oy = PIVOT[0] + rng.gauss(0, .002 * N), PIVOT[1] + rng.gauss(0, .002 * N)
    f = 4.2                                                 # légère perspective : l'œil à 4,2 rayons
    proj = [(ox + R * x * f / (f - z), oy + R * y * f / (f - z)) for x, y, z in W]
    polys, cachees = [], []
    for n, idx in faces(V):
        (polys if (M @ n)[2] > 1e-6 else cachees).append([proj[i] for i in idx])   # face tournée vers l'œil, ou vers l'arrière
    return polys, cachees, {"rayon": round(R, 1), "centre": [round(ox, 1), round(oy, 1)], "faces_visibles": len(polys)}


def tirage(k):
    graine = 1857 + k
    nom = SOLIDES[(k - 1) % 5]
    faces2d, cachees, geo = solide_projete(nom, random.Random(graine * 7 + 3))
    svg = pc.construire([PEANO] + faces2d, (0.23, 0.515, 0.255), 5, graine, -20, 900, N, None, PIVOT, aretes=faces2d, aretes_cachees=cachees)
    nuit = re.search(r'procédé simplexe — (.*?), aura (\w+)"', svg)
    return svg, {"k": k, "graine": graine, "forme": "courbe de Peano (ordre 2) et " + nom, "solide": nom,
                 "nuit": nuit.group(1), "aura": nuit.group(2), "date": DATE, **geo}


def slug(s):
    t = s.lower()
    for a, b in (("é", "e"), ("è", "e"), ("ê", "e"), ("à", "a"), ("â", "a"), ("ô", "o"), ("'", "-"), (" ", "-")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9-]", "", t)


def nom_fichier(m):
    return "origine-%03d_peano-%s_g%d_%s_%s" % (m["k"], slug(m["solide"]), m["graine"], slug(m["nuit"]), m["date"])


if __name__ == "__main__":
    mode, dossier = sys.argv[1], sys.argv[2]
    os.makedirs(dossier, exist_ok=True)
    if mode == "svg":
        man = []
        for k in range(1, 101):
            svg, m = tirage(k)
            m["fichier"] = nom_fichier(m)
            open(os.path.join(dossier, m["fichier"] + ".svg"), "w", encoding="utf-8").write(svg)
            man.append(m)
            print(m["fichier"], len(svg) // 1024, "Ko")
        json.dump({"logiciel": "Simplexe I", "createur": "Marcel Simplexe", "tirages": man}, open(os.path.join(dossier, "manifeste.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    elif mode == "png":
        from playwright.sync_api import sync_playwright
        man = json.load(open(os.path.join(dossier, "manifeste.json"), encoding="utf-8"))["tirages"]
        i, j = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1, 100)
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
            for m in man[i - 1:j]:
                f = os.path.join(dossier, m["fichier"])
                for essai in range(3):                      # une page neuve par tirage ; un onglet tombé est relancé
                    if os.path.exists(f + ".png"):
                        break
                    pg = b.new_page(viewport={"width": N, "height": N})
                    try:
                        pg.goto("file://" + os.path.abspath(f + ".svg"))
                        pg.wait_for_timeout(300)
                        pg.screenshot(path=f + ".png", timeout=120000)
                        print("rendu", m["fichier"], flush=True)
                    except Exception as e:
                        print("reprise", m["fichier"], e.__class__.__name__, flush=True)
                    finally:
                        pg.close()
            b.close()
