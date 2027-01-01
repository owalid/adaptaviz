# Où les cultures sont-elles réellement implantées ?

Le [Registre parcellaire graphique (RPG)](https://www.data.gouv.fr/datasets/rpg) de l’ASP et de l’IGN localise les cultures déclarées à la PAC. Il sert à pondérer les indices des petites régions agricoles (PRA) selon la surface qu’occupe chaque culture dans le département. Les [rendements Agreste](agreste.md) sont départementaux. Ces deux sources ne donnent aucun rendement à la parcelle.

Pour une culture et un département, le poids d’une PRA est sa surface déclarée divisée par la somme des surfaces déclarées dans les PRA de ce département. Les deux CSV conservent les hectares avant division. Les colonnes `dep` et `pra` sont des codes texte, `year` est la campagne PAC, `crop` l’identifiant du [catalogue](../web/public/data/crops.json) et `area_ha` la surface en hectares. Une ligne absente peut signaler une absence de déclaration, une culture non isolable ou une localisation incertaine. Elle ne démontre aucune inaptitude climatique.

## Couverture de la campagne 2025

[rpg.csv](../data/rpg.csv) contient **9 636 poids pour 22 cultures, 709 PRA et 95 départements métropolitains**, soit **10 921 001,67 ha**. Paris ne présente aucune surface pour les cultures sélectionnées. Ces poids restent fixes lorsque l’on évalue les autres années. Ils privilégient donc les zones encore cultivées en 2025, y compris pour des récoltes anciennes. Les changements de rotations, l’abandon d’une culture et les effets de sélection peuvent biaiser la comparaison.

La [diffusion Koumoul](https://opendata.koumoul.com/datasets/rpg) ajoute le rattachement administratif aux parcelles de l’IGN. La [révision consultée](https://opendata.koumoul.com/data-fair/api/v1/datasets/8ksiaqxrgvedvg7i2slcx1nt) du 5 novembre 2026 contient 9 776 204 parcelles, toutes cultures et outre-mer compris. Les données sont diffusées sous [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence).

1. L’API agrège `surf_parc` par commune et code de culture. Le script contrôle le nombre de parcelles de chaque agrégat et rapproche les hectares d’une seconde requête nationale par département et culture. Il compte en ares pour éviter les erreurs d’arrondi.
2. Le [centre de chaque commune](communes.md) détermine sa PRA. Cette approximation affecte toute la surface communale d’une culture à une seule PRA. Une commune nouvelle ou traversée par une limite de PRA peut donc être mal représentée.
3. Sur **10 930 151,28 ha** sélectionnés dans les départements métropolitains, 25 codes communaux sans PRA sûre ou en désaccord avec le département écartent **9 149,61 ha** (0,084 %). Deux codes concentrent à eux seuls 5 778,62 ha de pertes, 44180 et 89019. En amont, 28,47 ha sans département dans la source nationale restent hors périmètre.

## Correspondances et écarts avec Agreste

Les [codes IGN 2025](https://data.geopf.fr/annexes/ressources/documentation/REF_CULTURES_GROUPES_CULTURES_2025.csv) se lisent avec la colonne de précision définie par [l’annexe 1 de l’instruction PAC 2025](https://info.agriculture.gouv.fr/boagri/instruction-2025-447/telechargement). La précision retenue est **001** pour tous les codes, avec **002 en plus** pour la pomme de terre et la tomate.

Les rapports portent sur les départements disposant d’une observation Agreste 2025 pour la culture, avant tout filtre de qualité ou de surface. La colonne « Surface » rapporte la somme des hectares RPG retenus à celle d’Agreste sur ce périmètre. La dernière colonne compte les départements dont le rapport individuel se situe entre 0,5 et 2, bornes incluses. Ce seuil de contrôle large sert à repérer des discordances importantes. Il ne garantit aucune représentativité.

| Culture | Codes RPG | Départements avec poids / Agreste | Surface RPG / Agreste | Dans la plage |
|---|---|---:|---:|---:|
| Blé tendre et épeautre | BTH BTP EPE | 94 / 94 | 99,3 % | 92 |
| Blé dur | BDH BDP | 86 / 86 | 99,7 % | 78 |
| Orge | ORH ORP | 94 / 94 | 99,3 % | 92 |
| Avoine | AVH AVP | 91 / 92 | 96,6 % | 84 |
| Seigle | SGH SGP | 88 / 88 | 94,7 % | 87 |
| Maïs grain | MIS | 88 / 88 | 103,6 % | 84 |
| Sorgho grain | SOG | 83 / 84 | 97,8 % | 77 |
| Riz | RIZ | 3 / 3 | 103,9 % | 3 |
| Colza | CZH CZP | 89 / 90 | 99,6 % | 89 |
| Tournesol | TRN | 89 / 89 | 99,5 % | 87 |
| Soja | SOJ | 84 / 85 | 99,2 % | 84 |
| Lin oléagineux | LIH LIP | 74 / 74 | 97,8 % | 66 |
| Fève et féverole | FEV FVL FVP | 89 / 89 | 99,3 % | 88 |
| Lentille | LEC | 82 / 83 | 105,0 % | 69 |
| Pois protéagineux | PHI PPR | 85 / 86 | 98,2 % | 83 |
| Pois chiche | PCH | 70 / 71 | 93,9 % | 49 |
| Haricot sec et demi-sec | PHS | 54 / 64 | 135,7 % | 34 |
| Carotte potagère | CAR | 82 / 91 | 83,5 % | 40 |
| Épinard | EPI | 45 / 90 | 51,1 % | 16 |
| Oignon | OIG | 90 / 92 | 104,7 % | 45 |
| Pomme de terre | PTC | 93 / 93 | 97,9 % | 85 |
| Tomate en pleine terre | TOM | 83 / 93 | 81,8 % | 15 |

**Le maraîchage demande le plus de prudence.** L’oignon atteint 104,7 % au total, alors que seuls 45 départements sur 92 restent dans la plage. L’épinard et la tomate présentent des écarts encore plus fréquents. La surface développée Agreste peut compter plusieurs cycles. Le RPG ne retient ici que la culture principale déclarée et perd notamment les surfaces de maraîchage diversifié. Les tomates en pleine terre ne permettent pas d’isoler exactement le plein air. Le code CHU ne distingue pas le chou-fleur des autres choux potagers, il est exclu.

Pour le maïs, MIS 001 exclut l’ensilage, la récolte en vert et le maïs doux. Il reste **1 593 682,05 ha** après jointure, tous départements métropolitains compris. Les semences ne sont pas séparables, l’irrigation non plus. Le colza exclut la navette non isolable. Les haricots demi-secs sont compris dans PHS 001. Ces écarts de définition s’ajoutent aux différences de couverture. Agreste emploie aussi des déclarations PAC dans ses estimations. Une concordance des surfaces ne vaut donc pas validation indépendante du rendement.

## Contrôle régional de sensibilité en 2019

[rpg-anchor.csv](../data/rpg-anchor.csv) contient **897 poids pour 13 cultures, 82 PRA et 13 départements**. Les archives IGN d’[Île-de-France](https://data.geopf.fr/telechargement/resource/RPG/RPG_2-0_SHP_LAMB93_R11-2019) et du [Centre-Val de Loire](https://data.geopf.fr/telechargement/resource/RPG/RPG_2-0_SHP_LAMB93_R24-2019) fournissent un échantillon de deux régions céréalières voisines. Elles couvrent 14 départements, dont Paris sans poids retenu. Leur volume de 186 Mo permet de reproduire ce contrôle sans charger les fichiers de la France entière.

La nomenclature 2019 ne fournit pas le champ de précision 2025. Les 13 cultures retenues sont les deux blés, l’orge, l’avoine, le seigle, le maïs, le colza, le tournesol, le soja, le lin non textile, la lentille, le pois protéagineux et le pois chiche. Les codes sont ceux du tableau. Pour le maïs, [la correspondance PAC du recensement agricole](https://www.fao.org/fileadmin/templates/ess/ess_test_folder/World_Census_Agriculture/WCA_2020/WCA_2020_doc2/FRA_MAN_FRE_2020.pdf#page=230) distingue MIS (grain et semences) de MIE (ensilage), exclu.

Les archives contiennent des parcelles situées au-delà de leur région. Le traitement vérifie l’unicité des identifiants dans les deux fichiers, puis rattache un point intérieur de chaque parcelle à une seule PRA des deux régions en Lambert-93. Il conserve **1 944 779,52 ha** sur 1 978 124,28 ha sélectionnés. Les fichiers d’autres régions peuvent contenir des parcelles de la zone d’étude qui manquent ici. La surface RPG atteint 98,0 % de celle d’Agreste en blé tendre, 97,7 % en colza et 102,7 % en maïs. Le pois chiche atteint 131,1 %.

Changer les poids teste la sensibilité de l’indice à une autre répartition spatiale. L’écart mesuré dépend aussi de la méthode de localisation, de la nomenclature et de la couverture des archives. Il ne permet pas d’isoler l’effet des rotations ni d’extrapoler ce résultat à toute la France.

## Reproduire et actualiser

Depuis la racine, avec Python 3.12 et curl, utiliser les commandes suivantes. Le contrôle 2019 requiert aussi les bibliothèques de `requirements-data.txt`, GDAL (`ogr2ogr`) et 7-Zip (`7z`). Chaque archive est décompressée séparément dans un dossier temporaire.

```sh
python3 scripts/rpg.py --refresh --check --compare
python3 scripts/rpg.py --anchor --check --compare
python3 -m unittest tests.test_rpg
```

`--check` vérifie les CSV sans les réécrire. L’omettre pour régénérer les données. `--compare` recalcule les contrôles de surface avec le fichier local Agreste. Après la première collecte, remplacer `--refresh` par `--offline` pour utiliser uniquement le cache de `.cache/rpg/`. Les archives 2019 sont vérifiées par empreinte SHA-256 dans le [script](../scripts/rpg.py).

Pour une nouvelle campagne, vérifier l’édition de la source, ses champs et les précisions PAC avant de changer `YEAR`, `DATASET` et les codes. Actualiser la correspondance communale et Agreste, puis revoir les rapports de surfaces, les tests de couverture et les millésimes attendus dans [la validation](../scripts/validate.js). Conserver le témoin 2019 séparément. Un changement de millésime sur l’API entraîne un arrêt explicite pour éviter de remplacer silencieusement les poids.
