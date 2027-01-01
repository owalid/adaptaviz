import { backtest } from './backtest.js'
// Rebuild the V3 comparator first. Both versions use identical yield rows and weights.
import { writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { features, resolveSite, scoreStage } from '../web/src/model.js'
import { focus, stageFeatures } from '../web/src/agronomy.js'
import {
  isTraining,
  holdout,
  median,
  selectProfile,
  spearman,
} from './statistics.js'
import {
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
  baselineDetails,
} from './benchmark.js'

const extremes = dataset('extremes'),
  observed = json('data/extremes-era5')
if (!extremes.source || extremes.source !== observed.source)
  throw Error('Chaleur incompatible')
const maize = table('mais-irrigation', 'dep,year,irrigation,yield_q_ha,area_ha')
const waterData = Object.groupBy(maize, ([d, y]) => d + y)
function historicalShare(dep) {
  const fractions = []
  for (let year = 2010; year <= 2019; year++) {
    const pair = waterData[dep + year]
    if (!pair) continue
    const total = pair.reduce((s, r) => s + Number(r[4]), 0)
    if (total >= 100)
      fractions.push(
        (100 * Number(pair.find((r) => r[2] === 'oui')?.[4] ?? 0)) / total,
      )
  }
  return fractions.length >= 6 ? round(median(fractions), 2) : null
}
const maizeShares = Object.fromEntries(
  Object.keys(depts).map((dep) => [dep, historicalShare(dep)]),
)
const sites = {
  soils: dataset('soils'),
  cereobs: dataset('cereobs'),
  irrigation: dataset('irrigation'),
  maizeShares,
}
const candidates = [1, 0.5, 2].flatMap((heatPower) =>
  [1, 0.5, 1.5].map((waterPower) => ({ heatPower, waterPower })),
)
const details = [
  'culture;dep;departement;annees;rendement_median_q_ha;v3_era5;v4_era5;v4_thermique;v4_hydrique;ecart_rang_national_pts;v3_cmip6;v4_cmip6;v4_pluvial;v4_sans_stock;v4_dates_fixes;hors_reglage_geographique',
]
const modes = [
  'both',
  'heat',
  'water',
  'dry',
  'dryWater',
  'noStock',
  'fixed',
  'irrigated',
]
function simulate(crop, dep, year, previous, training) {
  const w = rpg.get(dep + crop.id)
  const variants = focus[crop.id] ? candidates : [candidates[0]]
  const sums = variants.map(() =>
    Object.fromEntries(modes.map((key) => [key, 0])),
  )
  for (const [id, area] of w.parts) {
    const series = year
      ? era.series[year][id]
      : weather.series[period][id][0].concat(stress.series[period][id])
    const values = series.concat(
      year ? observed.series[year][id] : extremes.series[period][id],
    )
    const site = resolveSite(crop, id, sites, { regime: 'survey' })
    const base = features(crop, series)
    const f = stageFeatures(crop, values, base, site)
    if (!f) throw Error('Données V4 manquantes ' + id)
    const noStock = training
      ? null
      : stageFeatures(crop, values, base, { ...site, capacity: 0 })
    const fixed =
      !training && site.season.observed
        ? stageFeatures(
            crop,
            values,
            base,
            resolveSite(
              crop,
              id,
              { ...sites, cereobs: { crops: {} } },
              { regime: 'survey' },
            ),
          )
        : f
    variants.forEach((params, i) => {
      const score = (stage) => scoreStage(stage, previous, params)
      const s = score(f)
      const totals = sums[i]
      totals.both += area * s.total
      if (training) return
      totals.heat += area * s.heat
      totals.water += area * s.water
      const dry = score({ ...f, site: { ...site, share: 0 } })
      totals.dry += area * dry.total
      totals.dryWater += area * dry.water
      totals.noStock += area * score(noStock).total
      totals.fixed += area * score(fixed).total
      if (crop.id === 'mais')
        totals.irrigated +=
          area * score({ ...f, site: { ...site, share: 1 } }).total
    })
  }
  return sums.map((sum) =>
    Object.fromEntries(modes.map((k) => [k, round(sum[k] / w.area, 6)])),
  )
}

function train(crop, previous) {
  if (!focus[crop.id]) return 0
  const rows = []
  for (const [dep, entries] of groups[crop.id]) {
    const early = entries.filter((e) =>
      isTraining(e.year, depts[dep].codeRegion),
    )
    if (early.length < 6) continue
    const values = early.map((e) => simulate(crop, dep, e.year, previous, true))
    rows.push({
      yield: median(early.map((e) => e.yield)),
      scores: candidates.map((_, i) => median(values.map((v) => v[i].both))),
    })
  }
  return selectProfile(rows)
}
function byManagement(rows) {
  const result = {}
  for (const [label, mode] of [
    ['non', 'dry'],
    ['oui', 'irrigated'],
  ]) {
    const sample = []
    for (const r of rows) {
      const campaigns = r.late
        .map((e) => ({
          e,
          y: waterData[r.dep + e.year]?.find(
            (a) => a[2] === label && +a[4] >= 100,
          ),
        }))
        .filter((a) => a.y)
      if (campaigns.length < 4) continue
      sample.push({
        yield: median(campaigns.map((a) => +a.y[3])),
        v3: median(campaigns.map((a) => a.e.v3)),
        v4: median(campaigns.map((a) => a.e.v4[mode])),
      })
    }
    result[label] = statistics(sample, ['v3', 'v4'])
  }
  return result
}
function compare(crop) {
  const baseline = analyse(crop)
  const index = train(crop, baseline.profile)
  const rows = baseline.rows.map((r) => {
    const late = r.late.map((e) => ({
      ...e,
      v3: e.values[baseline.column],
      v4: simulate(crop, r.dep, e.year, baseline.profile, false)[index],
    }))
    const projected = simulate(crop, r.dep, null, baseline.profile, false)[
      index
    ]
    const values = Object.fromEntries(
      modes.map((k) => [k, median(late.map((e) => e.v4[k]))]),
    )
    return { ...r, late, v3: r.both, cmip4: projected.both, ...values }
  })
  const paired = rows
    .filter((r) => r.n >= 5)
    .map((r) =>
      [(e) => e.v3, (e) => e.v4.both].map((fn) =>
        spearman(
          r.late.map(fn),
          r.late.map((e) => e.yield),
        ),
      ),
    )
    .filter((pair) => pair.every(Number.isFinite))
  const temporal = Object.fromEntries(
    ['v3', 'both'].map((key, i) => [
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
  const keys = [
    'v3',
    'both',
    'heat',
    'water',
    'cmip3',
    'cmip4',
    'dry',
    'dryWater',
    'noStock',
    'fixed',
  ]
  const national = statistics(rows, keys)
  const spatial = statistics(
    rows.filter((r) => holdout.has(r.region)),
    keys,
  )
  for (const r of rows) {
    details.push(
      [
        crop.id,
        r.dep,
        depts[r.dep].nom,
        r.late.map((e) => e.year).join(' '),
        ...[
          r.yield,
          r.v3,
          r.both,
          r.heat,
          r.water,
          national.points?.find((p) => p.dep === r.dep)?.error,
          r.cmip3,
          r.cmip4,
          r.dry,
          r.noStock,
          r.fixed,
        ].map((x) => round(x)),
        holdout.has(r.region) ? 'oui' : 'non',
      ].join(';'),
    )
  }
  const { matches, train: n, trainingRows, testRows, profile } = baseline
  return {
    matches,
    train: n,
    trainingRows,
    testRows,
    profile,
    stageProfile: focus[crop.id] ? candidates[index] : null,
    national,
    spatial,
    temporal,
    management: crop.id === 'mais' ? byManagement(rows) : undefined,
    baseline,
  }
}
const summary = [
  'culture;appariements;observations_reglage;observations_test;departements_reglage;exposant_chaleur;exposant_eau;groupe;departements;rho_v3;rho_v4;erreur_rang_v3;erreur_rang_v4;rho_thermique;rho_hydrique;rho_cmip6_v3;rho_cmip6_v4;rho_interannuel_v3_national;rho_interannuel_v4_national;rho_pluvial;rho_sans_stock;rho_dates_fixes;rho_min_sans_region;rho_max_sans_region',
]
const v3Summary = [
  'culture;appariements;observations_reglage;observations_test;departements_reglage;exposant;poids_eau;groupe;departements;rho_v2;rho_v3;erreur_rang_v2;erreur_rang_v3;rho_thermique;rho_hydrique;rho_cmip6_v2;rho_cmip6_v3;rho_interannuel_v2_national;rho_interannuel_v3_national;rho_v3_generique;rho_min_sans_region;rho_max_sans_region',
]
const results = {}
for (const crop of crops) {
  const { baseline, ...r } = compare(crop)
  results[crop.id] = r
  for (const group of ['national', 'spatial']) {
    const old = baseline[group]
    v3Summary.push(
      [
        crop.id,
        r.matches,
        r.trainingRows,
        r.testRows,
        r.train,
        r.profile.exponent,
        r.profile.weight,
        group,
        old.n,
        old.v2?.rho,
        old.both?.rho,
        old.v2?.mae,
        old.both?.mae,
        old.heat?.rho,
        old.water?.rho,
        old.cmip2?.rho,
        old.cmip3?.rho,
        ...(group === 'national'
          ? [baseline.temporal.v2.rho, baseline.temporal.both.rho]
          : ['', '']),
        old.generic?.rho,
        old.range?.[0],
        old.range?.[1],
      ].join(';'),
    )
    const m = r[group]
    summary.push(
      [
        crop.id,
        r.matches,
        r.trainingRows,
        r.testRows,
        r.train,
        r.stageProfile?.heatPower,
        r.stageProfile?.waterPower,
        group,
        m.n,
        m.v3?.rho,
        m.both?.rho,
        m.v3?.mae,
        m.both?.mae,
        m.heat?.rho,
        m.water?.rho,
        m.cmip3?.rho,
        m.cmip4?.rho,
        ...(group === 'national'
          ? [r.temporal.v3.rho, r.temporal.both.rho]
          : ['', '']),
        m.dry?.rho,
        m.noStock?.rho,
        m.fixed?.rho,
        m.range?.[0],
        m.range?.[1],
      ].join(';'),
    )
  }
}
const report = {
  source: stress.source,
  extremes: extremes.source,
  departments: Object.fromEntries(
    Object.values(depts).map((d) => [d.code, d.nom]),
  ),
  excluded,
  maizeShares,
  irrigation: irrigation(),
  crops: results,
}
report.version = createHash('sha256')
  .update(JSON.stringify([report, sites]))
  .digest('hex')
for (const [path, data] of [
  ['web/public/data/validation.json', JSON.stringify(report)],
  ...backtest(report, sites, waterData, observed),
  ['docs/erreurs-departements-v4.csv', details.join('\n') + '\n'],
  ['docs/validation-v3.csv', v3Summary.join('\n') + '\n'],
  ['docs/erreurs-departements-v3.csv', baselineDetails.join('\n') + '\n'],
  ['docs/validation-v4.csv', summary.join('\n') + '\n'],
]) {
  if (process.argv.includes('--check')) {
    if (read(path) !== data) throw Error('Rapport périmé ' + path)
  } else writeFileSync(path, data)
}
console.log(
  'V3/V4 :',
  details.length - 1,
  'couples culture et département, hors années de réglage',
)
