<script setup>
import { computed, ref } from 'vue'
import {
  months,
  number,
  periodLabel,
  horizons,
  scenarios,
  evaluate,
  stressModes,
} from './model'
import DailyChart from './DailyChart.vue'
import { dateLabel, waterModes } from './agronomy'
const site = computed(() => props.score.site)
const daily = computed(() => site.value.daily)
const season = computed(() => site.value.season)
const props = defineProps({
  region: Object,
  period: String,
  scenario: Object,
  crop: Object,
  score: Object,
  base: Array,
  future: Array,
  climate: Object,
})
const emit = defineEmits(['choose'])
function indicator(id, period) {
  return evaluate(
    props.crop,
    props.climate[id + '-' + period]?.[props.region.id]?.[0],
    props.score.mode,
    site.value,
  )?.total
}
const variable = ref(0)
const units = computed(() => (variable.value ? 'mm' : '°C'))
const series = computed(() =>
  [props.base[0], ...props.future].map((row) =>
    row.slice(variable.value, variable.value + 12).map((v) => v / 100),
  ),
)
const min = computed(() =>
  Math.min(0, Math.floor(Math.min(...series.value.flat()))),
)
const max = computed(() => Math.ceil(Math.max(...series.value.flat())))
function pathFor(values, reverse = false) {
  const coords = values.map((v, i) => [
    18 + i * 40,
    146 - ((v - min.value) * 130) / (max.value - min.value),
  ])
  return (reverse ? coords.reverse() : coords).map((p) => p.join(',')).join('L')
}
</script>
<template>
  <p>
    {{ region.name }} ({{ region.id }}), {{ scenario.label }} sur
    {{ periodLabel(period) }}.
  </p>
  <h3>{{ crop.name }} · {{ score.total }}/100</h3>
  <p>
    {{ stressModes[score.mode] }} · {{ waterModes[site.regime] }}.
    <template v-if="season.begin"
      >Le bilan {{ daily?.variety ? 'moyen ' : '' }}va du
      {{ dateLabel(season.begin) }} au
      {{ dateLabel(season.end - 1) }}.</template
    >
  </p>
  <p v-if="daily?.variety">
    <b>Maïs {{ daily.group }} · semis le {{ dateLabel(daily.sowing) }}</b
    >. Le stade de floraison est calculé par cumul de chaleur, année par année.
    Floraison atteinte dans {{ season.flowers }} séquences sur
    {{ score.records.length
    }}<template v-if="season.day"
      >, en moyenne le {{ dateLabel(season.day) }}</template
    >.
    <template v-if="season.flowers < score.records.length"
      >Sans floraison, le score thermique est nul et le bilan d’eau est donné à
      titre indicatif autour du 15 octobre.</template
    >
  </p>
  <p v-else-if="season.day">
    <b>{{ season.stage }} autour du {{ dateLabel(season.day) }}.</b>
    <template v-if="season.observed">
      Date régionale {{ season.approximate ? 'approximative' : '' }} tirée de
      Céré’Obs pour {{ season.territory }} ({{ season.firstYear
      }}{{
        season.lastYear !== season.firstYear ? '–' + season.lastYear : ''
      }}).
    </template>
    <template v-else>
      Date indicative fixe, sans mesure Céré’Obs exploitable pour cette
      sélection.
    </template>
    <template v-if="daily?.offsetGroup"
      >La variété {{ daily.offsetGroup.label }} décale le stade de
      {{ daily.offsetGroup.offset }} jours par rapport au calendrier de
      référence.</template
    >
    Le stade reste fixe dans les projections.
  </p>
  <p v-else>
    La période sensible de trois mois est une hypothèse nationale. Le score
    thermique suit le cycle EcoCrop le plus favorable de
    {{ months[score.start].toLowerCase() }} à
    {{ months[(score.start + crop.months - 1) % 12].toLowerCase() }}.
  </p>
  <div class="climate-values">
    <div>
      <small>Réserve utile {{ site.customRu ? 'saisie' : 'INRAE' }}</small
      ><strong>{{
        site.ru == null
          ? 'Inconnue'
          : (site.customRu ? '' : '≈ ') + number(site.ru) + ' mm'
      }}</strong
      ><small
        >Part accessible estimée {{ number(season.fraction * 100) }} %</small
      >
    </div>
    <div>
      <small>Déficit après apport</small
      ><strong>{{ number(score.deficit, 1) }} mm</strong
      ><small>Référence {{ number(score.before.deficit, 1) }} mm</small>
    </div>
  </div>
  <p v-if="site.ru == null" class="warning">
    Aucun stock du sol n’est compté. Une mesure locale peut être saisie dans Sol
    et irrigation.
  </p>
  <p v-else-if="!site.customRu">
    Estimation par lecture de la carte INRAE.
    {{ number(site.soil.coverage * 100) }} % de couverture sur la zone.<template
      v-if="site.soil.shift != null"
    >
      Un décalage de deux pixels modifie l’estimation de
      {{ number(site.soil.shift) }} mm au maximum dans le test de
      sensibilité.</template
    >
  </p>
  <h3>Exposition sur {{ number(score.duration) }} jours</h3>
  <p v-if="daily">
    Moyenne des {{ score.records.length }} séquences de la station principale
    {{ daily.series.station }} ajustées aux moyennes mensuelles CMIP6. Les
    valeurs sont des simulations.
  </p>
  <table class="exposure">
    <thead>
      <tr>
        <th>Période sensible</th>
        <th>Réf.</th>
        <th>Projection</th>
      </tr>
    </thead>
    <tbody>
      <tr
        v-for="(label, key) in {
          warm: 'Seuil de 25 °C (j)',
          hot: 'Chaleur ≥ 30 °C (j)',
          veryHot: 'Chaleur ≥ 35 °C (j)',
          frost: 'Gel < 0 °C (j)',
          seasonalRain: 'Pluie (mm)',
          et0: 'ET₀ estimée (mm)',
          demand: 'Demande estimée (mm)',
          opening: 'Stock initial (mm)',
          draw: 'Eau tirée du sol (mm)',
          storage: 'Stock final (mm)',
          rainfedDeficit: 'Déficit pluvial (mm)',
          deficit: 'Déficit résiduel (mm)',
          ...(daily
            ? {
                dryRun: 'Plus longue série sèche (j)',
                hotRun: 'Plus longue série chaude (j)',
                ...(site.ru == null
                  ? {}
                  : {
                      excess: 'Excédent pluvial (mm)',
                      wetDays: 'Jours avec excédent sur 3 j',
                    }),
                ...(daily.limits
                  ? { lossDays: 'Restriction (jours équivalents)' }
                  : {}),
              }
            : {}),
        }"
        :key="key"
      >
        <th scope="row">{{ label }}</th>
        <td>{{ number(score.before[key], 1) }}</td>
        <td>{{ number(score[key], 1) }}</td>
      </tr>
    </tbody>
  </table>
  <p v-if="daily">
    Une journée sèche reçoit moins de 1 mm. La série chaude compte les jours
    consécutifs à au moins {{ daily.variety ? 35 : 30 }} °C. La pénalité pour
    excès d’eau est
    {{ daily.excess && site.ru != null ? 'active' : 'inactive' }}.
  </p>
  <p v-else>
    La V4 compte au maximum 80 % du volume brut d’irrigation contre le déficit
    restant. Les jours sont des moyennes régionales calculées au prorata des
    mois.
  </p>
  <p v-if="site.regime !== 'dry'">
    Budget de {{ number(site.budget, 1) }} mm sur
    {{ number(site.share * 100, 1) }} % de la surface.
    <template v-if="daily"
      >Apport brut moyen sur cette fraction de {{ number(score.gross, 1) }} mm.
      {{
        daily.limits
          ? 'Restrictions VigiEau ' + daily.ruleYear + ' · ' + daily.source
          : 'Sans restriction simulée'
      }}.</template
    >
    Réduction moyenne du déficit de
    {{ number(score.supplemental * site.share, 1) }} mm.
  </p>
  <DailyChart v-if="daily" :site="site" :values="future[0]" />
  <details v-if="daily" class="ledger">
    <summary>Consulter les séquences journalières ajustées</summary>
    <p>
      Chaque année indique l’origine de la séquence météorologique, ajustée au
      scénario choisi. Un tiret indique un stade non atteint avant le 15
      octobre.
    </p>
    <table>
      <thead>
        <tr>
          <th>Année</th>
          <template v-if="daily.variety"
            ><th>Floraison</th>
            <th>Grain 32 %</th></template
          >
          <th>Déficit (mm)</th>
          <th>Indice</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(r, i) in score.records" :key="i">
          <th>{{ daily.series.years[i] }}</th>
          <template v-if="daily.variety"
            ><td>{{ r.flower ? dateLabel(r.flower) : '—' }}</td>
            <td>{{ r.maturity ? dateLabel(r.maturity) : '—' }}</td></template
          >
          <td>{{ number(r.deficit, 1) }}</td>
          <td>{{ r.score }}</td>
        </tr>
      </tbody>
    </table>
  </details>
  <p>
    Sur l’année, {{ number(score.temp, 1) }} °C et {{ number(score.rain) }} mm
    de pluie, contre {{ number(score.before.temp, 1) }} °C et
    {{ number(score.before.rain) }} mm en référence. La
    <a :href="crop.source" target="_blank" rel="noopener">fiche FAO</a> situe
    l’optimum de croissance entre {{ crop.temp[1] }} et
    {{ crop.temp[2] }} °C.<template v-if="crop.ph">
      Le pH optimal va de {{ number(crop.ph[1], 1) }} à
      {{ number(crop.ph[2], 1) }}.</template
    >
  </p>
  <details class="ledger">
    <summary>Bilan pluvial par mois (mm)</summary>
    <p>
      Les mois de début et de fin sont partiels. Le stock est celui de fin de
      période, avant tout apport simulé.
      <template v-if="daily"
        >Les jours et les cumuls sont moyennés sur toutes les séquences. Le
        stock est moyenné pour les séquences qui couvrent le mois.</template
      >
    </p>
    <table>
      <thead>
        <tr>
          <th>Mois</th>
          <th>Jours</th>
          <th>Pluie</th>
          <th>Demande</th>
          <th>Stock</th>
          <th>Déficit</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="line in score.ledger" :key="line.month">
          <th scope="row">{{ months[line.month].slice(0, 4) }}</th>
          <td>{{ number(line.days, daily ? 1 : 0) }}</td>
          <td v-for="key in ['rain', 'need', 'storage', 'unmet']" :key="key">
            {{ number(line[key], 1) }}
          </td>
        </tr>
      </tbody>
    </table>
  </details>
  <h3>Indice selon le scénario et l’horizon</h3>
  <p>
    Référence 1995–2014 de {{ score.before.total }}/100. Sélectionnez une valeur
    pour appliquer la projection.
  </p>
  <table class="matrix">
    <thead>
      <tr>
        <th>Scénario</th>
        <th
          v-for="(dates, year) in horizons"
          :key="year"
          :title="periodLabel(dates)"
        >
          {{ year }}
        </th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="s in scenarios" :key="s.id">
        <th scope="row">{{ s.label }}</th>
        <td v-for="(dates, year) in horizons" :key="year">
          <button
            :disabled="indicator(s.id, dates) == null"
            :aria-pressed="s.id === scenario.id && dates === period"
            :aria-label="
              s.label +
              ' en ' +
              year +
              ' · ' +
              (indicator(s.id, dates) ?? 'Sans données')
            "
            @click="emit('choose', s, year)"
          >
            {{ indicator(s.id, dates) ?? '—' }}
          </button>
        </td>
      </tr>
    </tbody>
  </table>
  <h3>Climat mensuel</h3>
  <div class="compare-nav">
    <button :aria-pressed="variable === 0" @click="variable = 0">
      Température
    </button>
    <button :aria-pressed="variable === 12" @click="variable = 12">
      Précipitations
    </button>
  </div>
  <svg class="chart" viewBox="0 0 476 177" aria-hidden="true">
    <path
      :d="'M' + pathFor(series[2]) + 'L' + pathFor(series[3], true) + 'Z'"
      fill="#d5efde"
    />
    <path
      :d="'M' + pathFor(series[0])"
      fill="none"
      stroke="#546577"
      stroke-dasharray="5 4"
      stroke-width="2"
    />
    <path
      :d="'M' + pathFor(series[1])"
      fill="none"
      stroke="#116143"
      stroke-width="3"
    />
    <text
      v-for="(m, i) in months"
      :key="m"
      :x="18 + i * 40"
      y="168"
      text-anchor="middle"
      font-size="12"
    >
      {{
        [
          'Jan',
          'Fév',
          'Mar',
          'Avr',
          'Mai',
          'Juin',
          'Juil',
          'Août',
          'Sep',
          'Oct',
          'Nov',
          'Déc',
        ][i]
      }}
    </text>
    <text x="0" y="11" font-size="11">{{ number(max) }} {{ units }}</text>
    <text x="0" y="150" font-size="11">{{ number(min) }}</text>
  </svg>
  <p>
    La courbe verte suit la médiane mensuelle et les pointillés la référence
    1995–2014. La bande montre la dispersion entre modèles (P10 à P90), moyennée
    sur la région. Ce n’est pas un intervalle de confiance sur l’indice.
  </p>
  <details>
    <summary>Valeurs mensuelles en {{ units }}</summary>
    <table>
      <thead>
        <tr>
          <th>Mois</th>
          <th>Réf.</th>
          <th>Médiane</th>
          <th>P10</th>
          <th>P90</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(m, i) in months" :key="m">
          <th>{{ m }}</th>
          <td v-for="(line, j) in series" :key="j">{{ number(line[i], 1) }}</td>
        </tr>
      </tbody>
    </table>
  </details>
</template>
