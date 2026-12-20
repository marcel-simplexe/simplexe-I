# Consignes pour Claude Code

Ce dépôt est Simplexe I, un logiciel de Marcel Simplexe : la courbe de Peano traitée selon le procédé simplexe, en
dérive déterministe, publiée par GitHub Pages. Ce fichier est public : il ne contient et ne doit jamais contenir
aucune information personnelle. Lire aussi `LISEZMOI.md` et la pièce II (`pieces/sources/II-technique.tex`), qui
décrivent le fonctionnement complet.

## Principe à ne jamais rompre

GitHub collecte et calcule, le navigateur restitue. Seule la collecte horaire (`.github/workflows/enregistrer.yml`,
`outils/collecter.py`) appelle des données externes (NOAA SWPC, Wikipédia en français) ; elle dépose une heure UTC
par fichier dans `donnees/`, avec l'état du monde calculé par `outils/monde.py`. La page (`index.html`) ne lit que
les fichiers du dépôt, 48 heures après les instants qu'ils décrivent : à un même instant, tous les visiteurs voient la
même image et entendent la même musique. Elle ne se connecte à aucun autre site et ne recueille rien sur ses
visiteurs (ni cookie, ni mesure d'audience). Depuis la version 2.0.1, elle ne garde rien d'une visite à l'autre : ni
stockage local, ni stockage de session, ni IndexedDB, ni cookie, ni service worker. Ne pas en ajouter ; la mémoire en
cours d'exécution (variables de la page) suffit.

Les décisions qui font l'histoire (charge, effondrement, strate, origine d'une ère) sont prises dans GitHub Actions et
consignées dans le dépôt avec de quoi les vérifier ; le navigateur ne fait que restituer. Rien de ce que fait un visiteur
(appareil, présence, durée, son, gestes) ne décide d'un événement. L'absence d'une information n'est jamais tenue pour
la preuve qu'un événement n'a pas eu lieu : sans état certain, la page attend, elle n'invente pas d'ère.

## Ce qu'il ne faut jamais faire sans demande explicite du créateur de logiciels

- Changer une règle du logiciel : le procédé pictural et musical de la page, le retard de 48 heures, la graine, la
  règle d'effondrement (objet `REGLE` de la page et `outils/monde.py` : horloges, charge, Kp exigé, chute, strates,
  pesanteur), les constantes de `outils/collecter.py` et de `outils/simplexe.py`. En cas de doute, demander.
- Changer `ORIGINE` dans `index.html` une fois le lancement passé (la collecte la lit dans la page).
- Toucher à la pièce I (`pieces/simplexe-i-I-doctrine.pdf` et sa source) : elle est écrite par le créateur de
  logiciels, sans IA ; ne rien corriger, même une coquille (la signaler dans la réponse).
- Recomposer ou modifier une édition parue du journal (`pieces/editions/`, `pieces/sources/III-journal.tex`), la
  note de fabrication (`pieces/sources/note-de-fabrication.tex`) ou le paquet à la main : ils sont composés par
  `outils/journal.py`, lancé par GitHub. Le texte de la part du créateur
  (`pieces/sources/conception-createur.tex`) ne se modifie que sur sa demande.
- Écrire dans les traces qui font preuve, que seules les tâches de GitHub écrivent : `donnees/`, `monde/` (état,
  registre, `justificatifs/`, livre de la charge `charge/`, `origines.json`), `origine/ere-NN.jpg`, la branche `archive`.
  Ne jamais réparer à la main un état du monde que la collecte refuse de reprendre : rapporter son diagnostic au
  créateur, qui décide (restauration depuis l'historique Git).
- Toucher à la branche `archive-premiere-derive` (l'archive heure par heure de la première dérive, prolongée jusqu'à sa
  clôture) : elle est lue par le journal, jamais écrite.
- Modifier `archives/` : la première dérive y est conservée telle quelle (voir `archives/LISEZMOI.md`).
- Lancer `outils/journal.py --initial` après la première édition : il recomposerait la note sans le registre des
  éditions.

## Deux codes qui doivent rester identiques

- La règle d'effondrement existe trois fois : `REGLE` et l'état dans `index.html`, `outils/monde.py`, et la
  vérification indépendante `outils/verifier_effondrement.py` (qui lit les constantes dans le justificatif mais refait
  les formules). Toute modification demandée se fait partout, avec les mêmes nombres, et se vérifie sur une copie.
- La graine, la nuit et la clé d'heure existent deux fois : dans la page et dans `outils/simplexe.py`.

## Git

- Travailler sur une branche de session et proposer une demande de fusion. Ne jamais envoyer directement sur
  `main` : la page publiée est servie depuis `main`, et le créateur relit avant de fusionner.
- Ne jamais réécrire l'historique (pas de `rebase` de commits déjà envoyés, pas de `reset` sur une branche publiée,
  pas d'`amend` d'un commit envoyé), ne jamais forcer un envoi (`push --force`), ne jamais supprimer ni renommer de
  branche, ne jamais toucher aux branches `archive` et `archive-premiere-derive`.
- Ne créer aucun mécanisme automatique de réécriture de l'historique, de compactage, d'envoi forcé ou de suppression de
  branche. La maintenance patrimoniale (annuelle) relève du seul créateur, à la main.
- `main` reçoit les dépôts des tâches : chaque heure (`donnees/`, `monde/`), chaque nuit (`pieces/`), et après un
  effondrement (`origine/`, `monde/`). Partir de la dernière version de `main`. Les modifications de code n'entrent
  pas en conflit avec ces dépôts.

## Identité et confidentialité

- Le créateur n'est désigné que par son pseudonyme, Marcel Simplexe, et seulement là où il figure déjà (adresse du
  dépôt, nom des commits des tâches). Ne jamais écrire, demander ni deviner un nom civil, une adresse électronique
  personnelle ou une information de compte.
- Ne jamais inscrire de lien ni d'identifiant de session ou de conversation, nulle part (fichiers, commentaires,
  commits, demandes de fusion, documents). `.claude/settings.json` (`attribution.sessionUrl: false`) l'empêche dans
  les commits et les demandes de fusion : ne pas le retirer.
- Garder les mentions ordinaires d'attribution à Claude (Anthropic), dont `Co-Authored-By`, et la transparence de la
  note de fabrication sur le recours à l'IA.
- Les tâches de GitHub déposent sous le nom « Marcel Simplexe » avec l'adresse sans réponse du robot de GitHub
  (`41898282+github-actions[bot]@users.noreply.github.com`) : ne pas changer ces lignes.
- Avant d'envoyer, relire les métadonnées : `git log --format='%an <%ae> / %cn <%ce>%n%B' origin/main..HEAD`.

## Vocabulaire

Partout (code, commentaires, LISEZMOI, pièces, messages de commit) : « le créateur de logiciels », puis « le
créateur » ; ce qu'il produit, ce sont des « logiciels ». Jamais « auteur », « artiste », « œuvre ». Tout est en
français.

## Versions

- La page porte `VERSION_APP` (à côté de `NOM_APP`) ; chaque programme, une constante `VERSION = "x.y.z"` et une
  ligne d'historique en commentaire, sans date. Incrémenter à chaque modification, même d'une ligne.
- Reporter toute nouvelle version dans la section « Versions » de la pièce II. Aucune version ne porte de date ;
  seules les éditions du journal sont datées, par `journal.py`.

## Essais

- Toujours sur une copie du dépôt (`cp -r . /tmp/essai`), jamais dans le dépôt. Aucun événement fictif ne doit
  entrer dans les traces de production.
- La page se met à l'épreuve sans rien changer, par son seul mode technique : `index.html#rendu&instant=2027-03-01T12:00:00Z`,
  avec `&fige` pour arrêter l'horloge (servir la copie avec `python3 -m http.server`). Hors de `#rendu`, l'adresse ne
  change rien. La page n'a que l'image, le titre « simplexe-I », le lien « doc » et le clic qui donne la musique : ne
  jamais y ajouter de raccourci, de menu, de panneau ni de geste caché. Avec `#rendu`, `window.__simplexeRendu()` donne
  le relevé de la page (état, origine, tirage, erreurs) que lit `outils/rendre_origine.py`.
- Un effondrement se vérifie sans le programme qui l'a décidé :
  `python3 outils/verifier_effondrement.py monde/justificatifs/effondrement-01.json --livre monde/charge --donnees .`
- La règle d'effondrement se simule sur le Kp historique dans `outils/simulation/` (voir son `LISEZMOI.md`).
- Dire clairement ce qui a été essayé et ce qui ne l'a pas été ; ne jamais présenter comme vérifié ce qui est
  seulement déduit du code.

## Documentation

Après une modification, mettre en cohérence : `LISEZMOI.md`, la pièce II, les schémas de la pièce II si les données
ou leurs effets changent, les commentaires du code. La pièce II décrit ce que le code fait, sans juger ; un défaut
constaté y est décrit sobrement. Les pièces ne sont pas signées : aucun nom en page de titre, champ Author du PDF
vide.

Refaire les schémas, recompiler la pièce II, puis refaire le paquet téléchargé par la page (XeLaTeX et
`rsvg-convert` nécessaires ; la police est dans `pieces/fonts/`) :

```
cd pieces/sources/schemas && python3 schemas.py . && for f in schema-*.svg; do rsvg-convert -f pdf -o "${f%.svg}.pdf" "$f"; done && cd ../../..
d=$(mktemp -d) && cp outils/simplexe-piece.cls "$d"/ && cp -r pieces/fonts "$d"/ && mkdir "$d"/schemas \
  && cp pieces/sources/schemas/*.pdf "$d"/schemas/ && cp pieces/sources/II-technique.tex "$d"/ \
  && (cd "$d" && xelatex -interaction=nonstopmode II-technique.tex >/dev/null && xelatex -interaction=nonstopmode II-technique.tex >/dev/null) \
  && cp "$d"/II-technique.pdf pieces/simplexe-i-II-technique.pdf
python3 -c "import sys; sys.path.insert(0, 'outils'); import journal; from pathlib import Path; print(journal.paquet(Path('pieces')))"
pdfinfo pieces/simplexe-i-II-technique.pdf | grep -E 'Pages|Author'      # Author doit être vide
```

Si XeLaTeX n'est pas disponible, modifier les sources seulement et le dire : le PDF de la pièce II sera à
recompiler.
