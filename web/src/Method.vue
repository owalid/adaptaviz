<script setup>
const { sites } = defineProps({ sites: Object })
const zones = Object.values(sites.soils.zones)
const observed = (id) =>
  Object.keys(sites.cereobs.crops[id]?.departments ?? {}).length
</script>
<template>
  <h3>Ce que mesure la carte</h3>
  <p>
    Chaque couleur décrit une petite région agricole. Les précipitations et
    températures proviennent de simulations mensuelles sur une grille de 0,25°
    (environ 20 à 28 km en France). Une commune est représentée par son centre.
    Le zoom ne précise pas les conditions d’une parcelle.
  </p>
  <h3>Trois trajectoires, quatre périodes</h3>
  <p>
    Les scénarios SSP1-2.6, SSP2-4.5 et SSP5-8.5 décrivent respectivement des
    émissions faibles, intermédiaires et très élevées. Ils ne sont pas assortis
    de probabilités. Les horizons 2030, 2050, 2070 et 2090 désignent 2020–2039,
    2040–2059, 2060–2079 et 2080–2099.
  </p>
  <p>
    Pour chaque mois, on fait la moyenne des médianes de chaque maille, pondérée
    par sa surface dans la région. Le nombre de modèles varie selon le scénario
    et la variable. Les valeurs de référence de 1995 à 2014 sont aussi simulées.
  </p>
  <h3>Le bilan journalier de la V5</h3>
  <p>
    Pour les {{ Object.keys(sites.daily.departments).length }} départements, les
    relevés de
    <a
      href="https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-quotidiennes"
      target="_blank"
      rel="noopener"
      >Météo-France</a
    >
    donnent minima, maxima et pluie jour par jour. De 2010 à 2019, ces séquences
    sont ajustées à la température et à la pluie mensuelles de chaque
    projection. L’ordre des événements reste historique. L’indice est la moyenne
    des scores des séquences.
  </p>
  <p>
    Le stock d’eau évolue chaque jour. Un excédent pluvial cumulé de 20 mm en
    trois jours, une fois la réserve remplie, déclenche une pénalité
    expérimentale. Le drainage réel reste inconnu. Les séquences d’au moins
    trois jours chauds renforcent la pénalité thermique des cinq cultures à
    stade sensible.
  </p>
  <p>
    La V5 simule la floraison du maïs par somme de températures en base 6 °C,
    avec un maximum plafonné à 30 °C. Le groupe de précocité automatique utilise
    le climat de 2010–2019. Le semis du 25 avril est modifiable. Des essais
    variétaux documentent aussi les écarts de précocité des deux blés et du
    colza. Les autres cultures gardent leur calendrier V4.
  </p>
  <p>
    Le scénario d’aspersion limite l’apport brut à 6 mm par jour. La simulation
    peut rejouer les alertes
    <a
      href="https://www.data.gouv.fr/datasets/donnee-secheresse-vigieau"
      target="_blank"
      rel="noopener"
      >VigiEau</a
    >
    de 2013 à 2025 sur les eaux superficielles ou souterraines. Les parts de
    communes en alerte, alerte renforcée et crise réduisent la capacité horaire
    de 7, 11 ou 24 heures par jour. Cette hypothèse ne renseigne ni sur les
    volumes réels ni sur les obligations en vigueur.
  </p>
  <h3>Le calendrier mensuel de la V4</h3>
  <p>
    Pour les blés tendre et dur, l’orge, le maïs et le colza, la V4 évalue 70
    jours autour d’un stade sensible. Les dates régionales de
    <a
      href="https://www.franceagrimer.fr/chiffre-et-analyses-economiques/observatoires/cereobs"
      target="_blank"
      rel="noopener"
      >Céré’Obs</a
    >
    relevées dans des publications pour les campagnes antérieures à 2020
    couvrent {{ observed('ble-tendre') }} départements pour le blé tendre et
    {{ observed('mais') }} pour le maïs. Ailleurs, le modèle emploie une date
    indicative fixe. La floraison du colza est fixée au 15 avril.
  </p>
  <p>
    Le calcul pénalise le froid, le gel et la chaleur. Les seuils de 25 et 30 °C
    sont utilisés pour les céréales à paille et le colza, ceux de 30 et 35 °C
    pour le maïs. Ils servent de repères d’exposition. Les 21 autres cultures
    conservent le cycle thermique EcoCrop et le critère de pluie annuelle de la
    V3.
  </p>
  <h3>Sol et irrigation</h3>
  <p>
    Le modèle estime la réserve utile depuis la
    <a
      href="https://cartograph-e.hub.inrae.fr/exemples-d-applications/carte-de-france-du-reservoir-utilisable"
      target="_blank"
      rel="noopener"
      >carte INRAE</a
    >
    pour {{ zones.filter((z) => z.ru != null).length }} régions sur
    {{ zones.length }}.
    <template v-if="sites.soils.method === 'plate'"
      >Ces estimations sont lues sur la carte publiée à environ 1,28 km par
      pixel. Le fichier original à 90 m était indisponible.</template
    >
    <template v-else
      >Les valeurs à 90 m sont moyennées par région agricole.</template
    >
    Sans donnée, la simulation ne compte aucun stock. Une valeur locale peut
    remplacer cette estimation dans « Sol et irrigation ». Le stock commence à
    la moitié de la capacité accessible le 1er janvier, puis évolue avec la
    pluie et l’évapotranspiration calculée par la méthode de
    <a
      href="https://www.fao.org/4/x0490e/x0490e07.htm"
      target="_blank"
      rel="noopener"
      >Hargreaves</a
    >.
  </p>
  <p>
    Le mode pluvial exclut l’irrigation. « Réf. Agreste » combine les surfaces
    pluviales et irriguées d’après l’enquête de 2017 et les surfaces historiques
    du maïs. Sans volume documenté, le calcul reste pluvial. « Irrigué »
    applique un volume à toute la surface. La part efficace supposée de 80 %
    réduit le déficit jusqu’à zéro. Les moyennes nationales de 2021 sont
    proposées à titre de simulation.
  </p>
  <p>
    Les deux cases actives multiplient les indices thermique et hydrique avant
    arrondi sur 100. Décochez une case pour isoler l’autre critère sur la carte,
    dans le comparateur et les exports. La référence et les projections
    utilisent les mêmes hypothèses.
  </p>
  <h3>Comparaison aux récoltes</h3>
  <p>
    La vue Rendements compare les classements départementaux aux observations
    <a
      href="https://agreste.agriculture.gouv.fr/agreste-web/disaron/SAA-SeriesLongues/detail/"
      target="_blank"
      rel="noopener"
      >Agreste</a
    >. Elle utilise les stations en V5, ERA5 (ECMWF, Copernicus Climate Data
    Store, via CCKP) en V4 et les surfaces du
    <a
      href="https://www.data.gouv.fr/datasets/rpg"
      target="_blank"
      rel="noopener"
      >RPG 2025</a
    >
    (ASP et IGN). Le réglage sur 2010–2019 exclut quatre régions. Les résultats
    2020–2025 distinguent le test national du contrôle sur ces régions.
  </p>
  <h3>Avant une décision de culture</h3>
  <p>
    Un indice élevé ne garantit ni rendement ni faisabilité. Les seuils EcoCrop,
    historiques et génériques, ignorent les variétés locales. Vérifiez le
    calendrier, la profondeur racinaire, la disponibilité de l’eau et les essais
    locaux avec un conseiller agricole.
  </p>
  <h3>Données et crédits</h3>
  <ul>
    <li>
      <a
        href="https://doi.org/10.57966/b54h-7s87"
        target="_blank"
        rel="noopener"
        >World Bank Climate Change Knowledge Portal</a
      >, CMIP6, NEX-GDDP-CMIP6, NASA. Fichiers mensuels diffusés en 2024 et
      2026.
    </li>
    <li>
      <a
        href="https://www.fao.org/geospatial/data-and-tools/data-portals/ecocrop/en"
        target="_blank"
        rel="noopener"
        >FAO EcoCrop</a
      >, 26 espèces, via
      <a
        href="https://cgiar-climate-data-hub.github.io/catalog/ecocrop/"
        target="_blank"
        rel="noopener"
        >CGIAR / OpenCLIM</a
      >. Source data from the FAO EcoCrop database, Food and Agriculture
      Organization of the United Nations. Seuils vérifiés en janvier 2027, base
      historique constituée jusqu’en 2015 environ.
    </li>
    <li>
      Contours des 714 petites régions agricoles hérités du hackathon, millésime
      à confirmer. Centres des communes de l’<a
        href="https://geo.api.gouv.fr/decoupage-administratif/communes"
        target="_blank"
        rel="noopener"
        >API Géo</a
      >
      (COG 2026). Fond
      <a href="https://www.naturalearthdata.com/" target="_blank" rel="noopener"
        >Natural Earth</a
      >.
    </li>
  </ul>
  <p>
    Adaptaviz est issu du hackathon Hacktaferme. Les illustrations sont tirées
    de planches botaniques du domaine public, dont celles de Vilmorin-Andrieux
    et de Thomé. Les caractères
    <a href="/licences/alegreya.txt" target="_blank" rel="noopener">Alegreya</a>
    et
    <a href="/licences/source-sans-3.txt" target="_blank" rel="noopener"
      >Source Sans 3</a
    >
    sont distribués sous licence SIL Open Font License.
  </p>
</template>
