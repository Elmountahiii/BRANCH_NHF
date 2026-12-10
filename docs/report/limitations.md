# Limites

## Évaluation

- Les 100 % obtenus portent sur des cas synthétiques construits à partir des mêmes règles que le système.
- La confiance des dessins synthétiques a été fixée par l'équipe à la valeur du seuil, afin que les dossiers complets soient traités automatiquement.
- Aucun sinistre réel n'a été évalué.

## Vision

- Au seuil de 0,7, près de la moitié des photos de véhicules endommagés partent en revue humaine.
- Le nouveau modèle apporte un gain faible et fait moins bien sur certaines photos.
- Les fausses alertes sur véhicules intacts ne sont pas mesurées.
- La zone endommagée n'est pas fournie par le détecteur : la cohérence de zone repose sur la description et le devis.
- Le texte incrusté dans les photos (date, plaque) n'est pas lu.

## Fonctionnel

- Une date de sinistre située dans le futur n'est pas refusée.
- Aucune donnée n'alimente la date de déclaration : le signal de déclaration tardive ne se déclenche pas dans l'application.
- Les lettres sont très courtes.
- La police et les clauses sont synthétiques et peu nombreuses.

## Sécurité et exploitation

- L'API n'a ni authentification ni gestion des rôles : le nom du gestionnaire est saisi librement.
- La taille totale d'une requête n'est limitée qu'après sa réception.
- Les fichiers et la base sont stockés localement, sans chiffrement ni politique de conservation des données personnelles.
- Les traitements sont exécutés un par un, de manière synchrone.
