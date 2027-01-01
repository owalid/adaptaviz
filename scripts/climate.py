"""Aggregate World Bank CCKP CMIP6 monthly gridded climatologies over French PRA."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from scipy.io import netcdf_file
from scipy.sparse import csr_matrix

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'web/public/data'
CACHE = ROOT / '.cache/cckp'
BASE = 'https://wbg-cckp.s3.amazonaws.com/data/cmip6-x0.25'
SCENARIOS = ('ssp245', 'ssp126', 'ssp585')
PERIODS = ('2040-2059', '2020-2039', '2060-2079', '2080-2099')
REFERENCE = '1995-2014'
PERCENTILES = ('median', 'p10', 'p90')
LAT = np.arange(41, 52, .25)
LON = np.arange(-6, 11, .25)


def source(variable, scenario, period, stat):
    model = f'ensemble-all-{scenario}'
    prefix = f'climatology-{variable}-monthly-mean_cmip6-x0.25'
    return f'{BASE}/{variable}/{model}/{prefix}_{model}_climatology_{stat}_{period}.nc'


def read_range(url, start, end, etag=None):
    """S3 supports byte ranges. Pin every slice of one raster to the same revision."""
    cmd = ['curl', '-fsS', '--max-time', '80', '--range',
           f'{start}-{end}', '--dump-header', '-']
    if etag:
        cmd.extend(['-H', f'If-Match: {etag}'])
    # A curl retry writing to a pipe appends to a partial response. Start a
    # fresh buffer instead, so that bytes from an interrupted range never mix.
    for attempt in range(4):
        try:
            response = subprocess.check_output(cmd + [url])
            break
        except subprocess.CalledProcessError:
            if attempt == 3:
                raise
            time.sleep(2**attempt)
    length = end - start + 1
    head = response[:-length].decode('ascii')
    headers = {k.lower(): v.strip() for line in head.splitlines() if ':' in line
               for k, v in [line.split(':', 1)]}
    if not headers.get('content-range', '').startswith(f'bytes {start}-{end}/'):
        raise ValueError(f'Tranche HTTP incorrecte pour {url}')
    if etag and headers['etag'] != etag:
        raise ValueError('Le fichier distant a changé pendant le téléchargement')
    return headers, response[-length:]


def layout(header, size, variable, scenario, period, stat):
    """Read the actual NetCDF-3 array layout, without loading a 50 MB world raster."""
    if header[:4] != b'CDF\x01' or not len(header) < size < 60_000_000:
        raise ValueError('Format NetCDF ou taille inattendue')
    with tempfile.TemporaryFile() as tmp:
        tmp.write(header)
        tmp.truncate(size)
        tmp.seek(0)
        with netcdf_file(tmp, 'r', mmap=True) as f:
            expected = dict(collection='cmip6-x0.25', aggregation='monthly', period=period,
                            variable=variable, scenario=scenario, percentile=stat, model='ensemble')
            for key, value in expected.items():
                if getattr(f, f'wb_{key}_label') != value.encode():
                    raise ValueError(f'Attribut CCKP erroné : {key}')
            if (f.variables['time'].climatology_period != period.encode()
                    or f.variables['time'].calendar != b'gregorian'
                    or f.variables['time'].long_name != b'12 months of a climatological year'):
                raise ValueError('Calendrier climatologique inattendu')
            field = f.variables[f'climatology-{variable}-monthly-mean']
            try:
                units = {'tas': b'degC', 'tasmin': b'degC', 'tasmax': b'degC', 'pr': b'mm', 'hd30': b'days', 'fd': b'days'}
                if field.units != units[variable] or field.dimensions != ('time', 'lat', 'lon'):
                    raise ValueError('Unités ou dimensions incorrectes')
                if field.shape != (12, 721, 1440) or field.data.dtype != '>f4':
                    raise ValueError('La grille ou le format a changé')
                if not (np.array_equal(f.variables['lat'][:], np.arange(-90, 90.25, .25))
                        and np.array_equal(f.variables['lon'][:], np.arange(-180, 180, .25))):
                    raise ValueError('Coordonnées inattendues')
                # Only contiguous rows can be read with one request per month.
                stride, row, col = field.data.strides
                offset = field.data.ctypes.data - f._mm_buf.ctypes.data
                models = field.models_in_ensemble.decode().split(',')
            finally:
                del field
            if row != 1440 * 4 or col != 4 or offset + 11 * stride + 721 * row != size:
                raise ValueError('Disposition NetCDF non prise en charge')
            return offset, stride, row, models


def raster(job, offline):
    """Cache only the metropolitan bounding box and the upstream version."""
    variable, scenario, period, stat = job
    url = source(*job)
    dest = CACHE / (url.rsplit('/', 1)[1] + '.npz')
    if not offline:
        headers, header = read_range(url, 0, 65535)
    if dest.exists():
        with np.load(dest, allow_pickle=False) as data:
            info = json.loads(str(data['info']))
            if info['url'] == url and (offline or info['etag'] == headers['etag']):
                if not offline:
                    layout(header, int(headers['content-range'].split('/')[-1]), *job)
                return data['values'], info
    if offline:
        raise FileNotFoundError(dest)
    size = int(headers['content-range'].split('/')[-1])
    offset, stride, row, models = layout(header, size, *job)
    info = dict(url=url, etag=headers['etag'], modified=headers['last-modified'], models=models)
    values = []
    x = int((LON[0] + 180) * 4)
    for month in range(12):
        start = offset + month * stride + int((LAT[0] + 90) * 4) * row
        _, raw = read_range(url, start, start + row * len(LAT) - 1, info['etag'])
        values.append(np.frombuffer(raw, dtype='>f4').reshape(len(LAT), -1)[:, x:x+len(LON)])
    values = np.stack(values)
    validate(values, variable)
    with tempfile.NamedTemporaryFile(dir=CACHE, delete=False) as tmp:
        np.savez_compressed(tmp, info=json.dumps(info), values=values)
    Path(tmp.name).replace(dest)
    print(f'Reçu {variable} {scenario} {period} {stat}', flush=True)
    return values, info


def validate(values, variable):
    lo, hi = (-60, 55) if variable.startswith('tas') else (0, 2500 if variable == 'pr' else 31)
    if values.shape != (12, len(LAT), len(LON)) or not np.all((values >= lo) & (values <= hi)):
        raise ValueError(f'{variable} : grille incomplète ou valeurs hors plage')


def weights(features):
    """Fraction of each PRA intersecting each cell, latitude-corrected in WGS84."""
    x, y = (v.ravel() for v in np.meshgrid(LON, LAT))
    cells = shapely.box(x - .125, y - .125, x + .125, y + .125)
    tree = shapely.STRtree(cells)
    areas = shapely.make_valid(shapely.from_geojson([json.dumps(i['geometry']) for i in features]))
    rows, cols = tree.query(areas, predicate='intersects')
    parts = shapely.area(shapely.intersection(areas[rows], cells[cols]))
    shape = (len(areas), len(cells))
    if not np.allclose(np.bincount(rows, weights=parts, minlength=len(areas)), shapely.area(areas)):
        raise ValueError('Une zone dépasse la couverture du raster')
    raw = csr_matrix((parts * np.cos(np.radians(y[cols])), (rows, cols)), shape=shape)
    total = raw.sum(axis=1).A1
    if not np.all(total > 0):
        raise ValueError('Zone sans surface exploitable')
    return raw.multiply((1 / total)[:, None]).tocsr()


def compact(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()


def generate(offline, workers):
    CACHE.mkdir(parents=True, exist_ok=True)
    features = json.loads((ROOT/'static/data/small-regions.json').read_text())['features']
    codes = [item['properties']['code_pra'] for item in features]
    if len(set(codes)) != len(codes) or len(codes) != 714 or not all(
            re.fullmatch(r'(?:\d{2}|2[AB])\d{3}', c) for c in codes):
        raise ValueError('Référentiel des PRA modifié, vérifier les identifiants')
    w = weights(features)
    periods = [('historical', REFERENCE)] + [(s, p) for s in SCENARIOS for p in PERIODS]
    jobs = [(v, s, p, a) for a in PERCENTILES for s, p in periods for v in ('tas', 'pr')]
    series, provenance = {}, []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for job, (values, info) in zip(jobs, pool.map(lambda j: raster(j, offline), jobs)):
            validate(values, job[0])
            provenance.append(info)
            series[job] = w @ values.reshape(12, -1).T
    # Prepare a single publication. An incomplete download never replaces good data.
    published = {}
    for scenario, period in periods:
        stats = []
        for stat in PERCENTILES:
            t, p = (series[(v, scenario, period, stat)] for v in ('tas', 'pr'))
            stats.append(np.round(np.hstack((t, p)) * 100).astype(int))
        mid, low, high = stats
        if not np.all((low <= mid) & (mid <= high)):
            raise ValueError(f'Quantiles incohérents pour {scenario} {period}')
        key = f'{scenario}-{period}'
        published[key] = {code: [layer[i].tolist() for layer in stats] for i, code in enumerate(codes)}
    by_url = {record['url']: record for record in provenance}
    data = compact({'format': 1, 'source': hashlib.sha256(compact(by_url)).hexdigest(), 'series': published})
    return data, json.dumps(provenance, indent=2, ensure_ascii=False).encode() + b'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline', action='store_true', help='Rejouer les extraits du cache')
    parser.add_argument('--workers', type=int, choices=range(1, 11), default=5)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data, sources = generate(args.offline, args.workers)
    for path, content in [(ROOT/'docs/cckp-sources.json', sources), (OUT/'climate.json', data)]:
        if args.check:
            if path.read_bytes() != content:
                raise SystemExit(f'Différence dans {path}')
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                tmp.write(content)
            Path(tmp.name).chmod(0o644)
            Path(tmp.name).replace(path)
        print(f'{path.name} · {len(content):,} octets')


if __name__ == '__main__':
    main()
