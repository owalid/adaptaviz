import csv
import json
import math
import statistics
import unittest
from collections import Counter, defaultdict
from unittest.mock import patch

from scripts import agreste


def load(path):
    with path.open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


class ExtractionTests(unittest.TestCase):
    def test_unknown_release_rejected(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            agreste.generate(b"not the official archive")

    def test_reported_yield_and_summed_productions(self):
        # The reported yield is rounded. Rebuilding single items would change the series.
        self.assertEqual(agreste.combine([("207", "3.3", "689")])[:2], (3.3, 207))
        value, area, split = agreste.combine([
            ("2003", "136.7", "273793"), ("38024", "101", "3841263")
        ])
        self.assertEqual((value, area), (102.807, 40027))
        self.assertEqual(split, [(136.7, 2003), (101, 38024)])

    def test_missing_and_zero_are_distinct(self):
        self.assertEqual(agreste.combine([("2", "0", "0")])[:2], (0, 2))
        valid = ("12", "10", "120")
        self.assertEqual(agreste.combine([valid, ("0", None, "0")])[:2], (10, 12))
        for invalid in [("0", None, "71442"), ("1", None, "0"), ("1", "3", None)]:
            self.assertIsNone(agreste.combine([valid, invalid]))
        for bad in [("7", "nan", "0"), ("2", "17", "340"), ("-1", "1", "1")]:
            with self.assertRaises(ValueError):
                agreste.combine([bad])

    def test_status_for_disjoint_categories(self):
        both = [(10, 55), (11, 20)]
        self.assertEqual(agreste.group_quality(["1", "3"], both), "3")
        self.assertEqual(agreste.group_quality(["2", None], both), "")
        self.assertEqual(agreste.group_quality(["2", None], [both[0], None]), "2")

    @patch.object(agreste, "DEPS", {"01"})
    @patch.object(agreste, "YEARS", [2025])
    def test_no_missing_or_duplicate_source_labels(self):
        header = dict(B="LIB_DEP", C="LIB_SAA", D="STATUT_QUALITE",
                      E="SURF_2025", F="REND_2025", G="PROD_2025")
        row = dict(B="001 - Ain", C="07 - Seigle", D="1", E="10", F="20", G="200")
        crops = {"seigle": ("07 - Seigle",)}
        indexed, _ = agreste.index_sheet(iter([header, row]), crops)
        self.assertEqual(indexed["01", "07 - Seigle"][2025], ("10", "20", "200"))
        for incomplete in ([header], [header, row, row], [header, dict(row, B="971 - Guadeloupe")]):
            with self.assertRaises(ValueError):
                agreste.index_sheet(iter(incomplete), crops)


class PublishedDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observations = load(agreste.OUTPUT)
        cls.yields = {(r["dep"], int(r["year"]), r["crop"]):
                      (float(r["yield_q_ha"]), int(r["area_ha"])) for r in cls.observations}
        cls.split = defaultdict(dict)
        for row in load(agreste.IRRIGATION):
            cls.split[row["dep"], int(row["year"])][row["irrigation"]] = (
                float(row["yield_q_ha"]), int(row["area_ha"])
            )

    def test_catalogue_and_coverage(self):
        self.assertEqual(len(self.observations), 29504)
        self.assertEqual(len(self.yields), len(self.observations))
        self.assertEqual({d for d, _, _ in self.yields}, agreste.DEPS - {"92"})
        self.assertEqual({y for _, y, _ in self.yields}, set(agreste.YEARS))
        catalogue = json.loads((agreste.ROOT / "web/public/data/crops.json").read_text(encoding="utf-8"))
        slugs = {crop for _, _, crop in self.yields}
        self.assertEqual(len(slugs), 23)
        self.assertTrue(slugs <= {entry["id"] for entry in catalogue})
        self.assertTrue(all(math.isfinite(v) and v >= 0 and a > 0 for v, a in self.yields.values()))
        self.assertEqual(self.yields["77", 2016, "ble-tendre"], (40, 139995))
        self.assertEqual(self.yields["77", 2024, "ble-tendre"], (59.76, 110825))
        self.assertEqual(self.yields["77", 2025, "ble-tendre"], (82.9, 117468))
        self.assertEqual(self.yields["13", 2024, "lin"], (0, 2))

    def test_quality_only_available_in_2025(self):
        quality = load(agreste.QUALITY)
        self.assertEqual({(r["dep"], r["crop"]) for r in quality},
                         {(d, c) for d, y, c in self.yields if y == 2025})
        self.assertEqual(Counter(r["quality_2025"] for r in quality),
                         {"1": 759, "2": 538, "3": 533, "": 79})
        self.assertEqual({r["crop"] for r in quality if not r["quality_2025"]}, {"mais"})

    def test_maize_split(self):
        self.assertEqual(sum(map(len, self.split.values())), 2564)
        self.assertEqual(set(self.split), {(d, y) for d, y, c in self.yields if c == "mais"})
        for (dep, year), split in self.split.items():
            self.assertEqual(sum(a for _, a in split.values()), self.yields[dep, year, "mais"][1])
        for dep in ("02", "59", "60", "62", "80"):
            self.assertNotIn((dep, 2025, "mais"), self.yields)
        self.assertEqual(self.yields["77", 2025, "mais"], (102.807, 40027))

    def test_irrigation_comparison_same_departments(self):
        gaps = {(d, y): split["oui"][0] - split["non"][0]
                for (d, y), split in self.split.items()
                if len(split) == 2 and min(area for _, area in split.values()) >= 100}
        matched = [(gaps[d, 2021], gaps[d, 2022]) for d in agreste.DEPS
                   if (d, 2021) in gaps and (d, 2022) in gaps]
        self.assertEqual(len(matched), 61)
        self.assertEqual(sum(new > old for old, new in matched), 59)
        self.assertEqual([statistics.median(values) for values in zip(*matched)], [15, 36])
