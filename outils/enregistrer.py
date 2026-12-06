#!/usr/bin/env python3
"""enregistrer.py : l'enregistreur horaire de Simplexe I (Marcel Simplexe).

Lancé chaque heure par GitHub Actions, juste après la collecte (collecter.py), il écrit dans l'archive du dépôt
(branche « archive ») une ligne par heure de tirage achevée, telle que la page l'a jouée : depuis la version 1.7.0, la
page joue les données avec quarante-huit heures de retard ; la ligne de l'heure de tirage H porte donc l'article le
plus modifié de l'heure ronde [H - 1 h - 48 h, H - 48 h) (qui donne la graine), les valeurs de Kp et le résumé du vent
de l'heure rejouée, la graine, la nuit et l'épreuve. Tout est lu dans donnees/, comme la page, avec la même règle de
remplacement si une heure manque. Les journaux d'Actions s'effacent au bout de 90 jours : ces lignes sont la seule trace
durable de l'exécution.

Usage : python3 enregistrer.py DOSSIER_ARCHIVE --depot DOSSIER_DU_DEPOT [--depuis-heures 72]
L'archive n'est jamais réécrite : une heure déjà enregistrée n'est pas recalculée (ajout seulement).
"""
import argparse, json, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simplexe import DECALAGE, cle_heure, epreuve_de, graine_de, maintenant, nuit_de   # noqa: E402

VERSION = "2.0.0"
# Versions : 1.0.0 lecture en direct de la NOAA et de fr.wikipedia ; 2.0.0 lecture de donnees/, 48 h de retard.
HEURE = timedelta(hours=1)
RETARD = timedelta(hours=48)


# ------------------------------------------------------------------ les données déposées, lues comme la page les lit
class Donnees:
    def __init__(self, depot):
        self.racine = Path(depot) / "donnees"
        try:
            self.index = set(json.loads((self.racine / "index.json").read_text(encoding="utf-8")).get("heures", []))
        except Exception:
            self.index = None
        self.cache = {}

    def jouee(self, Y):
        """L'heure de fichier qui tient lieu de l'heure rejouée Y, et l'écart à ajouter (même règle que heureJouee())."""
        k = Y.strftime("%Y-%m-%dT%H")
        if self.index is None or k in self.index:
            return k, timedelta(0)
        memes = sorted(h for h in self.index if h[11:] == k[11:])
        if not memes:
            return None, None
        c = memes[-1]
        return c, Y - datetime.strptime(c, "%Y-%m-%dT%H").replace(tzinfo=timezone.utc)

    def heure(self, Y):
        k, ecart = self.jouee(Y)
        if k is None:
            return None, None
        if k not in self.cache:
            f = self.racine / k[:10] / f"{k[11:]}.json"
            try:
                self.cache[k] = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                self.cache[k] = None
        d = self.cache[k]
        return (d, {"fichier": k, "remplacement": ecart != timedelta(0)}) if d else (None, None)

    def serie(self, champ, debut, fin):
        """Les éléments [s, …] de « vent » ou « kp » dont l'instant rejoué tombe dans [debut, fin)."""
        out, Y = [], debut.replace(minute=0, second=0, microsecond=0)
        while Y < fin:
            d, _ = self.heure(Y)
            if d:
                for x in d.get(champ) or []:
                    t = Y + timedelta(seconds=float(x[0]))
                    if debut <= t < fin:
                        out.append((t, x))
            Y += HEURE
        return out


# ------------------------------------------------------------------ une heure de tirage
def heure_de_tirage(H, D):
    """H : début (heure ronde UTC). L'heure de tirage court de H + 2 min à H + 1 h + 2 min ; sa graine vient de
    l'article le plus modifié pendant l'heure ronde rejouée [H - 1 h - 48 h, H - 48 h)."""
    debut, fin = H + timedelta(seconds=DECALAGE), H + HEURE + timedelta(seconds=DECALAGE)
    cle = cle_heure(H)
    d, prov = D.heure(H - HEURE - RETARD)
    if d is None:
        raise RuntimeError("heure rejouée absente de donnees/")
    chef = d.get("chef") or ["", 0]
    hist = {"modifications": len(d.get("modifs") or []), "articles": len(d.get("titres") or []), "titre": str(chef[0])[:300], "n": int(chef[1] or 0), **prov}
    g = graine_de(cle, hist["titre"])
    tirages = [{"des": debut.strftime("%Y-%m-%dT%H:%M:%SZ"), "graine": g, "nuit": nuit_de(g), "epreuve": epreuve_de(g)}]
    kp = [x[1] for _, x in D.serie("kp", debut - RETARD, fin - RETARD) if x[1] is not None]
    classes = []
    for k in kp:
        c = int(k)
        if not classes or classes[-1] != c:
            classes.append(c)
    tirages[0]["kp"] = classes[0] if classes else None
    ech = [x for _, x in D.serie("vent", debut - RETARD, fin - RETARD)]
    resume = None
    if ech:
        vs = [e[1] for e in ech]; ns = [e[2] for e in ech if e[2] is not None]; bz = [e[6] for e in ech if e[6] is not None]
        resume = {"echantillons": len(ech), "v_moy": round(sum(vs) / len(vs), 1), "v_max": round(max(vs), 1),
                  "n_moy": round(sum(ns) / len(ns), 2) if ns else None, "bz_min": round(min(bz), 2) if bz else None,
                  "bz_moy": round(sum(bz) / len(bz), 2) if bz else None}
    return {
        "cle": cle, "debut": debut.strftime("%Y-%m-%dT%H:%M:%SZ"), "fin": fin.strftime("%Y-%m-%dT%H:%M:%SZ"), "retard_h": 48,
        "historique_fr": {"de": (H - HEURE - RETARD).strftime("%Y-%m-%dT%H:%M:%SZ"), "a": (H - RETARD).strftime("%Y-%m-%dT%H:%M:%SZ"), **hist},
        "kp": {"source": (d.get("sources") or {}).get("kp", ""), "max": max(classes) if classes else None, "classes": classes},
        "tirages": tirages, "vent_L1": resume,
        "enregistre": maintenant().strftime("%Y-%m-%dT%H:%M:%SZ"), "outil": f"enregistrer.py {VERSION}",
    }


# ------------------------------------------------------------------ l'archive (ajout seulement)
def fichier_du_jour(archive, cle):
    jour = cle.split("|")[0]
    return Path(archive) / jour[:4] / f"{jour}.jsonl"


def deja(archive):
    fait = set()
    for f in Path(archive).glob("*/*.jsonl"):
        for l in f.read_text(encoding="utf-8").splitlines():
            try:
                fait.add(json.loads(l)["debut"])
            except Exception:
                pass
    return fait


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archive"); ap.add_argument("--depot", required=True); ap.add_argument("--depuis-heures", type=int, default=72)
    a = ap.parse_args()
    now = maintenant()
    derniere = datetime.fromtimestamp(((int(now.timestamp()) - DECALAGE) // 3600) * 3600, timezone.utc) - HEURE   # dernière heure de tirage achevée
    fait = deja(a.archive)
    a_faire = []
    H = derniere - timedelta(hours=a.depuis_heures - 1)
    if fait:   # on ne remonte jamais avant le premier enregistrement : l'archive commence avec le logiciel
        premier = min(datetime.strptime(d, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) for d in fait) - timedelta(seconds=DECALAGE)
        H = max(H, premier)
    while H <= derniere:
        if (H + timedelta(seconds=DECALAGE)).strftime("%Y-%m-%dT%H:%M:%SZ") not in fait:
            a_faire.append(H)
        H += HEURE
    if not fait:                          # premier lancement : on commence à la dernière heure achevée
        a_faire = [derniere]
    if not a_faire:
        print("rien à enregistrer"); return
    D = Donnees(a.depot)
    n = 0
    for H in a_faire:
        try:
            ligne = heure_de_tirage(H, D)
        except Exception as e:            # l'heure rejouée manque encore : elle sera reprise au passage suivant
            print(f"{H:%Y-%m-%d %H:%M} UTC non enregistrée : {e}"); continue
        f = fichier_du_jour(a.archive, ligne["cle"])
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open("a", encoding="utf-8") as sortie:
            sortie.write(json.dumps(ligne, ensure_ascii=False, sort_keys=True) + "\n")
        n += 1
        print(f"{ligne['cle']} : « {ligne['historique_fr']['titre']} », {len(ligne['tirages'])} tirage(s)")
    print(n, "heure(s) enregistrée(s)")


if __name__ == "__main__":
    main()
