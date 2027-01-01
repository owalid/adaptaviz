# V4 et rendements agricoles en France

[Consulter la comparaison V4 et V5](validation.md)

## Résultats sur 2020–2025

Le modèle classe les départements selon leur indice de compatibilité. On compare ce classement à celui des rendements médians d’Agreste, à culture et campagnes identiques. La comparaison principale utilise les deux stress, les réserves régionales disponibles et le mode **Réf. Agreste**. La carte s’ouvre en **Pluvial** pour ne pas supposer que l’utilisateur dispose d’eau. Les scénarios personnalisés n’entrent pas dans le contrôle.

[Résultats par culture](validation-v4.csv) · [Détail départemental](erreurs-departements-v4.csv) · [Formules de l’indice](methode.md) · [Programme de calcul](../scripts/validate.js) · [Comparaison V2 et V3](validation-v3.md)

| Culture | Dép. | ρ national V3 → V4 | Écart absolu moyen de rang en points V3 → V4 | Dép. réservés | ρ des quatre régions V3 → V4 |
|---|---:|---:|---:|---:|---:|
| Blé tendre | 91 | 0,235 → 0,363 | 30,4 → 27,0 | 30 | 0,259 → 0,611 |
| Blé dur | 52 | 0,300 → 0,295 | 25,6 → 28,7 | 18 | −0,101 → 0,558 |
| Maïs grain | 78 | 0,087 → 0,354 | 31,6 → 26,2 | 21 | 0,482 → 0,290 |
| Colza | 84 | −0,277 → 0,511 | 38,0 → 23,0 | 28 | −0,393 → 0,491 |
| Orge | 90 | 0,569 → 0,510 | 21,5 → 22,7 | 30 | 0,587 → 0,631 |

Au niveau national, la corrélation augmente pour **16 des 19 cultures comparables**. Moyennée à poids égal par culture, elle passe de 0,236 à 0,359. L’erreur moyenne diminue de 28,9 à 26,1 points. Le blé dur, l’orge et le haricot sec reculent. La fève conserve une corrélation négative (−0,109). Dans les quatre régions dont aucun rendement n’a servi au réglage, les résultats progressent pour **11 cultures sur 17**. Le maïs, le seigle, le soja, la lentille, le tournesol et l’oignon y reculent.

**Limite du protocole.** Les campagnes récentes étaient déjà connues à la conception de la V4, car leurs résultats V3 ont motivé ce travail. Elles sont écartées du calcul des coefficients. Une confrontation sur de nouvelles campagnes reste nécessaire pour estimer la généralisation des gains. Les 1 051 couples ne sont pas indépendants entre eux, notamment en raison des climats voisins.

![Confrontation des rendements de colza aux indices](rendements-v4.png)

## Ce que chaque donnée change

On modifie une seule entrée à la fois, sans recalculer les coefficients. Chaque colonne compare les scores aux mêmes rendements départementaux, toutes pratiques confondues.

| Culture | ρ V4 de référence | Sans irrigation | Sans stock du sol | Dates fixes partout | Thermique seul | Hydrique seul |
|---|---:|---:|---:|---:|---:|---:|
| Blé tendre | 0,363 | 0,371 | −0,133 | 0,441 | 0,452 | 0,156 |
| Blé dur | 0,295 | 0,259 | −0,021 | 0,295 | 0,251 | 0,169 |
| Maïs grain | 0,354 | −0,050 | 0,452 | 0,358 | −0,128 | 0,371 |
| Colza | 0,511 | 0,511 | 0,250 | 0,511 | 0,468 | 0,348 |

- **Blés.** L’intégration du stock est associée à un meilleur classement. Le blé tendre se classe mieux avec les dates fixes ou le seul stress thermique. Les [dates Céré’Obs](cereobs.md) sont parfois tirées d’une seule campagne et ne couvrent que 27 départements. Il faudra vérifier sur des séries plus longues si ces différences persistent avant de modifier les fenêtres.
- **Maïs.** Le classement national change beaucoup avec l’irrigation et se dégrade avec le stock par rapport à la variante sans stock. Pour les quatre régions réservées, le retrait du stock fait au contraire baisser ρ de 0,290 à −0,090. Les décalages entre PRA, zones effectivement cultivées et terres irriguées restent importants. Les dates observées disponibles dans 14 départements ont peu d’effet sur le classement national.
- **Colza.** La période de floraison et de formation des siliques, les seuils de chaleur et la réserve modifient fortement le résultat par rapport à la V3. Deux colonnes sont identiques à la référence par construction. Céré’Obs ne couvre pas le colza et la quantité d’irrigation 2017 est inconnue. La V4 emploie la date indicative du 15 avril et reste en pluvial. Le scénario manuel de 34 mm reprend la moyenne irriguée de 2021.

## Où l’indice se trompe

| Culture et département | Indice médian V4 | Rendement médian en q/ha | Écart de rang en points |
|---|---:|---:|---:|
| Blé tendre en Lozère | 82,51 | 40,94 | +71,1 |
| Maïs grain dans les Bouches-du-Rhône | 25,68 | 103,17 | −84,4 |
| Colza en Ariège | 77,16 | 26,00 | +72,3 |

En Lozère, le modèle attribue au blé un indice hydrique de 94,4. En Ariège, celui du colza atteint même 100. Le modèle ne pénalise pas l’excès d’eau et ne représente ni les maladies ni les accidents d’implantation. Dans les Bouches-du-Rhône, le maïs obtient 6,0 en pluvial et 25,7 en référence, avec un indice thermique de 87,5. Les volumes locaux et les dates d’irrigation méritent d’être vérifiés. En Haute-Corse, les PRA ne disposent d’aucune réserve estimée et le maïs est sous-classé de 46,8 points. Ces constats identifient des pistes à examiner, sans attribuer les écarts à une cause précise.

### Contrôle séparé des deux modes de production du maïs

Les [séries de maïs d’Agreste](../data/mais-irrigation.csv) permettent de séparer les rendements selon l’irrigation. Chaque groupe conserve au moins quatre années éligibles et 100 ha du mode concerné pour chaque année. Le climat et les poids du RPG restent ceux du maïs de l’ensemble du département. La branche irriguée applique le volume 2017 sur toute la surface, sans connaître la dose réelle de chaque année.

| Récoltes comparées | Départements | ρ V3 → V4 | Erreur de rang V3 → V4 |
|---|---:|---:|---:|
| Non irriguées | 72 | −0,063 → 0,396 | 35,9 → 25,7 |
| Irriguées | 64 | 0,000 → 0,068 | 35,9 → 32,9 |

La faible concordance en irrigué limite l’utilisation du classement pour comparer des parcelles irriguées. Les échantillons diffèrent. Comparer leurs résultats ne mesure pas l’effet causal d’un apport. Les pratiques, équipements, variétés et sols peuvent changer simultanément.

## Construction de l’échantillon

1. Les [séries Agreste définitives](agreste.md) apportent 29 504 rendements départementaux 2010–2025 sur 23 cultures. Les [surfaces du RPG 2025](rpg.md) donnent 9 636 poids pour 22 cultures sur 709 petites régions agricoles (PRA). Les 714 PRA restent visibles sur la carte. Les cultures du catalogue sans appariement sont le basilic, le blé compact, le sarrasin et le chou-fleur. Le riz, la tomate et l’épinard ont trop peu de départements après filtrage.
2. On retire successivement 11 994 observations Agreste de moins de 100 ha, 497 observations de 2025 de qualité autre que 1 ou inconnue, 1 347 observations sans base de comparaison en 2025 ou avec moins de 100 ha au RPG et 124 observations dont le rapport surface RPG / surface Agreste 2025 sort de [0,5, 2]. Le statut de 2025 ne renseigne pas les années antérieures. Le statut manque pour 79 lignes de maïs en 2025. Sept lignes ont le niveau 1, deux le niveau 2. Les cinq départements avec production irriguée sur zéro hectare cette année-là perdent aussi leur base de comparaison pour les autres années. Les filtres sont des choix de prudence, sans valeur normative.
3. Il reste **15 542 observations appariées**. On applique les deux versions de l’indice au même climat mensuel [ERA5](https://doi.org/10.57966/128g-6s70) de l’année civile de récolte, pour chaque PRA. On calcule ensuite la moyenne des scores entiers pondérée par les hectares de cette culture au RPG dans le département. On prend séparément la médiane des indices annuels et celle des rendements annuels, pour les mêmes campagnes. En V3 et pour les 21 cultures non spécialisées en V4, les mois après récolte peuvent contribuer à la pluie annuelle ou à la fenêtre optimisée. C’est une analyse rétrospective.
4. Le **réglage** utilise 6 279 observations de 2010 à 2019, au moins six campagnes par département et culture. Il exclut Bretagne, Bourgogne-Franche-Comté, Hauts-de-France et Occitanie. Les codes proviennent de l’[API Géo](https://geo.api.gouv.fr/departements?fields=nom,code,codeRegion) conservée dans [departements.json](../data/departements.json). Les quatre régions restent entièrement hors du réglage, même pour les années antérieures à 2020.
5. Le **test national** porte sur 5 862 observations de 2020 à 2025 avec au moins quatre campagnes, soit 1 051 couples culture–département. Il inclut des départements du réglage sur de nouvelles années. Le **test spatial** en est le sous-ensemble des quatre régions réservées. Les années restantes, hors groupe ou en série trop courte, sont écartées. Les effectifs de réglage et de test national sont répétés sur les deux lignes du CSV par culture et ne doivent être additionnés qu’une fois.
6. La sélection des départements et la pondération s’appuient sur les surfaces connues en 2025, y compris pour la décennie précédente. Cela privilégie les cultures encore présentes. La SAA utilise aussi des informations PAC. Ces sources ne sont donc pas totalement indépendantes. Les départements sans culture ne servent jamais d’exemples négatifs. On n’évalue pas ici la capacité à détecter une nouvelle zone d’implantation.

## Réglage et mesures

Pour les blés, l’orge, le maïs et le colza, le [calcul de la V4](../scripts/validate.js) croise les exposants de chaleur 1, 0,5 et 2 avec les exposants hydriques 1, 0,5 et 1,5. Le premier profil est (1, 1). Avec au moins 20 départements de réglage, la [sélection](../scripts/statistics.js) retient la meilleure corrélation de rang si elle dépasse de plus de 0,03 le maximum entre zéro et celle du profil par défaut. Les ex æquo conservent le premier profil. Les 21 autres cultures reprennent leurs coefficients V3. Les paramètres du réservoir et les dates sont fixés en amont.

- **Spearman.** Le ρ mesure la corrélation des rangs, ex æquo au rang moyen. +1 indique un même classement, 0 une faible association monotone, −1 un classement inverse. Il faut huit départements et deux classements variables. Les alertes sous 0,30 ou sous 15 départements sont des repères descriptifs.
- **Écart de rang.** On calcule 100 × (rang de l’indice − rang du rendement) / (nombre de départements − 1), avec des rangs croissants. Un écart positif indique un département trop bien classé. L’erreur moyenne absolue est exprimée en points de rang relatif. Un score de 80 n’annonce ni 80 q/ha ni 80 % du rendement potentiel.
- **Sensibilité géographique.** On retire successivement chaque région sans ajuster les coefficients. La plage des ρ sur les groupes restants est disponible avec au moins huit départements et trois retraits valides. Elle va de 0,282 à 0,473 pour le blé tendre, de 0,167 à 0,413 pour le maïs, de 0,446 à 0,582 pour le colza. Elle ne constitue pas un intervalle de confiance.
- **Variations dans un même département.** On prend la médiane des corrélations entre campagnes d’un même département. Il faut cinq années au moins, des séries variables dans les deux versions et huit départements communs. Le blé tendre passe de −0,257 à −0,314, le maïs de −0,200 à 0,700 et le colza de −0,257 à −0,459. Les séries courtes sont instables. Un bon classement géographique peut coexister avec une mauvaise lecture des variations annuelles.
- **CMIP6.** Les simulations SSP2-4.5 de 2020–2039, avec les mêmes poids, sont aussi confrontées aux médianes de rendement 2020–2025. La corrélation nationale passe de 0,199 à 0,568 pour le blé tendre, de 0,117 à 0,437 pour le maïs et de −0,130 à 0,570 pour le colza. Les périodes se chevauchent partiellement. Aucun contrôle ne valide les récoltes futures.

## Reproduire sans téléchargement

Depuis la racine, `npm run data:validate` reconstruit les deux CSV V4, les deux CSV historiques V3 et [validation.json](../web/public/data/validation.json) avec les fichiers versionnés. Le champ `crops.mais.management` contient le test par pratique. `node scripts/validate.js --check` vérifie les sorties sans les modifier. `npm run data:quality` produit le contrôle de couverture des projections en pluvial.
