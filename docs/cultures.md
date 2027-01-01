# Cultures et seuils EcoCrop

Le [catalogue](../web/public/data/crops.json) contient 26 cultures. La sélection couvre des céréales et le sarrasin, des légumineuses, des oléagineux, des légumes et le basilic. Le champ `family` regroupe des usages agricoles et non des familles botaniques. Le libellé et le groupe français sont des choix d’Adaptaviz. Le nom scientifique et le lien `source` permettent de retrouver chaque fiche originale.

## Origine et date des données

Source data from the FAO EcoCrop database, Food and Agriculture Organization of the United Nations.

L’extraction suit le [catalogue du CGIAR, EcoCrop v1](https://cgiar-climate-data-hub.github.io/catalog/ecocrop/), qui indique la licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Elle utilise directement le [CSV de référence OpenCLIM du 1er mars 2022](https://github.com/OpenCLIM/ecocrop/blob/ea43ecd418fd1a1ea08d32c7dce64b7fae02dec4/EcoCrop_DB.csv) cité par le CGIAR. Ce fichier couvre 2 568 taxons. Les seuils des 26 fiches retenues, les noms scientifiques et les bornes de cycle ont été comparés aux fiches en ligne de la FAO le 1er janvier 2027, sans écart.

**L’ancienneté reste une limite.** Le catalogue du CGIAR a été publié en octobre 2026, mais la [FAO indique que la constitution de la base initiale s’est arrêtée vers 2015](https://www.fao.org/geospatial/data-and-tools/data-portals/ecocrop/en). Le contrôle en ligne vérifie la fidélité des chiffres. Il ne valide pas les seuils pour une variété cultivée en France. La FAO ne cautionne pas les calculs d’Adaptaviz.

## Unités et interprétation

| Champ | Colonnes EcoCrop et unité | Utilisation |
|---|---|---|
| `temp` | `TMIN, TOPMN, TOPMX, TMAX` en °C | Bornes de croissance et plage optimale. Les températures létales font l’objet de champs distincts, non utilisés. |
| `rain` | `RMIN, ROPMN, ROPMX, RMAX` en mm/an | Comparaison au cumul des **douze mois**. Le cumul de pluie sur le seul cycle n’est pas comparable à ces valeurs. |
| `ph` | `PHMIN, PHOPMN, PHOPMX, PHMAX` sans unité | Comparaison indicative au pH du sol saisi pour la parcelle. Elle laisse l’indice climatique inchangé. |
| `months` | `GMIN, GMAX` en jours | Milieu de l’intervalle des durées de cycle, divisé par 365/12, arrondi au mois le plus proche avec un minimum d’un mois. |

Par exemple, la fiche du [blé tendre](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=2114) donne 15 à 23 °C et 750 à 900 mm de pluie par an dans les plages optimales. Pour 90 à 250 jours de cycle, la convention donne 6 mois. Ce choix simplifie la comparaison. Il peut favoriser les cycles courts si l’on recherche la meilleure période thermique. Il ne donne ni calendrier de semis ni date de récolte. L’étendue des durées possibles varie fortement, notamment pour le [maïs](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=2175), de 65 à 365 jours.

Les 26 fiches donnent quatre bornes de pH, vérifiées sur les fiches en ligne de la FAO. Pour le blé tendre, la plage optimale va de 6 à 7 et les limites absolues de 5,5 à 8,5. Si une future fiche omet au moins une borne, `ph` vaut `null`. La comparaison reste indicative, car les fiches ne précisent ni la profondeur de prélèvement ni la méthode de mesure du pH.

Un cumul annuel favorable peut cacher un déficit hydrique à la floraison. Les sécheresses, l’irrigation, le sol, le gel, les extrêmes de chaleur et la photopériode demandent une évaluation locale complémentaire. Les [limites documentées par la FAO](https://www.fao.org/land-water/land/land-governance-and-planning/land-resources-planning-toolbox/detail/crop-ecological-requirements-database-%28ecocrop%29/en) justifient un usage exploratoire. Avant d’orienter un assolement, confronter les résultats aux calendriers régionaux et aux observations de terrain, sur des années et des sites différents de ceux utilisés pour ajuster les hypothèses.

### Changements depuis le hackathon

Le catalogue ajoute notamment le blé tendre, le tournesol, le pois, la lentille, la carotte et la tomate. La fiche du riz est désormais celle de l’espèce [Oryza sativa](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=1574). L’ancien fichier utilisait la [sous-espèce indica](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=8143). La comparaison directe avec les anciens scores de riz serait trompeuse.

Le cacao, le manioc et la fiche historique « Lavande » (en réalité [Lavandula intermedia](https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id=7175)) restent dans les archives. Pour ces cultures pérennes, une fenêtre favorable sur quelques mois peut ignorer les risques d’hivernage.

## Actualisation

Depuis la racine du dépôt, avec Python 3 et curl, les trois commandes suivantes permettent respectivement de comparer la version publiée au CSV et aux fiches en ligne, de régénérer le fichier à partir de la révision retenue et de tester les contrôles hors ligne.

```sh
python3 scripts/crops.py --check --verify-fao
python3 scripts/crops.py
python3 -m unittest discover -s tests -p test_crops.py
```

Le mode `--csv /chemin/EcoCrop_DB.csv` accepte une copie locale du même export, encodée en Windows-1252 sans modification des fins de ligne. L’option `--verify-fao` consulte les 26 fiches, même avec un CSV local. En cas d’écart ou de changement de présentation du site, le script interrompt le contrôle. Aucun chiffre n’est publié depuis le HTML.

Pour intégrer un nouveau millésime, vérifier son origine et sa licence, contrôler les différences de taxons, d’unités et de seuils, puis modifier `REVISION` et `SHA256` dans [le script](../scripts/crops.py). Pour une nouvelle culture, compléter `CROPS` avec son code EcoPort et son taxon exact. Régénérer le catalogue avec `--verify-fao` et examiner les écarts dans Git. Une ligne absente, répétée, incomplète ou avec des bornes incohérentes interrompt la génération avant le remplacement du fichier.
