# Réévaluation VeriClaim après P0 et P1

**82/100 sur la grille du projet, contre 67/100 lors de l’audit initial. Prêt pour le rendu comme prototype automobile de hackathon.** Le score est une appréciation technique sur les pondérations des organisateurs. Le format actuel de démonstration dure 6 min 40. Il reste à le répéter à deux et à le ramener aux cinq minutes du pitch sur site. [Grille du projet](https://github.com/BendaoudHamza/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge/blob/main/EVALUATION.md) · [Programme du concours](https://axa-hackshield-hackathon.sec-dojo.com/) · [Checklist de rendu](../../SUBMISSION.md)

## Vérifications

- Les quatre cas de référence passent dans une installation Docker avec PostgreSQL neuf. On retrouve l’accord à 1 550 €, la revue pour pièce manquante, la revue spécialisée à 0,61 et le refus au titre de l’exclusion mécanique.
- Un assuré de test a déposé une photo, reçu la demande sur son dossier, puis ajouté son devis PDF scanné au même dossier. La demande est restée visible pendant une panne SMTP. Le gestionnaire a relancé le courriel après rétablissement de Mailpit. Le nouveau traitement a retrouvé le montant, la date et la zone avec Tesseract et a produit un accord à 1 180 €. Le premier traitement a été conservé en base et les deux pièces sont restées sur le dossier.
- La suite Python a donné 215 tests réussis et un test conditionnel ignoré, car Tesseract était installé. Le build et le lint du frontend ont réussi.

## Résultats du nouveau passage

| Mesure | Résultat |
| --- | ---: |
| Exactitude de la couverture et du parcours, développement | 17/20 chacun |
| Exactitude de la couverture et du parcours, test figé | 36/40 chacun |
| Clauses attendues, test figé | 40/48 |
| Exactitude de la couverture et du parcours, jeu indépendant | 9/10 chacun |
| Précision des accords automatiques, jeu indépendant | 2/2 |
| Rappel des accords automatiques, jeu indépendant | 2/3 |
| Montants admissibles exacts sur les accords rendus | 2/2 |
| Champs de devis exacts sur le jeu indépendant | 24/24, dont 6/6 issus de scans lisibles |
| Clauses citées appuyées par les preuves attendues | 10/10 |
| Clauses attendues effectivement citées et appuyées | 10/12 |
| Dossiers avec une citation inexistante, jeu indépendant | 0/10 |
| Revues fraude sur les cas bénins | 0/9 |
| Revues fraude attendues détectées | 1/1 |
| Photo avec constat de dommage exact | 5/6 |

Les quatre accords attendus du test figé restent en revue, car les illustrations SVG copiées sont sous le seuil de confiance. Dans le jeu indépendant, le cas `IND-02` a produit les trois champs OCR exacts. Une confiance YOLO de 0,27 a entraîné la revue et explique les deux clauses attendues absentes. Le détecteur a aussi signalé un dommage sur une photo intacte. Les contradictions du dossier correspondant ont maintenu la revue ordinaire. [Benchmark, protocole et sources](../../eval/independent/README.md) · [Résultats indépendants par dossier](../../results/independent-eval.json)

## Note par critère officiel

| Critère | Maximum | Audit initial | Réévaluation | Motif |
| --- | ---: | ---: | ---: | --- |
| Fonctionnement et complétude | 25 | 17 | **21** | Déploiement reproductible, recherche contractuelle en service, reprise après envoi de pièces. Les échéances du pipeline et les envois asynchrones restent perfectibles. |
| Approche multimodale | 20 | 13 | **17** | Formulaire, photo, PDF natif et PDF scanné passent par le flux courant. L’échantillon d’images et de mises en page reste étroit. |
| Fraude et décision | 15 | 10 | **12** | Les règles de couverture et les signaux sont vérifiables. Un seul cas positif indépendant et deux accords sur trois limitent la portée des résultats. |
| Évaluation et mesures | 15 | 10 | **12** | Labels fixés avant exécution, erreurs par dossier, mesures par champ et contrôle des clauses applicables. Coût matériel et latence sous charge non mesurés. |
| Traçabilité et explicabilité | 10 | 7 | **9** | Clauses trouvées et appliquées enregistrées, texte des accords déterministe, devis concurrents conservés, et dossier retraité sans effacer l’historique. Les contrôles restent propres à la police synthétique. |
| Code et documentation | 10 | 7 | **8** | Cas de régression, procédure de reproduction et contrat OpenAPI à jour. Les tests sous charge et la reprise durable d’un processus interrompu restent hors périmètre. |
| Présentation | 5 | 3 | **3** | Parcours reproductible du dépôt à la décision. Répétition chronométrée sur le format officiel à faire. |
| **Total** | **100** | **67** | **82** | |

## Limites à annoncer au jury

Les labels du jeu indépendant ont été rédigés à partir des pièces et de la police, sans consulter les conclusions du pipeline. Le jeu ne contient aucun vrai dossier d’assuré. Il n’a pas été relu par un gestionnaire externe et le recouvrement des photos publiques avec le jeu d’entraînement YOLO n’a pas été audité. Les chiffres évaluent la démonstration et ses erreurs. Une mise en production exigerait une validation sur des dossiers représentatifs, une calibration du détecteur et des mesures de fiabilité en exploitation.
