"""Reproduce the pre-2020 Céré'Obs calendars from attributed published records."""
import argparse
import csv
from collections import defaultdict
from datetime import date
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'web/public/data/cereobs.json'
OBSERVED = ROOT / 'data/cereobs.csv'
CACHE = ROOT / '.cache/cereobs'
LAST_TRAINING_YEAR = 2019

# A revision must be re-read before updating the digitised charts.
NAQ = 'https://draaf.nouvelle-aquitaine.agriculture.gouv.fr/IMG/pdf/'
SOURCES = {
    'aquitaine': (
        NAQ + 'bsv_gc_na_aqui_43_bilan_mais_20251223.pdf',
        'ca469b746c31a2000010c105f5a88ac034bd0ca90f7485c4b938be8c58d7e77f',
    ),
    'grand-est': (
        'https://draaf.grand-est.agriculture.gouv.fr/IMG/pdf/Conjoncture_en_region_Grand_Est_cle4b65b9.pdf',
        '17ea7f838740808ec63506c5809e07189f8c18e9215a61b49e81e51ab7a2574e',
    ),
    'rivas': (
        'https://mdpi-res.com/d_attachment/remotesensing/remotesensing-16-04521/article_deploy/'
        'remotesensing-16-04521.pdf',
        '469c520b7db1037953fd07bcb6cfcd3eac9525b071d16bd9265dfcf8f9b52f20',
    ),
    'poitou': (
        NAQ + 'BSV_NA_Grandes_Cultures_PC_41_BILAN_CEREALES_20201218_cle88e71a.pdf',
        '1bb342c049d121825910036d442cc511d8c5f1f80809abf8d0eee90ad30695cf',
    ),
}
TERRITORIES = {
    'naq': ('Nouvelle-Aquitaine', '16 17 19 23 24 33 40 47 64 79 86 87'),
    'hdf': ('Hauts-de-France', '02 59 60 62 80'),
    'cvl': ('Centre-Val de Loire', '18 28 36 37 41 45'),
    'als': ('Alsace', '67 68'),
    'lor': ('Lorraine', '54 55 57 88'),
    'cha': ('Champagne-Ardenne', '08 10 51 52'),
    'pch': ('Poitou-Charentes', '16 17 79 86'),
}

# x-coordinates of month boundaries in the original embedded figures.
# y is the level at which 50% of the regional area reached the stage.
# The publication by Rivas et al. uses day of year as an explicit axis.
CURVES = {
    ('grand-est', '5', 'orge-printemps'): [(678, 121), (809, 152), (939, 182)],
    ('grand-est', '6', 'ble-tendre'): [(839, 121), (933, 152)],
    ('grand-est', '7', 'mais'): [(561, 182), (671, 213)],
    ('rivas', '15', 'ble-tendre'): [(943, 90), (1588, 170)],
    ('poitou', '5', 'ble-tendre'): [(914, 121), (1004, 152)],
    ('poitou', '5', 'orge-hiver'): [(828, 91), (918, 121)],
}


# Geography, species and harvest coverage are checked against the publication,
# including the years kept for descriptive use only, outside the scoring file.
COVERAGE = {
    ('aquitaine', 'mais', 'naq'): range(2010, 2026),
    ('grand-est', 'orge-printemps', 'cha'): range(2017, 2020),
    ('grand-est', 'ble-tendre', 'lor'): range(2017, 2020),
    ('grand-est', 'mais', 'als'): range(2017, 2020),
    ('rivas', 'ble-tendre', 'hdf'): [2019],
    ('rivas', 'ble-tendre', 'cvl'): [2019],
    ('rivas', 'ble-tendre', 'naq'): [2019],
    ('poitou', 'ble-tendre', 'pch'): [2019],
    ('poitou', 'orge-hiver', 'pch'): [2019],
}


def day_of_year(row):
    """1-based calendar day in a common non-leap year."""
    key = row['source'], row['page'], row['crop']
    if row['method'] == 'table' and key == ('aquitaine', '8', 'mais'):
        return date.fromisoformat('2001-' + row['value']).timetuple().tm_yday
    if row['method'] == 'curve' and key in CURVES:
        x = int(row['value'])
        points = CURVES[key]
        for (start, a), (end, b) in zip(points, points[1:]):
            if start <= x <= end:
                return round(a + (b-a) * (x-start) / (end-start))
    raise ValueError(f'Lecture de stade incohérente {row}')


def build(rows):
    grouped = defaultdict(dict)
    seen = set()
    for row in rows:
        crop, territory, year = row['crop'], row['territory'], int(row['year'])
        key = crop, territory, year
        allowed = COVERAGE.get((row['source'], crop, territory), ())
        if key in seen or year not in allowed:
            raise ValueError(f'Doublon ou zone invalide {key}')
        seen.add(key)
        expected = 'floraison' if crop == 'mais' else 'epiaison'
        if row['stage'] != expected:
            raise ValueError(f'Stade inattendu pour {crop}')
        day = day_of_year(row)
        if not (90 <= day <= 240):
            raise ValueError(f'Stade hors saison pour {key}')
        if year <= LAST_TRAINING_YEAR:
            grouped[crop, territory][year] = (day, row['method'])
    if len(seen) != sum(map(len, COVERAGE.values())):
        raise ValueError('Série Céré’Obs incomplète')
    crops = {}
    # Process larger administrative boundaries first, then specific subregions.
    for (crop, territory), values in sorted(grouped.items(), key=lambda item: item[0][1] == 'pch'):
        records = crops.setdefault(crop, {'departments': {}})['departments']
        label, deps = TERRITORIES[territory]
        summary = {
            'day': int(median(v[0] for v in values.values()) + .5),
            'years': len(values),
            'first': min(values),
            'last': max(values),
            'label': label,
            'approximate': any(v[1] == 'curve' for v in values.values()),
        }
        for dep in deps.split():
            # Prefer the historical subregion when both it and its parent are available.
            if dep in records and territory != 'pch':
                raise ValueError(f'Chevauchement géographique {crop} {dep}')
            records[dep] = summary
    return crops


def generate():
    with OBSERVED.open(encoding='utf-8', newline='') as stream:
        crops = build(csv.DictReader(stream))
    data = {
        'source': 'FranceAgriMer · Céré’Obs',
        'through': LAST_TRAINING_YEAR,
        'crops': crops,
    }
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode()


def verify_sources(offline):
    CACHE.mkdir(exist_ok=True, parents=True)
    for name, (url, digest) in SOURCES.items():
        dest = CACHE / (name + '.pdf')
        content = dest.read_bytes() if offline else subprocess.check_output(
            ['curl', '-fsSL', '--retry', '2', '--max-time', '90', url])
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError(f'Source modifiée, relire les figures avant intégration : {url}')
        if not offline:
            dest.write_bytes(content)
        print(name, digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--verify-sources', action='store_true', help='Contrôler les publications originales')
    parser.add_argument('--offline', action='store_true', help='Vérifier les PDF déjà en cache')
    args = parser.parse_args()
    if args.verify_sources or args.offline:
        verify_sources(args.offline)
    content = generate()
    if args.check:
        if OUT.read_bytes() != content:
            raise SystemExit('Recalculer cereobs.json')
    else:
        OUT.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.NamedTemporaryFile(dir=OUT.parent, delete=False) as tmp:
            tmp.write(content)
        Path(tmp.name).chmod(0o644)
        Path(tmp.name).replace(OUT)
    print({k:len(v['departments']) for k,v in json.loads(content)['crops'].items()})


if __name__ == '__main__':
    main()
