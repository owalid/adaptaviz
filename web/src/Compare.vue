<script setup>
import { ref, computed } from 'vue'
import { waterModes } from './agronomy'
import { ArrowUpDown, ChevronRight, Search, ArrowLeft } from '@lucide/vue'
import {
  color,
  sign,
  normalize,
  periodLabel,
  phMatch,
  parsePh,
  stressModes,
  evidenceLabel,
} from './model'
const props = defineProps({
  mode: String,
  tests: Object,
  region: Object,
  crop: Object,
  scenario: Object,
  period: String,
  zoneRows: Array,
  cropRows: Array,
})
const selectedSite = computed(
  () =>
    props.cropRows.find((row) => row.crop.id === props.crop.id)?.score?.site,
)
const emit = defineEmits(['show', 'back'])
const tableMode = ref('cropRows'),
  order = ref('total'),
  desc = ref(true),
  query = ref(''),
  page = ref(0)
const soil = ref('')
const ph = computed(() => parsePh(soil.value))
const regionMode = computed(() => tableMode.value === 'zoneRows')
const title = (row) =>
  regionMode.value
    ? row.region.name + ' (' + row.region.id + ')'
    : row.crop.name
const ties = computed(
  () => props.cropRows.filter((row) => row.score?.total === 100).length,
)
const sorted = computed(() => {
  const key = normalize(query.value)
  return props[tableMode.value]
    .filter((row) => normalize(title(row)).includes(key))
    .sort((a, b) => {
      const left = a.score?.[order.value],
        right = b.score?.[order.value]
      if (!Number.isFinite(left) || !Number.isFinite(right))
        return Number.isFinite(right) - Number.isFinite(left)
      const d = left - right
      return (desc.value ? -d : d) || title(a).localeCompare(title(b), 'fr')
    })
})
const shortNames = {
  total: 'Indice',
  change: 'Écart',
  heat: 'T°',
  water: 'Eau',
}
const columns = {
  total: 'Indice',
  change: 'Évolution',
  heat: 'Thermique',
  water: 'Hydrique',
}
function switchMode(name) {
  tableMode.value = name
  query.value = ''
  page.value = 0
}
function sort(name) {
  desc.value = order.value === name ? !desc.value : true
  order.value = name
  page.value = 0
}
</script>
<template>
  <section id="ranking" class="compare" tabindex="-1">
    <button class="back" @click="emit('back')">
      <ArrowLeft /> Retour à la carte
    </button>
    <h1>Comparateur</h1>
    <p>
      <b>{{ stressModes[mode] }}.</b> {{ scenario.label }} pour
      {{ periodLabel(period) }}, évolution par rapport à 1995–2014.
      <span v-if="selectedSite">
        {{ selectedSite.daily ? 'V5 · Journalier' : 'V4 · Mensuel' }} ·
        {{ waterModes[selectedSite.requested]
        }}{{
          selectedSite.regime === 'custom'
            ? ' · ' + selectedSite.budget + ' mm'
            : ''
        }}.</span
      >
    </p>
    <p v-if="regionMode">
      {{ evidenceLabel(tests[crop.id].national, mode, selectedSite) }} ·
      {{ crop.name }}
    </p>
    <div class="compare-nav">
      <button :aria-pressed="!regionMode" @click="switchMode('cropRows')">
        Cultures · {{ region.name }}
      </button>
      <button :aria-pressed="regionMode" @click="switchMode('zoneRows')">
        Zones pour {{ crop.name.toLowerCase() }}
      </button>
    </div>
    <div class="compare-filters">
      <label class="filter"
        ><Search /><input
          v-model="query"
          type="search"
          :placeholder="
            regionMode ? 'Filtrer par zone ou code PRA' : 'Filtrer par culture'
          "
          aria-label="Filtrer le tableau"
          @input="page = 0"
      /></label>
      <label v-if="!regionMode" class="soil"
        >pH de la parcelle
        <input
          v-model="soil"
          aria-label="pH de la parcelle"
          inputmode="decimal"
          :aria-invalid="Number.isNaN(ph)"
          placeholder="Facultatif"
          maxlength="6"
      /></label>
    </div>
    <p v-if="!regionMode && Number.isNaN(ph)" class="negative" role="alert">
      Entrez un pH entre 0 et 14, par exemple 6,5.
    </p>
    <p v-else-if="!regionMode && ph !== null">
      Les mentions sous les cultures situent votre mesure dans les plages de pH
      EcoCrop. Elles ne modifient pas l’indice climatique.
    </p>
    <p v-if="!regionMode && ties > 1" class="warning">
      {{ ties }} cultures obtiennent 100/100. L’indice ne permet pas de les
      départager ni d’estimer leurs rendements.
    </p>
    <p v-if="!sorted.length" role="status">
      Aucun résultat pour cette recherche.
    </p>
    <div v-else class="table-wrap">
      <table>
        <caption class="sr-only">
          Indices de compatibilité sur 100 et évolutions en points
        </caption>
        <thead>
          <tr>
            <th>{{ regionMode ? 'Zone' : 'Culture' }}</th>
            <th
              v-for="(label, id) in columns"
              :key="id"
              :aria-sort="
                order === id ? (desc ? 'descending' : 'ascending') : 'none'
              "
            >
              <button :aria-label="label" @click="sort(id)">
                <span class="wide">{{ label }}</span><span class="narrow">{{
                  shortNames[id]
                }}</span>
                <ArrowUpDown :size="14" />
              </button>
            </th>
            <th><span class="sr-only">Voir</span></th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="row in sorted.slice(page * 40, page * 40 + 40)"
            :key="row.region.id + row.crop.id"
            @click="emit('show', row)"
          >
            <th scope="row">
              <button :aria-label="'Voir sur la carte ' + title(row)">
                <template v-if="regionMode"
                  >{{ row.region.name }}
                  <small>({{ row.region.id }})</small></template
                >
                <template v-else>{{ row.crop.name }}</template>
              </button>
              <small v-if="!regionMode" class="ph-match">{{
                evidenceLabel(
                  tests[row.crop.id].national,
                  mode,
                  row.score?.site,
                )
              }}</small>
              <small
                class="ph-match"
                v-if="row.score?.site.requested !== row.score?.site.regime"
                >Pluvial faute de données</small
              >
              <small
                class="ph-match"
                v-if="row.score && row.score.site.ru == null"
                >Réserve inconnue · sans stock</small
              >
              <small class="ph-match" v-if="row.score?.site.customRu"
                >Réserve locale · {{ row.score.site.ru }} mm</small
              >
              <small
                v-if="!regionMode && Number.isFinite(ph)"
                class="ph-match"
                >{{ phMatch(row.crop.ph, ph) }}</small
              >
            </th>
            <template v-if="row.score">
              <td>
                <i :style="{ background: color(row.score.total) }"></i
                >{{ row.score.total }}
              </td>
              <td :class="row.score.change < 0 ? 'negative' : 'positive'">
                {{
                  row.score.change === null
                    ? '—'
                    : sign(row.score.change) + ' pts'
                }}
              </td>
              <td :class="{ omitted: mode === 'water' }">
                {{ row.score.heat }}
              </td>
              <td :class="{ omitted: mode === 'heat' }">
                {{ row.score.water }}
              </td>
            </template>
            <td v-else colspan="4">Sans données</td>
            <td><ChevronRight :size="17" /></td>
          </tr>
        </tbody>
      </table>
    </div>
    <div v-if="sorted.length > 40" class="pages">
      <button
        :disabled="page === 0"
        @click="
          () => {
            page--
            $el.scrollIntoView({ block: 'start' })
            $el.scrollTop = 0
          }
        "
      >
        Précédent</button
      ><span>{{ page + 1 }} / {{ Math.ceil(sorted.length / 40) }}</span
      ><button
        :disabled="(page + 1) * 40 >= sorted.length"
        @click="
          () => {
            page++
            $el.scrollIntoView({ block: 'start' })
            $el.scrollTop = 0
          }
        "
      >
        Suivant
      </button>
    </div>
    <p>
      Indices sur 100, sans estimation du rendement. Les cycles courts peuvent
      être avantagés. Sélectionnez une ligne pour la retrouver sur la carte.
    </p>
  </section>
</template>
