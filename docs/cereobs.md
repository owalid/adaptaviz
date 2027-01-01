# Céré’Obs et dates des stades sensibles

Source **FranceAgriMer – Céré’Obs**. [L’observatoire](https://www.franceagrimer.fr/chiffre-et-analyses-economiques/observatoires/cereobs) suit chaque semaine les stades des blés tendre et dur, des orges d’hiver et de printemps et du maïs grain. Le repère retenu est la date à laquelle 50 % de la surface régionale a atteint l’épiaison pour les céréales à paille ou la floraison femelle pour le maïs.

Le 1ᵉʳ janvier 2027, le [portail Céré’Obs](https://cereobs.franceagrimer.fr/cereobs-sp/) et le classeur du [catalogue data.gouv.fr](https://www.data.gouv.fr/datasets/historique-de-letat-des-cultures-cereobs-mais) renvoyaient une page de maintenance. Nous avons relevé les observations publiées dans trois bulletins régionaux et un article scientifique. La couverture est partielle.

## Couverture avant 2020

| Culture | Territoire | Campagnes | Date médiane indicative | Publication |
|---|---|---|---|---|
| Maïs grain | Nouvelle-Aquitaine | 2010–2019 | 17 juillet | [BSV Aquitaine n° 43, p. 8, tableau 8](https://draaf.nouvelle-aquitaine.agriculture.gouv.fr/IMG/pdf/bsv_gc_na_aqui_43_bilan_mais_20251223.pdf#page=8) |
| Maïs grain | Alsace | 2017–2019 | 11 juillet | [DRAAF Grand Est, p. 7](https://draaf.grand-est.agriculture.gouv.fr/IMG/pdf/Conjoncture_en_region_Grand_Est_cle4b65b9.pdf#page=7) |
| Blé tendre | Lorraine | 2017–2019 | 27 mai | [DRAAF Grand Est, p. 6](https://draaf.grand-est.agriculture.gouv.fr/IMG/pdf/Conjoncture_en_region_Grand_Est_cle4b65b9.pdf#page=6) |
| Blé tendre | Hauts-de-France | 2019 | 27 mai | [Rivas et al., 2024, fig. 6D](https://doi.org/10.3390/rs16234521) |
| Blé tendre | Centre-Val de Loire | 2019 | 17 mai | [Rivas et al., 2024, fig. 6E](https://doi.org/10.3390/rs16234521) |
| Blé tendre | Nouvelle-Aquitaine | 2019 | 3 mai | [Rivas et al., 2024, fig. 6F](https://doi.org/10.3390/rs16234521) |
| Blé tendre | Poitou-Charentes | 2019 | 8 mai | [BSV Poitou-Charentes n° 41, p. 5](https://draaf.nouvelle-aquitaine.agriculture.gouv.fr/IMG/pdf/BSV_NA_Grandes_Cultures_PC_41_BILAN_CEREALES_20201218_cle88e71a.pdf#page=5) |
| Orge de printemps | Champagne-Ardenne | 2017–2019 | 31 mai | [DRAAF Grand Est, p. 5](https://draaf.grand-est.agriculture.gouv.fr/IMG/pdf/Conjoncture_en_region_Grand_Est_cle4b65b9.pdf#page=5) |
| Orge d’hiver | Poitou-Charentes | 2019 | 29 avril | [BSV Poitou-Charentes n° 41, p. 5](https://draaf.nouvelle-aquitaine.agriculture.gouv.fr/IMG/pdf/BSV_NA_Grandes_Cultures_PC_41_BILAN_CEREALES_20201218_cle88e71a.pdf#page=5) |

Un même repère régional s’applique à tous les départements concernés, soit 27 pour le blé tendre et 14 pour le maïs grain. Pour le blé tendre, la série Poitou-Charentes prime sur la série Nouvelle-Aquitaine dans les départements 16, 17, 79 et 86. La date de blé d’hiver de Rivas et al. sert d’approximation pour le blé tendre. La variété, la date de semis, l’altitude et l’avancement futur des stades sous l’effet du climat restent inconnus.

Les deux types d’orge restent séparés dans le fichier. L’indice « orge » regroupe les deux cycles et utilise une épiaison indicative au 7 mai. Aucune série de blé dur exploitable avant 2020 n’a été retrouvée. Le colza se situe hors du périmètre de Céré’Obs. Aucun repère national n’est déduit des seules régions couvertes.

## Lecture et contrôles

Le [relevé des publications](../data/cereobs.csv) contient 30 valeurs annuelles. Les six campagnes de maïs 2020–2025 de Nouvelle-Aquitaine restent disponibles dans le CSV à titre descriptif. Le [fichier du moteur](../web/public/data/cereobs.json) utilise exclusivement les 24 valeurs antérieures à 2020. Les résultats d’évaluation de 2020 à 2025 restent ainsi indépendants des dates relevées sur ces six campagnes.

* Avec la méthode `table`, la colonne `value` contient le mois et le jour publiés au format `MM-JJ`. Le tableau 8 du BSV Aquitaine porte sur la Nouvelle-Aquitaine entière.
* Avec la méthode `curve`, `value` contient l’abscisse en pixels lue à 50 % sur l’image incorporée au PDF d’origine. Le [script](../scripts/cereobs.py) interpole entre les limites des mois ou les graduations de l’axe des jours. Sur les graphiques Grand Est, les pointillés fins indiquent 2017, les tirets 2018 et le trait plein 2019. En Poitou-Charentes, seuls les tirets de 2019 sont utilisés. Dans la figure 6 de Rivas et al., les traits pleins des panneaux D à F représentent l’ajustement des observations Céré’Obs. Les mesures satellitaires en tirets sont exclues.
* Les dates sont converties en jours d’une année commune de 365 jours, le 1ᵉʳ janvier valant 1. La médiane donne le même poids à chaque campagne retenue dans un territoire. Une demi-journée est arrondie au lendemain. Le JSON précise le territoire, les bornes, le nombre de campagnes et le caractère approximatif de la lecture graphique.

La résolution hebdomadaire des relevés limite la précision de l’interpolation. Pour les courbes, il faut lire les dates à l’échelle de la semaine. Une seule campagne peut être atypique. Ces dates historiques situent la fenêtre de calcul des stress et ne prédisent ni la date exacte du stade dans une parcelle ni le rendement.

## Reproduction et mise à jour

Depuis la racine du dépôt, ces commandes reconstruisent le calendrier, contrôlent les empreintes des quatre PDF en ligne puis exécutent les tests.

```sh
python3 scripts/cereobs.py
python3 scripts/cereobs.py --check --verify-sources
python3 -m unittest discover -s tests -p test_cereobs.py
```

Le recalcul utilise uniquement la bibliothèque standard de Python et le CSV versionné. La vérification facultative en ligne utilise `curl` et met les PDF validés en cache. Après ce premier contrôle, `--check --offline` vérifie les empreintes en cache. `--check` seul compare le JSON au recalcul sans accès réseau.

La transcription des documents nécessite une relecture humaine. Pour ajouter une série, vérifier le stade, l’espèce, le territoire et les années de récolte, puis mettre à jour le CSV, les références `SOURCES`, les années `COVERAGE` et au besoin les axes `CURVES` et la correspondance `TERRITORIES`. Privilégier les valeurs tabulaires de FranceAgriMer lorsqu’elles sont disponibles et comparer les dates aux lectures graphiques avant remplacement. Conserver la borne de 2019 tant que l’évaluation porte sur 2020–2025.
