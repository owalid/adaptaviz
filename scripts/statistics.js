export function median(values) {
  if (!values.length) return null
  const sorted = [...values].sort((a, b) => a - b)
  return (
    (sorted[Math.floor((values.length - 1) / 2)] +
      sorted[Math.floor(values.length / 2)]) /
    2
  )
}
export function ranks(values) {
  const idx = values.map((_, i) => i).sort((a, b) => values[a] - values[b])
  const result = []
  for (let i = 0; i < idx.length;) {
    let j = i + 1
    while (j < idx.length && values[idx[j]] === values[idx[i]]) j++
    const mid = (i + j - 1) / 2
    for (let k = i; k < j; k++) result[idx[k]] = mid
    i = j
  }
  return result
}
export function spearman(x, y) {
  if (!x.length || x.length !== y.length) return null
  const a = ranks(x),
    b = ranks(y),
    mid = (x.length - 1) / 2
  let xy = 0,
    xx = 0,
    yy = 0
  for (let i = 0; i < x.length; i++) {
    xy += (a[i] - mid) * (b[i] - mid)
    xx += (a[i] - mid) ** 2
    yy += (b[i] - mid) ** 2
  }
  return xx && yy ? xy / Math.sqrt(xx * yy) : null
}
export const holdout = new Set(['32', '76', '53', '27'])
export const isTraining = (year, region) => year < 2020 && !holdout.has(region)
export const profiles = [1, 0.5, 2].flatMap((exponent) =>
  [0.5, 0.25, 0.75].map((weight) => ({ exponent, weight })),
)

export function selectProfile(rows) {
  if (rows.length < 20) return 0
  const observed = rows.map((r) => r.yield)
  const coefficients = rows[0].scores.map(
    (_, i) =>
      spearman(
        rows.map((r) => r.scores[i]),
        observed,
      ) ?? 0,
  )
  const best = Math.max(...coefficients)
  return best > Math.max(0, coefficients[0]) + 0.03
    ? coefficients.indexOf(best)
    : 0
}
