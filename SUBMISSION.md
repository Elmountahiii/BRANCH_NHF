# Checklist de rendu

**Verdict après P0 et P1** — prêt pour le rendu comme prototype automobile de hackathon. Réévaluation technique de **82/100** sur la grille du projet. [Évaluation actualisée](docs/report/axa-evaluation.md)

## Éléments vérifiés

- [x] Instructions d’installation et commandes de reproduction. [Guide](README.md#reproduire-la-démonstration-et-lévaluation)
- [x] Quatre dossiers de référence vérifiés via l’API sur une installation Docker avec PostgreSQL neuf. [Résultats](docs/report/axa-evaluation.md#vérifications)
- [x] Schéma EvidenceStore et décision citant ses preuves. [Schéma](contracts/evidence-store.schema.json) · [Preuves à l’écran](docs/demo/screenshots/03-preuves-et-provenance.jpg)
- [x] Score de risque expliqué par des incohérences citables. [Signaux](docs/demo/screenshots/05-signaux-incoherence.jpg)
- [x] Cas dégradé et revue humaine. L’assuré peut déposer le devis scanné sur le dossier initial, avec les deux traitements conservés en base. L’échec du courriel est visible et l’envoi peut être relancé. [Résultats](docs/report/axa-evaluation.md#vérifications)
- [x] Les deux jeux de perturbations ont été relancés. Un jeu indépendant ajoute des labels manuels, des photos publiques et des devis scannés. [Protocole](eval/independent/README.md) · [Résultats](results/independent-eval.json)
- [x] Limites, coût, latence et risques documentés. [Limites](docs/report/limitations.md)
- [x] Déroulé de 6 min 40 et captures disponibles. [Déroulé et captures](docs/demo/README.md)
- [x] Dossiers et captures de démonstration synthétiques. Contrôle local des chemins sensibles et des motifs courants de secrets dans les sources versionnées effectué.

## Avant l’envoi

- [ ] Ramener le déroulé à cinq minutes et le répéter à deux avec le chronomètre.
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
