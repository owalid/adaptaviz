// A common 365-day calendar is shared by the station series and VigiEau.
import { monthLengths, withdraw } from './agronomy.js'
const month = monthLengths.flatMap((n, i) => Array(n).fill(i))
const clamp = (x) => Math.max(0, Math.min(1, x))
const mean = (values) => values.reduce((s, n) => s + n, 0) / values.length
const radiationByLat = new Map()
function radiation(latitude) {
  if (!radiationByLat.has(latitude)) {
    const phi = (latitude * Math.PI) / 180
    radiationByLat.set(
      latitude,
      Float64Array.from(month, (_, i) => {
        const theta = (2 * Math.PI * (i + 1)) / 365
        const declination = 0.409 * Math.sin(theta - 1.39)
        const sunset = Math.acos(-Math.tan(phi) * Math.tan(declination))
        return (
          ((24 * 60) / Math.PI) *
          0.082 *
          (1 + 0.033 * Math.cos(theta)) *
          (sunset * Math.sin(phi) * Math.sin(declination) +
            Math.cos(phi) * Math.cos(declination) * Math.sin(sunset))
        )
      }),
    )
  }
  return radiationByLat.get(latitude)
}

// Inputs in tenths of °C and mm. Fold 29 February into 28 February.
export function standardYear(row) {
  const n = row.length / 3
  if (![365, 366].includes(n) || !row.every(Number.isFinite))
    throw Error('Série journalière incomplète')
  const out = []
  for (let block = 0; block < 3; block++) {
    const a = row.slice(block * n, block * n + n)
    if (n === 366) {
      a[58] = block === 2 ? a[58] + a[59] : (a[58] + a[59]) / 2
      a.splice(59, 1)
    }
    out.push(...a)
  }
  for (let i = 0; i < 365; i++)
    if (out[i] > out[i + 365] || out[i + 730] < 0)
      throw Error('Observation journalière invalide')
  return out
}
export function dailyWeather(row, lat, adjustment) {
  const ra = radiation(lat)
  const out = new Float64Array(4 * 365)
  for (let i = 0; i < 365; i++) {
    const m = month[i]
    const dt = adjustment ? adjustment[m] : 0
    const tn = (out[i] = row[i] / 10 + dt)
    const tx = (out[i + 365] = row[i + 365] / 10 + dt)
    out[i + 730] = (row[i + 730] / 10) * (adjustment ? adjustment[m + 12] : 1)
    out[i + 1095] = Math.max(
      0,
      0.0023 * ((tn + tx) / 2 + 17.8) * Math.sqrt(tx - tn) * 0.408 * ra[i],
    )
  }
  return out
}
export function normals(rows) {
  const sums = Array(24).fill(0)
  for (const row of rows)
    for (let i = 0; i < 365; i++) {
      const m = month[i]
      sums[m] += (row[i] + row[i + 365]) / 20
      sums[m + 12] += row[i + 730] / 10
    }
  return sums.map((x, i) => x / rows.length / (i < 12 ? monthLengths[i] : 1))
}
export function projectDays(series, values) {
  const adjustment = series.normals.map((v, i) =>
    i < 12 ? values[i] / 100 - v : values[i] / 100 / v,
  )
  if (!adjustment.every(Number.isFinite))
    throw Error('Normale mensuelle indisponible')
  return series.rows.map((row) => dailyWeather(row, series.lat, adjustment))
}

export function restrictionsAt(intervals, year) {
  if (!intervals) return null
  const days = new Float64Array(365)
  const leap = year % 4 === 0
  for (const [first, last, a, b, c] of intervals) {
    if (!(
      first >= 1 &&
      first <= last &&
      last <= 365 + Number(leap) &&
      a >= 0 &&
      b >= 0 &&
      c >= 0 &&
      a + b + c <= 101
    ))
      throw Error('Intervalle de restriction invalide')
    const loss = clamp((7 * a + 11 * b + 24 * c) / 2400)
    for (let d = first; d <= last; d++) {
      const index = d - 1 - Number(leap && d >= 60)
      days[index] = Math.max(days[index], loss)
    }
  }
  return days
}
export function maizeDates(weather, group, sowing = 115) {
  let gdd = 0,
    flower = null,
    maturity = null,
    sep = 0
  for (let i = sowing - 1; i < 288; i++) {
    gdd += Math.max(0, (weather[i] + Math.min(30, weather[i + 365])) / 2 - 6)
    if (i === 272) sep = gdd
    if (!flower && gdd >= group.flower) flower = i + 1
    if (!maturity && gdd >= group.maturity) maturity = i + 1
  }
  return { flower, maturity, sep, gdd }
}
export function defaultGroup(years, maize) {
  const groups = Object.keys(maize.groups).sort()
  const sums = years
    .map((row) => maizeDates(row, maize.groups.G0, maize.sowingDay).sep)
    .sort((a, b) => a - b)
  const mid =
    (sums[Math.floor(sums.length / 2)] +
      sums[Math.floor((sums.length - 1) / 2)]) /
    2
  return (
    groups
      .filter(
        (key) =>
          (maize.groups[key].dryDown ?? maize.groups[key].maturity) <= mid,
      )
      .at(-1) ?? 'G0'
  )
}

export function attachDays(site, crop, id, data, options = {}) {
  if (!data.daily || options.model === 'v4') return site
  const series = data.daily.departments[id.slice(0, 2)]
  if (!series) return { ...site, noDays: true }
  const maize = crop.id === 'mais'
  const group = maize ? (options.group ?? series.group) : null
  const source = site.regime === 'dry' ? 'none' : (options.source ?? 'none')
  const variety =
    data.varieties[crop.id]?.groups?.[options.varieties?.[crop.id]]
  if (!maize && variety) {
    const shift = variety.offset
    const s = site.season
    site = {
      ...site,
      season: {
        ...s,
        day: s.day + shift,
        begin: s.begin + shift,
        end: s.end + shift,
      },
    }
  }
  const ruleYear = options.ruleYear ?? data.daily.year
  const settings = {
    series,
    group,
    variety: maize ? data.varieties.mais.groups[group] : null,
    sowing: maize ? (options.sowing ?? data.varieties.mais.sowingDay) : null,
    source,
    offsetGroup: maize ? null : variety,
    customCalendar: maize ? !!(options.group || options.sowing) : !!variety,
    limits:
      source === 'none'
        ? null
        : restrictionsAt(data.daily.rules[ruleYear]?.[id]?.[source], ruleYear),
    ruleYear,
    excess: options.excess !== false,
    profile: data.daily.profiles[crop.id],
  }
  return { ...site, daily: settings }
}

// For a day with heat sums outside the attainable range, retain a diagnostic
// window but score a crop which never flowers as thermally incompatible.
export function calendarFor(site, w) {
  const d = site.daily,
    s = site.season
  if (!d.variety) return s
  const timing = maizeDates(w, d.variety, d.sowing)
  const day = timing.flower ?? 288
  return {
    ...s,
    ...timing,
    day,
    begin: day - s.lead,
    end: day - s.lead + 70,
    observed: false,
  }
}
const keys = [
  'demand',
  'seasonalRain',
  'et0',
  'warm',
  'hot',
  'veryHot',
  'frost',
  'opening',
  'draw',
  'storage',
  'overflow',
  'rainfedDeficit',
  'irrigatedDeficit',
  'wetDays',
  'lossDays',
  'gross',
  'hotRun',
  'dryRun',
  'mean',
  'duration',
]
export function simulateDays(
  w,
  site,
  season = calendarFor(site, w),
  ledger = null,
  trace = null,
) {
  const { capacity: C } = site,
    { begin, end, kc, p } = season
  const limits = site.daily.limits
  const L = C * (1 - p)
  let S = C / 2,
    wetStock = S,
    opening = S,
    gross = 0,
    deficit = 0,
    unmetWet = 0,
    weight = 0,
    dryStress = 0,
    wetStress = 0
  let seasonalRain = 0,
    et0 = 0,
    draw = 0,
    overflow = 0,
    wetDays = 0,
    lossDays = 0
  let warm = 0,
    hot = 0,
    veryHot = 0,
    frost = 0,
    meanTemp = 0,
    heatRun = 0,
    hotRun = 0,
    noRain = 0,
    dryRun = 0
  let prior = 0,
    older = 0
  for (let d = 1; d < end; d++) {
    const i = d - 1,
      rain = w[730 + i],
      ref = w[1095 + i]
    const demand =
      ref *
      (d < begin ? 0.45 + (kc - 0.45) * Math.max(0, 1 - (begin - d) / 60) : kc)
    const net = demand - rain
    const drain = Math.max(0, S - net - C)
    if (d < begin) {
      S = Math.min(C, Math.max(0, S - net))
      opening = wetStock = S
    } else {
      const tn = w[i],
        tx = w[365 + i]
      const use = withdraw(S, net, L)
      const missing = Math.max(0, net - use)
      S = Math.min(C, S - use + Math.max(0, -net))
      // At most 6 mm per day gross. Restore readily available water only.
      const lost = limits?.[i] ?? 0
      const mm =
        net > 0
          ? Math.max(
              0,
              Math.min(
                6 * (1 - lost),
                site.budget - gross,
                (L + net - wetStock) / 0.8,
              ),
            )
          : 0
      gross += mm
      const balance = net - 0.8 * mm
      const wetUse = withdraw(wetStock, balance, L)
      const shortage = Math.max(0, balance - wetUse)
      wetStock = Math.min(C, wetStock - wetUse + Math.max(0, -balance))
      const factor =
        site.daily.variety && Math.abs(d - season.day) <= 10 ? 2 : 1
      weight += factor * demand
      dryStress += factor * missing
      wetStress += factor * shortage
      seasonalRain += rain
      et0 += ref
      draw += use
      overflow += drain
      if (C > 0 && drain + prior + older >= 20) wetDays++
      lossDays += lost
      deficit += missing
      unmetWet += shortage
      meanTemp += (tn + tx) / 2
      warm += Number(tx > 25)
      hot += Number(tx >= 30)
      veryHot += Number(tx >= 35)
      frost += Number(tn < 0)
      noRain = rain < 1 ? noRain + 1 : 0
      heatRun = tx >= (site.daily.variety ? 35 : 30) ? heatRun + 1 : 0
      dryRun = Math.max(dryRun, noRain)
      hotRun = Math.max(hotRun, heatRun)
      if (trace)
        trace.push({
          day: d,
          tn,
          tx,
          rain,
          demand,
          drain,
          stock: S,
          loss: lost,
          mm,
          deficit: (1 - site.share) * missing + site.share * shortage,
        })
      if (ledger) {
        const m = month[i]
        const row = (ledger[m] ??= {
          month: m,
          days: 0,
          rain: 0,
          need: 0,
          storage: 0,
          unmet: 0,
        })
        row.days++
        row.rain += rain
        row.need += demand
        row.unmet += missing
        row.storage = S
      }
    }
    older = prior
    prior = drain
  }
  const duration = end - begin
  return {
    season,
    duration,
    opening,
    storage: S,
    draw,
    seasonalRain,
    et0,
    demand: kc * et0,
    overflow,
    wetDays,
    lossDays,
    hotRun,
    dryRun,
    warm,
    hot,
    veryHot,
    frost,
    mean: meanTemp / duration,
    gross,
    rainfedDeficit: deficit,
    irrigatedDeficit: unmetWet,
    dryRatio: weight ? clamp(1 - dryStress / weight) : 1,
    wetRatio: weight ? clamp(1 - wetStress / weight) : 1,
  }
}
export function dailyScore(
  f,
  site,
  base,
  crop,
  profile = site.daily.profile,
  share = site.share,
  excess = site.daily.excess,
) {
  const s = f.season
  const flood = excess
    ? Math.exp((-profile.wetPower * f.wetDays) / f.duration)
    : 1
  const dry = f.dryRatio,
    wet = f.wetRatio
  let heat, water
  if (s.cold) {
    const maize = !!site.daily.variety
    const injury =
      (maize ? 0.25 * f.hot + 0.75 * f.veryHot : 0.7 * f.warm + 0.3 * f.hot) +
      2 * f.frost +
      Math.max(0, f.hotRun - 2)
    const cold = clamp((f.mean - s.cold[0]) / (s.cold[1] - s.cold[0]))
    const mature = maize
      ? s.flower
        ? clamp(s.gdd / site.daily.variety.maturity)
        : 0
      : 1
    heat = cold * mature * Math.exp((-profile.heatPower * injury) / f.duration)
    water =
      flood *
      ((1 - share) * dry ** profile.waterPower +
        share * wet ** profile.waterPower)
  } else {
    heat =
      base.thermal *
      clamp(1 - (f.hot + f.frost) / f.duration) ** crop.profile.exponent
    water =
      flood *
      ((1 - crop.profile.weight) * base.annual +
        crop.profile.weight * ((1 - share) * dry + share * wet))
  }
  return { heat, water, both: heat * water }
}

export function evaluateDays(crop, values, base, site, mode) {
  const daily = site.daily
  const years = projectDays(daily.series, values)
  const metrics = Object.fromEntries(keys.map((k) => [k, 0]))
  const scores = { heat: 0, water: 0, both: 0 }
  const records = [],
    ledger = {}
  for (const w of years) {
    const s = calendarFor(site, w)
    const parts = {}
    const f = simulateDays(w, site, s, parts)
    const score = dailyScore(f, site, base, crop)
    for (const k of keys) metrics[k] += f[k] / years.length
    for (const k of Object.keys(scores))
      scores[k] += (100 * score[k]) / years.length
    for (const row of Object.values(parts)) {
      const item = (ledger[row.month] ??= {
        month: row.month,
        days: 0,
        rain: 0,
        need: 0,
        storage: 0,
        unmet: 0,
        n: 0,
      })
      for (const k of ['days', 'rain', 'need', 'storage', 'unmet'])
        item[k] += row[k] / years.length
      item.n++
    }
    records.push({
      day: s.day,
      flower: s.flower,
      maturity: s.maturity,
      begin: s.begin,
      end: s.end,
      score: Math.round(100 * score[mode]),
      gross: f.gross,
      deficit:
        (1 - site.share) * f.rainfedDeficit + site.share * f.irrigatedDeficit,
      overflow: f.overflow,
    })
  }
  const season = { ...site.season }
  if (daily.variety) {
    const reached = records.filter((r) => r.flower)
    season.flowers = reached.length
    season.day = reached.length
      ? Math.round(mean(reached.map((r) => r.flower)))
      : null
    season.begin = season.day ? season.day - season.lead : null
    season.end = season.begin ? season.begin + 70 : null
    season.observed = false
  }
  const supplemental = metrics.rainfedDeficit - metrics.irrigatedDeficit
  const deficit = metrics.rainfedDeficit - site.share * supplemental
  return {
    ...base,
    ...metrics,
    site: { ...site, season },
    ru: site.ru,
    mode,
    records,
    heat: Math.round(scores.heat),
    water: Math.round(scores.water),
    total: Math.round(scores[mode]),
    deficit,
    supplemental,
    coverage: metrics.demand ? 1 - deficit / metrics.demand : 1,
    excess: site.ru == null ? null : metrics.overflow,
    lossDays: daily.limits ? metrics.lossDays : null,
    ledger: Object.values(ledger).map((row) => ({
      ...row,
      storage: (row.storage * years.length) / row.n,
    })),
  }
}
