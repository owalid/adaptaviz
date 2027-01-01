import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import { withdraw, balance, dateLabel } from '../web/src/agronomy.js'
import {
  enrich,
  resolveSite,
  evaluate,
  reference,
  display,
} from '../web/src/model.js'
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
}
enrich(weather, read('stress'), crops, tests, read('extremes'))
const wheat = crops[0],
  maize = crops.find((c) => c.id === 'mais'),
  colza = crops.find((c) => c.id === 'colza')
const code = '28342'
const series = weather.series['ssp245-2040-2059'][code][0]
const site = (crop, options) => resolveSite(crop, code, sites, options)

test('accessible soil stock, depletion, conservation and missing values', () => {
  assert.equal(withdraw(120, 50, 45), 50)
  assert.ok(withdraw(10, 100, 45) < 10)
  assert.equal(withdraw(0, 100, 0), 0)
  assert.equal(
    balance(Array(84).fill(0), {
      season: { begin: 1, end: 71, kc: 1, p: 0.5 },
      capacity: 100,
    }).opening,
    50,
  )
  for (const crop of crops) {
    const s = site(crop)
    const b = balance(series, s)
    assert.ok(
      Math.abs(
        b.opening +
          b.seasonalRain -
          (b.demand - b.rainfedDeficit) -
          b.overflow -
          b.storage,
      ) < 1e-8,
    )
    assert.ok(
      b.ledger.every((row) => row.storage >= 0 && row.storage <= s.capacity),
    )
    assert.equal(
      b.ledger.reduce((sum, row) => sum + row.days, 0),
      b.duration,
    )
  }
  const missing = resolveSite(maize, code, {
    ...sites,
    soils: { zones: { [code]: { ru: null } } },
  })
  assert.equal(missing.ru, null)
  assert.equal(missing.capacity, 0)
  assert.equal(display(missing.ru, 'ru'), 'Sans données')
  assert.equal(evaluate(maize, series.slice(0, 60), 'both', missing), null)
})
test('genuinely observed and assumed calendar dates remain distinguishable', () => {
  const s = site(wheat).season
  assert.equal(s.observed, true)
  assert.equal(s.lastYear, 2019)
  assert.equal(dateLabel(s.day), '17 mai')
  assert.equal(site(colza).season.observed, false)
  assert.equal(dateLabel(site(colza).season.day), '15 avr.')
  const local = resolveSite(
    maize,
    Object.keys(sites.soils.zones).find((id) => id.startsWith('33')),
    sites,
  )
  assert.equal(local.season.years, 10)
  assert.equal(local.season.day, 198)
})
test('irrigation is bounded, never creates negative deficit or changes heat', () => {
  for (const crop of crops) {
    const dry = evaluate(crop, series, 'both', site(crop))
    const simulations = [0, 20, 126, 600].map((budget) =>
      evaluate(crop, series, 'both', site(crop, { regime: 'custom', budget })),
    )
    assert.equal(simulations[0].total, dry.total)
    for (const [i, s] of simulations.entries()) {
      assert.ok(s.deficit >= 0)
      assert.ok(s.deficit <= (simulations[i - 1] ?? dry).deficit)
      assert.ok(s.water >= (simulations[i - 1] ?? dry).water)
      assert.equal(s.heat, dry.heat)
      assert.ok(s.supplemental <= s.site.budget * 0.8 + 1e-8)
    }
  }
  assert.equal(site(colza, { regime: 'survey' }).regime, 'dry')
  const mix = site(maize, { regime: 'survey' })
  assert.ok(mix.share > 0 && mix.share < 1)
  assert.equal(mix.budget, 125.5)
  const s = evaluate(maize, series, 'both', mix)
  assert.ok(
    Math.abs(s.deficit - (s.rainfedDeficit - s.supplemental * mix.share)) <
      1e-8,
  )
  const withLocal = { regime: 'dry', soilId: code, ru: 165 }
  assert.equal(site(maize, withLocal).ru, 165)
  assert.equal(resolveSite(maize, '18179', sites, withLocal).customRu, false)
})
test('all V4 projections bounded and complete, survey and pluvial classifications', () => {
  for (const zones of Object.values(weather.series))
    for (const [id, row] of Object.entries(zones)) {
      for (const c of crops) {
        const s = evaluate(c, row[0], 'both', resolveSite(c, id, sites))
        assert.ok(
          s.total >= 0 &&
            s.total <= Math.min(s.water, s.heat) &&
            s.water <= 100 &&
            s.heat <= 100,
        )
      }
    }
  assert.equal(Object.keys(weather.series[reference]).length, 714)
})
test('export includes water provenance and the selected scenario', () => {
  const score = evaluate(
    wheat,
    series,
    'both',
    site(wheat, { regime: 'custom', budget: 41 }),
  )
  const [header, row] = csv(
    [{ region: { id: code, name: 'Beauce' }, crop: wheat, score }],
    { label: 'SSP2-4.5' },
    '2040-2059',
    'version',
    'calibration',
  )
    .trim()
    .split('\r\n')
  assert.equal(header.split(';').length, row.split(';').length)
  assert.match(row, /Céré’Obs/)
  assert.match(row, /Irrigué/)
  assert.match(row, /41,00/)
})
