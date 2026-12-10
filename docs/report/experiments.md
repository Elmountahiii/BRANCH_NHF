# Expériences

## 1. Chaîne complète

Les 20 cas de développement puis les 40 cas de test gelés ont été traités sans LLM, sur processeur, avec la graine 1729. Les cas « citation inventée » injectent volontairement une fausse référence pour vérifier qu'elle est détectée.

La couverture et le parcours sont corrects pour 17 cas sur 20 en développement (85 %) et 36 sur 40 sur le test figé (90 %). Les écarts concernent des copies de l’illustration du dossier couvert. Leurs métadonnées donnent une confiance de 0,60, inférieure au seuil de 0,70. Le dossier de démonstration utilise une annotation vérifiée de l’illustration d’origine. [Résultats de la chaîne](../../results/eval-report.md)

## 2. Confiance des détections

Sur une photo, trois détections nettes (0,75 à 0,78) accompagnées de trois détections faibles (0,28 à 0,39) donnaient une moyenne de 0,56, sous le seuil de 0,7. La détection la plus forte (0,78) est désormais retenue.

## 3. Nouveau modèle de détection

Un premier entraînement a échoué par manque de mémoire GPU à la deuxième époque. Le second, après libération de la mémoire et réduction du lot à 16, a terminé les 50 époques en 3,7 heures.

Les deux modèles ont été évalués sur les mêmes 2 322 photos de validation. Le gain est faible (voir Métriques). Sur une des photos de démonstration, le nouveau modèle fait même moins bien : 0,58 contre 0,78, ce qui renvoie le dossier en revue humaine.

## 4. Test manuel dans l'interface

Un devis daté avant le sinistre et un montant déclaré différent du devis ont produit un score de risque de 0,55 et une revue spécialisée.
