# La simulation de la règle d'effondrement

Calibration de la règle de Simplexe I (version 2.0.0) sur le Kp réel, avant le lancement.

- `kp_tiers.u8` : le Kp tri-horaire définitif du GFZ, du 1er octobre 1957 au 20 juillet 2025, en tiers d'unité (un octet
  par tranche de trois heures), tiré du fichier SW-All de CelesTrak (<https://celestrak.org/SpaceData/>), sans
  exigence de licence (T. S. Kelso).
- `profil24.txt` : le profil horaire de l'activité de Wikipédia (moyenne 1), mesuré du 4 au 12 décembre 2026.
- `regle.c` : la règle, tranche par tranche, pour un lancement tous les N jours ; `gcc -O3 -o regle regle.c -lm`.
- `analyse.py`, `calib.py` : les mesures (premier effondrement, rythme par décennie, durée des ères, délai après la
  saturation, lancement à la même phase du cycle solaire que décembre 2026) ; `calib-retenue.json` : les résultats
  avec les valeurs retenues.
- `graphiques.py` : les graphiques de calibration.
- `vie-apercu.json` : la vie simulée jouée par l'aperçu (départ historique du 12 mai 1960) ;
  `apercu2.py`, `rendre.py` : l'aperçu jouable et le rendu de ses images, faits pour la page 2.0.0 ; la page 2.0.1 n'a
  plus le crochet d'aperçu ni `#vitesse`, et ces deux programmes ne s'y appliquent plus (gardés comme trace de la
  calibration).
