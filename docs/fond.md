# Fond de carte local

Adaptaviz utilise [Natural Earth](https://www.naturalearthdata.com/), par Tom Patterson, Nathaniel Vaughn Kelso et les contributeurs du projet. Les [conditions d’utilisation de Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) indiquent que les couches cartographiques relèvent du domaine public. Le [complément hydrographique européen](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-rivers-lake-centerlines/) s’appuie notamment sur les travaux du Centre commun de recherche de la Commission européenne (CCM 2.1).

## Données et limites

Le [fond livré](../web/public/data/basemap.json) provient de la [version v5.1.2 des données vectorielles](https://github.com/nvkelso/natural-earth-vector/releases/tag/v5.1.2), extraite le 1er janvier 2027. Les couches sont généralisées pour une échelle de 1 pour 10 millions. Elles servent uniquement à l’orientation visuelle. Les rivières représentées ne renseignent ni la disponibilité en eau ni l’accès à l’irrigation.

| Collection GeoJSON | [Couches sources](https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2/geojson) | Éléments livrés |
|---|---|---:|
| `countries` | `ne_10m_admin_0_countries` | 34 pays ou territoires |
| `rivers` | `ne_10m_rivers_lake_centerlines`, `ne_10m_rivers_europe` | 100 tracés |
| `lakes` | `ne_10m_lakes`, `ne_10m_lakes_europe` | 50 plans d’eau |

Chaque collection est découpée aux limites de l’emprise WGS84 allant de 14° O à 18° E et de 35° N à 57° N. Le complément européen ajoute uniquement les éléments rencontrant la France. Le champ `properties.rank` reprend le rang cartographique `scalerank` de la source. Un rang faible correspond aux éléments à privilégier lors d’une vue d’ensemble.

Les pays utilisent le nom français `properties.name`. Le script simplifie leurs frontières ensemble pour conserver les sommets communs, puis vérifie la cohérence topologique avant et après simplification. La France assure la continuité du fond derrière les petites régions agricoles, dont les contours indépendants peuvent différer légèrement du littoral ou des frontières de Natural Earth. Le test d’appartenance d’une [commune](communes.md) s’effectue sur les polygones agricoles d’origine.

## Reproduction

Depuis la racine du dépôt, avec curl et l’environnement Python de [requirements-data.txt](../requirements-data.txt), exécuter `.venv/bin/python scripts/basemap.py`. Le script récupère les cinq GeoJSON sources, vérifie leurs empreintes SHA-256 puis remplace atomiquement le fond après validation. Pour une régénération sans réseau, passer `--source chemin/geojson` avec les cinq fichiers d’origine. L’option `--output chemin/resultat.json` permet d’évaluer une modification séparément.

La tolérance de simplification est de 0,008° et les coordonnées finales sont arrondies à quatre décimales. La version livrée a été générée avec Shapely 2.2.0 et GEOS 3.14.1. Le fichier pèse 455 005 octets, pour une empreinte SHA-256 de `a86165f12556dfb6c5482f0bb5408bceb9da29ca1b39f592fd9d62deb049091f`.

Pour changer de version, examiner la [liste des publications](https://github.com/nvkelso/natural-earth-vector/releases), vérifier les nouvelles couches puis mettre à jour la version et les cinq empreintes dans [le script](../scripts/basemap.py). Vérifier ensuite les frontières, le trait de côte et les trois collections dans l’interface.
