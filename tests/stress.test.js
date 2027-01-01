import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import { evaluate, projection, defaults, enrich } from '../web/src/model.js'
import {
  median,
  ranks,
  spearman,
  selectProfile,
  isTraining,
  profiles,
} from '../scripts/statistics.js'
const crop = {
  id: 'ble-tendre',
  rain: [300, 750, 900, 1600],
  temp: [5, 15, 23, 27],
  months: 6,
  profile: defaults,
}
const series = (rain = 70) =>
  [1800, rain * 100, 7000, 0, 0].flatMap((x) => new Array(12).fill(x))
test('seasonal deficit, hot days and frost change independent components', () => {
  const reference = series()
  const warm = series()
  warm[39] = 1200
  warm[52] = 300
  assert.equal(evaluate(crop, reference).total, 100)
  assert.equal(evaluate(crop, warm).water, 100)
  assert.equal(evaluate(crop, warm).heat, 84)
  const dry = series()
  dry[15] = 0
  dry[16] = 14000 // identical annual and seasonal rainfall, but no carry-over
  const e = evaluate(crop, dry)
  assert.equal(e.deficit, 70)
  assert.equal(e.water, 83)
  assert.equal(e.heat, 100)
  dry[39] = 1200
  assert.equal(projection(crop, [reference], [dry], 'water').change, -17)
  assert.equal(projection(crop, [reference], [dry], 'heat').change, -13)
  assert.equal(projection(crop, [reference], [dry]).total, 72)
  assert.equal(evaluate(crop, dry.slice(0, 24)), null)
  assert.equal(evaluate(crop, dry, 'invalid'), null)
  assert.throws(() =>
    enrich({ source: 'a' }, { source: 'x', climate: 'b' }, [], { source: 'x' }),
  )
})
test('midranks, medians, inverse and constant rankings', () => {
  assert.deepEqual(ranks([4, 3, 7, 3]), [2, 0.5, 3, 0.5])
  assert.equal(median([6, 1, 2, 4]), 3)
  assert.equal(spearman([1, 1, 2], [9, 9, 0]), -1)
  assert.equal(spearman([1, 1], [9, 3]), null)
})
test('training excludes the four regions and all recent years', () => {
  for (const code of ['32', '76', '53', '27'])
    assert.equal(isTraining(2018, code), false)
  assert.equal(isTraining(2019, '24'), true)
  assert.equal(isTraining(2020, '24'), false)
  const rows = Array.from({ length: 20 }, (_, i) => ({
    yield: i,
    scores: profiles.map((_, j) => (j === 0 ? 1 : -i)),
  }))
  assert.equal(selectProfile(rows), 0)
  rows.forEach((r) => (r.scores[3] = r.yield))
  assert.equal(selectProfile(rows), 3)
  assert.equal(selectProfile(rows.slice(1)), 0)
})
test('real benchmark checks, same sample and withheld regions', () => {
  const report = JSON.parse(readFileSync('web/public/data/validation.json'))
  const depts = JSON.parse(readFileSync('data/departements.json'))
  assert.equal(report.irrigation.n, 61)
  assert.equal(report.irrigation[2022], 36)
  assert.equal(report.crops['chou-fleur'].matches, 0)
  assert.ok(report.crops['ble-tendre'].spatial.n >= 15)
  for (const r of Object.values(report.crops)) {
    assert.ok(r.trainingRows + r.testRows <= r.matches)
    assert.equal(r.temporal.both.n, r.temporal.v3.n)
    if (r.national.n < 8) assert.equal(r.national.both, undefined)
    for (const p of r.spatial.points ?? []) {
      assert.ok(
        !isTraining(2019, depts.find((d) => d.code === p.dep).codeRegion),
      )
      assert.ok(
        r.national.points.some((x) => x.dep === p.dep && x.score === p.score),
      )
    }
  }
})
