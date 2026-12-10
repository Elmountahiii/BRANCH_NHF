# Limites et risques

## Représentativité

Les jeux de développement et de test figé contiennent respectivement 20 et 40 variantes synthétiques de dossiers automobiles, avec un contrat synthétique. L’exactitude de la couverture et du parcours atteint 85 % en développement et 90 % sur le test. Les écarts concernent des variantes de dossiers couverts dont l’illustration SVG copiée est lue à partir de ses métadonnées. Leur confiance est insuffisante pour une décision automatique et entraîne une revue humaine. [Résultats mesurés](../../results/eval-report.json) · [Règles de décision](../../.claude/context/spec.md)

## Extraction et décision

Les vérifications de YOLO sur une photo de dommage et de Tesseract sur un devis scanné démontrent que ces chemins d’extraction s’exécutent. Leur précision sur un corpus représentatif est non mesurée. Les poids YOLO et le moteur Tesseract sont des prérequis locaux pour ces deux vérifications. La validation VehiDE consignée par l’équipe contient des véhicules endommagés. Le taux de fausses alertes sur véhicules intacts est non mesuré. Les contrôles de cohérence orientent les dossiers litigieux vers un gestionnaire. La performance du score de risque sur des dossiers réels est non mesurée. [Reproduction des vérifications](../../README.md#reproduire-la-démonstration-et-lévaluation) · [Évaluation du détecteur](../../results/damage-model-eval.json)

## Citations et intervention humaine

Aucune décision publiée ne contient de citation invalide dans les deux jeux (0/20 et 0/40). La récupération des clauses attendues reste partielle (20/26 et 40/48). Les brouillons rejetés proviennent d’injections simulées (4/4 et 6/6). La justesse sémantique des explications d’un modèle de langage est non mesurée. La demande de pièces alimente le journal de la démonstration. Le nom du gestionnaire est déclaratif et le prototype utilise une base SQLite locale. [Résultats mesurés](../../results/eval-report.json) · [Contrat d’API](../../.claude/context/spec-api.md)

## Coût et latence

Le coût d’API est de 0 EUR avec les modèles de langage désactivés. La latence p95 du traitement local par dossier est de 42,49 ms en développement et de 13,40 ms sur le test figé. Ces mesures couvrent l’exécution sur la machine de test. La latence de bout en bout du portail, le coût matériel et le taux d’échec par agent sont non mesurés. [Résultats mesurés](../../results/eval-report.json)
