"""Simplexe I · la veillée : le corpus. Les airs gravés par Fadette, réduits en motifs pour le générateur.

Entrée : le dossier docs/work d'une copie du dépôt de Fadette (les fichiers .mid gravés en août 2026).
Sortie : un fichier JSON compact, embarqué tel quel dans la page.

Ce que fait ce script, dans l'ordre, sans hasard :
1. il écarte les fichiers à zéro (gravés sans aucune note : 36 octets) et, dans les autres, les notes à zéro
   (hauteur MIDI 0, inaudible, reste d'un nom de note que Fadette n'a pas su lire) ;
2. pour chaque air, il lit la tonique du bourdon (la vielle, piste 2) et cherche le mode diatonique qui épouse le
   mieux ses hauteurs (corrélation de l'histogramme pondéré par la durée avec les sept modes) ;
3. il réécrit chaque note en degré du mode, octave et altération : un motif peut alors être rejoué dans un autre
   mode ou sur une autre tonique sans perdre son dessin ;
4. il coupe chaque air en phrases (souffle de la cornemuse : un silence, ou une note longue qui conclut), de trois à
   douze notes ;
5. il mesure chaque phrase (contour, rythme, ambitus, densité, cadence) et range toutes les phrases dans un ordre
   de plus grande diversité : chacune est la plus éloignée de toutes celles qui la précèdent (parcours du point le
   plus lointain, départ fixé sur la phrase la plus centrale). Le générateur avance dans cet ordre par sauts.

Usage : python3 corpus.py CHEMIN/docs/work SORTIE.json
"""

VERSION = "1.0.0"
# Versions : 1.0.0 : corpus de 573 phrases, fichiers et notes à zéro écartés, ordre de diversité.
import glob
import json
import math
import os
import sys

import mido

MODES = {  # intervalles depuis la tonique
    "ionien": [0, 2, 4, 5, 7, 9, 11], "dorien": [0, 2, 3, 5, 7, 9, 10], "phrygien": [0, 1, 3, 5, 7, 8, 10],
    "lydien": [0, 2, 4, 6, 7, 9, 11], "mixolydien": [0, 2, 4, 5, 7, 9, 10], "eolien": [0, 2, 3, 5, 7, 8, 10],
    "locrien": [0, 1, 3, 5, 6, 8, 10]}
ORDRE_MODES = list(MODES)


def lire(chemin):
    m = mido.MidiFile(chemin)
    tpb = m.ticks_per_beat
    notes, ouvertes, t = [], {}, 0
    for msg in m.tracks[0]:
        t += msg.time
        if msg.type == "note_on" and msg.velocity > 0:
            ouvertes[msg.note] = (t, msg.velocity)
        elif msg.type in ("note_off", "note_on") and msg.note in ouvertes:
            s, v = ouvertes.pop(msg.note)
            notes.append([s / tpb, (t - s) / tpb, msg.note, v])
    bourdon = [x.note for x in m.tracks[1] if x.type == "note_on" and x.velocity > 0] if len(m.tracks) > 1 else []
    return notes, (bourdon[0] if bourdon else None)


def mode_de(notes, tonique):
    hist = [0.0] * 12
    for s, d, p, v in notes:
        hist[(p - tonique) % 12] += d
    best = None
    for nom in ORDRE_MODES:
        ens = set(MODES[nom])
        score = sum(h for i, h in enumerate(hist) if i in ens) - .6 * sum(h for i, h in enumerate(hist) if i not in ens)
        if best is None or score > best[0] + 1e-9:
            best = (score, nom)
    return best[1]


def en_degres(p, tonique, mode):
    """Hauteur -> (degré absolu, altération) : degré absolu = 7 × octave + rang dans le mode, relatif à la tonique."""
    rel = p - tonique
    octv, r = divmod(rel, 12)
    gamme = MODES[mode]
    meilleur = min(range(7), key=lambda i: (abs(gamme[i] - r), i))
    alt = r - gamme[meilleur]
    return 7 * octv + meilleur, alt


def phrases(notes):
    out, cur = [], []
    for i, n in enumerate(notes):
        cur.append(n)
        fin = i == len(notes) - 1
        suiv = notes[i + 1] if not fin else None
        silence = suiv is not None and suiv[0] - (n[0] + n[1]) >= .45
        longue = n[1] >= 1.45 and len(cur) >= 3
        if fin or silence or longue or len(cur) >= 12:
            if len(cur) >= 3:
                out.append(cur)
            elif out and len(cur) and len(out[-1]) + len(cur) <= 14:
                out[-1].extend(cur)
            cur = []
    return out


def mesure(ph):
    """Le portrait d'une phrase, pour l'ordre de diversité."""
    deg = [n["d"] for n in ph]
    pas = [b - a for a, b in zip(deg, deg[1:])]
    durees = [n["l"] for n in ph]
    tot = ph[-1]["t"] + ph[-1]["l"]
    contour = [sum(1 for x in pas if x > 0) / len(pas), sum(1 for x in pas if x < 0) / len(pas), sum(1 for x in pas if x == 0) / len(pas)]
    sauts = sum(1 for x in pas if abs(x) >= 3) / len(pas)
    return contour + [sauts, (max(deg) - min(deg)) / 10, len(ph) / 12, min(tot, 12) / 12,
                      sum(durees) / len(durees) / 2, (max(durees) - min(durees)) / 2, ((deg[-1] - deg[0]) + 7) / 14,
                      (deg[-1] % 7 == 0) * 1.0, (sum(deg) / len(deg) - deg[0] + 7) / 14]


def main(dossier, sortie):
    airs, phr, ecartes_fichiers, ecartees_notes = [], [], [], 0
    for chemin in sorted(glob.glob(os.path.join(dossier, "*.mid"))):
        nom = os.path.basename(chemin)
        notes, bourdon = lire(chemin)
        if not notes:
            ecartes_fichiers.append(nom)
            continue
        avant = len(notes)
        notes = sorted([n for n in notes if n[2] > 0], key=lambda n: (n[0], n[2]))
        ecartees_notes += avant - len(notes)
        if not notes:
            ecartes_fichiers.append(nom)
            continue
        tonique = bourdon if bourdon is not None else min(n[2] for n in notes)
        tonique_pc = tonique % 12
        mode = mode_de(notes, tonique_pc)
        base = tonique_pc + 60                                    # la tonique ramenée au do central (60 à 71)
        t0 = notes[0][0]
        ph_air = []
        for ph in phrases(notes):
            debut = ph[0][0]
            notes_ph = []
            for s, d, p, v in ph:
                deg, alt = en_degres(p, base, mode)
                notes_ph.append({"t": round(s - debut, 3), "l": round(d, 3), "d": deg, "a": alt, "v": v})
            ph_air.append(len(phr))
            phr.append({"air": len(airs), "n": notes_ph})
        airs.append({"nom": nom[5:-4], "tonique": tonique_pc, "mode": mode, "phrases": ph_air, "notes": len(notes),
                     "duree": round(max(s + d for s, d, _, _ in notes) - t0, 2)})
    # l'ordre de plus grande diversité
    X = [mesure(p["n"]) for p in phr]
    moy = [sum(c) / len(X) for c in zip(*X)]
    et = [max(1e-6, math.sqrt(sum((x[i] - moy[i]) ** 2 for x in X) / len(X))) for i in range(len(moy))]
    Z = [[(x[i] - moy[i]) / et[i] for i in range(len(moy))] for x in X]
    dist = lambda a, b: math.sqrt(sum((p - q) ** 2 for p, q in zip(a, b)))
    depart = min(range(len(Z)), key=lambda i: (dist(Z[i], [0] * len(moy)), i))
    ordre, proche = [depart], [dist(z, Z[depart]) for z in Z]
    while len(ordre) < len(Z):
        j = max(range(len(Z)), key=lambda i: (proche[i], -i))
        ordre.append(j)
        proche = [min(proche[i], dist(Z[i], Z[j])) for i in range(len(Z))]
    compact = {
        "source": "Fadette (Marcel Simplexe), airs gravés en août 2026, docs/work",
        "ecartes": {"fichiers_sans_note": len(ecartes_fichiers), "notes_a_zero": ecartees_notes},
        "modes": ORDRE_MODES,
        "airs": [[a["nom"], a["tonique"], ORDRE_MODES.index(a["mode"])] for a in airs],
        # phrase : [air, [[début, durée, degré, altération, force], …]]
        "phrases": [[p["air"], [[n["t"], n["l"], n["d"], n["a"], n["v"]] for n in p["n"]]] for p in phr],
        "ordre": ordre,
    }
    json.dump(compact, open(sortie, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    from collections import Counter
    print("airs retenus", len(airs), "fichiers à zéro écartés", len(ecartes_fichiers), "notes à zéro écartées", ecartees_notes)
    print("phrases", len(phr), "modes", Counter(a["mode"] for a in airs), "taille", os.path.getsize(sortie) // 1024, "Ko")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
