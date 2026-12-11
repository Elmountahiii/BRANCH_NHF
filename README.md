# VeriClaim Hackathon

VeriClaim est un prototype de tri et d'arbitrage de sinistres d'assurance. Le systeme recoit un dossier de sinistre automobile et produit une decision traceable, un score de risque de fraude et un projet de lettre.

Ce depot est le kit de depart des equipes. Il contient le sujet, le perimetre recommande, les contrats d'echange, un dossier de demonstration et la grille d'evaluation.

## Demarrage rapide

1. Lire [BRIEF.md](BRIEF.md), puis choisir un niveau d'ambition.
2. Prendre connaissance du contrat [contracts/evidence-store.schema.json](contracts/evidence-store.schema.json).
3. Executer la chaine sur [data/sample-claim](data/sample-claim/).
4. Mesurer le resultat avec [EVALUATION.md](EVALUATION.md).
5. Pour noter les equipes, suivre [EVALUATOR_GUIDE.md](EVALUATOR_GUIDE.md).
6. Completer [SUBMISSION.md](SUBMISSION.md) avant la soutenance.
7. Pour le workflow des branches et les acces directs, suivre [COLLABORATION.md](COLLABORATION.md).
8. Pour les resultats et metriques a fournir, suivre [RESULTS_EXPECTATIONS.md](RESULTS_EXPECTATIONS.md).

## Reproduire la démonstration et l’évaluation

### Lancer l’application avec l’analyse des photos

Sur macOS ou Linux, installez Node.js et `make`, ainsi que `uv` ou Python 3.13.
Placez les poids YOLO de l’équipe dans `models/best_new.pt`, ou indiquez leur
chemin dans `IMAGE_YOLO_WEIGHTS`. Depuis la racine du dépôt, lancez :

```bash
./run-vericlaim.sh
```

Le script installe les dépendances dans `.venv-vision`, vérifie les poids et
démarre l’API et le frontend. Ouvrez [VeriClaim](http://localhost:5173) et
joignez une photo JPG ou PNG à un dossier de test. Pour relancer un dossier
déjà soumis, choisissez **Mode démo → Retraiter normalement**. Arrêtez les
serveurs avec `Ctrl+C`. Pour une démonstration avec les illustrations
synthétiques, `make run` reste disponible.

### Lancer les cas synthétiques en ligne de commande

Installez Python et `make`, puis lancez les commandes suivantes depuis la racine. Le premier `make demo` installe les dépendances Python dans l’environnement local avec `uv` ou `pip`. La démonstration affiche les décisions, le parcours, le risque et les citations des quatre cas de référence avec les modèles de langage désactivés.

```bash
LLM_MODEL= VLM_MODEL= make demo
LLM_MODEL= VLM_MODEL= make demo CASE=CLM-SYN-001
source .venv/bin/activate
LLM_MODEL= VLM_MODEL= OCR_LANG=eng python -m eval.run_eval --split dev
LLM_MODEL= VLM_MODEL= OCR_LANG=eng python -m eval.run_eval --split test
```

Sous Windows, utilisez l’environnement `.venv-win` créé par `make` et videz les variables `LLM_MODEL` et `VLM_MODEL` dans votre shell avant de lancer les commandes. Les deux exécutions alimentent le même rapport et écrivent les résultats de chaque dossier dans `results/eval/`. Les tentatives simulées de citation inventée servent à vérifier le rejet des brouillons. Le taux de citations finales invalides est calculé séparément sur les décisions rendues. Le taux d’échec par agent est non mesuré. [Rapport d’évaluation](results/eval-report.md)

Les dossiers d’évaluation contiennent leurs propres copies des illustrations SVG. L’agent lit leurs métadonnées à 0,60 de confiance. Certaines variantes du dossier couvert passent donc en revue humaine au seuil de 0,70.

Un jeu de dix dossiers étiquetés avant exécution complète ces mesures avec des photos publiques, des PDF scannés et des contrôles par champ. [Reproduire le benchmark indépendant](eval/independent/README.md) · [Réévaluation et verdict de rendu](docs/report/axa-evaluation.md)

### Vérifier les agents OCR et YOLO

- **OCR**. Installez Tesseract et vérifiez que `tesseract --list-langs` affiche `eng`. Sur macOS, `brew install tesseract` fournit ce modèle de langue. Avec l’environnement Python activé, lancez `OCR_LANG=eng LLM_MODEL= python -m pytest -q -rs tests/test_document_agent.py::test_scanned_pdf_uses_ocr` pour vérifier le montant, la date et la zone du devis scanné. [Formule Tesseract](https://formulae.brew.sh/formula/tesseract)
- **YOLO**. Dans un environnement Python compatible avec PyTorch, installez `requirements.txt` et `ultralytics`. La vérification a utilisé Python 3.13. Placez les poids d’entraînement de l’équipe dans `models/best_new.pt` ou définissez leur chemin avec `IMAGE_YOLO_WEIGHTS`. Téléchargez une photo de test de dommage automobile dans un répertoire local hors dépôt. La vérification utilise la photo « Damaged car door.jpg » publiée par Garitzko dans le domaine public. [Photo de test](https://commons.wikimedia.org/wiki/File:Damaged_car_door.jpg) · [Installation d’Ultralytics](https://docs.ultralytics.com/quickstart)

```bash
curl -fL 'https://upload.wikimedia.org/wikipedia/commons/e/e0/Damaged_car_door.jpg' -o /tmp/damaged-car-door.jpg
python - /tmp/damaged-car-door.jpg <<'PY'
import sys
from vericlaim.agents.image_agent import run

evidence, errors = run(sys.argv[1], backend="yolo")
assert not errors and evidence is not None, errors
assert evidence.attributes["backend"] == "yolo" and evidence.attributes["damage_detected"]
print(evidence.model_dump_json())
PY
```

## Travail demande aux equipes

Construire un prototype qui transforme un dossier de sinistre automobile en decision exploitable et verifiable.

Le prototype doit au minimum :

- recevoir et valider un dossier de sinistre ;
- analyser au moins deux modalites, par exemple formulaire + image ou formulaire + document ;
- produire des conclusions structurees dans l'EvidenceStore ;
- rechercher les clauses pertinentes du contrat et citer les preuves utilisees ;
- calculer un score de risque de fraude avec des signaux explicables ;
- prendre une decision ou orienter le dossier vers une revue humaine ;
- gerer au moins un fichier manquant, une information contradictoire ou une sortie invalide ;
- fournir une demonstration, des tests et des mesures ;
- documenter les choix techniques, les limites, la latence et le cout estime.

Les equipes peuvent choisir le niveau de base, intermediaire ou avance decrit dans [BRIEF.md](BRIEF.md). Elles doivent privilegier une chaine complete et mesuree plutot qu'une couverture superficielle de toutes les modalites.

## Dataset principal recommande

Le projet recommande **VehiDE** pour l'analyse des dommages automobiles. Il contient environ 13 945 photos haute resolution et plus de 32 000 instances annotees. La page du dataset indique une licence Apache 2.0. Les instructions de telechargement reproductibles sont dans [data/vehide/README.md](data/vehide/README.md).

Les images ne sont pas incluses dans GitHub en raison de leur taille ; chaque equipe les telecharge localement.

Le pack de cas synthetiques inclut aussi des declarations, polices, clauses de contrat et resultats attendus pour tester le flux complet : [data/synthetic-dataset/README.md](data/synthetic-dataset/README.md).



## Principes non negociables

- Les donnees de demonstration sont synthetiques : ne jamais deposer de donnees personnelles reelles.
- L'arbitre ne lit que l'EvidenceStore, jamais les pieces brutes.
- Toute affirmation de decision doit citer un `evidence_id` existant.
- Une sortie invalide doit etre rejetee explicitement et rester observable.
- Les secrets restent dans un fichier `.env` local et ne sont jamais commites.

## Structure

```text
BRIEF.md                 Sujet et objectifs
ARCHITECTURE.md          Architecture cible et flux de demo
DATASETS.md              Donnees autorisees et regles de confidentialite
EVALUATION.md            Mesures et grille de notation
SUBMISSION.md            Checklist de rendu des equipes
EVALUATOR_GUIDE.md       Procedure de notation commune
contracts/               Contrats JSON de l'interface entre agents
data/sample-claim/       Dossier synthetique de demonstration
data/synthetic-dataset/  Cas, polices et contrat synthetiques
data/vehide/             Instructions pour le dataset image principal
```

## Services optionnels

Une implementation locale est acceptable. Les services suivants sont facultatifs : un fournisseur LLM, Supabase pour la persistance et Langfuse pour la tracabilite. Les equipes doivent documenter leurs choix et les limites de leur prototype.

## Licence des donnees

Chaque equipe doit verifier la licence des jeux de donnees externes utilises et l'indiquer dans sa presentation. Le dossier `data/sample-claim` est synthetique et fourni uniquement pour la demonstration.
