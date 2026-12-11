# Benchmark indépendant v1

Dix dossiers fictifs et six photos publiques distinctes. Les documents ont été rédigés pour ce jeu. Les résultats attendus ont été attribués par lecture des pièces et de la police synthétique avant le premier passage du pipeline. Les labels sont séparés des entrées et le pipeline ne les reçoit pas. Le jeu ne reprend aucun dossier, photo ou devis du développement, du test figé ou du test exploratoire P0. Le chevauchement avec les données d’entraînement du modèle n’a pas été audité. Les labels n’ont pas été revus par un gestionnaire externe.

[Entrées, sources et licences des photos](inputs.json) · [Labels et justifications](labels.json) · [Résultats par dossier](../../results/independent-eval.json)

## Reproduction

Installer Tesseract avec la langue `eng` et les dépendances YOLO. Fournir les poids locaux de l’équipe, comme dans le guide de lancement.

```bash
LLM_MODEL= VLM_MODEL= OCR_LANG=eng python -m eval.run_independent \
  --assets /tmp/vericlaim-independent-assets --fetch
```

Le premier passage télécharge les photos autorisées et contrôle leurs empreintes SHA-256. Les exécutions suivantes utilisent les fichiers locaux avec le même contrôle d’empreinte. Les documents PDF sont générés localement à partir des textes du manifeste. Les poids, les photos et la configuration de l’ordinateur figurent dans les données de reproduction ou sont identifiés par empreinte.

## Lecture

- L’exactitude de la couverture et du parcours utilise les dix dossiers. La précision des accords utilise les accords rendus. Le rappel utilise les accords attendus.
- L’extraction est comparée par valeur de champ sur les huit devis contenant des valeurs attendues. L’image est évaluée séparément sur les six photos.
- Le contrôle des clauses compare les clauses citées aux clauses applicables définies pour chaque cas et aux preuves requises. Pour la franchise, il contrôle aussi le montant extrait et le montant admissible. Il ne note pas la prose d’un LLM.
- Le taux de revue fraude sur les cas bénins mesure une erreur d’orientation, et le seul cas positif représente une incohérence matérielle construite. Ce jeu étroit ne mesure pas un taux de fraude réel.
