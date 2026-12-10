# Métriques

## Chaîne complète (sans LLM)

| Mesure | Développement (20) | Test (40) |
| --- | --- | --- |
| Exactitude de la couverture | 85 % (17/20) | 90 % (36/40) |
| Exactitude du parcours | 85 % (17/20) | 90 % (36/40) |
| Taux de revue humaine ou spécialisée | 80 % (16/20) | 82,5 % (33/40) |
| Rappel des clauses requises | 76,9 % (20/26) | 83,3 % (40/48) |
| Rappel des états d'erreur attendus | 100 % (6/6) | 100 % (15/15) |
| Fraude : précision et rappel | 100 % (5/5) | 100 % (10/10) |
| Brouillons simulés rejetés pour citation invalide | 4/4 | 6/6 |
| Décisions avec citations finales invalides | 0/20 | 0/40 |
| Durée moyenne par dossier | 69,38 ms | 5,79 ms |
| Coût d'API | 0 € | 0 € |

Le test injecte des citations inventées dans les brouillons. Chaque cas concerné provoque deux tentatives, toutes rejetées. Les durées couvrent des dossiers majoritairement illustrés par des dessins synthétiques. Le taux d’échec par agent est non mesuré. [Rapport des deux jeux](../../results/eval-report.md)

## Détection des dommages (VehiDE, 2 322 photos)

Mesures du run Kaggle consignées par l’équipe. [Résultats du modèle](../../results/damage-model-eval.json)

| Mesure | YOLOv8s | YOLOv8m |
| --- | --- | --- |
| mAP50 des boîtes | 0,510 | 0,517 |
| mAP50 des masques | 0,477 | 0,476 |
| Dommage trouvé à 0,25 | 91,8 % | 93,0 % |
| Dommage trouvé à 0,5 | 74,4 % | 76,3 % |
| Dommage trouvé à 0,7 (seuil utilisé) | 50,9 % | 54,5 % |

Fausses alertes sur véhicules intacts : non mesuré.

## Lecture

Les résultats de la chaîne montrent que le système suit ses règles sur des cas synthétiques construits à partir des mêmes spécifications. Ils ne mesurent pas sa fiabilité sur de vrais sinistres.

Sources : `results/eval-report.json`, `results/damage-model-eval.json`.
