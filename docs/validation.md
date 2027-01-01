# V5 et récoltes françaises de 2020 à 2025

**Le maïs irrigué reste mal classé entre départements.** La V5 suit mieux les variations entre campagnes d’un même département. Les deux questions exigent des calculs différents. Les indicateurs ci-dessous comparent les rangs de l’indice aux rangs des rendements observés en q/ha.

[Résultats V4 et V5](validation.csv) · [Détail départemental](erreurs-departements.csv) · [Maïs par campagne et mode de production](mais-campagnes.csv) · [Méthode](methode.md) · [Comparaison V3 et V4](validation-v4.md)

## Comparer les départements

On retient pour chaque culture les mêmes départements et années dans les deux versions. Le ρ de Spearman compare les classements des médianes de chaque département. Il vaut 1 pour un même classement, −1 pour un classement inversé. Près de zéro, le classement de l’indice apporte peu d’information sur le rang du rendement.

| Culture | Dép. | Campagnes départementales | ρ national V4 → V5 | Erreur moyenne absolue de rang, points V4 → V5 | ρ dans les quatre régions réservées V4 → V5 |
|---|---:|---:|---:|---:|---:|
| Maïs irrigué | 64 | 323 | 0,068 → −0,015 | 32,9 → 33,7 | −0,003 → 0,009 |
| Maïs non irrigué | 72 | 360 | 0,396 → 0,333 | 25,7 → 27,4 | 0,383 → 0,598 |
| Maïs grain toutes pratiques | 78 | 395 | 0,354 → 0,338 | 26,2 → 26,7 | 0,290 → 0,291 |
| Blé tendre | 91 | 543 | 0,363 → 0,391 | 27,0 → 25,6 | 0,611 → 0,670 |
| Blé dur | 52 | 294 | 0,295 → 0,346 | 28,7 → 26,3 | 0,558 → 0,539 |
| Colza | 84 | 501 | 0,511 → 0,353 | 23,0 → 26,7 | 0,491 → 0,494 |

Au niveau national, la corrélation augmente pour **11 des 19 cultures comparables**, sans compter deux fois les sous-groupes du maïs. La moyenne à poids égal passe de 0,359 à 0,382 et l’erreur moyenne de 26,1 à 25,8 points. Dans les quatre régions dont les rendements ont été écartés du réglage, la corrélation progresse pour **12 des 17 cultures comparables**, avec une moyenne de 0,240 à 0,366. Ces moyennes donnent autant de poids aux cultures présentes dans peu de départements qu’aux blés.

![Test national du maïs irrigué](rendements.png)

### Où le maïs irrigué est-il mal classé ?

La Marne obtient 83,87/100 pour 90 q/ha et se retrouve surclassée de 89,7 points de rang. La Haute-Corse obtient 21/100 pour 117,48 q/ha et est sous-classée de 83,3 points. Sa réserve du sol manque sur la carte INRAE. L’Eure-et-Loir est sous-classé de 55,6 points malgré 125 q/ha. Même en retirant successivement une région, la corrélation V5 sur le reste de la France varie de −0,137 à 0,120. **Éviter de choisir un territoire pour le maïs irrigué sur la base de cet indice.**

Le rang croissant de l’indice moins celui du rendement, divisé par le nombre de départements moins un et multiplié par 100, donne l’écart signé. Les ex æquo reçoivent leur rang moyen. La moyenne des valeurs absolues mesure l’erreur de classement. Elle ne s’exprime ni en q/ha ni en pourcentage de récolte.

### Suivre les années dans un même département

Pour chaque département avec cinq campagnes au moins, on compare les rangs des années de rendement aux rangs des années d’indice. On garde les séries variables pour les deux versions. La médiane de ces corrélations sur **62 départements de maïs irrigué** passe de **0,481 à 0,600**. La corrélation augmente dans 35 départements, diminue dans 12 et reste stable dans 15. En retirant 2022 de ces mêmes séries avant calcul, la médiane passe de 0,358 à 0,600. Il ne reste que quatre ou cinq années. Cette évolution descriptive doit être confirmée sur d’autres campagnes. Pour l’ensemble du maïs grain, la médiane reste à 0,700.

### Comparer les départements pour une seule récolte de maïs irrigué

| Année | Dép. | ρ V4 | ρ V5 | V5 avec restrictions de surface | V5 avec restrictions souterraines |
|---|---:|---:|---:|---:|---:|
| 2020 | 64 | 0,052 | −0,024 | −0,021 | −0,038 |
| 2021 | 62 | 0,203 | 0,144 | 0,146 | 0,139 |
| 2022 | 64 | 0,241 | 0,371 | 0,354 | 0,378 |
| 2023 | 64 | 0,035 | 0,002 | −0,014 | −0,001 |
| 2024 | 64 | 0,166 | 0,096 | 0,097 | 0,097 |
| 2025 | 5 | — | — | — | — |

Seule la campagne 2022 progresse dans cette comparaison géographique annuelle. Les statuts incomplets de la SAA 2025 laissent moins de huit départements de maïs irrigué pour cette année. Ces cinq observations contribuent aux séries pluriannuelles.

## Contribution des nouveaux facteurs

Le contrôle principal suppose le budget 2017 disponible, sans limitation supplémentaire. Les variantes modifient un facteur à la fois, sans réajuster les paramètres. Les deux hypothèses de ressource utilisent les niveaux historiques de chaque année de récolte.

| Variante de maïs irrigué | ρ national |
|---|---:|
| V5, scénario principal | −0,015 |
| Sans pénalité d’excédent pluvial | −0,015 |
| Date de floraison V4 à règles V5 constantes | −0,010 |
| Restrictions de surface par année | −0,056 |
| Restrictions souterraines par année | −0,037 |

- La pénalité d’excédent modifie le score de seulement 10 des 323 observations départementales du maïs irrigué. Elle distingue davantage le blé tendre, dont le ρ passe de 0,358 sans pénalité à 0,391 avec pénalité. Le drainage et l’engorgement effectifs restent inconnus.
- Les [dates de floraison](varietes.md) sont mieux reproduites en Nouvelle-Aquitaine sur les six campagnes Céré’Obs de 2020 à 2025. L’erreur absolue moyenne diminue de 6,33 à 2,67 jours. La comparaison nationale des rendements irrigués ne montre pas de bénéfice de ce changement. La variante à date fixe conserve le calcul thermique de maturité et la pondération des besoins autour du stade.
- Les [niveaux VigiEau](restrictions.md) ne précisent ni l’origine de l’eau de chaque exploitation, ni les dérogations ni le volume réellement apporté. Le plafond horaire peut redistribuer le budget vers des jours plus proches de la floraison. Un meilleur score ponctuel sous restriction ne démontre aucun bénéfice causal.
- Le passage V4 → V5 modifie simultanément la source météo, sa résolution, l’évapotranspiration, le bilan du sol, le calendrier, le pilotage et les coefficients. On ne peut pas attribuer les variations au seul pas journalier. Les cartes CMIP6 restent des simulations de climat futur.

## Construction de l’échantillon

1. Les [séries Agreste définitives](agreste.md) apportent 29 504 rendements départementaux 2010–2025 sur 23 cultures. Les [surfaces du RPG 2025](rpg.md) donnent 9 636 poids pour 22 cultures sur 709 petites régions agricoles (PRA). Les 714 PRA restent visibles sur la carte. Les cultures du catalogue sans appariement sont le basilic, le blé compact, le sarrasin et le chou-fleur. Le riz, la tomate et l’épinard ont trop peu de départements après filtrage.
2. On retire successivement 11 994 observations Agreste de moins de 100 ha, 497 observations de 2025 de qualité autre que 1 ou inconnue, 1 347 observations sans base de comparaison en 2025 ou avec moins de 100 ha au RPG et 124 observations dont le rapport surface RPG / surface Agreste 2025 sort de [0,5, 2]. Le statut de 2025 ne renseigne pas les années antérieures. Le statut manque pour 79 lignes de maïs en 2025. Sept lignes ont le niveau 1, deux le niveau 2. Les cinq départements avec production irriguée sur zéro hectare cette année-là perdent aussi leur base de comparaison pour les autres années. Les filtres sont des choix de prudence, sans valeur normative.
3. Il reste **15 542 observations appariées**. Pour chaque PRA on applique la V4 au climat mensuel [ERA5](https://doi.org/10.57966/128g-6s70) et le bilan V5 aux journées de [Météo-France](daily.md) de la même année de récolte. On calcule ensuite la moyenne des scores entiers pondérée par les hectares de cette culture au RPG dans le département. On prend séparément la médiane des indices annuels et celle des rendements annuels, pour les mêmes campagnes. Pour les 21 cultures non spécialisées dans les deux versions, les mois après récolte peuvent contribuer à la pluie annuelle ou à la fenêtre optimisée. C’est une analyse rétrospective.
4. La **base de réglage** comporte 6 279 observations de 2010 à 2019, au moins six campagnes par département et culture. Il exclut Bretagne, Bourgogne-Franche-Comté, Hauts-de-France et Occitanie. Les codes proviennent de l’[API Géo](https://geo.api.gouv.fr/departements?fields=nom,code,codeRegion) conservée dans [departements.json](../data/departements.json). Les quatre régions restent entièrement hors du réglage, même pour les années antérieures à 2020.
5. Le **test national** porte sur 5 862 observations de 2020 à 2025 avec au moins quatre campagnes, soit 1 051 couples culture–département. Il inclut des départements du réglage sur de nouvelles années. Le **test spatial** en est le sous-ensemble des quatre régions réservées. Les années restantes, hors groupe ou en série trop courte, sont écartées. Les lignes de test spatial et les sous-groupes du maïs recouvrent des observations du test national.
6. La sélection des départements et la pondération s’appuient sur les surfaces connues en 2025, y compris pour la décennie précédente. Cela privilégie les cultures encore présentes. La SAA utilise aussi des informations PAC. Ces sources ne sont donc pas totalement indépendantes. Les départements sans culture ne servent jamais d’exemples négatifs. On n’évalue pas ici la capacité à détecter une nouvelle zone d’implantation.

## Réglage et précautions

Pour les blés, le maïs, l’orge et le colza, le [programme de contrôle](../scripts/backtest.js) compare 27 profils. L’exposant de chaleur vaut 1, 0,5 ou 2, celui de couverture hydrique 1, 0,5 ou 1,5, celui d’excédent pluvial 1, 0,5 ou 2. La [sélection](../scripts/statistics.js) requiert au moins 20 départements et un gain supérieur à 0,03 au-delà du maximum entre zéro et la corrélation du profil (1, 1, 1). Les 21 autres cultures conservent leurs coefficients historiques et un exposant d’excédent de 1.

Le réglage du maïs privilégie les **seuls rendements irrigués de 44 départements** de 2010 à 2019 hors régions réservées. Les exposants choisis sont respectivement 0,5, 1,5 et 0,5. Ils restent identiques pour les trois conduites testées. La comparaison avec la V4 reproduit exactement ses effectifs et ses corrélations sur les mêmes sous-groupes. Chaque sous-groupe requiert au moins 100 ha du mode concerné sur au moins quatre années éligibles de test. L’origine des parcelles irriguées au sein du RPG reste inconnue, donc les poids de l’ensemble du maïs sont utilisés dans les deux modes.

Le choix d’un poste principal par département repose sur la disponibilité des séries de 2010 à 2025 et sur la localisation agricole de 2025. Les altitudes et les terroirs irrigables peuvent fortement différer du poste retenu. Certaines conventions variétales ont été publiées après 2019. Les coefficients sont ajustés sans rendement récent. Les résultats V4 sur les mêmes années étaient déjà connus à la conception de la V5. Il s’agit d’une évaluation rétrospective. On ne dispose pas encore d’une validation prospective indépendante.

## Reproduction hors ligne

Depuis la racine du dépôt, `npm run data:validate` régénère les rapports V3 à V5, les calendriers automatiques et les fichiers du navigateur. Les tableaux contiennent un en-tête et des champs séparés par des points-virgules. `all` désigne la production totale, `oui` le maïs irrigué et `non` le maïs non irrigué. Les codes de département sont à conserver en texte. Les indicateurs sont calculés avant arrondi. `node scripts/validate.js --check` vérifie les sorties et `npm run data:quality` contrôle les projections pluviales sur 714 PRA.
