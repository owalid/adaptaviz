<script setup>
import { computed, ref } from 'vue'
import { dateLabel } from './agronomy'
import { projection, resolveSite, sign, number } from './model'
const props = defineProps({
  crop: Object,
  region: Object,
  water: Object,
  sites: Object,
  base: Array,
  future: Array,
  mode: String,
})
const emit = defineEmits(['apply'])
const maize = props.crop.id === 'mais'
const catalog = props.sites.varieties[props.crop.id]
const model = ref(props.water.model ?? 'v5')
const excess = ref(props.water.excess !== false)
const group = ref(
  maize
    ? (props.water.group ?? '')
    : (props.water.varieties?.[props.crop.id] ?? ''),
)
const sowing = ref(props.water.sowing ?? 115)
const options = computed(() => {
  const opts = { ...props.water, model: model.value, excess: excess.value }
  if (maize) {
    opts.group = group.value || undefined
    opts.sowing = sowing.value === 115 ? undefined : sowing.value
  } else if (catalog)
    opts.varieties = { ...opts.varieties, [props.crop.id]: group.value }
  return opts
})
function test(settings) {
  const site = resolveSite(props.crop, props.region.id, props.sites, settings)
  return projection(props.crop, props.base, props.future, props.mode, site)
}
const score = computed(() => test(options.value))
const days = computed(() => score.value.site.daily)
const previous = computed(() => test({ ...options.value, model: 'v4' }))
const current = computed(() => score.value.records?.filter((r) => r.flower))
</script>
<template>
  <div class="water-form">
    <p>{{ crop.name }} · {{ region.name }} ({{ region.id }})</p>
    <div class="compare-nav">
      <button :aria-pressed="model === 'v5'" @click="model = 'v5'">
        V5 · Journalier
      </button>
      <button :aria-pressed="model === 'v4'" @click="model = 'v4'">
        V4 · Mensuel
      </button>
    </div>
    <template v-if="days">
      <h3 v-if="catalog">Calendrier variétal</h3>
      <template v-if="maize">
        <label class="sim-select"
          >Précocité du maïs
          <select v-model="group">
            <option value="">Automatique · {{ days.series.group }}</option>
            <option v-for="(v, id) in catalog.groups" :key="id" :value="id">
              {{ id }} · {{ v.label }}
            </option>
          </select>
        </label>
        <label class="budget-row" for="sowing"
          >Date de semis <strong>{{ dateLabel(sowing) }}</strong></label
        >
        <input
          id="sowing"
          type="range"
          min="74"
          max="152"
          step="1"
          v-model.number="sowing"
          :aria-valuetext="dateLabel(sowing)"
        />
        <div class="stages">
          <div>
            <small>Semis</small><b>{{ dateLabel(sowing) }}</b>
          </div>
          <div>
            <small>Floraison moyenne</small
            ><b>{{
              current.length
                ? dateLabel(
                    Math.round(
                      current.reduce((n, x) => n + x.day, 0) / current.length,
                    ),
                  )
                : 'Non atteinte'
            }}</b>
          </div>
          <div>
            <small>Grain à 32 % d’eau</small
            ><b
              >{{ score.records.filter((r) => r.maturity).length }} /
              {{ score.records.length }} séquences</b
            >
          </div>
        </div>
        <p>
          Le groupe {{ days.group }} demande {{ days.variety.flower }} °C·j pour
          fleurir et {{ days.variety.maturity }} °C·j pour atteindre 32 % d’eau
          dans le grain avant le 15 octobre.
          <a :href="catalog.source" target="_blank" rel="noopener"
            >Repères ARVALIS</a
          >
        </p>
        <p v-if="current.length < score.records.length" class="warning">
          Floraison non atteinte dans
          {{ score.records.length - current.length }} séquence(s). L’indice
          thermique est alors nul.
        </p>
      </template>
      <template v-else-if="catalog">
        <label class="sim-select"
          >Variété
          <select v-model="group">
            <option value="">Calendrier de référence</option>
            <option v-for="(v, id) in catalog.groups" :key="id" :value="id">
              {{ v.label }} · {{ sign(v.offset) }} j
            </option>
          </select>
        </label>
        <p>
          {{ score.site.season.stage }} autour du
          <b>{{ dateLabel(score.site.season.day) }}</b>. L’écart mesuré par
          rapport au témoin des
          <a :href="catalog.source" target="_blank" rel="noopener">essais</a>
          ({{ catalog.reference }}) est appliqué à la date régionale indicative.
        </p>
      </template>
      <p v-else>
        Pour cette culture, le stade reste fixé au calendrier de référence faute
        de série variétale intégrée.
      </p>
      <h3>Excès d’eau</h3>
      <label class="wet-setting"
        ><input
          type="checkbox"
          v-model="excess"
          :disabled="score.site.ru == null"
        />
        Pénaliser les excédents de pluie persistants</label
      >
      <p v-if="score.site.ru != null">
        Sur la période sensible, le réservoir déborde de
        {{ number(score.excess, 1) }} mm en moyenne. Le cumul sur trois jours
        atteint 20 mm pendant {{ number(score.wetDays, 1) }} jours en moyenne.
        Ce signal ne prouve pas l’asphyxie des racines.
      </p>
      <p v-else class="warning">
        Réserve utile inconnue. La pénalité est suspendue.
      </p>
      <h3>Origine des journées</h3>
      <p>
        Station principale de {{ days.series.station }} ·
        {{ days.series.stationId }}. Les
        {{ days.series.years.length }} séquences de 2010 à 2019 sont ajustées
        aux moyennes mensuelles de chaque projection. L’ordre des jours pluvieux
        reste historique.
      </p>
    </template>
    <p v-else-if="model === 'v4'">
      La V4 utilise les moyennes mensuelles, la réserve utile et un apport
      global. Elle ne modélise ni restrictions ni excès d’eau. Les réglages
      journaliers seront conservés au retour en V5.
    </p>
    <p v-else class="warning">
      Données de station insuffisantes dans ce département. La formule mensuelle
      reste active.
    </p>
  </div>
  <div class="water-summary">
    <div class="climate-values" aria-live="polite">
      <div>
        <small>Indice {{ days ? 'V5' : 'V4' }}</small
        ><strong>{{ score.total }}/100</strong
        ><small
          >{{ sign(score.total - previous.total) }} pts face à la V4</small
        >
      </div>
      <div>
        <small>Déficit résiduel</small
        ><strong>{{ number(score.deficit, 1) }} mm</strong
        ><small>V4 · {{ number(previous.deficit, 1) }} mm</small>
      </div>
    </div>
    <button class="primary apply-water" @click="emit('apply', options)">
      Appliquer le calendrier
    </button>
  </div>
</template>
