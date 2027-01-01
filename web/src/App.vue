<script setup>
import { computed, ref, shallowRef, onMounted, nextTick, watch } from 'vue'
import {
  Map as MapIcon,
  ChartColumn,
  ChartScatter,
  BookOpen,
  Bookmark,
  Download,
  ChevronDown,
  ChevronRight,
  MapPin,
  CalendarDays,
  CloudSun,
  Info,
  Check,
  X,
  Search,
  Thermometer,
  Droplets,
  TrendingUp,
  TrendingDown,
  Minus,
  ArrowRight,
  ChartSpline,
  RotateCcw,
  FileSpreadsheet,
  LoaderCircle,
} from '@lucide/vue'
import { prepareMap } from './geography'
import {
  scenarios,
  horizons,
  layers,
  normalize,
  periodLabel,
  reference,
  projection,
  resolveSite,
  describe,
  sign,
  distribution,
  enrich,
  stressModes,
  evidenceLabel,
} from './model'
import { csv, download } from './export'
import Atlas from './Atlas.vue'
import Compare from './Compare.vue'
import Botanical from './Botanical.vue'
import Details from './Details.vue'
import Validation from './Validation.vue'
import Water from './Water.vue'
import Calendar from './Calendar.vue'
import { defaultWater, waterModes } from './agronomy'
import Method from './Method.vue'

const params = new URLSearchParams(location.search)
const map = shallowRef(),
  crops = shallowRef([]),
  climate = shallowRef(),
  failure = ref(false)
const atlas = ref(),
  dialog = ref(),
  search = ref(),
  query = ref(''),
  modal = ref(''),
  notice = ref('')
const crop = shallowRef(),
  region = shallowRef(),
  place = shallowRef()
const scenario = shallowRef(
  scenarios.find((s) => s.id === params.get('scenario')) || scenarios[1],
)
const horizon = ref(
  Object.hasOwn(horizons, params.get('horizon'))
    ? params.get('horizon')
    : '2050',
)
const layer = ref(
  Object.hasOwn(layers, params.get('indicateur'))
    ? params.get('indicateur')
    : 'total',
)
const validation = shallowRef(),
  sites = shallowRef()
const depth = (key, min, fallback) => {
  const value = params.get(key)
  return /^\d{1,3}$/.test(value) && +value >= min && +value <= 600
    ? +value
    : fallback
}
const water = shallowRef({
  regime: Object.hasOwn(waterModes, params.get('eau'))
    ? params.get('eau')
    : defaultWater.regime,
  budget: depth('mm', 0, defaultWater.budget),
  model: params.get('modele') === 'v4' ? 'v4' : 'v5',
  source: ['SUP', 'SOU'].includes(params.get('ressource'))
    ? params.get('ressource')
    : 'none',
  ruleYear: /^(201[3-9]|202[0-5])$/.test(params.get('arretes'))
    ? Number(params.get('arretes'))
    : 2022,
  excess: params.get('exces') !== 'non',
  group: /^G[0-5]$/.test(params.get('groupe'))
    ? params.get('groupe')
    : undefined,
  sowing:
    depth('semis', 74, null) <= 152 ? depth('semis', 74, undefined) : undefined,
  ...(depth('ru', 1, null)
    ? { soilId: params.get('zone'), ru: depth('ru', 1, null) }
    : {}),
})
function applyWater(options) {
  water.value = options
  layer.value = 'total'
  close()
}
const mode = ref(
  Object.hasOwn(stressModes, params.get('stress'))
    ? params.get('stress')
    : 'both',
)
function toggleStress(id) {
  mode.value =
    mode.value === 'both' || mode.value === id
      ? id === 'heat'
        ? 'water'
        : 'heat'
      : 'both'
  layer.value = 'total'
}
const compare = ref(params.get('vue') === 'comparateur')
const period = computed(() => horizons[horizon.value])
const titles = {
  crop: 'Choisir une culture',
  scenario: 'Scénario climatique',
  method: 'Données et méthode',
  water: 'Sol et irrigation',
  calendar: 'Calendrier et météo',
  validation: 'Indices et rendements agricoles',
  details: 'Détail climatique',
  saved: 'Mes favoris',
  export: 'Exporter en CSV',
}
const saved = ref([])
const storageKey = 'adaptaviz-zones-v2'
const favourites = computed(() =>
  saved.value
    .map((id) => map.value.regions.find((r) => r.id === id))
    .filter(Boolean),
)
const marked = computed(() => saved.value.includes(region.value.id))
async function load() {
  failure.value = false
  try {
    const [
      topo,
      base,
      items,
      weather,
      stress,
      report,
      extremes,
      soils,
      cereobs,
      irrigation,
      daily,
      varieties,
      backtest,
    ] = await Promise.all(
      [
        'regions',
        'basemap',
        'crops',
        'climate',
        'stress',
        'validation',
        'extremes',
        'soils',
        'cereobs',
        'irrigation',
        'days',
        'varietes',
        'backtest',
      ].map(async (name) => {
        const response = await fetch('/data/' + name + '.json')
        if (!response.ok) throw Error(name)
        return response.json()
      }),
    )
    if (!weather.series?.[reference] || weather.format !== 1 || !items.length)
      throw Error('Données incompatibles')
    const index = prepareMap(topo, base)
    if (!index.regions.length) throw Error('Contours absents')
    enrich(weather, stress, items, report, extremes)
    if (daily.version !== backtest.version || backtest.v4 !== report.version)
      throw Error('Versions V4 et V5 incompatibles')
    const choices = {}
    for (const id of ['ble-tendre', 'ble-dur', 'colza']) {
      const value = params.get('var-' + id)
      if (Object.hasOwn(varieties[id].groups, value)) choices[id] = value
    }
    water.value = { ...water.value, varieties: choices }
    sites.value = {
      daily,
      varieties,
      soils,
      cereobs,
      irrigation,
      maizeShares: report.maizeShares,
    }
    validation.value = { ...report, backtest }
    climate.value = weather
    crops.value = items
    crop.value = items.find((c) => c.id === params.get('culture')) || items[0]
    region.value =
      index.regions.find((r) => r.id === (params.get('zone') || '28342')) ||
      index.regions.find((r) => r.id === '28342')
    try {
      const data = JSON.parse(localStorage.getItem(storageKey))
      if (Array.isArray(data))
        saved.value = data.filter((id) =>
          index.regions.some((r) => r.id === id),
        )
    } catch {
      /* Storage may be disabled. */
    }
    if (
      layer.value === 'lossDays' &&
      (water.value.model === 'v4' ||
        water.value.regime === 'dry' ||
        water.value.source === 'none')
    )
      layer.value = 'total'
    if (layer.value === 'excess' && water.value.model === 'v4')
      layer.value = 'total'
    map.value = index
    if (params.get('vue') === 'rendements') await show('validation')
  } catch (e) {
    console.error(e)
    failure.value = true
  }
}
onMounted(load)
watch(
  [crop, region, horizon, scenario, layer, compare, mode, water, modal],
  () => {
    if (!map.value) return
    const p = new URLSearchParams({
      culture: crop.value.id,
      zone: region.value.id,
      horizon: horizon.value,
      scenario: scenario.value.id,
      indicateur: layer.value,
      stress: mode.value,
      eau: water.value.regime,
    })
    if (water.value.regime === 'custom') p.set('mm', water.value.budget)
    if (water.value.soilId === region.value.id) p.set('ru', water.value.ru)
    const o = water.value
    if (o.model === 'v4') p.set('modele', 'v4')
    if (o.group) p.set('groupe', o.group)
    if (o.sowing) p.set('semis', o.sowing)
    if (o.source && o.source !== 'none') p.set('ressource', o.source)
    if (o.ruleYear && o.ruleYear !== 2022) p.set('arretes', o.ruleYear)
    if (o.excess === false) p.set('exces', 'non')
    for (const [id, value] of Object.entries(o.varieties ?? {}))
      if (value) p.set('var-' + id, value)
    if (compare.value) p.set('vue', 'comparateur')
    if (modal.value === 'validation') p.set('vue', 'rendements')
    history.replaceState(null, '', '?' + p)
  },
)
const baseline = computed(() => climate.value.series[reference])
const forecast = computed(
  () => climate.value.series[scenario.value.id + '-' + period.value] || {},
)
function assess(zone, item) {
  return projection(
    item,
    baseline.value[zone.id],
    forecast.value[zone.id],
    mode.value,
    resolveSite(item, zone.id, sites.value, water.value),
  )
}
const scores = computed(() =>
  Object.fromEntries(
    map.value.regions.map((r) => [r.id, assess(r, crop.value)]),
  ),
)
const tests = computed(() =>
  water.value.model === 'v4'
    ? validation.value.crops
    : Object.fromEntries(
        Object.entries(validation.value.backtest.results).map(([id, r]) => [
          id,
          r.all,
        ]),
      ),
)
const evidence = computed(() =>
  crop.value.id === 'mais' &&
  water.value.regime === 'custom' &&
  mode.value === 'both' &&
  Math.abs(validation.value.backtest.results.mais.oui.national.both.rho) < 0.3
    ? 'Maïs irrigué · classement fragile'
    : evidenceLabel(
        tests.value[crop.value.id].national,
        mode.value,
        score.value?.site,
      ),
)
const quality = computed(() => distribution(Object.values(scores.value)))
const score = computed(() => scores.value[region.value.id])
const cropRows = computed(() =>
  crops.value.map((c) => ({
    region: region.value,
    crop: c,
    score: assess(region.value, c),
  })),
)
const zoneRows = computed(() =>
  map.value.regions.map((r) => ({
    region: r,
    crop: crop.value,
    score: scores.value[r.id],
  })),
)
const matches = computed(() =>
  crops.value.filter((c) =>
    normalize(c.name + ' ' + c.family + ' ' + c.latin).includes(
      normalize(query.value),
    ),
  ),
)
const locationCaption = computed(() => {
  if (!place.value) return 'Petite région agricole · ' + region.value.id
  if (place.value.code === 'GPS')
    return 'Point GPS · Région agricole ' + region.value.id
  return 'Centre de ' + place.value.name + ' · PRA ' + region.value.id
})
function toggleBookmark() {
  const id = region.value.id
  saved.value = marked.value
    ? saved.value.filter((v) => v !== id)
    : [...saved.value, id]
  try {
    localStorage.setItem(storageKey, JSON.stringify(saved.value))
  } catch {
    notice.value = 'Favoris conservés uniquement pour cette session.'
  }
}
async function show(name) {
  modal.value = name
  query.value = ''
  await nextTick()
  if (!dialog.value.open) dialog.value.showModal()
  dialog.value.scrollTop = 0
  if (name === 'crop') search.value.focus()
}
function close() {
  dialog.value.close()
  modal.value = ''
}
function pick(item) {
  crop.value = item
  close()
}
function setPlace(p) {
  if (water.value.soilId && water.value.soilId !== p.id)
    water.value = { ...water.value, ru: undefined, soilId: undefined }
  region.value = map.value.regions.find((r) => r.id === p.id)
  place.value = p.zone ? null : p
}
async function toMap(row) {
  if (modal.value) close()
  if (row.crop) crop.value = row.crop
  setPlace({ ...row.region, zone: true })
  compare.value = false
  await nextTick()
  atlas.value?.reset()
  window.scrollTo(0, 0)
}
function changePage(state) {
  compare.value = state
  nextTick(() => {
    window.scrollTo(0, 0)
    document.querySelector('.compare')?.scrollTo(0, 0)
  })
}
function reset() {
  scenario.value = scenarios[1]
  horizon.value = '2050'
  mode.value = 'both'
  water.value = defaultWater
  layer.value = 'total'
  toMap({
    crop: crops.value[0],
    region: map.value.regions.find((r) => r.id === '28342'),
  })
}
function chooseProjection(selection, year) {
  scenario.value = selection
  horizon.value = year
  layer.value = 'total'
  close()
}
function exportRows(kind) {
  const zones = kind === 'zones'
  const name = zones ? crop.value.id : region.value.id
  download(
    [
      'adaptaviz',
      name,
      scenario.value.id,
      period.value,
      mode.value,
      water.value.regime,
    ].join('-') + '.csv',
    csv(
      zones ? zoneRows.value : cropRows.value,
      scenario.value,
      period.value,
      climate.value.source,
      water.value.model === 'v4'
        ? validation.value.version
        : validation.value.backtest.version,
    ),
  )
  close()
}
</script>
<template>
  <div v-if="!map" class="loading" role="status">
    <img src="/adaptaviz.svg" width="193" height="42" alt="Adaptaviz" />
    <template v-if="failure"
      >Impossible de charger l’atlas.<button class="primary" @click="load">
        Réessayer
      </button></template
    >
    <template v-else
      ><LoaderCircle class="spin" /> Chargement de l’atlas…</template
    >
  </div>
  <template v-else>
    <a class="skip" :href="compare ? '#ranking' : '#results'"
      >Aller aux résultats</a
    >
    <header class="topbar">
      <a href="/" class="brand"
        ><img src="/adaptaviz.svg" alt="Adaptaviz" width="193" height="42"
      /></a>
      <nav aria-label="Vues">
        <button
          :aria-current="!compare ? 'page' : undefined"
          @click="changePage(false)"
        >
          <MapIcon />Carte<span class="wide"> interactive</span>
        </button>
        <button
          :aria-current="compare ? 'page' : undefined"
          @click="changePage(true)"
        >
          <ChartColumn />Comparateur
        </button>
        <button @click="show('validation')"><ChartScatter />Rendements</button>
        <button @click="show('method')">
          <BookOpen /><span class="wide">Données et méthode</span
          ><span class="narrow">Méthode</span>
        </button>
      </nav>
      <div class="top-actions">
        <button aria-label="Mes favoris" @click="show('saved')">
          <Bookmark /><span>Mes favoris</span
          ><small v-if="saved.length">{{ saved.length }}</small>
        </button>
        <button class="primary" aria-label="Exporter" @click="show('export')">
          <Download /><span>Exporter</span>
        </button>
      </div>
    </header>
    <main :class="{ 'compare-mode': compare }">
      <aside>
        <a v-if="!compare" href="#results" class="quick-result"
          ><MapPin :size="17" /><b>{{ region.name }}</b
          ><span>{{ score ? score.total + '/100' : 'Indisponible' }}</span
          ><ChevronDown :size="16"
        /></a>
        <section class="settings" aria-label="Paramètres de la projection">
          <div class="settings-heading">
            <h1>Projection climatique</h1>
            <button
              aria-label="Réinitialiser la simulation"
              title="Réinitialiser"
              @click="reset"
            >
              <RotateCcw :size="17" />
            </button>
          </div>
          <button
            class="crop-button"
            aria-haspopup="dialog"
            @click="show('crop')"
          >
            <span>Culture étudiée</span>
            <strong>{{ crop.name }} <ChevronDown :size="18" /></strong>
            <em>{{ crop.latin }}</em>
            <Botanical :crop="crop" class="botanical" />
          </button>
          <div class="label">
            <CalendarDays />Horizon <small>{{ periodLabel(period) }}</small>
          </div>
          <div role="group" class="horizons" aria-label="Horizon climatique">
            <button
              v-for="(_, year) in horizons"
              :key="year"
              :aria-pressed="horizon === year"
              @click="horizon = year"
            >
              {{ year }}
            </button>
          </div>
          <div class="label"><CloudSun />Scénario d’émissions</div>
          <button
            class="scenario-button"
            aria-haspopup="dialog"
            @click="show('scenario')"
          >
            <b>{{ scenario.label }}</b><span>{{
              scenario.name.replace('Émissions ', '')
            }}</span
            ><ChevronDown />
          </button>
          <div
            class="stress"
            role="group"
            aria-label="Stress pris en compte dans le calcul"
          >
            <button
              v-for="id in ['heat', 'water']"
              :key="id"
              :aria-pressed="mode === 'both' || mode === id"
              @click="toggleStress(id)"
            >
              <span
                ><Check v-if="mode === 'both' || mode === id" :size="13"
              /></span>
              Stress {{ id === 'heat' ? 'thermique' : 'hydrique' }}
            </button>
          </div>
          <button
            v-if="score"
            class="water-trigger"
            aria-haspopup="dialog"
            aria-label="Sol et irrigation"
            @click="show('water')"
          >
            <Droplets :size="17" />Sol et irrigation
            <span
              >{{ waterModes[water.regime]
              }}{{
                water.regime === 'custom' ? ' · ' + water.budget + ' mm' : ''
              }}{{
                score.site.daily?.limits
                  ? water.source === 'SUP'
                    ? ' · surface'
                    : ' · nappe'
                  : ''
              }}</span
            >
            <ChevronRight :size="16" />
          </button>
          <button
            v-if="score"
            class="water-trigger calendar-trigger"
            aria-haspopup="dialog"
            aria-label="Calendrier et météo"
            @click="show('calendar')"
          >
            <CalendarDays :size="17" />Calendrier et météo
            <span>{{
              score.site.daily
                ? (score.site.daily.group
                    ? score.site.daily.group + ' · '
                    : '') + 'V5 · Journalier'
                : 'V4 · Mensuel'
            }}</span><ChevronRight :size="16" />
          </button>
          <p
            v-if="
              score &&
              (score.site.ru == null ||
                score.site.requested !== score.site.regime)
            "
            class="warning"
            role="status"
          >
            <template v-if="score.site.ru == null"
              >Réserve inconnue. Calcul sans stock du sol.
            </template>
            <template v-if="score.site.requested !== score.site.regime"
              >Pratiques incomplètes. Calcul pluvial pour cette
              culture.</template
            >
          </p>
        </section>
        <section id="results" class="results" tabindex="-1">
          <div class="location">
            <div class="pin-icon"><MapPin :size="22" /></div>
            <div>
              <h2>{{ region.name }}</h2>
              <p>{{ locationCaption }}</p>
            </div>
            <button
              class="save"
              :aria-pressed="marked"
              :title="marked ? 'Retirer des favoris' : 'Ajouter aux favoris'"
              :aria-label="
                marked ? 'Retirer des favoris' : 'Ajouter aux favoris'
              "
              @click="toggleBookmark"
            >
              <Bookmark :fill="marked ? 'currentColor' : 'none'" />
            </button>
          </div>
          <p v-if="notice" role="status">{{ notice }}</p>
          <template v-if="score">
            <div class="score-title">
              {{ mode === 'both' ? layers.total : stressModes[mode] }}
              <button
                aria-label="Comprendre cet indice"
                @click="show('method')"
              >
                <Info :size="16" />
              </button>
            </div>
            <div class="score-line" aria-live="polite" aria-atomic="true">
              <strong>{{ score.total }}</strong><span>/100</span>
              <span class="rating" :class="{ warn: score.total < 60 }">{{
                describe(score.total)
              }}</span>
            </div>
            <div v-if="score.before" class="change">
              <b :class="score.change < 0 ? 'negative' : 'positive'"
                ><component
                  :is="
                    score.change > 0
                      ? TrendingUp
                      : score.change < 0
                        ? TrendingDown
                        : Minus
                  "
                  :size="17"
                />
                {{ sign(score.change) }}
                {{ Math.abs(score.change) === 1 ? 'pt' : 'pts' }}</b
              >
              par rapport à 1995–2014
            </div>
            <div class="breakdown">
              <div
                v-for="id in ['heat', 'water']"
                :key="id"
                :class="{ omitted: mode !== 'both' && mode !== id }"
              >
                <component
                  :is="id === 'heat' ? Thermometer : Droplets"
                  :size="17"
                /><span>{{ layers[id] }}</span>
                <div class="bar">
                  <i :style="{ width: score[id] + '%' }"></i>
                </div>
                <b>{{ score[id] }}</b>
              </div>
            </div>
            <p v-if="quality.saturated" class="warning" role="status">
              Indice peu discriminant. {{ quality.affected }} zones sur
              {{ quality.count }} ont un indice de {{ quality.extreme }}/100
              pour cette culture. Vérifiez les seuils locaux.
            </p>
            <button
              v-if="score.before"
              class="details-link"
              @click="show('details')"
            >
              <ChartSpline :size="18" />Voir le détail climatique
              <ChevronRight :size="16" />
            </button>
          </template>
          <p v-else role="status">
            Aucune projection disponible pour cette sélection.
          </p>
          <button class="compare-button" @click="changePage(!compare)">
            <component :is="compare ? MapIcon : ChartColumn" />{{
              compare ? 'Retour à la carte' : 'Comparer les cultures'
            }}<ArrowRight :size="18" />
          </button>
          <p class="caution">
            Indice régional ·
            <button @click="show('validation')">{{ evidence }}</button>
          </p>
        </section>
      </aside>
      <Compare
        v-if="compare"
        :crop="crop"
        :region="region"
        :scenario="scenario"
        :period="period"
        :mode="mode"
        :zone-rows="zoneRows"
        :tests="tests"
        :crop-rows="cropRows"
        @show="toMap"
        @back="changePage(false)"
      />
      <Atlas
        v-else
        ref="atlas"
        :map="map"
        :region="region"
        :point="place?.point"
        :scores="scores"
        :mode="mode"
        :layer="layer"
        @place="setPlace"
        @layer="layer = $event"
      />
    </main>
    <dialog
      ref="dialog"
      :class="modal"
      aria-labelledby="modal-title"
      @cancel="modal = ''"
      @click="
        (e) => {
          if (e.target === dialog) close()
        }
      "
    >
      <div class="dialog-body">
        <div class="dialog-head">
          <h2 id="modal-title">{{ titles[modal] }}</h2>
          <button aria-label="Fermer" @click="close"><X /></button>
        </div>
        <template v-if="modal === 'crop'">
          <label class="filter"
            ><Search /><input
              ref="search"
              v-model="query"
              type="search"
              placeholder="Nom, famille ou espèce…"
              aria-label="Chercher une culture"
              @keydown.enter.prevent="matches.length && pick(matches[0])"
          /></label>
          <div class="options crop-options">
            <button
              v-for="c in matches"
              :key="c.id"
              :aria-pressed="crop.id === c.id"
              @click="pick(c)"
            >
              <span>{{ c.name }}</span><small>{{ c.family }}</small
              ><Check v-if="crop.id === c.id" />
            </button>
            <p v-if="!matches.length">Aucune culture trouvée.</p>
          </div>
        </template>
        <template v-if="modal === 'scenario'">
          <p>
            Choisissez une trajectoire d’émissions jusqu’à la fin du siècle.
            Chaque trajectoire représente un futur possible.
          </p>
          <div class="options">
            <button
              v-for="s in scenarios"
              :key="s.id"
              :aria-pressed="scenario.id === s.id"
              @click="
                () => {
                  scenario = s
                  close()
                }
              "
            >
              <span>{{ s.label }}</span><small>{{ s.name }}</small
              ><Check v-if="scenario.id === s.id" />
            </button>
          </div>
        </template>
        <component
          :is="modal === 'water' ? Water : Calendar"
          v-if="modal === 'water' || modal === 'calendar'"
          :crop="crop"
          :region="region"
          :mode="mode"
          :sites="sites"
          :water="water"
          :base="baseline[region.id]"
          :future="forecast[region.id]"
          @apply="applyWater"
        />
        <Method v-if="modal === 'method'" :sites="sites" />
        <Validation
          v-if="modal === 'validation'"
          :crop="crop"
          :crops="crops"
          :report="validation"
          :regime="water.regime"
          :mode="mode"
          :department="region.id.slice(0, 2)"
        />
        <Details
          v-if="modal === 'details'"
          :crop="crop"
          :region="region"
          :scenario="scenario"
          :period="period"
          :score="score"
          :base="baseline[region.id]"
          :future="forecast[region.id]"
          :climate="climate.series"
          @choose="chooseProjection"
        />
        <template v-if="modal === 'saved'">
          <p v-if="!favourites.length">
            Utilisez le signet à côté du nom d’une région pour la retrouver ici.
            Vos favoris restent sur cet appareil.
          </p>
          <div v-else class="options">
            <button
              v-for="r in favourites"
              :key="r.id"
              @click="toMap({ region: r })"
            >
              <MapPin /><span>{{ r.name }} ({{ r.id }})</span><ChevronRight />
            </button>
          </div>
        </template>
        <template v-if="modal === 'export'">
          <p>
            {{ scenario.label }} pour {{ periodLabel(period) }}.
            {{ stressModes[mode] }}. {{ waterModes[water.regime] }}. Les
            fichiers contiennent l’indice, ses composantes, la référence et les
            données climatiques annuelles.
          </p>
          <div class="options">
            <button @click="exportRows('cultures')">
              <FileSpreadsheet />{{ region.name }} · {{ crops.length }} cultures
              <Download />
            </button>
            <button @click="exportRows('zones')">
              <FileSpreadsheet />{{ crop.name }} ·
              {{ map.regions.length }} zones <Download />
            </button>
          </div>
        </template>
      </div>
    </dialog>
  </template>
</template>
