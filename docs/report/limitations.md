# Limites et risques

## Représentativité

Les jeux de développement et de test figé contiennent respectivement 20 et 40 variantes synthétiques de dossiers automobiles, avec un contrat synthétique. L’exactitude de la couverture et du parcours atteint 85 % en développement et 90 % sur le test. Les écarts concernent des variantes de dossiers couverts dont l’illustration SVG copiée est lue à partir de ses métadonnées. Leur confiance est insuffisante pour une décision automatique et entraîne une revue humaine. [Résultats mesurés](../../results/eval-report.json) · [Règles de décision](../../.claude/context/spec.md)

## Extraction et décision

Le jeu indépendant a retrouvé 24/24 champs de devis. Sur deux photos de véhicules intacts, YOLO a signalé un dommage sur l’une des deux. Le dossier correspondant est resté en revue. Ces effectifs ne permettent pas d’estimer la précision de l’extraction ni le taux de fausses alertes sur une population représentative. Les poids YOLO et Tesseract restent des prérequis. La performance du score de risque sur de vrais sinistres est non mesurée. [Résultats indépendants](../../results/independent-eval.json) · [Évaluation du détecteur](../../results/damage-model-eval.json)

## Citations et intervention humaine

Aucune décision publiée ne contient de citation inexistante dans les deux jeux de perturbations (0/20 et 0/40). Le rappel des clauses attendues reste partiel (20/26 et 40/48). Les brouillons rejetés proviennent d’injections simulées (4/4 et 6/6). La justesse sémantique des explications d’un modèle de langage est non mesurée. Avec des comptes activés, l’assuré peut ajouter les pièces au même dossier et le réviseur peut relancer un courriel échoué. Une interruption après acceptation du message par le serveur SMTP pourrait provoquer un doublon lors d’une relance. [Résultats mesurés](../../results/eval-report.json) · [Contrat d’API](../../.claude/context/spec-api.md)

## Coût et latence

Le coût d’API est de 0 EUR avec les modèles de langage désactivés. La latence p95 du traitement local par dossier est de 42,49 ms en développement et de 13,40 ms sur le test figé. Ces mesures couvrent l’exécution sur la machine de test. La latence de bout en bout du portail, le coût matériel et le taux d’échec par agent sont non mesurés. [Résultats mesurés](../../results/eval-report.json)
