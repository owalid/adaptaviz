"""Reproducibility and physical bounds of the historical and projected drivers."""
import subprocess
from unittest.mock import patch
import hashlib
import json
import unittest
import numpy as np
from scripts import climate as c, stress, extremes


class StressTests(unittest.TestCase):
    @patch.object(c.time, 'sleep')
    @patch.object(c.subprocess, 'check_output')
    def test_interrupted_slice_is_discarded(self, fetch, sleep):
        fetch.side_effect = [
            subprocess.CalledProcessError(28, ['curl'], output=b'partial'),
            b'HTTP/1.1 206\r\nContent-Range: bytes 4-5/20\r\nETag: "v2"\r\n\r\nab'
        ]
        _, body = c.read_range('test', 4, 5, '"v2"')
        self.assertEqual(body, b'ab')
        self.assertEqual(fetch.call_count, 2)
        sleep.assert_called_once()

    def test_solar_conversion_and_temperature_range(self):
        mean = np.full((12, len(c.LAT), 1), 20.)
        result = stress.evapotranspiration(mean, mean-5, mean+5)
        # 45°N, mid-June Ra approximately 41.9 MJ/m²/day, 30 days.
        self.assertAlmostEqual(result[5, 16, 0], 140.87, places=2)
        self.assertTrue(np.all(result >= 0))
        with self.assertRaises(ValueError):
            stress.evapotranspiration(mean, mean+1, mean)

    def test_extreme_heat_sources_and_coverage(self):
        manifest = json.loads((c.ROOT / 'docs/extremes-sources.json').read_bytes())
        by_url = {record['url']: record for record in manifest}
        expected = {stress.url_era(v) for v in extremes.VARIABLES} | {
            c.source(v, scenario, period, 'median') for v in extremes.VARIABLES
            for scenario, period in stress.PERIODS}
        self.assertEqual(set(by_url), expected)
        digest = hashlib.sha256(c.compact(by_url)).hexdigest()
        weather = json.loads((c.OUT / 'climate.json').read_bytes())['series']
        codes = set(next(iter(weather.values())))
        for path, keys in [(c.OUT / 'extremes.json', set(weather)),
                           (c.ROOT / 'data/extremes-era5.json', set(map(str, stress.YEARS)))]:
            data = json.loads(path.read_bytes())
            self.assertEqual(data['source'], digest)
            self.assertEqual(set(data['series']), keys)
            for zones in data['series'].values():
                self.assertEqual(set(zones), codes)
                values = np.array(list(zones.values()))
                self.assertEqual(values.shape, (714, 24))
                self.assertTrue(np.all((values >= 0) & (values <= 3100)))
                self.assertTrue(np.all(values[:, :12] >= values[:, 12:]))

    def test_coverage_and_manifest(self):
        manifest = json.loads((c.ROOT/'docs/stress-sources.json').read_bytes())
        by_url = {record['url']: record for record in manifest}
        expected = {stress.url_era(v) for v in stress.ERA} | {c.source(*j) for j in stress.JOBS}
        self.assertEqual(set(by_url), expected)
        digest = hashlib.sha256(c.compact(by_url)).hexdigest()
        climate = json.loads((c.OUT/'climate.json').read_bytes())
        forecasts = json.loads((c.OUT/'stress.json').read_bytes())
        history = json.loads((c.ROOT/'data/era5.json').read_bytes())
        self.assertEqual(history['source'], digest)
        self.assertEqual(forecasts['source'], digest)
        self.assertEqual(forecasts['climate'], climate['source'])
        self.assertEqual(set(forecasts['series']), set(climate['series']))
        self.assertEqual(set(history['series']), set(map(str, stress.YEARS)))
        codes = set(next(iter(climate['series'].values())))
        for data, n in [(forecasts, 36), (history, 60)]:
            for zones in data['series'].values():
                self.assertEqual(set(zones), codes)
                values = np.array(list(zones.values()))
                self.assertEqual(values.shape, (714, n))
                self.assertTrue(np.all(values[:, -36:] >= 0))
                self.assertTrue(np.all(values[:, -24:] <= 3100))
                self.assertTrue(np.all(values[:, -36:-24] < 50000))
