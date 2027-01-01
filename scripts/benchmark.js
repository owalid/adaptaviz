// The same JS features, integer rounding and scoring rules run here and in the atlas.
import { readFileSync } from 'node:fs'
import { features, scoreFeatures, evaluateV2 } from '../web/src/model.js'
import {
  median,
  ranks,
  spearman,
  profiles,
  selectProfile,
  holdout,
  isTraining,
} from './statistics.js'

const read = (file) => readFileSync(file, 'utf8')
const json = (file) => JSON.parse(read(file + '.json'))
const dataset = (name) => json('web/public/data/' + name)
const table = (file, header) => {
  const [first, ...lines] = read('data/' + file + '.csv')
    .trim()
    .split(/\r?\n/)
  if (first !== header) throw Error('En-tête inattendu ' + file)
  return lines.map((line) => line.split(','))
}
const round = (x, n = 3) => (x == null ? null : Number(x.toFixed(n)))
const depts = Object.fromEntries(
  json('data/departements').map((d) => [d.code, d]),
)
const era = json('data/era5')
const stress = dataset('stress')
const weather = dataset('climate')
const period = 'ssp245-2020-2039'
if (stress.source !== era.source || weather.source !== stress.climate)
  throw Error('Versions climatiques incompatibles')
const crops = dataset('crops')
const quality = new Map(
  table('agreste-quality', 'dep,crop,quality_2025').map(([d, c, q]) => [
    d + c,
    q,
  ]),
)
const observed = table('agreste', 'dep,year,crop,yield_q_ha,area_ha')
const areas = new Map(
  observed
    .filter((r) => r[1] === '2025')
    .map(([d, , crop, , a]) => [d + crop, +a]),
)
function weights(file, vintage) {
  const result = new Map()
  for (const [d, pra, year, c, a] of table(file, 'dep,pra,year,crop,area_ha')) {
    if (
      !depts[d] ||
      !pra.startsWith(d) ||
      !(+a > 0) ||
      !weather.series[period][pra] ||
      year !== vintage
    )
      throw Error('Ligne RPG invalide ' + pra)
    const key = d + c
    if (!result.has(key)) result.set(key, { area: 0, parts: [] })
    const row = result.get(key)
    row.area += +a
    row.parts.push([pra, +a])
  }
  return result
}
const rpg = weights('rpg', '2025')
const anchor = weights('rpg-anchor', '2019')
const anchorAreas = new Map(
  observed
    .filter((r) => r[1] === '2019')
    .map(([d, , crop, , a]) => [d + crop, +a]),
)
const details = [
  'culture;dep;departement;annees;rendement_median_q_ha;v2_era5;v3_era5;v3_thermique;v3_hydrique;ecart_rang_national_pts;v2_cmip6;v3_cmip6;v3_era5_poids_2019;hors_reglage_geographique',
]

const groups = Object.fromEntries(crops.map((c) => [c.id, new Map()]))
const excluded = { surface: 0, quality: 0, missing: 0, ratio: 0 }
for (const [dep, y, crop, q, a] of observed) {
  const key = dep + crop
  const w = rpg.get(key)
  const referenceArea = areas.get(key)
  if (+a < 100) {
    excluded.surface++
    continue
  }
  if (y === '2025' && quality.get(key) !== '1') {
    excluded.quality++
    continue
  }
  if (!w || w.area < 100 || !referenceArea) {
    excluded.missing++
    continue
  }
  if (w.area / referenceArea < 0.5 || w.area / referenceArea > 2) {
    excluded.ratio++
    continue
  }
  const group = groups[crop]
  if (!group.has(dep)) group.set(dep, [])
  if (
    !Number.isFinite(+q) ||
    +q < 0 ||
    !era.series[y] ||
    group.get(dep).some((r) => r.year === +y)
  )
    throw Error('Erreur Agreste ' + key)
  group.get(dep).push({ year: +y, yield: +q })
}

function scores(crop, w, values) {
  const sums = Array(profiles.length * 3 + 1).fill(0)
  for (const [pra, area] of w.parts) {
    const row = values(pra)
    const f = features(crop, row)
    if (!f || f.mild == null) throw Error('Manque le climat de ' + pra)
    sums[0] += area * evaluateV2(crop, row).total
    profiles.forEach((profile, i) => {
      const s = scoreFeatures(f, profile)
      sums[1 + 3 * i] += area * s.total
      sums[2 + 3 * i] += area * s.heat
      sums[3 + 3 * i] += area * s.water
    })
  }
  return sums.map((n) => round(n / w.area, 6))
}
function aggregate(dep, entries) {
  const medians = entries[0].values.map((_, i) =>
    median(entries.map((e) => e.values[i])),
  )
  return {
    dep,
    n: entries.length,
    yield: median(entries.map((e) => e.yield)),
    scores: profiles.map((_, i) => medians[1 + 3 * i]),
    medians,
  }
}
function statistics(
  rows,
  indicators = ['v2', 'both', 'heat', 'water', 'cmip2', 'cmip3', 'generic'],
) {
  const n = rows.length
  if (n < 8) return { n }
  const obs = rows.map((r) => r.yield)
  const metrics = { n }
  for (const key of indicators) {
    const values = rows.map((r) => r[key])
    const rho = round(spearman(values, obs))
    const predicted = ranks(values),
      actual = ranks(obs)
    const errors = predicted.map((v, i) => (100 * (v - actual[i])) / (n - 1))
    const mae = round(errors.reduce((a, b) => a + Math.abs(b), 0) / n, 1)
    metrics[key] = { rho, mae: rho == null ? null : mae }
    if (key === 'both')
      metrics.points = rows
        .map((r, i) => ({
          dep: r.dep,
          n: r.n,
          score: round(r.both, 2),
          previous: round(r.v4 ?? r.v3, 2),
          yield: round(r.yield, 2),
          error: rho == null ? null : round(errors[i], 1),
        }))
        .sort((a, b) => Math.abs(b.error) - Math.abs(a.error))
  }
  // Sensitivity to removing one administrative region. Not a confidence interval.
  const coefficients = [...new Set(rows.map((r) => r.region))]
    .map((region) => {
      const others = rows.filter((r) => r.region !== region)
      if (others.length < 8) return null
      return spearman(
        others.map((r) => r.both),
        others.map((r) => r.yield),
      )
    })
    .filter(Number.isFinite)
  if (coefficients.length >= 3)
    metrics.range = [
      round(Math.min(...coefficients)),
      round(Math.max(...coefficients)),
    ]
  return metrics
}

function analyse(crop) {
  const train = [],
    test = []
  let matches = 0
  for (const [dep, entries] of groups[crop.id]) {
    const region = depts[dep].codeRegion
    const w = rpg.get(dep + crop.id)
    for (const entry of entries)
      entry.values = scores(crop, w, (pra) => era.series[entry.year][pra])
    const early = entries.filter((e) => isTraining(e.year, region))
    if (early.length >= 6) train.push(aggregate(dep, early))
    const late = entries.filter((e) => e.year >= 2020)
    if (late.length >= 4) test.push({ ...aggregate(dep, late), region, late })
    matches += entries.length
  }
  const idx = selectProfile(train)
  const col = 1 + 3 * idx
  const rows = test.map((r) => {
    const proj = scores(crop, rpg.get(r.dep + crop.id), (pra) => [
      ...weather.series[period][pra][0],
      ...stress.series[period][pra],
    ])
    return {
      ...r,
      v2: r.medians[0],
      generic: r.medians[1],
      both: r.medians[col],
      heat: r.medians[col + 1],
      water: r.medians[col + 2],
      cmip2: proj[0],
      cmip3: proj[col],
    }
  })
  // Compare identical departments, excluding constant series for either score.
  const paired = rows
    .filter((r) => r.n >= 5)
    .map((r) =>
      [0, col].map((i) =>
        spearman(
          r.late.map((e) => e.values[i]),
          r.late.map((e) => e.yield),
        ),
      ),
    )
    .filter((pair) => pair.every(Number.isFinite))
  const temporal = Object.fromEntries(
    ['v2', 'both'].map((key, i) => [
      key,
      {
        n: paired.length,
        rho:
          paired.length >= 8
            ? round(median(paired.map((pair) => pair[i])))
            : null,
      },
    ]),
  )
  const national = statistics(rows)
  const spatial = statistics(rows.filter((r) => holdout.has(r.region)))
  for (const r of rows) {
    const key = r.dep + crop.id
    const w = anchor.get(key),
      a = anchorAreas.get(key)
    const historical =
      w?.area >= 100 && a >= 100 && w.area / a >= 0.5 && w.area / a <= 2
        ? median(
            r.late.map(
              (e) => scores(crop, w, (pra) => era.series[e.year][pra])[col],
            ),
          )
        : null
    details.push(
      [
        crop.id,
        r.dep,
        depts[r.dep].nom,
        r.late.map((e) => e.year).join(' '),
        round(r.yield, 3),
        round(r.v2),
        round(r.both),
        round(r.heat),
        round(r.water),
        national.points?.find((p) => p.dep === r.dep)?.error,
        round(r.cmip2),
        round(r.cmip3),
        round(historical),
        holdout.has(r.region) ? 'oui' : 'non',
      ].join(';'),
    )
  }
  return {
    matches,
    trainingRows: train.reduce((n, r) => n + r.n, 0),
    testRows: test.reduce((n, r) => n + r.n, 0),
    train: train.length,
    profile: profiles[idx],
    column: col,
    rows,
    national,
    spatial,
    temporal,
  }
}

function irrigation() {
  const pairs = new Map()
  for (const [d, y, mode, q, a] of table(
    'mais-irrigation',
    'dep,year,irrigation,yield_q_ha,area_ha',
  )) {
    if (+a < 100 || !['2021', '2022'].includes(y)) continue
    if (!pairs.has(d)) pairs.set(d, {})
    pairs.get(d)[y + mode] = +q
  }
  const full = [...pairs.values()].filter(
    (row) => Object.keys(row).length === 4,
  )
  return {
    n: full.length,
    ...Object.fromEntries(
      ['2021', '2022'].map((y) => [
        y,
        round(median(full.map((p) => p[y + 'oui'] - p[y + 'non'])), 1),
      ]),
    ),
  }
}

export {
  read,
  json,
  dataset,
  table,
  round,
  depts,
  era,
  stress,
  weather,
  period,
  crops,
  rpg,
  groups,
  excluded,
  statistics,
  analyse,
  irrigation,
  details as baselineDetails,
}
