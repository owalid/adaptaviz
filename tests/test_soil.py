"""Offline checks for the INRAE plate and the GeoTIFF replacement path."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import rasterio
import shapely

from scripts import soil


class SoilTests(unittest.TestCase):
    def test_published_soil_matches_region_keys_and_provenance(self):
        data = json.loads(soil.OUT.read_bytes())
        features = json.loads(soil.PRA.read_bytes())['features']
        ids = {f['properties']['code_pra'] for f in features}
        self.assertEqual(data['doi'], soil.DOI)
        self.assertEqual(set(data['zones']), ids)
        self.assertIn(data['method'], ('plate', 'geotiff'))
        for value in data['zones'].values():
            self.assertTrue(0 <= value['coverage'] <= 1)
            if value['ru'] is not None:
                self.assertGreaterEqual(value['coverage'], .5)
                self.assertGreaterEqual(value['n'], 10)
                self.assertEqual(value['ru'] % 5, 0)
                self.assertTrue(0 <= value['ru'] <= 1500)
        if data['method'] == 'plate':
            self.assertEqual(data['source'], soil.PLATE_SHA)
            self.assertGreaterEqual(data['diagnostics']['overlap'], .98)
            unknown = {c for c, v in data['zones'].items() if v['ru'] is None}
            self.assertEqual(unknown, {i for i in ids if i.startswith(('2A', '2B'))}
                             | {'19421', '29101', '29102', '32386', '95332'})
            self.assertEqual(data['zones']['28342']['ru'], 230)
            self.assertEqual(data['zones']['18179']['ru'], 195)
            self.assertGreater(data['zones']['35098']['shift'], 30)

    def test_no_interpolation_for_sparse_or_missing_pixels(self):
        ids = np.array([[1, 1, 1, 0], [1, 2, 2, 2]])
        capacity = np.array([[10, 0, np.nan, 500], [50, 20, np.nan, np.nan]])
        n, total = soil.zone_average(ids, capacity, 3)
        np.testing.assert_array_equal(n, [3, 1, 0])
        np.testing.assert_array_equal(total, [60, 20, 0])
        rows = soil.summarize(['A', 'B', 'C', 'D'], [30, 20, 13, 0],
                              [13, 10, 9, 0], [1300, 1020, 450, 0])
        self.assertIsNone(rows['A']['ru'])
        self.assertEqual(rows['B']['ru'], 100)
        self.assertIsNone(rows['C']['ru'])
        self.assertIsNone(rows['D']['ru'])

    def test_legend_endpoints_and_mask(self):
        rgb = np.full((778, 813, 3), 255, dtype=np.uint8)
        # A controlled ramp with one unique colour per row and a separate island.
        ramp = np.zeros((156, 3), dtype=np.uint8)
        ramp[:, 2] = np.arange(156)
        rgb[446:602, 35:60] = ramp[:, None]
        rgb[30:230, 120:340] = ramp[0]
        rgb[230:400, 120:340] = ramp[-1]
        data, _, _ = soil.decode(rgb)
        self.assertGreater(data[160, 200], 395)
        self.assertLess(data[350, 200], 5)
        self.assertTrue(np.isnan(data[500, 50]))  # Legend
        self.assertTrue(np.isnan(data[30, 120]))  # Coastline
        self.assertTrue(np.isnan(data[0, 0]))  # Page background

    def test_download_rejects_error_pages_and_installs_only_checked_source(self):
        def fake_curl(cmd, check):
            self.assertTrue(check)
            Path(cmd[cmd.index('--output') + 1]).write_bytes(b'test raster')

        with TemporaryDirectory() as folder, patch.object(soil, 'TIFF_PATH', Path(folder) / 'soil.tif'), \
                patch.object(soil.subprocess, 'run', side_effect=fake_curl) as run:
            with self.assertRaisesRegex(ValueError, 'incomplet'):
                soil.fetch_tiff()
            self.assertEqual(list(Path(folder).iterdir()), [])
            with patch.object(soil, 'TIFF_MD5', hashlib.md5(b'test raster').hexdigest()):
                self.assertEqual(soil.fetch_tiff().read_bytes(), b'test raster')
                self.assertEqual(soil.fetch_tiff(), soil.TIFF_PATH)
                self.assertEqual(run.call_count, 2)

    def test_local_geotiff_checks_origin_and_masks_nodata(self):
        with TemporaryDirectory() as folder:
            tif = Path(folder) / 'fixture.tif'
            rows = np.full((96, 120), 150, dtype='float32')
            rows[:4, :4] = -9999
            rows[:4, 4:8] = 50
            with rasterio.open(tif, 'w', driver='GTiff', width=120, height=96,
                               count=1, dtype='float32', crs='EPSG:2154',
                               transform=rasterio.Affine(90, 0, 100000, 0, -90, 7100000),
                               nodata=-9999) as output:
                output.write(rows, 1)
            with self.assertRaisesRegex(ValueError, 'AWCr_mm_0_200'):
                soil.from_tiff(tif)
            checksum = hashlib.md5(tif.read_bytes()).hexdigest()
            codes = [str(i) for i in range(714)]
            x, y = 100000 + np.arange(714) % 30 * 360, 7100000 - np.arange(714) // 30 * 360
            shapes = shapely.box(x, y-360, x+360, y)
            with patch.object(soil, 'TIFF_MD5', checksum), patch.object(
                    soil, 'boundaries', return_value=(codes, shapes)):
                data = soil.from_tiff(tif)
            self.assertEqual(data['method'], 'geotiff')
            self.assertIsNone(data['zones']['0']['ru'])
            self.assertEqual(data['zones']['1']['ru'], 50)
            self.assertEqual(data['zones']['2']['ru'], 150)
            self.assertEqual(data['zones']['2']['n'], 16)
