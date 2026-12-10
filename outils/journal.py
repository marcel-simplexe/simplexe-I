#!/usr/bin/env python3
"""journal.py : compose chaque jour l'édition datée de la pièce III (Journal d'exécution) de Simplexe I, la note de
fabrication qui tient la liste des éditions, et le paquet des pièces écrites que télécharge le lien de la page. Écrit par Claude (Anthropic) pour Marcel Simplexe.

Usage : python3 journal.py --archive DOSSIER --pieces DOSSIER --depot URL_BLOB_ARCHIVE [--date AAAA-MM-JJ] [--minuit] [--forcer]
       python3 journal.py --pieces DOSSIER --initial      (note et paquet, avant la première édition)
  --intervention TEXTE : l'édition est composée hors de la tâche automatique et déposée à la main ; TEXTE (LaTeX) est
             consigné dans editions/editions.json et cité dans la note de fabrication, à chaque recomposition.
  --minuit : ne compose que s'il est entre 0 h et 3 h à Paris (le planificateur lance deux fois, en UTC, pour
             couvrir l'heure d'été et l'heure d'hiver) ;
  --date   : date de l'édition (par défaut, aujourd'hui à Paris) ; l'édition couvre l'archive jusqu'à la fin de la veille.
Une édition déjà parue n'est jamais recomposée (sauf --forcer) : les éditions demeurent.

Règles de la pièce III (skill pieces-ecrites-simplexe-v001) : chaque affirmation marquée \\etabli (lisible dans un
fichier de l'archive) ou \\deduit (inférée du code et des données) ; liens vers les fichiers de preuve ; aucune
interprétation ; plan fixe ; chiffres calculés ici, jamais à la main ; échelle de la chronologie selon la durée.
La date de l'édition et la période couverte figurent dans la note de fabrication, et seulement là.
"""
import argparse, json, shutil, subprocess, sys, zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

VERSION = "1.3.0"
# Versions : 1.0.0 ; 1.1.0 : sources et méthode tiennent compte du retard de 48 h, note de fabrication complétée (origine, musique, collecte) ; 1.2.0 : paraît dès la première occasion après minuit à Paris, sans fenêtre de nuit ; 1.3.0 : --intervention consigne dans le registre et dans la note une édition composée hors de la tâche et déposée à la main.
PARIS = ZoneInfo("Europe/Paris")
OEUVRE = "Simplexe I"
PREFIXE = "simplexe-i"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


# ------------------------------------------------------------------ composition sûre
def tex(s):
    """Échappe un texte venu de l'archive (titres d'articles : non fiables) pour LaTeX. Les caractères hors de
    l'alphabet latin, absents d'EB Garamond, sont remplacés par un point médian ; l'archive garde le titre exact."""
    out = []
    for ch in str(s):
        o = ord(ch)
        if ch in "\\": out.append(r"\textbackslash{}")
        elif ch in "{}#$%&_": out.append("\\" + ch)
        elif ch == "^": out.append(r"\textasciicircum{}")
        elif ch == "~": out.append(r"\textasciitilde{}")
        elif o < 32: out.append(" ")
        elif o < 0x250 or 0x2000 <= o <= 0x206F or ch in "«»€": out.append(ch)
        else: out.append("·")
    return "".join(out)


def guillemets(s): return f"«~{tex(s)}~»"
def manque(n, ou, quoi="heure"):
    return f"aucune {quoi} ne manque {ou}" if n == 0 else f"{nb(n)} {quoi.replace('heure', 'heures') if n > 1 else quoi} manque{'nt' if n > 1 else ''} {ou}"
def nb(n): return f"{n:,}".replace(",", "\\,")
def dec(x, k=1): return "—" if x is None else f"{x:.{k}f}".replace(".", ",").replace("-", "−")


def jour_long(d):
    j = f"1\\ier{{}}" if d.day == 1 else str(d.day)
    return f"{j} {MOIS[d.month - 1]} {d.year}"


def utc(t): return datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
def hm(t): return utc(t).strftime("%H:%M")


# ------------------------------------------------------------------ lecture de l'archive
def lire_archive(dossier, jusqua):
    """Lignes de l'archive dont l'heure de tirage a commencé avant `jusqua` (UTC), sans doublon, dans l'ordre."""
    vues, lignes = set(), []
    for f in sorted(Path(dossier).glob("*/*.jsonl")):
        for n, l in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            try:
                x = json.loads(l)
                d = utc(x["debut"])
            except Exception:
                continue                     # une ligne illisible est ignorée (et comptée dans les limites)
            if d >= jusqua or x["debut"] in vues:
                continue
            vues.add(x["debut"])
            x["_fichier"] = f.relative_to(Path(dossier)).as_posix()
            lignes.append(x)
    lignes.sort(key=lambda x: x["debut"])
    return lignes


def preuve(x, texte=None):
    return f"\\preuve{{{x['_fichier']}}}{{{texte or tex(x['_fichier'])}}}"


# ------------------------------------------------------------------ calculs
def jour_paris(x): return date.fromisoformat(x["cle"].split("|")[0])   # le jour de Paris, celui de la clé des graines


def stats(lignes):
    s = {"heures": len(lignes), "tirages": sum(len(x["tirages"]) for x in lignes),
         "modifs": sum(x["historique_fr"]["modifications"] for x in lignes),
         "nuits": Counter(t["nuit"] for x in lignes for t in x["tirages"]),
         "chefs": Counter(x["historique_fr"]["titre"] for x in lignes if x["historique_fr"]["titre"])}
    kps = [x["kp"]["max"] for x in lignes if x["kp"]["max"] is not None]
    vs = [x["vent_L1"]["v_max"] for x in lignes if x.get("vent_L1")]
    bz = [x["vent_L1"]["bz_min"] for x in lignes if x.get("vent_L1") and x["vent_L1"]["bz_min"] is not None]
    s.update(kp_max=max(kps) if kps else None, kp_min=min(kps) if kps else None, v_max=max(vs) if vs else None,
             v_min=min(vs) if vs else None, bz_min=min(bz) if bz else None, sans_vent=sum(1 for x in lignes if not x.get("vent_L1")),
             sans_kp=sum(1 for x in lignes if x["kp"]["max"] is None))
    return s


def lacunes(lignes):
    """Heures de tirage absentes de l'archive entre la première et la dernière."""
    trous, plus_long, debut_trou = 0, (0, None), None
    for a, b in zip(lignes, lignes[1:]):
        ecart = int((utc(b["debut"]) - utc(a["debut"])).total_seconds() // 3600) - 1
        if ecart > 0:
            trous += ecart
            if ecart > plus_long[0]: plus_long = (ecart, a)
    return trous, plus_long


def groupes(lignes, cle):
    g = defaultdict(list)
    for x in lignes: g[cle(x)].append(x)
    return g


def ligne_tableau(etiquette, xs):
    s = stats(xs)
    return (f"{etiquette} & {s['heures']} & {nb(s['modifs'])} & {s['tirages']} & "
            f"{'—' if s['kp_max'] is None else s['kp_max']} & {dec(s['v_max'], 0)} & {dec(s['bz_min'])} \\\\\n")


# ------------------------------------------------------------------ la pièce III
ENTETE = r"""\documentclass{simplexe-piece}
\oeuvre{%(oeuvre)s}{}
\piece{%(numero)s}{%(titre)s}
\depotpreuves{%(depot)s}
\begin{document}
\pagedetitre
"""


def piece_iii(lignes, depot):
    s, (trous, (long_trou, avant_trou)) = stats(lignes), lacunes(lignes)
    epreuves = {t.get("epreuve", t["graine"] % 1000 + 1) for x in lignes for t in x["tirages"]}
    prem, dern = lignes[0], lignes[-1]
    j0, j1 = jour_paris(prem), jour_paris(dern)
    duree = (j1 - j0).days + 1
    o = [ENTETE % {"oeuvre": OEUVRE, "numero": "III", "titre": "Journal d'exécution", "depot": tex(depot)}]

    o.append(r"""\section{Sources et méthode}
Ce journal est composé à partir de l'archive que le dépôt tient heure par heure, dans la branche «~archive~» : un fichier par jour, une ligne par heure de tirage. Chaque ligne est écrite par l'enregistreur \fichier{outils/enregistrer.py}, lancé chaque heure par GitHub Actions. Elle donne l'article de la Wikipédia en français le plus modifié pendant l'heure ronde précédente, le nombre de modifications d'articles de cette heure, les classes de l'indice Kp pendant l'heure, la graine, la nuit et l'épreuve du tirage qui en découlent, et un résumé du vent solaire mesuré au point L1. Depuis la version 1.7.0 de la page, ces données sont celles de quarante-huit heures plus tôt, telles que la page les a jouées~: une ligne porte en clair l'intervalle de l'historique employé et le fichier de \fichier{donnees/} d'où il vient~; les heures et les jours cités ci-dessous sont ceux des tirages. Les journaux d'exécution de GitHub Actions s'effacent au bout de 90 jours~; seuls les fichiers de l'archive font preuve ici.

Une affirmation suivie de \emph{établi} se lit dans un fichier de l'archive, donné en lien. Une affirmation suivie de \emph{déduit} est inférée du code de la page (\fichier{index.html}) ou de l'enregistreur et des données de l'archive. Les graines et les nuits de l'archive sont calculées par \fichier{outils/simplexe.py} avec les mêmes formules que la page\deduit. Les chiffres de ce journal sont calculés par \fichier{outils/journal.py} à partir de l'archive, jamais comptés à la main. Les heures sont données en temps universel (UTC)~; le jour est celui de Paris, comme dans la clé des graines.
""")

    nuits = ", ".join(f"{guillemets(n)}~: {c}" for n, c in s["nuits"].most_common())
    o.append(f"""\\section{{Vue d'ensemble}}
L'archive commence avec l'heure de tirage ouverte le {jour_long(j0)} à {hm(prem['debut'])} et s'arrête avec celle ouverte le {jour_long(j1)} à {hm(dern['debut'])}, soit {duree} jour{'s' if duree > 1 else ''}\\etabli. Elle compte {nb(s['heures'])} heure{'s' if s['heures'] > 1 else ''} de tirage enregistrée{'s' if s['heures'] > 1 else ''} et {nb(s['tirages'])} tirage{'s' if s['tirages'] > 1 else ''}\\etabli~; {manque(trous, 'entre la première et la dernière')}\\etabli.

Pendant les heures qui ont donné ces graines, la Wikipédia en français a reçu {nb(s['modifs'])} modifications d'articles\\etabli. Les tirages ont convoqué {nb(len(epreuves))} des mille épreuves\\etabli. {len(s['chefs'])} articles différents ont été en tête d'une heure\\etabli. Les nuits tirées se répartissent ainsi~: {nuits}\\etabli.
""")
    if s["kp_max"] is not None:
        o.append(f"L'indice Kp est resté entre {s['kp_min']} et {s['kp_max']}\\etabli. ")
    if s["v_max"] is not None:
        o.append(f"La vitesse du vent solaire mesurée en L1 a varié de {dec(s['v_min'], 0)} à {dec(s['v_max'], 0)}~km/s (maximums horaires)\\etabli, et la composante Bz est descendue jusqu'à {dec(s['bz_min'])}~nT\\etabli. ")
    o.append("La page a montré chaque tirage, dans la nuit qui lui revient, à quiconque l'ouvrait pendant l'heure~; à un même instant, tous les visiteurs ont vu la même image, déformée par le vent du moment\\deduit.\n")

    # Chronologie : jour par jour (quelques semaines), mois par mois (quelques années), par année au-delà
    o.append("\\section{Chronologie}\n")
    tete = r"""{\footnotesize
\begin{longtable}{@{}L{2.6cm}C{1.1cm}C{1.8cm}C{1.2cm}C{1.1cm}C{1.6cm}C{1.4cm}@{}}
\toprule
%s & Heures & Modifications & Tirages & Kp max & Vent max (km/s) & Bz min (nT) \\
\midrule
\endhead
"""
    if duree <= 56:
        o.append("Jour par jour (jour de Paris), d'après l'archive\\etabli.\n\n" + tete % "Jour")
        for j, xs in sorted(groupes(lignes, jour_paris).items()):
            o.append(ligne_tableau(f"\\preuve{{{xs[0]['_fichier']}}}{{{jour_long(j)}}}", xs))
    else:
        par_an = groupes(lignes, lambda x: jour_paris(x).year)
        if duree <= 3 * 366:
            o.append("Une ligne par année en tête, puis mois par mois (jour de Paris), d'après l'archive\\etabli.\n\n" + tete % "Période")
            for an, xs in sorted(par_an.items()): o.append(ligne_tableau(f"\\textit{{{an}}}", xs))
            o.append("\\midrule\n")
            for (an, m), xs in sorted(groupes(lignes, lambda x: (jour_paris(x).year, jour_paris(x).month)).items()):
                o.append(ligne_tableau(f"{MOIS[m - 1]} {an}", xs))
        else:
            o.append("Année par année (jour de Paris), d'après l'archive\\etabli.\n\n" + tete % "Année")
            for an, xs in sorted(par_an.items()): o.append(ligne_tableau(str(an), xs))
    o.append("\\bottomrule\n\\end{longtable}}\n")
    o.append("Modifications~: modifications d'articles de la Wikipédia en français pendant les heures qui ont donné les graines. Vent max~: plus grand des maximums horaires. Un tiret signale une donnée absente de l'archive.\n")

    # Événements remarquables : règles fixes, aucun choix éditorial
    o.append("\\section{Événements remarquables}\n\\begin{itemize}\n")
    t0 = prem["tirages"][0]
    o.append(f"\\item Premier tirage enregistré~: le {jour_long(j0)} à {hm(t0['des'])}, graine {t0['graine']}, nuit {guillemets(t0['nuit'])}, épreuve {t0.get('epreuve', t0['graine'] % 1000 + 1)}, article de tête {guillemets(prem['historique_fr']['titre'] or '(aucun)')}\\etabli~; {preuve(prem)}.\n")
    with_kp = [x for x in lignes if x["kp"]["max"] is not None]
    if with_kp:
        x = max(with_kp, key=lambda x: (x["kp"]["max"], x["debut"]))
        o.append(f"\\item Indice Kp le plus élevé~: {x['kp']['max']}, pendant l'heure ouverte le {jour_long(jour_paris(x))} à {hm(x['debut'])}\\etabli~; {preuve(x)}.\n")
    with_v = [x for x in lignes if x.get("vent_L1")]
    if with_v:
        x = max(with_v, key=lambda x: x["vent_L1"]["v_max"])
        o.append(f"\\item Vent le plus rapide~: {dec(x['vent_L1']['v_max'], 0)}~km/s, le {jour_long(jour_paris(x))} entre {hm(x['debut'])} et {hm(x['fin'])}\\etabli~; {preuve(x)}.\n")
        bzs = [x for x in with_v if x["vent_L1"]["bz_min"] is not None]
        if bzs:
            x = min(bzs, key=lambda x: x["vent_L1"]["bz_min"])
            o.append(f"\\item Bz le plus bas~: {dec(x['vent_L1']['bz_min'])}~nT, le {jour_long(jour_paris(x))} entre {hm(x['debut'])} et {hm(x['fin'])}\\etabli. Le code de la page écarte d'autant plus les neuf blocs de la figure que Bz est bas\\deduit~; {preuve(x)}.\n")
    if s["chefs"]:
        titre, c = s["chefs"].most_common(1)[0]
        o.append(f"\\item Article le plus souvent en tête~: {guillemets(titre)}, pour {c} heure{'s' if c > 1 else ''}\\etabli.\n")
    x = max(lignes, key=lambda x: (x["historique_fr"]["modifications"], x["debut"]))
    o.append(f"\\item Heure la plus modifiée~: {nb(x['historique_fr']['modifications'])} modifications d'articles entre {hm(x['historique_fr']['de'])} et {hm(x['historique_fr']['a'])} le {jour_long(utc(x['historique_fr']['de']).date())}, en tête {guillemets(x['historique_fr']['titre'])} ({x['historique_fr']['n']} modifications)\\etabli~; {preuve(x)}.\n")
    x = max(lignes, key=lambda x: (len(x["tirages"]), x["debut"]))
    if len(x["tirages"]) > 1:
        o.append(f"\\item Heure aux tirages les plus nombreux~: {len(x['tirages'])}, l'indice Kp ayant changé de classe pendant l'heure ouverte le {jour_long(jour_paris(x))} à {hm(x['debut'])}\\etabli~; {preuve(x)}.\n")
    if long_trou:
        o.append(f"\\item Plus longue lacune de l'archive~: {long_trou} heure{'s' if long_trou > 1 else ''} sans enregistrement après l'heure ouverte le {jour_long(jour_paris(avant_trou))} à {hm(avant_trou['debut'])}\\etabli~; {preuve(avant_trou)}.\n")
    o.append("\\end{itemize}\n")

    o.append(f"""\\section{{Limites}}
\\begin{{itemize}}
\\item L'archive ne dit rien des visiteurs~: ni leur nombre, ni ce qu'ils ont vu. Que la page ait montré ces tirages se déduit de son code\\deduit.
\\item Chaque tirage commence deux minutes après l'heure ronde (UTC) et se fond dans le précédent pendant trois minutes, une fois l'historique de Wikipédia lu~: l'instant exact du passage peut différer de quelques secondes d'une page à l'autre\\deduit.
\\item Les événements du flux de Wikipédia (grains, éclats, flambettes, secousses) et les déformations continues ne sont pas archivés~; seul en reste le décompte horaire des modifications de la Wikipédia en français\\etabli.
\\item {manque(trous, "à l'archive", "heure de tirage")}~: le planificateur de GitHub Actions peut retarder ou omettre un lancement, et l'enregistreur ne rattrape que les 72 dernières heures\\deduit.
\\item {s['sans_vent']} heure{'s' if s['sans_vent'] > 1 else ''} sans résumé du vent et {s['sans_kp']} sans indice Kp\\etabli~: la NOAA ne garde qu'une journée de mesures minute par minute.
\\item Les valeurs sont celles lues au moment de l'enregistrement~; une révision ultérieure des données de la NOAA ou de l'historique de Wikipédia n'y figure pas\\deduit.
\\item Dans cette composition, les caractères hors de l'alphabet latin sont remplacés par un point médian~; l'archive garde les titres exacts\\etabli.
\\end{{itemize}}
\\end{{document}}
""")
    return "".join(o)


# ------------------------------------------------------------------ la note de fabrication
ASTERISQUE = r"\,*"


def note(editions, pieces):
    interventions = [e for e in editions if e.get("intervention")]
    execution = (r"Une fois lancé, le logiciel a tourné seul. Son créateur n'est intervenu que dans les cas consignés ici~:" + "\n\\begin{itemize}\n"
                 + "\n".join(f"\\item {e['intervention']}" for e in interventions) + "\n\\end{itemize}\n"
                 if interventions else "Une fois lancé, le logiciel a tourné seul, sans intervention de son créateur. ")
    lignes = "\n".join(f"{jour_long(date.fromisoformat(e['date']))}{ASTERISQUE if e.get('intervention') else ''} & du {jour_long(date.fromisoformat(e['de']))} au {jour_long(date.fromisoformat(e['a']))} & {e['heures']} \\\\" for e in editions)
    return (ENTETE % {"oeuvre": OEUVRE, "numero": "", "titre": "Note de fabrication", "depot": ""}) + r"""\section{Conception et production}
\subsection{La conception}
La doctrine, les concepts et les spécifications fonctionnelles et techniques sont du ressort du créateur de logiciels. Ils comprennent le procédé simplexe et la courbe de Peano qu'il traite, la carte encyclopédique où chaque article a sa place sur la courbe, le vent solaire perçu du Berry comme climat de l'image, la graine tirée chaque heure de l'article le plus modifié, l'épreuve de l'heure, prise parmi les mille épreuves du procédé tirées le 2~décembre 2026, et la mémoire de l'heure faite de leur vocabulaire de formes, l'image d'origine faite de cent tirages sur la courbe et les solides de Platon, d'où part la dérive, la musique de fond composée à partir des airs de Fadette et des mêmes flux que l'image, et la tenue d'un journal d'exécution paru chaque jour.

\subsection{L'écriture du logiciel}
Le code a été écrit par Claude (Anthropic), en conversation, à partir de ces spécifications, puis déposé par le créateur de logiciels, qui ne l'a pas écrit. Il comprend la page (\fichier{index.html}) et les mille épreuves réduites qu'elle convoque (\fichier{epreuves/}), le tirage et la fusion des cent tirages de l'origine (\fichier{outils/tirer_origine.py}, \fichier{outils/procede_composite.py}, \fichier{outils/fondre_origine.py}), le corpus musical tiré des fichiers MIDI de Fadette (\fichier{outils/corpus.py}), la collecte horaire des données jouées par la page (\fichier{outils/collecter.py}), l'enregistreur horaire (\fichier{outils/enregistrer.py}), le calcul des graines et des nuits (\fichier{outils/simplexe.py}), le compositeur du journal (\fichier{outils/journal.py}) et les deux planifications de GitHub Actions.

\subsection{Le marbre}
Le processus de conception peut avoir bénéficié de l'épreuve de la production, éprouvée sur un marbre algorithmique et génératif.

\subsection{L'exécution}
""" + execution + r"""La page s'exécute dans le navigateur de chaque visiteur~; l'enregistreur écrit chaque heure une ligne dans l'archive du dépôt~; le compositeur fait paraître chaque jour une édition du journal d'exécution.

\section{Production des textes et documentation}
""" + texte_pieces(pieces) + r"""La pièce III, journal d'exécution, est composée chaque jour, dès la première occasion après minuit heure de Paris, par le compositeur, à partir de l'archive du dépôt, sans intervention humaine""" + (r", sauf pour les éditions marquées d'un astérisque" if interventions else "") + r""". Chaque édition prolonge la précédente sans en réécrire les faits~; les éditions antérieures restent dans le dossier \fichier{pieces/editions}. """ + (r"""Elles sont parues aux dates suivantes et couvrent les périodes suivantes (jours de Paris).

{\footnotesize
\begin{longtable}{@{}L{3.4cm}L{7.0cm}C{1.6cm}@{}}
\toprule
Édition & Période couverte & Heures \\
\midrule
\endhead
""" + lignes + r"""
\bottomrule
\end{longtable}}""" + (r"""
{\footnotesize * Édition composée hors de la tâche automatique et déposée à la main par le créateur de logiciels (voir \emph{L'exécution}).\par}""" if interventions else "") if editions else "Aucune édition n'a encore paru.\n") + r"""
\end{document}
"""


def texte_pieces(pieces):
    """Ce que disent les pièces présentes dans le dossier : la pièce I n'est citée que si le créateur l'a déposée."""
    t = ""
    if (pieces / f"{PREFIXE}-I-doctrine.pdf").exists():
        t += "La pièce I, doctrine et conception, est écrite par le créateur de logiciels, sans IA. "
    if (pieces / f"{PREFIXE}-II-technique.pdf").exists():
        t += "La pièce II, caractéristiques techniques, est établie par Claude à partir de la lecture de tout le code. "
    return t + "\n\n" if t else ""


def paquet(pieces):
    """Le paquet des pièces écrites, téléchargé par le seul lien de la page : les pièces présentes, dans l'ordre."""
    noms = [f"{PREFIXE}-{n}.pdf" for n in ("I-doctrine", "II-technique", "III-journal", "note-de-fabrication")]
    cible = pieces / f"{PREFIXE}-pieces-ecrites.zip"
    with zipfile.ZipFile(cible, "w", zipfile.ZIP_DEFLATED) as z:
        for n in noms:
            if (pieces / n).exists():
                z.write(pieces / n, n)
    return [n for n in noms if (pieces / n).exists()]


# ------------------------------------------------------------------ fabrication des PDF
def compiler(tex_source, nom, travail):
    (travail / f"{nom}.tex").write_text(tex_source, encoding="utf-8")
    for _ in range(2):
        r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", f"{nom}.tex"], cwd=travail, capture_output=True, text=True)
    log = (travail / f"{nom}.log").read_text(encoding="utf-8", errors="replace")
    erreurs = [l for l in log.splitlines() if l.startswith("!")]
    if r.returncode or erreurs:
        raise RuntimeError(f"{nom} : XeLaTeX a échoué : {' | '.join(erreurs[:3]) or r.stdout[-400:]}")
    if "\\aremplir" in tex_source:
        raise RuntimeError(f"{nom} : un repère \\aremplir subsiste")
    sur = [l for l in log.splitlines() if l.startswith("Overfull") and float(l.split("(")[1].split("pt")[0]) > 3]
    if sur: print(f"{nom} : {len(sur)} débordement(s) de plus de 3 pt", file=sys.stderr)
    return travail / f"{nom}.pdf"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive"); ap.add_argument("--pieces", required=True); ap.add_argument("--depot", default="")
    ap.add_argument("--initial", action="store_true")
    ap.add_argument("--date"); ap.add_argument("--minuit", action="store_true"); ap.add_argument("--forcer", action="store_true")
    ap.add_argument("--intervention", default="")
    a = ap.parse_args()
    if a.initial:
        pieces = Path(a.pieces); travail = pieces / ".travail"
        if travail.exists(): shutil.rmtree(travail)
        travail.mkdir(); shutil.copy(Path(__file__).resolve().parent / "simplexe-piece.cls", travail); shutil.copytree(pieces / "fonts", travail / "fonts")
        nf = note([], pieces); shutil.copy(compiler(nf, "note-de-fabrication", travail), pieces / f"{PREFIXE}-note-de-fabrication.pdf")
        (pieces / "sources").mkdir(exist_ok=True); (pieces / "sources" / "note-de-fabrication.tex").write_text(nf, encoding="utf-8")
        shutil.rmtree(travail); print("paquet :", ", ".join(paquet(pieces))); return
    if not a.archive: ap.error("--archive est requis")
    maintenant = datetime.now(PARIS)
    if a.minuit and not a.forcer and maintenant.hour > 2:
        print(f"il est {maintenant:%H:%M} à Paris : pas de composition hors de la nuit"); return
    edition = date.fromisoformat(a.date) if a.date else maintenant.date()
    pieces = Path(a.pieces); (pieces / "editions").mkdir(parents=True, exist_ok=True); (pieces / "sources").mkdir(exist_ok=True)
    cible = pieces / "editions" / f"{PREFIXE}-III-journal-{edition.isoformat()}.pdf"
    if cible.exists() and not a.forcer:
        print(f"l'édition du {edition} existe déjà : elle demeure"); return
    fin = datetime.combine(edition, datetime.min.time(), PARIS).astimezone(timezone.utc)    # minuit de Paris
    lignes = lire_archive(a.archive, fin)
    if not lignes:
        print("archive vide : aucune édition"); return
    registre_f = pieces / "editions" / "editions.json"
    registre = json.loads(registre_f.read_text(encoding="utf-8")) if registre_f.exists() else []
    registre = [e for e in registre if e["date"] != edition.isoformat()]
    registre.append({"date": edition.isoformat(), "de": jour_paris(lignes[0]).isoformat(), "a": jour_paris(lignes[-1]).isoformat(),
                     "heures": len(lignes), "compositeur": f"journal.py {VERSION}",
                     **({"intervention": a.intervention} if a.intervention else {})})
    registre.sort(key=lambda e: e["date"])

    travail = pieces / ".travail"
    if travail.exists(): shutil.rmtree(travail)
    travail.mkdir()
    ici = Path(__file__).resolve().parent
    shutil.copy(ici / "simplexe-piece.cls", travail)
    polices = pieces / "fonts"
    shutil.copytree(polices, travail / "fonts")
    iii = piece_iii(lignes, a.depot)
    nf = note(registre, pieces)
    pdf_iii, pdf_note = compiler(iii, "III-journal", travail), compiler(nf, "note-de-fabrication", travail)
    shutil.copy(pdf_iii, cible)
    shutil.copy(pdf_iii, pieces / f"{PREFIXE}-III-journal.pdf")
    shutil.copy(pdf_note, pieces / f"{PREFIXE}-note-de-fabrication.pdf")
    (pieces / "sources" / "III-journal.tex").write_text(iii, encoding="utf-8")
    (pieces / "sources" / "note-de-fabrication.tex").write_text(nf, encoding="utf-8")
    registre_f.write_text(json.dumps(registre, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    shutil.rmtree(travail)
    print("paquet :", ", ".join(paquet(pieces)))
    print(f"édition du {edition} : {len(lignes)} heure(s), du {registre[-1]['de']} au {registre[-1]['a']}")


if __name__ == "__main__":
    main()
