# Audit des données du hackathon

**Les scores publiés dans `static/data/scores-*` sont impropres à une décision locale.** Pour la pomme de terre à Soubergues (PRA 30415, RCP2.6, H1), la variation de l’indice passe de +0,2037 à −0,7700 quand on rattache les points météo à leur région par identifiant. Le changement de signe provient ici de la seule jointure. Aucun de ces nombres ne mesure une variation de rendement.

Cet audit porte sur le prototype au commit `85a9d7f`. Pour reproduire les contrôles depuis la racine du dépôt, avec Python 3.8 ou supérieur, hors ligne et sans paquet à installer, lancer

```sh
python3 scripts/audit_legacy.py
```

Le [script d’audit](../scripts/audit_legacy.py) lit les fichiers historiques sans les modifier. Il reproduit volontairement leurs erreurs pour les isoler. Un code de sortie nul confirme que les résultats publiés ont pu être reproduits selon l’hypothèse décrite ci-dessous. Le script ne valide pas leur pertinence agronomique.

## 1. Le rang des lignes a remplacé l’identifiant du point

Les [scores de référence](../score/data_ref) sont triés par `Point`. La [correspondance entre points et petites régions agricoles](../score/data/Data_Frame_Petite_region_agricole.csv) suit un autre ordre. À rang égal, aucun des 8 602 identifiants ne correspond. Seules 32 lignes désignent néanmoins la même petite région agricole (PRA). Par exemple, la première ligne de référence décrit le point 282 en Corse, la première ligne de correspondance le point 14554 du Plateau Lorrain Nord.

Deux agrégations des mêmes scores par moyenne permettent de tester cette hypothèse. La première affecte les PRA dans l’ordre des lignes. La seconde retrouve le code PRA par la clé `Point`, en gardant les codes bruts pour isoler l’effet de cette seule modification. Le contrôle utilise une tolérance absolue de 10⁻⁸.

| Valeurs contrôlées | Lignes reproduites par rang | Écarts sur la température après jointure | Écarts sur la pluie | Écarts sur le total |
|---|---:|---:|---:|---:|
| Références déduites des exports | 81 315 / 81 315 | 53 352 | 55 422 | 35 343 |
| Projections RCP2.6 recalculées | 27 105 / 27 105 | 20 095 | 18 951 | 14 046 |

- Pour chaque export complet, la référence implicite est le score absolu moins l’anomalie. Les 81 315 lignes correspondent à 695 codes bruts × 13 cultures × 3 horizons × 3 scénarios. La référence se répète donc neuf fois pour chaque couple culture et code.
- Pour RCP2.6, le script recalcule les scores de chaque point avec les règles de [score.py](../score/scripts/score.py). La jointure sur `Point` modifie **51,8 % des scores totaux**. Une fois la référence et la projection rattachées par identifiant, **1 184 anomalies changent de signe**, dont 1 134 sur les codes que l’ancienne carte pouvait afficher. Les passages par zéro sont exclus.
- Le contrôle couvre les 695 codes bruts, y compris les groupes non affichables. Les zéros communs à de nombreux points masquent une partie des erreurs géographiques. Une valeur inchangée ne garantit donc pas un rattachement correct.

## 2. Couverture et précision géographique

Le [GeoJSON](../static/data/small-regions.json) contient 714 contours. L’ancienne API retrouve 656 codes par égalité stricte. Retirer le suffixe numérique `.0` puis compléter les codes à cinq caractères permet de retrouver **693 PRA** dont le nom concorde avec le fichier de points.

- Les 69 points de code `0` restent sans PRA. Les exclure explicitement des calculs régionaux.
- Les groupes `25447` (12 points) et `25447.0` (13 points) désignent la même PRA. Normaliser avant l’agrégation pour conserver le poids de chaque point.
- 21 contours restent sans point. Conserver une valeur absente pour ces régions.
- Les 693 PRA couvertes comptent entre 1 et 67 points, avec une médiane de 9. Parmi elles, 136 ont au plus trois points et 43 n’en ont qu’un. Le changement de zoom et la recherche d’adresse n’augmentent pas la précision des données.

La moyenne d’une PRA accorde ici le même poids à chaque point. Elle ne tient compte ni de la surface cultivée ni de la distribution des sols au sein de la région.

## 3. Scénarios, horizons et restitution

Les deux fichiers `indices_France_*-mensuelles.txt` fournissent 12 mois ordonnés par point et par contexte. Leur contenu couvre `REF` et les trois horizons `H1`, `H2`, `H3` de **RCP2.6 uniquement**. Les coordonnées concordent avec la table de correspondance. Les projections RCP4.5 et RCP8.5 des exports ne peuvent pas être recalculées avec ces seuls intrants.

L’ancienne page « À propos » cite DRIAS et indique les intervalles 2020–2050, 2050–2075 et 2075–2100. Le fichier nommé `2020-2050` contient les trois horizons. Les en-têtes ne permettent de vérifier ni ces dates ni la période de référence, le modèle, la version ou le traitement des biais. Aucun identifiant de membre climatique ne permet de quantifier l’accord entre modèles.

Trois défauts s’ajoutaient lors de l’affichage dans le prototype.

1. L’option « Actuel » de `pages/index.vue` demande `H0`, absent des exports. Le composant `lazy-components/LeafletMap.vue` convertit les scores absents en zéro au survol. Le même défaut touche les régions dont les codes ne correspondent pas.
2. Les deux exports complets contiennent chacun 81 315 lignes. Les fragments utilisés par `api/index.js` en contiennent chacun 81 314 au total. Il manque la même combinaison dans les deux cas, PRA 47400, cacao, RCP4.5, H2.
3. Les températures affichées dans `impactTempResult` sont des constantes par scénario et horizon. Elles ne dépendent pas de la localisation.

## 4. Ce que mesure le score

Le [fichier des plantes](../score/data/plantes_sol.csv) liste 13 cultures et renvoie à des fiches ECOCROP. Le script historique multiplie les compatibilités thermiques mensuelles, retient la fenêtre qui maximise ce produit, puis applique la compatibilité des pluies cumulées sur cette fenêtre.

- **Passage de décembre à janvier.** La fenêtre de température est circulaire. La somme de pluie s’arrête en décembre. Sur 8 492 cycles RCP2.6 qui franchissent la fin d’année, réintégrer les mois manquants suffit à modifier 5 753 scores totaux individuels. L’unité de comptage est ici le triplet point, culture et horizon. Ces écarts ne s’additionnent pas aux écarts régionaux de jointure.
- **Comparabilité des cultures.** À compatibilité mensuelle identique de 0,9, le produit vaut 0,66 sur quatre mois et 0,28 sur douze. Le classement favorise mécaniquement les cycles courts. La fenêtre la plus favorable thermiquement peut aussi être incompatible avec le calendrier de semis ou l’eau disponible.
- **Eau et sols.** Le dépôt ne justifie pas la durée à laquelle s’appliquent les seuils de pluie. Il faut vérifier cette durée avant de les comparer à un cumul de cycle. L’irrigation, l’évapotranspiration, la réserve utile et le drainage ne sont pas modélisés. Les colonnes de pH n’interviennent pas dans le calcul.
- **Pouvoir discriminant.** Les 6 255 scores totaux du riz sont nuls dans l’export absolu complet. Ce résultat signale que l’indice ne distingue aucune zone pour cette culture. Il ne prouve pas l’impossibilité de la cultiver.

## 5. Contrôles à imposer à chaque actualisation

1. Enregistrer source, licence, date d’extraction, modèle, membre, scénario, périodes, unités et empreinte de chaque fichier. Vérifier la présence de toutes les combinaisons annoncées.
2. Vérifier l’unicité des identifiants et la concordance des coordonnées. Mélanger les lignes d’entrée dans un test et exiger un résultat identique. Recalculer les associations géographiques si la grille change.
3. Couvrir les cycles passant par janvier, les valeurs manquantes, les vrais zéros et les cas limites des seuils. Afficher la couverture et la dispersion entre modèles lorsque les données le permettent.
4. Avant tout conseil opérationnel, confronter les résultats à des observations indépendantes de cultures et de rendements, en séparant les zones et années de validation. Documenter les écarts par culture, type de sol et régime d’irrigation.
