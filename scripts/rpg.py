#!/usr/bin/env python3
"""Agrège les surfaces PAC du RPG par culture et petite région agricole."""

import argparse
from collections import Counter
import csv
from hashlib import file_digest, sha256
import io
from itertools import islice
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import sleep
from urllib.parse import urlencode

if __package__:
    from .communes import DEPARTMENTS, OUTPUT as COMMUNES, ROOT
else:
    from communes import DEPARTMENTS, OUTPUT as COMMUNES, ROOT


YEAR = 2025
DATASET = "8ksiaqxrgvedvg7i2slcx1nt"
API = f"https://opendata.koumoul.com/data-fair/api/v1/datasets/{DATASET}"
OUTPUT = ROOT / "data/rpg.csv"
CACHE = ROOT / ".cache/rpg" / str(YEAR)

# Notice PAC 2025, annexe 1. La précision 001 désigne la récolte en grains
# pour les grandes cultures. Les exceptions et légumes figurent dans docs/rpg.md.
CODES = {
    "ble-tendre": "BTH BTP EPE", "ble-dur": "BDH BDP", "orge": "ORH ORP",
    "avoine": "AVH AVP", "seigle": "SGH SGP", "mais": "MIS",
    "sorgho": "SOG", "riz": "RIZ", "colza": "CZH CZP", "tournesol": "TRN",
    "soja": "SOJ", "lin": "LIH LIP", "feve": "FEV FVL FVP", "lentille": "LEC",
    "pois": "PHI PPR", "pois-chiche": "PCH", "haricot": "PHS",
    "carotte": "CAR", "epinard": "EPI", "oignon": "OIG",
    "pomme-de-terre": "PTC", "tomate": "TOM",
}
CROP = {code: slug for slug, codes in CODES.items() for code in codes.split()}
FILTER = ('((code_cultu:(' + ' OR '.join(sorted(CROP)) + ') AND precision:"001")'
          ' OR (code_cultu:(PTC OR TOM) AND precision:"002"))')


def aggregation_url(dep=None):
    """Seules les sommes sont demandées, sans géométrie ni détail parcellaire."""
    params = {
        "qs": f'insee_dep:"{dep}" AND {FILTER}' if dep else FILTER,
        "field": ("insee_com" if dep else "insee_dep") + ",code_cultu",
        "metric": "sum", "metric_field": "surf_parc", "size": 0,
        "agg_size": f"1000,{len(CROP)}", "missing": "NA",
    }
    return f"{API}/values_agg?{urlencode(params)}"


def download(url):
    data = subprocess.check_output([
        "curl", "--fail", "--silent", "--show-error", "--location", "--compressed",
        "--max-time", "75", "--retry", "3", "--retry-delay", "15", url,
    ])
    return json.loads(data)


def check_source(metadata):
    if (metadata["id"] != DATASET or metadata["title"] != f"Registre parcellaire graphique (RPG) {YEAR}"
            or metadata["count"] < 9_000_000):
        raise ValueError(f"Vérifier le millésime et la couverture de la source RPG {YEAR}")


def collect(offline=False, refresh=False):
    """Réutilise seulement les réponses d'une même révision et d'une même requête."""
    metadata_file = CACHE / "source.json"
    metadata = json.loads(metadata_file.read_bytes()) if offline else download(API)
    check_source(metadata)
    if not offline:
        CACHE.mkdir(parents=True, exist_ok=True)
        metadata_file.write_text(json.dumps(metadata), encoding="utf-8")
    signature = sha256((metadata["finalizedAt"] + aggregation_url()).encode()).hexdigest()[:16]
    directory = CACHE / signature
    if not offline:
        directory.mkdir(exist_ok=True)

    def get(dep):
        path = directory / f"{dep or 'national'}.json"
        if not path.exists() or refresh:
            if offline:
                raise FileNotFoundError(f"Cache incomplet pour {path}")
            sleep(1)  # Rester sous 60 requêtes par minute sur l'API partagée.
            result = download(aggregation_url(dep))
            temp = path.with_suffix(".tmp")
            temp.write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8")
            temp.replace(path)
        return path

    control = get(None)
    paths = {dep: get(dep) for dep in sorted(DEPARTMENTS)}
    if not offline and download(API)["finalizedAt"] != metadata["finalizedAt"]:
        raise ValueError("Le RPG a changé pendant le téléchargement, relancer la collecte")
    return control, paths


def buckets(group):
    """Un total de parcelles exact est préférable à la cardinalité estimée de l'API."""
    items = group["aggs"]
    if group["total_other"] or sum(item["total"] for item in items) != group["total"]:
        raise ValueError(f"Agrégation tronquée pour {group.get('value', 'la requête')}")
    if len({item["value"] for item in items}) != len(items):
        raise ValueError("Agrégation dupliquée")
    return items


def area(item):
    # La surface RPG est donnée en hectares à deux décimales. Addition en ares.
    value = item["metric"] * 100
    if not math.isfinite(value) or value < 0 or abs(value - round(value)) > 1e-5:
        raise ValueError(f"Surface RPG invalide pour {item['value']}")
    return round(value)


def areas(group):
    result = {item["value"]: area(item) for item in buckets(group)}
    if result.keys() - CROP.keys() or sum(result.values()) != area(group):
        raise ValueError(f"Culture ou somme incohérente pour {group['value']}")
    return result


def aggregate(dep, result, regions, expected):
    """Contrôle d'abord toutes les parcelles puis isole les surfaces sans PRA sûre."""
    totals, kept, omitted = Counter(), Counter(), Counter()
    for commune in buckets(result):
        code = commune["value"]
        pra = regions.get(code)
        values = areas(commune)
        totals.update(values)
        if not pra or not pra.startswith(dep) or not code.startswith(dep):
            omitted[code] += sum(values.values())
            continue
        for culture, weight in values.items():
            if weight:
                kept[dep, pra, YEAR, CROP[culture]] += weight
    if totals != expected:
        raise ValueError(f"Écart avec les surfaces du contrôle national pour {dep}")
    return kept, omitted


def build(control, paths):
    reference = {item["value"]: areas(item) for item in buckets(json.loads(control.read_bytes()))}
    regions = {code: pra for code, _, pra, *_ in json.loads(COMMUNES.read_bytes())}
    weights, missing = Counter(), Counter()
    for dep, path in paths.items():
        rows, losses = aggregate(dep, json.loads(path.read_bytes()), regions, reference.get(dep, {}))
        weights.update(rows)
        missing.update(losses)
    if ({key[0] for key in weights} != DEPARTMENTS - {"75"}
            or {key[3] for key in weights} != set(CODES)
            or sum(missing.values()) > 0.01 * sum(weights.values())):
        raise ValueError("Vérifier la couverture départementale, les cultures et la jointure PRA")
    print(f"{len(weights)} poids sur {len({key[1] for key in weights})} PRA, "
          f"{sum(weights.values()) / 100:.2f} ha retenus, "
          f"{sum(missing.values()) / 100:.2f} ha écartés sur {len(missing)} codes communaux")
    return weights


def csv_data(weights):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["dep", "pra", "year", "crop", "area_ha"])
    for key, value in sorted(weights.items()):
        writer.writerow([*key, f"{value / 100:.2f}"])
    return stream.getvalue().encode()


# Le RPG 2019 n'a pas le champ précision. On se limite à des codes
# comparables de grandes cultures dans les deux régions de l'étude témoin.
ANCHOR = ROOT / "data/rpg-anchor.csv"
REGIONS_2019 = {"11": "75 77 78 91 92 93 94 95", "24": "18 28 36 37 41 45"}
ARCHIVES_2019 = {
    "11": "d372b293844ceeef5d1497abd093e9a0248e9ce3505a35aea00f22a1a0e2e3e7",
    "24": "c444034d071fd3f4be7fef36af27c2c7bb99b2dee8665bd71a769507e95b54c1",
}
CROP_2019 = {code: slug for code, slug in CROP.items() if slug in {
    "ble-tendre", "ble-dur", "orge", "avoine", "seigle", "mais", "colza",
    "tournesol", "soja", "lin", "lentille", "pois", "pois-chiche",
}}


def anchor_archive(region, offline, refresh):
    directory = CACHE.parent / "2019"
    archive = directory / f"R{region}.7z"
    source = archive
    if not archive.exists() or refresh:
        if offline:
            raise FileNotFoundError(archive)
        directory.mkdir(parents=True, exist_ok=True)
        name = f"RPG_2-0_SHP_LAMB93_R{region}-2019"
        url = f"https://data.geopf.fr/telechargement/download/RPG/{name}/{name}.7z"
        source = archive.with_suffix(".tmp")
        subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "600",
                        url, "-o", str(source)], check=True)
    with source.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != ARCHIVES_2019[region]:
            raise ValueError(f"Vérifier la révision de l'archive IGN R{region} 2019")
    if source != archive:
        source.replace(archive)
    return archive


def anchor_region(region, archive, features, seen):
    """Un point intérieur par parcelle. Les fichiers débordent des frontières régionales."""
    import numpy as np
    import shapely

    departments = {dep for group in REGIONS_2019.values() for dep in group.split()}
    shapes = [(f["properties"]["code_pra"], shapely.geometry.shape(f["geometry"]))
              for f in features if f["properties"]["code_pra"][:2] in departments]
    tree = shapely.STRtree([geom for _, geom in shapes])
    weights = Counter()
    source_area = 0
    codes = ", ".join(f"'{c}'" for c in sorted(CROP_2019))
    with TemporaryDirectory() as folder:
        subprocess.run(["7z", "e", "-bso0", f"-o{folder}", str(archive), "-r",
                        "PARCELLES_GRAPHIQUES.*"], check=True)
        cmd = ["ogr2ogr", "-f", "CSV", "/vsistdout/", f"{folder}/PARCELLES_GRAPHIQUES.shp",
               "-lco", "GEOMETRY=AS_WKT", "-select", "ID_PARCEL,CODE_CULTU,SURF_PARC",
               "-where", f"CODE_CULTU IN ({codes})"]
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True) as proc:
            records = csv.reader(proc.stdout)
            if next(records) != ["WKT", "ID_PARCEL", "CODE_CULTU", "SURF_PARC"]:
                raise ValueError(f"Colonnes du RPG 2019 inattendues pour R{region}")
            while batch := list(islice(records, 5000)):
                polygons, ids, crops, values = zip(*batch)
                n = len(seen)
                seen.update(ids)
                if len(seen) != n + len(ids):
                    raise ValueError(f"Doublon de parcelle dans les archives 2019 pour R{region}")
                points = shapely.point_on_surface(shapely.from_wkt(polygons))
                rows, zones = tree.query(points, predicate="within")
                unique = np.bincount(rows)[rows] == 1
                surfaces = [area({"metric": float(v), "value": c}) for v, c in zip(values, crops)]
                source_area += sum(surfaces)
                for i, j in zip(rows[unique], zones[unique]):
                    pra = shapes[j][0]
                    if surfaces[i]:
                        weights[pra[:2], pra, 2019, CROP_2019[crops[i]]] += surfaces[i]
            if proc.wait():
                raise RuntimeError(f"Échec de la lecture du RPG 2019 pour R{region}")
    kept = sum(weights.values())
    print(f"R{region} 2019, {kept / 100:.2f} ha retenus sur {source_area / 100:.2f}")
    if not kept or kept < 0.95 * source_area:
        raise ValueError(f"Couverture géographique insuffisante pour R{region}")
    return weights


def build_anchor(offline=False, refresh=False):
    features = json.loads(subprocess.check_output([
        "ogr2ogr", "-f", "GeoJSON", "/vsistdout/", str(ROOT / "static/data/small-regions.json"),
        "-t_srs", "EPSG:2154",
    ]))["features"]
    weights = Counter()
    seen = set()
    for region in REGIONS_2019:
        archive = anchor_archive(region, offline, refresh)
        weights.update(anchor_region(region, archive, features, seen))
    return weights


def compare_areas(weights):
    """Audit descriptif des superficies avant filtrage des observations de rendement."""
    by_dep = Counter()
    for (dep, _, year, crop), ares in weights.items():
        by_dep[dep, year, crop] += ares
    with (ROOT / "data/agreste.csv").open(encoding="utf-8") as file:
        saa = {(row["dep"], int(row["year"]), row["crop"]): float(row["area_ha"])
               for row in csv.DictReader(file)}
    print("Culture | Départements avec poids / SAA | Surface RPG / SAA | "
          "Départements avec ratio entre 0,5 et 2")
    for year, crop in sorted({(y, c) for d, y, c in by_dep}):
        zone = ({d for deps in REGIONS_2019.values() for d in deps.split()}
                if year == 2019 else DEPARTMENTS)
        keys = [(d, year, crop) for d in sorted(zone) if (d, year, crop) in saa]
        if not keys:
            print(f"{crop} | observation Agreste absente")
            continue
        ratio = sum(by_dep[key] for key in keys) / 100 / sum(saa[key] for key in keys)
        comparable = sum(0.5 <= by_dep[key] / 100 / saa[key] <= 2 for key in keys)
        print(f"{crop} | {sum(key in by_dep for key in keys)} / {len(keys)} | "
              f"{ratio:.1%} | {comparable}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="réutiliser exclusivement le cache")
    mode.add_argument("--refresh", action="store_true", help="recharger aussi les agrégats en cache")
    parser.add_argument("--check", action="store_true", help="vérifier le CSV sans le modifier")
    parser.add_argument("--anchor", action="store_true", help="reconstruire la référence régionale 2019")
    parser.add_argument("--compare", action="store_true", help="comparer aussi les surfaces à Agreste")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or (ANCHOR if args.anchor else OUTPUT)
    weights = (build_anchor(args.offline, args.refresh) if args.anchor
               else build(*collect(args.offline, args.refresh)))
    if args.compare:
        compare_areas(weights)
    data = csv_data(weights)
    if args.check:
        if data != output.read_bytes():
            raise SystemExit(f"Écart avec {output}")
    else:
        output.parent.mkdir(exist_ok=True, parents=True)
        output.write_bytes(data)
    print(f"{output} SHA-256 {sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
