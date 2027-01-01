<script setup>
import { computed, ref } from 'vue'
import { CloudRain, Droplets, MapPinned } from '@lucide/vue'
import { projection, resolveSite, number, sign } from './model'
import { waterModes } from './agronomy'
const props = defineProps({
  crop: Object,
  region: Object,
  sites: Object,
  water: Object,
  base: Array,
  future: Array,
  mode: String,
})
const emit = defineEmits(['apply'])
const ruleYear = ref(props.water.ruleYear ?? 2022)
const source = ref(props.water.source ?? 'none')
const regime = ref(props.water.regime)
const budget = ref(String(props.water.budget))
const local = ref(
  props.water.soilId === props.region.id ? String(props.water.ru) : '',
)
const measured = computed(() => props.sites.soils.zones[props.region.id])
const valid = computed(
  () =>
    (!local.value ||
      (/^\d{1,3}$/.test(local.value) &&
        +local.value > 0 &&
        +local.value <= 600)) &&
    (regime.value !== 'custom' ||
      (/^\d{1,3}$/.test(budget.value) && +budget.value <= 600)),
)
const draft = computed(() => ({
  ...props.water,
  source: source.value,
  ruleYear: ruleYear.value,
  soilId: undefined,
  ru: undefined,
  regime: regime.value,
  budget:
    regime.value === 'custom' && valid.value
      ? +budget.value
      : props.water.budget,
  ...(valid.value && local.value
    ? { soilId: props.region.id, ru: +local.value }
    : {}),
}))
function result(options) {
  return projection(
    props.crop,
    props.base,
    props.future,
    props.mode,
    resolveSite(props.crop, props.region.id, props.sites, options),
  )
}
const simulation = computed(() => result(draft.value))
const dry = computed(() => result({ ...draft.value, regime: 'dry' }))
const survey = computed(() => simulation.value.site.survey)
const icons = { dry: CloudRain, survey: MapPinned, custom: Droplets }
function preset() {
  regime.value = 'custom'
  budget.value = String(survey.value.national.mm)
}
</script>
<template>
  <div class="water-form">
    <p>{{ crop.name }} · {{ region.name }} ({{ region.id }})</p>
    <h3>Réserve utile du sol</h3>
    <div class="soil-field">
      <div>
        <small>Estimation INRAE</small
        ><strong>{{
          measured.ru == null ? 'Indisponible' : '≈ ' + measured.ru + ' mm'
        }}</strong>
      </div>
      <label
        >Valeur locale (mm)<input
          type="text"
          inputmode="numeric"
          maxlength="3"
          placeholder="Facultatif"
          :value="local"
          @input="local = $event.target.value"
      /></label>
    </div>
    <p>
      La réserve totale saisie remplace la valeur INRAE jusqu’au changement de
      région. Le calcul estime la fraction accessible aux racines.
    </p>
    <p v-if="measured.ru == null && !local" class="warning" role="status">
      Aucune estimation fiable. Le calcul ne tient compte d’aucun stock du sol.
    </p>
    <p v-else-if="measured.shift > 30 && !local" class="warning">
      La lecture de la carte est sensible au positionnement dans cette zone. Un
      décalage de deux pixels peut modifier la réserve de
      {{ measured.shift }} mm.
    </p>
    <h3>Scénario d’irrigation</h3>
    <div class="water-modes" role="group" aria-label="Scénario d’irrigation">
      <button
        v-for="(label, id) in waterModes"
        :key="id"
        :aria-pressed="regime === id"
        @click="regime = id"
      >
        <component :is="icons[id]" :size="20" />{{ label }}
      </button>
    </div>
    <p v-if="regime === 'dry'">
      Aucun apport d’irrigation. La pluie et la réserve accessible alimentent la
      culture.
    </p>
    <template v-if="regime === 'survey'">
      <p v-if="survey.available">
        Le modèle pondère les résultats pluviaux et irrigués selon une part
        irriguée de <b>{{ number(survey.percent, 1) }} %</b> ({{
          survey.shareSource
        }}). L’apport sur les surfaces irriguées est de
        <b>{{ number(survey.mm, 1) }} mm</b> ({{ survey.volumeSource }}).
      </p>
      <p v-else class="warning" role="status">
        Les observations de 2017 sont incomplètes pour cette culture. Le calcul
        reste pluvial. Vous pouvez simuler un apport avec « Irrigué ».
      </p>
      <p>
        Les pratiques passées restent fixes dans chaque projection. Pour les
        cultures sans donnée exploitable, le comparateur conserve le mode
        pluvial.
      </p>
    </template>
    <template v-if="regime === 'custom'">
      <div class="budget-row">
        <label for="budget">Apport sur la campagne (mm)</label
        ><input
          id="budget"
          :value="budget"
          @input="budget = $event.target.value"
          inputmode="numeric"
          maxlength="3"
        />
      </div>
      <input
        type="range"
        min="0"
        max="600"
        step="1"
        :value="budget"
        @input="budget = $event.target.value"
        aria-label="Régler l’apport en eau"
      />
      <p v-if="valid">
        {{ number(+budget * 10) }} m³/ha sur toute la surface. Le modèle affecte
        80 % de l’apport au déficit pendant la période sensible, dans la limite
        de la demande.
      </p>
    </template>
    <button v-if="survey.national?.mm != null" class="preset" @click="preset">
      Moyenne française irriguée en 2021 · {{ survey.national.mm }} mm
    </button>
    <p v-if="mode === 'heat'" class="warning">
      Seul le stress thermique est actif. L’irrigation change le bilan d’eau
      sans modifier cet indice.
    </p>
    <template v-if="simulation.site.daily && regime !== 'dry'">
      <label class="sim-select"
        >Restrictions de prélèvement
        <select v-model="source">
          <option value="none">Sans restriction simulée</option>
          <option value="SUP">Eaux superficielles</option>
          <option value="SOU">Eaux souterraines</option>
        </select>
      </label>
      <label v-if="source !== 'none'" class="sim-select"
        >Année VigiEau à rejouer
        <select v-model.number="ruleYear">
          <option
            v-for="year in Object.keys(sites.daily.rules).reverse()"
            :key="year"
            :value="+year"
          >
            {{ year }}
          </option>
        </select>
      </label>
      <p v-if="simulation.site.daily.limits">
        En rejouant {{ ruleYear }}, la limitation horaire représente
        {{ number(simulation.lossDays, 1) }} jours équivalents pendant la
        période sensible. C’est une hypothèse d’aspersion fondée sur les niveaux
        d’alerte des communes. Les arrêtés locaux restent à vérifier.
      </p>
      <p
        v-else-if="source !== 'none' && simulation.site.regime !== 'dry'"
        class="warning"
      >
        Restrictions inconnues. Aucun plafonnement supplémentaire.
      </p>
      <p v-if="simulation.site.regime !== 'dry'">
        Sur {{ number(simulation.site.budget, 1) }} mm disponibles,
        {{ number(simulation.gross, 1) }} mm sont utilisés en moyenne sur la
        fraction irriguée, à raison de 6 mm/j maximum avant restriction.
      </p>
    </template>
    <p v-else-if="regime !== 'dry'">
      Les restrictions de prélèvement restent à vérifier.
    </p>
  </div>
  <div class="water-summary">
    <p v-if="!valid" class="negative" role="alert">
      Entrez des nombres entiers jusqu’à 600 mm. Une réserve saisie doit être
      supérieure à zéro.
    </p>
    <template v-else>
      <div class="climate-values" aria-live="polite">
        <div>
          <small>Déficit résiduel</small
          ><strong>{{ number(simulation.deficit, 1) }} mm</strong
          ><small>Pluvial {{ number(dry.deficit, 1) }} mm</small>
        </div>
        <div>
          <small>Indice simulé</small><strong>{{ simulation.total }}/100</strong
          ><small
            >{{ sign(simulation.total - dry.total) }} pts face au pluvial</small
          >
        </div>
      </div>
    </template>
    <button
      class="primary apply-water"
      :disabled="!valid"
      @click="emit('apply', draft)"
    >
      Appliquer à la simulation
    </button>
  </div>
</template>
