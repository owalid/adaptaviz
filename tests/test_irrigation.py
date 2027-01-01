"""Contrôles hors ligne des enquêtes Agreste d'irrigation."""
from io import BytesIO
import json
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from scripts import irrigation


class IrrigationTests(unittest.TestCase):
    def test_cells_retain_raw_share_and_missing_markers(self):
        # The source cell is displayed as 2%, and one repeated cell denotes
        # two different unavailable indicators (number of passes and mm).
        xml = """<root xmlns:t="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
                 xmlns:o="urn:oasis:names:tc:opendocument:xmlns:office:1.0">
                 <t:table t:name="Irrigation"><t:table-row>
                 <t:table-cell>Colza</t:table-cell>
                 <t:table-cell o:value="1.5">2</t:table-cell>
                 <t:table-cell t:number-columns-repeated="2">ns</t:table-cell>
                 </t:table-row></t:table></root>"""
        buffer = BytesIO()
        with ZipFile(buffer, "w") as archive:
            archive.writestr("content.xml", xml)
        with ZipFile(buffer) as archive:
            row, = irrigation.ods_rows(archive, 4)
        self.assertEqual(row, ["Colza", "1.5", "ns", "ns"])
        self.assertEqual(irrigation.indicators(*row[1:]),
                         {"share": 1.5, "passes": None, "mm": None})
        self.assertEqual(irrigation.indicators("0", "", "")["share"], 0)

    def test_bad_values_and_incomplete_survey(self):
        for row in [("101", "1", "5"), ("-1", "1", "5"), ("3", "0", "nan"),
                    ("3", "1", "ns"), ("nd", "", "")]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                irrigation.indicators(*row)
        with self.assertRaises(ValueError):
            irrigation.survey([["Espèce", "Mauvaise colonne"]], 2021)
        with self.assertRaises(ValueError):
            irrigation.survey([], 2017, regional=True)

    @patch.object(irrigation.subprocess, "check_output", return_value=b"changed")
    def test_reject_changed_archive(self, _download):
        with self.assertRaisesRegex(ValueError, "révision"):
            irrigation.source("fr2017.ods", False)

    def test_published_surveys(self):
        data = json.loads(irrigation.OUTPUT.read_bytes())
        history = data["history"]
        crops = {item["id"] for item in json.loads(
            (irrigation.OUTPUT.parent / "crops.json").read_bytes())}
        self.assertEqual((history["year"], data["year"]), (2017, 2021))
        self.assertEqual(len(history["departments"]), 96)
        self.assertEqual(len(history["regions"]), 20)
        self.assertEqual(sum(map(len, history["regions"].values())), 123)
        for survey in (data["crops"], history["crops"], *history["regions"].values()):
            self.assertLessEqual(set(survey), crops)
            for record in survey.values():
                self.assertEqual(set(record), {"mm", "passes", "share"})
                self.assertTrue(0 <= record["share"] <= 100)
                self.assertTrue(record["mm"] is None or record["mm"] > 0)
        self.assertEqual(data["crops"]["mais"], {"share": 31, "passes": 5, "mm": 126})
        self.assertEqual(data["crops"]["ble-tendre"]["mm"], 41)
        self.assertEqual(data["crops"]["colza"]["mm"], 34)
        self.assertNotIn("orge", data["crops"])
        self.assertEqual(history["crops"]["ble-tendre"]["mm"], 50.1)
        self.assertEqual(history["crops"]["mais"]["mm"], 152.6)
        self.assertIsNone(history["crops"]["colza"]["mm"])
        centre = history["regions"][history["departments"]["28"]]
        self.assertEqual(centre["mais"], {"share": 57.1, "passes": 5.1, "mm": 125.5})
        self.assertEqual(centre["colza"]["share"], 4.7)
        self.assertEqual(history["regions"]["Lorraine"]["mais"]["share"], 0)
        self.assertNotIn("Corse", history["regions"])
