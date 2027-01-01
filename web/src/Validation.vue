<script setup>
import { computed, ref, watch } from 'vue'
import { number, sign, stressModes } from './model'
const props = defineProps({
  crop: Object,
  crops: Array,
  report: Object,
  department: String,
  mode: String,
  regime: String,
})
const observedNames = {
  'ble-tendre': 'Blé tendre et épeautre',
  orge: 'Orge et escourgeon',
  mais: 'Maïs grain hors semences',
  sorgho: 'Sorgho grain',
  colza: 'Colza et navette',
  lin: 'Lin oléagineux hors textile',
  feve: 'Fève et féverole',
  haricot: 'Haricot sec',
  pois: 'Pois protéagineux',
  tomate: 'Tomate de plein air',
}
const selected = ref(props.crop.id)
const subset = ref('national')
const management = ref(props.regime === 'custom' ? 'oui' : 'all')
const group = computed(() =>
  selected.value === 'mais' ? management.value : 'all',
)
const result = computed(() => props.report.backtest.results[selected.value])
const metric = computed(() => result.value[group.value][subset.value])
const standalone = computed(
  () => props.regime === 'dry' && group.value === 'all',
)

const highlighted = ref(props.department)
const current = computed(
  () =>
    metric.value.points?.find((p) => p.dep === highlighted.value) ??
    metric.value.points?.[0],
)
watch(metric, () => {
  highlighted.value = props.department
})
const label = (code) => props.report.departments[code] + ' (' + code + ')'
const format = (n, dec = 2) => (Number.isFinite(n) ? number(n, dec) : '—')
const ceiling = computed(
  () =>
    Math.ceil(Math.max(1, ...metric.value.points.map((p) => p.yield)) / 10) *
    10,
)
const title = (p) =>
  label(p.dep) +
  ' · ' +
  number(p.score, 1) +
  '/100 · ' +
  number(p.yield, 1) +
  ' q/ha'
const x = (p) => 50 + 4.62 * p.score
const y = (p) => 191 - (170 * p.yield) / ceiling.value
const gap = (p) => (p.error == null ? '—' : sign(Math.round(p.error)))
const explanations = {
  national:
    'Toutes les régions avec des données comparables, y compris les régions de réglage.',
  spatial:
    'Bretagne, Bourgogne-Franche-Comté, Hauts-de-France et Occitanie. Leurs rendements ont été écartés du réglage.',
}
</script>
<template>
  <div class="evaluation">
    <label class="validation-select"
      >Culture
      <select v-model="selected">
        <option v-for="c in crops" :key="c.id" :value="c.id">
          {{ observedNames[c.id] ?? c.name }}
        </option>
      </select>
    </label>
    <div class="compare-nav">
      <button
        v-for="(label, id) in {
          national: 'France métropolitaine',
          spatial: '4 régions réservées',
        }"
        :key="id"
        :aria-pressed="subset === id"
        @click="subset = id"
      >
        {{ label }}
      </button>
    </div>
    <div
      v-if="selected === 'mais'"
      class="compare-nav maize-nav"
      aria-label="Mode de production"
    >
      <button
        v-for="(label, id) in {
          all: 'Tout le maïs',
          oui: 'Irrigué',
          non: 'Non irrigué',
        }"
        :key="id"
        :aria-pressed="management === id"
        @click="management = id"
      >
        {{ label }}
      </button>
    </div>
    <p>{{ explanations[subset] }} Test sur les récoltes 2020–2025.</p>
    <template v-if="metric.points">
      <p>
        <template v-if="group === 'all'"
          >Les scores de référence combinent les surfaces irriguées et pluviales
          selon Agreste, avec repli pluvial.</template
        >
        <template v-else-if="group === 'oui'"
          >Les rendements portent sur le maïs irrigué. Les apports simulés
          reprennent les volumes moyens de 2017, faute de mesures par
          parcelle.</template
        >
        <template v-else
          >Les rendements portent sur le maïs non irrigué. Les deux versions
          sont calculées sans apport.</template
        >
        Vos réglages ne changent pas le test.
      </p>
      <p v-if="mode !== 'both'">
        <b>{{ stressModes[mode] }}</b> · Corrélation V5 de
        {{
          format(metric[standalone && mode === 'water' ? 'dryWater' : mode].rho)
        }}
        pour ce critère{{
          standalone && mode === 'water' ? ' en pluvial' : ''
        }}. Le test principal combine les deux stress.
      </p>
      <div class="climate-values" aria-live="polite">
        <div
          v-for="(name, id) in {
            v4: 'V4 · Mensuel',
            both: 'V5 · Journalier',
          }"
          :key="id"
        >
          <small>{{ name }}</small><strong>{{ format(metric[id].rho) }}</strong>
          <small
            >Écart absolu moyen de {{ format(metric[id].mae, 1) }} pts</small
          >
        </div>
      </div>
      <p
        v-if="
          mode === 'both' && standalone && metric.dry.rho !== metric.both.rho
        "
        :class="{ warning: metric.dry.rho < 0.3 }"
      >
        <b
          >Avec le calcul pluvial, la V5 atteint
          {{ format(metric.dry.rho) }}.</b
        >
        Ce contrôle inclut les récoltes irriguées dans les rendements observés.
      </p>
      <p>
        La corrélation de Spearman compare les classements de
        {{ metric.n }} départements. À +1, les deux classements coïncident. Près
        de 0, ils concordent peu. À −1, ils sont inversés. Un tiret indique un
        classement impossible.
      </p>
      <p
        v-if="metric.both.rho == null || metric.both.rho < 0.3"
        class="warning"
        role="status"
      >
        Concordance faible ou inversée. Évitez de départager ces territoires
        avec cet indice.
      </p>
      <p
        v-else-if="metric.v4.rho != null && metric.both.rho < metric.v4.rho"
        class="warning"
        role="status"
      >
        La V5 classe moins bien ces départements que la V4.
      </p>
      <p v-if="metric.n < 15" class="warning">
        Moins de 15 départements. Quelques résultats atypiques peuvent modifier
        fortement la corrélation.
      </p>
      <p v-if="metric.temporal.both != null">
        <b>Variations d’une année à l’autre</b> · Dans un même département, la
        corrélation médiane passe de {{ format(metric.temporal.v4) }} à
        {{ format(metric.temporal.both) }} sur
        {{ metric.temporal.n }} départements. Les séries sont courtes, avec cinq
        ou six campagnes.
        <template v-if="metric.without2022.both != null"
          >Sans 2022, elle passe de {{ format(metric.without2022.v4) }} à
          {{ format(metric.without2022.both) }}.</template
        >
      </p>
      <details v-if="metric.byYear">
        <summary>Comparer les départements par récolte</summary>
        <table>
          <thead>
            <tr>
              <th>Année</th>
              <th>Dép.</th>
              <th>ρ V4</th>
              <th>ρ V5</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(a, y) in metric.byYear" :key="y">
              <th>{{ y }}</th>
              <td>{{ a.n }}</td>
              <td>{{ format(a.v4) }}</td>
              <td>{{ format(a.v5) }}</td>
            </tr>
          </tbody>
        </table>
        <p>
          Huit départements au minimum. En 2025, les statuts de qualité
          incomplets limitent l’échantillon.
        </p>
      </details>
      <h3>Où le classement se trompe-t-il ?</h3>
      <p>
        Chaque point représente un département. Le score médian tient compte des
        surfaces du RPG. Le rendement médian provient d’Agreste.
      </p>
      <svg
        class="scatter"
        viewBox="0 0 540 235"
        role="img"
        aria-label="Rendement en quintaux par hectare selon l’indice V5. Les valeurs sont disponibles dans le tableau."
      >
        <text x="50" y="12">Rendement (q/ha)</text>
        <g v-for="v in [0, 0.5, 1]" :key="v">
          <path :d="'M50 ' + (191 - 170 * v) + 'h462'" stroke="#cdded7" />
          <text x="43" :y="195 - 170 * v" text-anchor="end">
            {{ number(v * ceiling) }}
          </text>
        </g>
        <text
          v-for="v in [0, 25, 50, 75, 100]"
          :key="v"
          :x="50 + v * 4.62"
          y="210"
          text-anchor="middle"
        >
          {{ v }}
        </text>
        <text x="280" y="232" text-anchor="middle">Indice V5 sur 100</text>
        <circle
          v-for="p in metric.points"
          :key="p.dep"
          :cx="x(p)"
          :cy="y(p)"
          r="5.6"
          fill="#177253"
          fill-opacity=".72"
          stroke="white"
          @click="highlighted = p.dep"
          @pointerenter="highlighted = p.dep"
        >
          <title>{{ title(p) }}</title>
        </circle>
        <circle
          :cx="x(current)"
          :cy="y(current)"
          r="7"
          stroke="#82380a"
          stroke-width="2"
          fill="#f3a156"
          pointer-events="none"
        />
      </svg>
      <label class="validation-select"
        >Département
        <select
          :value="current.dep"
          @change="highlighted = $event.target.value"
        >
          <option v-for="p in metric.points" :key="p.dep" :value="p.dep">
            {{ label(p.dep) }}
          </option>
        </select>
      </label>
      <p class="selected-point">
        <b>{{ title(current) }}</b><br />
        Sur {{ current.n }} campagnes, écart de rang de
        {{ gap(current) }} points. Un écart positif signifie que l’indice classe
        le département trop haut par rapport à son rendement.
      </p>
      <details>
        <summary>
          Voir les {{ metric.n }} départements par erreur décroissante
        </summary>
        <table>
          <thead>
            <tr>
              <th>Département</th>
              <th>V4</th>
              <th>V5</th>
              <th>q/ha</th>
              <th>Écart</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in metric.points" :key="p.dep">
              <th scope="row">{{ label(p.dep) }}</th>
              <td>{{ number(p.previous, 1) }}</td>
              <td>{{ number(p.score, 1) }}</td>
              <td>{{ number(p.yield, 1) }}</td>
              <td>{{ gap(p) }}</td>
            </tr>
          </tbody>
        </table>
      </details>
      <h3>Que changent les nouvelles données ?</h3>
      <p>
        Chaque variante conserve les mêmes départements et coefficients. Le test
        principal simule l’eau disponible sans restriction supplémentaire.
      </p>
      <table class="scenario-tests">
        <thead>
          <tr>
            <th>Variante V5</th>
            <th>Corrélation</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th>Sans pénalité d’excès d’eau</th>
            <td>{{ format(metric.noExcess.rho) }}</td>
          </tr>
          <tr v-if="selected === 'mais'">
            <th>Floraison à la date V4</th>
            <td>{{ format(metric.fixed.rho) }}</td>
          </tr>
          <tr v-if="group !== 'non'">
            <th>Restrictions en eau superficielle</th>
            <td>{{ format(metric.sup.rho) }}</td>
          </tr>
          <tr v-if="group !== 'non'">
            <th>Restrictions en eau souterraine</th>
            <td>{{ format(metric.sou.rho) }}</td>
          </tr>
          <tr>
            <th>Stress thermique seul</th>
            <td>{{ format(metric.heat.rho) }}</td>
          </tr>
          <tr>
            <th>Stress hydrique seul</th>
            <td>{{ format(metric.water.rho) }}</td>
          </tr>
        </tbody>
      </table>
      <p>
        Les restrictions rejouent les niveaux VigiEau de chaque année de
        récolte. L’origine réelle de l’eau et les dérogations restent inconnues.
      </p>
      <p v-if="metric.range">
        En retirant une région à la fois, le résultat V5 varie de
        {{ format(metric.range[0]) }} à {{ format(metric.range[1]) }}.
      </p>
    </template>
    <p v-else class="warning" role="status">
      Test indisponible. {{ metric.n }}
      {{ metric.n > 1 ? 'départements comparables' : 'département comparable' }}
      sur les huit requis. Les espèces, les surfaces déclarées ou les séries
      disponibles ne permettent pas de conclure.
    </p>
    <h3>Portée du test</h3>
    <p>
      La V4 utilise ERA5 au pas mensuel. La V5 utilise les relevés journaliers
      de Météo-France. Les deux méthodes emploient les mêmes surfaces de 2025.
      Les simulations climatiques de la carte ne sont pas testées directement.
    </p>
    <p v-if="result.train">
      Réglage sur {{ result.train }} départements entre 2010 et 2019{{
        result.trainingMode === 'oui'
          ? ' avec les seuls rendements de maïs irrigué'
          : ''
      }}. Les trois exposants retenus valent
      {{ format(result.profile.heatPower, 1) }} pour la chaleur,
      {{ format(result.profile.waterPower, 1) }} pour la couverture des besoins
      et {{ format(result.profile.wetPower, 1) }} pour les excès.
    </p>
    <p v-else>
      Cette culture conserve les coefficients historiques et reçoit le bilan
      d’eau journalier.
    </p>
    <p>
      Au moins 100 ha par culture et quatre récoltes retenues par département
      pour le test. Les surfaces PAC de 2025 sont appliquées à toutes les
      années. Le climat, le sol, l’irrigation et les pratiques contribuent aux
      rendements. Ce test ne valide aucune prédiction à la parcelle.
    </p>
    <p v-if="selected === 'mais'">
      Dans {{ report.irrigation.n }} départements disposant des deux types de
      maïs, l’écart médian entre grain irrigué et non irrigué passe de
      {{ number(report.irrigation[2021]) }} q/ha en 2021 à
      {{ number(report.irrigation[2022]) }} q/ha en 2022. Cette comparaison ne
      mesure pas l’effet causal de l’irrigation.
    </p>
  </div>
</template>
