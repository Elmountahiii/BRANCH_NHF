# Répétition de soutenance VeriClaim

## Préparer une base de démonstration

Depuis la racine, exécuter `make setup` si les dépendances manquent. Dans le premier terminal, démarrer l’API avec une base SQLite neuve dans un répertoire temporaire.

```bash
demo_storage=$(mktemp -d "${TMPDIR:-/tmp}/vericlaim-demo.XXXXXX")
STORAGE_DIR="$demo_storage" DATABASE_URL= LLM_MODEL= VLM_MODEL= \
  .venv/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Dans un second terminal, lancer le portail et ouvrir [le portail local](http://localhost:5173). Vérifier que le bandeau indique **API en direct** et que la file est vide avant de charger les cas. Pour répéter à nouveau après clôture d’un dossier, relancer l’API avec un nouveau répertoire temporaire.

```bash
VITE_API_URL=http://127.0.0.1:8000 VITE_USE_MOCKS=false npm --prefix frontend run dev
```

## Déroulé proposé · 6 min 40

| Temps | Relais | Action et résultat attendu |
| --- | --- | --- |
| 0:00–0:40 | Dev A | Cliquer sur **Charger les cas de démo**. Montrer quatre dossiers, deux décisions automatiques et deux dossiers en revue. [01 · File des dossiers](screenshots/01-file-des-dossiers.jpg) |
| 0:40–2:05 | Dev A → Dev B | Ouvrir `CLM-SYN-001`. Montrer les pièces, l’onglet **Preuves** et les identifiants source. Expliquer la couverture en citant `C-01` et `C-05`, puis le montant éligible de **1 550 EUR** après franchise. [02 · Accord automatique](screenshots/02-accord-automatique.jpg) · [03 · Preuves et provenance](screenshots/03-preuves-et-provenance.jpg) |
| 2:05–2:50 | Dev A | Dans **Mode démo**, sélectionner **Retraiter sans devis**. Montrer le passage en revue humaine avec `C-03`. Sélectionner **Retraiter normalement** pour retrouver la décision automatique. [04 · Cas dégradé](screenshots/04-cas-degrade.jpg) |
| 2:50–3:40 | Dev B | Sur `CLM-SYN-003`, ouvrir **Incohérences** et montrer le score de **0,61**, le montant divergent, le devis antérieur au sinistre et l’écart de gravité. Sur `CLM-SYN-004`, montrer le refus automatique et la clause `C-02`. [05 · Signaux d’incohérence](screenshots/05-signaux-incoherence.jpg) · [06 · Exclusion mécanique](screenshots/06-exclusion-mecanique.jpg) |
| 3:40–5:55 | Dev A → Dev B | Sur `CLM-SYN-002`, saisir `Gestionnaire démo` et demander le devis. Le dossier reste **En revue**. Simuler la réception du devis en sélectionnant **Corriger…**, **Couvert**, puis **1 250,50 EUR**, avec un motif qui précise la simulation. Recharger la page pour montrer la décision du gestionnaire à côté du résultat du pipeline et le bouton **Mode démo** désactivé. [07 · Demande de pièces](screenshots/07-demande-de-pieces.jpg) · [08 · Décision du gestionnaire](screenshots/08-decision-du-gestionnaire.jpg) |
| 5:55–6:40 | Dev B | Ouvrir **Analytique**. Distinguer les **50 %** d’automatisation des quatre cas de démonstration et les mesures des jeux d’évaluation. Citer un résultat et une limite avant de conclure. [09 · Analytique](screenshots/09-analytique.jpg) · [Limites](../report/limitations.md) |

## Chiffres à annoncer

| Mesure | Développement | Test figé |
| --- | ---: | ---: |
| Couverture et parcours corrects | 17/20 (85 %) | 36/40 (90 %) |
| Clauses attendues retrouvées | 20/26 (76,9 %) | 40/48 (83,3 %) |
| Brouillons simulés avec citation inventée rejetés | 4/4 | 6/6 |
| Décisions avec au moins une citation finale invalide | 0/20 | 0/40 |
| Latence p95 du traitement local par dossier | 42,49 ms | 13,40 ms |

Les deux jeux ont produit une décision pour chaque dossier. Le coût d’API mesuré est de 0 EUR avec les modèles désactivés. Les captures proviennent d’une répétition sur l’API locale et une base temporaire. [Rapport d’évaluation](../../results/eval-report.md) · [Données de mesure](../../results/eval-report.json)
