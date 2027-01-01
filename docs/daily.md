# Météo quotidienne observée de 2010 à 2025

Adaptaviz utilise les [données climatologiques de base quotidiennes de Météo-France](https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-quotidiennes), sous [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). Le [fichier agrégé](../data/daily.json.gz) couvre les 96 départements métropolitains, Corse comprise, du 1er janvier 2010 au 31 décembre 2025. Les quatre 29 février sont conservés. Les 561 024 journées départementales comportent chacune trois mesures du même poste. Elles servent à examiner la chronologie de la pluie et de la chaleur lors des récoltes passées.

**Une station principale représente chaque département.** Toute petite région agricole (PRA) d’un département partage donc cette série lorsqu’on utilise ces observations. La pluie d’un orage, un gel très local ou la température d’un fond de vallée peuvent différer fortement sur une parcelle. Un climat observé en 2025 ne renseigne pas sur la météo exacte de 2050.

## Origine et période de transition

Le [catalogue](https://www.data.gouv.fr/api/1/datasets/donnees-climatologiques-de-base-quotidiennes/) fournit des archives compressées par département. La Corse figure dans un fichier commun codé 20. Le [descriptif des champs RR-T-Vent](https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/QUOT/Q_descriptif_champs_RR-T-Vent.csv) indique les unités et les codes de contrôle.

- De 2010 à 2024, les 95 archives CSV du 2 décembre 2026 couvrent 1950–2024. Le [script](../scripts/daily.py) extrait uniquement les jours nécessaires. Le premier téléchargement représente environ 1 Go de transfert, réduit en mémoire à une centaine de Mo d’extraits locaux compressés.
- Au 1er janvier 2027, le lot courant portait déjà sur 2026–2027 alors que le lot historique s’arrêtait à 2024. Les exports Parquet officiels de data.gouv.fr préparés du 30 décembre 2026 au 1er janvier 2027 comportaient encore 2025. Le [complément 2025](../data/daily.2025.csv.gz) conserve les 669 219 triplets poste-jour validés de cette campagne. Pour chaque lot, une ligne commençant par `#` précède les observations et donne le département, l’URL, la date de préparation et l’empreinte SHA-256 du Parquet. Les URL de ces exports sont réutilisées lors des mises à jour de la plateforme. L’empreinte permet de distinguer les fichiers.
- Une actualisation ordinaire privilégie le CSV officiel dès qu’il couvre 2025 pour le département. En son absence, elle utilise exclusivement le complément archivé dont le contenu décompressé est vérifié. Ni extrapolation ni répétition d’un millésime antérieur n’est effectuée.

## Mesures et contrôles

| Variable | Unité native | Signification |
|---|---|---|
| TN | °C | Minimum quotidien sous abri |
| TX | °C | Maximum quotidien sous abri |
| RR | mm | Pluie de 6 h UTC du jour considéré à 6 h UTC du lendemain, attribuée au premier jour |

Chaque observation doit réunir les trois champs avec des codes QTN, QTX et QRR de 0 ou 1, indiquant une donnée protégée ou validée. Les codes 2 (douteux) et 9 (premiers contrôles uniquement), les absences et les triplets incomplets sont écartés. Un zéro publié est conservé. Le script rejette un doublon de poste et date, une inversion des extrema ou une valeur sélectionnée hors de l’intervalle de contrôle de −55 à 55 °C et de 0 à 1 000 mm. Ces frontières détectent des erreurs de format. Elles ne définissent pas des limites agronomiques.

## Choix d’un poste et remplacement des jours manquants

1. Le centre de recherche est la moyenne des coordonnées des centres des PRA du département, pondérée par les hectares des cultures suivies au [RPG 2025](rpg.md), toutes cultures confondues. Si la surface suivie est nulle, les centres contribuent à poids égal. Pour la Corse, les trois derniers chiffres du code de commune dans l’identifiant du poste permettent de retrouver 2A ou 2B dans l’[index des communes](../web/public/data/communes.json). Les codes sans correspondance sont écartés.
2. On retient les postes offrant au moins 99 % des 5 844 jours ou, si aucun ne satisfait ce seuil, ceux avec le plus de triplets valides. Quand une seule PRA regroupe plus de la moitié des hectares suivis et qu’un de ces postes s’y trouve, elle a priorité. Sinon tous les postes admissibles restent candidats. La position et le nom utilisés correspondent à la dernière ligne retenue pour le numéro de poste.
3. On minimise la distance au centre en kilomètres, majorée de 0,25 km par journée manquante. Les distances emploient une approximation plane avec correction par le cosinus de la latitude moyenne. L’identifiant départage les ex æquo. La distance médiane du poste principal au centre est de 9,5 km, le maximum de 30,7 km. Aucun rendement ne sert à cette sélection. Les surfaces 2025 et la disponibilité des postes jusqu’en 2025 sont connues rétrospectivement.
4. Si le poste manque un jour, on prend le triplet complet d’un autre poste du département. La proximité au poste principal est privilégiée, avec une majoration de 1 km pour 100 m d’écart d’altitude. Si aucun poste du département ne convient, on utilise le poste principal le plus proche qui dispose des trois observations ce jour-là, sous 100 km. Les remplacements en cascade sont exclus.

Dans cette version, **57 postes sur 96** ne nécessitent aucune substitution. Parmi les 561 024 journées, **1 208 (0,22 %) sont remplacées**. Les 368 journées empruntées à un autre département se limitent aux Hauts-de-Seine (295) et à la Seine-Saint-Denis (73). L’algorithme évite de lisser les pluies intenses par moyenne spatiale. En contrepartie, il peut surestimer leur extension ou introduire une rupture artificielle au changement de poste.

**Limites pour le maïs et les cultures de plaine.** Les centres utilisés dépendent de la géométrie des PRA. La sélection ne distingue ni les parcelles irriguées, ni la culture, ni l’altitude effective des terres. En Savoie, La Féclaz à 1 328 m est à 6,1 km du centre pondéré mais peut sous-estimer les températures d’une culture dans la vallée. En Gironde, le poste de Bordeaux-Paulin peut être influencé par la ville. Les séries ne sont pas homogénéisées pour les déménagements et changements d’instruments. Le relevé de pluie n’indique pas la dose d’irrigation, le drainage ou l’état de saturation du sol. Les données de cette extraction ne comprennent pas d’évapotranspiration mesurée.

## Format et actualisation

Le fichier `data/daily.json.gz` est un JSON UTF-8 compressé en gzip.

- `series[année][département]` contient trois blocs contigus de 365 ou 366 entiers, dans l’ordre TN, TX puis RR. Diviser par 10 pour lire les températures en °C et la pluie en mm. Les jours sont ordonnés du 1er janvier au 31 décembre.
- `stations[département]` fournit l’identifiant Météo-France, le nom, les coordonnées du poste principal, son altitude en mètres, la distance au centre en km, le nombre de jours fournis directement et le dictionnaire `replacements` associant chaque date AAAAMMJJ remplacée à l’identifiant du poste utilisé.
- `sources` conserve les URL, dates et empreintes des fichiers bruts. `source` est l’empreinte SHA-256 du manifeste trié. L’empreinte des fichiers météorologiques ne couvre pas les poids du RPG ou la méthode de sélection.

Depuis la racine du dépôt avec l’environnement Python de préparation activé, les commandes suivantes contrôlent puis régénèrent le jeu.

```sh
python scripts/daily.py --check
python scripts/daily.py --offline --check
python -m unittest discover -s tests -p test_daily.py
python scripts/daily.py
```

Le contrôle hors ligne exige le cache des extraits Météo-France. Les tests utilisent uniquement les fichiers du dépôt. Le nombre de téléchargements simultanés est réglable avec `--workers` de 1 à 8, par défaut 5. Après toute actualisation, comparer les postes, substitutions et résultats de validation. Toute nouvelle année nécessite une vérification des fenêtres de réglage et de contrôle.

La reconstruction exceptionnelle du complément via `python scripts/daily.py --snapshot-2025` utilise DuckDB 2.0.1 et les fichiers Parquet originaux. Cette commande refuse d’écraser la copie si les données ou leurs métadonnées ont changé. Elle est indépendante des mises à jour usuelles, qui utilisent la bibliothèque standard et Shapely.
