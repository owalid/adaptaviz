import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import communes


def square(left, bottom, size):
    right, top = left + size, bottom + size
    return [[left, bottom], [right, bottom], [right, top], [left, top], [left, bottom]]


def feature(code, shape, coordinates):
    return {"properties": {"code_pra": code}, "geometry": {"type": shape, "coordinates": coordinates}}


class CommuneTests(unittest.TestCase):
    def test_islands_holes_boundaries_and_overlaps(self):
        area = [square(-2, 45, 2), square(-1.5, 45.5, 1)]
        island = [square(1, 45, 1)]
        index = communes.spatial_index([
            feature("44001", "MultiPolygon", [area, island]),
            feature("44002", "Polygon", [square(1.5, 45, 1)]),
        ])
        for x, y, expected in [
            (-1.75, 46, "44001"), (1.25, 45.5, "44001"), (2.25, 45.5, "44002"),
            (-1, 46, None), (-1.5, 46, None), (0, 46, None), (1.75, 45.5, None), (8, 41, None),
        ]:
            with self.subTest(x=x, y=y):
                self.assertEqual(communes.locate(index, x, y), expected)

    def test_reject_duplicates_incomplete_data_and_wrong_coordinates(self):
        record = {"code": "2A004", "nom": "Ajaccio", "codeDepartement": "2A",
                  "centre": {"type": "Point", "coordinates": [8.7058, 41.9228]}}
        with self.assertRaisesRegex(ValueError, "dupliquée"):
            communes.build_index([record, record], [])
        with self.assertRaisesRegex(ValueError, "incomplet"):
            communes.build_index([record], [])
        record["centre"]["coordinates"].reverse()
        with self.assertRaisesRegex(ValueError, "Centre invalide"):
            communes.build_index([record], [])

    def test_cog_match_uses_current_communes_only(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "cog.csv"
            path.write_text("COM,LIBELLE,DEP,TYPECOM\n28085,Chartres,28,COM\n"
                            "28085,Autre,28,COMD\n97401,Les Avirons,974,COM\n", encoding="utf-8")
            communes.check_cog([["28085", "Chartres"]], path)
            with self.assertRaisesRegex(ValueError, "Écart"):
                communes.check_cog([["28085", "Autre"]], path)

    def test_published_index_can_be_rebuilt_offline(self):
        rows = json.loads(communes.OUTPUT.read_bytes())
        records = [{"code": code, "nom": name, "codeDepartement": code[:2],
                    "centre": {"type": "Point", "coordinates": [lon, lat]}}
                   for code, name, _, lon, lat in rows]
        features = json.loads(communes.PRA.read_bytes())["features"]
        self.assertEqual(communes.build_index(records, features), rows)
        regions = {row[0]: row[2] for row in rows}
        self.assertEqual(regions["28085"], "28342")  # Chartres
        self.assertEqual(regions["2A004"], "2A258")  # Ajaccio
        self.assertEqual(regions["2B033"], "2B258")  # Bastia
        self.assertEqual(regions["13004"], "13244")  # Arles
        self.assertEqual(regions["31555"], "31390")  # Toulouse

    def test_published_index_matches_independent_spatial_join(self):
        try:
            import shapely
        except ImportError:
            self.skipTest("Installer les dépendances de requirements-data.txt pour le contrôle croisé")
        rows = json.loads(communes.OUTPUT.read_bytes())
        features = json.loads(communes.PRA.read_bytes())["features"]
        polygons = [shapely.geometry.shape(feature["geometry"]) for feature in features]
        points = shapely.points([row[3:] for row in rows])
        tree = shapely.STRtree(polygons)
        matches = [set() for _ in rows]
        for i, j in zip(*tree.query(points, predicate="within")):
            matches[i].add(features[j]["properties"]["code_pra"])
        for row, codes in zip(rows, matches):
            self.assertEqual(row[2], codes.pop() if len(codes) == 1 else None, row[0])


if __name__ == "__main__":
    unittest.main()
