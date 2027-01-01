import { readFileSync, writeFileSync } from 'node:fs'
import {
  evaluate,
  reference,
  distribution,
  enrich,
  resolveSite,
} from '../web/src/model.js'
const read = (name) =>
  JSON.parse(readFileSync('web/public/data/' + name + '.json'))
const weather = read('climate'),
  { series } = weather
const crops = read('crops'),
  zones = read('regions').objects.regions.geometries.map((r) => r.id)
const tests = read('validation')
const sites = {
  daily: read('days'),
  varieties: read('varietes'),
  soils: read('soils'),
  irrigation: read('irrigation'),
  cereobs: read('cereobs'),
  maizeShares: tests.maizeShares,
}
enrich(weather, read('stress'), crops, tests, read('extremes'))
const rows = [
  'periode;culture;zones;indice_nul;indice_maximal;alerte_saturation;hausse_5_pts_ou_plus;baisse_5_pts_ou_plus',
]
const refs = {}
for (const [period, values] of Object.entries(series)) {
  for (const crop of crops) {
    const scores = zones.map((id) => {
      const score = evaluate(
        crop,
        values[id][0],
        'both',
        resolveSite(crop, id, sites),
      )
      const key = crop.id + id
      if (period === reference) refs[key] = score.total
      if (!Number.isFinite(refs[key])) throw Error('Référence absente')
      return { total: score.total, change: score.total - refs[key] }
    })
    const { count, zero, full, saturated } = distribution(scores)
    if (count !== zones.length)
      throw Error('Couverture incomplète ' + period + ' ' + crop.name)
    const changes =
      period === reference
        ? ['', '']
        : [
            scores.filter((s) => s.change >= 5).length,
            scores.filter((s) => s.change <= -5).length,
          ]
    rows.push(
      [
        period,
        crop.id,
        count,
        zero,
        full,
        saturated ? 'oui' : 'non',
        ...changes,
      ].join(';'),
    )
  }
}
const report = rows.join('\n') + '\n'
const dest = 'docs/qualite-indices.csv'
if (process.argv.includes('--check')) {
  if (report !== readFileSync(dest, 'utf8'))
    throw Error('Rapport périmé. Relancer npm run data:quality.')
} else writeFileSync(dest, report)
console.log(
  rows.length - 1,
  'combinaisons contrôlées,',
  rows.filter((r) => r.includes(';oui;')).length,
  'avec au moins la moitié des indices à la même extrémité.',
)
