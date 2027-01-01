<script setup>
import { computed, ref } from 'vue'
import { dateLabel } from './agronomy'
import { calendarFor, projectDays, simulateDays } from './daily'
import { number } from './model'
const props = defineProps({ site: Object, values: Array })
const series = props.site.daily.series
const years = projectDays(series, props.values)
const year = ref(0)
const trace = computed(() => {
  const w = years[year.value],
    rows = []
  simulateDays(w, props.site, calendarFor(props.site, w), null, rows)
  return rows
})
const index = ref(20)
const day = computed(() => trace.value[index.value])
const maximum = computed(() =>
  Math.max(
    10,
    ...trace.value.map((d) => Math.ceil(Math.max(d.rain, d.deficit) / 5) * 5),
  ),
)
const x = (i) => 30 + (490 * (i + 0.5)) / trace.value.length
const y = (n) => 126 - (108 * n) / maximum.value
function aim(event) {
  const rect = event.currentTarget.getBoundingClientRect()
  const t = (((event.clientX - rect.left) * 548) / rect.width - 30) / 490
  index.value = Math.max(
    0,
    Math.min(trace.value.length - 1, Math.floor(t * trace.value.length)),
  )
}
</script>
<template>
  <details class="day-trace">
    <summary>Explorer la période sensible jour par jour</summary>
    <label class="sim-select"
      >Séquence historique ajustée à la projection
      <select v-model.number="year">
        <option v-for="(yr, i) in series.years" :key="yr" :value="i">
          {{ yr }} · {{ series.station }}
        </option>
      </select>
    </label>
    <p>
      Les barres représentent la pluie en bleu et le déficit résiduel en orange.
      Faites glisser le curseur pour examiner une journée simulée.
    </p>
    <svg
      viewBox="0 0 548 157"
      role="img"
      aria-label="Pluie et déficit résiduel par jour en millimètres"
      @pointermove="aim"
      @click="aim"
    >
      <g v-for="val in [0, maximum / 2, maximum]" :key="val">
        <path :d="'M30 ' + y(val) + 'h490'" stroke="#cdded7" />
        <text x="25" :y="y(val) + 4" text-anchor="end">
          {{ number(val, Number(!Number.isInteger(val))) }}
        </text>
      </g>
      <g v-for="(row, i) in trace" :key="row.day">
        <path
          v-if="row.rain > 0"
          :d="'M' + (x(i) - 1) + ' 126V' + y(row.rain)"
          stroke="#247fac"
          stroke-width="3"
        />
        <path
          v-if="row.deficit > 0"
          :d="'M' + (x(i) + 1.4) + ' 126V' + y(row.deficit)"
          stroke="#d77639"
          stroke-width="2.4"
        />
      </g>
      <path :d="'M' + x(index) + ' 12V128'" stroke="#133f32" stroke-width="2" />
      <text x="30" y="146">{{ dateLabel(trace[0].day) }}</text>
      <text x="520" y="146" text-anchor="end">
        {{ dateLabel(trace.at(-1).day) }}
      </text>
    </svg>
    <input
      type="range"
      min="0"
      :max="trace.length - 1"
      v-model.number="index"
      aria-label="Journée simulée"
      :aria-valuetext="dateLabel(day.day)"
    />
    <p aria-live="polite">
      <b
        >{{ dateLabel(day.day) }} · {{ number(day.tn, 1) }} à
        {{ number(day.tx, 1) }} °C</b
      ><br />
      Pluie {{ number(day.rain, 1) }} mm · Besoin {{ number(day.demand, 1) }} mm
      · Déficit {{ number(day.deficit, 1) }} mm<br />
      <template v-if="site.ru != null"
        >Stock pluvial {{ number(day.stock, 1) }} mm · Excédent
        {{ number(day.drain, 1) }} mm<br
      /></template>
      <template v-if="site.regime !== 'dry'"
        >Apport brut sur la part irriguée {{ number(day.mm, 1) }} mm<template
          v-if="site.daily.limits"
        >
          · Capacité réduite de {{ number(day.loss * 100, 1) }} % avec les
          alertes de {{ site.daily.ruleYear }}</template
        ></template
      >
    </p>
  </details>
</template>
<style scoped>
svg {
  width: 100%;
  margin-top: 8px;
  display: block;
  cursor: crosshair;
  touch-action: pan-y;
}
text {
  fill: #4b625b;
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}
input {
  display: block;
  width: 94%;
  margin: 0 auto;
  accent-color: var(--green);
}
p:last-child {
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--sage);
  font-variant-numeric: tabular-nums;
}
</style>
