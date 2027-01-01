"""CCKP summer days and very hot days. Reuses the V3 NetCDF readers and PRA grid."""
import argparse
import hashlib
import json
import numpy as np
from concurrent.futures import ThreadPoolExecutor

if __package__:
    from . import climate as c, stress
else:
    import climate as c
    import stress

VARIABLES = ('sd', 'hd35')


def generate(offline, workers):
    stress.CACHE.mkdir(parents=True, exist_ok=True)
    features = json.loads((c.ROOT / 'static/data/small-regions.json').read_bytes())['features']
    codes = [item['properties']['code_pra'] for item in features]
    w = c.weights(features)
    manifest, reanalysis, future = {}, {}, {}

    def combine(series):
        layers = []
        for v in VARIABLES:
            values, info = next(series)
            c.validate(values, v)
            if manifest.setdefault(info['url'], info) != info:
                raise ValueError(f'Plusieurs versions pour {v}')
            layers.append(w @ values.reshape(12, -1).T)
        return dict(zip(codes, (np.rint(np.hstack(layers) * 100).astype(int)).tolist()))

    with ThreadPoolExecutor(max_workers=workers) as pool:
        layouts = {} if offline else dict(zip(VARIABLES, pool.map(stress.locate, VARIABLES)))
        tasks = [(v, y) for y in stress.YEARS for v in VARIABLES]
        past = iter(pool.map(lambda j: stress.past(*j, layouts.get(j[0])), tasks))
        for year in stress.YEARS:
            reanalysis[year] = combine(past)
        jobs = [(v, scenario, period, 'median') for scenario, period in stress.PERIODS
                for v in VARIABLES]
        projected = iter(pool.map(lambda j: stress.projected(j, offline), jobs))
        for scenario, period in stress.PERIODS:
            future[f'{scenario}-{period}'] = combine(projected)
    source = hashlib.sha256(c.compact(manifest)).hexdigest()
    return {
        c.ROOT/'docs/extremes-sources.json': (json.dumps(list(manifest.values()), indent=2)+'\n').encode(),
        c.ROOT/'data/extremes-era5.json': c.compact(dict(source=source, series=reanalysis)),
        c.OUT/'extremes.json': c.compact(dict(source=source, series=future))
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
            path.with_suffix('.tmp').write_bytes(content)
            path.with_suffix('.tmp').replace(path)
        print(f'{path.name} · {len(content):,} octets')
