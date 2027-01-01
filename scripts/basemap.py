#!/usr/bin/env python3
"""Extrait le fond de carte local Natural Earth avec Shapely 2.1+ et GEOS 3.12+."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile

import shapely
from shapely.geometry import mapping, shape


VERSION = "v5.1.2"
URL = f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/{VERSION}/geojson"
HASHES = {
    "admin_0_countries": "239eec57ac17f100a11e2536cffc56752c318b50ae765b0918ff7aab4ce8f255",
    "rivers_lake_centerlines": "bb854a900ecbd3b408df46d5e16e3e0f974ba55993f9d8b5c26e855273c0905a",
    "rivers_europe": "90712202ac46985812e90840df9acd5101599a9c649868d5bc55ee96c2fedd4c",
    "lakes": "2d036f53dedec578001c5c30c2959ee7d4eebc1306900fa4367c49929ec8f2d9",
    "lakes_europe": "b4dd9e7a5edd0d07b54768b5404d1ebe77f80b9d579c85fff65f90cf50369769",
}
EXTENT = shapely.box(-14, 35, 18, 57)
TOLERANCE = 0.008
OUTPUT = Path(__file__).resolve().parents[1] / "web/public/data/basemap.json"


def clipped(layer, source):
    filename = f"ne_10m_{layer}.geojson"
    raw = (source / filename).read_bytes() if source else subprocess.check_output([
        "curl", "--fail", "--show-error", "--silent", "--compressed",
        "--max-time", "120", "--retry", "2", f"{URL}/{filename}",
    ])
    if sha256(raw).hexdigest() != HASHES[layer]:
        raise ValueError(f"Empreinte inattendue de {filename}")
    for feature in json.loads(raw)["features"]:
        geometry = feature["geometry"]
        if not geometry or not geometry["coordinates"]:
            continue
        clipped_geometry = shape(geometry).intersection(EXTENT)
        if not clipped_geometry.is_empty:
            yield feature["properties"], clipped_geometry


def collection(rows, allowed):
    features = []
    for properties, geom in rows:
        if (geom.geom_type not in allowed or not geom.is_valid
                or geom.is_empty or not EXTENT.covers(geom)):
            raise ValueError(f"Géométrie invalide pour {properties}")
        features.append({"type": "Feature", "properties": properties, "geometry": mapping(geom)})
    if not features:
        raise ValueError("Couche vide")
    return {"type": "FeatureCollection", "features": features}


def build(source):
    # La simplification collective garde les frontières communes identiques.
    countries = {props["NAME_FR"]: geom for props, geom in clipped("admin_0_countries", source)}
    original = list(countries.values())
    if not shapely.coverage_is_valid(original):
        raise ValueError("Frontières initiales incohérentes")
    shapes = shapely.coverage_simplify(original, TOLERANCE)
    shapes = shapely.orient_polygons(shapely.set_precision(shapes, 0.0001), exterior_cw=True)
    if not shapely.coverage_is_valid(shapes):
        raise ValueError("Frontières simplifiées incohérentes")
    result = {"countries": collection(
        (({"name": name}, geom) for name, geom in zip(countries, shapes)),
        {"Polygon", "MultiPolygon"},
    )}

    france = countries["France"]
    shapely.prepare(france)
    for key, base in (("rivers", "rivers_lake_centerlines"), ("lakes", "lakes")):
        rows = []
        for layer in (base, f"{key}_europe"):
            for props, geom in clipped(layer, source):
                if layer != base and not france.intersects(geom):
                    continue
                shape_out = shapely.set_precision(geom.simplify(TOLERANCE), 0.0001)
                rows.append(({"rank": int(props["scalerank"])}, shape_out))
        types = {"LineString", "MultiLineString"} if key == "rivers" else {"Polygon", "MultiPolygon"}
        result[key] = collection(rows, types)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="répertoire des GeoJSON pour une reprise hors ligne")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    result = build(args.source)
    data = (json.dumps(result, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    temp = NamedTemporaryFile(dir=args.output.parent, delete=False)
    path = Path(temp.name)
    try:
        with temp:
            temp.write(data)
        path.chmod(0o644)
        path.replace(args.output)
    finally:
        path.unlink(missing_ok=True)
    print({key: len(layer["features"]) for key, layer in result.items()})
    print(f"{len(data)} octets, SHA-256 {sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
