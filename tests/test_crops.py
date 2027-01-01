import json
import unittest
from unittest.mock import patch

from scripts import crops


WHEAT = {
    "EcoPortCode": "2114", "ScientificName": "Triticum aestivum",
    "TOPMN": "15", "TOPMX": "23", "TMIN": "5", "TMAX": "27",
    "ROPMN": "750", "ROPMX": "900", "RMIN": "300", "RMAX": "1600",
    "PHOPMN": "6", "PHOPMX": "7", "PHMIN": "5.5", "PHMAX": "8.5",
    "GMIN": "90", "GMAX": "250",
}


class CropTests(unittest.TestCase):
    def test_published_catalogue(self):
        data = json.loads(crops.OUTPUT.read_text(encoding="utf-8"))
        self.assertEqual(len(data), len(crops.CROPS))
        self.assertEqual(len({entry["id"] for entry in data}), len(data))
        for entry, (code, expected) in zip(data, crops.CROPS.items()):
            with self.subTest(code=code):
                self.assertEqual(tuple(entry[k] for k in ("id", "name", "family", "latin")), expected)
                self.assertEqual(entry["source"], crops.DATASHEET + str(code))
                self.assertRegex(entry["id"], r"^[a-z]+(-[a-z]+)*$")
                self.assertIn(entry["months"], range(1, 13))
                for key in ("temp", "rain"):
                    a, b, c, d = entry[key]
                    self.assertTrue(a < b <= c < d)
                a, b, c, d = entry["ph"]
                self.assertTrue(0 <= a < b <= c < d <= 14)

    def test_export_integrity(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            crops.generate(b"EcoPortCode,ScientificName")

    @patch.object(crops, "CROPS", {2114: crops.CROPS[2114]})
    def test_wheat_envelopes(self):
        wheat, = crops.extract([WHEAT])
        self.assertEqual(wheat["temp"], [5, 15, 23, 27])
        self.assertEqual(wheat["rain"], [300, 750, 900, 1600])
        self.assertEqual(wheat["ph"], [5.5, 6, 7, 8.5])
        self.assertEqual(wheat["months"], 6)

    def test_unknown_ph_is_not_zero(self):
        for missing in ("NA", "", None):
            with self.subTest(missing=missing):
                self.assertIsNone(crops.soil_ph(dict(WHEAT, PHMIN=missing)))

    @patch.object(crops, "CROPS", {2114: crops.CROPS[2114]})
    def test_reject_incomplete_or_inconsistent_source(self):
        for rows in (
            [], [WHEAT, WHEAT], [dict(WHEAT, ScientificName="Triticum durum")],
            [dict(WHEAT, TMAX="NA")], [dict(WHEAT, TOPMN="160")],
            [dict(WHEAT, RMIN="750")], [dict(WHEAT, GMAX="30")],
            [dict(WHEAT, PHOPMN="8")], [dict(WHEAT, PHMAX="15")],
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                crops.extract(rows)

    def test_live_sheet_guard(self):
        html = """
        <h2>Triticum aestivum</h2>
        <tr><th>Temperat. requir.</th><td>15</td><td>23</td><td>5</td><td>27</td></tr>
        <tr><th>Rainfall (annual)</th><td>750</td><td>900</td><td>300</td><td>1600</td></tr>
        <tr><th>Soil PH</th><td>6</td><td>7</td><td>5.5</td><td>8.5</td></tr>
        <tr><th>Crop cycle</th><td>90</td><td>250</td></tr>
        """
        crops.check_sheet(WHEAT, html)
        for removed in ("Triticum aestivum", "(annual)", "750", "250", "5.5"):
            with self.subTest(removed=removed), self.assertRaises(ValueError):
                crops.check_sheet(WHEAT, html.replace(removed, ""))
