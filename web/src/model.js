import { attachDays, evaluateDays } from './daily.js'
import { responses, stageFeatures, siteFor } from './agronomy.js'
export const scenarios = [
  { id: 'ssp126', name: 'Émissions faibles', label: 'SSP1-2.6' },
  { id: 'ssp245', name: 'Émissions intermédiaires', label: 'SSP2-4.5' },
  { id: 'ssp585', name: 'Émissions très élevées', label: 'SSP5-8.5' },
]
export const horizons = {
  2030: '2020-2039',
  2050: '2040-2059',
  2070: '2060-2079',
  2090: '2080-2099',
}
export const months = [
  'Janvier',
  'Février',
  'Mars',
  'Avril',
  'Mai',
  'Juin',
  'Juillet',
  'Août',
  'Septembre',
  'Octobre',
  'Novembre',
  'Décembre',
]
export const layers = {
  total: 'Compatibilité climatique',
  change: 'Évolution de l’indice',
  baseline: 'Référence 1995–2014',
  heat: 'Indice thermique',
  water: 'Indice hydrique',
  ru: 'Réserve utile (mm)',
  deficit: 'Déficit résiduel (mm)',
  excess: 'Excédent pluvial (mm)',
  lossDays: 'Restriction (jours équivalents)',
}
export function normalize(value) {
  return value
    .trim()
    .toLowerCase()
    .replaceAll('œ', 'oe')
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .replace(/[-’']/g, ' ')
}
export const number = (n, decimals = 0) =>
  n.toLocaleString('fr-FR', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })
export const sign = (n) => (n > 0 ? '+' : '') + n
export const periodLabel = (value) => value.replace('-', '–')
export const reference = 'historical-1995-2014'

export function affinity(x, [lower, min, max, upper]) {
  if (x <= lower || x >= upper) return 0
  if (x < min) return (x - lower) / (min - lower)
  if (x > max) return (upper - x) / (upper - max)
  return 1
}

export const stressModes = {
  both: 'Stress thermique et hydrique',
  heat: 'Stress thermique seul',
  water: 'Stress hydrique seul',
}
export const defaults = { exponent: 1, weight: 0.5 }

// Approximate sensitive periods for metropolitan France, indexed from January.
export function windowStart(id) {
  if (
    [
      'ble-dur',
      'ble-tendre',
      'ble-compact',
      'orge',
      'seigle',
      'avoine',
      'colza',
      'pois',
      'feve',
      'lin',
      'epinard',
    ].includes(id)
  )
    return 3
  if (
    [
      'mais',
      'sorgho',
      'riz',
      'soja',
      'tournesol',
      'haricot',
      'sarrasin',
      'tomate',
      'basilic',
    ].includes(id)
  )
    return 5
  return 4
}

// Historical V2 features shared with the retrospective benchmark.
export function features(crop, values) {
  if (
    !Array.isArray(values) ||
    ![24, 60].includes(values.length) ||
    !values.every(Number.isFinite)
  )
    return null
  const { months: count } = crop
  const deficits = values
    .slice(0, 12)
    .map((t) => (1 - affinity(t / 100, crop.temp)) ** 2)
  let loss = Infinity,
    start = 0
  for (let i = 0; i < 12; i++) {
    let sum = 0
    for (let j = 0; j < count; j++) sum += deficits[(i + j) % 12]
    if (sum < loss) {
      loss = sum
      start = i
    }
  }
  const thermal = 1 - Math.sqrt(loss / count)
  const rain = values.slice(12, 24).reduce((s, v) => s + v, 0) / 100
  const annual = affinity(rain, crop.rain)
  const temp = values.slice(0, 12).reduce((s, v) => s + v, 0) / 1200
  const base = { thermal, annual, temp, rain, start }
  if (values.length === 24) return base
  const first = windowStart(crop.id)
  let hot = 0,
    frost = 0,
    et0 = 0,
    deficit = 0,
    seasonalRain = 0,
    days = 0
  for (let m = first; m < first + 3; m++) {
    const p = values[m + 12] / 100,
      demand = values[m + 24] / 100
    days += [30, 31, 30, 31, 31][m - 3]
    hot += values[m + 36] / 100
    frost += values[m + 48] / 100
    seasonalRain += p
    et0 += demand
    deficit += Math.max(0, demand - p)
  }
  const coverage = et0 > 0 ? Math.max(0, 1 - deficit / et0) : 1
  const mild = Math.max(0, 1 - (hot + frost) / days)
  return {
    ...base,
    first,
    hot,
    frost,
    et0,
    deficit,
    seasonalRain,
    coverage,
    mild,
  }
}

export function scoreFeatures(f, profile = defaults, mode = 'both') {
  const { weight, exponent } = profile
  const heat = f.thermal * f.mild ** exponent
  const water = (1 - weight) * f.annual + weight * f.coverage
  return points(heat, water, mode)
}

function points(heat, water, mode) {
  const combined = heat * water
  return {
    heat: Math.round(100 * heat),
    water: Math.round(100 * water),
    total: Math.round(
      100 * (mode === 'heat' ? heat : mode === 'water' ? water : combined),
    ),
  }
}

export function evaluateV2(crop, values) {
  const f = features(crop, values)
  return f && { ...f, ...points(f.thermal, f.annual, 'both') }
}

export function scoreStage(f, legacy, profile, mode = 'both') {
  const { heat, water, deficit, coverage, supplemental } = responses(
    f,
    legacy,
    profile,
  )
  return { ...points(heat, water, mode), deficit, coverage, supplemental }
}

export function evaluate(crop, values, mode = 'both', site) {
  if (values?.length !== (site ? 84 : 60) || !Object.hasOwn(stressModes, mode))
    return null
  const f = features(crop, site ? values.slice(0, 60) : values)
  if (!f) return null
  if (!site) return { ...f, ...scoreFeatures(f, crop.profile, mode), mode }
  if (site.daily) return evaluateDays(crop, values, f, site, mode)
  const stage = stageFeatures(crop, values, f, site)
  if (!stage) return null
  return {
    ...stage,
    ru: site.ru,
    ...scoreStage(stage, crop.profile ?? defaults, crop.stageProfile, mode),
    mode,
  }
}

export function resolveSite(crop, id, data, water) {
  return attachDays(
    siteFor(crop, id, data, windowStart(crop.id), water),
    crop,
    id,
    data,
    water,
  )
}

export function projection(crop, base, future, mode = 'both', site) {
  const before = evaluate(crop, base?.[0], mode, site)
  const after = evaluate(crop, future?.[0], mode, site)
  if (!after) return null
  return {
    ...after,
    before,
    baseline: before?.total ?? null,
    change: before ? after.total - before.total : null,
  }
}

// Only medians have supporting stress variables. Never manufacture P10 or P90.
export function enrich(weather, stress, crops, validation, extremes) {
  if (
    !stress?.source ||
    stress.climate !== weather.source ||
    validation.source !== stress.source ||
    (extremes && validation.extremes !== extremes.source)
  )
    throw Error('Versions des données incompatibles')
  for (const [key, zones] of Object.entries(weather.series)) {
    for (const [id, row] of Object.entries(zones)) {
      const extra = stress.series[key]?.[id]
      if (row[0].length !== 24 || extra?.length !== 36)
        throw Error('Données de stress incomplètes')
      const hot = extremes?.series[key]?.[id]
      if (extremes && hot?.length !== 24) throw Error('Chaleur incomplète')
      row[0] = row[0].concat(extra, hot ?? [])
    }
  }
  for (const crop of crops) {
    crop.profile = validation.crops[crop.id]?.profile ?? defaults
    crop.stageProfile = validation.crops[crop.id]?.stageProfile
  }
}

const absolute = {
  thresholds: [20, 40, 60, 75, 90],
  colors: ['#dc7657', '#f2a66b', '#f4d686', '#bcda8c', '#65b583', '#238364'],
  labels: [
    'Très faible',
    'Faible',
    'Modérée',
    'Assez élevée',
    'Élevée',
    'Très élevée',
  ],
}
const delta = {
  thresholds: [-15, -5, -1, 2, 6, 16],
  colors: [
    '#af4943',
    '#e38455',
    '#f5c087',
    '#f5efcc',
    '#a4d49b',
    '#50ac8b',
    '#177960',
  ],
}
const depths = {
  ru: {
    thresholds: [60, 100, 140, 180, 220],
    colors: ['#ebd3a7', '#d3c897', '#9bcdbb', '#62afa8', '#358689', '#155966'],
  },
  excess: {
    thresholds: [5, 15, 30, 60, 100],
    colors: ['#eff1db', '#d6e5bc', '#a3d8c6', '#62b9b7', '#2882a3', '#215474'],
  },
  lossDays: {
    thresholds: [1, 5, 10, 20, 40],
    colors: ['#eef1d9', '#e0e7b6', '#f4d690', '#eb9d58', '#bf5d3b', '#8b363a'],
  },
  deficit: {
    thresholds: [15, 40, 80, 120, 180],
    colors: ['#afe3d6', '#d7e2bb', '#f9d690', '#f5a85e', '#e57650', '#ac443d'],
  },
}
export function scale(layer) {
  if (Object.hasOwn(depths, layer)) return depths[layer]
  return layer === 'change' ? delta : absolute
}
export function level(value, layer) {
  if (!Number.isFinite(value)) return -1
  return scale(layer).thresholds.filter((t) => value >= t).length
}
export function color(value, layer) {
  return scale(layer).colors[level(value, layer)] ?? '#bec6c4'
}
export function describe(value) {
  return absolute.labels[level(value)] ?? 'Indisponible'
}
export function display(value, layer) {
  if (!Number.isFinite(value)) return 'Sans données'
  if (layer === 'lossDays') return number(value, 1) + ' j'
  if (Object.hasOwn(depths, layer))
    return number(value, layer === 'ru' ? 0 : 1) + ' mm'
  return layer === 'change' ? sign(value) + ' pts' : value + '/100'
}

export function parsePh(input) {
  const text = input.trim().replace(',', '.')
  if (!text) return null
  return /^\d{1,2}(\.\d+)?$/.test(text) && Number(text) <= 14
    ? Number(text)
    : NaN
}
export function phMatch(range, ph) {
  if (!range) return 'pH non documenté'
  const [low, a, b, high] = range
  if (ph < low || ph > high) return 'Hors tolérance de pH'
  if (ph >= a && ph <= b) return 'pH optimal'
  return 'pH toléré'
}

// A saturated index cannot meaningfully order the affected regions.
export function distribution(scores) {
  let zero = 0,
    full = 0,
    count = 0
  for (const item of scores) {
    if (!Number.isFinite(item?.total)) continue
    count++
    if (item.total === 0) zero++
    if (item.total === 100) full++
  }
  const extreme = zero >= full ? 0 : 100
  const affected = Math.max(zero, full)
  return {
    zero,
    full,
    count,
    extreme,
    affected,
    saturated: count > 0 && affected * 2 >= count,
  }
}

export function evidenceLabel(test, mode, site) {
  if (
    site?.daily?.customCalendar ||
    (mode !== 'heat' &&
      (site?.customRu ||
        site?.regime === 'custom' ||
        (site?.daily?.source && site.daily.source !== 'none') ||
        site?.daily?.excess === false))
  )
    return 'Simulation personnalisée'
  const dryKey = { both: 'dry', water: 'dryWater', heat: 'heat' }
  const rho = test[site?.requested === 'dry' ? dryKey[mode] : mode]?.rho
  if (rho == null) return 'Rendements non évalués'
  if (test.n < 15) return 'Peu de départements testés'
  if (rho < 0) return 'Corrélation négative'
  if (rho < 0.3) return 'Faible lien aux rendements'
  return 'Test de référence · ' + test.n + ' dép.'
}
