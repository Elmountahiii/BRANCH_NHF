# Architecture

VeriClaim trie des sinistres automobiles en une suite d'étapes fixes :

**fichiers du dossier → validation → agents (formulaire, document, image) → EvidenceStore → clauses, cohérence et fraude → arbitre → décision et lettre**

## Collecte des preuves

- La validation ne lève pas d'exception : un problème de chargement devient une anomalie.
- Les trois agents s'exécutent en parallèle, avec un délai maximal. Un échec devient un état d'erreur et le dossier reçoit quand même une décision.
- Chaque fait est une preuve avec identifiant, source et confiance (par exemple `ev-pdf-estimate-amount`).
- Une pièce manquante n'est pas une preuve : elle est signalée comme manquante.

## Décision

- L'arbitre reçoit uniquement l'EvidenceStore et le texte des clauses, jamais les fichiers.
- Couverture, parcours et montant viennent de règles ordonnées et déterministes : la première règle applicable l'emporte.
- Le score de fraude combine des signaux pondérés (noisy-OR) qui décrivent des incohérences, sans conclure à une fraude.
- Toute citation doit exister (preuve du dossier ou clause C-01 à C-05).
- Une exclusion peut s’appliquer avant la vérification des pièces. Ensuite, les pièces manquantes ou peu fiables conduisent à une revue humaine et les contradictions peuvent déclencher une revue spécialisée.

## Application

- Une API FastAPI exécute le traitement et enregistre dossiers et décisions dans SQLite.
- Le journal d'audit est en ajout seul : la base refuse sa modification et sa suppression.
- La décision d'origine est conservée lorsqu'un gestionnaire la corrige.
- L'interface React affiche la file d'attente, les preuves, les signaux, la lettre, la revue humaine et les métriques.

## Usage d'un LLM

Le LLM est facultatif et sert seulement à extraire des champs et rédiger des explications, avec validation et repli déterministe. Les mesures présentées ont été faites sans LLM.
