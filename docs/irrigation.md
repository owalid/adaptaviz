# Irrigation des grandes cultures

Les enquêtes **Pratiques culturales en grandes cultures** d’Agreste, Service de la statistique et de la prospective (SSP), distinguent la fréquence de l’irrigation et la quantité apportée aux parcelles qui en bénéficient. Le [fichier public](../web/public/data/irrigation.json) contient uniquement ces observations et les correspondances géographiques. Les rendements restent dans la [série Agreste SAA](agreste.md), indépendante du calcul de ces repères.

| Culture | Surface irriguée 2017 | Apport sur les parcelles irriguées 2017 | Surface irriguée 2021 | Apport sur les parcelles irriguées 2021 |
|---|---:|---:|---:|---:|
| Blé tendre | 2,7 % | 50,1 mm | 3 % | 41 mm |
| Maïs grain | 31,5 % | 152,6 mm | 31 % | 126 mm |
| Colza | 1,5 % | Non significatif | 5 % | 34 mm |

En 2021, l’apport moyen de maïs grain de 126 mm correspond à 1 260 m³/ha **sur la fraction irriguée**. La moyenne publiée est de cinq passages après le semis. Ni les dates ni le volume distribué à chaque passage ne sont connus. Les irrigations peuvent être concentrées sur des sols et des variétés particuliers.

## Origine et lecture des valeurs

- [Agreste, campagne 2017, Chiffres et données 2020 n° 9](https://agreste.agriculture.gouv.fr/agreste-web/disaron/Chd2009/detail/). Les deux tableaux « Irrigation » du [classeur national ODS](https://agreste.agriculture.gouv.fr/agreste-web/download/publication/publie/Chd2009/cc2020-9_donn%C3%A9es_global_g%C3%A9n%C3%A9ral.ods) et du fichier `Irrigation_reg.ods` de [l’archive régionale](https://agreste.agriculture.gouv.fr/agreste-web/download/publication/publie/Chd2009/C%26D_2020-9_donn%C3%A9es_global_r%C3%A9gional.zip) fournissent les résultats nationaux et régionaux. Les parts de surface sont extraites avec la précision des cellules, supérieure à l’affichage arrondi de la page 13 du rapport. Les apports sont exprimés en mm, comme dans la [publication régionale de la DRAAF, p. 24](https://draaf.auvergne-rhone-alpes.agriculture.gouv.fr/IMG/pdf/4_Essentiel_PKGC_2017_cle4416e5.pdf#page=24).
- [Agreste, campagne 2021, Chiffres et données 2024 n° 13](https://agreste.agriculture.gouv.fr/agreste-web/disaron/Chd2413/detail/). L’onglet « Irrigation » du [classeur des résultats nationaux hors canne](https://agreste.agriculture.gouv.fr/agreste-web/download/publication/publie/Chd2413/cd2024-13_DonneesGlobalesPKGC-HorsCanne.xlsx) contient les mêmes indicateurs, arrondis à l’entier. Le [rapport, p. 3 à 5 et 11](https://www.bnsp.insee.fr/ark%3A/12148/bc6p0988vc1/f1.pdf#page=11) précise le plan d’échantillonnage et les unités. Les zones de culture et les parcelles couvertes varient selon l’espèce. Les différences entre les campagnes reflètent notamment les conditions climatiques et l’échantillon.
- L’[INSEE, Code officiel géographique 2015](https://www.insee.fr/fr/information/2560698), fournit la correspondance entre 96 départements métropolitains et les 22 régions antérieures à la réforme de 2016, nomenclature utilisée par l’enquête de 2017.

## Structure et limites

- `crops` contient les résultats nationaux de 2021. `history.crops` contient ceux de 2017. Chaque campagne fournit un taux exploitable pour 11 cultures du catalogue. L’orge et l’avoine d’hiver et de printemps, distinguées en 2021, ne sont pas regroupées faute de poids. Le maïs grain exclut le fourrage, le lin désigne ici le lin oléagineux et la féverole sert de repère pour la fève.
- `history.departments[code]` renvoie le nom de l’ancienne région. `history.regions[nom][culture]` contient une statistique régionale de 2017 lorsqu’elle existe. Les 123 couples sur 20 régions renseignent la part irriguée. Seuls 16 couples fournissent une quantité d’eau, dont sept pour le maïs grain. Aucune quantité régionale n’est disponible pour le blé tendre ou le colza. Ni la Corse ni le Limousin n’ont de culture retenue dans cette table. La région Centre, par exemple, a 57,1 % du maïs grain irrigué avec 125,5 mm en moyenne sur ces surfaces. Appliquer ce chiffre à un département constitue une hypothèse.
- `share` est le pourcentage de surface irriguée, à diviser par 100 pour obtenir une fraction. `mm` est l’apport total moyen sur les parcelles irriguées de la culture pendant toute la campagne. `passes` est le nombre moyen de passages sur les parcelles irriguées, explicitement après semis dans le classeur de 2021. Les codes `ns` et `nd` et les cellules vides produisent `null`. Un pourcentage nul publié reste nul. Une culture absente des résultats conserve sa clé absente.
- La dose nationale de 2021 peut servir de scénario illustratif. Elle est postérieure à 2019 et doit rester hors d’un réglage censé utiliser exclusivement les années 2010 à 2019. Pour le colza, la campagne 2017 ne permet pas de déduire une dose. Ne pas interpréter une lame d’eau simulée comme la disponibilité future d’une ressource, une autorisation de prélèvement, une quantité absorbée par les racines ou une prescription agronomique.

## Reproduction des données

Depuis la racine du dépôt, avec Python 3.12 et curl, exécuter au choix

```sh
python3 scripts/irrigation.py
python3 scripts/irrigation.py --check
python3 scripts/irrigation.py --offline --check
python3 -m unittest discover -s tests -p test_irrigation.py
```

Le [script](../scripts/irrigation.py) vérifie les empreintes des trois sources Agreste et des deux fichiers INSEE avant lecture. Le premier lancement alimente le cache local. Une modification de la source interrompt le traitement. Pour intégrer une nouvelle campagne, vérifier les unités, les territoires d’enquête, la distinction des espèces et la protection des périodes de test avant d’ajouter les nouvelles URL et empreintes.
