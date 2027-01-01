import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  affinity,
  evaluate,
  evaluateV2,
  enrich,
  projection,
  normalize,
  reference,
  level,
  display,
} from '../web/src/model.js'
import { prepareMap, locate } from '../web/src/geography.js'
const read = (name) =>
  JSON.parse(readFileSync('web/public/data/' + name + '.json'))
const crops = read('crops'),
  weather = read('climate'),
  series = weather.series
enrich(weather, read('stress'), crops, read('validation'))
const wheat = crops[0]
const flat = (temp, rain) => [
  ...new Array(12).fill(temp * 100),
  ...new Array(12).fill(rain * 100),
]

test('linear envelope, optimum and limits', () => {
  assert.deepEqual(
    [4, 5, 10, 15, 20, 23, 25, 27, 30].map((t) => affinity(t, wheat.temp)),
    [0, 0, 0.5, 1, 1, 1, 0.5, 0, 0],
  )
  assert.equal(evaluateV2(wheat, flat(18, 70)).total, 100)
  assert.equal(evaluateV2(wheat, flat(10, 70)).total, 50)
  assert.equal(evaluateV2(wheat, flat(18, 0)).total, 0)
})
test('missing data never produces zero and never creates a reference', () => {
  for (const v of [
    undefined,
    [],
    [null, ...flat(18, 70).slice(1)],
    [...flat(18, 70), 0],
  ])
    assert.equal(evaluate(wheat, v), null)
  assert.equal(
    projection(wheat, null, [[...flat(18, 70), ...Array(36).fill(0)]]).change,
    null,
  )
  assert.equal(display(null, 'heat'), 'Sans données')
  assert.equal(level(null), -1)
})
test('cycle can cross January and annual rain remains unchanged', () => {
  const vals = flat(0, 70)
  for (const j of [9, 10, 11, 0, 1, 2]) vals[j] = 1800
  const result = evaluateV2(wheat, vals)
  assert.equal(result.start, 9)
  assert.equal(result.rain, 840)
  assert.equal(result.total, 100)
})
test('source identifiers, commune centres and point selection', () => {
  const { regions } = prepareMap(read('regions'), read('basemap'))
  assert.equal(regions.length, 714)
  for (const r of regions) assert.equal(locate([r], r.point)?.id, r.id)
  const square = {
    geometry: {
      type: 'Polygon',
      coordinates: [
        [
          [0, 0],
          [0, 2],
          [2, 2],
          [2, 0],
          [0, 0],
        ],
      ],
    },
  }
  assert.equal(locate([square], [0, 1]), null)
  assert.equal(locate([square], [1, 1]), square)
  assert.equal(locate(regions, [1.48, 48.45]).id, '28342')
  assert.equal(locate(regions, [-6, 46]), null)
  assert.equal(normalize('Maïs'), 'mais')
  const ids = new Set(regions.map((r) => r.id))
  assert.equal(ids.size, 714)
  for (const [, , id] of read('communes')) if (id) assert.ok(ids.has(id))
  for (const s of Object.values(series))
    assert.deepEqual(new Set(Object.keys(s)), ids)
})
test('all crops, regions and horizons produce bounded indicators', () => {
  for (const values of Object.values(series))
    for (const item of Object.values(values))
      for (const c of crops) {
        const row = evaluate(c, item[0])
        for (const n of [row.total, row.water, row.heat])
          assert.ok(Number.isInteger(n) && n >= 0 && n <= 100)
        assert.ok(row.total <= Math.min(row.water, row.heat))
      }
  const b = series[reference]['28342']
  assert.equal(projection(wheat, b, b).change, 0)
})
import { parsePh, phMatch } from '../web/src/model.js'
test('pH is optional and its range is independent of the climate index', () => {
  assert.equal(parsePh(''), null)
  assert.equal(parsePh(' 6,4 '), 6.4)
  for (const s of ['-2', '15', 'a', '6.7.8'])
    assert.ok(Number.isNaN(parsePh(s)))
  assert.deepEqual(
    [4, 5.5, 6.6, 8.5, 9].map((n) => phMatch(wheat.ph, n)),
    [
      'Hors tolérance de pH',
      'pH toléré',
      'pH optimal',
      'pH toléré',
      'Hors tolérance de pH',
    ],
  )
  assert.equal(phMatch(null, 7), 'pH non documenté')
})
import { distribution } from '../web/src/model.js'
test('missing scores excluded from saturation warnings', () => {
  assert.equal(distribution([null]).saturated, false)
  const check = (values) =>
    distribution(values.map((total) => ({ total }))).saturated
  assert.ok(check([0, 5, 0, 45]))
  assert.ok(check([100, 43, 75, 100]))
  assert.ok(!check([0, 5, 100]))
})
