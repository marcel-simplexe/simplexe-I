#!/usr/bin/env python3
"""rendre_origine.py : fixe l'origine d'une ère nouvelle de Simplexe I (Marcel Simplexe).

Après un effondrement, l'image du monde au moment de la chute devient l'origine de l'ère suivante. Ce programme la
fait rendre par la page elle-même, dans Chromium sans écran (Playwright), à l'instant vu de la chute moins trente
secondes, sur un écran carré de 1024 pixels : #instant=…&rendu&fige (la page rejoue cet instant à partir du dépôt,
l'horloge arrêtée, et ne montre que l'image, sans signature, sans voile de charge ni strates). L'image est un JPEG de
qualité 88. La chute est connue de la collecte quarante-huit heures avant d'être vue : il y a le temps de la rendre.

La fabrication d'une origine est irréversible dans la vie du logiciel. Elle n'est donc rendue définitive qu'après
contrôle :
- avant le rendu : l'effondrement est au registre et son justificatif existe ; le fichier d'heure de la chute porte
  bien cette chute ; les fichiers d'heure dont la page a besoin à l'instant visé sont dans donnees/ ; l'origine de
  l'ère close existe ;
- pendant le rendu : la page tient un relevé (window.__simplexeRendu, seulement avec #rendu) ; la photographie n'est
  prise que quand il dit « prêt » : état certain de l'heure, numéro de l'ère égal à l'ère close, origine de l'ère close
  chargée et posée (et non une origine plus ancienne qui en tiendrait lieu), tirage formé avec son article de tête,
  épreuve chargée, aucune erreur JavaScript ; un simple délai n'est jamais tenu pour une preuve ;
- après : l'instant photographié est l'instant visé, relu avant et après la photographie ; le fichier est un JPEG
  lisible de 1024 × 1024 pixels, qui n'est pas d'une seule teinte.
En cas d'échec, aucune origine n'est publiée, aucun succès n'est inscrit, aucun fichier existant n'est remplacé ; le
diagnostic (relevé de la page, erreurs, capture refusée) est écrit dans le dossier --diagnostic, que la tâche garde
comme artefact, et le programme s'arrête en erreur : le lancement suivant réessaie. Une origine déjà rendue n'est
jamais refaite ni remplacée.

Chaque origine rendue est inscrite dans monde/origines.json (ajout seulement) : ère, effondrement, origine
précédente et son empreinte, instants visé, photographié et de fabrication, fichiers d'heure lus et leurs empreintes,
format, versions (page, programme, Chromium), commit et lancement de GitHub Actions, empreinte SHA-256 de l'image,
résultat des contrôles. Rien ne promet qu'un autre navigateur, ailleurs, referait la même image au bit près : c'est
le fichier produit, et ses conditions de fabrication, qui font foi.

Usage : python3 rendre_origine.py DOSSIER_DU_DEPOT --adresse http://localhost:8000/ [--diagnostic DOSSIER]
        [--chromium CHEMIN] [--delai 180]
"""
import argparse, asyncio, hashlib, json, os, sys, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from monde import RETARD_MS, HEURE_MS, ecrire_atomique, github, version_page   # noqa: E402

VERSION = "1.1.0"
# Versions : 1.0.0 ; 1.1.0 : contrôles avant, pendant et après le rendu (relevé de la page, horloge arrêtée sur
# l'instant visé, image vérifiée), aucune publication ni inscription en cas d'échec, diagnostic gardé, registre des
# origines complété (empreintes, instants, versions, lancement).
TAILLE, QUALITE, AVANCE_S = 1024, 88, 30


class Echec(RuntimeError):
    def __init__(self, message, releve=None):
        super().__init__(message); self.releve = releve


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def utc(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def fichier_heure(depot, t_ms):
    d = datetime.fromtimestamp(t_ms // HEURE_MS * HEURE_MS / 1000, timezone.utc)
    return Path(depot) / "donnees" / d.strftime("%Y-%m-%d") / d.strftime("%H.json"), d.strftime("%Y-%m-%dT%H")


def controles_avant(depot, x, cible_ms):
    """Ce qui doit être vrai dans le dépôt avant de lancer le navigateur. Rend (fichiers lus, origine précédente)."""
    depot = Path(depot)
    j = depot / x.get("justificatif", f"monde/justificatifs/effondrement-{x['numero']:02d}.json")
    if not j.exists():
        raise Echec(f"le justificatif de l'effondrement {x['numero']} manque ({j.relative_to(depot).as_posix()})")
    chute_ms = int(utc(x["instant"]).timestamp() * 1000)
    f, _ = fichier_heure(depot, chute_ms)
    try:
        et = json.loads(f.read_text(encoding="utf-8"))["etat"]
    except Exception as e:
        raise Echec(f"le fichier d'heure de la chute ({f.relative_to(depot).as_posix()}) est illisible ou absent : {e}")
    if not et or not et.get("chute") or et["chute"].get("t") // 1000 != chute_ms // 1000 or et.get("n") != x["numero"] - 1:
        raise Echec(f"le fichier d'heure {f.relative_to(depot).as_posix()} ne porte pas l'effondrement {x['numero']}")
    lus = {}
    d0 = cible_ms - RETARD_MS
    for k in (-2, -1, 0, 1):
        g, cle = fichier_heure(depot, d0 + k * HEURE_MS)
        if g.exists():
            lus[cle] = {"fichier": g.relative_to(depot).as_posix(), "sha256": sha(g)}
        elif k in (-1, 0):
            raise Echec(f"le fichier d'heure {g.relative_to(depot).as_posix()}, nécessaire à l'instant visé, manque")
    e = x["ere_close"]
    prec = depot / ("origine/origine.jpg" if e == 0 else f"origine/ere-{e:02d}.jpg")
    if not prec.exists():
        raise Echec(f"l'origine de l'ère close ({prec.relative_to(depot).as_posix()}) n'existe pas encore")
    return lus, prec


async def photographier(adresse, cible_iso, sortie, chromium, delai_s, journal):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        options = {"args": ["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars"]}
        if chromium:
            options["executable_path"] = chromium
        b = await p.chromium.launch(**options)
        version = b.version
        pg = await b.new_page(viewport={"width": TAILLE, "height": TAILLE}, device_scale_factor=1)
        erreurs = []
        pg.on("pageerror", lambda e: erreurs.append(str(e)[:300]))
        pg.on("console", lambda m: journal.append(f"console {m.type} : {m.text[:300]}") if m.type in ("error", "warning") else None)
        await pg.goto(f"{adresse}#instant={cible_iso}&rendu&fige", wait_until="load")
        releve = None
        fin = asyncio.get_running_loop().time() + delai_s
        while asyncio.get_running_loop().time() < fin:
            releve = await pg.evaluate("() => window.__simplexeRendu ? window.__simplexeRendu() : null")
            if releve and (releve.get("pret") or releve.get("erreurs")) or erreurs:
                break
            await pg.wait_for_timeout(1000)
        if erreurs or not releve or not releve.get("pret"):
            await pg.screenshot(path=str(sortie.with_suffix(".refusee.jpg")), type="jpeg", quality=QUALITE)
            await b.close()
            raise Echec("la page n'a pas dit « prêt » dans le délai" if not erreurs else "erreur JavaScript dans la page",
                        {"releve": releve, "erreurs_page": erreurs, "chromium": version})
        await pg.wait_for_timeout(500)                 # deux images de plus, que tout soit peint
        avant = await pg.evaluate("() => window.__simplexeRendu()")
        await pg.screenshot(path=str(sortie), type="jpeg", quality=QUALITE)
        apres = await pg.evaluate("() => window.__simplexeRendu()")
        await b.close()
        return {"avant": avant, "apres": apres, "chromium": version, "erreurs_page": erreurs}


def verifier_image(f):
    from PIL import Image, ImageStat
    with Image.open(f) as im:
        im.load()
        fmt, taille, mode = im.format, im.size, im.mode
        ecart = max(ImageStat.Stat(im.convert("RGB")).stddev)
    ok = fmt == "JPEG" and taille == (TAILLE, TAILLE) and mode == "RGB" and ecart > 2
    return ok, {"format": fmt, "dimensions": list(taille), "mode": mode, "ecart_type_max": round(ecart, 2)}


def rendre_une(a, x, diag):
    depot = Path(a.depot)
    cible = Path(depot) / x["origine_ere_suivante"]
    try:                                               # l'instant vu exact, à la milliseconde, est dans le justificatif
        vu_ms = int(json.loads((depot / x["justificatif"]).read_text(encoding="utf-8"))["instant_vu_ms"])
    except Exception:
        vu_ms = int(utc(x["vu"]).timestamp() * 1000)
    cible_ms = vu_ms - AVANCE_S * 1000
    cible_iso = datetime.fromtimestamp(cible_ms / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{cible_ms % 1000:03d}Z"
    controles = {}
    lus, prec = controles_avant(depot, x, cible_ms)
    controles["avant"] = "ok : justificatif, fichier d'heure de la chute, fichiers d'heure de l'instant visé, origine de l'ère close"
    journal = []
    with tempfile.TemporaryDirectory() as tmp:
        essai = Path(tmp) / cible.name
        try:
            r = asyncio.run(photographier(a.adresse, cible_iso, essai, a.chromium, a.delai, journal))
        except Echec as e:
            refusee = essai.with_suffix(".refusee.jpg")
            if refusee.exists():
                diag.mkdir(parents=True, exist_ok=True); refusee.replace(diag / f"ere-{x['ere_close'] + 1:02d}.refusee.jpg")
            raise Echec(str(e), {**(e.releve or {}), "journal": journal})
        av, ap = r["avant"], r["apres"]
        e_suiv = x["ere_close"]
        probleme = []
        if not (av.get("pret") and ap.get("pret")):
            probleme.append("la page n'était plus prête au moment de la photographie")
        if av.get("instant") != cible_ms or ap.get("instant") != cible_ms:
            probleme.append(f"instant photographié {av.get('instant')}/{ap.get('instant')} ≠ instant visé {cible_ms}")
        if av["etat"]["ere"] != e_suiv or av["origine"]["montree"] != e_suiv:
            probleme.append(f"ère {av['etat']['ere']}, origine montrée {av['origine']['montree']}, attendue {e_suiv}")
        if av["etat"]["chute"]:
            probleme.append("la chute est déjà en cours à l'instant visé")
        if r["erreurs_page"]:
            probleme.append("erreurs JavaScript : " + " | ".join(r["erreurs_page"][:3]))
        ok, image = verifier_image(essai)
        if not ok:
            probleme.append(f"image non conforme : {image}")
        if probleme:
            diag.mkdir(parents=True, exist_ok=True); essai.replace(diag / f"ere-{e_suiv + 1:02d}.refusee.jpg")
            raise Echec(" ; ".join(probleme), {"releve_avant": av, "releve_apres": ap, "journal": journal, "chromium": r["chromium"]})
        controles["pendant"] = "ok : relevé de la page prêt (état certain, ère et origine conformes, tirage et épreuve chargés, aucune erreur)"
        controles["apres"] = f"ok : instant photographié = instant visé ; {image}"
        if cible.exists():                              # jamais remplacée, même si elle est apparue entre-temps
            raise Echec(f"{cible.relative_to(depot).as_posix()} existe déjà : rien n'est remplacé")
        empreinte = sha(essai)
        cible.parent.mkdir(parents=True, exist_ok=True)
        tmp_cible = cible.with_name(f".{cible.name}.ecriture")
        tmp_cible.write_bytes(essai.read_bytes())
        if sha(tmp_cible) != empreinte:
            tmp_cible.unlink(); raise Echec("la copie de l'image ne rend pas la même empreinte")
        os.replace(tmp_cible, cible)
    entree = {
        "ere": x["ere_close"] + 1, "effondrement": x["numero"], "justificatif": x.get("justificatif"),
        "fichier": x["origine_ere_suivante"], "sha256": empreinte,
        "origine_precedente": {"fichier": prec.relative_to(depot).as_posix(), "sha256": sha(prec)},
        "instant_vu_de_la_chute": x["vu"], "instant_vise": cible_iso, "instant_photographie": av["instantIso"],
        "fabrique": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "donnees": lus, "image": {**image, "qualite_jpeg": QUALITE},
        "rendu": {"adresse": f"#instant={cible_iso}&rendu&fige", "ecran": [TAILLE, TAILLE], "chromium": r["chromium"],
                  "epreuve": (av.get("scene") or {}).get("epreuve"), "graine": (av.get("scene") or {}).get("graine")},
        "versions": {"page": version_page(depot), "rendre_origine.py": VERSION},
        "github": github(), "controles": controles,
        # le champ « rendue » garde le nom de la version 1.0.0 (journal.py le lit) : l'instant de fabrication
        "rendue": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "numero": x["numero"],
        "outil": f"rendre_origine.py {VERSION}"}
    fo = depot / "monde" / "origines.json"
    try:
        reg_o = json.loads(fo.read_text(encoding="utf-8")) if fo.exists() else {"v": 1, "origines": []}
    except Exception as e:
        raise Echec(f"monde/origines.json est illisible ({e}) : l'image est déposée mais son inscription doit être faite à la main")
    reg_o["origines"].append(entree)
    ecrire_atomique(fo, json.dumps(reg_o, ensure_ascii=False, indent=1) + "\n")
    print(f"origine de l'ère {entree['ere'] + 1} déposée : {entree['fichier']} ({empreinte})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("depot"); ap.add_argument("--adresse", required=True)
    ap.add_argument("--diagnostic", default="diagnostic-origine"); ap.add_argument("--chromium", default="")
    ap.add_argument("--delai", type=int, default=180, help="secondes laissées à la page pour se dire prête")
    a = ap.parse_args()
    depot = Path(a.depot)
    try:
        reg = json.loads((depot / "monde" / "effondrements.json").read_text(encoding="utf-8"))["effondrements"]
    except FileNotFoundError:
        reg = []
    try:
        faites = {o.get("effondrement", o.get("numero")) for o in json.loads((depot / "monde" / "origines.json").read_text(encoding="utf-8"))["origines"]}
    except FileNotFoundError:
        faites = set()
    diag, echecs = Path(a.diagnostic), 0
    for x in reg:
        cible = depot / x["origine_ere_suivante"]
        if x["numero"] in faites:
            continue
        if cible.exists():
            print(f"effondrement {x['numero']} : {cible.name} existe sans inscription au registre des origines ; rien n'est remplacé")
            echecs += 1; continue
        print(f"effondrement {x['numero']} : rendu de {cible.name}")
        try:
            rendre_une(a, x, diag)
        except Echec as e:
            echecs += 1
            diag.mkdir(parents=True, exist_ok=True)
            (diag / f"effondrement-{x['numero']:02d}.json").write_text(json.dumps(
                {"effondrement": x["numero"], "erreur": str(e), "detail": e.releve, "outil": f"rendre_origine.py {VERSION}",
                 "quand": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
            print(f"ÉCHEC du rendu de l'origine de l'effondrement {x['numero']} : {e}. Rien n'est publié ; nouvel essai au lancement suivant.", file=sys.stderr)
            if os.environ.get("GITHUB_STEP_SUMMARY"):
                with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as o:
                    o.write(f"## Origine de l'effondrement {x['numero']} non rendue\n\n{e}\n")
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    main()
