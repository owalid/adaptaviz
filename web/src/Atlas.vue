<script setup>
import { computed, ref, shallowRef, onMounted, onUnmounted, watch } from 'vue'
import { select } from 'd3-selection'
import { zoom, zoomIdentity } from 'd3-zoom'
import {
  Layers,
  ChevronDown,
  Plus,
  Minus,
  Maximize2,
  Minimize2,
  Scan,
  MapPin,
  Check,
} from '@lucide/vue'
import { project, cities, neighbours, seas } from './geography'
import { scale, color, display, layers, sign, stressModes } from './model'
import PlaceSearch from './PlaceSearch.vue'

const props = defineProps({
  map: Object,
  scores: Object,
  region: Object,
  point: Array,
  mode: String,
  layer: String,
})
const emit = defineEmits(['place', 'layer'])
const svg = ref(),
  width = ref(0),
  height = ref(0),
  transform = shallowRef(zoomIdentity)
const compact = computed(() => width.value < 650)
const factor = computed(() =>
  Math.min(
    (height.value - (compact.value ? 143 : 99)) / 995,
    (width.value - (compact.value ? 83 : 43)) / 1060,
  ),
)
const centerX = computed(() => width.value * 0.49 - (compact.value ? 16 : 0))
const centerY = computed(() => height.value * 0.5 + (compact.value ? -6 : 13))
const k = computed(() => factor.value * transform.value.k)
const dx = computed(() => transform.value.x + centerX.value * transform.value.k)
const dy = computed(() => transform.value.y + centerY.value * transform.value.k)
const geometryTransform = computed(
  () => 'translate(' + dx.value + ' ' + dy.value + ') scale(' + k.value + ')',
)
const xy = (p) => {
  const [x, y] = project(p)
  return [dx.value + x * k.value, dy.value + y * k.value]
}
const to = (p) => 'translate(' + xy(p).join(' ') + ')'
const pin = computed(() => xy(props.point || props.region.point))
const hovered = shallowRef(null),
  tipX = ref(0),
  tipY = ref(0)
const expanded = ref(false),
  menu = ref(false),
  legend = ref(true)
const palette = computed(() => scale(props.layer))
const hasMissing = computed(() =>
  Object.values(props.scores).some((s) => !Number.isFinite(s?.[props.layer])),
)
const availableLayers = computed(() =>
  Object.fromEntries(
    Object.entries(layers).filter(
      ([id]) =>
        !['excess', 'lossDays'].includes(id) ||
        Object.values(props.scores).some((s) => s?.[id] != null),
    ),
  ),
)
const ticks = computed(() =>
  props.layer === 'change'
    ? ['', ...palette.value.thresholds.map(sign), '']
    : [
        '0',
        ...palette.value.thresholds,
        ['ru', 'deficit', 'excess', 'lossDays'].includes(props.layer)
          ? '+'
          : '100',
      ],
)
const labels = computed(() => {
  const positions = []
  const [x, y] = pin.value
  for (const [index, [name, lon, lat]] of cities.entries()) {
    if (index >= Math.max(7, Math.floor(k.value * 27))) break
    const [a, b] = xy([lon, lat])
    if (a < 0 || b < 0 || a > width.value || b > height.value) continue
    const w = name.length * 6 + 14
    if (a < x + 22 && a + w > x - 18 && b < y + 9 && b > y - 50) continue
    if (
      positions.some(
        (p) => Math.abs(p.b - b) < 20 && p.a < a + w && p.a + p.w > a,
      )
    )
      continue
    positions.push({ name, a, b, w })
  }
  return positions
})
const behavior = zoom()
  .scaleExtent([1, 18])
  .clickDistance(4)
  .on('zoom', (e) => {
    transform.value = e.transform
    hovered.value = null
  })
function reset() {
  select(svg.value).call(behavior.transform, zoomIdentity)
}
function zoomBy(n) {
  select(svg.value).call(behavior.scaleBy, n)
}
function focus(point, magnification = 2.7) {
  const [x, y] = project(point)
  const a = centerX.value,
    b = centerY.value
  select(svg.value).call(
    behavior.transform,
    zoomIdentity
      .translate(a, b)
      .scale(magnification)
      .translate(-a - x * factor.value, -b - y * factor.value),
  )
}
function goto(place) {
  emit('place', place)
  focus(place.point)
}
function key(event) {
  const controls = {
    '+': () => zoomBy(1.35),
    '=': () => zoomBy(1.35),
    '-': () => zoomBy(0.74),
    Home: reset,
  }
  const deltas = {
    ArrowUp: [0, 50],
    ArrowDown: [0, -50],
    ArrowLeft: [50, 0],
    ArrowRight: [-50, 0],
  }
  if (Object.hasOwn(controls, event.key)) controls[event.key]()
  else if (Object.hasOwn(deltas, event.key)) {
    const [x, y] = deltas[event.key]
    select(svg.value).call(
      behavior.translateBy,
      x / transform.value.k,
      y / transform.value.k,
    )
  } else return
  event.preventDefault()
}
function tip(e, r) {
  if (e.pointerType === 'touch' || e.buttons !== 0) return
  const box = svg.value.getBoundingClientRect()
  tipX.value = Math.max(
    8,
    Math.min(e.clientX - box.left + 16, width.value - 212),
  )
  tipY.value = Math.max(
    10,
    Math.min(e.clientY - box.top - 70, height.value - 85),
  )
  hovered.value = r
}
function esc(e) {
  if (e.key === 'Escape') {
    expanded.value = false
    menu.value = false
  }
}
let observer
onMounted(() => {
  observer = new ResizeObserver(([e]) => {
    width.value = e.contentRect.width
    height.value = e.contentRect.height
    behavior.translateExtent([
      [-width.value * 0.15, -height.value * 0.15],
      [width.value * 1.15, height.value * 1.15],
    ])
    reset()
  })
  observer.observe(svg.value)
  select(svg.value).call(behavior)
  window.addEventListener('keydown', esc)
})
onUnmounted(() => {
  observer.disconnect()
  window.removeEventListener('keydown', esc)
})
watch(
  () => props.region.id,
  () => {
    hovered.value = null
  },
)
defineExpose({ focus, reset })
</script>
<template>
  <section class="atlas" :class="{ expanded }" aria-label="Carte interactive">
    <svg
      ref="svg"
      class="map"
      role="group"
      aria-label="Carte des petites régions agricoles. Recherche disponible au clavier. Plus et moins pour zoomer, flèches pour déplacer, début pour recentrer."
      tabindex="0"
      @keydown="key"
      @pointerleave="hovered = null"
    >
      <g v-if="k > 0" :transform="geometryTransform" fill-rule="evenodd">
        <g class="countries" v-once>
          <path v-for="(d, i) in map.countries" :key="i" :d="d" />
          <path :d="map.lakes" class="lakes" />
          <path :d="map.rivers" class="waterways" />
          <path :d="map.streams" class="waterways streams" />
        </g>
        <g class="regions" v-memo="[scores, layer]">
          <path
            v-for="r in map.regions"
            :key="r.id"
            :data-code="r.id"
            :d="r.path"
            :fill="color(scores[r.id]?.[layer], layer)"
            @pointermove="tip($event, r)"
            @pointerleave="hovered = null"
            @click="emit('place', { ...r, zone: true })"
          />
        </g>
        <g class="lines" pointer-events="none">
          <path
            :d="map.outline"
            stroke="#345944"
            stroke-width=".75"
            stroke-opacity=".5"
          />
          <path
            v-if="hovered"
            :d="hovered.path"
            stroke="#133f34"
            fill="#ffffff38"
            stroke-width="1.7"
          />
          <path :d="region.path" stroke="white" stroke-width="4" />
          <path :d="region.path" stroke="#133f34" stroke-width="2.6" />
        </g>
      </g>
      <g pointer-events="none" text-anchor="middle" v-if="k > 0">
        <text
          v-for="[name, x, y] in compact ? [] : neighbours"
          :key="name"
          class="country-label"
          :transform="to([x, y])"
        >
          {{ name }}
        </text>
        <text
          v-for="[name, x, y] in compact ? [] : seas"
          :key="name"
          class="sea-label"
          :transform="to([x, y])"
        >
          {{ name }}
        </text>
        <g
          v-for="city in labels"
          :key="city.name"
          :transform="'translate(' + city.a + ' ' + city.b + ')'"
          class="city"
          :class="{ capital: city.name === 'Paris' }"
        >
          <circle :r="city.name === 'Paris' ? 3.8 : 2.6" />
          <text x="6" y="4" text-anchor="start">{{ city.name }}</text>
        </g>
      </g>
    </svg>
    <div
      v-if="k > 0"
      class="map-pin"
      :style="{ left: pin[0] + 'px', top: pin[1] + 'px' }"
      aria-hidden="true"
    >
      <MapPin :size="43" fill="#113f31" color="white" :stroke-width="1.45" />
      <span v-if="layer !== 'total'" class="active-value">{{
        display(scores[region.id]?.[layer], layer)
      }}</span>
    </div>
    <PlaceSearch :regions="map.regions" @place="goto" />
    <div
      class="layers"
      @keydown.esc="menu = false"
      @focusout="
        (e) => {
          if (!e.currentTarget.contains(e.relatedTarget)) menu = false
        }
      "
    >
      <button
        class="floating"
        :aria-expanded="menu"
        aria-label="Choisir l’indicateur de la carte"
        @click="menu = !menu"
      >
        <Layers :size="19" /><span>{{
          layer === 'total'
            ? mode === 'both'
              ? 'Indice global'
              : layers[mode]
            : layers[layer]
        }}</span
        ><ChevronDown :size="16" />
      </button>
      <div v-if="menu" class="floating layer-menu">
        <button
          v-for="(name, id) in availableLayers"
          :key="id"
          :aria-pressed="layer === id"
          @click="
            () => {
              emit('layer', id)
              menu = false
            }
          "
        >
          {{ name }}<Check v-if="layer === id" />
        </button>
      </div>
    </div>
    <div class="map-controls">
      <button
        class="floating expand"
        aria-label="Agrandir ou réduire la carte"
        title="Plein écran"
        @click="expanded = !expanded"
      >
        <component :is="expanded ? Minimize2 : Maximize2" />
      </button>
      <button
        class="floating"
        aria-label="Recentrer la carte sur la France"
        title="Recentrer sur la France"
        @click="reset"
      >
        <Scan />
      </button>
      <div class="floating">
        <button
          title="Zoom avant"
          aria-label="Zoom avant"
          :disabled="transform.k >= 18"
          @click="zoomBy(1.45)"
        >
          <Plus />
        </button>
        <button
          title="Zoom arrière"
          aria-label="Zoom arrière"
          :disabled="transform.k <= 1"
          @click="zoomBy(1 / 1.45)"
        >
          <Minus />
        </button>
      </div>
    </div>
    <div class="legend floating" :class="{ closed: !legend }">
      <button :aria-expanded="legend" @click="legend = !legend">
        {{
          layer === 'total' && mode !== 'both'
            ? stressModes[mode]
            : layers[layer]
        }}<ChevronDown
          :size="16"
          :style="{ transform: legend ? '' : 'rotate(180deg)' }"
        />
      </button>
      <template v-if="legend">
        <div class="ramp">
          <i
            v-for="c in palette.colors"
            :key="c"
            :style="{ background: c }"
          ></i>
        </div>
        <div class="ticks">
          <span v-for="(n, i) in ticks" :key="i">{{ n }}</span>
        </div>
        <span v-if="hasMissing" class="nodata">Sans données</span>
        <div class="legend-end">
          <span>{{
            layer === 'change' ? 'Recul (pts)' : 'Faible'
          }}</span><span>{{
            layer === 'change'
              ? 'Progression (pts)'
              : ['deficit', 'excess'].includes(layer)
                ? 'Élevé'
                : 'Élevée'
          }}</span>
        </div>
      </template>
    </div>
    <span class="credit"
      >Natural Earth ·
      {{
        layer === 'ru'
          ? 'INRAE · estimation'
          : layer === 'lossDays'
            ? 'VigiEau ' + scores[region.id]?.site.daily?.ruleYear
            : scores[region.id]?.site.daily
              ? 'Météo-France · CMIP6'
              : 'CCKP / CMIP6'
      }}</span
    >
    <div
      v-if="hovered"
      class="map-tip"
      :style="{ top: tipY + 'px', left: tipX + 'px' }"
    >
      <b>{{ hovered.name }} ({{ hovered.id.slice(0, 2) }})</b
      ><span>{{ display(scores[hovered.id]?.[layer], layer) }}</span>
    </div>
  </section>
</template>
