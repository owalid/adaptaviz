# Réservoir en eau utile des sols

## Données effectivement livrées

La carte d’Adaptaviz dispose d’une **estimation cartographique du réservoir utile total sur 703 des 714 petites régions agricoles**. Le [fichier de résultats](../web/public/data/soils.json) porte la mention `method = plate`. Les valeurs sont des lectures de la carte nationale publiée par le groupe Cartographie numérique des sols sur [Cartograph-e, INRAE](https://cartograph-e.hub.inrae.fr/exemples-d-applications/carte-de-france-du-reservoir-utilisable). Cette carte est issue des travaux de Roman Dobarco, Bourennane, Arrouays, Saby, Cousin et Martin (2021), [Réservoir utile des sols de la France métropolitaine, version 1](https://doi.org/10.15454/9IRARJ). Cartograph-e attribue la figure à Arrouays et coll. (2022), *Revue des Œnologues*, 182, p. 19–20. Le [GIS Sol](https://gissol.hub.inrae.fr/donnees-et-outils/donnees/reservoir-utile-des-sols) décrit les limites des estimations par fonctions de pédotransfert.

Le **1er janvier 2027**, l’entrepôt Recherche Data Gouv et l’URL directe du GeoTIFF ont renvoyé une réponse HTTP 503. Le message de maintenance annonçait une réouverture le 4 janvier 2027. La version livrée utilise donc la planche numérique disponible chez INRAE. Le raster scientifique à 90 m et sa variance n’ont pas été téléchargés. Le code de remplacement par ce raster est fourni et testé sur données synthétiques.

Le [fichier total de référence AWCr_mm_0_200.tif](https://doi.org/10.15454/9IRARJ/XFBF6W) inclut les éléments grossiers et la profondeur modélisée du sol dans la limite de 2 m, selon [sa notice DataCite](https://api.datacite.org/dois/10.15454/9IRARJ/XFBF6W). La planche indique le RU en millimètres et renvoie au jeu de données 2021 sans identifier le fichier de rendu. Une moyenne régionale de ce stock potentiel ne renseigne ni l’humidité à une date donnée, ni la profondeur réellement explorée par les racines. Aucune hypothèse de recharge ou d’irrigation n’intervient dans l’extraction.

## Géoréférencement et agrégation

Le [script de préparation](../scripts/soil.py) utilise uniquement les valeurs de la légende et la géométrie des régions. Il n’emploie aucun rendement pour caler la carte.

1. Lire la [planche INRAE](https://cartograph-e.hub.inrae.fr/var/hub_internet_ces_theia_cns/storage/images/7/9/4/2/2497-1-fre-FR/2dabcb83e28b-ru_france_en.png) de 813 × 778 pixels. Vérifier son empreinte SHA-256, qui garantit que le calage reste rattaché à la même version. L’image n’inclut pas la Corse.
2. Prendre la médiane des couleurs de la légende entre les colonnes 35 et 59 pour chaque ligne 446 à 601, en partant de zéro. Pour le pixel de carte, chercher la ligne de légende de couleur RVB la plus proche en distance euclidienne. Convertir sa position par interpolation sur l’échelle de 400 à 0 mm. L’écart vertical d’une ligne représente environ 2,55 mm. Les extrémités de la gamme et les mélanges de couleurs limitent la précision de la lecture.
3. Délimiter le continent par le plus grand ensemble connexe de pixels à une distance RVB inférieure ou égale à 60 de la légende. Combler les trous pour obtenir le masque géographique. Écarter un pixel de lisière et ne conserver pour le calcul que les pixels à une distance inférieure à 45. Cette étape exclut la légende, les textes et les couleurs trop éloignées de l’échelle. Une partie des petites îles et des façades côtières reste hors couverture.
4. Projeter les [contours PRA](../static/data/small-regions.json) en Lambert-93. Ajuster deux translations et deux échelles sur le contour du continent par moindres carrés robustes avec perte `soft_l1`, à partir de la distance à la bordure de la carte. Pour une colonne `c` et une ligne `l`, les coordonnées du coin supérieur gauche du pixel sont `X = 100400 + 1281,74 × c` et `Y = 7111600 − 1279,86 × l` en mètres. Le pas est proche de **1,28 km**, nettement plus grossier que le GeoTIFF.
5. Les pixels ont une surface constante dans la projection. Affecter leur centre à une PRA et calculer la moyenne des capacités lues sur les pixels valides. Les surfaces sont celles de la région entière. Les cultures du RPG ne servent pas à isoler les sols agricoles à l’intérieur de chaque PRA. Arrondir la moyenne à 5 mm. Cet arrondi ne constitue pas un engagement de précision.

Le rapport intersection sur union des masques continentaux atteint 99,20 %. La distance des points de bordure de la géométrie PRA au contour de la planche vaut 0,51 pixel en médiane et 1,68 pixel au 95e centile. Ces chiffres décrivent l’ajustement des contours utilisés pour le calage. Ils ne valident pas la position des structures pédologiques à l’intérieur du pays.

## Valeurs manquantes et incertitudes

Chaque entrée de `zones` conserve le code PRA à cinq caractères. `ru` est le stock moyen estimé en mm, `n` le nombre de pixels valides, `coverage` la fraction de pixels retenus parmi ceux dont le centre tombe dans la région sur la grille. Une absence de données reste `null`. Les six PRA corses sont absentes de la planche. Les codes 19421, 32386 et 95332 ont moins de dix pixels exploitables. Les codes 29101 et 29102 couvrent moins de 50 % des centres de pixels attendus. Ces seuils sont des choix de lecture prudente pour Adaptaviz.

Deux contrôles de sensibilité donnent une idée de l’incertitude **supplémentaire** introduite par l’utilisation de la planche.

- **Position.** Le champ `shift` mesure la plus grande variation absolue de la moyenne avant arrondi, en décalant la grille de deux pixels à gauche, à droite, en haut puis en bas, arrondie au mm supérieur. La médiane est de 6 mm et le 95e centile de 24 mm. Quinze PRA dépassent 30 mm et le maximum atteint 98 mm en 35098, sur douze pixels seulement.
- **Couleur.** En resserrant de 45 à 25 le seuil de distance à la légende, les moyennes régionales non arrondies changent de 0,38 mm en médiane, 14,04 mm au 95e centile et jusqu’à 70,56 mm. L’écart dépasse 30 mm pour 76047, 27353, 76048, 27077, 62039 et 54313. Les mélanges de teintes lors de la réduction de la carte et les valeurs proches des limites de la palette peuvent biaiser la moyenne.

Ces mesures ne sont ni des intervalles de confiance ni la variance scientifique du modèle INRAE. Les différences de sols à l’intérieur d’une région peuvent être importantes. Avant tout conseil à la parcelle, confronter le résultat à un diagnostic de terrain et aux caractéristiques de la culture.

## Actualisation

Les commandes suivantes se lancent depuis la racine du dépôt, après installation des dépendances Python de préparation.

```sh
python scripts/soil.py --check
python scripts/soil.py --offline --check
python scripts/soil.py --offline --registration
python -m unittest discover -s tests -p test_soil.py
```

La première commande télécharge la planche dans le cache et vérifie que le résultat publié est reproductible. Retirer `--check` pour reconstruire le JSON. La troisième commande recalcule les paramètres de calage et le contrôle de sensibilité aux couleurs sans remplacer les fichiers.

### Substituer le GeoTIFF à 90 m

Une fois le dépôt accessible, télécharger le produit total V1 et tester l’agrégation dans un fichier distinct.

```sh
python scripts/soil.py --download-tif --output .cache/soil/soils-90m.json
```

Le script compare l’empreinte MD5 publiée `d3c9ef312fb66a208a63f275c1623900`, vérifie la bande et le système projeté en mètres, puis lit par tuiles de 1 024 pixels. Le calcul exclut les pixels masqués et les valeurs négatives. La couverture du GeoTIFF rapporte la surface des pixels valides à la surface géométrique de la PRA, plafonnée à 100 %. Le script refuse la publication si moins de 675 PRA sont couvertes. Si la projection ou les unités diffèrent des métadonnées attendues, vérifier le raster avant d’adapter le lecteur.

Après comparaison des moyennes, `npm run data:soil:90m` installe le produit vérifié, recalcule les coefficients, les erreurs départementales et les indices. Examiner les différences dans les deux rapports. L’entrée `method` devient `geotiff`. Le champ `shift` propre à la planche disparaît. Les actualisations suivantes conservent le GeoTIFF et récupèrent le fichier épinglé s’il manque dans le cache. Un échec de téléchargement ou une empreinte incorrecte bloque la mise à jour du sol. Le mode `--offline` utilise le cache de la source installée. Pour une copie déjà téléchargée, `--tif chemin/vers/AWCr_mm_0_200.tif` permet aussi une lecture locale.
