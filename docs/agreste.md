# Rendements agricoles départementaux

## Origine et portée

Source des trois CSV, **Agreste, Statistique agricole annuelle (SAA)**, Service de la statistique et de la prospective du ministère chargé de l’agriculture. Les [séries longues](https://agreste.agriculture.gouv.fr/agreste-web/disaron/SAA-SeriesLongues/detail/) sont diffusées sous [Licence Ouverte selon le catalogue du ministère](https://www.data.gouv.fr/datasets/agreste-statistique-agricole-annuelle-saa).

L’[archive départementale et régionale](https://agreste.agriculture.gouv.fr/agreste-web/download/publication/publie/SAA-SeriesLongues/S%C3%A9riesLongues_2010-2025_DonneesDefintives-D%C3%A9partementalesR%C3%A9gionales.zip) contient les données définitives 2010–2025 arrêtées au **16 octobre 2026**. Seul le classeur départemental est exploité. Agreste a harmonisé la série avec le recensement agricole 2020 et rétropolé les années 2010–2019. Ces chiffres peuvent donc différer des premières publications annuelles.

La [méthode de la SAA](https://agreste.agriculture.gouv.fr/agreste-web/methodon/S-SAA/methodon/) combine plusieurs sources, dont les déclarations de surfaces à la PAC. La SAA donne des estimations départementales. Le RPG localise des cultures déclarées et ne fournit aucun rendement. Le recoupement de leurs surfaces n’est pas une validation totalement indépendante. Une moyenne départementale ne permet pas de déduire la récolte d’une parcelle, même si sa culture est connue.

## Trois tables pour comparer les rendements

- [agreste.csv](../data/agreste.csv) contient **29 504 observations** pour 23 cultures, 16 récoltes et 94 départements métropolitains. Paris est absent du classeur, les Hauts-de-Seine n’ont aucune surface positive sur ces cultures. Les DROM sont hors du périmètre climatique. Conserver le code `dep` en texte pour `01`, `2A` et `2B`. `year` est l’année de récolte, `crop` l’identifiant du [catalogue](../web/public/data/crops.json), `yield_q_ha` le rendement en quintaux par hectare (1 q = 100 kg), `area_ha` la superficie développée en hectares.
- [mais-irrigation.csv](../data/mais-irrigation.csv) contient **2 564 observations** de maïs grain. `irrigation` vaut `oui` ou `non`. Pour comparer les modes, garder les couples département-année présents des deux côtés, soit 1 100 avant contrôle des surfaces. Les surfaces de ces lignes composent celles du maïs dans la table principale. Les additionner une seconde fois les compterait en double.
- [agreste-quality.csv](../data/agreste-quality.csv) précise le statut de chaque observation de 2025 par département et culture. La jointure se fait **uniquement sur la récolte 2025**. Les statuts ne sont pas fournis pour les millésimes antérieurs dans cette archive.

## Cultures comparables

Les codes ci-dessous désignent les postes de chaque onglet du classeur. Le [script](../scripts/agreste.py) vérifie les libellés complets. Blé compact, sarrasin et basilic n’ont pas de poste isolé retenu ici.

| Onglet | Postes SAA | Périmètre retenu |
|---|---|---|
| COP | 03, 06, 07, 10, 13 | Blé tendre avec épeautre, blé dur, seigle, orge avec escourgeon, avoine. Les totaux réunissent hiver et printemps lorsqu’ils sont distingués. |
| COP | 14 + 15 | Maïs grain irrigué et non irrigué, hors semences, fourrage et maïs doux. |
| COP | 19, 26 | Sorgho grain et riz toutes catégories. |
| COP | 31, 32, 33, 34 | Colza grain avec navette, tournesol, soja et lin oléagineux hors lin textile. |
| COP | 38, 39, 40, 41, 43 | Fèves avec féveroles, haricots secs, lentilles, pois protéagineux et pois chiches. Les trois postes haricots, lentilles et pois chiches incluent les semences. |
| PDT | 07 | Pommes de terre, y compris les plants et les pommes de terre de féculerie. |
| LEG | 04, 11, 46 | Choux-fleurs, épinards et carottes pour le frais et l’industrie. |
| LEG | 38 + 39, 50 + 51 | Tomates de plein air pour le frais et l’industrie, hors serres. Oignons blancs et de couleur. |

Pour un poste unique, le rendement est celui publié. Pour le maïs, la tomate et l’oignon, le script divise la somme des productions par la somme des surfaces et arrondit à quatre décimales. Ces décimales servent à reproduire le calcul et ne mesurent pas la précision statistique. Les légumes présentent des modes de production variés. La superficie développée peut compter plusieurs cycles sur un même terrain.

## Qualité et anomalies

La [note du SSP sur les statuts qualité](https://agreste.agriculture.gouv.fr/agreste-web/download/methode/S-SAA/Statut_qualit%C3%A9_SAA.pdf) décrit trois niveaux de fiabilité. Sur les **1 909** observations de 2025, la table de qualité comporte les effectifs suivants.

| Statut | Observations | Usage |
|---|---:|---|
| 1 | 759 | Sources jugées raisonnablement fiables. À privilégier pour les comparaisons départementales. |
| 2 | 538 | Sources plus fragiles. Privilégier les totaux géographiques ou par famille. |
| 3 | 533 | Données parfois extrapolées. Utilisation exclusivement en totaux géographiques ou par famille. |
| Vide | 79 | Qualité indéterminée pour le maïs. Le poste 15 n’a pas de statut renseigné dans ce classeur. |

Pour les trois regroupements locaux, Adaptaviz retient le statut le plus fragile parmi les postes à surface positive. Si l’un des statuts manque, le regroupement reste sans statut. Cette règle de prudence est propre à Adaptaviz. Elle ne remplace pas un statut officiel. Le SSP actualise ses appréciations à chaque édition uniquement pour la dernière année publiée.

- Les lignes sans surface, les rendements manquants et les groupes incomplets sont écartés. **13 rendements explicitement nuls** sont conservés, tous sur au plus 10 ha. Sur l’ensemble des observations, **11 994** portent sur moins de 100 ha. Un seuil de surface permet de tester la sensibilité aux petits effectifs.
- En **2025**, le poste maïs irrigué affiche une production positive pour zéro hectare dans l’Aisne, le Nord, l’Oise, le Pas-de-Calais et la Somme. Ces cinq couples département-année sont exclus des deux séries de maïs, y compris du total. Les autres cultures restent disponibles.
- La cohérence entre rendement déclaré et rapport production/surface est contrôlée avec une tolérance relative de 1 % pour les arrondis. Ce seuil est un contrôle technique du fichier. Il ne garantit pas la fiabilité agronomique d’une estimation.

## Exemple sur le stress hydrique

Dans **61 départements** ayant chacun au moins 100 ha de maïs grain dans chacun des deux modes en 2021 **et** 2022, la médiane des écarts « irrigué moins non irrigué » passe de **+15 q/ha en 2021 à +36 q/ha en 2022**. L’écart augmente dans 59 de ces 61 départements. Chaque département compte une fois. Le [test de comparaison](../tests/test_agreste.py) reproduit ce calcul sur les deux campagnes. La SAA ne permet pas d’isoler l’effet causal de l’eau, car sols, variétés, conduites et localisation des parcelles peuvent différer entre groupes. Un scénario de calcul sans pénalité hydrique n’est donc pas l’équivalent d’une irrigation observée.

## Reconstruction et mise à jour

Depuis la racine du dépôt, avec Python 3.10 ou supérieur et `curl` pour le téléchargement, les commandes suivantes vérifient les extractions et les exemples.

```sh
python3 scripts/agreste.py --check
python3 -m unittest tests.test_agreste
```

Sans `--check`, le script reconstruit les trois CSV. L’option `--source chemin/vers/archive.zip` permet d’utiliser une copie locale. L’empreinte SHA-256 est vérifiée avant tout traitement. L’archive actuelle a pour empreinte `31d722a75458addfabdea1512068c006eb2c4807f00c92546cf9842a494669f0`.

Lors d’une nouvelle édition, vérifier d’abord la date d’arrêté, les unités et les libellés dans le classeur départemental. Actualiser dans le script l’URL, l’empreinte, le nom du classeur, les années et les correspondances d’onglets. Contrôler à nouveau les anomalies et les statuts, dont la colonne changera de millésime. Reconstruire l’intégralité de la série car les années passées peuvent être révisées. Comparer les effectifs et les valeurs de référence avant de mettre à jour les tests et de refaire la validation.
