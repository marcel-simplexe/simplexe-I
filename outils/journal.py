#!/usr/bin/env python3
"""journal.py : compose chaque jour l'édition datée de la pièce III (Journal d'exécution) de Simplexe I, la note de
fabrication qui tient la liste des éditions, et le paquet des pièces écrites que télécharge le lien de la page. Écrit par Claude (Anthropic) pour Marcel Simplexe.

Usage : python3 journal.py --archive DOSSIER --pieces DOSSIER --depot URL_BLOB_ARCHIVE [--date AAAA-MM-JJ] [--minuit] [--forcer]
       [--monde DOSSIER] [--premiere-derive DOSSIER] [--premiere-branche DOSSIER] [--editions-premiere FICHIER]
       python3 journal.py --pieces DOSSIER --initial      (note et paquet, avant la première édition)
  --intervention TEXTE : l'édition est composée hors de la tâche automatique et déposée à la main ; TEXTE (LaTeX) est
             consigné dans editions/editions.json et cité dans la note de fabrication, à chaque recomposition.
  --minuit : ne compose que s'il est entre 0 h et 3 h à Paris (le planificateur lance deux fois, en UTC, pour
             couvrir l'heure d'été et l'heure d'hiver) ;
  --date   : date de l'édition (par défaut, aujourd'hui à Paris) ; l'édition couvre l'archive jusqu'à la fin de la veille.
  --premiere-derive : l'archive heure par heure de la première dérive conservée dans archives/ (photographie
             documentaire du 19 décembre 2026) ; --premiere-branche : la branche archive-premiere-derive, si elle a pu
             être lue, qui la prolonge jusqu'à la clôture effective de la première dérive ; les lignes déjà dans la
             photographie n'y sont pas reprises.
L'archive de la réédition doit porter derive.json, avec l'origine de la page : une archive sans cette marque est celle
d'une autre dérive, et aucune édition n'est composée. Les lignes antérieures à l'origine sont écartées.
Une édition déjà parue n'est jamais recomposée (sauf --forcer) : les éditions demeurent.

Règles de la pièce III (skill pieces-ecrites-simplexe-v001) : chaque affirmation marquée \\etabli (lisible dans un
fichier de l'archive) ou \\deduit (inférée du code et des données) ; liens vers les fichiers de preuve ; aucune
interprétation ; plan fixe ; chiffres calculés ici, jamais à la main ; échelle de la chronologie selon la durée.
La date de chaque édition et la période couverte figurent dans la note de fabrication et, depuis 2.1.0, dans la
section « Événements » de la pièce III, qui consigne tous les événements de Simplexe I.
"""
import argparse, json, shutil, subprocess, sys, zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

VERSION = "2.4.0"
# Versions : 1.0.0 ; 1.1.0 : sources et méthode tiennent compte du retard de 48 h, note de fabrication complétée (origine, musique, collecte) ; 1.2.0 : paraît dès la première occasion après minuit à Paris, sans fenêtre de nuit ; 1.3.0 : --intervention consigne dans le registre et dans la note une édition composée hors de la tâche et déposée à la main ; 2.0.0 : réédition de Simplexe I, les ères et les effondrements, la première dérive et son archive ; 2.1.0 : section « Événements », registre complet de la vie du monde, de la première dérive et des éditions du journal ;
# 2.2.0 : la part du créateur, détaillée dans pieces/sources/conception-createur.tex, insérée dans la note ; « Le marbre » devient « Avertissement » ;
# 2.3.0 : la première dérive est lue dans le dossier archives du dépôt (fichiers zip), et non plus dans un dépôt archivé à part ;
# 2.4.0 : archive de la réédition reconnue par derive.json et commencée à l'origine, première dérive prolongée par la branche
# archive-premiere-derive (photographie documentaire et clôture effective distinguées), éditions de la première dérive
# écartées du registre, justificatifs des effondrements et fiches des origines cités, chute poursuivie dans l'heure suivante.
PARIS = ZoneInfo("Europe/Paris")
OEUVRE = "Simplexe I"
PREFIXE = "simplexe-i"
# la première dérive, avant la réédition : son dépôt est conservé tel quel, avec ses tirages et son journal
# la première dérive est conservée dans le dossier archives du dépôt, en cinq fichiers zip ; ses preuves renvoient au premier,
# qui contient son archive heure par heure (dossier branche-archive) et le registre de ses éditions
PREMIERE_DERIVE = {"depuis": date(2026, 12, 7), "origine": "2026-12-07T11:00:00Z", "depot": "https://github.com/marcel-simplexe/simplexe-i/tree/main/archives"}
PREMIERE_ZIP = "https://github.com/marcel-simplexe/simplexe-i/blob/main/archives/simplexe-i-premiere-derive-1.zip"
PREMIERE_PREUVES = PREMIERE_ZIP
PREMIERE_BRANCHE = "archive-premiere-derive"
SEUIL_ORAGE = 14 / 3          # un orage : Kp de 5− au moins (le plancher du Kp exigé)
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
    for f in sorted(Path(dossier).glob("[0-9][0-9][0-9][0-9]/*.jsonl")):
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


def lire_premiere(photo, branche, jusqua, url_branche):
    """La première dérive : la photographie documentaire (zip), prolongée par sa branche, sans doublon. Rend (lignes,
    dernière ligne de la photographie, branche lue ?)."""
    lignes = lire_archive(photo, jusqua) if photo and Path(photo).is_dir() else []
    for x in lignes: x["_base"] = PREMIERE_PREUVES
    fin_photo = lignes[-1]["debut"] if lignes else None
    lue = bool(branche and Path(branche).is_dir() and any(Path(branche).glob("[0-9][0-9][0-9][0-9]/*.jsonl")))
    if lue:
        vues = {x["debut"] for x in lignes}
        for x in lire_archive(branche, jusqua):
            if x["debut"] not in vues:
                x["_branche"] = url_branche; lignes.append(x)
        lignes.sort(key=lambda x: x["debut"])
    return lignes, fin_photo, lue


def preuve(x, texte=None):
    if x.get("_branche"):         # une ligne de la branche archive-premiere-derive, hors de la photographie
        return f"\\href{{{x['_branche'] + x['_fichier']}}}{{{texte or tex(x['_fichier'])}}}"
    if x.get("_base"):            # une ligne de l'archive de la première dérive : lien vers le fichier zip qui la contient
        return f"\\href{{{x['_base']}}}{{{texte or tex('branche-archive/' + x['_fichier'])}}}"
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


# ------------------------------------------------------------------ les ères
def chutes(lignes):
    return [x for x in lignes if (x.get("monde") or {}).get("chute")]


def eres(lignes):
    """Le monde : l'ère en cours, sa charge, et le tableau des ères closes s'il y en a."""
    avec = [x for x in lignes if x.get("monde")]
    if not avec:
        return "\n"
    m, ch = avec[-1]["monde"], chutes(lignes)
    t = (f"\n À la dernière heure de l'archive, le monde en était à sa {m['ere'] + 1}\\textsuperscript{{e}} ère, avec une charge de {dec(m['charge'], 2)}"
         + (f" et un Kp exigé de {dec(m['kp_exige'], 2)}" if m.get("kp_exige") is not None else ", sous le seuil de maturité")
         + f"\\etabli~; {'aucun effondrement n’a eu lieu' if not ch else str(len(ch)) + ' effondrement' + ('s ont' if len(ch) > 1 else ' a') + ' eu lieu'} dans la période\\etabli.\n")
    t = t.replace("1\\textsuperscript{e}", "1\\textsuperscript{re}")
    if ch:
        t += ("\n{\\footnotesize\n\\begin{longtable}{@{}C{0.8cm}L{3.9cm}C{1.1cm}C{1.3cm}C{1.3cm}C{2.0cm}@{}}\n\\toprule\n"
              "N\\textsuperscript{o} & Effondrement (vu) & Kp & Kp exigé & Charge & Ère close (j) \\\\\n\\midrule\n\\endhead\n")
        for x in ch:
            c = x["monde"]["chute"]; vu = datetime.fromtimestamp(c["t"] / 1000, timezone.utc) + timedelta(hours=48)
            t += f"{x['monde']['n'] + 1} & {preuve(x, jour_long(vu.astimezone(PARIS).date()) + ' à ' + vu.strftime('%H:%M'))} & {dec(c['kp'], 2)} & {dec(c['exige'], 2)} & {dec(c['charge'], 2)} & {dec((c['t'] - x['monde']['debut']) / 864e5, 0) if x['monde'].get('debut') else '—'} \\\\\n"
        t += "\\bottomrule\n\\end{longtable}}\n"
    return t


# ------------------------------------------------------------------ les événements
# Tous les événements, par des règles fixes, sans choix éditorial. Chacun a un instant (UTC), un texte et sa marque,
# établi ou déduit. Trois familles : la vie du monde (lancement, ères, maturité, saturation, orages, effondrements,
# origines rendues), la première dérive (d'après son archive et le registre de ses éditions), les éditions du journal.
def quand(t):
    t = t.astimezone(timezone.utc)
    return f"{t.day if t.day > 1 else '1' + chr(92) + 'ier{}'} {MOIS[t.month - 1]} {t.year}, {t:%H:%M}"


def orages(lignes, valeur):
    """Les heures dont le Kp atteint le seuil, réunies en orages (au plus trois heures d'interruption)."""
    o, cur = [], None
    for x in lignes:
        k = valeur(x)
        if k is None or k < SEUIL_ORAGE - 1e-9:
            continue
        d = utc(x["debut"])
        if cur and (d - utc(cur[-1]["debut"])).total_seconds() <= 4 * 3600:
            cur.append(x)
        else:
            cur = [x]; o.append(cur)
    return o


def faits_archive(lignes, premiere, fin_photo=None, branche_lue=False):
    """Les événements que l'archive établit : premier et dernier tirage, records, orages, plus longue lacune."""
    E = []
    def ev(x, texte, t=None): E.append((t or utc(x["debut"]), texte))
    prem, dern = lignes[0], lignes[-1]
    t0 = prem["tirages"][0]
    ev(prem, f"Premier tirage enregistré~: graine {t0['graine']}, nuit {guillemets(t0['nuit'])}, épreuve {t0.get('epreuve', t0['graine'] % 1000 + 1)}, article de tête {guillemets(prem['historique_fr']['titre'] or '(aucun)')}\\etabli~; {preuve(prem)}.", utc(t0["des"]))
    with_kp = [x for x in lignes if x["kp"]["max"] is not None]
    if with_kp:
        x = max(with_kp, key=lambda x: (x["kp"]["max"], x["debut"]))
        ev(x, f"Classe de Kp la plus élevée de la période~: {x['kp']['max']}\\etabli~; {preuve(x)}.")
    with_v = [x for x in lignes if x.get("vent_L1")]
    if with_v:
        x = max(with_v, key=lambda x: x["vent_L1"]["v_max"])
        ev(x, f"Vent le plus rapide de la période~: {dec(x['vent_L1']['v_max'], 0)}~km/s\\etabli~; {preuve(x)}.")
        bzs = [x for x in with_v if x["vent_L1"]["bz_min"] is not None]
        if bzs:
            x = min(bzs, key=lambda x: x["vent_L1"]["bz_min"])
            ev(x, f"Bz le plus bas de la période~: {dec(x['vent_L1']['bz_min'])}~nT~; le code de la page écarte d'autant plus les blocs de la figure que Bz est bas\\deduit~; {preuve(x)}.")
    x = max(lignes, key=lambda x: (x["historique_fr"]["modifications"], x["debut"]))
    ev(x, f"Heure la plus modifiée de la période~: {nb(x['historique_fr']['modifications'])} modifications d'articles, en tête {guillemets(x['historique_fr']['titre'])} ({x['historique_fr']['n']})\\etabli~; {preuve(x)}.")
    x = max(lignes, key=lambda x: (len(x["tirages"]), x["debut"]))
    if len(x["tirages"]) > 1:
        ev(x, f"Heure aux tirages les plus nombreux~: {len(x['tirages'])}, la classe de Kp ayant changé pendant l'heure\\etabli~; {preuve(x)}.")
    trous, (long_trou, avant) = lacunes(lignes)
    if long_trou:
        ev(avant, f"Plus longue lacune de l'archive~: {long_trou} heure{'s' if long_trou > 1 else ''} sans enregistrement après cette heure\\etabli~; {preuve(avant)}.")
    if premiere:
        for g in orages(lignes, lambda x: x["kp"]["max"]):
            k = max(x["kp"]["max"] for x in g)
            ev(g[0], f"Orage géomagnétique~: classe de Kp {k} au plus, sur {len(g)} heure{'s' if len(g) > 1 else ''}~; la première dérive n'avait pas de règle d'effondrement\\etabli~; {preuve(g[0])}.")
        photo = next((x for x in lignes if x["debut"] == fin_photo), None)
        if photo is not None:
            ev(photo, f"Fin de la photographie documentaire de la première dérive~: le dépôt conservé dans le dossier \\fichier{{archives}} de la réédition, en cinq fichiers zip, s'arrête à ce tirage\\etabli~; {preuve(photo)}.", utc(photo["tirages"][-1]["des"]))
        if branche_lue and dern is not photo:
            ev(dern, f"Dernier tirage enregistré de la première dérive, d'après sa branche \\fichier{{{PREMIERE_BRANCHE}}}~: clôture effective de son archive, après la photographie documentaire\\etabli~; {preuve(dern)}.", utc(dern["tirages"][-1]["des"]))
        elif branche_lue:
            ev(dern, "Dernier tirage enregistré de la première dérive~: sa branche \\fichier{" + PREMIERE_BRANCHE + "} ne va pas au-delà de la photographie documentaire\\etabli.", utc(dern["tirages"][-1]["des"]))
    return E


def faits_monde(lignes, monde):
    """La vie du monde de la réédition : lancement, ères, maturité, saturation, orages, effondrements, origines."""
    E = []
    avec = [x for x in lignes if x.get("monde")]
    try:
        etat = json.loads((monde / "etat.json").read_text(encoding="utf-8"))
        origine = datetime.fromtimestamp(etat["origine_donnees"] / 1000, timezone.utc) + timedelta(hours=48)
    except Exception:
        origine = None
    fin = utc(lignes[-1]["fin"])
    if origine and origine <= fin:
        E.append((origine, "Lancement de la réédition~: la dérive part de l'image d'origine, fusion des cent tirages, et la première ère commence~; aucun effondrement n'est possible avant un an\\deduit."))
    try:
        reg = {x["numero"]: x for x in json.loads((monde / "effondrements.json").read_text(encoding="utf-8"))["effondrements"]}
    except Exception:
        reg = {}
    try:
        rendues = json.loads((monde / "origines.json").read_text(encoding="utf-8"))["origines"]
    except Exception:
        rendues = []
    vues_m, vues_s = set(), set()
    for x in avec:
        m = x["monde"]
        if m["charge"] >= 1 and m["ere"] not in vues_m:
            vues_m.add(m["ere"])
            E.append((utc(x["debut"]), f"Maturité~: la charge de l'ère {m['ere'] + 1} atteint {dec(m['charge'], 2)}~; un effondrement devient possible, pour un Kp exigé de {dec(m.get('kp_exige'), 2)}\\etabli~; {preuve(x)}."))
        if m["charge"] >= 2 and m["ere"] not in vues_s:
            vues_s.add(m["ere"])
            E.append((utc(x["debut"]), f"Saturation~: la charge de l'ère {m['ere'] + 1} atteint {dec(m['charge'], 2)}~; le Kp exigé est au plancher, 4,67\\etabli~; {preuve(x)}."))
    for g in orages(avec, lambda x: x["monde"].get("kp_max_heure")):
        k = max(x["monde"]["kp_max_heure"] for x in g)
        tombe = [x for x in g if x["monde"].get("chute")]
        m = g[0]["monde"]
        if tombe:
            suite = "il abat le monde (voir l'effondrement)"
        elif m["charge"] < 1:
            suite = f"le monde n'était pas mûr (charge {dec(m['charge'], 2)})~: rien n'est tombé"
        else:
            suite = f"sous le Kp exigé ({dec(min(x['monde']['kp_exige'] for x in g if x['monde'].get('kp_exige') is not None), 2)} au plus bas)~: rien n'est tombé"
        E.append((utc(g[0]["debut"]), f"Orage géomagnétique~: Kp de {dec(k, 2)} au plus, sur {len(g)} heure{'s' if len(g) > 1 else ''}~; {suite}\\etabli~; {preuve(g[0])}."))
    for x in chutes(lignes):
        c, m = x["monde"]["chute"], x["monde"]
        num = m["n"] + 1; r = reg.get(num, {})
        vu = datetime.fromtimestamp(c["t"] / 1000, timezone.utc) + timedelta(hours=48)
        just = f"justificatifs/effondrement-{num:02d}.json"
        texte = (f"Effondrement {num}~: Kp de {dec(c['kp'], 2)} pour un Kp exigé de {dec(c['exige'], 2)}, à une charge de {dec(c['charge'], 2)}\\etabli~; justificatif {preuve({'_fichier': just})}, que \\fichier{{outils/verifier_effondrement.py}} refait sans le programme qui a décidé\\etabli. "
                 f"La pesanteur revient~; la chute dure quatre minutes et clôt l'ère {m['ere'] + 1}"
                 + (f", longue de {dec(r['duree_ere_j'], 0)} jours" if r.get("duree_ere_j") is not None else "")
                 + (f"~; une strate de {dec(100 * r['epaisseur'], 1)} \\% du côté du carré se dépose, aux couleurs de la nuit {guillemets(r['nuit'])}" if r.get("epaisseur") else "")
                 + (f"~; la pesanteur résiduelle passe à {dec(r['pesanteur_apres'], 2)}" if r.get("pesanteur_apres") is not None else "")
                 + f"\\etabli~; {preuve(x)}.")
        E.append((vu, texte))
        E.append((vu + timedelta(seconds=240), f"Début de l'ère {m['ere'] + 2}~: l'image du monde au moment de la chute en devient l'origine, et la charge repart de zéro\\deduit."))
    for o in rendues:
        try:
            t = datetime.fromisoformat(o["rendue"].replace("Z", "+00:00"))
        except Exception:
            continue
        if t <= fin:
            fiche = f"origines/ere-{o['ere']:02d}.json" if isinstance(o.get("ere"), int) else None
            E.append((t, f"Origine rendue~: l'image de l'effondrement {o.get('effondrement', o.get('numero'))} est déposée dans \\fichier{{{o['fichier']}}}"
                      + (f", empreinte SHA-256 \\texttt{{{o['sha256'][:16]}}}\\ldots, photographiée à l'instant visé {tex(o.get('instant_photographie', '—'))}" if o.get("sha256") else "")
                      + "\\etabli" + (f"~; fiche {preuve({'_fichier': fiche})}" if fiche else "") + "."))
    return E


def faits_editions(editions, premiere=False):
    E = []
    for e in editions:
        try:
            d = datetime.combine(date.fromisoformat(e["date"]), datetime.min.time(), PARIS)
        except Exception:
            continue
        de, a = date.fromisoformat(e["de"]), date.fromisoformat(e["a"])
        E.append((d.astimezone(timezone.utc), f"Édition du journal datée du {jour_long(d.date())} (minuit à Paris), couvrant du {jour_long(de)} au {jour_long(a)} ({e.get('heures', '—')} heures)"
                  + ("~; composée hors de la tâche automatique et déposée à la main par le créateur de logiciels" if e.get("intervention") else "")
                  + ("\\etabli." if not premiere else "\\etabli, d'après le registre de ses éditions.")))
    return E


def table_evenements(E):
    t = ("{\\footnotesize\n\\begin{longtable}{@{}L{2.7cm}L{10.6cm}@{}}\n\\toprule\nInstant (UTC) & Événement \\\\\n\\midrule\n\\endhead\n")
    for tt, texte in sorted(E, key=lambda e: e[0]):
        t += f"{quand(tt)} & {texte} \\\\\n"
    return t + "\\bottomrule\n\\end{longtable}}\n"


def section_evenements(lignes, editions, monde, premiere, editions_premiere, fin_photo=None, branche_lue=False):
    o = ["\\section{Événements}\nTous les événements consignés par le dépôt, dans l'ordre, selon des règles fixes et sans choix éditorial~: la vie du monde (lancement, ères, maturité, saturation, orages de Kp 5− ou plus, effondrements, origines rendues), les records de la période, les éditions du journal, et la première dérive d'après sa propre archive.\n"]
    if premiere:
        o.append("\\subsection{La première dérive}\n")
        E = [(utc(PREMIERE_DERIVE["origine"]), "Lancement de la première dérive~: la dérive part de l'image d'origine, fusion des cent tirages\\deduit.")]
        E += faits_archive(premiere, True, fin_photo, branche_lue) + faits_editions(editions_premiere, True)
        o.append(table_evenements(E))
    o.append("\\subsection{La réédition}\n\\nopagebreak\n" if premiere else "")
    o.append(table_evenements(faits_archive(lignes, False) + faits_monde(lignes, monde) + faits_editions(editions)))
    return "".join(o)


# ------------------------------------------------------------------ la pièce III
ENTETE = r"""\documentclass{simplexe-piece}
\oeuvre{%(oeuvre)s}{}
\piece{%(numero)s}{%(titre)s}
\depotpreuves{%(depot)s}
\begin{document}
\pagedetitre
"""


def piece_iii(lignes, depot, editions=(), monde=Path("monde"), premiere=(), editions_premiere=(), fin_photo=None, branche_lue=False):
    s, (trous, (long_trou, avant_trou)) = stats(lignes), lacunes(lignes)
    epreuves = {t.get("epreuve", t["graine"] % 1000 + 1) for x in lignes for t in x["tirages"]}
    prem, dern = lignes[0], lignes[-1]
    j0, j1 = jour_paris(prem), jour_paris(dern)
    duree = (j1 - j0).days + 1
    o = [ENTETE % {"oeuvre": OEUVRE, "numero": "III", "titre": "Journal d'exécution", "depot": tex(depot)}]

    o.append(r"""\section{Sources et méthode}
Ce journal est composé à partir de l'archive que le dépôt tient heure par heure, dans la branche «~archive~» : un fichier par jour, une ligne par heure de tirage. Chaque ligne est écrite par l'enregistreur \fichier{outils/enregistrer.py}, lancé chaque heure par GitHub Actions. Elle donne l'article de la Wikipédia en français le plus modifié pendant l'heure ronde précédente, le nombre de modifications d'articles de cette heure, les classes de l'indice Kp pendant l'heure, la graine, la nuit et l'épreuve du tirage qui en découlent, et un résumé du vent solaire mesuré au point L1. Depuis la version 1.7.0 de la page, ces données sont celles de quarante-huit heures plus tôt, telles que la page les a jouées~: une ligne porte en clair l'intervalle de l'historique employé et le fichier de \fichier{donnees/} d'où il vient~; les heures et les jours cités ci-dessous sont ceux des tirages. Les journaux d'exécution de GitHub Actions s'effacent au bout de 90 jours~; seuls les fichiers de l'archive font preuve ici.

Une affirmation suivie de \emph{établi} se lit dans un fichier de l'archive, donné en lien. Une affirmation suivie de \emph{déduit} est inférée du code de la page (\fichier{index.html}) ou de l'enregistreur et des données de l'archive. Les graines et les nuits de l'archive sont calculées par \fichier{outils/simplexe.py} avec les mêmes formules que la page\deduit. Les chiffres de ce journal sont calculés par \fichier{outils/journal.py} à partir de l'archive, jamais comptés à la main. Les heures sont données en temps universel (UTC)~; le jour est celui de Paris, comme dans la clé des graines.

Chaque ligne porte aussi l'état du monde de l'heure rejouée, tel que la collecte l'a calculé et écrit dans \fichier{donnees/}~: l'ère, la charge, le Kp exigé, le compte de la charge de l'heure et, s'il y a lieu, l'effondrement, ou la chute de l'heure précédente qui se poursuit. Le registre des effondrements est tenu dans \fichier{monde/effondrements.json}, sur la branche principale. Chaque effondrement a son justificatif (\fichier{justificatifs/}), et la charge son livre, une ligne par heure (\fichier{charge/})~: la collecte les écrit dans \fichier{monde/}, l'enregistreur les recopie dans la branche «~archive~», où ils restent quand les fichiers de \fichier{donnees/} ont été retirés~; \fichier{outils/verifier_effondrement.py} refait la décision à partir d'eux seuls. Chaque origine d'ère rendue a sa fiche (\fichier{origines/})~: empreintes, instants, versions. L'archive de la réédition commence avec le premier tirage ouvert à l'origine du logiciel et porte à sa racine \fichier{derive.json}, qui la distingue de celle de la première dérive.

Ce journal est celui de la réédition. Une première dérive de Simplexe I a tourné à partir du """ + jour_long(PREMIERE_DERIVE["depuis"]) + r""", jusqu'à la réédition~; elle n'avait pas de règle d'effondrement. Son dépôt est conservé tel quel, avec ses tirages, son archive et son journal, dans le dossier \fichier{archives} du dépôt de la réédition (\url{""" + PREMIERE_DERIVE["depot"] + r"""}), en cinq fichiers zip~: c'est une photographie documentaire, prise le 19~décembre 2026~; seul le nom inscrit sur ses pièces écrites en a été retiré, à la demande du créateur de logiciels. Son archive heure par heure a continué jusqu'à la clôture de la première dérive, dans la branche \fichier{""" + PREMIERE_BRANCHE + r"""} du même dépôt~; les deux périodes ont chacune leur sous-section dans les événements, et aucune trace de la première dérive n'entre dans les chiffres de la réédition.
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
    o.append(eres(lignes))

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

    o.append(section_evenements(lignes, editions, monde, premiere, editions_premiere, fin_photo, branche_lue))

    o.append(f"""\\section{{Limites}}
\\begin{{itemize}}
\\item L'archive ne dit rien des visiteurs~: ni leur nombre, ni ce qu'ils ont vu. Que la page ait montré ces tirages se déduit de son code\\deduit.
\\item Chaque tirage commence deux minutes après l'heure ronde (UTC) et se fond dans le précédent pendant trois minutes, une fois l'historique de Wikipédia lu~: l'instant exact du passage peut différer de quelques secondes d'une page à l'autre\\deduit.
\\item Les événements du flux de Wikipédia (grains, éclats, flambettes, secousses) et les déformations continues ne sont pas archivés~; seul en reste le décompte horaire des modifications de la Wikipédia en français\\etabli.
\\item {manque(trous, "à l'archive", "heure de tirage")}~: le planificateur de GitHub Actions peut retarder ou omettre un lancement, et l'enregistreur ne rattrape que les 72 dernières heures\\deduit.
\\item {s['sans_vent']} heure{'s' if s['sans_vent'] > 1 else ''} sans résumé du vent et {s['sans_kp']} sans indice Kp\\etabli~: la NOAA ne garde que quelques heures de Kp et une journée de vent minute par minute~; la collecte prend alors le Kp trihoraire, gardé sept jours\\deduit.
\\item Les orages de la première dérive sont repérés par la classe de Kp (partie entière) que gardait son archive~; ceux de la réédition, par le Kp de l'heure rejouée, en tiers\\deduit. """ + ("" if premiere else "L'archive de la première dérive n'a pas pu être lue lors de cette composition~; ses événements n'y figurent pas\\etabli. ") + ("" if not premiere or branche_lue else f"La branche \\fichier{{{PREMIERE_BRANCHE}}} n'a pas pu être lue lors de cette composition~: les événements de la première dérive s'arrêtent à la photographie documentaire, et sa clôture effective n'y figure pas\\etabli. ") + f"""
\\item Les éditions du journal de la première dérive parues après la photographie documentaire ne sont pas dans les fichiers zip~; elles demeurent dans l'historique Git de la branche principale\\deduit.
\\item Les valeurs sont celles lues au moment de l'enregistrement~; une révision ultérieure des données de la NOAA ou de l'historique de Wikipédia n'y figure pas\\deduit.
\\item Dans cette composition, les caractères hors de l'alphabet latin sont remplacés par un point médian~; l'archive garde les titres exacts\\etabli.
\\end{{itemize}}
\\end{{document}}
""")
    return "".join(o)


# ------------------------------------------------------------------ la note de fabrication
ASTERISQUE = r"\,*"


def conception_createur(pieces):
    """La part du créateur, écrite dans pieces/sources/conception-createur.tex et corrigée par lui seul."""
    f = Path(pieces) / "sources" / "conception-createur.tex"
    try:
        return "\n".join(l for l in f.read_text(encoding="utf-8").splitlines() if not l.startswith("%")) + "\n"
    except Exception:
        return ""


def note(editions, pieces):
    interventions = [e for e in editions if e.get("intervention")]
    execution = (r"Une fois lancé, le logiciel a tourné seul. Son créateur n'est intervenu que dans les cas consignés ici~:" + "\n\\begin{itemize}\n"
                 + "\n".join(f"\\item {e['intervention']}" for e in interventions) + "\n\\end{itemize}\n"
                 if interventions else "Une fois lancé, le logiciel a tourné seul, sans intervention de son créateur. ")
    lignes = "\n".join(f"{jour_long(date.fromisoformat(e['date']))}{ASTERISQUE if e.get('intervention') else ''} & du {jour_long(date.fromisoformat(e['de']))} au {jour_long(date.fromisoformat(e['a']))} & {e['heures']} \\\\" for e in editions)
    return (ENTETE % {"oeuvre": OEUVRE, "numero": "", "titre": "Note de fabrication", "depot": ""}) + r"""\section{Conception et production}
\subsection{La conception}
La doctrine, les concepts et les spécifications fonctionnelles et techniques sont du ressort du créateur de logiciels. Ils comprennent le procédé simplexe et la courbe de Peano qu'il traite, la carte encyclopédique où chaque article a sa place sur la courbe, le vent solaire perçu du Berry comme climat de l'image, la graine tirée chaque heure de l'article le plus modifié, l'épreuve de l'heure, prise parmi les mille épreuves du procédé tirées le 2~décembre 2026, et la mémoire de l'heure faite de leur vocabulaire de formes, l'image d'origine faite de cent tirages sur la courbe et les solides de Platon, d'où part la dérive, la musique de fond composée à partir des airs de Fadette et des mêmes flux que l'image, la tenue d'un journal d'exécution paru chaque jour, et la règle d'effondrement de la réédition~: deux horloges, la charge qui monte avec l'âge de l'ère et l'activité de Wikipédia, le Kp exigé qui baisse quand elle monte, la chute où la pesanteur revient, la strate qu'elle laisse, la pesanteur résiduelle et l'origine de chaque ère, prise dans l'image du monde au moment de la chute~; les seuils et les lois de cette règle ont été fixés par le créateur de logiciels avant le lancement, au vu d'une simulation sur le Kp historique.

""" + conception_createur(pieces) + r"""
\subsection{L'écriture du logiciel}
Le code a été écrit par Claude (Anthropic), en conversation, à partir de ces spécifications, puis déposé par le créateur de logiciels, qui ne l'a pas écrit. Il comprend la page (\fichier{index.html}) et les mille épreuves réduites qu'elle convoque (\fichier{epreuves/}), le tirage et la fusion des cent tirages de l'origine (\fichier{outils/tirer_origine.py}, \fichier{outils/procede_composite.py}, \fichier{outils/fondre_origine.py}), le corpus musical tiré des fichiers MIDI de Fadette (\fichier{outils/corpus.py}), la collecte horaire des données jouées par la page (\fichier{outils/collecter.py}), le calcul de l'état du monde, le registre des effondrements, leurs justificatifs et le livre de la charge (\fichier{outils/monde.py}), la vérification indépendante d'un effondrement (\fichier{outils/verifier_effondrement.py}), le rendu et le contrôle de l'origine d'une ère (\fichier{outils/rendre_origine.py}), la simulation de la règle (\fichier{outils/simulation/}), l'enregistreur horaire (\fichier{outils/enregistrer.py}), le calcul des graines et des nuits (\fichier{outils/simplexe.py}), le compositeur du journal (\fichier{outils/journal.py}) et les trois planifications de GitHub Actions.

\subsection{Avertissement}
Le processus de conception peut avoir bénéficié de l'épreuve de la production, éprouvée sur un marbre algorithmique et génératif.

\subsection{L'exécution}
Simplexe I a été réédité~: une première dérive, sans règle d'effondrement, a tourné à partir du """ + jour_long(PREMIERE_DERIVE["depuis"]) + r"""~; son dépôt est conservé tel quel, sans correction, dans le dossier \fichier{archives} du dépôt de la réédition (\url{""" + PREMIERE_DERIVE["depot"] + r"""}), en cinq fichiers zip, photographie documentaire prise le 19~décembre 2026. Une seule modification y a été faite, à la demande du créateur de logiciels, pour que les pièces ne soient pas signées~: le nom inscrit en tête de la page de titre de ses pièces écrites et le champ auteur de leurs métadonnées ont été retirés~; la mise en page et le reste du texte sont inchangés. Son archive heure par heure, qui a continué jusqu'à sa clôture, est gardée dans la branche \fichier{""" + PREMIERE_BRANCHE + r"""} du même dépôt. La réédition est un nouveau lancement, dans le même dépôt, avec sa propre origine et sa propre archive.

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
    ap.add_argument("--monde", default="", help="dossier monde/ de la branche principale (état, registres)")
    ap.add_argument("--premiere-derive", default="", help="archive heure par heure de la première dérive (dossier branche-archive de archives/simplexe-i-premiere-derive-1.zip)")
    ap.add_argument("--editions-premiere", default="", help="registre des éditions de la première dérive (editions.json)")
    ap.add_argument("--premiere-branche", default="", help="la branche archive-premiere-derive, si elle a pu être lue")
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
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from monde import origine_de
    origine = origine_de(pieces.parent)
    # l'archive de la réédition porte derive.json, avec l'origine de la page ; sinon c'est celle d'une autre dérive
    marque = Path(a.archive) / "derive.json"
    if any(Path(a.archive).glob("[0-9][0-9][0-9][0-9]/*.jsonl")):
        try:
            d = json.loads(marque.read_text(encoding="utf-8"))
        except Exception:
            d = None
        if not d or d.get("origine") != origine.strftime("%Y-%m-%dT%H:%M:%SZ"):
            print("ARRÊT : la branche « archive » n'est pas celle de la réédition (derive.json absent ou d'une autre origine) : "
                  "aucune édition. La branche de la première dérive doit s'appeler archive-premiere-derive.", file=sys.stderr)
            sys.exit(3)
    lignes = [x for x in lire_archive(a.archive, fin) if utc(x["debut"]) >= origine]
    if not lignes:
        print("archive vide : aucune édition"); return
    registre_f = pieces / "editions" / "editions.json"
    registre = json.loads(registre_f.read_text(encoding="utf-8")) if registre_f.exists() else []
    etrangeres = [e for e in registre if e.get("date", "") < origine.astimezone(PARIS).date().isoformat()]
    if etrangeres:                       # des éditions de la première dérive restées dans le dossier : elles ne sont pas de la réédition
        print(f"{len(etrangeres)} édition(s) antérieure(s) à l'origine écartée(s) du registre : elles sont de la première dérive", file=sys.stderr)
        registre = [e for e in registre if e not in etrangeres]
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
    monde = Path(a.monde) if a.monde else pieces.parent / "monde"
    url_branche = a.depot.replace("/blob/archive/", f"/blob/{PREMIERE_BRANCHE}/") if "/blob/archive/" in a.depot else ""
    premiere, fin_photo, branche_lue = lire_premiere(a.premiere_derive, a.premiere_branche, fin, url_branche)
    try:
        editions_premiere = json.loads(Path(a.editions_premiere).read_text(encoding="utf-8")) if a.editions_premiere else []
    except Exception:
        editions_premiere = []
    iii = piece_iii(lignes, a.depot, registre, monde, premiere, editions_premiere, fin_photo, branche_lue)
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
