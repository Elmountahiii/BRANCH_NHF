# Modèles

## Détection des dommages

| | Référence | Nouveau modèle |
| --- | --- | --- |
| Architecture | YOLOv8s-seg | YOLOv8m-seg |
| Origine | dépôt public de référence | entraîné par l'équipe sur Kaggle |
| Entraînement | 60 époques, image 640, lot 32 | 50 époques, image 640, lot 16, 2 GPU T4 |
| Fichier | environ 24 Mo | environ 55 Mo |

Le nouveau modèle est utilisé par défaut lorsque son fichier est présent ; sinon l'application revient au modèle de référence. Les poids ne sont pas stockés dans Git.

Pour chaque photo, l'application enregistre la présence d'un dommage, sa gravité (d'après la surface des masques), les types détectés et une confiance égale à la détection la plus forte. La décision utilise la présence, la gravité et la confiance ; les types sont enregistrés mais n'interviennent dans aucune règle.

La confiance était d'abord la moyenne des détections. Quelques détections faibles annulaient alors des détections nettes ; elle a été remplacée par la détection la plus forte.

## Autres composants

- Dessins SVG : lecture du titre et de la description à 0,60 de confiance. Le dessin vérifié du dossier `CLM-SYN-001` dispose d’une annotation manuelle, réservée au cas de démonstration.
- Devis PDF ou texte : extraction par expressions régulières, avec OCR pour les PDF sans texte.
- Clauses : classement par BM25.
- Décision et fraude : règles déterministes, sans apprentissage.
- LLM et modèle vision-langage : prévus en option, désactivés pendant les mesures.

Les bibliothèques Ultralytics sont sous licence AGPL-3.0, à prendre en compte avant toute diffusion.
