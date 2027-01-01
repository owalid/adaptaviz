"""VigiEau daily commune severity aggregated by PRA and resource, without inflating the ZIP on disk."""
import argparse
from collections import Counter
import csv
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.cache/restrictions'
OUT = ROOT / 'data/restrictions.json'
COMMUNES = ROOT / 'web/public/data/communes.json'
DATASET = 'https://www.data.gouv.fr/api/1/datasets/donnee-secheresse-vigieau/'
BASE = 'https://static.data.gouv.fr/resources/donnee-secheresse-vigieau/'
HISTORY = {
    'id': '4322064e-cfb4-4c8a-8200-7620f491ccdb',
    'url': BASE + '4322064e-cfb4-4c8a-8200-7620f491ccdb/20270101-052622/historique-communes.zip',
    'date': '2027-01-01',
    'sha1': '1a09039d84b86d0339abf32092b1dc9f7b075d1f',
}
GUIDE = {
    'id': '7a6f3c05-7164-41f5-95b5-0a9d56ddb627',
    'url': BASE + '20240426-071653/restriction-guide-secheresse.csv',
    'date': '2024-04-26',
    'sha1': '9387f2433320aefbdaf6c2c5925587f256a6b6b0',
}
YEARS = range(2013, 2026)  # Only documented years, through the last Agreste harvest.
START = date(YEARS.start, 1, 1)
END = date(YEARS.stop, 1, 1)
DAYS = [(START + timedelta(days=i)).isoformat() for i in range((END - START).days)]
WATERS = ('SUP', 'SOU')
LEVELS = {None: 0, 'vigilance': 1, 'alerte': 2, 'alerte_renforcee': 3, 'crise': 4}
# Columns are disjoint. Null means "no level reported", not documented unrestricted water.
INDICATORS = np.eye(5, dtype=np.uint16)[:, 1:]


def latest():
    raw = subprocess.check_output(['curl', '-fsSL', '--max-time', '45', DATASET])
    resource = next(r for r in json.loads(raw)['resources'] if r['id'] == HISTORY['id'])
    if (resource['title'] != 'Historique Communes' or resource['format'] != 'zip'
            or not resource['url'].startswith(BASE) or resource['checksum']['type'] != 'sha1'):
        raise ValueError('Métadonnées VigiEau modifiées')
    return dict(id=resource['id'], url=resource['url'], date=resource['last_modified'][:10],
                sha1=resource['checksum']['value'])


def matches(path, source):
    if not path.exists():
        return False
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha1').hexdigest() == source['sha1']


def cached(source, offline):
    CACHE.mkdir(parents=True, exist_ok=True)
    file = CACHE / source['url'].split('/')[-1]
    if source['id'] == HISTORY['id']:
        file = file.with_stem(f"{file.stem}-{source['sha1'][:12]}")
    if matches(file, source):
        return file
    if offline:
        raise ValueError(f'Archive VigiEau absente ou incorrecte : {file.name}')
    with NamedTemporaryFile(dir=CACHE, delete=False) as stream:
        tmp = Path(stream.name)
    try:
        subprocess.run(['curl', '-fsSL', '--retry', '2', '--max-time', '900',
                        '--output', str(tmp), source['url']], check=True)
        if not matches(tmp, source):
            raise ValueError('Empreinte data.gouv.fr incorrecte pour ' + file.name)
        tmp.replace(file)
    finally:
        tmp.unlink(missing_ok=True)
    return file


def sprinkler(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = [r for r in csv.DictReader(stream)
                if r['thematique'] == 'Irrigation' and r['concerne_exploitation'] == 'True'
                and r['usage'] == 'Irrigation par aspersion des cultures.']
    if (len(rows) != 1 or rows[0]['alerte'] != 'Interdit entre 11h et 18h.'
            or rows[0]['alerte_renforcee'] != 'Interdit entre 9h et 20h.'
            or rows[0]['crise'] != 'Interdit.'):
        raise ValueError('Relire le guide national de restriction par aspersion')
    return [18 - 11, 20 - 9, 24]


def records(stream, size=2**21):
    """Stream the pinned single-line JSON array. Fail if upstream changes the layout."""
    start = b'[{"commune":'
    if stream.read(len(start)) != start:
        raise ValueError('Structure VigiEau inconnue')
    tail = b''
    while chunk := stream.read(size):
        *rows, tail = (tail + chunk).split(b'},{"commune":')
        if len(tail) > 2**22:
            raise ValueError('Enregistrement VigiEau trop grand')
        for row in rows:
            yield row.split(b',"restrictions":', 1)
    if not tail.rstrip().endswith(b'}]'):
        raise ValueError('Archive VigiEau incomplète')
    yield tail.rstrip()[:-2].split(b',"restrictions":', 1)


def decode(payload, days=DAYS):
    rows = json.loads(payload)
    relevant = [row for row in rows if days[0] <= row['date'] <= days[-1]]
    if [row['date'] for row in relevant] != days:
        raise ValueError('Date manquante, dupliquée ou hors séquence')
    return np.array([(LEVELS[row['SUP']], LEVELS[row['SOU']]) for row in relevant], dtype='u1')


def counts(archive, mapping, ids):
    """Reuse identical daily series shared by neighbouring communes."""
    index = {code: i for i, code in enumerate(ids)}
    total = np.zeros((len(ids), len(DAYS), len(WATERS), 4), dtype=np.uint16)
    n = Counter()
    seen, histories = set(), {}
    with ZipFile(archive) as source, source.open('historique_communes.json') as stream:
        for commune, payload in records(stream):
            code = json.loads(commune)['code']
            if code in seen:
                raise ValueError('Commune en double ' + code)
            seen.add(code)
            pra = mapping.get(code)
            if pra is None:
                continue
            key = hashlib.sha256(payload).digest()
            if key not in histories:
                histories[key] = decode(payload)
            total[index[pra]] += INDICATORS[histories[key]]
            n[pra] += 1
    if sum(n.values()) < .95 * len(mapping):
        raise ValueError('Couverture communale VigiEau insuffisante')
    return total, n, len(seen)


def intervals(counts, n):
    """Return one-based inclusive dates and percentages of communes at each active level."""
    if n <= 0:
        raise ValueError('Dénominateur communal nul')
    transitions = np.flatnonzero(np.any(counts[:-1] != counts[1:], axis=1)) + 1
    result = []
    begin = 0
    for end in [*transitions.tolist(), len(counts)]:
        row = counts[begin]
        if row.any():
            result.append([begin + 1, end, *(round(100 * int(value) / n, 2) for value in row)])
        begin = end
    return result


def generate(history=HISTORY, offline=False):
    guide = sprinkler(cached(GUIDE, offline))
    archive = cached(history, offline)
    mapping = {c: p for c, _, p, *_ in json.loads(COMMUNES.read_bytes()) if p and c[:2] == p[:2]}
    expected = Counter(mapping.values())
    ids = sorted(expected)
    if len(ids) != 714:
        raise ValueError('Vérifier la couverture des petites régions agricoles')
    total, n, seen = counts(archive, mapping, ids)
    series, summary = {}, {}
    for year in YEARS:
        begin = (date(year, 1, 1) - START).days
        end = (date(year + 1, 1, 1) - START).days
        data = total[:, begin:end]
        series[year] = {
            pra: {kind: intervals(data[i, :, w, 1:], n[pra]) for w, kind in enumerate(WATERS)}
            for i, pra in enumerate(ids) if n[pra]
        }
        summary[year] = {
            kind: dict(areas=int(np.any(data[:, :, w, 1:], axis=(1, 2)).sum()),
                       daysByLevel=data[:, :, w, :].sum(axis=(0, 1)).tolist())
            for w, kind in enumerate(WATERS)
        }
    return dict(source=history, guide=dict(**GUIDE, sprinkler=guide), communes=seen,
                coverage={p: [n[p], expected[p]] for p in ids}, summary=summary, series=series)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--offline', action='store_true', help='Vérifier le cache sans télécharger')
    source.add_argument('--latest', action='store_true', help='Utiliser la version courante du catalogue')
    parser.add_argument('--check', action='store_true', help='Comparer sans écrire')
    parser.add_argument('--output', type=Path, default=OUT)
    args = parser.parse_args()
    if args.latest and args.output.resolve() == OUT.resolve():
        parser.error('Préparer la nouvelle archive à part avec --output avant de modifier HISTORY.')
    history = latest() if args.latest else HISTORY
    data = generate(history, args.offline)
    content = (json.dumps(data, allow_nan=False, separators=(',', ':')) + '\n').encode()
    if args.check:
        if args.output.read_bytes() != content:
            raise SystemExit('Données de restrictions différentes')
    else:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        with NamedTemporaryFile(dir=args.output.parent, delete=False) as stream:
            stream.write(content)
        Path(stream.name).chmod(0o644)
        Path(stream.name).replace(args.output)
    print(f"VigiEau {history['date']} · {sum(v[0] for v in data['coverage'].values())} communes · "
          f"{len(data['series'])} ans · {len(content):,} octets")


if __name__ == '__main__':
    main()
