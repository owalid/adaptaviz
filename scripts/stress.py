"""CCKP monthly ERA5 reanalysis and CMIP6 climate stress indicators by PRA."""
import argparse
import calendar
import hashlib
import io
import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import h5py
import numpy as np
from scipy.io import netcdf_file

if __package__:
    from . import climate as c
else:
    import climate as c

CACHE = c.ROOT / '.cache/era5'
YEARS = range(2010, 2026)
EXTRA = ('tasmin', 'tasmax', 'hd30', 'fd')
ERA = ('tas', 'pr', *EXTRA)
SPAN = '1950-2025'
X = int((c.LON[0]+180)*4)
Y = int((c.LAT[0]+90)*4)


def url_era(v):
    model = 'era5-x0.25-historical'
    return (f'https://wbg-cckp.s3.amazonaws.com/data/era5-x0.25/{v}/{model}/'
            f'timeseries-{v}-monthly-mean_era5-x0.25_{model}_timeseries_mean_{SPAN}.nc')


def locate(v):
    """Check the indexed dimensions of the large uncompressed ERA5 time series."""
    url = url_era(v)
    headers, header = c.read_range(url, 0, 65535)
    size = int(headers['content-range'].split('/')[-1])
    info = dict(url=url, etag=headers['etag'], modified=headers['last-modified'])
    if header[:4] != b'CDF\x01' or not len(header) < size < 2**32:
        raise ValueError(f'Format ERA5 inattendu pour {v}')
    with tempfile.TemporaryFile() as tmp:
        tmp.write(header)
        tmp.truncate(size)
        tmp.seek(0)
        with netcdf_file(tmp, 'r', mmap=True) as f:
            if (f.wb_collection_label != b'era5-x0.25' or f.wb_period_label != SPAN.encode()
                    or f.wb_variable_label != v.encode() or f.wb_aggregation_label != b'monthly'
                    or not np.array_equal(f.variables['lat'][Y:Y+len(c.LAT)], c.LAT)
                    or not np.array_equal(f.variables['lon'][X:X+len(c.LON)], c.LON)
                    or f.variables['time'].units != b'days since 1850-01-01 00:00:00'
                    or f.variables['time'][0] != (date(1950, 1, 16)-date(1850, 1, 1)).days):
                raise ValueError(f'Métadonnées ERA5 inattendues pour {v}')
            field = f.variables[f'timeseries-{v}-monthly-mean']
            units = b'degC' if v.startswith('tas') else b'mm' if v == 'pr' else b'days'
            try:
                offset = field.data.ctypes.data - f._mm_buf.ctypes.data
                stride, row, col = field.data.strides
                n = (YEARS.stop-1950)*12
                if (field.shape != (n, 721, 1440) or field.data.dtype != '>f4' or field.units != units
                        or row != 1440*4 or col != 4 or offset+(n-1)*stride+721*row != size):
                    raise ValueError(f'Grille ERA5 inattendue pour {v}')
            finally:
                del field
    return info, offset, stride, row


def save_cache(dest, info, values):
    with tempfile.NamedTemporaryFile(dir=CACHE, delete=False) as tmp:
        np.savez_compressed(tmp, info=json.dumps(info), values=values)
    Path(tmp.name).replace(dest)


def past(v, year, layout):
    dest = CACHE/f'{v}-{year}.npz'
    if dest.exists():
        with np.load(dest, allow_pickle=False) as data:
            info = json.loads(str(data['info']))
            if info['url'] == url_era(v) and (layout is None or layout[0] == info):
                return data['values'], info
    if layout is None:
        raise FileNotFoundError(dest)
    info, offset, stride, row = layout
    months = []
    for month in range(12):
        start = offset + ((year-1950)*12+month)*stride + Y*row
        _, raw = c.read_range(info['url'], start, start + row*len(c.LAT)-1, info['etag'])
        months.append(np.frombuffer(raw, dtype='>f4').reshape(len(c.LAT), -1)[:, X:X+len(c.LON)])
    values = np.stack(months)
    c.validate(values, v)
    save_cache(dest, info, values)
    print(f'ERA5 {v} {year}', flush=True)
    return values, info


def era5(pool, offline):
    layouts = {} if offline else dict(zip(ERA, pool.map(locate, ERA)))
    jobs = [(v, y) for y in YEARS for v in ERA]
    return pool.map(lambda j: past(*j, layouts.get(j[0])), jobs)


def projected(job, offline):
    """The day counts are small compressed NetCDF4 files."""
    v, scenario, period, stat = job
    if v in ('tasmin', 'tasmax'):
        return c.raster(job, offline)
    url = c.source(*job)
    dest = CACHE/(url.split('/')[-1]+'.npz')
    if not offline:
        headers, header = c.read_range(url, 0, 65535)
    if dest.exists():
        with np.load(dest, allow_pickle=False) as data:
            info = json.loads(str(data['info']))
            if info['url'] == url and (offline or info['etag'] == headers['etag']):
                return data['values'], info
    if offline:
        raise FileNotFoundError(dest)
    size = int(headers['content-range'].split('/')[-1])
    if not header.startswith(b'\x89HDF') or size > 20000000:
        raise ValueError(f'Format CCKP inattendu pour {url}')
    block = 1024*1024
    body = b''.join(c.read_range(url, start, min(start+block, size)-1, headers['etag'])[1]
                    for start in range(len(header), size, block))
    with h5py.File(io.BytesIO(header+body), 'r') as f:
        expected = dict(collection='cmip6-x0.25', aggregation='monthly', period=period,
                        variable=v, scenario=scenario, percentile=stat, model='ensemble')
        for key, value in expected.items():
            if f.attrs[f'wb_{key}_label'] != value.encode():
                raise ValueError(f'Attribut CCKP erroné : {key}')
        field = f[f'climatology-{v}-monthly-mean']
        if (field.attrs['units'] != b'days' or field.shape != (12, 721, 1440)
                or not np.array_equal(f['lat'][Y:Y+len(c.LAT)], c.LAT)
                or not np.array_equal(f['lon'][X:X+len(c.LON)], c.LON)):
            raise ValueError(f'Grille inattendue pour {url}')
        values = field[:, Y:Y+len(c.LAT), X:X+len(c.LON)]
        info = dict(url=url, etag=headers['etag'], modified=headers['last-modified'],
                    models=field.attrs['models_in_ensemble'].decode().split(','))
    c.validate(values, v)
    save_cache(dest, info, values)
    print(f'CMIP6 {v} {scenario} {period}', flush=True)
    return values, info


PERIODS = [('historical', c.REFERENCE)] + [(s, p) for s in c.SCENARIOS for p in c.PERIODS]
JOBS = [(v, s, p, 'median') for s, p in PERIODS for v in EXTRA]


def evapotranspiration(t, low, high, year=2001):
    """Monthly Hargreaves estimate, FAO 56 eq. 21, 23-25, 34 and 52."""
    if not np.all(high >= low):
        raise ValueError('Amplitude de température négative')
    phi = np.deg2rad(c.LAT)[None, :, None]
    months = range(1, 13)
    days = np.array([calendar.monthrange(year, m)[1] for m in months])[:, None, None]
    mid = np.array([date(year, m, 15).timetuple().tm_yday for m in months])[:, None, None]
    angle = 2*np.pi*mid/365
    dr = 1+.033*np.cos(angle)
    dec = .409*np.sin(angle-1.39)
    ws = np.arccos(-np.tan(phi)*np.tan(dec))
    ra = (24*60/np.pi)*.082*dr*(
        ws*np.sin(phi)*np.sin(dec)+np.cos(phi)*np.cos(dec)*np.sin(ws))
    return np.maximum(0, .0023*(t+17.8)*np.sqrt(high-low)*.408*ra*days)


def aggregate(fields, w, codes, year=None):
    for v, values in fields.items():
        c.validate(values, v)
    et0 = evapotranspiration(fields['tas'], fields['tasmin'], fields['tasmax'], year or 2001)
    layers = [et0, fields['hd30'], fields['fd']]
    if year:
        layers = [fields['tas'], fields['pr'], *layers]
    projected = w @ np.vstack(layers).reshape(len(layers)*12, -1).T
    if not np.all(np.isfinite(projected)):
        raise ValueError('Indicateurs incomplets')
    return dict(zip(codes, np.rint(projected*100).astype(int).tolist()))


def generate(offline, workers):
    CACHE.mkdir(parents=True, exist_ok=True)
    c.CACHE.mkdir(parents=True, exist_ok=True)
    features = json.loads((c.ROOT/'static/data/small-regions.json').read_text())['features']
    codes = [item['properties']['code_pra'] for item in features]
    w = c.weights(features)
    weather = json.loads((c.OUT/'climate.json').read_bytes())
    sources = json.loads((c.ROOT/'docs/cckp-sources.json').read_bytes())
    pin = {s['url']: s for s in sources}
    if weather['source'] != hashlib.sha256(c.compact(pin)).hexdigest():
        raise ValueError('Manifeste CMIP6 incompatible')
    historical, future, manifest = {}, {}, {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        series = iter(era5(pool, offline))
        for year in YEARS:
            fields = {}
            for v in ERA:
                fields[v], info = next(series)
                if manifest.setdefault(info['url'], info) != info:
                    raise ValueError('Deux versions ERA5 dans le cache')
            historical[year] = aggregate(fields, w, codes, year)
        series = iter(pool.map(lambda j: projected(j, offline), JOBS))
        for s, p in PERIODS:
            fields = {}
            fields['tas'], tinfo = c.raster(('tas', s, p, 'median'), True)
            if pin[tinfo['url']] != tinfo:
                raise ValueError('Relancer climate.py pour synchroniser les températures')
            for v in EXTRA:
                fields[v], info = next(series)
                manifest[info['url']] = info
            future[f'{s}-{p}'] = aggregate(fields, w, codes)
    digest = hashlib.sha256(c.compact(manifest)).hexdigest()
    return {
        c.ROOT/'docs/stress-sources.json': (json.dumps(list(manifest.values()), indent=2)+'\n').encode(),
        c.ROOT/'data/era5.json': c.compact(dict(source=digest, series=historical)),
        c.OUT/'stress.json': c.compact(dict(source=digest, climate=weather['source'], series=future))
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--workers', type=int, choices=range(1, 11), default=6)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for path, content in generate(args.offline, args.workers).items():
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
