"""Offline tests for the CCKP reader and regional aggregation."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import shapely
from scipy.io import netcdf_file

from scripts import climate


def feature(code, geometry):
    return {"properties": {"code_pra": code}, "geometry": geometry.__geo_interface__}


class CoverageTests(unittest.TestCase):
    def test_partial_cells_and_latitude_correction(self):
        # A strip covering all of the first cell and half of its eastern neighbour.
        west = shapely.box(-.125, 44.875, .125, 45.125)
        strip = shapely.box(-.125, 44.875, .25, 45.125)
        north = shapely.box(-.125, 49.875, .125, 50.125)
        islands = shapely.MultiPolygon([west, north])
        features = [feature("01195", strip), feature("2A258", islands)]
        x, y = np.meshgrid(climate.LON, climate.LAT)
        weights = climate.weights(features)
        np.testing.assert_allclose(weights.sum(axis=1).A1, [1, 1])
        np.testing.assert_allclose(weights @ x.ravel(), [.25 / 3, 0], atol=1e-12)
        cosines = np.cos(np.radians([45, 50]))
        expected = np.average([45, 50], weights=cosines)
        np.testing.assert_allclose(weights @ y.ravel(), [45, expected])

    def test_no_extrapolation(self):
        for geometry in (shapely.box(-7, 45, -6, 46), shapely.Point(2, 45)):
            with self.subTest(geometry=geometry), self.assertRaises(ValueError):
                climate.weights([feature("01195", geometry)])

    def test_missing_and_invalid_values(self):
        values = np.zeros((12, len(climate.LAT), len(climate.LON)))
        for variable in ("tas", "pr"):
            climate.validate(values, variable)  # Zero is valid, including for rain.
            with self.assertRaises(ValueError):
                climate.validate(values[:-1], variable)
        for variable, value in (("tas", np.nan), ("pr", np.inf), ("pr", -1), ("tas", 9999)):
            values[0, 0, 0] = value
            with self.subTest(variable=variable, value=value), self.assertRaises(ValueError):
                climate.validate(values, variable)


class PublishedDataTests(unittest.TestCase):
    def test_release_matches_reference_map_and_source_manifest(self):
        features = json.loads((climate.ROOT / "static/data/small-regions.json").read_bytes())["features"]
        codes = {feature["properties"]["code_pra"] for feature in features}
        sources = json.loads((climate.ROOT / "docs/cckp-sources.json").read_bytes())
        data = json.loads((climate.OUT / "climate.json").read_bytes())
        periods = {("historical", climate.REFERENCE)}
        periods.update((s, p) for s in climate.SCENARIOS for p in climate.PERIODS)
        expected = {climate.source(variable, scenario, period, stat): scenario
                    for scenario, period in periods for stat in climate.PERCENTILES
                    for variable in ("tas", "pr")}
        by_url = {record["url"]: record for record in sources}
        self.assertEqual(len(sources), len(expected))
        self.assertEqual(set(by_url), set(expected))
        self.assertEqual(data["source"], hashlib.sha256(climate.compact(by_url)).hexdigest())
        ensembles = {}
        for url, scenario in expected.items():
            source = by_url[url]
            self.assertTrue(source["etag"] and source["modified"])
            models = set(source["models"])
            self.assertTrue(models and all(models))
            self.assertEqual(len(models), len(source["models"]))
            self.assertEqual(ensembles.setdefault(scenario, models), models)
        self.assertEqual(set(data["series"]), {f"{s}-{p}" for s, p in periods})
        for key, series in data["series"].items():
            with self.subTest(key=key):
                self.assertEqual(set(series), codes)
                values = np.asarray(list(series.values()))
                self.assertEqual(values.shape, (714, 3, 24))
                self.assertTrue(np.issubdtype(values.dtype, np.integer))
                self.assertTrue(np.all(values[:, 1] <= values[:, 0]))
                self.assertTrue(np.all(values[:, 0] <= values[:, 2]))
                self.assertTrue(np.all(values[:, :, 12:] >= 0))


class RasterTests(unittest.TestCase):
    job = ("tas", "ssp245", "2040-2059", "median")

    @classmethod
    def setUpClass(cls):
        # A real classic NetCDF with a record dimension. The coordinates and
        # monthly values are synthetic, so no remote data or existing cache is used.
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.path = Path(folder.name) / "sample.nc"
        with netcdf_file(str(cls.path), "w") as f:
            labels = dict(collection="cmip6-x0.25", aggregation="monthly", period="2040-2059",
                          variable="tas", scenario="ssp245", percentile="median", model="ensemble")
            for name, value in labels.items():
                setattr(f, f"wb_{name}_label", value)
            f.createDimension("time", None)
            f.createDimension("lat", 721)
            f.createDimension("lon", 1440)
            time = f.createVariable("time", "d", ("time",))
            time.climatology_period = "2040-2059"
            time.calendar = "gregorian"
            time.long_name = "12 months of a climatological year"
            time[:] = np.arange(12)
            lat, lon = np.arange(-90, 90.25, .25, dtype="f"), np.arange(-180, 180, .25, dtype="f")
            f.createVariable("lat", "f", ("lat",))[:] = lat
            f.createVariable("lon", "f", ("lon",))[:] = lon
            field = f.createVariable("climatology-tas-monthly-mean", "f", ("time", "lat", "lon"))
            field.units = "degC"
            field.models_in_ensemble = "model-a,model-b"
            field[:] = np.arange(12, dtype="f")[:, None, None] + lat[None, :, None] / 4 + lon[None, None, :]
        cls.size = cls.path.stat().st_size
        with cls.path.open("rb") as stream:
            cls.header = stream.read(65536)

    def test_metadata_and_grid_guard(self):
        latitudes = np.array([-90, -89.75], ">f4").tobytes()
        for original, wrong in ((b"ssp245", b"ssp585"), (b"median", b"p10   "),
                                (b"degC", b"kelv"), (b"2040-2059", b"2060-2079"),
                                (latitudes, bytes(8))):
            self.assertIn(original, self.header)
            with self.subTest(original=original), self.assertRaises(ValueError):
                climate.layout(self.header.replace(original, wrong), self.size, *self.job)

    def test_monthly_slice_coordinates_provenance_and_cache(self):
        def local_range(url, start, end, etag=None):
            self.assertEqual(url, climate.source(*self.job))
            self.assertEqual(etag, '"revision"' if start else None)
            with self.path.open("rb") as stream:
                stream.seek(start)
                chunk = stream.read(end - start + 1)
            headers = {"content-range": f"bytes {start}-{end}/{self.size}",
                       "etag": '"revision"', "last-modified": "Wed, 01 Apr 2026 11:49:14 GMT"}
            return headers, chunk

        with TemporaryDirectory() as folder, patch.object(climate, "CACHE", Path(folder)), \
                patch.object(climate, "read_range", side_effect=local_range) as fetch:
            with self.assertRaises(FileNotFoundError):
                climate.raster(self.job, offline=True)
            values, metadata = climate.raster(self.job, offline=False)
            expected = (np.arange(12)[:, None, None] + climate.LAT[None, :, None] / 4
                        + climate.LON[None, None, :])
            np.testing.assert_array_equal(values, expected)
            self.assertEqual(metadata["models"], ["model-a", "model-b"])
            self.assertEqual(metadata["url"], climate.source(*self.job))
            fetch.reset_mock()
            cached, source = climate.raster(self.job, offline=True)
            fetch.assert_not_called()
            np.testing.assert_array_equal(cached, values)
            self.assertEqual(source, metadata)

    @patch.object(climate.subprocess, "check_output")
    def test_wrong_range_or_revision(self, request):
        request.return_value = b'HTTP/1.1 206\r\nContent-Range: bytes 4-5/20\r\nETag: "v2"\r\n\r\nab'
        with self.assertRaises(ValueError):
            climate.read_range("local", 3, 4)
        with self.assertRaises(ValueError):
            climate.read_range("local", 4, 5, '"v1"')
        self.assertIn('If-Match: "v1"', request.call_args.args[0])


class PublicationTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.path = root / "static/data/small-regions.json"
        self.path.parent.mkdir(parents=True)
        settings = patch.multiple(climate, ROOT=root, CACHE=root / "cache",
                                  LAT=np.array([45.]), LON=np.array([0., .25]),
                                  SCENARIOS=("ssp245",), PERIODS=("2040-2059",))
        settings.start()
        self.addCleanup(settings.stop)
        # Keep the production cardinality check and the special Corsican codes.
        codes = ["01195", "2A258", "2B258"] + [str(30000 + i) for i in range(711)]
        boxes = [shapely.box(x - .1, 44.9, x + .1, 45.1) for x in (0, .25)]
        self.features = [feature(code, boxes[i % 2]) for i, code in enumerate(codes)]

    def build(self, features, **offsets):
        self.path.write_text(json.dumps({"features": features}), encoding="utf-8")

        def raster(job, offline):
            self.assertTrue(offline)
            variable, scenario, _, stat = job
            delta = {"p10": -1, "median": 0, "p90": 1, **offsets}[stat]
            start = (5 if variable == "tas" else 60) + (2 if scenario == "ssp245" else 0)
            values = np.arange(12)[:, None, None] + np.array([start, start + .5]) + delta
            return values, {"url": climate.source(*job), "etag": '"v1"', "models": ["model-a"]}

        with patch.object(climate, "raster", side_effect=raster):
            data, provenance = climate.generate(offline=True, workers=2)
        return json.loads(data), json.loads(provenance)

    def test_keyed_by_pra_and_independent_of_order(self):
        data, sources = self.build(self.features)
        reverse, _ = self.build(self.features[::-1])
        self.assertEqual(data, reverse)
        self.assertEqual(len(sources), 12)
        series = data["series"]
        self.assertEqual(series["historical-1995-2014"]["01195"][0][0], 500)
        mid, low, high = series["ssp245-2040-2059"]["2A258"]
        self.assertEqual(mid[:12], list(range(750, 1950, 100)))
        self.assertEqual(mid[12:], list(range(6250, 7450, 100)))
        self.assertEqual(low[0], 650)
        self.assertEqual(high[-1], 7450)

    def test_reject_duplicate_missing_or_malformed_codes(self):
        for bad in ([], self.features[:1], [feature("1195", shapely.Point(0, 45))]):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "identifiants"):
                self.build(self.features[:-1] + bad)

    def test_reject_inconsistent_percentiles(self):
        with self.assertRaisesRegex(ValueError, "Quantiles"):
            self.build(self.features, p10=2)
