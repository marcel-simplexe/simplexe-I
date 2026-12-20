#!/usr/bin/env python3
"""monde.py : l'état du monde de Simplexe I (Marcel Simplexe) : ère, charge, strates, effondrements.

Appelé par collecter.py pour chaque heure qu'il dépose dans donnees/, dans l'ordre des heures. Il avance l'état
d'une heure et l'écrit dans le fichier de l'heure (champ « etat »), où la page le lit : la charge est ainsi la même
pour tous les visiteurs et se reconstruit à partir du dépôt. Rien n'est calculé dans le navigateur.

La règle (fixée par le créateur de logiciels avant le lancement, identique à REGLE dans index.html) :
- la charge de l'ère monte chaque heure de a / L, où a est le nombre de modifications de Wikipédia de l'heure divisé
  par A_REF (borné à 3) et L la durée de référence de l'ère, en heures ; une heure manquante compte pour a = 1 ;
- maturité à une charge de 1, saturation à S ; le Kp exigé vaut KP_MAX à la maturité et baisse jusqu'à KP_MIN à la
  saturation, selon une courbe en puissance P ; il ne descend jamais sous KP_MIN ;
- aucun effondrement avant AGE_MIN_J jours d'âge du logiciel, ni avant que l'ère ait duré autant que la précédente ;
- l'effondrement a lieu au premier relevé de Kp de l'heure qui atteint le Kp exigé ; la chute dure CHUTE_S secondes,
  puis l'ère suivante commence, avec une charge nulle et une durée de référence de LAMBDA fois la précédente
  (jamais moins de L0_J jours).
Les instants sont ceux des données (la page les montre RETARD plus tard). L'origine du logiciel est lue dans
index.html (const ORIGINE), pour qu'elle n'existe qu'à un seul endroit.

Fichiers (branche principale, jamais retirés) :
- monde/etat.json : l'état courant et la dernière heure traitée ;
- monde/effondrements.json : le registre des effondrements (ajout seulement) ;
- monde/justificatifs/effondrement-NN.json : pour chaque effondrement, tout ce qu'il faut pour vérifier la décision
  sans le programme : constantes de la règle, horloges, charge, chaque relevé de Kp de l'heure avec le résultat de
  chaque condition, fichiers et empreintes, versions, commit et lancement de GitHub Actions ;
- monde/charge/AAAA-MM.jsonl : le livre de la charge, une ligne par heure de données traitée depuis l'origine (et une
  par heure manquante, comptée pour a = 1) : de quoi refaire la charge cumulée heure par heure, même quand les
  fichiers de donnees/ ont été retirés.
L'enregistreur (enregistrer.py) recopie les justificatifs et le livre dans la branche « archive ».

Une heure déposée en retard, après une heure plus récente, ne change plus l'état : elle reçoit « etat »: null (la
page garde alors l'état de l'heure précédente), son Kp n'abat rien, et le livre la note comme tardive.

Une chute commencée dans une heure peut finir dans la suivante (une chute à hh:59 dure jusqu'à hh+1:03) : l'heure
suivante reçoit alors l'état d'avant la chute et la chute elle-même dans le champ « suite » (et non « chute », pour
qu'aucun lecteur ne compte deux fois le même effondrement) ; la page y retrouve la chute à son degré d'avancement.

Reprise prudente : l'état n'est jamais réinitialisé en silence. Un dépôt vierge (aucun état, registre vide, aucune
trace d'un monde commencé) démarre ; un changement de l'origine n'est accepté que si aucune heure n'a encore été
traitée à partir de l'une ou l'autre origine ; dans tous les autres cas d'état absent, illisible ou incohérent,
MondeIncoherent est levée avec un diagnostic, et rien n'est écrit.
"""
import hashlib, json, math, os, re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from simplexe import DECALAGE, cle_heure, graine_de, nuit_de

VERSION = "1.1.0"
# Versions : 1.0.0 ; 1.1.0 : justificatifs des effondrements, livre de la charge, chute poursuivie dans l'heure
# suivante (champ « suite »), heures manquantes comptées dès l'origine, charge de l'ère comptée depuis son début,
# reprise prudente (aucune réinitialisation silencieuse), écriture atomique. Les constantes de la règle sont inchangées.
AGE_MIN_J, L0_J, LAMBDA, S, KP_MAX, KP_MIN, P = 365, 365, 1.5, 2.0, 23 / 3, 14 / 3, 3
CHUTE_S, GAMMA, E0 = 240, .15, (.02, .05)
A_REF = 1006            # modifications d'articles par heure : moyenne mesurée du 4 au 12 décembre 2026
A_MAX = 3.0
RETARD = timedelta(hours=48)
RETARD_MS = 48 * 3600000
HEURE_MS = 3600000
JOUR_MS = 864e5
REGLE = {"age_min_j": AGE_MIN_J, "L0_j": L0_J, "lambda": LAMBDA, "S": S, "kp_max": KP_MAX, "kp_min": KP_MIN, "p": P,
         "chute_s": CHUTE_S, "gamma": GAMMA, "e0": list(E0), "a_ref": A_REF, "a_max": A_MAX, "retard_h": 48,
         "heure_manquante_a": 1.0, "tolerance_kp": 1e-9}


class MondeIncoherent(RuntimeError):
    """L'état du monde ne peut pas être repris sans risque de réécrire l'histoire. Le message est le diagnostic."""


def kp_exige(c):
    return float("inf") if c < 1 else KP_MAX - (KP_MAX - KP_MIN) * min(1.0, (c - 1) / (S - 1)) ** P


def epaisseur(c):
    return E0[0] + (E0[1] - E0[0]) * min(1.0, max(0.0, (c - 1) / (S - 1)))


def ms(t):
    return int(t.timestamp() * 1000)


def iso(m):
    return datetime.fromtimestamp(m / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def iso_ms(m):
    d = datetime.fromtimestamp(m / 1000, timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%S.") + f"{int(m % 1000):03d}Z"


def sha256(donnees):
    return hashlib.sha256(donnees).hexdigest()


def origine_de(depot):
    s = (Path(depot) / "index.html").read_text(encoding="utf-8")
    m = re.search(r'const ORIGINE = .*?Date\.parse\("([0-9T:\-]+Z)"\)', s)
    if not m:
        raise RuntimeError("ORIGINE introuvable dans index.html")
    return datetime.fromisoformat(m.group(1).replace("Z", "+00:00"))


def version_page(depot):
    try:
        m = re.search(r'const VERSION_APP = "([0-9.]+)"', (Path(depot) / "index.html").read_text(encoding="utf-8"))
        return m.group(1) if m else None
    except Exception:
        return None


def github():
    """Le commit réellement exécuté et le lancement de GitHub Actions, quand on tourne dans GitHub Actions."""
    env = os.environ
    if not env.get("GITHUB_ACTIONS"):
        return None
    return {k: env.get(v) for k, v in (("depot", "GITHUB_REPOSITORY"), ("commit", "GITHUB_SHA"), ("ref", "GITHUB_REF"),
                                        ("tache", "GITHUB_WORKFLOW"), ("lancement", "GITHUB_RUN_ID"),
                                        ("tentative", "GITHUB_RUN_ATTEMPT"), ("evenement", "GITHUB_EVENT_NAME"))}


def ecrire_atomique(f, texte):
    """Écrit dans un fichier voisin, le force sur le disque, le relit, puis le met à sa place d'un seul geste."""
    f = Path(f); f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f".{f.name}.ecriture")
    with open(tmp, "w", encoding="utf-8") as o:
        o.write(texte); o.flush(); os.fsync(o.fileno())
    if tmp.read_text(encoding="utf-8") != texte:
        tmp.unlink(missing_ok=True)
        raise OSError(f"{f} : la relecture ne rend pas ce qui a été écrit")
    os.replace(tmp, f)


def lire_json(f):
    """(objet, erreur) : erreur vaut 'absent', ou décrit la lecture impossible."""
    f = Path(f)
    if not f.exists():
        return None, "absent"
    try:
        return json.loads(f.read_text(encoding="utf-8")), None
    except Exception as e:
        return None, f"illisible ({type(e).__name__} : {e})"


def etat_vierge(od):
    return {"v": 2, "origine_donnees": od, "ere": 0, "debut": od, "L_h": L0_J * 24, "duree_prec_j": 0, "charge": 0.0,
            "n": 0, "strates": [], "derniere": None, "suite": None}


class Monde:
    def __init__(self, depot, maintenant=None):
        self.depot = Path(depot)
        self.dossier = self.depot / "monde"
        self.f_etat, self.f_reg = self.dossier / "etat.json", self.dossier / "effondrements.json"
        self.d_just, self.d_livre = self.dossier / "justificatifs", self.dossier / "charge"
        self.origine = origine_de(depot)
        self.origine_donnees = ms(self.origine - RETARD)
        self.maintenant = maintenant or datetime.now(timezone.utc)
        self.version_page = version_page(depot)
        self.journal = []                 # ce que la reprise a constaté (imprimé par collecter.py)
        self.livre_nouveau = []           # lignes du livre de la charge à ajouter
        self.justificatifs = {}           # numéro -> justificatif à écrire
        self.attente_fichier = {}         # instant de l'heure -> [objets à compléter de l'empreinte de son fichier]
        self.e, self.reg = self._reprendre()

    # ------------------------------------------------------------ reprise
    def traces(self):
        """Les traces qui établissent qu'un monde a déjà existé dans ce dépôt (liste de constats)."""
        t = []
        reg, _ = lire_json(self.f_reg)
        if isinstance(reg, dict) and reg.get("effondrements"):
            t.append(f"le registre compte {len(reg['effondrements'])} effondrement(s)")
        if self.d_just.is_dir() and any(self.d_just.glob("*.json")):
            t.append("des justificatifs d'effondrement existent dans monde/justificatifs")
        if self.d_livre.is_dir():
            for f in sorted(self.d_livre.glob("*.jsonl")):
                if f.read_text(encoding="utf-8").strip():
                    t.append(f"le livre de la charge n'est pas vide ({f.relative_to(self.depot).as_posix()})"); break
        o, _ = lire_json(self.dossier / "origines.json")
        if isinstance(o, dict) and o.get("origines"):
            t.append("des origines d'ères ont été rendues (monde/origines.json)")
        if any((self.depot / "origine").glob("ere-*.jpg")):
            t.append("des images origine/ere-NN.jpg existent")
        n = 0
        for f in sorted((self.depot / "donnees").glob("*/*.json")):
            d, err = lire_json(f)
            if err or not isinstance(d, dict) or not isinstance(d.get("etat"), dict):
                continue
            c = d["etat"].get("compte") or {}
            if not c.get("avant_origine"):
                n += 1
        if n:
            t.append(f"{n} fichier(s) d'heure de donnees/ portent un état du monde postérieur à une origine")
        return t

    def _reprendre(self):
        od = self.origine_donnees
        e, err_e = lire_json(self.f_etat)
        reg, err_r = lire_json(self.f_reg)
        if err_e == "absent":
            traces = self.traces()
            if traces:
                raise MondeIncoherent(
                    "monde/etat.json est absent, alors que des traces établissent que le monde a déjà existé : "
                    + " ; ".join(traces) + ". Aucune réinitialisation : rien n'est écrit. Restaurer monde/etat.json "
                    "depuis l'historique Git de la branche principale (dernière version déposée par la collecte).")
            if err_r not in (None, "absent") or (reg is not None and (not isinstance(reg, dict) or reg.get("effondrements"))):
                raise MondeIncoherent(f"dépôt sans état mais registre {err_r or 'non vide'} : rien n'est écrit.")
            self.journal.append("dépôt vierge : le monde démarre (aucun état, registre vide, aucune trace d'un monde commencé)")
            return etat_vierge(od), {"v": 1, "effondrements": []}
        if err_e:
            raise MondeIncoherent(f"monde/etat.json est {err_e} : aucune réinitialisation, rien n'est écrit. "
                                  "Restaurer le fichier depuis l'historique Git de la branche principale.")
        if err_r:
            raise MondeIncoherent(f"monde/effondrements.json est {err_r}, alors que monde/etat.json existe : rien n'est "
                                  "écrit. Restaurer le registre depuis l'historique Git de la branche principale.")
        self.verifier(e, reg)
        if e["origine_donnees"] != od:
            ancienne, nouvelle = e["origine_donnees"], od
            commence = e["derniere"] is not None and e["derniere"] + HEURE_MS > min(ancienne, nouvelle)
            if commence or e["n"] or reg["effondrements"] or self.livre_lignes():
                raise MondeIncoherent(
                    f"l'origine inscrite dans index.html ({iso(nouvelle + RETARD_MS)}) diffère de celle du monde "
                    f"({iso(ancienne + RETARD_MS)}), et le monde a déjà commencé (dernière heure traitée : "
                    f"{iso(e['derniere']) if e['derniere'] is not None else 'aucune'}). Après le lancement, l'origine ne se "
                    "change plus : remettre const ORIGINE à sa valeur dans index.html. Rien n'est écrit.")
            self.journal.append(f"changement d'origine avant le lancement : {iso(ancienne + RETARD_MS)} devient "
                                f"{iso(nouvelle + RETARD_MS)} ; aucune heure n'avait été traitée à partir de l'une ou l'autre")
            return etat_vierge(od), {"v": 1, "effondrements": []}
        return e, reg

    def verifier(self, e, reg):
        """Contrôles de cohérence de l'état et du registre ; lève MondeIncoherent avec la liste des écarts."""
        p = []
        fini = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        entier = lambda x: isinstance(x, int) and not isinstance(x, bool)
        if not isinstance(e, dict) or e.get("v") != 2:
            raise MondeIncoherent("monde/etat.json n'est pas un état de la version 2 : rien n'est écrit.")
        for k in ("origine_donnees", "ere", "debut", "n"):
            if not entier(e.get(k)):
                p.append(f"etat.{k} n'est pas un entier")
        for k in ("L_h", "duree_prec_j", "charge"):
            if not fini(e.get(k)) or e[k] < 0:
                p.append(f"etat.{k} n'est pas un nombre positif")
        if not isinstance(e.get("strates"), list):
            p.append("etat.strates n'est pas une liste")
        if e.get("derniere") is not None and (not entier(e["derniere"]) or e["derniere"] % HEURE_MS):
            p.append("etat.derniere n'est pas une heure ronde")
        if not isinstance(reg, dict) or not isinstance(reg.get("effondrements"), list):
            p.append("le registre n'a pas de liste « effondrements »")
        if p:
            raise MondeIncoherent("état ou registre mal formé : " + " ; ".join(p) + ". Rien n'est écrit.")
        r = reg["effondrements"]
        if e["n"] != len(r) or e["n"] != len(e["strates"]) or e["ere"] != e["n"]:
            p.append(f"n = {e['n']}, ère = {e['ere']}, {len(e['strates'])} strate(s), {len(r)} effondrement(s) au registre")
        for i, x in enumerate(r, 1):
            if not isinstance(x, dict) or x.get("numero") != i:
                p.append(f"le registre n'est pas numéroté de 1 à n (rang {i})"); break
        for x, s in zip(r, e["strates"]):
            if isinstance(x, dict) and isinstance(s, dict) and x.get("instant") != iso(s.get("t", 0)):
                p.append(f"l'effondrement {x.get('numero')} et sa strate ne portent pas le même instant")
        for x in r:
            if isinstance(x, dict) and not (self.d_just / f"effondrement-{x.get('numero', 0):02d}.json").exists():
                p.append(f"le justificatif de l'effondrement {x.get('numero')} manque")
        if e["L_h"] < L0_J * 24:
            p.append("la durée de référence est inférieure à la première")
        if e["derniere"] is not None and e["derniere"] > ms(self.maintenant):
            p.append("la dernière heure traitée est dans le futur")
        if e["derniere"] is not None:
            for f in sorted((self.depot / "donnees").glob("*/*.json")):
                d, err = lire_json(f)
                if err or not isinstance(d, dict) or not isinstance(d.get("etat"), dict):
                    continue
                try:
                    t = ms(datetime.strptime(f.parent.name + f.stem, "%Y-%m-%d%H").replace(tzinfo=timezone.utc))
                except ValueError:
                    continue
                if t > e["derniere"]:
                    p.append(f"le fichier {f.relative_to(self.depot).as_posix()} porte un état plus récent que la dernière "
                             "heure traitée : monde/etat.json est en retard sur les fichiers d'heure")
                    break
        if p:
            raise MondeIncoherent("état incohérent : " + " ; ".join(p) + ". Aucune réparation automatique : rien n'est écrit.")

    def livre_lignes(self):
        out = []
        if self.d_livre.is_dir():
            for f in sorted(self.d_livre.glob("*.jsonl")):
                out += [l for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        return out

    # ------------------------------------------------------------ une heure
    def titre_de(self, Y):
        f = self.depot / "donnees" / Y.strftime("%Y-%m-%d") / Y.strftime("%H.json")
        try:
            return str((json.loads(f.read_text(encoding="utf-8")).get("chef") or [""])[0])[:300]
        except Exception:
            return ""

    def _livre(self, ligne):
        ligne = {**ligne, "outil": f"monde.py {VERSION}"}
        self.livre_nouveau.append(ligne)
        return ligne

    def heure(self, Y, h):
        """Avance l'état sur l'heure de données Y (heure ronde UTC) et rend le champ « etat » de son fichier."""
        e, t0, od = self.e, ms(Y), self.origine_donnees
        cle = Y.strftime("%Y-%m-%dT%H")
        if e["derniere"] is not None and t0 <= e["derniere"]:
            if t0 + HEURE_MS > od:
                self.attente_fichier.setdefault(t0, []).append(self._livre({"heure": cle, "t0": t0, "tardive": True,
                    "note": "heure déposée après une heure plus récente : déjà comptée comme manquante, son état reste nul"}))
            return None
        if t0 + HEURE_MS <= od:                              # avant l'origine : le monde n'existe pas encore
            e["derniere"] = t0
            return {"ere": 0, "debut": od, "charge0": 0.0, "charge1": 0.0, "n": 0, "strates": [], "chute": None,
                    "compte": {"avant_origine": True, "origine_donnees": od}}
        # heures manquantes depuis la dernière heure traitée (ou depuis l'origine) : une activité moyenne
        depuis = e["derniere"] + HEURE_MS if e["derniere"] is not None else od + (-od) % HEURE_MS
        for g in range(depuis, t0, HEURE_MS):
            if g >= od:
                c_avant = e["charge"]
                e["charge"] += 1 / e["L_h"]
                self._livre({"heure": iso(g)[:13], "t0": g, "manquante": True, "ere": e["ere"], "L_h": e["L_h"], "a": 1.0,
                             "debut_compte": g, "c0": c_avant, "c1": e["charge"]})
        avant = {"ere": e["ere"], "debut": e["debut"], "n": e["n"], "strates": [dict(x) for x in e["strates"]]}
        s0 = max(t0, od, e["debut"])                         # la charge de l'ère ne compte qu'à partir de son début
        n_modifs = len(h.get("modifs") or [])
        a = min(A_MAX, n_modifs / A_REF)
        L_h = e["L_h"]
        vitesse = a / (L_h * HEURE_MS)                       # charge par milliseconde
        c0 = e["charge"]
        etat = {"ere": e["ere"], "debut": e["debut"], "charge0": round(c0, 6), "n": e["n"],
                "strates": [dict(x) for x in e["strates"]], "chute": None}
        compte = {"avant_origine": False, "origine_donnees": od, "modifs": n_modifs, "a": a, "L_h": L_h,
                  "debut_compte": s0, "c0": c0}
        # une chute commencée dans l'heure précédente et qui n'est pas finie au début de celle-ci
        suite = e.get("suite")
        if suite and t0 < suite["fin"]:
            etat.update({k: suite["avant"][k] for k in ("ere", "debut", "n")})
            etat["strates"] = [dict(x) for x in suite["avant"]["strates"]]
            etat["charge0"] = etat["charge1"] = suite["chute"]["charge"]
            etat["suite"] = dict(suite["chute"])
        releves, chute = [], None
        for x in sorted(h.get("kp") or [], key=lambda x: x[0]):
            t, k = t0 + int(float(x[0]) * 1000), x[1]
            if k is None:
                continue
            if t < s0:
                releves.append({"t": t, "kp": k, "avant_debut_compte": True}); continue
            c = c0 + vitesse * (t - s0)
            age_l, age_e = (t - od) / JOUR_MS, (t - e["debut"]) / JOUR_MS
            cond = {"age_logiciel": t - od >= AGE_MIN_J * JOUR_MS, "duree_ere": age_e >= e["duree_prec_j"],
                    "maturite": c >= 1, "kp": k >= kp_exige(c) - 1e-9}
            r = {"t": t, "instant": iso_ms(t), "kp": k, "charge": c, "kp_exige": kp_exige(c) if c >= 1 else None,
                 "age_logiciel_j": age_l, "age_ere_j": age_e, "conditions": cond}
            if chute is None and all(cond.values()):
                r["retenu"] = True
                chute = {"t": t, "kp": round(k, 2), "exige": round(kp_exige(c), 3), "charge": round(c, 4)}
                exact = {"t": t, "kp": k, "kp_exige": kp_exige(c), "charge": c, "releve": r}
            releves.append(r)
        if chute is None:
            e["charge"] = c0 + vitesse * (t0 + HEURE_MS - s0)
            etat["charge1"] = round(e["charge"], 6) if "suite" not in etat else etat["charge1"]
            compte["c1"] = e["charge"]
            self.attente_fichier.setdefault(t0, []).append(self._livre(
                {"heure": cle, "t0": t0, "ere": avant["ere"], "L_h": L_h, "modifs": n_modifs, "a": a, "debut_compte": s0,
                 "c0": c0, "c1": e["charge"]}))
        else:
            etat["charge1"] = chute["charge"]
            # la graine du tirage que la chute interrompt, comme heure_de_tirage() de enregistrer.py
            vu = chute["t"] + RETARD_MS
            H = datetime.fromtimestamp(((vu // 1000 - DECALAGE) // 3600) * 3600, timezone.utc)
            titre = self.titre_de(H - timedelta(hours=1) - RETARD)
            graine = graine_de(cle_heure(H), titre)
            chute["graine"] = graine
            etat["chute"] = chute
            duree = (chute["t"] - e["debut"]) / JOUR_MS
            strate = {"t": chute["t"], "e0": round(epaisseur(chute["charge"]), 4), "graine": graine}
            numero = e["n"] + 1
            ere_close, debut_close, duree_prec, L_close = e["ere"], e["debut"], e["duree_prec_j"], e["L_h"]
            e["n"] += 1; e["ere"] += 1; e["strates"].append(strate)
            e["duree_prec_j"] = duree; e["L_h"] = max(L0_J * 24, LAMBDA * duree * 24)
            e["debut"] = chute["t"] + CHUTE_S * 1000
            e["charge"] = max(0, t0 + HEURE_MS - e["debut"]) * a / (e["L_h"] * HEURE_MS)
            e["suite"] = {"fin": e["debut"], "chute": dict(chute), "avant": {**avant, "charge": chute["charge"]}}
            compte.update({"c_chute": exact["charge"], "apres": {"ere": e["ere"], "debut": e["debut"], "L_h": e["L_h"],
                                                                "c1": e["charge"]}})
            pesanteur = 1 - (1 - GAMMA) ** e["n"]
            entree = {
                "numero": numero, "instant": iso(chute["t"]), "vu": iso(vu), "kp": chute["kp"], "kp_exige": chute["exige"],
                "charge": chute["charge"], "graine": graine, "nuit": nuit_de(graine), "epaisseur": strate["e0"],
                "pesanteur_apres": round(pesanteur, 4), "ere_close": ere_close, "duree_ere_j": round(duree, 2),
                "origine_ere_suivante": f"origine/ere-{e['ere']:02d}.jpg",
                "justificatif": f"monde/justificatifs/effondrement-{numero:02d}.json", "outil": f"monde.py {VERSION}"}
            self.reg["effondrements"].append(entree)
            livre = self._livre({"heure": cle, "t0": t0, "ere": ere_close, "L_h": L_close, "modifs": n_modifs, "a": a,
                                 "debut_compte": s0, "c0": c0, "c1": exact["charge"], "chute": numero,
                                 "apres": compte["apres"]})
            self.attente_fichier.setdefault(t0, []).append(livre)
            j = {
                "v": 1, "logiciel": "Simplexe I", "numero": numero, "ere_close": ere_close, "ere_suivante": e["ere"],
                "instant_donnees": iso_ms(chute["t"]), "instant_donnees_ms": chute["t"],
                "instant_vu": iso_ms(vu), "instant_vu_ms": vu, "retard_ms": RETARD_MS,
                "fin_de_chute_vue": iso_ms(vu + CHUTE_S * 1000),
                "origine_logiciel": iso(od + RETARD_MS), "origine_donnees_ms": od,
                "origine_ere": {"debut_donnees_ms": debut_close, "debut_donnees": iso_ms(debut_close),
                                "debut_vu": iso_ms(debut_close + RETARD_MS)},
                "age_logiciel_ms": chute["t"] - od, "age_logiciel_j": (chute["t"] - od) / JOUR_MS,
                "age_ere_ms": chute["t"] - debut_close, "age_ere_j": (chute["t"] - debut_close) / JOUR_MS,
                "duree_ere_precedente_j": duree_prec, "duree_reference_h": L_close,
                "heure": {"cle": cle, "t0_ms": t0, "fichier": f"donnees/{Y:%Y-%m-%d}/{Y:%H}.json", "sha256": None,
                          "modifications_retenues": n_modifs, "a_brut": n_modifs / A_REF, "a": a,
                          "debut_du_compte_ms": s0, "charge_debut_heure": c0,
                          "temps_ecoule_dans_l_heure_ms": exact["t"] - t0, "temps_compte_ms": exact["t"] - s0},
                "decision": {"charge": exact["charge"], "kp": exact["kp"], "kp_exige": exact["kp_exige"],
                             "conditions": exact["releve"]["conditions"],
                             "formules": {"charge": "c = c0 + a × (t − debut_du_compte) / (L × 3 600 000)",
                                          "kp_exige": "K = kp_max − (kp_max − kp_min) × min(1, (c − 1)/(S − 1))^p, si c ≥ 1",
                                          "conditions": "âge du logiciel ≥ age_min_j ; âge de l'ère ≥ durée de l'ère "
                                                        "précédente ; c ≥ 1 ; Kp ≥ K − tolérance ; premier relevé qui les remplit"}},
                "releves": releves,
                "strate": {"graine": graine, "nuit": nuit_de(graine), "epaisseur": strate["e0"],
                           "titre_de_l_heure_de_tirage": titre, "cle_de_l_heure_de_tirage": cle_heure(H)},
                "pesanteur_apres": pesanteur, "ere_suivante": {"debut_donnees_ms": e["debut"], "duree_reference_h": e["L_h"],
                                                                "origine": entree["origine_ere_suivante"]},
                "regle": REGLE,
                "livre_de_la_charge": {"ere": ere_close, "fichiers": None, "lignes": None, "sha256_lignes_de_l_ere": None},
                "versions": {"monde.py": VERSION, "page": self.version_page},
                "github": github(),
                "etabli": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
            self.justificatifs[numero] = j
            self.attente_fichier.setdefault(t0, []).append(j["heure"])
            print(f"EFFONDREMENT {numero} : {iso(chute['t'])}, Kp {chute['kp']} (exigé {chute['exige']}), charge {chute['charge']}")
        if suite and t0 + HEURE_MS >= suite["fin"] and e.get("suite") is suite:
            e["suite"] = None                                 # la chute de l'heure précédente est finie dans celle-ci
        compte["releves_kp"] = len([r for r in releves if "conditions" in r])
        etat["compte"] = compte
        e["derniere"] = t0
        return etat

    def fichier_ecrit(self, Y, chemin, contenu):
        """collecter.py a écrit le fichier de l'heure : son chemin et son empreinte vont au livre et aux justificatifs."""
        for o in self.attente_fichier.pop(ms(Y), []):
            o["fichier"] = Path(chemin).relative_to(self.depot).as_posix()
            o["sha256"] = sha256(contenu)

    # ------------------------------------------------------------ écriture
    def ecrire(self):
        """Écrit le livre, les justificatifs, puis l'état et le registre, chacun d'un seul geste. Rien n'est réécrit :
        un justificatif déjà présent arrête tout."""
        for numero in self.justificatifs:
            f = self.d_just / f"effondrement-{numero:02d}.json"
            if f.exists():
                raise MondeIncoherent(f"{f.relative_to(self.depot).as_posix()} existe déjà : rien n'est réécrit.")
        par_mois = {}
        for l in self.livre_nouveau:
            par_mois.setdefault(l["heure"][:7], []).append(json.dumps(l, ensure_ascii=False, sort_keys=True))
        for mois, lignes in sorted(par_mois.items()):
            f = self.d_livre / f"{mois}.jsonl"
            ancien = f.read_text(encoding="utf-8") if f.exists() else ""
            if ancien and not ancien.endswith("\n"):
                raise MondeIncoherent(f"{f.relative_to(self.depot).as_posix()} ne finit pas par une fin de ligne : rien n'est écrit.")
            ecrire_atomique(f, ancien + "".join(x + "\n" for x in lignes))
        for numero, j in sorted(self.justificatifs.items()):
            lignes = [l for l in self.livre_lignes() if json.loads(l).get("ere") == j["ere_close"]]
            j["livre_de_la_charge"].update({"fichiers": sorted({f"monde/charge/{json.loads(l)['heure'][:7]}.jsonl" for l in lignes}),
                                            "lignes": len(lignes),
                                            "sha256_lignes_de_l_ere": sha256("".join(l + "\n" for l in lignes).encode("utf-8"))})
            ecrire_atomique(self.d_just / f"effondrement-{numero:02d}.json", json.dumps(j, ensure_ascii=False, indent=1) + "\n")
        ecrire_atomique(self.f_etat, json.dumps(self.e, ensure_ascii=False, indent=1) + "\n")
        ecrire_atomique(self.f_reg, json.dumps(self.reg, ensure_ascii=False, indent=1) + "\n")
