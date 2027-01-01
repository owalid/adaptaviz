<script setup>
import { computed, ref, shallowRef, nextTick } from 'vue'
import {
  Search,
  LocateFixed,
  MapPin,
  Map as MapIcon,
  X,
  LoaderCircle,
} from '@lucide/vue'
import { normalize } from './model'
import { locate } from './geography'
const props = defineProps({ regions: Array })
const emit = defineEmits(['place'])
const query = ref(''),
  active = ref(0),
  open = ref(false),
  input = ref(),
  panel = ref()
const communes = shallowRef([]),
  loading = ref(false),
  error = ref(''),
  finding = ref(false)
const zones = props.regions.map((r) => ({
  name: r.name,
  key: normalize(r.name),
  code: r.id,
  id: r.id,
  point: r.point,
  zone: true,
}))
async function load() {
  if (loading.value || communes.value.length) return
  loading.value = true
  error.value = ''
  try {
    const response = await fetch('/data/communes.json')
    if (!response.ok) throw Error()
    communes.value = (await response.json()).map(([code, name, id, x, y]) => ({
      name,
      key: normalize(name),
      code,
      id,
      point: [x, y],
    }))
  } catch {
    error.value = 'Communes indisponibles. Essayez un nom de région agricole.'
  } finally {
    loading.value = false
  }
}
const results = computed(() => {
  const k = normalize(query.value)
  if (!k) return []
  const exact = [],
    prefix = [],
    others = []
  for (const list of [zones, communes.value])
    for (const item of list) {
      if (item.key === k || item.code.toLowerCase() === k) exact.push(item)
      else if (item.key.startsWith(k) || item.code.toLowerCase().startsWith(k))
        prefix.push(item)
      else if (k.length >= 3 && item.key.includes(k)) others.push(item)
    }
  const matches = [...exact, ...prefix, ...others].slice(0, 8)
  const ll = query.value.match(
    /^\s*(-?\d+(?:\.\d+)?)\s*[,; ]\s*(-?\d+(?:\.\d+)?)\s*$/,
  )
  if (ll && Number(ll[1]) >= 41 && Number(ll[1]) <= 52) {
    const point = [+ll[2], +ll[1]]
    const region = locate(props.regions, point)
    return [
      {
        name: region?.name || 'Coordonnées hors zone',
        id: region?.id,
        point,
        code: 'GPS',
      },
    ]
  }
  return matches
})
function close() {
  query.value = ''
  open.value = false
  active.value = 0
  error.value = ''
  input.value?.blur()
}
function select(item) {
  if (!item) return
  if (!item.id) {
    error.value =
      'Point sans région agricole. Essayez des coordonnées voisines.'
    return
  }
  emit('place', item)
  close()
}
function move(delta) {
  if (!results.value.length) return
  active.value =
    (active.value + delta + results.value.length) % results.value.length
  nextTick(() =>
    document
      .getElementById('place-' + active.value)
      ?.scrollIntoView({ block: 'nearest' }),
  )
}
function geolocate() {
  open.value = true
  finding.value = true
  const fail = () => {
    finding.value = false
    error.value =
      'Position indisponible. Recherchez une commune ou saisissez latitude, longitude.'
  }
  if (!navigator.geolocation) return fail()
  navigator.geolocation.getCurrentPosition(
    ({ coords }) => {
      finding.value = false
      const point = [coords.longitude, coords.latitude]
      const region = locate(props.regions, point)
      select({ name: region?.name, point, id: region?.id, code: 'GPS' })
    },
    fail,
    { timeout: 10000 },
  )
}
</script>
<template>
  <div
    ref="panel"
    class="place-search"
    @focusout="
      (e) => {
        if (!panel.contains(e.relatedTarget)) open = false
      }
    "
    @keydown.esc="close"
  >
    <div class="search-input floating">
      <Search :size="20" />
      <input
        ref="input"
        v-model="query"
        type="text"
        role="combobox"
        autocomplete="off"
        placeholder="Lieu ou coordonnées…"
        aria-label="Commune, région agricole ou latitude, longitude"
        aria-controls="places"
        :aria-expanded="open"
        :aria-activedescendant="
          open && results.length ? 'place-' + active : undefined
        "
        @focus="
          () => {
            open = true
            load()
          }
        "
        @input="
          () => {
            open = true
            active = 0
            error = ''
          }
        "
        @keydown.down.prevent="move(1)"
        @keydown.up.prevent="move(-1)"
        @keydown.enter.prevent="select(results[active])"
      />
      <button v-if="query" aria-label="Effacer" @click="close"><X /></button>
      <button
        v-else
        class="target"
        aria-label="Utiliser ma position"
        title="Utiliser ma position"
        @click="geolocate"
      >
        <LoaderCircle v-if="finding" class="spin" /><LocateFixed v-else />
      </button>
    </div>
    <div v-if="open" class="search-results floating">
      <p v-if="error" role="alert">{{ error }}</p>
      <p v-else-if="!query">
        Saisissez un nom, un code INSEE ou des coordonnées, par exemple 48.45,
        1.48.
      </p>
      <p v-else-if="!results.length" role="status">
        {{
          loading
            ? 'Chargement des communes…'
            : 'Aucun résultat en France métropolitaine.'
        }}
      </p>
      <div id="places" role="listbox" aria-label="Lieux">
        <button
          v-for="(r, i) in results"
          :id="'place-' + i"
          :key="r.code + r.name"
          role="option"
          :aria-selected="active === i"
          tabindex="-1"
          @mousedown.prevent
          @click="select(r)"
        >
          <component :is="r.zone ? MapIcon : MapPin" :size="17" />
          <span
            >{{ r.name }} <small>{{ r.code }}</small></span
          ><small>{{
            !r.id
              ? 'Hors zone'
              : r.zone
                ? 'Région agricole'
                : r.code === 'GPS'
                  ? 'Point'
                  : 'Commune'
          }}</small>
        </button>
      </div>
    </div>
  </div>
</template>
