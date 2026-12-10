# Simplexe I · Marcel Simplexe

Une carte encyclopédique : la courbe de Peano, traitée selon le procédé simplexe, partie d'une image d'origine (cent
tirages de la courbe et des cinq solides de Platon, fondus en une seule image), formée chaque heure par l'historique
de la Wikipédia en français, imprégnée de l'une des mille épreuves
à chaque tirage et enrichie pendant l'heure de leurs miniatures, et déformée par le vent solaire perçu du Berry. La page n'a qu'un titre presque effacé, « simplexe-I », et un mot : « doc », qui
télécharge le paquet des pièces écrites. Un clic sur l'image donne la musique de fond, composée en direct à partir des
airs de Fadette et des mêmes flux que l'image ; un second clic la retire.

## Contenu

| Chemin | Rôle |
|---|---|
| `index.html` | la page (version 1.9.2) |
| `donnees/` | les données jouées par la page, une heure UTC par fichier, déposées chaque heure par la collecte (huit jours gardés) |
| `epreuves/` | les mille épreuves du procédé, réduites et en gris : chaque tirage en convoque une, l'épreuve de l'heure |
| `origine/origine.jpg` | l'image d'origine, d'où part la dérive : la fusion des cent tirages |
| `origine/tirages/`, `origine/manifeste.json` | les cent tirages (graines 1858 à 1957 ; forme, nuit, aura de chacun) |
| `musique/veillee.json` | le corpus de la musique de fond : 573 phrases tirées des 175 airs gravés par Fadette (les 197 fichiers sans note écartés) |
| `outils/tirer_origine.py`, `outils/procede_composite.py`, `outils/simplexe_genimg.py`, `outils/peano_ruban.json` | les cent tirages : `python3 tirer_origine.py svg DOSSIER`, puis `png DOSSIER` |
| `outils/fondre_origine.py` | la fusion : `python3 fondre_origine.py DOSSIER origine.jpg` |
| `outils/corpus.py` | le corpus : `python3 corpus.py …/fadette-presagesberry/docs/work musique/veillee.json` |
| `outils/simplexe.py` | graine, nuit et clé d'heure, identiques à la page (2 919 cas comparés) |
| `outils/collecter.py` | la collecte horaire : vent en L1 daté de son arrivée, Kp, modifications de fr.wikipedia, dans `donnees/` |
| `outils/enregistrer.py` | l'enregistreur horaire : une ligne par heure de tirage dans la branche `archive`, lue dans `donnees/` |
| `outils/journal.py` | le compositeur nocturne : pièce III, note de fabrication, paquet zip |
| `outils/simplexe-piece.cls` | la classe LaTeX des pièces écrites |
| `outils/peano_points.py` | le calcul du contour de la courbe inscrit dans la page |
| `pieces/fonts/` | EB Garamond (latin et latin étendu), licence OFL |
| `pieces/simplexe-i-II-technique.pdf` | pièce II, établie à partir du code de la version 1.9.2 (source dans `pieces/sources/`) |
| `pieces/simplexe-i-note-de-fabrication.pdf` | note de fabrication (recomposée chaque jour) |
| `pieces/simplexe-i-installation.pdf` | le mode opératoire d'installation par le seul site de GitHub, pas à pas (source dans `pieces/sources/`) |
| `pieces/simplexe-i-pieces-ecrites.zip` | le paquet téléchargé par le lien de la page |
| `.github/workflows/enregistrer.yml` | chaque heure, à hh:07 UTC : collecte (branche `main`), puis enregistrement (branche `archive`) |
| `.github/workflows/journal.yml` | chaque jour, dès la première occasion après minuit à Paris |

## Quarante-huit heures de retard

La page ne se connecte à rien hors du dépôt. Chaque heure, la collecte relève le vent solaire (NOAA) et les
modifications de la Wikipédia en français, et dépose un fichier par heure dans `donnees/` ; la page les joue avec
quarante-huit heures de retard : à 14 h 07, le ciel et l'encyclopédie d'avant-hier à 14 h 07. Les données sont ainsi
complètes et définitives, identiques pour tous, et aucun visiteur n'interroge la NOAA ni Wikipédia. Si une heure manque
(collecte en panne), la page joue la même heure du jour le plus récent présent. Pendant les deux premiers jours, elle
joue donc les heures déjà collectées de la veille ou du jour même ; une heure jamais collectée laisse un vent calme.
Le soleil de Nohant est celui du jour, sans retard.

## Paysage, portrait

L'image n'a pas de sens. Sur un téléphone ou une tablette, quand on tourne l'appareil, la figure tourne en sens
contraire et reste tournée vers le monde ; la brume s'étend à tout l'écran dans les deux formats. L'inclinaison de
l'appareil fait glisser les brumes l'une contre l'autre (sur iPhone, après le premier toucher).

## L'origine et le départ

La dérive part de l'image d'origine à l'instant `ORIGINE` de la page (le 7 décembre 2026 à midi, heure de Paris). À cet
instant, l'image est exactement la fusion des cent tirages ; ensuite les tirages de l'heure montent par-dessus (63 %
du chemin en un jour, 95 % en trois), l'origine pâlit et ses neuf morceaux se disloquent. Passé ce départ, l'âge
prolonge la dérive sans borne fixe, de plus en plus lentement (une semaine, un mois, six mois) : figure plus disloquée,
brume plus tordue, origine plus effacée, musique plus mouvante. Tout est une fonction de l'heure : chaque visiteur voit le même état. Pour faire partir la dérive du jour de
la publication, il suffit de changer la constante `ORIGINE` dans `index.html` avant de déposer.

La musique suit le même départ : près de l'origine, elle joue surtout des airs de Fadette tels quels ; plus la dérive
s'éloigne, plus elle recompose leurs phrases selon le vent, le Kp, le soleil de Nohant et l'historique de Wikipédia.
Le navigateur n'autorise le son qu'après un geste : la page reste muette jusqu'au premier clic. Maj+M enregistre l'heure
en cours en fichier MIDI.

## Mise en place (une fois)

1. Créer un dépôt **public** (GitHub Pages gratuit) et y déposer tout ce dossier, à la racine, sur la branche `main`.
2. *Settings → Pages* : source « Deploy from a branch », branche `main`, dossier `/ (root)`.
3. *Settings → Actions → General → Workflow permissions* : « Read and write permissions ».
4. *Actions → Enregistrer l'heure → Run workflow* : dépose dans `donnees/` les heures des trois derniers jours que
   les services publics couvrent encore, et crée la branche `archive`. Les lancements suivants sont automatiques.
5. Le lendemain matin, `pieces/` contient la première édition du journal ; le paquet téléchargé par la page la comprend.

## Ce qui se passe ensuite, sans intervention

- **Chaque heure**, la collecte dépose le fichier de l'heure UTC achevée dans `donnees/` (branche `main`, ce qui
  republie la page) et retire ceux de plus de huit jours. Puis l'enregistreur ajoute à la branche `archive` l'heure de tirage achevée : article de tête,
  classes de Kp, graines, nuits, résumé du vent. Il rattrape jusqu'à 72 heures manquées, jamais avant le premier
  enregistrement, et ne réécrit jamais une ligne. L'archive vit dans une branche à part pour ne pas relancer la
  publication de la page à chaque heure.
- **Chaque jour**, dès la première occasion après minuit à Paris (à la fin d'une collecte, ou par la
  planification de secours toutes les deux heures), le compositeur fait paraître l'édition datée de la pièce III
  (`pieces/editions/`), remplace la dernière édition et la note sous leur nom stable, et refait le paquet. Une édition
  parue n'est jamais recomposée. Il réactive aussi les deux planifications, que GitHub désactive dans un dépôt public
  après 60 jours sans activité.

## Ce qui revient au créateur

- **La pièce I** (doctrine et conception) : écrite sans IA, composée avec le skill des pièces écrites, déposée sous le
  nom `pieces/simplexe-i-I-doctrine.pdf`. Elle entre dans le paquet et dans la note dès la nuit suivante.
- **La pièce II** est à refaire quand le code change (elle décrit la version 1.9.2).
- **Le Cadastre** : liens vers le dépôt, la page, et les PDF stables de `pieces/`.

## Vérifier

- *Actions* : les deux planifications tournent ; un lancement manuel de « Journal d'exécution » avec « forcer »
  recompose l'édition du jour.
- La branche `archive` grossit d'un fichier par jour de Paris.
- La page, ouverte au même moment dans deux navigateurs différents, montre la même image : la dérive ne dépend que de
  l'heure et des données publiques, sans aucun à-coup.
