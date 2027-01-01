// Monthly weather plus a water store. All depths and seasonal budgets are in mm.
export const waterModes = {
  dry: 'Pluvial',
  survey: 'Réf. Agreste',
  custom: 'Irrigué',
}
export const defaultWater = { regime: 'dry', budget: 60 }
export const genericProfile = { heatPower: 1, waterPower: 1 }
export const monthLengths = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
const startDays = monthLengths.map((_, i) =>
  monthLengths.slice(0, i).reduce((a, b) => a + b, 1),
)
export function dateLabel(day) {
  const month = startDays.findLastIndex((d) => d <= day)
  return (
    day -
    startDays[month] +
    1 +
    ' ' +
    [
      'janv.',
      'févr.',
      'mars',
      'avr.',
      'mai',
      'juin',
      'juil.',
      'août',
      'sept.',
      'oct.',
      'nov.',
      'déc.',
    ][month]
  )
}

// Fixed proxy dates when no compatible pre-2020 observations are available.
// day: non-leap day of year, lead: days before the stage, kc: mid-season Kc,
// fraction: share of the mapped total soil stock assumed reachable, p: RAW/TAW.
export const focus = {
  'ble-tendre': {
    day: 140,
    lead: 28,
    kc: 1.15,
    fraction: 0.75,
    p: 0.55,
    cold: [5, 12],
    stage: 'Épiaison',
  },
  'ble-dur': {
    day: 135,
    lead: 28,
    kc: 1.15,
    fraction: 0.75,
    p: 0.55,
    cold: [5, 12],
    stage: 'Épiaison',
  },
  orge: {
    day: 127,
    lead: 28,
    kc: 1.15,
    fraction: 0.65,
    p: 0.55,
    cold: [3, 11],
    stage: 'Épiaison',
  },
  mais: {
    day: 200,
    lead: 21,
    kc: 1.2,
    fraction: 0.65,
    p: 0.55,
    cold: [10, 18],
    stage: 'Floraison femelle',
  },
  colza: {
    day: 105,
    lead: 7,
    kc: 1.1,
    fraction: 0.6,
    p: 0.6,
    cold: [4, 11],
    stage: 'Floraison',
  },
}
function calendar(crop, dep, cereobs, first) {
  const config = focus[crop.id]
  if (!config)
    return {
      begin: startDays[first],
      end: startDays[first + 3],
      kc: 1,
      fraction: 0.5,
      p: 0.5,
    }
  const record = cereobs.crops[crop.id]
  const local = record?.departments?.[dep]
  const ref = local ?? record?.national
  const day = ref?.day ?? config.day
  if (
    !Number.isInteger(day) ||
    day < config.lead + 1 ||
    day + 70 - config.lead > 366
  )
    throw Error('Jour de stade invalide')
  const begin = day - config.lead
  return {
    ...config,
    day,
    begin,
    end: begin + 70,
    observed: !!ref,
    years: ref?.years,
    firstYear: ref?.first,
    lastYear: ref?.last,
    approximate: ref?.approximate,
    territory: local?.label ?? (local ? 'Région' : 'France'),
  }
}

export function surveyFor(crop, dep, data) {
  const history = data.irrigation.history
  const local = history.regions[history.departments[dep]]?.[crop.id]
  const france = history.crops[crop.id]
  const share = crop.id === 'mais' ? data.maizeShares?.[dep] : null
  const mm = local?.mm ?? france?.mm ?? null
  const percent = share ?? local?.share ?? france?.share ?? null
  return {
    mm,
    percent,
    available: mm != null && percent != null,
    shareSource:
      share != null
        ? 'SAA 2010–2019 · département'
        : local?.share != null
          ? 'Enquête 2017 · région'
          : 'Enquête 2017 · France',
    volumeSource:
      local?.mm != null ? 'Enquête 2017 · région' : 'Enquête 2017 · France',
    national: data.irrigation.crops[crop.id],
  }
}
export function siteFor(crop, id, data, first, water = defaultWater) {
  const dep = id.slice(0, 2)
  const soil = data.soils.zones[id]
  if (!soil) throw Error('Identifiant de sol absent ' + id)
  const customRu = water.soilId === id && Number.isFinite(water.ru)
  const ru = customRu ? water.ru : soil.ru
  const season = calendar(crop, dep, data.cereobs, first)
  const survey = surveyFor(crop, dep, data)
  const regime =
    water.regime === 'survey' && !survey.available ? 'dry' : water.regime
  const budget =
    regime === 'custom' ? water.budget : regime === 'survey' ? survey.mm : 0
  const share =
    regime === 'survey' ? survey.percent / 100 : regime === 'custom' ? 1 : 0
  if (
    !Object.hasOwn(waterModes, regime) ||
    !Number.isFinite(budget) ||
    budget < 0 ||
    !(share >= 0 && share <= 1) ||
    (ru !== null && (!Number.isFinite(ru) || ru < 0))
  )
    throw Error('Paramètres hydriques invalides')
  return {
    season,
    survey,
    soil,
    ru,
    customRu,
    regime,
    budget,
    share,
    requested: water.regime,
    capacity: (ru ?? 0) * season.fraction,
  }
}

// Rain is consumed first. The remaining demand can draw from a finite stock.
// A reduced uptake below readily available water is integrated analytically
// within each period of constant net demand (no invented daily weather).
export function withdraw(stock, amount, threshold) {
  if (amount <= 0 || stock === 0) return 0
  if (threshold === 0) return Math.min(stock, amount)
  const easy = Math.max(0, stock - threshold)
  if (amount <= easy) return amount
  const remaining =
    Math.min(stock, threshold) * Math.exp(-(amount - easy) / threshold)
  return stock - remaining
}

export function balance(values, site) {
  const { season: s, capacity } = site
  const { begin, end, kc, p } = s
  let storage = capacity / 2
  let et0 = 0,
    demand = 0,
    deficit = 0,
    seasonalRain = 0,
    hot = 0,
    frost = 0,
    warm = 0,
    veryHot = 0,
    mean = 0,
    opening = storage,
    overflow = 0,
    draw = 0
  const ledger = []
  for (let i = 0; i < 12 && startDays[i] < end; i++) {
    const start = startDays[i],
      length = monthLengths[i]
    const pre = Math.min(length, Math.max(0, begin - start))
    const days = Math.max(
      0,
      Math.min(end, start + length) - Math.max(begin, start),
    )
    const rain = values[12 + i] / (100 * length)
    const reference = values[24 + i] / (100 * length)
    if (pre) {
      // Simple pre-season cover coefficient ramps up over the last 60 days.
      const progress = Math.max(0, 1 - (begin - start - pre / 2) / 60)
      const before = pre * (rain - reference * (0.45 + (kc - 0.45) * progress))
      storage = Math.min(capacity, Math.max(0, storage + before))
      opening = storage
    }
    if (!days) continue
    const net = days * (kc * reference - rain)
    const use = withdraw(storage, net, capacity * (1 - p))
    const left = storage - use + Math.max(0, -net)
    storage = Math.min(capacity, left)
    const unmet = Math.max(0, net - use)
    overflow += left - storage
    draw += use
    deficit += unmet
    demand += days * kc * reference
    seasonalRain += days * rain
    et0 += days * reference
    mean += (values[i] * days) / 100
    hot += (values[36 + i] * days) / (100 * length)
    frost += (values[48 + i] * days) / (100 * length)
    warm += (values[60 + i] * days) / (100 * length)
    veryHot += (values[72 + i] * days) / (100 * length)
    ledger.push({
      month: i,
      days,
      rain: rain * days,
      need: kc * reference * days,
      storage,
      unmet,
    })
  }
  const duration = end - begin
  return {
    ledger,
    opening,
    storage,
    seasonalRain,
    draw,
    overflow,
    demand,
    et0,
    rainfedDeficit: deficit,
    hot,
    frost,
    warm,
    veryHot,
    mean: mean / duration,
    duration,
  }
}

export function stageFeatures(crop, values, base, site) {
  if (values.length !== 84 || !values.every(Number.isFinite)) return null
  const stats = balance(values, site)
  const { season } = site
  let exposure, cold
  if (season.cold) {
    const { warm, hot, veryHot, frost, mean, duration } = stats
    const [low, optimal] = season.cold
    cold = Math.max(0, Math.min(1, (mean - low) / (optimal - low)))
    const heatDays =
      crop.id === 'mais' ? 0.25 * hot + 0.75 * veryHot : 0.7 * warm + 0.3 * hot
    exposure = (heatDays + 2 * frost) / duration
  }
  return { ...base, ...stats, site, exposure, cold }
}

export function responses(f, legacy, profile = genericProfile) {
  const { site, demand, rainfedDeficit } = f
  const supplemental = Math.min(rainfedDeficit, site.budget * 0.8)
  const deficit = rainfedDeficit - site.share * supplemental
  const coverage = demand > 0 ? Math.max(0, 1 - deficit / demand) : 1
  const dry = demand > 0 ? Math.max(0, 1 - rainfedDeficit / demand) : 1
  const wet = demand > 0 ? Math.min(1, dry + supplemental / demand) : 1
  let heat, water
  if (site.season.cold) {
    heat = f.cold * Math.exp(-profile.heatPower * f.exposure)
    // Aggregate dry and irrigated surfaces after the non-linear response.
    water =
      (1 - site.share) * dry ** profile.waterPower +
      site.share * wet ** profile.waterPower
  } else {
    heat = f.thermal * f.mild ** legacy.exponent
    water = (1 - legacy.weight) * f.annual + legacy.weight * coverage
  }
  return { heat, water, deficit, coverage, supplemental }
}
