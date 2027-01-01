import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import {
  calendarFor,
  dailyScore,
  dailyWeather,
  maizeDates,
  normals,
  projectDays,
  restrictionsAt,
  simulateDays,
  standardYear,
} from '../web/src/daily.js'
import { enrich, resolveSite, evaluate, reference } from '../web/src/model.js'
import { csv } from '../web/src/export.js'
const read = (n) => JSON.parse(readFileSync('web/public/data/' + n + '.json'))
const weather = read('climate'),
  crops = read('crops'),
  tests = read('validation')
const sites = {
  soils: read('soils'),
  irrigation: read('irrigation'),
  cereobs: read('cereobs'),
  maizeShares: tests.maizeShares,
  daily: read('days'),
  varieties: read('varietes'),
}
enrich(weather, read('stress'), crops, tests, read('extremes'))
const maize = crops.find((c) => c.id === 'mais')
const code = '28342'
const series = weather.series['ssp245-2040-2059'][code][0]
const site = (options) => resolveSite(maize, code, sites, options)
const range = (t, n = 365) => Array(n).fill(t)
const near = (x, y) => assert.ok(Math.abs(x - y) < 1e-6, x + ' != ' + y)
test('29 février conserve le cumul, les alertes et le décalage après février', () => {
  const leap = range(-10, 366).concat(range(20, 366), range(2, 366))
  leap[59] = 10
  const days = standardYear(leap)
  assert.equal(days.length, 1095)
  assert.equal(days[58], 0)
  assert.equal(days[730 + 58], 4)
  assert.equal(
    days.slice(730).reduce((a, b) => a + b),
    732,
  )
  assert.throws(() => standardYear(leap.slice(1)))
  assert.throws(() => standardYear([...leap.slice(0, -1), null]))
  const r = restrictionsAt(
    [
      [59, 59, 50, 0, 0],
      [60, 60, 0, 0, 100],
      [61, 61, 0, 50, 0],
    ],
    2024,
  )
  near(r[58], 1)
  near(r[59], 11 / 48)
  near(r[60], 0)
  assert.equal(restrictionsAt(null, 2025), null)
  assert.throws(() => restrictionsAt([[1, 366, 0, 0, 100]], 2025))
})
test('les séquences reproduisent les 24 moyennes CMIP6 et les jours secs', () => {
  const dep = sites.daily.departments['28']
  const rows = projectDays(dep, series)
  const daily = rows.map((w) => Array.from(w.slice(0, 1095), (x) => x * 10))
  normals(daily).forEach((value, i) => near(value, series[i] / 100))
  for (let i = 0; i < 365; i++)
    assert.equal(dep.rows[0][730 + i] === 0, rows[0][730 + i] === 0)
  assert.ok(
    Object.values(sites.daily.departments).every(
      (d) => d.years.length === 10 && d.years.every((y) => y < 2020),
    ),
  )
})
test('les degrés jours plafonnent le maximum et ne créent pas de stade fictif', () => {
  const seq = dailyWeather(range(100).concat(range(400), range(0)), 45)
  const { flower, maturity } = maizeDates(
    seq,
    { flower: 140, maturity: 280 },
    115,
  )
  assert.equal(flower, 124)
  assert.equal(maturity, 134)
  const frozen = series.slice()
  frozen.fill(-1500, 0, 12)
  const s = evaluate(maize, frozen, 'both', site())
  assert.equal(s.site.season.day, null)
  assert.equal(s.site.season.flowers, 0)
  assert.equal(s.heat, 0)
  assert.equal(s.total, 0)
})
test('conservation du bilan, épisodes pluvieux et plafond journalier', () => {
  const settings = site({ regime: 'custom', budget: 126 })
  const w = dailyWeather(range(150).concat(range(280), range(0)), 46)
  const s = calendarFor(settings, w)
  const normal = simulateDays(w, settings, s)
  assert.ok(normal.gross > 0 && normal.gross <= settings.budget)
  const crisis = {
    ...settings,
    daily: {
      ...settings.daily,
      limits: restrictionsAt([[1, 365, 0, 0, 100]], 2022),
    },
  }
  const limited = simulateDays(w, crisis, s)
  assert.equal(limited.gross, 0)
  near(limited.irrigatedDeficit, normal.rainfedDeficit)
  assert.ok(normal.irrigatedDeficit < limited.irrigatedDeficit)
  w[730 + s.begin + 5] = 300
  const f = simulateDays(w, settings, s)
  near(
    f.opening + f.seasonalRain - f.overflow - f.storage,
    f.demand - f.rainfedDeficit,
  )
  assert.equal(f.wetDays, 3)
  const flood = dailyScore(f, settings, null, maize)
  const off = dailyScore(
    f,
    settings,
    null,
    maize,
    settings.daily.profile,
    1,
    false,
  )
  assert.ok(flood.water < off.water)
  assert.equal(flood.heat, off.heat)
})
test('les restrictions ne changent pas le pluvial et les exports tracent la provenance', () => {
  const a = evaluate(
    maize,
    series,
    'both',
    site({ regime: 'dry', source: 'SUP' }),
  )
  assert.equal(a.lossDays, null)
  const score = evaluate(
    maize,
    series,
    'both',
    site({ regime: 'custom', budget: 126, source: 'SUP' }),
  )
  assert.equal(score.heat, a.heat)
  assert.ok(score.lossDays > 0)
  near(score.gross, 123.0515628676647)
  const [header, row] = csv(
    [{ region: { id: code, name: 'Beauce' }, crop: maize, score }],
    { label: 'SSP2-4.5' },
    '2040-2059',
    'version',
    'calibration',
  )
    .trim()
    .split('\r\n')
  assert.equal(header.split(';').length, row.split(';').length)
  assert.match(row, /ARVALIS/)
  assert.match(row, /SUP/)
  assert.match(row, /Météo-France/)
})
test('échantillons communs et reproductibilité des résultats nationaux du maïs', () => {
  const report = read('backtest')
  assert.equal(report.version, sites.daily.version)
  assert.equal(report.v4, tests.version)
  for (const [id, r] of Object.entries(report.results)) {
    assert.equal(r.all.national.n, tests.crops[id].national.n)
    assert.equal(r.all.national.v4?.rho, tests.crops[id].national.both?.rho)
  }
  for (const key of ['oui', 'non']) {
    const pair = report.results.mais[key]
    assert.equal(pair.national.v4.rho, tests.crops.mais.management[key].v4.rho)
    assert.ok(
      pair.spatial.points.every((p) =>
        pair.national.points.some(
          (q) => p.dep === q.dep && q.score === p.score,
        ),
      ),
    )
    assert.equal(
      Object.values(pair.national.byYear).reduce((s, y) => s + y.n, 0),
      pair.national.count,
    )
    assert.ok(pair.national.byYear[2025].n < 8)
    assert.equal(pair.national.byYear[2025].v5, undefined)
  }
  const pluvial = report.results.mais.non.national
  assert.deepEqual(pluvial.sup, pluvial.both)
  assert.deepEqual(pluvial.sou, pluvial.both)
})
