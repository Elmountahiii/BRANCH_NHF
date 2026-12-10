# Données

## Dossiers synthétiques

- Quatre dossiers de démonstration (`CLM-SYN-001` à `004`) avec une police et cinq clauses synthétiques. Ils couvrent un sinistre pris en charge, un devis manquant, des incohérences et une exclusion.
- Un corpus d'évaluation généré avec une graine fixe (1729) : 20 cas de développement et 40 cas de test gelés. Les scénarios comprennent les pièces manquantes ou illisibles, les incohérences de montant et de date, les exclusions, les entrées malformées, une instruction cachée dans un document et une citation inventée.

Ces données ne contiennent pas de vrais assurés. Elles vérifient le comportement des règles, pas la performance sur des sinistres réels.

## Photos de dommages : VehiDE

- Jeu public sur Kaggle, licence Apache 2.0 selon sa page, environ 13 900 photos de véhicules endommagés avec contours annotés.
- Sept classes : bosse, déchirure, phare cassé, pièce manquante, rayure de peinture, trou, vitre brisée.
- Entraînement : 11 621 images listées, 11 607 utilisées (les fichiers corrompus sont ignorés).
- Validation : 2 324 images listées, 2 322 évaluées.

## Limites des données

- Le jeu ne contient que des véhicules endommagés : le taux de fausses alertes sur un véhicule intact n'est pas mesuré.
- Les photos essayées pendant la démonstration proviennent de VehiDE, certaines de la partie entraînement : elles ne constituent pas un test indépendant.
- Certaines photos portent un horodatage incrusté que le système ne lit pas.
- La répartition des données utilisée par le modèle de référence n'a pas été vérifiée.
