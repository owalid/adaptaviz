#!/usr/bin/env python3
"""Associe les centres communaux de l'API Géo aux petites régions agricoles."""

import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import json
from math import floor
from pathlib import Path
import re
import subprocess
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parents[1]
API = "https://geo.api.gouv.fr/communes?fields=nom,code,centre,codeDepartement&format=json"
PRA = ROOT / "static/data/small-regions.json"
OUTPUT = ROOT / "web/public/data/communes.json"
DEPARTMENTS = {f"{i:02}" for i in range(1, 96) if i != 20} | {"2A", "2B"}


def inside_ring(x, y, ring):
    """Test de parité du rayon horizontal. Une frontière renvoie None."""
    inside = False
    ax, ay = ring[-1]
    for bx, by in ring:
        if ay <= y <= by or by <= y <= ay:
            cross = (x - ax) * (by - ay) - (y - ay) * (bx - ax)
            if cross == 0 and min(ax, bx) <= x <= max(ax, bx):
                return None
            if (ay > y) != (by > y) and (cross < 0) == (by > ay):
                inside = not inside
        ax, ay = bx, by
    return inside


def spatial_index(features):
    """Filtre les candidats par dalles de 0,5 degré, sans arrondir les coordonnées."""
    index = defaultdict(list)
    for feature in features:
        code = feature["properties"]["code_pra"]
        if code[:2] not in DEPARTMENTS or not re.fullmatch(r".{2}[0-9]{3}", code):
            raise ValueError(f"Code PRA invalide pour {code}")
        geom = feature["geometry"]
        if geom["type"] not in ("Polygon", "MultiPolygon"):
            raise ValueError(f"Géométrie inattendue pour {code}")
        polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for polygon in polygons:
            xs, ys = zip(*polygon[0])
            west, east, south, north = min(xs), max(xs), min(ys), max(ys)
            for i in range(floor(west * 2), floor(east * 2) + 1):
                for j in range(floor(south * 2), floor(north * 2) + 1):
                    index[i, j].append((west, east, south, north, code, polygon))
    return index


def locate(index, x, y):
    matches = set()
    tile = (floor(2 * x), floor(2 * y))
    for west, east, south, north, code, polygon in index.get(tile, ()):
        if west <= x <= east and south <= y <= north and inside_ring(x, y, polygon[0]):
            if all(inside_ring(x, y, hole) is False for hole in polygon[1:]):
                matches.add(code)
    return matches.pop() if len(matches) == 1 else None


def build_index(records, features):
    index = spatial_index(features)
    rows = []
    seen = set()
    for record in records:
        code, name, department = record["code"], record["nom"], record["codeDepartement"]
        if department not in DEPARTMENTS:
            if not re.fullmatch(r"9[78][0-9]", department):
                raise ValueError(f"Département inconnu pour {code}")
            continue
        if (not re.fullmatch(department + r"[0-9]{3}", code)
                or not isinstance(name, str) or not name.strip() or code in seen):
            raise ValueError(f"Commune invalide ou dupliquée pour {code}")
        seen.add(code)
        point = record["centre"]
        x, y = point["coordinates"]
        if (point["type"] != "Point" or type(x) not in (int, float)
                or type(y) not in (int, float) or not (-6 <= x <= 10 and 41 <= y <= 52)):
            raise ValueError(f"Centre invalide pour {code}")
        rows.append([code, name, locate(index, x, y), x, y])

    if len(rows) < 34000 or {code[:2] for code in seen} != DEPARTMENTS:
        raise ValueError("Jeu de communes métropolitaines incomplet")
    if sum(row[2] is None for row in rows) > len(rows) * 0.01:
        raise ValueError("Plus de 1 % des centres sans PRA, vérifier les géométries")
    return sorted(rows)


def check_cog(rows, path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        expected = {(r["COM"], r["LIBELLE"]) for r in csv.DictReader(file)
                    if r["TYPECOM"] == "COM" and r["DEP"] in DEPARTMENTS}
    differences = expected ^ {(row[0], row[1]) for row in rows}
    if differences:
        raise ValueError(f"Écart avec le COG sur {len(differences)} couples code/nom, "
                         f"dont {sorted(differences)[:3]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="copie JSON brute de l'API pour une reprise hors ligne")
    parser.add_argument("--cog", type=Path, help="vérifier les codes et noms dans le CSV des communes Insee")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    raw = args.source.read_bytes() if args.source else subprocess.check_output([
        "curl", "--fail", "--show-error", "--silent", "--compressed",
        "--max-time", "60", "--retry", "2", API,
    ])
    rows = build_index(json.loads(raw), json.loads(PRA.read_bytes())["features"])
    if args.cog:
        check_cog(rows, args.cog)
    data = (json.dumps(rows, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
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
    unknown = sum(row[2] is None for row in rows)
    mismatches = sum(1 for code, _, pra, *_ in rows if pra and code[:2] != pra[:2])
    print(f"{len(rows)} communes, dont {unknown} sans PRA et {mismatches} en PRA d'un autre département.")
    print(f"SHA-256 source {sha256(raw).hexdigest()}")
    print(f"SHA-256 sortie {sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
