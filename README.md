# Adaptaviz V5

Adaptaviz aide à comparer les conditions climatiques de 26 cultures dans 714 petites régions agricoles de France métropolitaine, Corse comprise. L’application montre les écarts par rapport à une référence simulée de 1995 à 2014. Elle permet de repérer des zones à étudier et de préparer une discussion avec un conseiller agricole.

**Portée du résultat.** Un point GPS ou le centre d’une commune sélectionne une région. L’indice régional ne prédit ni le rendement ni la viabilité d’une parcelle. Une réserve utile locale et une dose d’irrigation peuvent modifier le bilan hydrique. La lecture du pH dans le comparateur reste indépendante du score.

[Accéder à adaptaviz.org](https://adaptaviz.org/)

![Atlas du blé tendre, scénario SSP2-4.5 en 2040–2059](docs/atlas.png)

[Interface mobile](docs/mobile.png) · [Comparateur](docs/comparateur.png) · [Méthode](docs/methode.md) · [Audit du hackathon](docs/audit-historique.md) · [Rapport des indices](docs/qualite-indices.csv) · [Confrontation aux rendements](docs/validation.md) · [Planches botaniques](docs/illustrations.md)

## Ce que change la V5

La V5 calcule jour après jour les besoins, les réserves, l’irrigation et les excédents de pluie. **Calendrier et météo** permet de choisir le groupe de précocité et le semis du maïs, ou une variété de blé tendre, de blé dur ou de colza. On peut désactiver la pénalité d’excédent pluvial ou retrouver la méthode mensuelle V4. Les deux stress restent indépendants.

Les contrôles rétrospectifs utilisent des observations journalières de Météo-France. Pour les projections, la carte rejoue dix séquences historiques en ajustant températures et pluies aux moyennes mensuelles de chaque climat CMIP6. L’ordre des événements reste celui de 2010 à 2019. Les scénarios de prélèvement rejouent les alertes historiques de VigiEau, sans prévoir de futurs arrêtés.

![Restrictions superficielles de 2022 rejouées sur le maïs en Beauce](docs/restrictions.png)

### Le classement du maïs irrigué reste fragile

Sur 323 campagnes départementales, le modèle suit mieux les variations entre les années dans un même département. La corrélation médiane passe de 0,481 à 0,600. En revanche, la comparaison des rendements médians de 64 départements est peu fiable dans les deux versions. Les volumes effectivement apportés, la ressource et les variétés réellement implantées sont inconnus.

| Culture | Corrélation des classements départementaux V4 → V5 | Dans les quatre régions réservées V4 → V5 |
|---|---:|---:|
| Maïs irrigué | 0,068 → −0,015 | −0,003 → 0,009 |
| Maïs non irrigué | 0,396 → 0,333 | 0,383 → 0,598 |
| Maïs grain toutes pratiques | 0,354 → 0,338 | 0,290 → 0,291 |
| Blé tendre | 0,363 → 0,391 | 0,611 → 0,670 |
| Blé dur | 0,295 → 0,346 | 0,558 → 0,539 |
| Colza | 0,511 → 0,353 | 0,491 → 0,494 |

L’onglet **Rendements** compare les départements d’après les récoltes Agreste, pondère les indices par les surfaces du RPG et permet de consulter les plus grands écarts. La corrélation progresse pour 11 des 19 cultures comparables au niveau national et 12 sur 17 dans les quatre régions dont les rendements ont été écartés du réglage. Les paramètres sont réglés sur 2010–2019. Les récoltes 2020–2025 étaient déjà connues en V4. Une évaluation sur de nouvelles campagnes reste nécessaire.

[Protocole, variantes et erreurs](docs/validation.md) · [Résultats V4 et V5 par culture](docs/validation.csv) · [Campagnes du maïs](docs/mais-campagnes.csv) · [Détail départemental](docs/erreurs-departements.csv) · [Archive V4](docs/validation-v4.md) · [Calendrier](docs/calendrier.png) · [Sol et irrigation](docs/water.png) · [Graphique quotidien](docs/journalier.png)

## Utiliser le site

Les fichiers nécessaires sont fournis. Le lancement ne demande ni clé d’API ni environnement Python. Avec Node.js 22.12 ou ultérieur et npm, exécuter depuis la racine du dépôt

```sh
npm ci
npm run dev
```

Ouvrir l’URL affichée par Vite, par défaut [localhost:3000](http://localhost:3000). Si ce port est occupé, Vite en choisit un autre.

1. Rechercher une commune, son code INSEE, une zone agricole ou des coordonnées au format `48.45, 1.48`. La géolocalisation est déclenchée uniquement par le bouton de position.
2. Choisir la culture, l’horizon et les émissions. Les cases **Stress thermique** et **Stress hydrique** modifient le calcul de la carte, de la référence, du comparateur et des exports. Garder les deux cases actives ou en décocher une pour isoler l’autre. Le menu de carte change uniquement la couche affichée. Les boutons de zoom, la molette et les touches +, −, flèches et Début déplacent la vue.
3. Dans **Sol et irrigation**, choisir les pratiques et, si elle est connue, la réserve utile totale du profil. Le mode pluvial est actif à l’ouverture. Choisir **Irrigué** ou **Réf. Agreste** pour tester les restrictions de surface ou de nappe d’une année de 2013 à 2025. La dose d’eau s’applique à toutes les zones. La réserve saisie ne concerne que la région affichée. Elle est effacée lors d’un changement de région. Dans le menu des couches, choisir **Réserve utile** ou **Déficit résiduel** pour lire ces valeurs en millimètres.
4. Régler la précocité ou la variété dans **Calendrier et météo**. Dans **Voir le détail climatique**, ouvrir le graphique jour par jour pour examiner les températures, le stock, la pluie et les apports sur une séquence. Le menu de carte donne accès à l’excédent pluvial et, lorsque la simulation de restrictions est active, aux jours équivalents de restriction.
5. Dans **Voir le détail climatique**, comparer la chaleur, le gel, la pluie, l’évapotranspiration de référence, le déficit saisonnier, les douze projections, la série mensuelle et la dispersion entre modèles. Dans **Comparateur**, trier les cultures d’une zone ou les zones d’une culture. Un clic sur une ligne ouvre la carte correspondante.
6. Le bouton **Exporter** fournit un CSV UTF-8 séparé par des points-virgules pour un ensemble complet de 26 cultures ou 714 zones. À l’import dans un tableur, traiter le code PRA comme du texte pour conserver les zéros initiaux.

Les favoris sont enregistrés dans le navigateur. L’URL contient la région, la culture, les filtres climatiques, les réglages de calendrier, la ressource, la dose et la réserve locale éventuelles. Le texte de la recherche, la position GPS précise et le pH saisi restent locaux. L’index des communes est chargé au premier usage.

## Données

| Jeu | Version et couverture | Préparation et limites |
|---|---|---|
| [World Bank Climate Change Knowledge Portal](https://doi.org/10.57966/b54h-7s87) | 78 fichiers CMIP6 datés du 1er avril 2026 sur la grille de 0,25°. Médianes, P10 et P90 mensuels de température et précipitations | [Méthode et provenance](docs/methode.md), [inventaire des sources](docs/cckp-sources.json) |
| [CCKP ERA5 et CMIP6](https://climateknowledgeportal.worldbank.org/metadata) | 6 séries de réanalyse pour les récoltes 2010–2025 et 52 climatologies complémentaires de températures minimales et maximales, chaleur et gel | [Sources](docs/stress-sources.json) et [méthode de calcul du déficit hydrique](docs/methode.md) |
| [Météo-France, climat quotidien](https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-quotidiennes) | 561 024 journées départementales, minima, maxima et pluie de 2010 à 2025. Un poste principal par département | [Choix des postes et substitutions](docs/daily.md) |
| [VigiEau, historique des communes](https://www.data.gouv.fr/datasets/donnee-secheresse-vigieau) | 34 709 communes, 714 PRA, 13 années et deux ressources | [Sources et horaires simulés](docs/restrictions.md) |
| [ARVALIS](https://www.arvalis.fr/file-download/download/public/246870#page=2) et [Terres Inovia](https://www.myvar.fr/) | Six groupes de précocité du maïs et 19 variétés de blé ou de colza | [Références et contrôle de la floraison](docs/varietes.md) |
| [Céré’Obs, FranceAgriMer](https://www.franceagrimer.fr/chiffre-et-analyses-economiques/observatoires/cereobs) | Couverture partielle à partir de publications régionales et scientifiques antérieures ou relatives à 2019. Repères pour 27 départements du blé tendre et 14 du maïs | [Dates, sources et transcriptions](docs/cereobs.md) |
| [INRAE, réservoir utile](https://doi.org/10.15454/9IRARJ) | Estimations sur 703 des 714 PRA, lues sur une carte à environ 1,28 km par pixel. Le GeoTIFF à 90 m était indisponible | [Incertitudes et remplacement par le raster original](docs/sols.md) |
| [Agreste, pratiques culturales](https://agreste.agriculture.gouv.fr/agreste-web/disaron/Chd2009/detail/) | Repères 2017 pour les pratiques de référence et 2021 pour la simulation manuelle | [Surfaces et lames d’eau](docs/irrigation.md) |
| [CCKP, jours chauds](https://climateknowledgeportal.worldbank.org/metadata) | 2 séries ERA5 et 26 climatologies CMIP6 aux seuils de 25 et 35 °C | [Manifeste V4](docs/extremes-sources.json) |
| [Agreste, SAA](https://agreste.agriculture.gouv.fr/agreste-web/disaron/SAA-SeriesLongues/detail/) | 29 504 rendements départementaux de 2010 à 2025, 23 cultures | [Postes, irrigation et qualité](docs/agreste.md) |
| [Registre parcellaire graphique](https://www.data.gouv.fr/datasets/rpg) | Surfaces de 22 cultures en 2025 et contrôle régional en 2019 | [Origine, correspondances et limites du RPG](docs/rpg.md) |
| [FAO EcoCrop](https://www.fao.org/geospatial/data-and-tools/data-portals/ecocrop/en) | 26 fiches vérifiées en ligne le 1er janvier 2027, seuils historiques génériques | [Catalogue, sélection et actualisation](docs/cultures.md) |
| [API Géo](https://geo.api.gouv.fr/decoupage-administratif/communes) | 34 746 communes, noms et codes contrôlés contre le COG 2026. 26 centres sans zone et 11 dans un département voisin | [Correspondance géographique](docs/communes.md) |
| Contours des petites régions agricoles du dépôt et [Natural Earth](https://www.naturalearthdata.com/) | 714 zones héritées du hackathon, millésime à confirmer. Fond vectoriel v5.1.2 | [Fond et crédits](docs/fond.md) |

La carte s’ouvre sur le blé tendre en Beauce, scénario SSP2-4.5, horizon 2050. Ce choix illustre l’outil. Les autres trajectoires sont SSP1-2.6 et SSP5-8.5. Le nouveau modèle est expérimental. Aucune des 338 combinaisons en pluvial avec les deux stress actifs ne donne un score nul ou maximal à la moitié des régions. La dispersion des scores ne garantit pas la fiabilité des classements.

## Actualiser et contrôler

Avec npm, curl et Python 3.12, préparer un environnement dédié. Sous macOS avec pyenv, vérifier la version de l’interpréteur avant de créer l’environnement.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-data.txt
npm run data:refresh
```

Cette commande recharge les communes, vérifie le catalogue EcoCrop épinglé contre les fiches FAO, contrôle les versions CCKP, vérifie les publications Céré’Obs et recalcule leurs dates à partir du relevé versionné, prépare la carte des sols et les enquêtes d’irrigation, extrait Agreste et le RPG 2025, prépare les séries Météo-France et VigiEau, contrôle les références variétales, recalcule les intersections, le réglage, les erreurs et les indices, puis exécute les tests Python et JavaScript. Le premier passage télécharge les extraits climatiques par plages HTTP. Prévoir plusieurs Go de transfert, dont environ 1 Go pour les stations et 600 Mo pour les restrictions. Les passages suivants comparent les en-têtes avant de réutiliser les extraits locaux. Les données d’une source sont vérifiées avant son remplacement. Si une étape échoue, les étapes précédentes peuvent avoir écrit leurs sorties. Examiner les différences et relancer tous les contrôles avant de publier.

Le workflow manuel [Vérifier les sources et préparer les données](.github/workflows/data.yaml) génère une archive à examiner. Il ne modifie pas la branche. Les changements de version d’EcoCrop, de fond de carte et de génération climatique restent des migrations à examiner. Aucune actualisation planifiée n’est activée. La commande vérifie et reconstruit les millésimes documentés. Pour ajouter une campagne, vérifier les postes, la qualité, les codes PAC, les périodes et les URL dans les extracteurs, puis faire évoluer le protocole dans `scripts/validate.js` en préservant un test indépendant. Le contrôle régional RPG 2019 et les codes départementaux sont fournis séparément et restent fixes.

| Commande depuis la racine | Effet |
|---|---|
| `python scripts/climate.py --check` | Compare les sources CCKP et la publication sans modifier les fichiers publics |
| `python scripts/climate.py --offline --check` | Vérifie la reproductibilité à partir du cache local déjà rempli |
| `python scripts/stress.py --offline --check` | Vérifie les séries ERA5 et les variables CMIP6 complémentaires depuis le cache déjà rempli |
| `python scripts/extremes.py --offline --check` | Contrôle les jours chauds supplémentaires à partir du cache |
| `python scripts/soil.py --offline --check` | Vérifie la source de sol installée depuis le cache |
| `npm run data:soil:90m` | Installe le GeoTIFF original quand il est disponible et recalcule le réglage et les rapports. Voir [le contrôle préalable](docs/sols.md) |
| `python scripts/cereobs.py --check --verify-sources` | Compare les publications et les calendriers au relevé versionné. Ajouter une région ou une campagne nécessite une transcription vérifiée |
| `python scripts/irrigation.py --offline --check` | Contrôle les deux enquêtes et le découpage régional depuis le cache |
| `python scripts/daily.py --offline --check` | Reconstruit les relevés depuis les extraits locaux et le complément de 2025 |
| `python scripts/restrictions.py --offline --check` | Vérifie la série VigiEau, la couverture et le guide des restrictions |
| `python scripts/varietes.py --verify-sources --check` | Vérifie les six publications et les calendriers versionnés |
| `python scripts/agreste.py --check` | Vérifie les trois tables Agreste et le millésime de l’archive |
| `python scripts/rpg.py --offline --check --compare` | Contrôle les hectares RPG 2025 depuis le cache. Voir [le protocole 2019](docs/rpg.md) pour le contrôle régional |
| `npm run data:validate` | Reproduit hors ligne le réglage, les corrélations et les écarts départementaux à partir des fichiers du dépôt |
| `python scripts/crops.py --check --verify-fao` | Contrôle les seuils et cycles des 26 fiches en ligne |
| `python scripts/communes.py` puis `npm run data:map` | Actualise les centres et compacte les contours en TopoJSON |
| `python scripts/basemap.py` | Reconstruit séparément le fond Natural Earth épinglé |
| `npm run data:quality` | Régénère les statistiques de couverture, de saturation et d’évolution |
| `npm run data:audit` | Reproduit les défauts de l’ancienne méthode hors ligne |

## Vérifier et livrer

```sh
npm run lint
npm test
python -m unittest discover -s tests
node scripts/validate.js --check
node scripts/quality.js --check
npm run build
npx playwright install chromium
npm run test:ui
```

Vue 3, Vite et D3 produisent le site statique dans `dist/`. Les filtres recalculent les indices dans le navigateur. La géométrie est chargée une fois. Le déploiement ne sert ni les archives du hackathon ni le code Python. Pour prévisualiser le build, lancer `npm start`.

Pour développer avec Docker, utiliser `docker compose up --build` sur le port 3000. Pour la production, Caddy sert les fichiers avec compression et revalidation HTTP des jeux de données.

```sh
docker build -f Dockerfile.prod -t adaptaviz-reborn:local .
docker run --rm -p 127.0.0.1:8080:3000 adaptaviz-reborn:local
```

Le [workflow Scaleway préexistant](.github/workflows/deployment.yaml) publie l’image sur les poussées vers `main` si la configuration distante le permet. Le site statique ne fournit plus le POST interne `/api/get-geojson` du prototype. Le client lit désormais les fichiers de `web/public/data/`.

## Identité visuelle

![Lettrage Adaptaviz et exemple de fiche botanique pour l’avoine](docs/identite.png)

Le [logo en SVG](web/public/adaptaviz.svg) reprend la traverse basse du [A du hackathon](static/icon.png). Son tracé courbe évoque un sillon. Les lettres sont dessinées en vectoriel et restent indépendantes des polices du site. L’[icône d’onglet](web/public/mark.svg) reprend l’initiale en blanc sur vert.

[Alegreya](web/public/licences/alegreya.txt) compose les titres, les noms de cultures et de régions ainsi que les noms latins en italique. [Source Sans 3](web/public/licences/source-sans-3.txt) sert aux commandes et aux chiffres des tableaux. Les fichiers sont servis par le site avec leurs licences SIL OFL 1.1.

## Origines

Adaptaviz est né au hackathon [Hacktaferme](https://www.hacktaferme.fr/), organisé dans le cadre du Varenne agricole de l’eau et de l’adaptation au changement climatique. L’équipe réunissait Mathieu Jouffroy, Gabriel Colas, Clara Reichert, Mai-Nhi Vo Van Tao, Samuel Boyer, Naïm Del Ben et Othmane El-Ayadi.

Le [prototype Nuxt 2](legacy/README.md), les scripts et intrants dans [score/](score/) et les exports dans [static/data/](static/data/) restent disponibles pour l’audit. Les anciens scores sont écartés. La correction de la seule jointure modifie 14 046 des 27 105 scores totaux RCP2.6 et inverse le signe de 1 184 évolutions. Les fichiers bruts des deux autres scénarios anciens sont absents.
