import csv
import json
import unittest
from urllib.parse import parse_qs, urlparse

from scripts import rpg


def commune(code, values):
    return {
        "value": code, "total": len(values), "total_other": 0,
        "metric": sum(values.values()),
        "aggs": [{"value": key, "metric": value, "total": 1} for key, value in values.items()],
    }


def response(*communes):
    return {"total": sum(c["total"] for c in communes), "total_other": 0, "aggs": communes}


class RpgTests(unittest.TestCase):
    def test_merge_winter_spring_and_reject_wrong_department_or_unknown_pra(self):
        data = response(
            commune("01001", {"BTH": 1.21, "BTP": 0.13, "EPE": 0.01, "MIS": 0}),
            commune("01002", {"BTH": 0.02}),
            commune("01003", {"FVP": 4}),
            commune("01004", {"ORH": 3.2}),
            commune("02001", {"FVL": 1}),
        )
        index = {"01001": "01042", "01002": "01042", "01004": "02042", "02001": "01042"}
        expected = {"BTH": 123, "BTP": 13, "EPE": 1, "MIS": 0, "FVP": 400, "ORH": 320, "FVL": 100}
        kept, omitted = rpg.aggregate("01", data, index, expected)
        self.assertEqual(kept, {("01", "01042", 2025, "ble-tendre"): 137})
        self.assertEqual(omitted, {"01003": 400, "01004": 320, "02001": 100})

    def test_version_filters_and_grain_only(self):
        params = parse_qs(urlparse(rpg.aggregation_url("2A")).query)
        self.assertEqual(params["size"], ["0"])
        self.assertIn('insee_dep:"2A"', params["qs"][0])
        self.assertIn('AND precision:"001"', params["qs"][0])
        self.assertEqual(params["qs"][0].split('precision:"001"')[1],
                         ') OR (code_cultu:(PTC OR TOM) AND precision:"002"))')
        self.assertEqual(rpg.CROP["MIS"], "mais")
        for code in ("CHU", "MID", "MIE", "LIF", "PHF"):
            self.assertNotIn(code, rpg.CROP)
            self.assertNotIn(code, rpg.CROP_2019)
        with self.assertRaises(ValueError):
            rpg.check_source({"id": rpg.DATASET, "title": "RPG 2026", "count": 10_000_000})

    def test_fail_instead_of_publishing_partial_or_malformed_aggregations(self):
        com = commune("2A004", {"TRN": 0.2})
        for data in [
            response(dict(com, total_other=1)), response(dict(com, total=2)),
            response(dict(com, metric=3)), response(com, com),
            response(commune("2A004", {"XYZ": 0.2})),
            response(commune("2A004", {"TRN": -0.2})),
            response(commune("2A004", {"TRN": 0.204})),
            response(commune("2A004", {"TRN": 0.19})),
        ]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                rpg.aggregate("2A", data, {"2A004": "2A258"}, {"TRN": 20})

    def test_published_weights(self):
        regions = {f["properties"]["code_pra"] for f in json.loads(
            (rpg.ROOT / "static/data/small-regions.json").read_bytes()
        )["features"]}
        catalog = {c["id"] for c in json.loads((rpg.COMMUNES.parent / "crops.json").read_bytes())}
        for path, year, codes in [(rpg.OUTPUT, 2025, rpg.CROP), (rpg.ANCHOR, 2019, rpg.CROP_2019)]:
            entries = {}
            with path.open(encoding="utf-8") as file:
                for row in csv.DictReader(file):
                    key = (row["dep"], row["pra"], int(row["year"]), row["crop"])
                    self.assertNotIn(key, entries)
                    self.assertIn(key[1], regions)
                    self.assertEqual(key[0], key[1][:2])
                    self.assertEqual(key[2], year)
                    self.assertIn(key[3], catalog)
                    entries[key] = round(float(row["area_ha"]) * 100)
                    self.assertGreater(entries[key], 0)
            self.assertEqual(set(codes.values()), {k[3] for k in entries})
            self.assertEqual(rpg.csv_data(entries), path.read_bytes())
            if year == 2025:
                self.assertEqual(len(entries), 9636)
                self.assertEqual(sum(entries.values()), 1_092_100_167)
                self.assertEqual({k[0] for k in entries}, rpg.DEPARTMENTS - {"75"})
            else:
                self.assertEqual(len(entries), 897)
                self.assertEqual(sum(entries.values()), 194_477_952)
                self.assertEqual({k[0] for k in entries},
                                 {d for deps in rpg.REGIONS_2019.values() for d in deps.split()} - {"75"})
