"""Météo-France daily station data, reduced in memory to validated triplets."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from datetime import date, timedelta
import gzip
import hashlib
import io
import json
from math import cos, hypot, radians
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.cache/daily'
OUT = ROOT / 'data/daily.json.gz'
SNAPSHOT = ROOT / 'data/daily.2025.csv.gz'
COMMUNES = ROOT / 'web/public/data/communes.json'
SNAPSHOT_SHA = 'fb3ad62cdaab06e67edbfe0831f212b8b36b7d9f4e3fd1fe7e9b410a2335d9be'
CATALOG = 'https://www.data.gouv.fr/api/1/datasets/donnees-climatologiques-de-base-quotidiennes/'
DEPS = tuple(f'{n:02d}' for n in range(1, 96))
HEADER = b'NUM_POSTE;NOM_USUEL;LAT;LON;ALTI;AAAAMMJJ;RR;QRR;TN;QTN;HTN;QHTN;TX;QTX;'
RANGES = re.compile(r'^QUOT_departement_(\d\d)_periode_(\d{4})-(\d{4})_RR-T-Vent$')
START, END = 2010, 2025
DAYS = []
OFFSETS = {}
for year in range(START, END+1):
    OFFSETS[year] = len(DAYS)
    origin = date(year, 1, 1)
    DAYS.extend((origin+timedelta(days=i)).strftime('%Y%m%d') for i in range((date(year+1, 1, 1)-origin).days))
OFFSETS[END+1] = len(DAYS)
DATES = {day.encode(): i for i, day in enumerate(DAYS)}


def fetch(url):
    return subprocess.check_output(['curl', '-fsSL', '--retry', '3', '--max-time', '180', url])


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(content)
    Path(tmp.name).chmod(0o644)
    Path(tmp.name).replace(path)


def compact_csv(source, first, last):
    target = io.BytesIO()
    with gzip.GzipFile(fileobj=io.BytesIO(source)) as rows, gzip.GzipFile(
            fileobj=target, mode='wb', compresslevel=2, mtime=0) as sink:
        if not rows.readline().startswith(HEADER):
            raise ValueError('Format des relevés Météo-France modifié')
        lo = str(first).encode()
        hi = str(last).encode()
        for row in rows:
            c = row.split(b';', 14)
            if not lo <= c[5][:4] <= hi or not (c[6] and c[8] and c[12]):
                continue
            if any(c[i] not in (b'0', b'1') for i in (7, 9, 13)):
                continue
            sink.write(b';'.join([*c[:7], c[8], c[12]]) + b'\n')
    return target.getvalue()


def extract(task):
    dep, first, last, url, date = task
    out = CACHE / f'{dep}-{first}-{last}.csv.gz'
    meta = out.with_suffix('.json')
    if meta.exists() and out.exists():
        manifest = json.loads(meta.read_bytes())
        if (manifest['url'] == url and manifest['date'] == date
                and manifest['sha256'] == hashlib.sha256(out.read_bytes()).hexdigest()):
            return
    raw = fetch(url)
    subset = compact_csv(raw, first, last)
    manifest = dict(url=url, date=date, raw=hashlib.sha256(raw).hexdigest(),
                    sha256=hashlib.sha256(subset).hexdigest())
    atomic(out, subset)
    atomic(meta, json.dumps(manifest).encode())
    print(dep, first, last, len(subset), flush=True)


def resources(catalog):
    for item in catalog['resources']:
        match = RANGES.match(item['title'])
        if not match:
            continue
        dep, start, end = match.groups()
        first, last = max(START, int(start)), min(END, int(end))
        if dep in DEPS and first <= last:
            if not item['url'].startswith('https://meteofrance.s3.sbg.io.cloud.ovh.net/data/synchro_ftp/BASE/QUOT/'):
                raise ValueError('Vérifier le nouveau chemin Météo-France')
            yield dep, first, last, item['url'], item['last_modified']


def snapshot(folder, catalog):
    """Freeze the transfer year while the provider rotates its two archives."""
    import duckdb  # optional, only for reconstructing the archived export
    rows = []
    for item in catalog['resources']:
        match = RANGES.match(item['title'])
        if not match or match[1] not in DEPS or int(match[2]) != 2026:
            continue
        dep = match[1]
        url = item['extras']['analysis:parsing:parquet_url']
        if not url.startswith('https://hydra.s3.rbx.io.cloud.ovh.net/parquet/'):
            raise ValueError(url)
        path = folder / (dep + '.parquet')
        if not path.exists():
            atomic(path, fetch(url))
        raw_sha = hashlib.sha256(path.read_bytes()).hexdigest()
        sql = """select lpad(NUM_POSTE::varchar, 8, '0'), NOM_USUEL, LAT, LON, ALTI,
                 strftime(AAAAMMJJ, '%Y%m%d'), RR, TN, TX
                 from read_parquet(?)
                 where year(AAAAMMJJ)=2025 AND RR IS NOT NULL AND TN IS NOT NULL AND TX IS NOT NULL
                 AND QRR::INTEGER IN (0,1) AND QTN::INTEGER IN (0,1) AND QTX::INTEGER IN (0,1)
                 order by 1,6"""
        data = duckdb.execute(sql, [str(path)]).fetchall()
        if len(set(r[5] for r in data)) < 350:
            raise ValueError(f'Export Parquet 2025 indisponible pour {dep}. Conserver la copie.')
        rows.append((dep, url, item['extras']['analysis:parsing:finished_at'], raw_sha, data))
    if {r[0] for r in rows} != set(DEPS):
        raise ValueError('Départements incomplets')
    buf = io.StringIO()
    for dep, url, dt, digest, entries in sorted(rows):
        buf.write(f'#{dep};{url};{dt};{digest}\n')
        for row in entries:
            buf.write(';'.join(str(v) for v in row) + '\n')
    content = buf.getvalue().encode()
    if hashlib.sha256(content).hexdigest() != SNAPSHOT_SHA:
        raise ValueError('Export 2025 modifié. Examiner les sources avant remplacement.')
    if not SNAPSHOT.exists() or gzip.decompress(SNAPSHOT.read_bytes()) != content:
        atomic(SNAPSHOT, gzip.compress(content, compresslevel=6, mtime=0))



def targets():
    # Coordinates are geographic centres of agricultural regions, not station coordinates.
    weights = Counter()
    with (ROOT / 'data/rpg.csv').open() as stream:
        table = csv.reader(stream)
        if next(table) != ['dep', 'pra', 'year', 'crop', 'area_ha']:
            raise ValueError('En-tête RPG modifié')
        for dep, pra, vintage, _, hectares in table:
            if vintage != '2025' or not pra.startswith(dep):
                raise ValueError('Vérifier la pondération RPG')
            weights[pra] += float(hectares)
    if not weights:
        raise ValueError('Pondération RPG absente')
    geometry = json.loads((ROOT / 'static/data/small-regions.json').read_bytes())
    centers, geometry_by_region = defaultdict(list), {}
    for feature in geometry['features']:
        p = feature['properties']
        pra = p['code_pra']
        geometry_by_region[pra] = json.dumps(feature['geometry'])
        centers[pra[:2]].append((*p['geo_point_2d'], weights[pra]))
    if set(weights) - set(geometry_by_region):
        raise ValueError('Région du RPG absente de la carte')
    points = {}
    for dep, group in centers.items():
        total = sum(v[2] for v in group)
        points[dep] = [sum(v[i] * (v[2] if total else 1) for v in group) / (total or len(group))
                       for i in range(2)]
    dominant = {pra[:2]: geometry_by_region[pra] for pra, w in weights.items()
                if 2*w > sum(g[2] for g in centers[pra[:2]])}
    return points, dominant


def distance(x, y):
    return 111.2 * hypot(x[0]-y[0], (x[1]-y[1])*cos(radians((x[0]+y[0])/2)))


def location(post):
    return post['lat'], post['lon']


def candidates(dep, stream, split):
    by_id, positions = {}, {}
    for row in stream:
        code, name, lat, lon, alt, day, rain, tn, tx = row.split(b';')
        if len(code) != 8 or not code.startswith(dep.encode()):
            raise ValueError(f'Identifiant de poste inattendu en {dep} {code}')
        pos = DATES[day]
        if code not in by_id:
            by_id[code] = {}
        obs = by_id[code]
        if pos in obs:
            raise ValueError(f'Observation dupliquée {code} {day}')
        obs[pos] = (tn, tx, rain)
        positions[code] = (name, lat, lon, alt)
    result = {}
    for code, observations in by_id.items():
        name, lat, lon, alt = positions[code]
        key = code.decode()
        place = dep
        if dep == '20':
            # NUM_POSTE uses the former 20 prefix plus the commune's 3 last digits.
            place = split.get(key[2:5])
            if not place:
                continue
        result[key] = (dict(id=key, name=name.decode(), lat=float(lat), lon=float(lon),
                            alt=int(alt), days=len(observations), dep=place), observations)
    return result


def choose(pool, point, dominant=None):
    if not pool:
        raise ValueError('Poste local absent')
    # Prefer continuous records. At most 1% gaps if any such station exists.
    best = max(item[0]['days'] for item in pool.values())
    threshold = min(0.99*len(DAYS), best)
    eligible = [r for r in pool.values() if r[0]['days'] >= threshold]
    if dominant:
        import shapely
        basin = shapely.from_geojson(dominant)
        inside = [r for r in eligible if shapely.contains_xy(basin, r[0]['lon'], r[0]['lat'])]
        if inside:
            eligible = inside

    def cost(item):
        meta = item[0]
        return (distance(point, location(meta)) + (len(DAYS)-meta['days']) / 4, meta['id'])

    main, obs = min(eligible, key=cost)
    series = [obs.get(i) for i in range(len(DAYS))]
    replacements = {}

    def metric(item):
        other = item[0]
        return (distance(location(main), location(other))+abs(other['alt']-main['alt'])/100, other['id'])

    backups = sorted(pool.values(), key=metric)
    for i, value in enumerate(series):
        if value is not None:
            continue
        for station, available in backups:
            if i in available:
                series[i] = available[i]
                replacements[DAYS[i]] = station['id']
                break
    meta = dict(main, distance=round(distance(point, location(main)), 1), replacements=replacements)
    return meta, [validated(value) if value else None for value in series]


def validated(triplet):
    tn, tx, rain = (round(float(v)*10) for v in triplet)
    if not (-550 <= tn <= tx <= 550 and 0 <= rain <= 10000):
        raise ValueError(f'Valeurs physiques invalides {triplet}')
    return tn, tx, rain


def reduce_dep(task):
    dep, parts, extra, points, split, dominant = task
    manifests = []

    def lines():
        for _, first, last, url, dt in sorted(parts):
            path = CACHE / f'{dep}-{first}-{last}.csv.gz'
            info = json.loads(path.with_suffix('.json').read_bytes())
            if (info['url'] != url or info['date'] != dt
                    or hashlib.sha256(path.read_bytes()).hexdigest() != info['sha256']):
                raise ValueError('Cache incomplet ou modifié ' + path.name)
            manifests.append([url, dt, info['raw']])
            with gzip.open(path) as rows:
                yield from rows
        yield from extra

    posts = candidates(dep, lines(), split)
    result = {}
    for code in (['2A', '2B'] if dep == '20' else [dep]):
        pool = {key: value for key, value in posts.items() if value[0]['dep'] == code}
        if pool:
            result[code] = choose(pool, points[code], dominant.get(code))
    return result, manifests


def archive():
    digest = hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()
    series = defaultdict(list)
    urls = {}
    check = hashlib.sha256()
    with gzip.open(SNAPSHOT) as fp:
        for line in fp:
            check.update(line)
            if line.startswith(b'#'):
                dep, url, dt, code = line[1:].decode().strip().split(';')
                urls[dep] = [url, dt, code]
            else:
                series[dep].append(line)
    if check.hexdigest() != SNAPSHOT_SHA:
        raise ValueError('Copie de transition 2025 modifiée')
    if set(urls) != set(DEPS):
        raise ValueError('Archives 2025 incomplètes')
    return series, urls, digest


def build(jobs, workers):
    points, dominant = targets()
    split = {c[0][-3:]: c[0][:2] for c in json.loads(COMMUNES.read_bytes()) if c[0][:2] in ('2A', '2B')}
    inputs = defaultdict(list)
    for job in jobs:
        inputs[job[0]].append(job)
    missing = {}
    for dep in DEPS:
        coverage = Counter(y for _, first, last, _, _ in inputs[dep] for y in range(first, last+1))
        if max(coverage.values(), default=0) > 1:
            raise ValueError(f'Années chevauchantes {dep}')
        missing[dep] = set(range(START, END+1)) - set(coverage)
        if missing[dep] - {2025}:
            raise ValueError(f'Années manquantes {dep} {missing[dep]}')
    extra, sources, result = {}, [], {}
    if any(missing.values()):
        extra, urls, snapshot_sha = archive()
        sources = [urls[d] for d in DEPS if missing[d]]
        sources.append([SNAPSHOT.name, '2025', snapshot_sha])
    tasks = []
    for dep in DEPS:
        keys = ('2A', '2B') if dep == '20' else (dep,)
        areas = {key: dominant[key] for key in keys if key in dominant}
        rows = extra[dep] if missing[dep] else []
        tasks.append((dep, inputs[dep], rows, points, split, areas))
    with ProcessPoolExecutor(workers) as pool:
        for data, manifest in pool.map(reduce_dep, tasks):
            result.update(data)
            sources.extend(manifest)
    if set(result) != set(points):
        raise ValueError(f'Département sans poste {set(points)-set(result)}')
    series, stations = {}, {}
    for dep, (main, rows) in sorted(result.items()):
        for i, day in enumerate(rows):
            if day is not None:
                continue
            nearby = [(distance(location(main), location(m)), d, m, values[i])
                      for d, (m, values) in result.items() if values[i] and DAYS[i] not in m['replacements']]
            dist, code, replacement, weather = min(nearby)
            if dist > 100:
                raise ValueError(f'Poste trop éloigné {dep} {DAYS[i]} {code}')
            main['replacements'][DAYS[i]] = replacement['id']
            rows[i] = weather
        stations[dep] = main
        for year in range(START, END+1):
            values = rows[OFFSETS[year]:OFFSETS[year+1]]
            series.setdefault(str(year), {})[dep] = [v for field in zip(*values) for v in field]
    if len(stations) != 96:
        raise ValueError('Couverture métropolitaine incomplète')
    sources.sort()
    report = dict(source=hashlib.sha256(json.dumps(sources).encode()).hexdigest(),
                  sources=sources, series=series, stations=stations)
    return json.dumps(report, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--workers', type=int, default=5, choices=range(1, 9))
    parser.add_argument('--snapshot-2025', action='store_true',
                        help='Préparer le complément 2025 des fichiers de transition, avec DuckDB')
    args = parser.parse_args()
    meta = CACHE / 'metadata.json'
    if not args.offline:
        payload = fetch(CATALOG)
        if json.loads(payload)['license'] != 'lov2':
            raise SystemExit('Relire la licence avant mise à jour')
        atomic(meta, payload)
    catalog = json.loads(meta.read_bytes())
    if args.snapshot_2025:
        if args.offline or args.check:
            raise SystemExit('Le complément Parquet exige un accès réseau')
        snapshot(CACHE, catalog)
        return
    jobs = list(resources(catalog))
    if not args.offline:
        with ProcessPoolExecutor(args.workers) as pool:
            list(pool.map(extract, jobs))
    content = build(jobs, args.workers)
    if args.check:
        if gzip.decompress(OUT.read_bytes()) != content:
            raise SystemExit('Données quotidiennes à actualiser')
    else:
        atomic(OUT, gzip.compress(content, compresslevel=6, mtime=0))
    print(f'{len(DAYS)} jours × 96 départements de {START} à {END}')


if __name__ == '__main__':
    main()
