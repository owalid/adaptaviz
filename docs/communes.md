# Retrouver la région agricole d’une commune

L’index local aide à trouver une zone sur la carte. Il repose sur le **centre géographique** de la commune renvoyé par l’[API Découpage administratif d’Etalab](https://geo.api.gouv.fr/decoupage-administratif/communes). Il ne localise ni une ferme ni une parcelle. La recherche peut s’effectuer dans le navigateur, sans transmettre le texte saisi à l’API.

## Provenance et contrôles

L’[extraction de l’API](https://geo.api.gouv.fr/communes?fields=nom,code,centre,codeDepartement&format=json) du **1er janvier 2027** contient 34 969 lignes. Après sélection des 96 départements métropolitains, les 34 746 couples code et nom correspondent exactement à ceux du [Code officiel géographique de l’Insee au 1er janvier 2026](https://www.insee.fr/fr/information/8740222), en conservant uniquement les lignes `TYPECOM=COM`. Ce contrôle porte sur les identifiants et libellés. Les coordonnées restent celles de l’API. Les codes sont conservés comme chaînes, y compris les zéros initiaux et les préfixes corses 2A et 2B.

Les [données du découpage administratif d’Etalab](https://github.com/datagouv/decoupage-administratif#licence) relèvent de la Licence Ouverte. L’index associe ces données aux [contours des petites régions agricoles du dépôt](../static/data/small-regions.json). La source précise et le millésime de ces contours hérités du hackathon restent à vérifier. La publication [AgroMetInfo de Renan Le Roux, INRAE](https://doi.org/10.57745/0F1QAN) fournit une piste pour recouper les limites et les mailles SAFRAN lors d’une prochaine révision.

| Contrôle sur la version livrée | Résultat |
|---|---:|
| Centres inclus dans une seule petite région agricole (PRA) | 34 720 |
| Centres sans polygone, par exemple Cannes et Granville | 26 |
| PRA contenant au moins un centre | 714 |
| Centres inclus dans une PRA d’un autre département | 11 |

Un premier filtre sur les rectangles englobants accélère le test géométrique. Le script teste ensuite l’intérieur des polygones d’origine, y compris chaque partie des multipolygones, en excluant les trous. Il conserve la valeur `null` lorsqu’aucune PRA ne contient strictement le point ou si plusieurs PRA le contiennent. Il n’attribue jamais la région la plus proche. Un second calcul indépendant avec Shapely confirme les 34 746 résultats.

Le département peut diverger à cause des limites utilisées, des changements communaux ou d’un centre situé hors du territoire communal. Les 11 cas concernés sont 11041, 23125, 26309, 31078, 39140, 40120, 40290, 40312, 44180, 84094 et 89019. La relation indique uniquement la zone cartographiée au point donné. Une [PRA est définie par le croisement entre région agricole et département](https://www.data.gouv.fr/datasets/petites-regions-agricoles-source-ministere-de-lagriculture-2017), donc ces rattachements géométriques ne valent pas appartenance administrative. Une zone identifiée peut par ailleurs manquer de données climatiques.

## Actualisation

Avec Python 3.8 ou ultérieur et curl, depuis la racine du dépôt, exécuter `python3 scripts/communes.py`. Le script effectue une requête groupée et écrit [communes.json](../web/public/data/communes.json) sous forme de lignes `[codeInsee, nom, codePraOuNull, longitude, latitude]` en degrés WGS84. Il vérifie la cohérence des champs, les doublons, les départements et la couverture. La présence d’au moins 34 000 communes et une proportion de centres sans PRA inférieure ou égale à 1 % servent de garde-fous contre une extraction tronquée. Le remplacement du fichier est atomique après validation.

Pour contrôler exactement la liste des communes avant publication, utiliser le CSV du [millésime de l’Insee](https://www.insee.fr/fr/information/2560452) correspondant à l’API. Exemple reproduisant le contrôle effectué avec le COG 2026.

```sh
curl -fLSs 'https://www.insee.fr/fr/statistiques/fichier/8740222/v_commune_2026.csv' -o /tmp/v_commune_2026.csv
python3 scripts/communes.py --cog /tmp/v_commune_2026.csv
python3 -m unittest discover -s tests -p test_communes.py
```

Avec `--source chemin/communes-brutes.json`, le script lit une copie de la réponse brute de l’API hors ligne. Avec `--output chemin/resultat.json`, il écrit une version de contrôle séparée. À chaque révision, contrôler les écarts et conserver la date, le millésime et les empreintes des fichiers.

| Fichier | SHA-256 de la version livrée |
|---|---|
| Réponse JSON décompressée de l’API | `af111045de830644632ee355c2b1759c0059446d6fb8b1accc98cb70aa804b4d` |
| CSV de l’Insee 2026 | `7be1153de3a63df48fa0ca77f8490c8a0c5c9c4eb12f5cec1ca7f70b0237b1d3` |
| Contours des PRA | `326b269bbdb64805eb64e4cfbad6744497f785d41b715c291b02ef8142ed0369` |
| Index livré | `d76f867ee81c363ddf990db91f8b3204057611f53d45073ef3df549aa8a00ead` |
