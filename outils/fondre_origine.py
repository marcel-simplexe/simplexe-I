"""Simplexe I : fondre les cent tirages en une image d'origine, de songe et de rumeur.

Aucun hasard ici : la fusion est un calcul sur les cent images, toujours le même.
1. La moyenne, prise en lumière linéaire (gamma 2,2) : ce qui revient d'un tirage à l'autre (la courbe, les cinq
   solides emboîtés, le voile) se renforce ; ce qui change (la dislocation, la brume, la nuit) se fond.
2. Le songe : l'image se diffuse dans elle-même, moitié nette, moitié floue (flou de 3,5 px), comme une plaque voilée ;
   puis le halo de ses clartés (flou de 22 px, à 30 %) déborde la figure, en mode écran.
3. La brume des cent nuits : là où au moins quinze tirages sur cent sont clairs (85e centile), seulement ses écarts à
   sa propre moyenne lointaine : des nappes, non un brouillard égal (35 %).
4. Le rêve des solides : pour chacun des cinq, la moyenne des détails fins de ses vingt tirages (ils partagent une
   orientation, à un degré près) ; la plus forte des cinq, sans son voile de fond, fondue en lueur (flou de 3 px), à 55 %.
   Les solides y paraissent comme un souvenir de leurs arêtes, non comme un tracé.
5. La rumeur : ce qu'au moins trois tirages sur cent ont allumé (97e centile), hors de toute forme, à peine (50 %).
6. Les flambettes : les pixels chauds et saturés de chaque tirage, à 30 % par tirage qui les porte, avec leur aura.
7. La nuit redescend : on retire 70 % de la clarté des coins, pour qu'elle reste lourde.
Usage : python3 fondre_origine.py DOSSIER_TIRAGES SORTIE.jpg
"""

VERSION = "1.2.0"
# Versions : 1.0.0 moyenne, craie et flambettes ; 1.1.0 arêtes de chaque série de solides ; 1.2.0 songe et rumeur (fusion retenue).
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

DIFFUSION, HALO, BRUME, SOLIDES, RUMEUR = .5, .3, .35, .55, .5


def flou(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


def ecran(img, calque):
    return 1 - (1 - img) * (1 - np.clip(calque, 0, 1))


def main(dossier, sortie):
    man = json.load(open(os.path.join(dossier, "manifeste.json"), encoding="utf-8"))["tirages"]
    n = len(man)
    acc, fl, fn = np.zeros((1024, 1024, 3)), np.zeros((1024, 1024, 3)), np.zeros((1024, 1024))
    petites = np.zeros((n, 256, 256), np.float32)
    familles = {}
    for i, m in enumerate(man):
        im = Image.open(os.path.join(dossier, m["fichier"] + ".png")).convert("RGB")
        a = np.asarray(im, np.float64) / 255
        acc += a ** 2.2
        g = im.convert("L")
        petites[i] = np.asarray(g.resize((256, 256), Image.BILINEAR), np.float32) / 255
        fin = np.clip(np.asarray(g, np.float32) / 255 - np.asarray(g.filter(ImageFilter.GaussianBlur(2.5)), np.float32) / 255, 0, 1)
        f = familles.setdefault(m["solide"], [np.zeros((1024, 1024), np.float32), 0])
        f[0] += fin; f[1] += 1
        sat, chaud = a.max(2) - a.min(2), a[..., 0] - a[..., 2]
        w = np.clip((sat - .18) * 4, 0, 1) * (chaud > .08) * np.clip((a.max(2) - .35) * 3, 0, 1)
        fl += a * w[..., None]
        fn += w
    img = np.clip(((acc / n) ** (1 / 2.2) - .07) / .93, 0, 1) ** 1.12
    img = img * (1 - DIFFUSION) + flou(img, 3.5) * DIFFUSION
    img = ecran(img, flou(img, 22) * HALO)
    gris = lambda c: c[..., None] * np.array([.80, .84, .88])
    grand = lambda p, r: np.asarray(Image.fromarray((np.clip(p, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024), Image.BICUBIC).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    b = grand(np.percentile(petites, 85, axis=0), 14)
    img = ecran(img, gris(np.clip((b - flou(b, 90)) * 3.2, 0, 1)) * BRUME)
    aretes = np.max([s / c for s, c in familles.values()], axis=0)
    img = ecran(img, flou(np.clip((aretes - .025) * 3.5, 0, 1), 3.0)[..., None] * np.array([.9, .92, .95]) * SOLIDES)
    img = ecran(img, gris(np.clip((grand(np.percentile(petites, 97, axis=0), 6) - .18) * .9, 0, 1)) * RUMEUR)
    coul = np.where(fn[..., None] > 0, fl / np.maximum(fn[..., None], 1e-6), 0)
    a = np.clip(fn * .3, 0, .9)[..., None]
    img = img * (1 - a) + coul * a * 1.1
    img = ecran(img, flou(coul * a * 1.6, 9))
    coins = np.concatenate([img[:100, :100].reshape(-1, 3), img[-100:, -100:].reshape(-1, 3), img[:100, -100:].reshape(-1, 3), img[-100:, :100].reshape(-1, 3)])
    c = np.median(coins, 0) * .7
    img = np.clip((img - c) / (1 - c), 0, 1)
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(sortie, quality=90, optimize=True, progressive=True)
    print("écrit", sortie, os.path.getsize(sortie) // 1024, "Ko")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
