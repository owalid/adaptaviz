"""Rejoue les contrôles du prototype au commit 85a9d7f, sans réseau ni dépendance."""

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "score/data"
STATIC = ROOT / "static/data"
EPS = 1e-8  # Les scores publiés sont arrondis à dix décimales.
FIELDS = ("Score_T", "Score_P", "Score_Tot")
THRESHOLDS = ("Temp_Abs_Min", "temp_opt_min", "Temp_Opt_Max", "Temp_Abs_Max",
              "Rain_Abs_Min", "Rain_Opt_Min", "Rain_Opt_Max", "Rain_Abs_Max", "temps_pousse")


def rows(path, delimiter=",", encoding="utf-8"):
    with path.open(encoding=encoding, newline="") as stream:
        yield from csv.DictReader(stream, delimiter=delimiter)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def geography():
    features = json.loads((STATIC / "small-regions.json").read_text(encoding="utf-8"))["features"]
    areas = {f["properties"]["code_pra"]: f["properties"]["nom"] for f in features}
    points = {}
    counts = Counter()
    for row in rows(DATA / "Data_Frame_Petite_region_agricole.csv"):
        point, raw = row["Point"], row["code_pra"]
        check(point not in points, f"Point dupliqué {point}")
        points[point] = (raw, float(row["Latitude"]), float(row["Longitude"]))
        if raw != "0":
            code = (raw[:-2] if raw.endswith(".0") else raw).zfill(5)
            check(areas.get(code) == row["nom"], f"PRA incohérente {raw}")
            counts[code] += 1
    raw_codes = Counter(row[0] for row in points.values())
    print(f"PRA : {len(areas)} contours, {len(raw_codes)} codes bruts, "
          f"{len(raw_codes.keys() & areas.keys())} correspondances strictes, "
          f"{len(counts)} après normalisation, {len(areas) - len(counts)} sans point.")
    print(f"Points : {len(points)}, code 0 : {raw_codes['0']}, "
          f"25447 : {raw_codes['25447']}, 25447.0 : {raw_codes['25447.0']}.")
    print(f"Par PRA couverte : médiane {median(counts.values())}, maximum {max(counts.values())}, "
          f"{sum(v == 1 for v in counts.values())} avec un seul point, "
          f"{sum(v <= 3 for v in counts.values())} avec au plus trois.")
    return points, areas


def climate(points):
    grids = {}
    for filename, encoding in [("indices_France_REF-mensuelles.txt", "latin-1"),
                               ("indices_France_2020-2050-mensuelles.txt", "utf-8")]:
        for row in rows(DATA / filename, ";", encoding):
            point = row["Point"]
            check(points[point][1:] == (float(row["Latitude"]), float(row["Longitude"])),
                  f"Coordonnées incohérentes au point {point}")
            grid = grids.setdefault((row["Contexte"], row["Période"]), {})
            months = grid.setdefault(point, [])
            check(int(row["Mois"]) == len(months) + 1, f"Ordre des mois incorrect au point {point}")
            months.append(tuple(float(row[k]) for k in ("NORTAV", "NORTNAV", "NORTXAV", "NORRR")))
    for key, grid in grids.items():
        check(grid.keys() == points.keys() and all(len(m) == 12 for m in grid.values()),
              f"Grille incomplète {key}")
        print(f"Météo {key} : {len(grid)} points × 12 mois.")
    return grids


def exports(name, extension):
    base = STATIC / f"scores-{name}-anomaly"
    text = base.with_suffix(extension).read_text(encoding="utf-8")
    full = json.loads(text.replace("export default ", "", 1).strip().rstrip(";"))
    split = []
    for i in (1, 2):
        split.extend(json.loads(Path(f"{base}-{i}.json").read_text(encoding="utf-8")))
    result = {}
    for row in full:
        key = tuple(row[k] for k in ("Scenario", "Horizon", "Espece", "code_pra"))
        check(key not in result, f"Doublon {key}")
        result[key] = tuple(row[k] for k in FIELDS)
    missing = result.keys() - {
        (r["Scenario"], r["Horizon"], r["Espece"], r["code_pra"]) for r in split
    }
    print(f"Export {name} : {len(full)} lignes, API {len(split)}, absentes {sorted(missing)}.")
    return result


def ramp(value, low, opt_min, opt_max, high):
    # Même ordre de calcul que score.py pour reproduire le choix entre ex æquo.
    if value <= opt_min:
        slope = 1 / (opt_min - low)
        return max(0, slope * value + (1 - slope * opt_min))
    if value >= opt_max:
        slope = 1 / (opt_max - high)
        return max(0, slope * value + (1 - slope * opt_max))
    return 1


def replay(series, limits):
    """Reproduction volontaire des choix du prototype, y compris la pluie tronquée."""
    low, opt_min, opt_max, high, *rain_limits, length = limits
    monthly = []
    for temp, tmin, tmax, _ in series:
        factor = 1
        if tmin <= low:
            factor = 0.5 * tmin + (1 - 0.5 * low)
        if tmax >= high:
            factor = -0.5 * tmax + (1 + 0.5 * high)
        monthly.append(max(0, factor) * ramp(temp, low, opt_min, opt_max, high))
    monthly *= 2
    scores = [math.prod(monthly[i:i + length]) for i in range(12)]
    thermal = max(scores)
    start = scores.index(thermal)
    end = start + length
    rain = ramp(sum(m[3] for m in series[start:end]), *rain_limits)
    changed = False
    if end > 12:
        full = ramp(sum(m[3] for m in (series * 2)[start:end]), *rain_limits)
        changed = abs(thermal * (full - rain)) > EPS
    return (thermal, rain, thermal * rain), end > 12, changed


def means(values, codes):
    groups = defaultdict(list)
    for value, code in zip(values, codes):
        groups[code].append(value)
    return {code: tuple(sum(col) / len(group) for col in zip(*group))
            for code, group in groups.items()}


def compare(points, areas, grids, scores, anomalies):
    by_row = [r[0] for r in points.values()]
    ids = sorted(points, key=int)
    by_point = [points[point][0] for point in ids]
    print(f"Mêmes points par rang : {sum(a == b for a, b in zip(ids, points))}, "
          f"mêmes codes bruts : {sum(a == b for a, b in zip(by_point, by_row))}.")
    references = {}
    for path in sorted((ROOT / "score/data_ref").glob("score_ref*.csv")):
        crop = path.stem[len("score_ref"):]
        data = list(rows(path))
        check([r["Point"] for r in data] == ids, f"Ordre inattendu {path}")
        values = [tuple(float(r[k]) for k in ("Temp_score", "Pluv_score", "Total_score"))
                  for r in data]
        references[crop] = means(values, by_row), means(values, by_point)

    def differences(expected, positional, keyed, counts):
        for i, value in enumerate(expected):
            check(abs(value - positional[i]) <= EPS, "Échec de reproduction par rang")
            counts[i] += abs(value - keyed[i]) > EPS

    ref_errors = [0, 0, 0]
    for key, score in scores.items():
        _, _, crop, area = key
        implied = [s - a for s, a in zip(score, anomalies[key])]
        positional, keyed = references[crop]
        differences(implied, positional[area], keyed[area], ref_errors)
    print(f"Références reproduites par rang : {len(scores)}, "
          f"écarts par Point (T, P, total) : {ref_errors}.")

    errors = [0, 0, 0]
    n = truncated = changed = reversals = displayed = 0
    example = None
    for plant in rows(DATA / "plantes_sol.csv"):
        crop = plant["species"]
        limits = tuple(int(plant[k]) for k in THRESHOLDS)
        for (scenario, horizon), grid in grids.items():
            if scenario != "RCP2.6":
                continue
            values = []
            for point in ids:
                value, cut, impact = replay(grid[point], limits)
                values.append(value)
                truncated += cut
                changed += impact
            positional, keyed = means(values, by_row), means(values, by_point)
            for area in keyed:
                key = scenario, horizon, crop, area
                differences(scores[key], positional[area], keyed[area], errors)
                n += 1
                old = anomalies[key][2]
                new = keyed[area][2] - references[crop][1][area][2]
                if (old > EPS and new < -EPS) or (old < -EPS and new > EPS):
                    reversals += 1
                    if area in areas:
                        displayed += 1
                        candidate = (abs(new - old), key, areas[area], old, new)
                        if example is None or candidate > example:
                            example = candidate
    print(f"Projections RCP2.6 reproduites par rang : {n}, "
          f"écarts par Point (T, P, total) : {errors}, inversions de signe : {reversals}, "
          f"dont {displayed} sur les codes affichables.")
    if example is not None:
        _, key, name, old, new = example
        print(f"Inversion la plus marquée : {name} {key}, {old:+.4f} → {new:+.4f}.")
    print(f"Cycles RCP2.6 tronqués : {truncated}, dont {changed} scores totaux modifiés.")


def main():
    points, areas = geography()
    grids = climate(points)
    scores = exports("without", ".json")
    anomalies = exports("with", ".js")
    check(scores.keys() == anomalies.keys(), "Clés des exports incohérentes")
    print("Scénarios et horizons web :", sorted({k[:2] for k in scores}))
    rice = [s[2] for k, s in scores.items() if k[2] == "Riz"]
    print(f"Riz, scores totaux nuls : {rice.count(0)}/{len(rice)}.")
    compare(points, areas, grids, scores, anomalies)


if __name__ == "__main__":
    main()
