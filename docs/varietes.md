# Calendriers variétaux et contrôle de la floraison

Le [relevé des références](../data/varietes.csv) distingue six groupes de précocité en maïs grain et 19 variétés réparties entre le blé tendre, le blé dur et le colza. Les données décrivent des stades physiologiques, sans utiliser les rendements des essais variétaux. La variété réellement semée et sa répartition sur les parcelles restent inconnues.

## Maïs grain

La [grille ARVALIS d’octobre 2024, page 2](https://www.arvalis.fr/file-download/download/public/246870#page=2) fournit, depuis le semis, des plages de sommes de températures pour trois stades. Le calcul conserve les deux bornes et prend le milieu de chaque plage arrondi au degré-jour supérieur en cas de demi-unité.

| Groupe de précocité | Floraison femelle | Grain à 35 % d’eau | Grain à 32 % d’eau |
|---|---:|---:|---:|
| G0 | 820 | 1 595 | 1 665 |
| G1 | 870 | 1 665 | 1 740 |
| G2 | 898 | 1 730 | 1 795 |
| G3 | 958 | 1 785 | 1 845 |
| G4 | 998 | 1 855 | 1 915 |
| G5 et G6 ensemble | 1 035 | 1 920 | 2 000 |

Les trois colonnes sont exprimées en °C·j. La dernière classe regroupe G5 et G6 sous la clé `G5` car la publication ne les sépare pas. Les seuils de 35 % et 32 % concernent la teneur en eau du grain. La matière sèche de la plante entière suivie pour l’ensilage est une autre mesure.

Le [tableau 2 de Perspectives Agricoles et ARVALIS](https://www.perspectives-agricoles.com/sites/default/files/imported_files/424_4139728755308366996.pdf#page=3) définit l’incrément journalier en base 6–30. À partir du semis inclus, le [moteur journalier](../web/src/daily.js) additionne `max(0, (Tmin + min(30, Tmax)) / 2 − 6)`. Seul le maximum est plafonné avant la moyenne. La date de franchissement est le premier jour où le cumul atteint le seuil du groupe. Les dates sont exprimées sur une année commune de 365 jours, le 1er janvier valant 1.

- **Semis.** Le 25 avril sert de point de départ commun. La [carte ARVALIS, page 11](https://www.arvalis.fr/file-download/download/public/259486#page=11) compare les sommes thermiques du 25 avril au 30 septembre sur la période 2001–2020. La V5 reprend la plage calendaire sur ses propres observations de 2010 à 2019. Cette date ne représente pas les semis réels de chaque exploitation.
- **Groupe automatique.** Pour chaque département, le modèle retient le groupe le plus tardif dont le besoin central à 35 % d’eau est couvert par la médiane des cumuls historiques au 30 septembre. Si aucune classe n’atteint ce seuil, G0 sert de scénario de repli. La date de semis et le groupe demeurent fixes pour comparer les campagnes. Seule la date de franchissement des stades dépend ensuite de la météo de chaque simulation.
- **Fin du calcul thermique.** Adaptaviz arrête le cumul au 15 octobre et évalue la fraction du besoin couvert à 32 % d’eau. Le choix de cette borne est une convention de simulation. Une maturité atteinte plus tard est possible. L’indice ne permet pas de planifier une récolte ou un dernier tour d’eau.

Les trois hypothèses précédentes appartiennent à Adaptaviz. Une station par département représente mal les différences d’altitude ou de sol. Le calcul thermique simplifié ignore le retard de levée en sol froid ou gorgé d’eau, les effets de stress sur la floraison et les changements de conduite.

## Contrôle indépendant du stade sur six campagnes

Le [bulletin de santé du végétal de Nouvelle-Aquitaine, tableau 8 page 8](https://draaf.nouvelle-aquitaine.agriculture.gouv.fr/IMG/pdf/bsv_gc_na_aqui_43_bilan_mais_20251223.pdf#page=8) publie les dates médianes de semis et de floraison de Céré’Obs, FranceAgriMer. Les [dates de floraison observées](../data/cereobs.csv) de 2020 à 2025 sont écartées du calcul des calendriers V4 et V5.

Pour chacune de ces récoltes, on estime la date à laquelle la moitié des surfaces régionales de maïs a atteint la floraison. On classe les douze départements par date simulée et on additionne leurs hectares de [maïs grain RPG 2025](rpg.md) jusqu’au franchissement de 50 % des 429 386,74 ha. On compare cette médiane pondérée à la date observée par Céré’Obs.

| Campagne | Céré’Obs | V4, date fixe | V5, semis au 25 avril | Sensibilité, semis au 20 avril |
|---|---|---|---|---|
| 2020 | 12 juillet | 17 juillet | 17 juillet | 14 juillet |
| 2021 | 19 juillet | 17 juillet | 21 juillet | 19 juillet |
| 2022 | 8 juillet | 17 juillet | 11 juillet | 9 juillet |
| 2023 | 11 juillet | 17 juillet | 11 juillet | 9 juillet |
| 2024 | 24 juillet | 17 juillet | 21 juillet | 20 juillet |
| 2025 | 8 juillet | 17 juillet | 11 juillet | 9 juillet |
| **Erreur absolue moyenne** | | **6,33 j** | **2,67 j** | **1,67 j** |

Le décalage testé en dernière colonne vient des semis publiés par Céré’Obs pour 2010–2019. En jours d’une année commune, ces dix dates valent 105, 104, 106, 118, 109, 110, 124, 108, 122 et 111. La médiane de 109,5 donne le 20 avril après arrondi. Le groupe de précocité du test principal reste inchangé pour cette variante.

La V5 suit mieux les dates de cette région sur ces six campagnes. Cet échantillon est restreint et les observations sont hebdomadaires. Les résultats ne prouvent ni un gain de rendement, ni une validation spécifique au maïs irrigué. Ils n’établissent pas que le 20 avril soit une meilleure date de semis ailleurs en France. Le contrôle de classement des rendements est [présenté séparément](validation.md).

### Reproduire le contrôle de floraison

Exécuter depuis la racine avec Node.js et les fichiers du dépôt. Les quatre dernières colonnes sont les jours de l’année du tableau ci-dessus.

```sh
node --input-type=module <<'JS'
import { readFileSync as read } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { maizeDates, defaultGroup, standardYear, dailyWeather } from './web/src/daily.js'
const daily=JSON.parse(gunzipSync(read('data/daily.json.gz')))
const maize=JSON.parse(read('web/public/data/varietes.json')).mais
const observed=JSON.parse(read('web/public/data/cereobs.json')).crops.mais.departments
const table=file=>read('data/'+file+'.csv','utf8').trim().split(/\r?\n/).slice(1).map(l=>l.split(','))
const area={}
for(const [dep,,year,crop,ha] of table('rpg'))
  if(year==='2025' && crop==='mais' && observed[dep]?.label==='Nouvelle-Aquitaine')
    area[dep]=(area[dep]??0)+Number(ha)
const depts=Object.keys(area)
const total=Object.values(area).reduce((a,b)=>a+b,0)
const weather=(dep,year)=>dailyWeather(standardYear(daily.series[year][dep]),daily.stations[dep].lat)
const groups={}
for(const dep of depts)groups[dep]=defaultGroup(Array.from({length:10},(_,i)=>weather(dep,2010+i)),maize)
function predicted(year,sowing) {
 const days=depts.map(dep=>[maizeDates(weather(dep,year),maize.groups[groups[dep]],sowing).flower,area[dep]])
 if(days.some(([d])=>!d))throw Error('Floraison manquante')
 let sum=0
 for(const [d,ha] of days.sort((a,b)=>a[0]-b[0])) {
    sum+=ha
    if(sum>=total/2)return d
 }
}
const date=s=>1+(Date.parse('2001-'+s)-Date.parse('2001-01-01'))/86400000
console.log(total,groups)
for(const [,,crop,region,y,,,day] of table('cereobs')){
 if(crop==='mais' && region==='naq' && +y>=2020)console.log(y,date(day),observed['33'].day,predicted(y,maize.sowingDay),predicted(y,110))
}
JS
```

## Décalage de l’épiaison des blés et de la floraison du colza

Pour ces cultures, l’utilisateur peut déplacer la fenêtre de stress autour du stade [Céré’Obs](cereobs.md) ou de la date fixe lorsqu’il manque. Le décalage en jours est celui de la variété choisie dans une comparaison publiée. Une valeur négative avance le stade. Une valeur positive le retarde. La date de référence du modèle représente alors le témoin de l’essai par convention. Les contrôles de rendement généraux conservent le calendrier sans décalage personnalisé.

| Culture | Source et point de comparaison | Portée |
|---|---|---|
| Blé tendre d’hiver | [ARVALIS, récolte 2018, page 5](https://www.arvalis.fr/sites/default/files/imported_files/premiers_resultats_bth_alsace%206419864591931236855.pdf#page=5) | Neuf variétés lues dans les classes journalières d’un graphique provisoire. Écarts de −4 à +4 jours par rapport à la moyenne de sept essais dans les départements 89, 21, 36, 01, 03, 77 et 41 |
| Blé dur | [ARVALIS, Choisir 1, page 8](https://www.arvalis.fr/file-download/download/public/202868#page=8) | Miradoux sert de témoin. Relief est un jour plus tardif et RGT Fabionur de trois à quatre jours plus précoce. Le milieu de cette dernière plage est arrondi à −4 jours |
| Colza d’hiver | [Terres Inovia, campagne de semis 2021, page 4](https://www.myvar.fr/uploads/media/document/0001/01/0c1efeb103e5616d52064262b3b8e1a0ed8388a4.pdf#page=4) | Six variétés et le témoin DK Exception dans le volet Bourgogne-Franche-Comté. Seule la colonne des écarts de floraison est utilisée. Les écarts de maturité ont un autre témoin |

Ces références illustrent une sensibilité. La photopériode, la vernalisation, la date de semis réelle et les conditions locales peuvent modifier les écarts entre variétés. Une variété historique citée pour un essai peut ne plus être commercialisée.

## Actualisation

Le [script de reconstruction](../scripts/varietes.py) vérifie la cohérence des unités, des colonnes et des stades thermiques avant d’écrire [le fichier du site](../web/public/data/varietes.json). Les références de l’essai de floraison sont contrôlées par le [script Céré’Obs](../scripts/cereobs.py).

```sh
python3 scripts/varietes.py --check
python3 scripts/varietes.py --verify-sources --check
python3 scripts/varietes.py --offline --check
python3 -m unittest discover -s tests -p test_varietes.py
```

Le contrôle en ligne vérifie les empreintes des six références et conserve les PDF validés dans le cache. Le mode hors ligne requiert ce cache. Le contrôle simple n’utilise que le CSV et la bibliothèque standard de Python.

Pour changer de millésime, vérifier manuellement les tableaux, les stades, les témoins et les unités. Modifier le relevé, les empreintes et les effectifs du script, puis régénérer le JSON sans `--check`. Relancer les contrôles du calendrier, des rendements et des indices. Les publications de 2024 et 2025 décrivent les conventions de calcul utilisées rétrospectivement. Elles ne suffisent pas à reconstituer les choix variétaux effectivement faits avant leur parution.
