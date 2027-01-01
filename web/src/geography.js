import { feature, mesh } from 'topojson-client'

// Local equirectangular projection with a standard parallel near 46° N.
export const project = ([lon, lat]) => [
  (lon - 2.25) * 69.5,
  (46.35 - lat) * 100,
]
function path(geometry) {
  const line = (pts) =>
    'M' +
    pts
      .map((p) =>
        project(p)
          .map((n) => n.toFixed(2))
          .join(','),
      )
      .join('L')
  const polygon = (rings) => rings.map((pts) => line(pts) + 'Z').join('')
  const pts = geometry.coordinates
  switch (geometry.type) {
    case 'Polygon':
      return polygon(pts)
    case 'MultiPolygon':
      return pts.map(polygon).join('')
    case 'LineString':
      return line(pts)
    case 'MultiLineString':
      return pts.map(line).join('')
    default:
      throw Error('Géométrie inconnue')
  }
}

export function prepareMap(topo, base) {
  const shapes = topo.objects.regions
  const regions = feature(topo, shapes).features.map(
    ({ id, properties, geometry }) => ({
      id,
      ...properties,
      path: path(geometry),
      geometry,
    }),
  )
  const outline = path(mesh(topo, shapes, (a, b) => a === b))
  const countries = base.countries.features.map((f) => path(f.geometry))
  const hydro = (collection, filter) =>
    collection.features
      .filter(filter)
      .map((f) => path(f.geometry))
      .join('')
  const rivers = hydro(base.rivers, (f) => f.properties.rank <= 6)
  const streams = hydro(base.rivers, (f) => f.properties.rank > 6)
  const lakes = hydro(base.lakes, () => true)
  return { regions, outline, countries, rivers, streams, lakes }
}

function insideRing([x, y], points) {
  let inside = false
  for (let i = 0, j = points.length - 1; i < points.length; j = i++) {
    const [a, b] = points[i],
      [c, d] = points[j]
    if (y < Math.min(b, d) || y > Math.max(b, d)) continue
    const cross = (x - a) * (d - b) - (y - b) * (c - a)
    if (cross === 0 && x >= Math.min(a, c) && x <= Math.max(a, c)) return null
    if (b > y !== d > y && cross < 0 === d > b) inside = !inside
  }
  return inside
}
export function locate(regions, point) {
  const matches = regions.filter(({ geometry: g }) => {
    const parts = g.type === 'Polygon' ? [g.coordinates] : g.coordinates
    return parts.some(
      ([ring, ...holes]) =>
        insideRing(point, ring) &&
        holes.every((h) => insideRing(point, h) === false),
    )
  })
  return matches.length === 1 ? matches[0] : null
}

// Labels are placed independently of the climate grid.
export const cities = [
  ['Paris', 2.352, 48.857],
  ['Lille', 3.063, 50.63],
  ['Lyon', 4.836, 45.764],
  ['Bordeaux', -0.58, 44.84],
  ['Toulouse', 1.444, 43.605],
  ['Marseille', 5.38, 43.296],
  ['Rennes', -1.68, 48.11],
  ['Nantes', -1.55, 47.22],
  ['Strasbourg', 7.75, 48.58],
  ['Brest', -4.49, 48.39],
  ['Dijon', 5.04, 47.32],
  ['Clermont-Ferrand', 3.08, 45.78],
  ['Montpellier', 3.88, 43.61],
  ['Rouen', 1.1, 49.44],
  ['Reims', 4.03, 49.26],
  ['Nice', 7.26, 43.71],
  ['Limoges', 1.26, 45.83],
  ['Tours', 0.69, 47.39],
  ['Ajaccio', 8.74, 41.92],
  ['Nancy', 6.18, 48.69],
  ['Grenoble', 5.72, 45.19],
  ['Pau', -0.37, 43.3],
  ['Orléans', 1.9, 47.9],
  ['La Rochelle', -1.15, 46.16],
  ['Amiens', 2.3, 49.89],
  ['Caen', -0.37, 49.18],
  ['Avignon', 4.81, 43.95],
  ['Besançon', 6.02, 47.24],
  ['Angers', -0.55, 47.48],
  ['Perpignan', 2.9, 42.7],
  ['Poitiers', 0.34, 46.58],
  ['Vannes', -2.76, 47.66],
  ['Bastia', 9.45, 42.7],
  ['Troyes', 4.07, 48.3],
  ['Le Mans', 0.2, 48.0],
  ['Metz', 6.17, 49.12],
  ['Saint-Étienne', 4.39, 45.44],
  ['Biarritz', -1.55, 43.48],
]
export const neighbours = [
  ['Royaume-Uni', -1.8, 51.25],
  ['Belgique', 4.8, 50.5],
  ['Allemagne', 9.9, 49.3],
  ['Suisse', 8.6, 46.86],
  ['Italie', 9.03, 44.82],
  ['Espagne', 0.15, 41.48],
]
export const seas = [
  ['Manche', -2.15, 49.95],
  ['Océan Atlantique', -4.45, 45.28],
  ['Mer Méditerranée', 5.15, 41.8],
]
