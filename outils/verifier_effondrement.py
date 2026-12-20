#!/usr/bin/env python3
"""verifier_effondrement.py : refait, sans le programme qui l'a prise, la décision d'un effondrement de Simplexe I
(Marcel Simplexe), à partir de son justificatif et du livre de la charge.

Ce programme n'importe rien du dépôt : il applique la règle telle que la pièce II la décrit, avec les constantes
inscrites dans le justificatif, et vérifie :
1. le livre de la charge de l'ère close : chaque heure depuis le début de l'ère, sans trou ; la charge de chaque heure
   part de celle de la précédente ; chaque contribution vaut a × (fin de l'heure − début du compte) / (L × 1 h), avec
   a = min(a_max, modifications / a_ref), ou 1 / L pour une heure manquante ; l'empreinte des lignes de l'ère ;
2. la décision : pour chaque relevé de Kp de l'heure, la charge, le Kp exigé et les quatre conditions ; le relevé retenu
   est le premier qui les remplit toutes, et aucun avant lui ne les remplissait ;
3. ce qui en découle : épaisseur de la strate, pesanteur résiduelle, durée de référence de l'ère suivante ;
4. si le fichier d'heure est encore là (donnees/ ne garde que huit jours) : son empreinte, ses relevés de Kp et son
   nombre de modifications.

Usage : python3 verifier_effondrement.py JUSTIFICATIF.json --livre DOSSIER_DU_LIVRE [--donnees DOSSIER_DU_DEPOT]
  DOSSIER_DU_LIVRE : monde/charge de la branche principale, ou charge/ de la branche archive.
"""
import argparse, hashlib, json, math, sys
from pathlib import Path

VERSION = "1.0.0"
# Versions : 1.0.0.
H = 3600000
J = 864e5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("justificatif"); ap.add_argument("--livre", required=True); ap.add_argument("--donnees", default="")
    a = ap.parse_args()
    j = json.loads(Path(a.justificatif).read_text(encoding="utf-8"))
    R = j["regle"]
    ecarts, notes = [], []
    def egal(x, y, tol=1e-9): return x is not None and y is not None and abs(x - y) <= tol * max(1, abs(x), abs(y))
    def exige(c): return math.inf if c < 1 else R["kp_max"] - (R["kp_max"] - R["kp_min"]) * min(1.0, (c - 1) / (R["S"] - 1)) ** R["p"]

    # 1. le livre de la charge
    lignes = []
    for f in sorted(Path(a.livre).glob("*.jsonl")):
        lignes += [l for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    E = j["ere_close"]
    de_l_ere = [l for l in lignes if json.loads(l).get("ere") == E]
    empreinte = hashlib.sha256("".join(l + "\n" for l in de_l_ere).encode("utf-8")).hexdigest()
    if empreinte != j["livre_de_la_charge"]["sha256_lignes_de_l_ere"] or len(de_l_ere) != j["livre_de_la_charge"]["lignes"]:
        ecarts.append(f"les lignes de l'ère {E} dans le livre ({len(de_l_ere)}) ne rendent pas l'empreinte du justificatif")
    L = [json.loads(l) for l in de_l_ere]
    L.sort(key=lambda x: x["t0"])
    debut = j["origine_ere"]["debut_donnees_ms"]
    od = j["origine_donnees_ms"]
    c = 0.0
    if E > 0:
        prec = [json.loads(l) for l in lignes if json.loads(l).get("ere") == E - 1 and json.loads(l).get("chute")]
        if not prec:
            ecarts.append("la ligne de l'effondrement qui a ouvert l'ère est absente du livre")
        else:
            c = prec[-1]["apres"]["c1"]
    attendu = None
    for x in L:
        if x["t0"] == j["heure"]["t0_ms"]:
            break
        if attendu is not None and x["t0"] != attendu:
            ecarts.append(f"trou dans le livre avant {x['heure']}")
        if not egal(x["c0"], c, 1e-12):
            ecarts.append(f"{x['heure']} : charge de départ {x['c0']} ≠ charge acquise {c}")
        if x.get("manquante"):
            contrib = R["heure_manquante_a"] / x["L_h"]
        else:
            ax = min(R["a_max"], x["modifs"] / R["a_ref"])
            if not egal(ax, x["a"]):
                ecarts.append(f"{x['heure']} : a = {x['a']} au lieu de {ax}")
            s0 = max(x["t0"], od, debut)
            contrib = ax * (x["t0"] + H - s0) / (x["L_h"] * H)
        c = x["c0"] + contrib
        if not egal(c, x["c1"], 1e-12):
            ecarts.append(f"{x['heure']} : charge de fin {x['c1']} ≠ {c}")
        c = x["c1"]
        attendu = x["t0"] + H
    hj = j["heure"]
    if attendu is not None and hj["t0_ms"] != attendu:
        ecarts.append("le livre n'arrive pas sans trou jusqu'à l'heure de la décision")
    if not egal(hj["charge_debut_heure"], c, 1e-12):
        ecarts.append(f"charge au début de l'heure : {hj['charge_debut_heure']} dans le justificatif, {c} d'après le livre")
    notes.append(f"livre : {len(L)} ligne(s) pour l'ère {E}, charge refaite au début de l'heure : {c}")

    # 2. la décision
    a_h = min(R["a_max"], hj["modifications_retenues"] / R["a_ref"])
    if not egal(a_h, hj["a"]):
        ecarts.append(f"a de l'heure : {hj['a']} au lieu de {a_h}")
    s0 = max(hj["t0_ms"], od, debut)
    if s0 != hj["debut_du_compte_ms"]:
        ecarts.append("début du compte de l'heure différent")
    Lh = j["duree_reference_h"]
    retenu = None
    for r in j["releves"]:
        if r.get("avant_debut_compte"):
            continue
        cc = hj["charge_debut_heure"] + a_h * (r["t"] - s0) / (Lh * H)
        k = exige(cc)
        cond = {"age_logiciel": r["t"] - od >= R["age_min_j"] * J, "duree_ere": (r["t"] - debut) / J >= j["duree_ere_precedente_j"],
                "maturite": cc >= 1, "kp": r["kp"] >= k - R["tolerance_kp"]}
        if not egal(cc, r["charge"], 1e-12):
            ecarts.append(f"relevé {r['instant']} : charge {r['charge']} ≠ {cc}")
        if cond != r["conditions"]:
            ecarts.append(f"relevé {r['instant']} : conditions {r['conditions']} ≠ {cond}")
        if all(cond.values()):
            retenu = r; break
    if not retenu or retenu["t"] != j["instant_donnees_ms"] or not retenu.get("retenu"):
        ecarts.append("le premier relevé qui remplit les conditions n'est pas celui que le justificatif retient")
    else:
        notes.append(f"décision refaite : {retenu['instant']}, Kp {retenu['kp']} ≥ Kp exigé {exige(retenu['charge'])}, charge {retenu['charge']}")
    if j["instant_vu_ms"] != j["instant_donnees_ms"] + j["retard_ms"]:
        ecarts.append("l'instant vu n'est pas l'instant des données plus le retard")

    # 3. ce qui en découle
    cc = j["decision"]["charge"]
    e0 = R["e0"][0] + (R["e0"][1] - R["e0"][0]) * min(1.0, max(0.0, (cc - 1) / (R["S"] - 1)))
    if not egal(round(e0, 4), j["strate"]["epaisseur"]):
        ecarts.append(f"épaisseur de la strate {j['strate']['epaisseur']} ≠ {round(e0, 4)}")
    n = j["numero"]
    if not egal(1 - (1 - R["gamma"]) ** n, j["pesanteur_apres"]):
        ecarts.append("pesanteur résiduelle différente")
    duree = (j["instant_donnees_ms"] - debut) / J
    if not egal(max(R["L0_j"] * 24, R["lambda"] * duree * 24), j["ere_suivante"]["duree_reference_h"]):
        ecarts.append("durée de référence de l'ère suivante différente")
    if j["ere_suivante"]["debut_donnees_ms"] != j["instant_donnees_ms"] + R["chute_s"] * 1000:
        ecarts.append("l'ère suivante ne commence pas à la fin de la chute")

    # 4. le fichier d'heure, s'il est encore là
    if a.donnees:
        f = Path(a.donnees) / hj["fichier"]
        if f.exists():
            if hashlib.sha256(f.read_bytes()).hexdigest() != hj["sha256"]:
                ecarts.append(f"{hj['fichier']} ne rend pas l'empreinte du justificatif")
            d = json.loads(f.read_text(encoding="utf-8"))
            if len(d.get("modifs") or []) != hj["modifications_retenues"]:
                ecarts.append("nombre de modifications du fichier différent")
            kps = sorted((hj["t0_ms"] + int(float(x[0]) * 1000), x[1]) for x in d.get("kp") or [] if x[1] is not None)
            if kps != sorted((r["t"], r["kp"]) for r in j["releves"]):
                ecarts.append("les relevés de Kp du fichier ne sont pas ceux du justificatif")
            notes.append(f"fichier d'heure présent, empreinte et relevés conformes" if not ecarts else "fichier d'heure présent")
        else:
            notes.append(f"{hj['fichier']} n'est plus dans donnees/ : son empreinte ({hj['sha256']}) se vérifie dans l'historique Git")
    for x in notes:
        print("·", x)
    if ecarts:
        print(f"ÉCARTS ({len(ecarts)}) :"); [print("  -", x) for x in ecarts]; sys.exit(1)
    print(f"effondrement {n} : décision vérifiée, aucun écart")


if __name__ == "__main__":
    main()
