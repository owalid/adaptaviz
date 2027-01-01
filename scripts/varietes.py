"""Reconstruct cultivar calendars from checked ARVALIS and Terres Inovia references."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / 'data/varietes.csv'
OUT = ROOT / 'web/public/data/varietes.json'
CACHE = ROOT / '.cache/varietes'

# Published table, page number (starting at 1) and SHA-256 of the entire PDF.
SOURCES = {
    'mais': (
        'https://www.arvalis.fr/file-download/download/public/246870', 2,
        'd8ab9112602e580a4f8f1e6a3b93c54e8363e4f87c994b3f25c259f73c906026',
    ),
    'degres': (
        'https://www.perspectives-agricoles.com/sites/default/files/imported_files/424_4139728755308366996.pdf', 3,
        '4f3b8d0205403a204f1288d6060999560405a816c4ca0bae838db2798d0c2010',
    ),
    'semis': (
        'https://www.arvalis.fr/file-download/download/public/259486', 11,
        'fde14c78f84692dcf05b26209f06cfc2a7ced002c78e7d9ce9a767fb9407c54c',
    ),
    'ble-tendre': (
        'https://www.arvalis.fr/sites/default/files/imported_files/premiers_resultats_bth_alsace%206419864591931236855.pdf', 5,
        '7abf18d48ef3a15b2c6952ad94880e83e5b33a09f61d977f11c47e84ce19bf26',
    ),
    'ble-dur': (
        'https://www.arvalis.fr/file-download/download/public/202868', 8,
        'ba7e997aa5da1e71a6e6a7fd3d4a3ff1508240a4d6a73c02e3e6d380558cc5d6',
    ),
    'colza-2021': (
        'https://www.myvar.fr/uploads/media/document/0001/01/0c1efeb103e5616d52064262b3b8e1a0ed8388a4.pdf', 4,
        'e77fad34b7dfebe7a42c325a3b6f805f99a19723c37a936c7de79274452afd23',
    ),
}
REFERENCES = {
    'ble-tendre': ('Moyenne des sept essais de 2018', 'ble-tendre', 9),
    'ble-dur': ('Miradoux', 'ble-dur', 3),
    'colza': ('DK Exception', 'colza-2021', 7),
}
FIELDS = ('crop,id,label,flower_min,flower_max,g35_min,g35_max,g32_min,g32_max,'
          'offset_min,offset_max').split(',')


def link(key):
    url, page, _ = SOURCES[key]
    return f'{url}#page={page}'


def interval(row, key, low, high):
    a, b = int(row[key + '_min']), int(row[key + '_max'])
    if not low <= a <= b <= high:
        raise ValueError(f"Plage incorrecte pour {row['id']} et {key}")
    return [a, b]


def midpoint(bounds):
    # Round half days or half degrees away from zero.
    total = sum(bounds)
    return (1 if total >= 0 else -1) * ((abs(total) + 1) // 2)


def build(rows):
    maize = dict(source=link('mais'), base=6, cap=30, sowingDay=115,
                 method=link('degres'), sowingSource=link('semis'), groups={})
    result = {'mais': maize}
    for crop, (reference, source, _) in REFERENCES.items():
        result[crop] = dict(reference=reference, source=link(source), groups={})
    for row in rows:
        if set(row) != set(FIELDS) or None in row.values():
            raise ValueError('Colonnes de calendrier invalides')
        crop, code, label = row['crop'], row['id'], row['label']
        if crop not in result or not re.fullmatch(r'[A-Za-z0-9-]+', code) or not label.strip():
            raise ValueError(f'Variété incorrecte {crop} {code}')
        groups = result[crop]['groups']
        if code in groups or any(x['label'] == label for x in groups.values()):
            raise ValueError(f'Doublon {crop} {code}')
        item = {'label': label}
        if crop == 'mais':
            if row['offset_min'] or row['offset_max']:
                raise ValueError('Décalage en jours inattendu pour le maïs')
            for key, field in [('flower', 'flower'), ('dryDown', 'g35'), ('maturity', 'g32')]:
                bounds = interval(row, field, 1, 3000)
                item[key + 'Range'] = bounds
                item[key] = midpoint(bounds)
                if groups and item[key] <= next(reversed(groups.values()))[key]:
                    raise ValueError('Ordre de précocité incorrect')
            if not item['flowerRange'][1] < item['dryDownRange'][0] < item['maturityRange'][0]:
                raise ValueError('Ordre des stades maïs incorrect')
            if item['dryDownRange'][1] >= item['maturityRange'][1]:
                raise ValueError('Ordre des humidités du grain incorrect')
        else:
            if any(row[k] for k in FIELDS[3:9]):
                raise ValueError('Sommes thermiques inattendues hors maïs')
            item['offsetRange'] = interval(row, 'offset', -30, 30)
            item['offset'] = midpoint(item['offsetRange'])
        groups[code] = item
    if list(maize['groups']) != [f'G{i}' for i in range(6)]:
        raise ValueError('Groupes maïs incomplets ou désordonnés')
    for crop, (reference, _, count) in REFERENCES.items():
        values = list(result[crop]['groups'].values())
        if len(values) != count or not any(v['offset'] == 0 and
                                         (crop == 'ble-tendre' or reference == v['label']) for v in values):
            raise ValueError(f'Témoin ou effectif incorrect pour {crop}')
    return result


def generate():
    with TABLE.open(encoding='utf-8', newline='') as stream:
        catalog = build(csv.DictReader(stream))
    return (json.dumps(catalog, ensure_ascii=False, separators=(',', ':')) + '\n').encode()


def verify_sources(offline):
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, (url, _, sha) in SOURCES.items():
        dest = CACHE / (name + '.pdf')
        content = dest.read_bytes() if offline else subprocess.check_output(
            ['curl', '-fsSL', '--retry', '2', '--max-time', '90', url])
        if not content.startswith(b'%PDF-') or hashlib.sha256(content).hexdigest() != sha:
            raise ValueError(f'Publication modifiée, relire les données variétales de {url}')
        if not offline:
            dest.write_bytes(content)
        print(name, sha)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--verify-sources', action='store_true', help='Vérifier les six PDF publiés')
    source.add_argument('--offline', action='store_true', help='Vérifier les six PDF du cache')
    flags = parser.parse_args()
    if flags.verify_sources or flags.offline:
        verify_sources(flags.offline)
    data = generate()
    if flags.check:
        if data != OUT.read_bytes():
            raise SystemExit('Recalculer varietes.json')
    else:
        OUT.parent.mkdir(exist_ok=True, parents=True)
        with NamedTemporaryFile(dir=OUT.parent, delete=False) as tmp:
            tmp.write(data)
        Path(tmp.name).chmod(0o644)
        Path(tmp.name).replace(OUT)
    print({k: len(v['groups']) for k, v in json.loads(data).items()})
