# VigiEau et restrictions de prélèvement

## Signal utilisé

Le ministère de la Transition écologique publie l’[historique quotidien des communes dans VigiEau](https://www.data.gouv.fr/datasets/donnee-secheresse-vigieau), sous [Licence Ouverte 2.0](https://www.etalab.gouv.fr/wp-content/uploads/2017/04/ETALAB-Licence-Ouverte-v2.0.pdf). Adaptaviz utilise la [version du 1er janvier 2027](https://static.data.gouv.fr/resources/donnee-secheresse-vigieau/4322064e-cfb4-4c8a-8200-7620f491ccdb/20270101-052622/historique-communes.zip). Le [lien permanent](https://www.data.gouv.fr/api/1/datasets/r/4322064e-cfb4-4c8a-8200-7620f491ccdb) suit les actualisations de la source.

L’historique fournit pour chaque commune la gravité maximale **par ressource** lorsque plusieurs zones d’alerte se chevauchent. On conserve séparément les eaux superficielles (`SUP`) et souterraines (`SOU`). L’eau potable (`AEP`) est écartée. Le niveau communal peut surestimer celui d’une parcelle ou d’un point de prélèvement particulier. Il ne précise ni l’usage agricole exact soumis aux limitations ni le volume réellement prélevé.

Les campagnes 2013 à 2025 correspondent à l’intersection des années documentées dans la [notice du fichier Historique Communes](https://www.data.gouv.fr/api/1/datasets/donnee-secheresse-vigieau/) et des récoltes Agreste utilisées. L’archive contient aussi des enregistrements à partir de mai 2010. Les années 2010 à 2012, antérieures à la couverture annoncée, restent hors du calcul des restrictions. Les années postérieures à 2025 ne sont pas utilisées.

## Passage de la commune à la petite région agricole

1. On rattache les communes par code INSEE exact au [centre communal utilisé dans le site](communes.md). Sur 34 746 centres, 26 sont sans zone et 11 dans un département voisin. Ces 37 centres sont exclus. Les fusions de communes peuvent rendre les frontières actuelles différentes des frontières historiques.
2. Chaque série communale retenue doit contenir exactement une entrée par jour du 1er janvier 2013 au 31 décembre 2025, y compris les 29 février. Un jour manquant ou un niveau inconnu interrompt la production. Une commune sans correspondance n’entre pas au dénominateur. Une région sans commune appariée n’a pas de série.
3. Chaque jour, chaque commune appariée a le même poids au sein d’une PRA. On calcule les pourcentages de communes en alerte, en alerte renforcée et en crise. Ces trois classes sont exclusives pour une même ressource. Le calcul ne pondère ni par la surface de maïs ni par le nombre de points de prélèvement.
4. Le champ nul du fichier d’origine est conservé comme absence de niveau signalé. La vigilance appelle à la sensibilisation. Ni l’un ni l’autre ne fournit d’horaire d’interdiction dans le scénario d’aspersion. Une journée sans alerte signalée ne garantit aucun droit à prélever et ne mesure aucune disponibilité physique de l’eau.

## Hypothèse pour l’irrigation par aspersion

L’[annexe publiée le 26 avril 2024](https://static.data.gouv.fr/resources/donnee-secheresse-vigieau/20240426-071653/restriction-guide-secheresse.csv) du [guide national sécheresse](https://www.ecologie.gouv.fr/sites/default/files/documents/Guide_secheresse.pdf#page=21) fournit des mesures générales pour l’aspersion. L’extracteur vérifie les plages indiquées pour cet usage.

| Niveau signalé | Plage d’interdiction indicative | Part des heures neutralisées |
|---|---|---:|
| Vigilance | Sensibilisation | 0 |
| Alerte | De 11 h à 18 h | 7/24 |
| Alerte renforcée | De 9 h à 20 h | 11/24 |
| Crise | Journée entière | 24/24 |

Pour une ressource et une journée, avec A, R et C en pourcentage de communes dans les trois niveaux contraignants, la fraction théorique des heures neutralisées est `(7 × A + 11 × R + 24 × C) / 2400`. Le [moteur journalier](../web/src/daily.js) ramène les années bissextiles à 365 jours en retenant le maximum des deux pressions des 28 et 29 février. Cette fraction réduit un plafond journalier de 6 mm bruts et laisse intacte la quantité de campagne encore disponible. La modélisation de l’effet sur l’apport doit être lue comme une hypothèse. Des irrigants peuvent reporter un tour d’eau à la nuit, adapter leur matériel ou rester soumis à un quota volumétrique. Le guide différencie notamment irrigation localisée, gestion collective et retenues déconnectées de la ressource pendant l’étiage. La règle d’aspersion est appliquée de façon homogène pour comparer des scénarios, y compris avant 2024.

Les arrêtés locaux peuvent différer de ce cadre, prévoir des dérogations ou concerner certaines cultures. Le scénario de restrictions d’une année passée ne prévoit aucune mesure administrative future. Pour connaître les règles en vigueur, consulter [VigiEau](https://vigieau.gouv.fr/) et l’arrêté préfectoral applicable à la ressource et à l’exploitation.

## Couverture et comparaison estivale

Le fichier du ministère compte 34 943 codes. Les **34 709 communes admissibles** d’Adaptaviz ont toutes une correspondance dans l’historique, sur les **714 PRA**. La complétude des dates ne renseigne pas sur l’exhaustivité des arrêtés saisis.

Pour illustrer la variabilité des contextes d’irrigation, on considère les 62 jours de juillet et août, sans filtrer les PRA par présence d’une culture. Une PRA est comptée comme concernée dès qu’au moins une commune présente un niveau d’alerte ou supérieur pendant un jour de ces deux mois. Le nombre de jours équivalents est la somme des fractions horaires neutralisées chaque jour pour la PRA. La médiane donne le même poids à chacune des 714 PRA, y compris celles sans alerte signalée.

| Été | PRA concernées, surface | Médiane des jours équivalents, surface | PRA concernées, souterrain | Médiane des jours équivalents, souterrain |
|---|---:|---:|---:|---:|
| 2020 | 545 | 9,2 | 85 | 0,0 |
| 2021 | 224 | 0,0 | 37 | 0,0 |
| 2022 | 659 | 27,7 | 217 | 0,0 |
| 2023 | 613 | 13,6 | 194 | 0,0 |
| 2024 | 241 | 0,0 | 124 | 0,0 |
| 2025 | 581 | 11,9 | 444 | 3,7 |

En Beauce (28342), chaque jour du 4 au 31 août 2022, 140 des 177 communes présentent un niveau de crise sur les eaux superficielles. Aucune restriction active n’est signalée sur les eaux souterraines de ces communes en 2022. La ressource effectivement utilisée par les irrigants n’est pas identifiée. La forte variation des niveaux souterrains d’une année à l’autre peut dépendre autant des pratiques de saisie et des découpages administratifs que des conditions hydrologiques. Le décompte de jours équivalents n’indique aucune quantité d’eau effectivement économisée.

## Fichier et actualisation

Le [fichier agrégé](../data/restrictions.json) est produit par [restrictions.py](../scripts/restrictions.py). Le ZIP de 598 Mo est lu en flux. Le fichier JSON décompressé de plusieurs gigaoctets n’est jamais écrit sur disque.

- `source` et `guide` conservent les deux identifiants, dates, URL et empreintes SHA-1 du catalogue. `guide.sprinkler` contient les trois durées d’interdiction indicatives en heures.
- `coverage[pra]` fournit dans l’ordre les effectifs de communes appariées et de communes admissibles au regard du rattachement géographique.
- `series[année][pra].SUP` et `.SOU` contiennent les intervalles non chevauchants `[début, fin, % alerte, % alerte renforcée, % crise]`. Le 1er janvier vaut 1. Les deux dates sont incluses et les 29 février sont conservés. Les pourcentages sont arrondis à deux décimales et peuvent totaliser 100,01. Le test reconstitue exactement les nombres de communes avant arrondi.
- Un tableau vide signifie qu’aucune restriction active n’est signalée pour cette ressource dans les relevés appariés. Une année ou une PRA absente indique une donnée indisponible.
- `summary[année][ressource]` contient le nombre de PRA ayant au moins un signal d’alerte ou plus et les nombres de journées-communes par niveau dans l’ordre vigilance, alerte, alerte renforcée et crise. Ces effectifs servent à contrôler la conservation lors de la compression en intervalles.

Avec les dépendances Python du projet, les commandes suivantes contrôlent la publication, la reproduisent depuis le cache, exécutent les tests et préparent une archive plus récente dans un fichier distinct.

```sh
python scripts/restrictions.py --check
python scripts/restrictions.py --offline --check
python -m unittest discover -s tests -p test_restrictions.py
python scripts/restrictions.py --latest --output .cache/restrictions/candidat.json
```

La commande sans option reconstruit la version épinglée. Les URL horodatées du portail peuvent cesser de fonctionner. Si la source change, comparer les couvertures et séries du candidat, actualiser la constante `HISTORY` après vérification des métadonnées et reconstruire la publication. La borne haute des campagnes reste 2025 tant que le protocole de validation n’a pas été étendu. Après une actualisation des communes ou de VigiEau, recalculer la validation et les données dérivées du site.
