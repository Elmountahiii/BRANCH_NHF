# Checklist de rendu

## Éléments vérifiés

- [x] Instructions d’installation et commandes de reproduction. [Guide](README.md#reproduire-la-démonstration-et-lévaluation)
- [x] Prototype exécuté sur les quatre dossiers de référence avec l’API et une base SQLite neuve. [File des dossiers](docs/demo/screenshots/01-file-des-dossiers.jpg)
- [x] Schéma EvidenceStore et décision citant ses preuves. [Schéma](contracts/evidence-store.schema.json) · [Preuves à l’écran](docs/demo/screenshots/03-preuves-et-provenance.jpg)
- [x] Score de risque expliqué par des incohérences citables. [Signaux](docs/demo/screenshots/05-signaux-incoherence.jpg)
- [x] Cas dégradé et revue humaine. Le devis manquant déclenche la revue, la demande de pièces garde le dossier ouvert et le résultat du gestionnaire persiste après rechargement. [Cas dégradé](docs/demo/screenshots/04-cas-degrade.jpg) · [Décision du gestionnaire](docs/demo/screenshots/08-decision-du-gestionnaire.jpg)
- [x] Protocole et chiffres vérifiés sur les deux jeux d’évaluation. [Rapport](results/eval-report.md)
- [x] Limites, coût, latence et risques documentés. [Limites](docs/report/limitations.md)
- [x] Déroulé de 6 min 40 et captures prêts pour la soutenance. [Déroulé et captures](docs/demo/README.md)
- [x] Dossiers et captures de démonstration synthétiques. Contrôle local des chemins sensibles et des motifs courants de secrets dans les sources versionnées effectué.

## Avant l’envoi

- [ ] Répéter le déroulé à deux avec le chronomètre.
- [ ] Remettre le lien du dépôt et les pièces demandées via le canal de rendu de l’équipe.

## Format de demonstration

1. Presenter le dossier entrant.
2. Montrer les sorties des specialistes.
3. Montrer l'EvidenceStore et les identifiants de preuves.
4. Afficher la decision, les citations et le score de fraude.
5. Executer un cas degrade et expliquer le comportement attendu.

## Questions de soutenance

- Quelle partie est deterministe et quelle partie est probabiliste ?
- Comment empechez-vous l'arbitre d'utiliser une piece brute ?
- Comment detectez-vous une citation inventee ?
- Quels cas doivent obligatoirement etre transmis a un humain ?
- Qu'avez-vous mesure, et quelles erreurs restent non mesurees ?
