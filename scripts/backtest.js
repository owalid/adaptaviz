// V5 uses the exact same SAA and RPG filters as V4, also within each maize group.
import { readFileSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'
import { createHash } from 'node:crypto'
import {
  dataset,
  json,
  groups,
  era,
  depts,
  rpg,
  statistics,
  round,
  crops,
} from './benchmark.js'
import {
  selectProfile,
  median,
  isTraining,
  spearman,
  holdout,
} from './statistics.js'
import { features, evaluate, resolveSite } from '../web/src/model.js'
import {
  dailyWeather,
  standardYear,
  normals,
  dailyScore,
  defaultGroup,
  restrictionsAt,
  simulateDays,
} from '../web/src/daily.js'
const keys = [
  'v4',
  'both',
  'dry',
  'water',
  'dryWater',
  'heat',
  'noExcess',
  'fixed',
  'sup',
  'sou',
]
const annual = [
  'conduite;dep;annee;rendement_q_ha;v4;v5;v5_superficielle;v5_souterraine;v5_sans_exces;v5_floraison_v4',
]
const summary = [
  'culture;conduite;groupe;departements;campagnes;rho_v4;rho_v5;erreur_rang_v4;erreur_rang_v5;rho_sans_exces;rho_calendrier_v4;rho_v5_superficielle;rho_v5_souterraine;rho_thermique;rho_hydrique;rho_pluvial;interannuel_v4;interannuel_v5;min_sans_region;max_sans_region;n_interannuel;n_hors_2022;interannuel_v4_hors_2022;interannuel_v5_hors_2022',
]
const details = [
  'culture;conduite;dep;departement;annees;rendement_median_q_ha;v4;v5;ecart_rang_national_pts;v5_sans_exces;v5_calendrier_v4;v5_superficielle;v5_souterraine;hors_reglage_geographique',
]
const modes = { all: null, oui: 1, non: 0 }
const periods = (years, dep, mode, waterData) =>
  years
    .map((r) => {
      if (mode === 'all') return r
      const y = waterData[dep + r.year]?.find(
        (a) => a[2] === mode && +a[4] >= 100,
      )
      return y ? { ...r, yield: +y[3] } : null
    })
    .filter(Boolean)
function describe(rows, crop, mode, label) {
  const stats = statistics(rows, keys)
  const comparable = rows.filter((r) => r.n >= 5)
  function temporal(excludeYear) {
    const paired = comparable
      .map((r) => {
        const years = r.years.filter((y) => y.year !== excludeYear)
        return ['v4', 'both'].map((key) =>
          spearman(
            years.map((e) => e[key]),
            years.map((e) => e.yield),
          ),
        )
      })
      .filter((pair) => pair.every(Number.isFinite))
    const result = { n: paired.length }
    if (paired.length >= 8)
      for (const [i, key] of ['v4', 'both'].entries())
        result[key] = round(median(paired.map((pair) => pair[i])))
    return result
  }
  stats.temporal = temporal()
  stats.without2022 = temporal(2022)
  if (crop.id === 'mais' && label === 'national') {
    for (const row of rows)
      for (const e of row.years)
        annual.push(
          [
            mode,
            row.dep,
            e.year,
            e.yield,
            ...['v4', 'both', 'sup', 'sou', 'noExcess', 'fixed'].map((key) =>
              round(e[key]),
            ),
          ].join(';'),
        )
    stats.byYear = {}
    for (let year = 2020; year <= 2025; year++) {
      const kept = rows
        .map((r) => r.years.find((e) => e.year === year))
        .filter(Boolean)
      const block = statistics(kept, ['v4', 'both', 'sup', 'sou'])
      stats.byYear[year] = {
        n: kept.length,
        v4: block.v4?.rho,
        v5: block.both?.rho,
        sup: block.sup?.rho,
        sou: block.sou?.rho,
      }
    }
  }
  stats.count = rows.reduce((s, r) => s + r.n, 0)
  summary.push(
    [
      crop.id,
      mode,
      label,
      stats.n,
      stats.count,
      stats.v4?.rho,
      stats.both?.rho,
      stats.v4?.mae,
      stats.both?.mae,
      ...['noExcess', 'fixed', 'sup', 'sou', 'heat', 'water', 'dry'].map(
        (k) => stats[k]?.rho,
      ),
      stats.temporal.v4,
      stats.temporal.both,
      ...(stats.range ?? [null, null]),
      stats.temporal.n,
      stats.without2022.n,
      stats.without2022.v4,
      stats.without2022.both,
    ].join(';'),
  )
  if (label === 'national')
    for (const r of rows)
      details.push(
        [
          crop.id,
          mode,
          r.dep,
          depts[r.dep].nom,
          r.years.map((e) => e.year).join(' '),
          round(r.yield),
          round(r.v4),
          round(r.both),
          stats.points?.find((p) => p.dep === r.dep)?.error,
          ...['noExcess', 'fixed', 'sup', 'sou'].map((k) => round(r[k])),
          holdout.has(r.region) ? 'oui' : 'non',
        ].join(';'),
      )
  return stats
}
function prepared(observations, varieties, rules) {
  const daily = {
    year: 2022,
    rules: rules.series,
    profiles: {},
    departments: {},
  }
  const station = {}
  for (const [dep, meta] of Object.entries(observations.stations)) {
    const rows = [],
      years = []
    station[dep] = {}
    for (let year = 2010; year <= 2025; year++) {
      const raw = observations.series[year][dep]
      if (!raw) continue
      const row = standardYear(raw)
      const w = dailyWeather(row, meta.lat)
      station[dep][year] = w
      if (year < 2020) {
        rows.push(row)
        years.push(year)
      }
    }
    if (rows.length < 6) continue
    const normal = normals(rows)
    if (normal.slice(12).some((n) => !(n > 0)))
      throw Error('Mois de pluie vide ' + dep)
    daily.departments[dep] = {
      normals: normal,
      years,
      rows,
      lat: meta.lat,
      station: meta.name,
      stationId: meta.id,
      group: defaultGroup(
        years.map((year) => station[dep][year]),
        varieties.mais,
      ),
    }
  }
  return { daily, station }
}
export function backtest(previous, sites, waterData, observed) {
  for (const lines of [summary, details, annual]) lines.length = 1
  const observations = JSON.parse(
    gunzipSync(readFileSync('data/daily.json.gz')),
  )
  const rules = json('data/restrictions')
  const varieties = dataset('varietes')
  if (String(rules.guide.sprinkler) !== '7,11,24')
    throw Error('Vérifier le guide des restrictions')
  const { daily, station } = prepared(observations, varieties, rules)
  const data = { ...sites, daily, varieties }
  const results = {}
  for (const item of crops) {
    const old = previous.crops[item.id]
    const crop = {
      ...item,
      profile: old.profile,
      stageProfile: old.stageProfile,
    }
    const defaults = { heatPower: 1, waterPower: 1, wetPower: 1 }
    const candidates = old.stageProfile
      ? [1, 0.5, 2].flatMap((heatPower) =>
          [1, 0.5, 1.5].flatMap((waterPower) =>
            [1, 0.5, 2].map((wetPower) => ({
              heatPower,
              waterPower,
              wetPower,
            })),
          ),
        )
      : [defaults]
    const trainingMode = crop.id === 'mais' ? 'oui' : 'all'
    function sample(dep, entry, mode, train) {
      const w = station[dep][entry.year]
      const weight = rpg.get(dep + crop.id)
      const scores = candidates.map(() => 0)
      const stats = Object.fromEntries(keys.map((k) => [k, 0]))
      for (const [id, area] of weight.parts) {
        const share = modes[mode]
        const options = { regime: 'survey' }
        const oldSite = resolveSite(crop, id, sites, options)
        const site = resolveSite(crop, id, data, options)
        if (share != null) site.share = oldSite.share = share
        const monthly = era.series[entry.year][id]
        const base = features(crop, monthly)
        const f = simulateDays(w, site)
        const points = (s) => area * Math.round(100 * s)
        if (train) {
          for (let index = 0; index < candidates.length; index++)
            scores[index] += points(
              dailyScore(f, site, base, crop, candidates[index]).both,
            )
          continue
        }
        const profile = site.daily.profile
        const score = (features, share = site.share, wet = true) =>
          dailyScore(features, site, base, crop, profile, share, wet)
        const s = score(f)
        const dry = score(f, 0)
        stats.v4 +=
          area *
          evaluate(
            crop,
            monthly.concat(observed.series[entry.year][id]),
            'both',
            oldSite,
          ).total
        stats.both += points(s.both)
        stats.heat += points(s.heat)
        stats.water += points(s.water)
        stats.dry += points(dry.both)
        stats.dryWater += points(dry.water)
        stats.noExcess += points(score(f, site.share, false).both)
        // Keep the maize thermal and drought rules, replace only the flowering date.
        let fixed = s
        if (site.daily.variety) {
          const season = {
            ...f.season,
            day: site.season.day,
            begin: site.season.begin,
            end: site.season.end,
          }
          fixed = score(simulateDays(w, site, season))
        }
        stats.fixed += points(fixed.both)
        for (const resource of ['SUP', 'SOU']) {
          const intervals = rules.series[entry.year]?.[id]?.[resource]
          if (!intervals)
            throw Error('Restriction inconnue ' + id + ' ' + entry.year)
          const limited =
            site.share && intervals.length
              ? score(
                  simulateDays(
                    w,
                    {
                      ...site,
                      daily: {
                        ...site.daily,
                        limits: restrictionsAt(intervals, entry.year),
                      },
                    },
                    f.season,
                  ),
                )
              : s
          stats[resource.toLowerCase()] += points(limited.both)
        }
      }
      if (train) return scores.map((n) => round(n / weight.area, 6))
      return {
        year: entry.year,
        yield: entry.yield,
        ...Object.fromEntries(
          keys.map((k) => [k, round(stats[k] / weight.area, 6)]),
        ),
      }
    }
    const train = []
    const usable = Array.from(groups[crop.id])
      .filter(([dep]) => daily.departments[dep])
      .map(([dep, items]) => [dep, items.filter((r) => station[dep][r.year])])
    if (old.stageProfile)
      for (const [dep, years] of usable) {
        const early = periods(
          years.filter((r) => isTraining(r.year, depts[dep].codeRegion)),
          dep,
          trainingMode,
          waterData,
        )
        if (early.length < 6) continue
        const rows = early.map((r) => sample(dep, r, trainingMode, true))
        train.push({
          yield: median(early.map((r) => r.yield)),
          scores: candidates.map((_, i) => median(rows.map((r) => r[i]))),
        })
      }
    const profile = (daily.profiles[crop.id] = candidates[selectProfile(train)])
    const modesToTest = crop.id === 'mais' ? ['all', 'oui', 'non'] : ['all']
    const result = { profile, train: train.length, trainingMode }
    for (const mode of modesToTest) {
      const rows = []
      for (const [dep, entries] of usable) {
        const late = periods(
          entries.filter((e) => e.year >= 2020),
          dep,
          mode,
          waterData,
        )
        if (late.length < 4) continue
        const years = late.map((e) => sample(dep, e, mode, false))
        const medians = Object.fromEntries(
          [...keys, 'yield'].map((k) => [k, median(years.map((y) => y[k]))]),
        )
        rows.push({
          dep,
          region: depts[dep].codeRegion,
          n: years.length,
          years,
          ...medians,
        })
      }
      result[mode] = {
        national: describe(rows, crop, mode, 'national'),
        spatial: describe(
          rows.filter((r) => holdout.has(r.region)),
          crop,
          mode,
          'spatial',
        ),
      }
    }
    results[crop.id] = result
  }
  const version = createHash('sha256')
    .update(
      JSON.stringify([
        previous.version,
        observations.source,
        rules.source,
        daily,
        varieties,
        results,
      ]),
    )
    .digest('hex')
  console.log(
    'V5 ·',
    Object.keys(daily.departments).length,
    'départements météo ·',
    details.length - 1,
    'comparaisons avec sous-groupes.',
  )
  return [
    ['web/public/data/days.json', JSON.stringify({ ...daily, version })],
    [
      'web/public/data/backtest.json',
      JSON.stringify({ results, version, v4: previous.version }),
    ],
    ['docs/mais-campagnes.csv', annual.join('\n') + '\n'],
    ['docs/validation.csv', summary.join('\n') + '\n'],
    ['docs/erreurs-departements.csv', details.join('\n') + '\n'],
  ]
}
