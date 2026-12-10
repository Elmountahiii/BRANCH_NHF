# Améliorations

## Priorité 1 : mesurer ce qui manque

- Constituer un jeu de photos de véhicules intacts et mesurer les fausses alertes.
- Choisir le seuil de confiance à partir de ces mesures, plutôt que de le conserver à 0,7 par convention.
- Évaluer sur des dossiers anonymisés validés par un gestionnaire.

## Priorité 2 : combler les lacunes fonctionnelles

- Refuser ou renvoyer en revue les dates de sinistre futures.
- Enregistrer la date de déclaration pour activer le signal correspondant.
- Lire la date incrustée dans les photos et la comparer à la date déclarée.
- Produire des lettres motivées, avec les clauses et les montants.
- Utiliser les types de dommages détectés dans les contrôles de cohérence avec le devis.

## Priorité 3 : préparer une mise en production

- Ajouter l'authentification, les rôles et la traçabilité des utilisateurs.
- Traiter les dossiers en file d'attente asynchrone.
- Passer à PostgreSQL, stocker les fichiers chiffrés et définir leur durée de conservation.
- Vérifier la compatibilité de la licence AGPL-3.0 avec l'usage prévu.

## Pistes ultérieures

- Entraîner le détecteur avec des images plus grandes et des photos intactes en exemples négatifs.
- Rechercher les photos antérieures visuellement similaires pour repérer les réutilisations. Cette fonction distincte justifierait une base vectorielle.
