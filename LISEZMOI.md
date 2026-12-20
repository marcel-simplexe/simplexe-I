# Simplexe I · Marcel Simplexe

Une carte encyclopédique : la courbe de Peano, traitée selon le procédé simplexe, partie d'une image d'origine (cent
tirages de la courbe et des cinq solides de Platon, fondus en une seule image), formée chaque heure par l'historique
de la Wikipédia en français, imprégnée de l'une des mille épreuves
à chaque tirage et enrichie pendant l'heure de leurs miniatures, et déformée par le vent solaire perçu du Berry. La page n'a qu'un titre presque effacé, « simplexe-I », et un mot : « doc », qui
télécharge le paquet des pièces écrites. Un clic sur l'image donne la musique de fond, composée en direct à partir des
airs de Fadette et des mêmes flux que l'image ; un second clic la retire.

**Réédition (version 2.0.0, corrigée en 2.0.1).** Le monde s'alourdit à mesure que son ère vieillit et que l'encyclopédie s'agite ; quand
il est mûr, un orage géomagnétique assez fort le fait tomber : la pesanteur revient, tout tombe au ras des étangs, une
strate se dépose au bas de l'image, et l'image du moment devient l'origine de l'ère suivante. Une première dérive,
sans cette règle, a tourné à partir du 7 décembre 2026 ; son dépôt est conservé tel quel dans le
dossier `archives/`, en cinq fichiers zip, photographie documentaire du 19 décembre 2026 (voir `archives/LISEZMOI.md`),
et son archive heure par heure, prolongée jusqu'à sa clôture, dans la branche `archive-premiere-derive`.

**Version 2.0.1.** Aucune règle ne change. La page ne garde plus rien d'une visite à l'autre ; chaque effondrement
emporte un justificatif qu'un programme indépendant peut refaire ; une chute commencée à hh:59 se poursuit jusqu'à
hh+1:03 ; l'état du monde n'est jamais réinitialisé en silence ; sans état certain, la page attend dans la nuit au lieu
d'inventer une ère ; l'origine d'une ère n'est déposée qu'après contrôle, et la page la redemande tant qu'elle manque.

## Contenu

| Chemin | Rôle |
|---|---|
| `index.html` | la page (version 2.0.1) |
| `donnees/` | les données jouées par la page, une heure UTC par fichier, déposées chaque heure par la collecte (huit jours gardés) |
| `epreuves/` | les mille épreuves du procédé, réduites et en gris : chaque tirage en convoque une, l'épreuve de l'heure |
| `origine/origine.jpg` | l'image d'origine, d'où part la première ère : la fusion des cent tirages |
| `origine/ere-NN.jpg` | l'origine de chaque ère suivante : l'image du monde au moment de la chute, rendue par GitHub |
| `monde/etat.json`, `monde/effondrements.json` | l'état du monde (ère, charge, strates) et le registre des effondrements, vide au lancement |
| `monde/justificatifs/` | un justificatif par effondrement : tout ce qu'il faut pour refaire la décision (créé au premier effondrement) |
| `monde/charge/` | le livre de la charge, une ligne par heure de données depuis l'origine (créé à la première collecte) |
| `monde/origines.json` | le registre des origines d'ères rendues : empreintes, instants, versions, contrôles (créé au premier rendu) |
| `origine/tirages/`, `origine/manifeste.json` | les cent tirages (graines 1858 à 1957 ; forme, nuit, aura de chacun) |
| `musique/veillee.json` | le corpus de la musique de fond : 573 phrases tirées des 175 airs gravés par Fadette (les 197 fichiers sans note écartés) |
| `outils/tirer_origine.py`, `outils/procede_composite.py`, `outils/simplexe_genimg.py`, `outils/peano_ruban.json` | les cent tirages : `python3 tirer_origine.py svg DOSSIER`, puis `png DOSSIER` |
| `outils/fondre_origine.py` | la fusion : `python3 fondre_origine.py DOSSIER origine.jpg` |
| `outils/corpus.py` | le corpus : `python3 corpus.py …/fadette-presagesberry/docs/work musique/veillee.json` |
| `outils/simplexe.py` | graine, nuit et clé d'heure, identiques à la page (2 919 cas comparés) |
| `outils/collecter.py` | la collecte horaire : vent en L1 daté de son arrivée, Kp (trihoraire en secours), modifications de fr.wikipedia, dans `donnees/` |
| `outils/monde.py` | la règle d'effondrement : charge, Kp exigé, strates, registre ; l'état est écrit dans chaque fichier d'heure |
| `outils/rendre_origine.py` | le rendu de l'origine d'une ère, par la page elle-même, dans un navigateur sans écran, après contrôles |
| `outils/verifier_effondrement.py` | refait la décision d'un effondrement à partir de son justificatif et du livre de la charge, sans les autres programmes |
| `outils/simulation/` | la simulation de la règle sur le Kp historique (1957–2025, données GFZ via CelesTrak : <https://celestrak.org/SpaceData/>) |
| `outils/enregistrer.py` | l'enregistreur horaire : une ligne par heure de tirage dans la branche `archive`, lue dans `donnees/`, à partir de l'origine ; recopie justificatifs, livre de la charge et fiches des origines |
| `outils/journal.py` | le compositeur nocturne : pièce III, note de fabrication, paquet zip |
| `outils/simplexe-piece.cls` | la classe LaTeX des pièces écrites |
| `outils/peano_points.py` | le calcul du contour de la courbe inscrit dans la page |
| `archives/` | le dépôt de la première dérive, en cinq fichiers zip, avec son archive heure par heure (voir `archives/LISEZMOI.md`) |
| `pieces/sources/schemas/` | les trois schémas de la pièce II (SVG, et PDF pour la composition), produits par `schemas.py` |
| `CLAUDE.md` | les consignes pour les sessions de Claude Code qui modifieraient le dépôt |
| `.claude/settings.json` | réglage de Claude Code : aucun lien de session dans les commits ni les demandes de fusion |
| `pieces/fonts/` | EB Garamond (latin et latin étendu), licence OFL |
| `pieces/simplexe-i-II-technique.pdf` | pièce II, établie à partir du code de la version 2.0.1 (source dans `pieces/sources/`) |
| `pieces/simplexe-i-note-de-fabrication.pdf` | note de fabrication (recomposée chaque jour) |
| `pieces/simplexe-i-installation.pdf` | le mode opératoire d'installation dans un dépôt neuf, par le seul site de GitHub (source dans `pieces/sources/`) |
| `pieces/simplexe-i-reedition.pdf` | la notice de remplacement de la première dérive par la réédition, dans le même dépôt, par le seul site de GitHub (source dans `pieces/sources/`) |
| `pieces/simplexe-i-pieces-ecrites.zip` | le paquet téléchargé par le lien de la page |
| `.github/workflows/enregistrer.yml` | chaque heure, à hh:07 UTC : collecte (branche `main`), puis enregistrement (branche `archive`) |
| `.github/workflows/journal.yml` | chaque jour, dès la première occasion après minuit à Paris |
| `.github/workflows/origine.yml` | après un effondrement : rend l'origine de l'ère suivante, ou garde le diagnostic de l'échec (rien à faire le reste du temps) |

## Quarante-huit heures de retard

La page ne se connecte à rien hors du dépôt. Chaque heure, la collecte relève le vent solaire (NOAA) et les
modifications de la Wikipédia en français, et dépose un fichier par heure dans `donnees/` ; la page les joue avec
quarante-huit heures de retard : à 14 h 07, le ciel et l'encyclopédie d'avant-hier à 14 h 07. Les données sont ainsi
complètes et définitives, identiques pour tous, et aucun visiteur n'interroge la NOAA ni Wikipédia. Si une heure manque
(collecte en panne), la page joue la même heure du jour le plus récent présent, pour le vent et Wikipédia seulement :
une heure de remplacement ne donne jamais d'ère, de strate ni d'effondrement. Sans aucune mesure de vent, elle prend
la dernière des fichiers du dépôt, dans les 24 heures rejouées qui précèdent, sinon un vent calme. Le soleil de Nohant
est celui du jour, sans retard.

Sans l'état du monde de l'heure, la page garde le dernier état certain qu'elle a lu ; sans aucun, après l'origine,
elle attend, l'image effacée dans la nuit et la musique muette, et relit chaque minute ce qui manque. Elle ne garde
rien d'une visite à l'autre : tout se recompose à partir de l'heure et du dépôt.

## Paysage, portrait

L'image n'a pas de sens. Sur un téléphone ou une tablette, quand on tourne l'appareil, la figure tourne en sens
contraire et reste tournée vers le monde ; la brume s'étend à tout l'écran dans les deux formats. L'inclinaison de
l'appareil fait glisser les brumes l'une contre l'autre (sur iPhone, après le premier toucher).

## L'origine et le départ

La dérive part de l'image d'origine à l'instant `ORIGINE` de la page (le 21 décembre 2026 à midi, heure de Paris). À cet
instant, l'image est exactement la fusion des cent tirages ; ensuite les tirages de l'heure montent par-dessus (63 %
du chemin en un jour, 95 % en trois), l'origine pâlit et ses neuf morceaux se disloquent. Passé ce départ, l'âge
prolonge la dérive sans borne fixe, de plus en plus lentement (une semaine, un mois, six mois) : figure plus disloquée,
brume plus tordue, origine plus effacée, musique plus mouvante. Tout est une fonction de l'heure : chaque visiteur voit le même état.

`ORIGINE` n'existe qu'à cet endroit : la collecte la lit dans la page. Le monde commence à exister dans le dépôt
quarante-huit heures avant elle, quand la collecte traite la première heure de données qui sera jouée à l'origine. On
peut changer `ORIGINE` tant qu'aucune heure n'a été traitée à partir de l'ancienne ni de la nouvelle origine ; après,
la collecte refuse de continuer (diagnostic dans *Actions*) jusqu'à ce que la valeur soit remise.

## L'effondrement

Deux horloges : l'âge du logiciel (les strates, leur tassement, la pesanteur résiduelle) et l'âge de l'ère (le départ,
la dislocation, la torsion, la brume), qui repart de zéro à chaque effondrement. La charge monte chaque heure avec
l'activité de Wikipédia ; elle atteint 1 (maturité) quand l'ère a duré sa durée de référence (un an pour la première,
puis 1,5 fois la précédente), 2 à la saturation. Le Kp exigé passe de 8− à la maturité à 5− à la saturation. Aucune
chute avant un an d'âge, ni avant que l'ère ait duré autant que la précédente. La collecte calcule tout cela dans le
dépôt (`monde.py`) et l'écrit dans chaque fichier d'heure ; la page ne fait que le lire. Simulé sur 68 ans de Kp réel :
premier effondrement vers 1,3 an, puis 3, 1 et 1 par décennie, des ères de 1,3, 2,5, 4, 6,4, 10 ans… (pièce II).

Chaque effondrement emporte son justificatif (`monde/justificatifs/`), et la charge son livre heure par heure
(`monde/charge/`) ; l'enregistreur les recopie dans la branche `archive`, où ils restent quand `donnees/` a été vidé.
N'importe qui peut refaire la décision :
`python3 outils/verifier_effondrement.py monde/justificatifs/effondrement-01.json --livre monde/charge --donnees .`

L'état n'est jamais réinitialisé en silence : si `monde/etat.json` ou le registre manque, est illisible ou ne s'accorde
pas avec les traces, la collecte n'écrit rien et s'arrête en erreur, avec son diagnostic dans le résumé de la tâche.
Il revient au créateur de restaurer le fichier depuis l'historique Git.

Le seul mode technique de la page, `#rendu` (avec `#instant=AAAA-MM-JJTHH:MM:SSZ` et `#fige`), sert à GitHub pour rendre
l'origine d'une ère ; il n'affiche rien d'autre que l'image. Hors de `#rendu`, l'adresse ne change rien.

La musique suit le même départ : près de l'origine, elle joue surtout des airs de Fadette tels quels ; plus la dérive
s'éloigne, plus elle recompose leurs phrases selon le vent, le Kp, le soleil de Nohant et l'historique de Wikipédia.
Le navigateur n'autorise le son qu'après un geste : la page reste muette jusqu'au premier clic. La page n'a pas d'autre
geste : ni raccourci clavier, ni menu, ni plein écran, ni panneau caché ; seulement l'image, le titre et « doc ».

## Mise en place (une fois)

Pour remplacer la première dérive par la réédition dans le dépôt existant, suivre `pieces/simplexe-i-reedition.pdf`.
Pour un dépôt neuf, `pieces/simplexe-i-installation.pdf`, dont voici l'essentiel :

1. Créer un dépôt **public** (GitHub Pages gratuit) et y déposer tout ce dossier, à la racine, sur la branche `main`.
2. *Settings → Pages* : source « Deploy from a branch », branche `main`, dossier `/ (root)`.
3. *Settings → Actions → General → Workflow permissions* : « Read and write permissions ».
4. *Actions → Enregistrer l'heure → Run workflow* : dépose dans `donnees/` les heures des trois derniers jours que
   les services publics couvrent encore (le vent n'est gardé par la NOAA qu'un jour : déposer au plus tard 24 heures
   après `ORIGINE` − 48 h pour avoir le vent de toutes les heures). Les lancements suivants sont automatiques.
5. La branche `archive` naît avec le premier tirage ouvert à l'origine (hh:02 qui suit `ORIGINE`) ; la première
   édition du journal paraît la nuit suivante, et le paquet téléchargé par la page la comprend.

## Ce qui se passe ensuite, sans intervention

- **Chaque heure**, la collecte dépose le fichier de l'heure UTC achevée dans `donnees/` (branche `main`, ce qui
  republie la page) et retire ceux de plus de huit jours. Puis l'enregistreur ajoute à la branche `archive` l'heure de tirage achevée : article de tête,
  classes de Kp, graines, nuits, résumé du vent. Il rattrape jusqu'à 72 heures manquées, jamais avant le premier
  enregistrement, et ne réécrit jamais une ligne. L'archive vit dans une branche à part pour ne pas relancer la
  publication de la page à chaque heure.
- **Après un effondrement**, la tâche « Origine d'une ère » fait rendre par la page l'image du moment de la chute et la
  dépose dans `origine/` ; elle a quarante-huit heures pour le faire, puisque la chute est connue avant d'être vue.
  L'image n'est déposée qu'après contrôle de la page et du fichier ; sinon, rien n'est publié, le diagnostic est gardé
  comme artefact de la tâche, et le lancement suivant réessaie. Une origine déposée n'est jamais remplacée.
- **Chaque jour**, dès la première occasion après minuit à Paris (à la fin d'une collecte, ou par la
  planification de secours toutes les deux heures), le compositeur fait paraître l'édition datée de la pièce III
  (`pieces/editions/`), remplace la dernière édition et la note sous leur nom stable, et refait le paquet. Une édition
  parue n'est jamais recomposée. Il réactive aussi les trois planifications, que GitHub désactive dans un dépôt public
  après 60 jours sans activité.

## Ce qui revient au créateur

- **La pièce I** (doctrine et conception) : écrite sans IA, composée avec le skill des pièces écrites, déposée sous le
  nom `pieces/simplexe-i-I-doctrine.pdf`. Elle entre dans le paquet et dans la note dès la nuit suivante.
- **La pièce II** est à refaire quand le code change (elle décrit la version 2.0.1).
- **La maintenance patrimoniale**, une fois l'an si besoin : à la main seulement. Aucune tâche ne réécrit l'historique,
  ne compacte, ne force un envoi ni ne supprime de branche.
- **Le Cadastre** : liens vers le dépôt, la page, et les PDF stables de `pieces/`.

## Modifier avec Claude Code

Pour modifier le dépôt avec Claude Code, de préférence en ligne (claude.ai/code, dépôt relié au compte GitHub),
`CLAUDE.md` donne à la session les règles du dépôt : règles du logiciel inchangées sans demande, traces et archives
intouchables, travail sur une branche et demande de fusion relue avant d'entrer dans `main`, aucune réécriture de
l'historique, essais sur copie. Dans une session en ligne, les commits sont faits sous l'identité de Claude et signés
par Anthropic ; la demande de fusion et la fusion passent par le compte GitHub du dépôt. Garder cochées, dans
*Settings → Emails* du compte, « Keep my email addresses private » et « Block command line pushes that expose my
email ». Avant une fusion, relire l'auteur et le message des commits proposés.

## Vérifier

- *Actions* : les trois planifications tournent ; un lancement manuel de « Journal d'exécution » avec « forcer »
  recompose l'édition du jour.
- La branche `archive` grossit d'un fichier par jour de Paris ; elle porte `derive.json` à sa racine, et, après un
  effondrement, `justificatifs/`, `charge/` et `origines/`.
- Une croix rouge sur « Enregistrer l'heure » avec « Collecte arrêtée » dans son résumé : l'état du monde n'a pas pu
  être repris ; rien n'a été écrit. Lire le diagnostic avant toute chose.
- La page, ouverte au même moment dans deux navigateurs différents, montre la même image : la dérive ne dépend que de
  l'heure et des données publiques, sans aucun à-coup.
