#!/usr/bin/env python3
"""enregistrer.py : l'enregistreur horaire de Simplexe I (Marcel Simplexe).

Lancé chaque heure par GitHub Actions, juste après la collecte (collecter.py), il écrit dans l'archive du dépôt
(branche « archive ») une ligne par heure de tirage achevée, telle que la page l'a jouée : depuis la version 1.7.0, la
page joue les données avec quarante-huit heures de retard ; la ligne de l'heure de tirage H porte donc l'article le
plus modifié de l'heure ronde [H - 1 h - 48 h, H - 48 h) (qui donne la graine), les valeurs de Kp et le résumé du vent
de l'heure rejouée, la graine, la nuit et l'épreuve. Tout est lu dans donnees/, comme la page, avec la même règle de
remplacement si une heure manque. Les journaux d'Actions s'effacent au bout de 90 jours : ces lignes sont la seule trace
durable de l'exécution.

L'archive de la réédition commence avec le premier tirage ouvert à l'origine du logiciel (const ORIGINE de la page) ou
après : aucune ligne n'est écrite pour un tirage antérieur, même si la collecte a déposé des heures plus tôt. Elle porte à
sa racine un fichier derive.json (logiciel, dérive, origine) écrit avec la première ligne ; une branche « archive »
qui contient des lignes sans ce fichier, ou avec une autre origine, est celle d'une autre dérive (la première dérive,
dont la branche doit être renommée « archive-premiere-derive ») : rien n'y est écrit, et le programme s'arrête en
erreur avec un diagnostic.

L'enregistreur recopie aussi dans l'archive, sans jamais rien réécrire, ce que la collecte et le rendu des origines
tiennent dans monde/ : les justificatifs des effondrements (justificatifs/), le livre de la charge (charge/, recopié
tant que l'archive en est un début exact) et une fiche par origine d'ère rendue (origines/). Ces traces restent quand
les fichiers de donnees/ ont été retirés.

Usage : python3 enregistrer.py DOSSIER_ARCHIVE --depot DOSSIER_DU_DEPOT [--depuis-heures 72]
L'archive n'est jamais réécrite : une heure déjà enregistrée n'est pas recalculée (ajout seulement).
"""
import argparse, json, os, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simplexe import DECALAGE, cle_heure, epreuve_de, graine_de, maintenant, nuit_de   # noqa: E402
from monde import ecrire_atomique, kp_exige, origine_de   # noqa: E402

VERSION = "2.2.0"
# Versions : 1.0.0 lecture en direct de la NOAA et de fr.wikipedia ; 2.0.0 lecture de donnees/, 48 h de retard ;
# 2.1.0 l'état du monde de l'heure rejouée (ère, charge, Kp exigé, effondrement) ; 2.2.0 l'archive commence à l'origine
# et refuse celle d'une autre dérive (derive.json), compte de la charge et chute poursuivie dans chaque ligne,
# justificatifs, livre de la charge et origines recopiés dans l'archive.
HEURE = timedelta(hours=1)
RETARD = timedelta(hours=48)
ANNEES = "[0-9][0-9][0-9][0-9]/*.jsonl"     # les lignes de l'archive : un dossier par année, un fichier par jour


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
    # l'état du monde de l'heure rejouée pendant ce tirage, tel que la collecte l'a écrit (rien n'est recalculé ici)
    d2, prov2 = D.heure(H - RETARD)
    et = (d2 or {}).get("etat") if prov2 and not prov2["remplacement"] else None
    kps = [x[1] for x in ((d2 or {}).get("kp") or []) if isinstance(x, list) and len(x) > 1 and isinstance(x[1], (int, float))]
    monde = None if not et else {"ere": et["ere"], "n": et["n"], "debut": et["debut"], "charge": round(et["charge0"], 4),
                                 "kp_max_heure": max(kps) if kps else None,
                                 "kp_exige": None if et["charge0"] < 1 else round(kp_exige(et["charge0"]), 3), "chute": et.get("chute"),
                                 "suite": et.get("suite"), "compte": et.get("compte"), "fichier": prov2["fichier"]}
    return {
        "cle": cle, "monde": monde, "debut": debut.strftime("%Y-%m-%dT%H:%M:%SZ"), "fin": fin.strftime("%Y-%m-%dT%H:%M:%SZ"), "retard_h": 48,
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
    for f in Path(archive).glob(ANNEES):
        for l in f.read_text(encoding="utf-8").splitlines():
            try:
                fait.add(json.loads(l)["debut"])
            except Exception:
                pass
    return fait


# ------------------------------------------------------------------ la dérive de l'archive, et les traces recopiées
class ArchiveEtrangere(RuntimeError):
    pass


def marque(archive, origine):
    """Vérifie que la branche ouverte est l'archive de la réédition (derive.json) ; rend True s'il faut l'écrire."""
    f = Path(archive) / "derive.json"
    lignes = any(Path(archive).glob(ANNEES))
    if f.exists():
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:
            raise ArchiveEtrangere(f"derive.json est illisible ({e}) : rien n'est écrit.")
        if d.get("origine") != origine:
            raise ArchiveEtrangere(f"l'archive est celle d'une dérive d'origine {d.get('origine')}, et la page porte {origine} : rien n'est écrit.")
        return False
    if lignes:
        raise ArchiveEtrangere("la branche « archive » contient des lignes mais pas de derive.json : c'est l'archive d'une autre "
                               "dérive (la première dérive, à renommer « archive-premiere-derive » sur GitHub). Rien n'y est écrit.")
    return True


def recopier(depot, archive):
    """Recopie justificatifs, livre de la charge et origines, sans jamais rien réécrire. Rend la liste des refus."""
    refus, D, A = [], Path(depot) / "monde", Path(archive)
    for f in sorted((D / "justificatifs").glob("effondrement-*.json")):
        c = A / "justificatifs" / f.name
        if not c.exists():
            ecrire_atomique(c, f.read_text(encoding="utf-8")); print("justificatif recopié :", f.name)
        elif c.read_text(encoding="utf-8") != f.read_text(encoding="utf-8"):
            refus.append(f"justificatifs/{f.name} diffère de monde/justificatifs/{f.name} : l'archive est gardée telle quelle")
    for f in sorted((D / "charge").glob("*.jsonl")):
        c, t = A / "charge" / f.name, f.read_text(encoding="utf-8")
        ancien = c.read_text(encoding="utf-8") if c.exists() else ""
        if ancien == t:
            continue
        if t.startswith(ancien):
            ecrire_atomique(c, t)
        else:
            refus.append(f"charge/{f.name} n'est plus un début de monde/charge/{f.name} : l'archive est gardée telle quelle")
    try:
        origines = json.loads((D / "origines.json").read_text(encoding="utf-8")).get("origines") or []
    except FileNotFoundError:
        origines = []
    except Exception as e:
        refus.append(f"monde/origines.json est illisible ({e})"); origines = []
    for o in origines:
        if not isinstance(o, dict) or not isinstance(o.get("ere"), int):
            continue
        c = A / "origines" / f"ere-{o['ere']:02d}.json"
        texte = json.dumps(o, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
        if not c.exists():
            ecrire_atomique(c, texte); print("origine recopiée :", c.name)
        elif c.read_text(encoding="utf-8") != texte:
            refus.append(f"origines/{c.name} diffère de l'entrée de monde/origines.json : l'archive est gardée telle quelle")
    return refus


def diagnostic(texte):
    print("ARRÊT : " + texte, file=sys.stderr)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as o:
            o.write("## Enregistreur : " + texte + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archive"); ap.add_argument("--depot", required=True); ap.add_argument("--depuis-heures", type=int, default=72)
    a = ap.parse_args()
    now = maintenant()
    origine = origine_de(a.depot)
    try:
        nouvelle = marque(a.archive, origine.strftime("%Y-%m-%dT%H:%M:%SZ"))
    except ArchiveEtrangere as e:
        diagnostic(str(e)); sys.exit(3)
    derniere = datetime.fromtimestamp(((int(now.timestamp()) - DECALAGE) // 3600) * 3600, timezone.utc) - HEURE   # dernière heure de tirage achevée
    # le premier tirage de la réédition : le premier ouvert à l'origine ou après (hh:02)
    premier_tirage = datetime.fromtimestamp(-(-(int(origine.timestamp()) - DECALAGE) // 3600) * 3600, timezone.utc)
    fait = deja(a.archive)
    a_faire = []
    H = max(derniere - timedelta(hours=a.depuis_heures - 1), premier_tirage)
    if fait:   # on ne remonte jamais avant le premier enregistrement : l'archive commence avec le logiciel
        premier = min(datetime.strptime(d, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) for d in fait) - timedelta(seconds=DECALAGE)
        H = max(H, premier)
    while H <= derniere:
        if (H + timedelta(seconds=DECALAGE)).strftime("%Y-%m-%dT%H:%M:%SZ") not in fait:
            a_faire.append(H)
        H += HEURE
    refus = recopier(a.depot, a.archive) if not nouvelle else []
    for r in refus:
        diagnostic(r)
    if not a_faire:
        print("rien à enregistrer" + ("" if derniere >= premier_tirage else f" : le premier tirage de la réédition s'ouvre le {premier_tirage + timedelta(seconds=DECALAGE):%Y-%m-%d à %H:%M} UTC"))
        sys.exit(4 if refus else 0)
    D = Donnees(a.depot)
    n = 0
    for H in a_faire:
        try:
            ligne = heure_de_tirage(H, D)
        except Exception as e:            # l'heure rejouée manque encore : elle sera reprise au passage suivant
            print(f"{H:%Y-%m-%d %H:%M} UTC non enregistrée : {e}"); continue
        if nouvelle:
            ecrire_atomique(Path(a.archive) / "derive.json", json.dumps(
                {"logiciel": "Simplexe I", "derive": "réédition", "origine": origine.strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "premiere_ligne": ligne["debut"], "outil": f"enregistrer.py {VERSION}",
                 "note": "Archive heure par heure de la réédition. La première dérive a sa propre branche, archive-premiere-derive."},
                ensure_ascii=False, indent=1) + "\n")
            nouvelle = False
        f = fichier_du_jour(a.archive, ligne["cle"])
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open("a", encoding="utf-8") as sortie:
            sortie.write(json.dumps(ligne, ensure_ascii=False, sort_keys=True) + "\n")
        n += 1
        print(f"{ligne['cle']} : « {ligne['historique_fr']['titre']} », {len(ligne['tirages'])} tirage(s)")
    print(n, "heure(s) enregistrée(s)")
    if n and not refus and not (Path(a.archive) / "charge").exists():      # première écriture : les traces de monde/ suivent
        refus = recopier(a.depot, a.archive)
        for r in refus:
            diagnostic(r)
    sys.exit(4 if refus else 0)


if __name__ == "__main__":
    main()
