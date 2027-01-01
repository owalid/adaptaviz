# Comment lire et reproduire les projections

## V5, les stress jour par jour

La V5 est le mode d’ouverture. Le menu **Calendrier et météo** permet de revenir à la formule mensuelle V4 pour toutes les cultures. Les deux modes comparent le climat de chaque période à la même référence CMIP6 de 1995 à 2014. Les essais rétrospectifs utilisent séparément la météo des campagnes observées.

![Calendrier du maïs selon sa précocité](calendrier.png)

### Deux usages des relevés de station

- **Évaluation historique.** Le [fichier Météo-France](daily.md) fournit la pluie et les températures minimale et maximale journalières d’une station principale par département, avec remplacement des jours manquants documenté. Le [moteur journalier](../web/src/daily.js) lit les dixièmes de mm et de °C. Pour comparer les dates, il reporte la pluie du 29 février sur le 28 et moyenne les minima et maxima de ces deux jours. Il utilise le niveau de restriction horaire le plus contraignant des deux jours. Une même station représente des terres, reliefs et climats parfois très différents.
- **Carte du futur et référence simulée.** On conserve séparément les dix séquences de 2010 à 2019, hors années du test, et on les adapte à chaque PRA. Cette construction s’inspire des [facteurs de changement mensuels](https://na-cordex.org/files/Use-of-Climate-Information-for-Decision-Making.pdf#page=34). La différence entre la température CMIP6 du mois et la moyenne des demi-sommes des extrêmes de station du même mois est ajoutée aux deux extrêmes quotidiens. La pluie journalière est multipliée par le rapport du cumul mensuel CMIP6 au cumul mensuel moyen observé sur les dix campagnes. Un dénominateur nul bloque le calcul. La moyenne des dix chronologies reconstitue exactement les 24 valeurs mensuelles visées. Les mesures d’une station fixent l’ordre des journées, les contrastes chauds et froids et la succession des pluies. Cette approche ne projette ni la chronologie propre à un modèle climatique journalier ni un changement indépendant de fréquence des orages, des séquences sèches ou de l’amplitude thermique.
- **Évapotranspiration.** Le calcul de Hargreaves indiqué plus bas est appliqué chaque jour avec la température moyenne des deux extrêmes et le rayonnement extraterrestre à la latitude de la station et au jour de l’année. Le vent, l’humidité et le rayonnement effectivement reçu ne sont pas observés. Les médianes de compteurs mensuels V4 ne sont pas ajoutées aux compteurs journaliers.

### Stades et stress

Les [références variétales](varietes.md) distinguent six groupes de précocité du maïs. Au semis par défaut du 25 avril, le groupe automatique dépend du cumul thermique médian de 2010–2019 au 30 septembre. Le groupe reste identique entre les campagnes et les scénarios. Le cumul après semis ajoute chaque jour `max(0, (Tmin + min(30, Tmax)) / 2 − 6)`. La fenêtre commence 21 jours avant la première date de franchissement du seuil de floraison et dure 70 jours. Sans floraison au 15 octobre, le score thermique est nul. Dans ce cas seul le bilan d’eau diagnostique utilise une fenêtre autour du 15 octobre. La moyenne des dates affichées exclut les échecs. Le rapport du cumul au 15 octobre au seuil du grain à 32 % d’eau, plafonné à 1, multiplie la réponse thermique. Le 15 octobre est une convention de simulation.

Les deux blés et le colza peuvent décaler leur stade selon une des 19 variétés documentées. Le calcul historique garde le calendrier de référence faute de connaître les variétés cultivées. L’orge et les autres cultures conservent leurs dates de référence V4. Pour les cinq cultures avec fenêtre de 70 jours, la composante thermique reprend la formule V4 en ajoutant aux jours pondérés la partie de la plus longue série chaude qui dépasse deux jours. Le seuil de cette série est de 35 °C pour le maïs et de 30 °C pour les quatre autres. Les autres cultures conservent la réponse EcoCrop et leur sensibilité V3, avec compteur journalier de chaleur et de gel. Leur réponse annuelle EcoCrop reste calculée sur les valeurs mensuelles ERA5 dans le test et CMIP6 sur la carte.

### Bilan hydrique journalier

1. **Stock pluvial.** On reprend les capacités, les coefficients, l’état initial au 1er janvier et la règle de prélèvement progressif de la V4, détaillés plus bas. La recharge et le prélèvement sont calculés chaque jour, y compris la montée progressive du coefficient avant la période sensible. Un jour sec reçoit moins de 1 mm.
2. **Excédent.** Une fois la demande satisfaite, tout surplus de pluie qui ne tient plus dans le réservoir pluvial est compté comme excédent. Lorsque la somme de cet excédent du jour et des deux jours précédents atteint 20 mm, on compte un jour à risque pendant la fenêtre. La réponse hydrique est multipliée par `exp(−c × jours à risque / durée)`. On utilise la même pression pluviale pour les terres irriguées et pluviales. La pénalité peut être retirée, elle est suspendue sans réserve exploitable. Les [travaux sur l’engorgement du maïs](https://www.sciencedirect.com/science/article/pii/S0378377421006119) motivent le suivi de la durée. Le seuil de 20 mm, la durée de trois jours et la réponse sont des hypothèses exploratoires. Un sol drainant peut évacuer cet excédent sans asphyxie. En l’absence de données sur le drainage, la pente et les nappes, la carte décrit un excédent potentiel.
3. **Irrigation.** Un second stock évolue avec les apports. Les jours de besoin net positif, on tente de couvrir le manque et de maintenir le stock au seuil de réduction de l’extraction L. Le volume brut est le minimum entre le budget restant, la capacité horaire du jour et `max(0, (L + besoin net − stock irrigué) / 0,8)`. La fraction efficace supposée de 80 % réduit le besoin net avant prélèvement. Un budget saisonnier est un maximum. Toute l’eau n’est pas nécessairement utilisée. L’apport journalier brut est plafonné à 6 mm, hypothèse de débit du matériel de simulation. Une restriction peut déplacer une partie du budget à un autre jour.
4. **Prélèvement.** Les [niveaux VigiEau](restrictions.md) sont relus séparément pour les eaux de surface et de nappe. L’alerte, l’alerte renforcée et la crise neutralisent respectivement 7, 11 et 24 heures par jour dans le scénario d’aspersion, pondérées par la fraction de communes à chaque niveau. Le plafond de 6 mm est multiplié par la fraction d’heures restante. La carte additionne les heures neutralisées pendant la fenêtre et divise par 24. Ces jours équivalents ne comptent pas des journées entières d’interdiction. La carte peut rejouer une année de 2013 à 2025 sur la référence et chaque projection. Le test de sensibilité applique à chaque récolte les niveaux de sa propre année. La simulation de base n’impose aucune restriction supplémentaire. Ni la source réelle des prélèvements, ni la ressource future, ni les dérogations ne sont connues.
5. **Indice.** Pour la couverture hydrique du maïs, les manques et besoins des 21 jours centrés sur la floraison reçoivent un poids double. Ce choix explore la [sensibilité du maïs aux périodes d’apport](https://www.arvalis.fr/infos-techniques/mais-comment-adapter-lirrigation-en-cas-de-ressources-en-eau-limitees). Les déficits affichés en mm restent les cumuls physiques non pondérés. Les formes de réponse thermique et hydrique de la V4 sont conservées sous réserve des modifications ci-dessus et des [exposants du test V5](validation.md). Le mode combiné fait la moyenne des produits des réponses calculés par séquence, puis arrondit sur 100. Le produit des deux moyennes affichées peut donc différer du total. Les stress individuels moyennent séparément leur propre réponse. Les scénarios personnalisés n’entrent pas dans le réglage.

### Exemple V5 en Beauce

Pour le maïs en Beauce, sous SSP2-4.5 en 2040–2059, le groupe automatique est G1. On obtient 22/100 en pluvial et 50/100 avec un budget de 126 mm sur toute la surface. Les alertes superficielles de 2022 correspondent à 43,6 jours équivalents sur la période sensible, pour un apport brut moyen de 123,1 mm et un indice de 48/100. Les alertes souterraines ne réduisent pas la capacité dans cette zone cette année-là. Ce résultat décrit la simulation du pilotage avec report possible du budget, sans prouver une économie d’eau ni une variation du rendement réel.

![Simulation de restrictions superficielles de 2022](restrictions.png)

## De la maille climatique à la région agricole

La V5 exploite le [jeu CMIP6 à 0,25° du World Bank Climate Change Knowledge Portal](https://doi.org/10.57966/b54h-7s87), issu de NEX-GDDP-CMIP6. Les [métadonnées CCKP](https://climateknowledgeportal.worldbank.org/metadata) et le [catalogue AWS](https://worldbank.github.io/climateknowledgeportal/README.html) décrivent les produits. Les 78 NetCDF de température moyenne et précipitations de l’[inventaire](cckp-sources.json) portent une date de modification du 1er avril 2026. Il s’agit du millésime des fichiers diffusés. Il ne date ni une campagne de mesures ni un nouvel exercice de simulation.

| Sélection | Interprétation |
|---|---|
| Référence | 1995–2014, climat historique simulé |
| 2030, 2050, 2070, 2090 | 2020–2039, 2040–2059, 2060–2079, 2080–2099 |
| SSP1-2.6, SSP2-4.5, SSP5-8.5 | Trajectoires d’émissions faibles, intermédiaires et très élevées |
| tas, pr | Température moyenne mensuelle en °C et cumul mensuel de précipitations en mm |
| median, p10, p90 | Médiane, dixième et quatre-vingt-dixième percentiles des modèles disponibles dans chaque maille |

Les trajectoires ne reçoivent pas de probabilité. Les horizons sont des intervalles de vingt ans. Ils ne donnent pas la météo d’une année précise. Pour la température moyenne et la pluie, l’ensemble historique et SSP5-8.5 comptent 28 modèles. SSP1-2.6 en compte 27, sans GFDL-CM4, et SSP2-4.5 également 27, sans HadGEM3-GC31-MM. Une partie des écarts peut donc tenir à la composition des ensembles. Les trois trajectoires SSP ne constituent pas une prolongation des courbes RCP du hackathon.

[Le script d’extraction](../scripts/climate.py) lit le format NetCDF classique par tranches HTTP, avec contrôle d’ETag pour ne pas assembler deux versions d’un même fichier. Il vérifie le scénario, la période, le calendrier, le nombre de mois, la variable, le percentile, les unités, les coordonnées et la cohérence numérique. Les douze pas de l’année climatologique sont lus dans l’ordre janvier–décembre déclaré par le produit. Leurs douze horodatages ne sont pas téléchargés séparément. Si la disposition des tableaux change, le contrôle du format doit être réexaminé.

Le calcul intersecte directement les mailles et les polygones d’origine, avant simplification de la carte. Pour chaque PRA, la surface intersectée en degrés carrés est multipliée par le cosinus de la latitude du centre de maille puis normalisée. Cette approximation tient compte du rétrécissement des longitudes vers le nord. Elle ne pondère ni par la surface cultivée ni par type de sol. Au total, 4 453 intersections couvrent les 714 zones. Une région touche entre 1 et 20 mailles, avec une médiane de 6. Vingt régions se trouvent dans une seule maille.

La grille de 0,25° représente environ 28 km du nord au sud et 18 à 21 km d’ouest en est en métropole. Le relief et les contrastes locaux sont lissés. Les limites agricoles héritées n’ont pas de millésime confirmé. Pour 42 polygones, le centre fourni se trouve à l’extérieur du contour. Le [compactage de la carte](../scripts/regions.js) déplace alors uniquement le repère graphique vers un centre communal intérieur proche. Ce repère n’intervient pas dans le calcul.

## Base climatique et ancien indice V2

Le [moteur JavaScript](../web/src/model.js) est commun au navigateur et au rapport. Il lit des centièmes de °C et de mm dans le [fichier climatique](../web/public/data/climate.json). Chaque entrée est indexée par scénario et période, puis par code PRA. Elle stocke trois tableaux dans l’ordre médiane, P10, P90. Chacun contient les douze températures puis les douze précipitations. Le champ `source` est le SHA-256 du manifeste compact indexé par URL, pas une empreinte des NetCDF mondiaux.

On prend la moyenne spatiale pondérée de chaque statistique mensuelle. L’indice utilise les douze médianes de température et la somme des douze médianes de pluie. La température annuelle affichée est la moyenne simple des douze températures mensuelles. Une somme de médianes ne donne généralement pas la médiane des sommes annuelles. La bande du graphique relie les moyennes spatiales de P10 et P90. Elle indique une dispersion mensuelle. Elle ne représente ni un intervalle de confiance du score ni une trajectoire d’un modèle individuel.

1. **Réponse aux seuils.** Pour une variable donnée, la compatibilité vaut 1 entre les deux bornes optimales [EcoCrop](cultures.md), 0 au-delà ou aux limites absolues. Entre une borne absolue et son optimum, l’interpolation est linéaire.
2. **Température.** Pour une durée de cycle `n` dérivée de la fiche FAO, tester les douze départs possibles avec retour à janvier. Pour chaque fenêtre, calculer `1 − racine(moyenne((1 − compatibilité mensuelle)²))`. Conserver le maximum. Cette convention pénalise les gros écarts et évite de multiplier mécaniquement les pénalités sur les cycles longs. Une égalité conserve la première fenêtre. Un mois défavorable n’est pas à lui seul éliminatoire.
3. **Précipitations.** Appliquer la réponse aux seuils au cumul des douze mois, conformément à l’unité annuelle des fiches. Cela ne mesure pas l’alimentation en eau de la plante pendant le cycle.
4. **V2 de comparaison.** L’ancien indice arrondit le produit des réponses thermique et pluviale non arrondies multiplié par 100. Cette formule est conservée pour mesurer les changements sur les mêmes données.
5. **pH.** Le comparateur confronte la mesure saisie aux quatre seuils EcoCrop. Il affiche une mention distincte, sans modifier l’indice ni son classement. La profondeur et la méthode de mesure restent à vérifier.

## Variables communes et calcul historique en V3

Le [second extracteur](../scripts/stress.py) ajoute quatre variables aux douze projections et à la référence. Le [manifeste](stress-sources.json) recense 52 fichiers CMIP6 de médianes mensuelles et six séries [ERA5](https://doi.org/10.57966/128g-6s70). Les fichiers de températures minimales et maximales moyennes datent d’avril 2026. Ceux de chaleur et gel datent de mars 2024. Les ensembles de jours chauds comptent 28 ou 29 modèles, un de plus que les autres variables. Les médianes assemblées ne représentent donc pas la météo conjointe d’une simulation unique.

Les six séries ERA5 proviennent de l’ECMWF, Copernicus Climate Data Store, via le World Bank Climate Change Knowledge Portal. Dans les séries 1950–2025 révisées en juin 2026, seules les lignes couvrant la métropole et les années 2010 à 2025 sont téléchargées. Cette réanalyse climatique sert à la [confrontation aux rendements](validation.md). Elle ne remplace pas la référence historique simulée de la carte.

Le [fichier de stress](../web/public/data/stress.json) ajoute trois blocs de douze mois par PRA, en centièmes, dans l’ordre ET₀ en mm, jours de chaleur et jours de gel. Les [séries de contrôle](../data/era5.json) contiennent en tête les températures et les pluies de chaque année, puis ces trois mêmes blocs. Les valeurs sont pondérées spatialement avant le calcul des indices. Les jours sont fractionnaires après agrégation.

### Trois mois de surveillance

| Fenêtre de calcul | Cultures |
|---|---|
| Avril à juin | Blés, orge, seigle, avoine, colza, pois, fève, lin, épinard |
| Mai à juillet | Pois chiche, lentille, pomme de terre, carotte, oignon, chou-fleur |
| Juin à août | Maïs, sorgho, riz, soja, tournesol, haricot, sarrasin, tomate, basilic |

Ces fenêtres nationales sont des hypothèses exploratoires fixées par groupe. Elles restent indépendantes de la fenêtre thermique optimale. Les publications d’ARVALIS sur les [blés après floraison](https://www.arvalis.fr/infos-techniques/bles-un-tour-deau-apres-floraison-reste-encore-efficace) et le [maïs lors des stress estivaux](https://www.arvalis.fr/infos-techniques/comment-les-stress-hydriques-et-thermiques-bouleversent-les-plantes) motivent l’examen de périodes sensibles. Elles ne valident pas ces trois calendriers, leurs coefficients ou un seuil de dommages commun à toutes les espèces. La date de floraison dépend notamment de la variété, des semis et du lieu.

### Calcul

- **Chaleur et gel.** Les compteurs CCKP `hd30` et `fd` mesurent les jours avec un maximum d’au moins 30 °C et ceux avec un minimum strictement négatif. Sur les 91 ou 92 jours de la fenêtre, calculer `F = max(0, 1 − (jours chauds + jours de gel) / jours de la fenêtre)`. La somme de compteurs mensuels ne permet pas de dédupliquer une éventuelle journée cumulant les deux événements. La composante thermique est `T = réponse thermique V2 × F^k`.
- **Demande évaporative.** Dans chaque maille, calculer l’évapotranspiration de référence mensuelle selon une approximation de [Hargreaves, FAO 56, équation 52](https://www.fao.org/4/x0490e/x0490e07.htm). La formule est `ET₀ = max(0, jours × 0,0023 × (Tmean + 17,8) × √(Tmax − Tmin) × 0,408 × Ra)`. Le rayonnement extraterrestre journalier Ra, en MJ/m², est calculé à la latitude de la maille le 15 du mois. La conversion 0,408 donne l’équivalent en mm. Les températures sont les moyennes mensuelles fournies par le CCKP. L’année réelle donne le nombre de jours pour ERA5, une année de 365 jours pour les projections. Cette approximation mensuelle non recalée localement ne tient pas directement compte du vent ni de l’humidité.
- **Manque de pluie.** Pour chaque région, le déficit `D = somme(max(0, ET₀ mensuelle − pluie mensuelle))` ne reporte aucun excédent. La couverture `C = 1 − D / somme(ET₀)` vaut 1 si la demande est nulle. L’indice hydrique est `H = (1 − w) × réponse pluviale V2 + w × C`. Aucune réserve du sol, consommation propre à la culture ou irrigation n’est simulée.
- **Modes de calcul.** Les deux cases du prototype sont à nouveau disponibles. Le mode combiné arrondit `100 × T × H`. Le thermique seul arrondit `100 × T` et l’hydrique seul `100 × H`. Désactiver le dernier stress actif sélectionne l’autre. Le produit est calculé avant l’arrondi séparé des composantes affichées. Le retrait d’un critère ne simule pas une intervention agricole. Les coefficients `k` et `w` sont choisis selon le [protocole de réglage V3](validation-v3.md). Le menu des couches affiche une variable sur la carte sans changer ces coefficients.
- **Évolution.** On soustrait l’indice entier de la référence à celui du scénario, avec les mêmes paramètres et stress. Un score absent reste absent. Les bornes de couleur à 20, 40, 60, 75 et 90 sont des choix de lecture.

## V4, bilan d’eau et stades sensibles

Le [moteur agronomique](../web/src/agronomy.js) est appelé à la fois pour les simulations de la carte et les [contrôles historiques V4](validation-v4.md). Deux blocs de douze valeurs sont ajoutés aux soixante valeurs mensuelles déjà utilisées. Les séries CCKP `sd` et `hd35` mesurent les jours chauds aux seuils de 25 et 35 °C, en centièmes de jour dans les fichiers. Le seuil de 25 °C est strict dans les métadonnées CMIP6 et inclusif dans celles d’ERA5. Les [28 fichiers sources](extremes-sources.json) sont extraits par [extremes.py](../scripts/extremes.py) sur la même grille et les mêmes années que les autres variables.

### Fenêtres de calcul

Pour les cinq cultures suivantes, on commence le nombre de jours indiqué avant le stade et on observe **70 jours**. Le [calendrier régional Céré’Obs](cereobs.md) disponible avant 2020 remplace les dates indicatives pour 27 départements du blé tendre et 14 du maïs grain. Les autres territoires emploient les dates ci-dessous. Le colza se situe hors du champ de l’observatoire. Les deux types d’orge ne sont pas réunis faute de poids. Les dates restent identiques pour chaque année et chaque projection.

| Culture | Stade et date indicative | Jours avant le stade | Kc | Part de réserve accessible | Fraction facilement utilisable p | Seuils de froid |
|---|---|---:|---:|---:|---:|---|
| Blé tendre | Épiaison le 20 mai | 28 | 1,15 | 75 % | 0,55 | 5 à 12 °C |
| Blé dur | Épiaison le 15 mai | 28 | 1,15 | 75 % | 0,55 | 5 à 12 °C |
| Orge | Épiaison le 7 mai | 28 | 1,15 | 65 % | 0,55 | 3 à 11 °C |
| Maïs grain | Floraison femelle le 19 juillet | 21 | 1,20 | 65 % | 0,55 | 10 à 18 °C |
| Colza | Floraison le 15 avril | 7 | 1,10 | 60 % | 0,60 | 4 à 11 °C |

Les ordres de grandeur des coefficients culturaux Kc et des fractions p s’appuient sur [FAO 56, tableau 12](https://www.fao.org/4/x0490e/x0490e0b.htm) et [tableau 22](https://www.fao.org/4/x0490e/x0490e0e.htm). Les fractions accessibles du stock, les dates de repli, les seuils de froid et la durée sont des hypothèses d’Adaptaviz. Les travaux d’[ARVALIS sur les blés](https://www.arvalis.fr/infos-techniques/bles-un-tour-deau-apres-floraison-reste-encore-efficace), d’[ARVALIS sur le maïs](https://www.arvalis.fr/infos-techniques/comment-les-stress-hydriques-et-thermiques-bouleversent-les-plantes) et de [Terres Inovia](https://www.terresinovia.fr/fr/informations-techniques/adaptation-au-changement-climatique) motivent l’examen de la chaleur et du manque d’eau autour des stades sensibles. Ils ne valident pas ces coefficients locaux.

Pour les 21 autres cultures, la fenêtre fixe de trois mois de la V3 est maintenue avec Kc = 1, une fraction accessible de 50 % et p = 0,5. Les températures moyennes, les pluies et les nombres de jours sont pondérés au prorata des jours de la fenêtre dans chaque mois sur un calendrier de 365 jours. Les épisodes brefs et l’ordre des pluies dans le mois sont inconnus.

### Réserve et déficit avant irrigation

1. **Stock potentiel.** La [carte du réservoir utile de l’INRAE](sols.md) estime la quantité d’eau que le profil peut stocker sur une profondeur de sol allant jusqu’à deux mètres. La planche disponible permet une estimation sur 703 PRA, à environ 1,28 km par pixel. La méthode conserve la valeur manquante pour les onze autres PRA et calcule le bilan sans stock, avec un avertissement. Une réserve totale locale de 1 à 600 mm peut remplacer l’estimation de la zone sélectionnée.
2. **Recharge.** La capacité accessible C est le produit de la réserve totale par la fraction du tableau. Le stock S vaut C/2 au 1er janvier. Avant la fenêtre, chaque mois ou partie de mois ajoute la pluie et retire Kc × ET₀, avec un stock borné entre 0 et C. Le Kc passe de 0,45 à sa valeur de pleine saison pendant les 60 derniers jours, en utilisant le milieu de chaque intervalle. Il n’y a aucun report du stock de décembre.
3. **Prélèvement.** Pendant la fenêtre, pour chaque fraction de mois on calcule le besoin E = Kc × ET₀ et le manque net N = E − pluie. Un excédent recharge le stock jusqu’à C. Lorsque N est positif, le seuil de réduction de l’extraction vaut L = C × (1 − p). La quantité facile vaut B = max(0, S − L). Si N ≤ B, la culture prélève N. Au-delà, le stock restant vaut `min(S, L) × exp(−(N − B) / L)`. Quand L vaut zéro, le prélèvement reste limité au stock. Cette réduction progressive est une approximation d’Adaptaviz.
4. **Déficit.** Le déficit pluvial D est la somme des manques nets positifs non couverts par le prélèvement. Le détail climatique affiche la pluie, la demande, le stock final et le déficit de chaque partie de mois. Les surplus dépassant la capacité de stockage sont évacués, sans pénaliser l’excès d’eau.

### Irrigation

Les [enquêtes sur les pratiques culturales](irrigation.md) distinguent la part irriguée q de l’apport brut sur les hectares irrigués V. Un millimètre représente 10 m³/ha.

- **Pluvial** est le mode d’ouverture. La part et le volume valent zéro.
- **Réf. Agreste** emploie la part et l’apport moyens de 2017 de l’ancienne région, avec repli pour chaque valeur sur la moyenne nationale de 2017. Pour le maïs, la part prioritaire est la médiane des parts départementales calculées à partir des surfaces de la SAA 2010–2019, avec au moins six campagnes d’au moins 100 ha de maïs. En l’absence de part ou d’apport documenté, le scénario revient au pluvial. C’est le cas du colza. Ce mode est celui du contrôle historique.
- **Irrigué** applique de 0 à 600 mm à toute la surface. Les volumes moyens nationaux de 2021 sont proposés à titre illustratif. Ils restent exclus du réglage et du test.

Sur les hectares irrigués, le modèle affecte au plus 80 % du volume de campagne au manque pendant la fenêtre, soit A = min(D, 0,8 × V). Le déficit résiduel moyen vaut D − q × A. Les dates d’apport et le rendement du matériel sont inconnus. La simulation suppose que l’eau peut être apportée au moment utile. Elle ne modélise ni les tours d’eau ni les restrictions et n’augmente pas le stock de fin de période.

### Passage à l’indice

Pour les cinq cultures spécialisées, le facteur F de température moyenne vaut 0 sous le premier seuil du tableau et 1 à partir du second, avec interpolation linéaire entre les deux. Les nombres de jours chauds J25, J30 et J35 sont des compteurs emboîtés. Une journée dépassant plusieurs seuils reçoit donc plusieurs fractions de poids. On note G le nombre de jours de gel. Les [exposants a et b](validation-v4.csv) dépendent de la culture.

- Pour le maïs, T = F × exp(−a × (0,25 × J30 + 0,75 × J35 + 2 × G) / 70).
- Pour les blés, l’orge et le colza, T = F × exp(−a × (0,70 × J25 + 0,30 × J30 + 2 × G) / 70).
- Si M est la somme des besoins E, la réponse hydrique H vaut `(1 − q) × (1 − D / M)^b + q × (1 − (D − A) / M)^b`. On combine les indices pluvial et irrigué après application de l’exposant. Si la demande est nulle, H vaut 1.

Les 21 autres cultures conservent la réponse thermique V3 et la pondération de la pluie annuelle. La couverture hydrique est désormais `1 − (D − q × A) / M`, ou 1 si la demande est nulle. Dans tous les cas l’indice combiné est arrondi après multiplication de 100 × T × H. Un seul stress actif donne 100 × T ou 100 × H arrondi. Carte, référence, comparateur, matrice des scénarios et CSV emploient les mêmes réglages.

### Exemple V4 en Beauce

Pour le maïs en Beauce (28342), la réserve cartographique est d’environ 230 mm dont 149,5 mm supposés accessibles. Sous SSP2-4.5 en 2040–2059, le déficit pluvial sur la période sensible est de 181,7 mm. La moyenne irriguée nationale de 126 mm en 2021 donne un apport efficace simulé de 100,8 mm sur les surfaces concernées.

| Scénario | Déficit résiduel moyen | Indice combiné |
|---|---:|---:|
| Pluvial | 181,7 mm | 34 |
| Référence Agreste, 125,5 mm sur la fraction irriguée | 103,2 mm | 59 |
| Apport de 126 mm sur toute la surface | 80,9 mm | 67 |

![Réserve et simulation du maïs en Beauce](water-v4.png)

## Contrôles et limites

Le [rapport de qualité](qualite-indices.csv) recense 26 cultures × 13 contextes, soit 338 lignes et 241 332 évaluations en pluvial avec les deux stress actifs. Aucune combinaison ne place au moins la moitié des zones à zéro ou à cent. Ce contrôle de saturation ne valide pas les classements. Les hausses et baisses de cinq points sont descriptives.

L’indice ignore notamment les changements de semis, la photopériode, la vernalisation, le CO₂, les ravageurs, les épisodes consécutifs et les contraintes économiques. Les moyennes masquent la variabilité interannuelle. Les résultats restent régionaux, même en présence d’une valeur de sol saisie. Les [contrôles de rendement](validation.md) montrent des discordances importantes selon les cultures et les départements.

## Crédits

World Bank Climate Change Knowledge Portal, [CMIP6](https://climateknowledgeportal.worldbank.org/), avec les groupes de modélisation du WCRP et l’ESGF. Les projections NEX-GDDP-CMIP6 sont préparées par le Climate Analytics Group et le NASA Ames Research Center et distribuées par le NASA Center for Climate Simulation. Voir [Thrasher et coll., 2022](https://doi.org/10.1038/s41597-022-01393-4) et les [conditions par modèle](https://wcrp-cmip.github.io/CMIP6_CVs/docs/CMIP6_source_id_licenses.html). Le [catalogue de la Banque mondiale](https://datacatalog.worldbank.org/infrastructure-data/search/dataset/0042297/climate-change-knowledge-portal-projected-climate-data-cmip6-0-25-degree) décrit la série. Les transformations spatiales et les indices sont propres à Adaptaviz.
