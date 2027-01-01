# Confronter les indices aux rendements français

## Ce que montre le contrôle

La V3 classe mieux les départements que la V2 pour **12 des 19 cultures comparables** sur la période 2020–2025. En limitant ce test aux quatre régions dont aucun rendement n’a servi au réglage, elle progresse pour **12 des 16 cultures comparables**. La relation reste très variable. Le score de compatibilité sur 100 ne permet pas de déduire une production en quintaux par hectare.

[Résultats complets par culture](validation-v3.csv) · [Écarts par département, campagnes et surfaces alternatives](erreurs-departements-v3.csv) · [Formules de l’indice](methode.md) · [Programme de calcul](../scripts/validate.js)

![Test national du tournesol](rendements-v3.png)

| Culture | Départements, test national | Corrélation V2 → V3 | Écart absolu moyen de rang V2 → V3, en points | Corrélation V3, quatre régions réservées |
|---|---:|---:|---:|---:|
| Tournesol | 79 | −0,040 → 0,558 | 35,8 → 21,0 | 0,399 |
| Avoine | 76 | 0,532 → 0,641 | 23,1 → 19,5 | 0,621 |
| Pois protéagineux | 58 | −0,121 → 0,293 | 36,6 → 27,9 | 0,576 |
| Blé tendre | 91 | 0,326 → 0,235 | 28,3 → 30,4 | 0,259 |
| Maïs grain | 78 | 0,148 → 0,087 | 29,6 → 31,6 | 0,482 |
| Lin oléagineux | 35 | 0,594 → 0,366 | 19,9 → 26,9 | 0,136 |
| Colza | 84 | −0,384 → −0,277 | 40,9 → 38,0 | −0,393 |
| Fève et féverole | 65 | −0,446 → −0,613 | 42,2 → 45,2 | −0,725 |

La moyenne des corrélations nationales passe de 0,110 à 0,236 et l’écart absolu moyen passe de 31,0 à 28,9 points. Chaque culture a le même poids, même le haricot sec, qui n’a que neuf départements. Les comparaisons par culture sont plus informatives que cette moyenne. En particulier, une corrélation qui reste négative, même en progrès, va à l’encontre du classement recherché.

## Où l’indice se trompe

- **Blé tendre.** Le Gers obtient 73,95 sur 100 pour un rendement médian de 46,9 q/ha. Les Ardennes obtiennent 56,57 pour 81,2 q/ha. Leurs rangs sont respectivement trop haut de 86,7 points et trop bas de 70 points. Le thermique seul atteint 0,437 de corrélation nationale, l’hydrique seul 0,030. Il faut investiguer le calendrier, les excès d’eau, les sols et les variétés avant de donner plus de poids au volet hydrique.
- **Maïs grain.** La Charente est surclassée de 80,5 points et les Hautes-Alpes sous-classées de 87. Dans un contrôle distinct sur les mêmes 61 départements disposant d’au moins 100 ha pour chacun des deux modes sur les deux campagnes, la médiane des écarts irrigué moins non irrigué passe de 15 q/ha en 2021 à 36 en 2022. Les modes peuvent concerner d’autres terres, sols et exploitants. Cette association n’identifie aucun effet causal. Le RPG ne localise pas ici l’eau effectivement apportée.
- **Colza et fève.** Même quand on retire une région à la fois, la corrélation nationale du colza varie de −0,404 à −0,139 et celle des fèves de −0,658 à −0,546. Éviter d’utiliser ces classements pour sélectionner des zones de production. Une pénalité uniforme à 30 °C ou un cycle théorique mobile peut ignorer les stades déterminants.
- **Tournesol.** Le gain national masque des exceptions. Le Finistère est surclassé de 75,6 points. La corrélation des quatre régions varie de −0,228 à 0,596 quand on en retire une. Le gain ne se transpose donc pas automatiquement à chaque bassin.

## Construction de l’échantillon

1. Les [séries Agreste définitives](agreste.md) apportent 29 504 rendements départementaux 2010–2025 sur 23 cultures. Les [surfaces du RPG 2025](rpg.md) donnent 9 636 poids pour 22 cultures sur 709 petites régions agricoles (PRA). Les 714 PRA restent visibles sur la carte. Les cultures du catalogue sans appariement sont le basilic, le blé compact, le sarrasin et le chou-fleur. Le riz, la tomate et l’épinard ont trop peu de départements après filtrage.
2. On retire successivement 11 994 observations Agreste de moins de 100 ha, 497 observations de 2025 de qualité autre que 1 ou inconnue, 1 347 observations sans base de comparaison en 2025 ou avec moins de 100 ha au RPG et 124 observations dont le rapport surface RPG / surface Agreste 2025 sort de [0,5, 2]. Le statut de 2025 ne renseigne pas les années antérieures. Le maïs agrégé n’a pas de statut complet en 2025. Les cinq départements avec production irriguée sur zéro hectare cette année-là perdent aussi leur base de comparaison pour les autres années. Les filtres sont des choix de prudence, sans valeur normative.
3. Il reste **15 542 observations appariées**. On applique les deux versions de l’indice au même climat mensuel [ERA5](https://doi.org/10.57966/128g-6s70) de l’année civile de récolte, pour chaque PRA. On calcule ensuite la moyenne des scores entiers pondérée par les hectares de cette culture au RPG dans le département. On prend séparément la médiane des indices annuels et celle des rendements annuels, pour les mêmes campagnes. Les mois après récolte peuvent contribuer à la pluie annuelle ou à la fenêtre optimisée. C’est une analyse rétrospective.
4. Le **réglage** utilise 6 279 observations de 2010 à 2019, au moins six campagnes par département et culture. Il exclut Bretagne, Bourgogne-Franche-Comté, Hauts-de-France et Occitanie. Les codes proviennent de l’[API Géo](https://geo.api.gouv.fr/departements?fields=nom,code,codeRegion) conservée dans [departements.json](../data/departements.json). Les quatre régions restent entièrement hors du réglage, même pour les années antérieures à 2020.
5. Le **test national** porte sur 5 862 observations de 2020 à 2025 avec au moins quatre campagnes, soit 1 051 couples culture–département. Il inclut des départements du réglage sur de nouvelles années. Le **test spatial** en est le sous-ensemble des quatre régions réservées. Les années restantes, hors groupe ou en série trop courte, sont écartées. Les effectifs de réglage et de test national sont répétés sur les deux lignes du CSV par culture et ne doivent être additionnés qu’une fois.
6. La sélection des départements et la pondération s’appuient sur les surfaces connues en 2025, y compris pour la décennie précédente. Cela privilégie les cultures encore présentes. La SAA utilise aussi des informations PAC. Ces sources ne sont donc pas totalement indépendantes. Les départements sans culture ne servent jamais d’exemples négatifs. On n’évalue pas ici la capacité à détecter une nouvelle zone d’implantation.

## Choix des coefficients et mesures

Les [neuf profils](../scripts/statistics.js) croisent trois exposants thermiques (1, 0,5 ou 2) et trois poids de couverture hydrique (50 %, 25 % ou 75 %). Le premier profil est 1 et 50 %. Avec au moins 20 départements de réglage, on retient la meilleure corrélation de rang si elle dépasse de plus de 0,03 le maximum entre zéro et celle du profil par défaut. Une corrélation indéfinie ne qualifie aucun candidat. En cas d’égalité on garde le premier profil. Le test ne sert pas à revenir sur le choix. Sur 13 cultures éligibles, dix changent de profil. Par rapport à la V3 générique, ce réglage améliore huit corrélations nationales et en dégrade deux sur les années réservées. Le tournesol conserve les coefficients génériques.

- Le **ρ de Spearman** est la corrélation des rangs, ex æquo au rang moyen. +1 indique un classement identique, 0 une faible association monotone, −1 un classement inverse. Il faut au moins huit départements et deux classements non constants. La carotte a un classement V2 constant dans les régions réservées. La V3 seule y est calculable. Les alertes sous 0,30 ou sous 15 départements sont des repères de lecture sans valeur de test statistique.
- L’**écart de rang** vaut 100 × (rang de l’indice − rang du rendement) / (nombre de départements − 1), avec des rangs croissants. Un écart positif indique un département trop bien classé. Le rapport donne aussi la moyenne des valeurs absolues. C’est une erreur en points de rang relatif. Elle ne s’exprime ni en q/ha ni en pourcentage de récolte perdue.
- Les bornes de **sensibilité géographique** donnent le minimum et le maximum des corrélations V3 en retirant successivement chaque région, sans réajuster, s’il reste au moins huit départements et trois retraits valides. Elles ne constituent pas un intervalle de confiance.
- Le contrôle **interannuel** prend la médiane des corrélations calculées entre campagnes d’un même département. Il faut cinq années au moins, des séries variables dans les deux versions et huit départements communs. Les séries courtes sont instables. Le blé tendre passe de 0,200 à −0,257.
- Le contrôle **CMIP6** applique les deux formules aux simulations SSP2-4.5 de 2020–2039, avec les mêmes poids, face aux médianes de rendement 2020–2025. Sur ce contrôle distinct, 13 des 19 corrélations nationales progressent. C’est un contrôle de cohérence géographique sur des périodes partiellement communes. Aucune récolte de 2050 ou 2090 n’a été observée.
- Le contrôle **RPG 2019** remplace les poids de 2025 par ceux de [deux régions en 2019](../data/rpg-anchor.csv), pour les mêmes campagnes de test et le même profil. Les surfaces 2019 des deux sources doivent atteindre 100 ha et respecter le ratio [0,5, 2]. Pour 113 couples couvrant 13 cultures et 12 départements, l’écart absolu médian entre scores est d’environ 0,10 point et le maximum de 2,60 points pour le lin en Seine-et-Marne. La localisation change aussi, du point intérieur à la parcelle au centre communal. Ce contrôle régional ne mesure pas l’évolution nationale des assolements.

## Sources complémentaires à examiner

- [Céré’Obs, FranceAgriMer](https://www.franceagrimer.fr/chiffre-et-analyses-economiques/observatoires/cereobs) suit chaque semaine les stades de cinq céréales à l’échelle régionale et nationale. Comparer les périodes de floraison et de remplissage aux trois mois fixes avant de modifier les fenêtres.
- [Réservoir utile des sols, INRAE](https://doi.org/10.15454/9IRARJ) fournit un stock potentiel modélisé et son incertitude. Une partie du profil jusqu’à deux mètres peut être inaccessible aux racines. Un modèle de bilan journalier avec profondeur, état initial et irrigation serait nécessaire pour simuler un stress de la plante.
- [AgroMetInfo, INRAE](https://doi.org/10.57745/0F1QAN) et [DRIAS, Météo-France](https://www.drias-climat.fr/commande) offrent des contrôles de sensibilité aux données climatiques françaises après harmonisation des périodes et scénarios.

Ces trois pistes n’entrent pas dans le calcul publié. Toute nouvelle révision des profils devra garder un nouveau jeu de contrôle indépendant, car les résultats de 2020–2025 sont désormais connus.

Le [contrôle V4](validation.md) conserve ces calculs comme point de comparaison.
