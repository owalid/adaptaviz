import { readFileSync, writeFileSync } from 'node:fs'
import { feature as decode } from 'topojson-client'
import { locate } from '../web/src/geography.js'
import { topology } from 'topojson-server'

const input = JSON.parse(readFileSync('static/data/small-regions.json', 'utf8'))
for (const feature of input.features) {
  const {
    code_pra,
    nom,
    geo_point_2d: [lat, lon],
  } = feature.properties
  feature.id = code_pra
  feature.properties = {
    name: nom.trim(),
    point: [+lon.toFixed(5), +lat.toFixed(5)],
  }
}
const output = topology({ regions: input }, 100000)
// A centroid can lie outside a concave or multipart polygon. Use the closest
// associated commune centre strictly inside both original and rendered contours.
const towns = JSON.parse(readFileSync('web/public/data/communes.json', 'utf8'))
const originals = new Map(input.features.map((item) => [item.id, item]))
for (const rendered of decode(output, output.objects.regions).features) {
  const original = originals.get(rendered.id)
  const inside = (p) => locate([rendered], p) && locate([original], p)
  if (inside(rendered.properties.point)) continue
  const [lon, lat] = rendered.properties.point
  const distance = ([x, y]) =>
    ((x - lon) * Math.cos((lat * Math.PI) / 180)) ** 2 + (y - lat) ** 2
  const point = towns
    .filter((t) => t[2] === rendered.id)
    .map((t) => t.slice(3))
    .sort((a, b) => distance(a) - distance(b))
    .find(inside)
  if (!point) throw Error('Aucun repère intérieur pour ' + rendered.id)
  rendered.properties.point = point
}
writeFileSync('web/public/data/regions.json', JSON.stringify(output))
console.log(output.objects.regions.geometries.length, 'régions agricoles')
