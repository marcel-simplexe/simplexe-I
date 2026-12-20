#!/usr/bin/env python3
"""collecter.py : la collecte horaire de Simplexe I (Marcel Simplexe).

Depuis la version 1.7.0, la page ne lit plus rien hors du dépôt : elle joue le ciel et l'encyclopédie avec
quarante-huit heures de retard, à partir des fichiers que ce programme dépose chaque heure dans donnees/.

Pour chaque heure UTC achevée Y (et jusqu'à 72 heures manquées), il écrit donnees/AAAA-MM-JJ/HH.json :
- vent : les mesures du satellite actif en L1 dont l'arrivée sur Terre (instant de mesure + 1,5 million de km
  divisés par la vitesse) tombe dans [Y, Y + 1 h) : [arrivée en s depuis Y, v, n, T, Bt, By, Bz] ;
- kp : l'indice Kp estimé minute par minute dans [Y, Y + 1 h) ; quand la mesure minute de l'heure n'est plus servie
  (elle ne remonte que de quelques heures), l'indice trihoraire de la tranche qui contient Y, gardé sept jours : [0, Kp] ;
- modifs : les modifications d'articles de fr.wikipedia dans [Y, Y + 1 h) : [s depuis Y, rcid, n° de titre, Δ, drapeaux]
  (drapeaux : 1 robot, 2 création), et titres : la table des titres ;
- chef : l'article le plus modifié de l'heure et son nombre de modifications (à égalité, l'ordre alphabétique) ;
- etat : l'état du monde de cette heure (ère, charge, strates, effondrement éventuel, chute de l'heure précédente qui
  se poursuit, compte de la charge), calculé par monde.py.
Un fichier écrit n'est jamais réécrit. donnees/index.json liste les heures présentes. Les fichiers de plus de huit
jours sont retirés de la page (ils restent dans l'historique du dépôt ; l'archive garde le résumé de chaque heure, et
monde/charge/ le compte de la charge de chacune).

Un fichier d'heure sans champ « etat » n'est pas de la réédition (la première dérive, version 1.0.0 de ce programme,
n'en écrivait pas) : il est tenu pour absent et remplacé par la collecte, s'il est encore dans la fenêtre de
rattrapage. Les traces de la première dérive ne comptent jamais dans la seconde.

Si l'état du monde ne peut pas être repris sans risque (monde.MondeIncoherent : état absent alors que le monde a
existé, illisible, incohérent, origine changée après le lancement), rien n'est écrit, pas même le ménage : le
diagnostic est imprimé (et ajouté au résumé de la tâche dans GitHub Actions) et le programme s'arrête en erreur.

Usage : python3 collecter.py DOSSIER_DU_DEPOT [--depuis-heures 72]
"""
import argparse, json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from monde import Monde, MondeIncoherent, ecrire_atomique   # noqa: E402

VERSION = "1.2.0"
# Versions : 1.0.0 ; 1.1.0 : Kp trihoraire quand la mesure minute manque, état du monde (monde.py) ;
# 1.2.0 : arrêt sans rien écrire si l'état du monde ne peut pas être repris, fichiers de la première dérive tenus pour
# absents, empreinte de chaque fichier d'heure dans le livre de la charge et les justificatifs, écriture atomique.
UA = f"simplexe-i-collecte/{VERSION} (https://github.com/{os.environ.get('GITHUB_REPOSITORY', 'marcel-simplexe')}; Marcel Simplexe)"
HEURE = timedelta(hours=1)
L1_KM = 1.5e6
GARDE_JOURS = 8
SWPC = "https://services.swpc.noaa.gov/"


def lire_json(url, essais=3):
    """Toute réponse est une donnée non fiable : elle n'est employée qu'à travers les conversions ci-dessous."""
    for i in range(essais):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            if i == essais - 1:
                raise RuntimeError(f"{url[:90]} : {e}") from e
            time.sleep(5 * (i + 1))


def nombre(x):
    try:
        v = float(x)
        return v if v == v and abs(v) < 1e12 else None
    except (TypeError, ValueError):
        return None


def instant(texte):
    t = str(texte).strip().replace(" ", "T").rstrip("Z").split(".")[0]
    return datetime.fromisoformat(t).replace(tzinfo=timezone.utc)


def tableau(j):
    """Les produits « products/ » de la NOAA sont des tableaux dont la première ligne nomme les colonnes."""
    if j and isinstance(j[0], list):
        tete = j[0]
        return [dict(zip(tete, l)) for l in j[1:]]
    return [x for x in j if isinstance(x, dict)]


# ------------------------------------------------------------------ le vent, tel qu'il arrive sur Terre
def mesures_vent():
    """Satellite actif, minute par minute ; le champ magnétique est apparié à la minute."""
    vent, champ, source = [], {}, "rtsw-1m"
    try:
        for x in lire_json(SWPC + "json/rtsw/rtsw_wind_1m.json"):
            if isinstance(x, dict) and x.get("active") is True and nombre(x.get("proton_speed")) and nombre(x.get("proton_density")) is not None:
                vent.append((instant(x["time_tag"]), nombre(x["proton_speed"]), nombre(x["proton_density"]), nombre(x.get("proton_temperature"))))
        for x in lire_json(SWPC + "json/rtsw/rtsw_mag_1m.json"):
            if isinstance(x, dict) and x.get("active") is True and nombre(x.get("bz_gsm")) is not None:
                champ[instant(x["time_tag"])] = (nombre(x.get("bt")), nombre(x.get("by_gsm")), nombre(x["bz_gsm"]))
    except Exception as e:
        print("rtsw indisponible, repli sur les produits d'un jour :", e)
        source = "produits-1-jour"
        for x in tableau(lire_json(SWPC + "products/solar-wind/plasma-1-day.json")):
            if nombre(x.get("speed")) and nombre(x.get("density")) is not None:
                vent.append((instant(x["time_tag"]), nombre(x["speed"]), nombre(x["density"]), nombre(x.get("temperature"))))
        for x in tableau(lire_json(SWPC + "products/solar-wind/mag-1-day.json")):
            if nombre(x.get("bz_gsm")) is not None:
                champ[instant(x["time_tag"])] = (nombre(x.get("bt")), nombre(x.get("by_gsm")), nombre(x["bz_gsm"]))
    out = []
    for t, v, n, T in vent:
        b = champ.get(t, (None, None, None))
        out.append((t + timedelta(seconds=L1_KM / v), v, n, T, *b))
    return sorted(out), source


def serie_kp():
    """Deux séries : le Kp estimé minute par minute (quelques heures) et le Kp trihoraire (sept jours). Le second
    tient lieu du premier pour toute heure que le premier ne couvre plus : aucun orage n'est perdu quand la collecte
    est retardée, et l'effondrement, qui lit ce Kp, ne dépend pas de l'exactitude de GitHub."""
    m, t3 = [], []
    try:
        j = lire_json(SWPC + "json/planetary_k_index_1m.json")
        s = [(instant(x["time_tag"]), nombre(x.get("estimated_kp")) if nombre(x.get("estimated_kp")) is not None else nombre(x.get("kp_index")))
             for x in j if isinstance(x, dict)]
        m = sorted((t, k) for t, k in s if k is not None)
    except Exception as e:
        print("Kp minute indisponible :", e)
    try:
        j = tableau(lire_json(SWPC + "products/noaa-planetary-k-index.json"))
        s = [(instant(x["time_tag"]), nombre(x.get("Kp") if "Kp" in x else x.get("kp"))) for x in j]
        t3 = sorted((t, k) for t, k in s if k is not None)
    except Exception as e:
        print("Kp trihoraire indisponible :", e)
    return (m, t3), "kp-1m+3h"


def kp_de_l_heure(Y, kp):
    m, t3 = kp
    dans = [(t, k) for t, k in m if Y <= t < Y + HEURE]
    if dans:
        return dans, "1m"
    tranche = [(t, k) for t, k in t3 if t <= Y < t + timedelta(hours=3)]
    return ([(Y, tranche[-1][1])], "3h") if tranche else ([], "absent")


# ------------------------------------------------------------------ l'historique de fr.wikipedia
def modifications(debut):
    out, suite = [], None
    for _ in range(80):                         # 80 pages de 500 au plus : 40 000 modifications par heure
        prm = {"action": "query", "list": "recentchanges", "rcnamespace": "0", "rctype": "edit|new", "rcprop": "title|ids|sizes|flags|timestamp",
               "rclimit": "500", "rcdir": "newer", "rcstart": debut.strftime("%Y-%m-%dT%H:%M:%SZ"),
               "rcend": (debut + HEURE - timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "format": "json", "formatversion": "2"}
        if suite:
            prm["rccontinue"] = suite
        j = lire_json("https://fr.wikipedia.org/w/api.php?" + urllib.parse.urlencode(prm))
        for x in (j.get("query") or {}).get("recentchanges") or []:
            if not isinstance(x, dict) or not isinstance(x.get("title"), str) or not isinstance(x.get("rcid"), int):
                continue
            t = instant(x.get("timestamp"))
            d = int((nombre(x.get("newlen")) or 0) - (nombre(x.get("oldlen")) or 0))
            out.append((t, x["rcid"], x["title"][:300], d, (1 if x.get("bot") is True else 0) | (2 if x.get("type") == "new" or x.get("new") is True else 0)))
        suite = (j.get("continue") or {}).get("rccontinue")
        if not isinstance(suite, str):
            break
    return out


# ------------------------------------------------------------------ une heure
def heure(Y, vent, kp, sources):
    s = lambda t: round((t - Y).total_seconds(), 1)
    mods = modifications(Y)
    titres, num, compte = [], {}, {}
    lignes = []
    for t, rcid, titre, d, dr in sorted(mods, key=lambda m: (m[0], m[1])):
        if titre not in num:
            num[titre] = len(titres); titres.append(titre)
        compte[titre] = compte.get(titre, 0) + 1
        lignes.append([s(t), rcid, num[titre], d, dr])
    chef, n = "", 0
    for t, c in compte.items():
        if c > n or (c == n and t < chef):
            chef, n = t, c
    r = lambda x: None if x is None else round(x, 2)
    kph, src = kp_de_l_heure(Y, kp)
    return {"v": 1, "heure": Y.strftime("%Y-%m-%dT%H"), "sources": {**sources, "kp": src},
            "vent": [[s(t), r(v), r(n_), None if T is None else round(T), r(bt), r(by), r(bz)] for t, v, n_, T, bt, by, bz in vent if Y <= t < Y + HEURE],
            "kp": [[s(t), r(k)] for t, k in kph],
            "modifs": lignes, "titres": titres, "chef": [chef, n],
            "collecte": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "outil": f"collecter.py {VERSION}"}


def chemin(depot, Y):
    return Path(depot) / "donnees" / Y.strftime("%Y-%m-%d") / Y.strftime("%H.json")


def de_la_reedition(f):
    """Un fichier d'heure de la réédition porte le champ « etat » (éventuellement nul) ; ceux de la première dérive non."""
    try:
        return "etat" in json.loads(f.read_text(encoding="utf-8"))
    except Exception:
        return False


def diagnostic(texte):
    print("ARRÊT : " + texte, file=sys.stderr)
    resume = os.environ.get("GITHUB_STEP_SUMMARY")
    if resume:
        with open(resume, "a", encoding="utf-8") as o:
            o.write("## Collecte arrêtée : l'état du monde ne peut pas être repris\n\n" + texte + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("depot"); ap.add_argument("--depuis-heures", type=int, default=72)
    a = ap.parse_args()
    now = datetime.now(timezone.utc)
    derniere = now.replace(minute=0, second=0, microsecond=0) - HEURE          # dernière heure UTC achevée
    if now - (derniere + HEURE) < timedelta(minutes=3):                          # laisser à l'API le temps d'enregistrer la fin de l'heure
        derniere -= HEURE
    # l'état du monde est repris d'abord : s'il ne peut pas l'être, rien n'est écrit, ni heure, ni ménage
    try:
        monde = Monde(a.depot, now)
    except MondeIncoherent as e:
        diagnostic(str(e)); sys.exit(2)
    for l in monde.journal:
        print("monde :", l)
    a_faire = []
    for k in range(a.depuis_heures):
        Y = derniere - k * HEURE
        f = chemin(a.depot, Y)
        if not f.exists():
            a_faire.append(Y)
        elif not de_la_reedition(f):
            print(f"{Y:%Y-%m-%d %H} UTC : fichier d'une autre dérive, tenu pour absent et remplacé")
            a_faire.append(Y)
    if a_faire:
        try:
            vent, src_vent = mesures_vent()
        except Exception as e:
            print("vent indisponible :", e); vent, src_vent = [], "absent"
        try:
            kp, src_kp = serie_kp()
        except Exception as e:
            print("Kp indisponible :", e); kp, src_kp = ([], []), "absent"
        for Y in sorted(a_faire):
            # une heure rattrapée au-delà des 24 heures de mesures de vent est écrite sans vent : la page prend alors la
            # dernière mesure des fichiers du dépôt (24 heures rejouées au plus), à défaut le vent calme
            try:
                h = heure(Y, vent, kp, {"vent": src_vent, "kp": src_kp})
            except Exception as e:
                print(f"{Y:%Y-%m-%d %H} UTC non collectée : {e}"); continue
            h["etat"] = monde.heure(Y, h)
            f = chemin(a.depot, Y)
            texte = json.dumps(h, ensure_ascii=False, separators=(",", ":"))
            ecrire_atomique(f, texte)
            monde.fichier_ecrit(Y, f, texte.encode("utf-8"))
            print(f"{h['heure']} : {len(h['modifs'])} modifications, {len(h['vent'])} mesures de vent, {len(h['kp'])} Kp ({h['sources']['kp']}), tête « {h['chef'][0]} »")
        try:
            monde.ecrire()
        except MondeIncoherent as e:
            diagnostic(str(e)); sys.exit(2)
    # ménage et index
    racine = Path(a.depot) / "donnees"; racine.mkdir(parents=True, exist_ok=True)
    limite = (now - timedelta(days=GARDE_JOURS)).strftime("%Y-%m-%d")
    for d in sorted(racine.iterdir()):
        if d.is_dir() and d.name < limite:
            for f in d.glob("*.json"):
                f.unlink()
            d.rmdir()
    heures = sorted(f"{d.name}T{f.stem}" for d in racine.iterdir() if d.is_dir() for f in d.glob("*.json"))
    ecrire_atomique(racine / "index.json", json.dumps({"v": 1, "heures": heures}, separators=(",", ":")))
    print(len(heures), "heures dans donnees/")


if __name__ == "__main__":
    main()
