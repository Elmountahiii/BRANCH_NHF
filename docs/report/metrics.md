# Métriques

## Chaîne complète (sans LLM)

| Mesure | Développement (20) | Test (40) |
| --- | --- | --- |
| Exactitude de la couverture | 100 % | 100 % |
| Exactitude du parcours | 100 % | 100 % |
| Taux de revue humaine | 65 % (13/20) | 72,5 % (29/40) |
| Rappel des clauses requises | 100 % (26/26) | 100 % (48/48) |
| Rappel des états d'erreur attendus | 100 % (6/6) | 100 % (15/15) |
| Fraude : précision et rappel | 100 % (5/5) | 100 % (10/10) |
| Citations invalides | 10 % (2/20) | 7,5 % (3/40) |
| Durée moyenne par dossier | 203 ms | 159 ms |
| Coût d'API | 0 € | 0 € |

Les citations invalides correspondent exactement aux fausses références injectées par le test (2 puis 3), toutes détectées. Les durées concernent surtout des dessins synthétiques, pas des photos réelles. Taux d'échec par agent : non mesuré.

## Détection des dommages (VehiDE, 2 322 photos)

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
