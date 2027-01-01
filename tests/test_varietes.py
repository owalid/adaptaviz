"""Calendars must preserve units, grain moisture stages and trial references."""

import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import varietes as v


class VarietyTests(unittest.TestCase):
    def setUp(self):
        with v.TABLE.open(encoding='utf-8', newline='') as stream:
            self.rows = list(csv.DictReader(stream))

    def test_published_calendar_and_degree_day_ranges(self):
        self.assertEqual(v.generate(), v.OUT.read_bytes())
        catalog = json.loads(v.OUT.read_bytes())
        maize = catalog['mais']
        self.assertEqual([maize[k] for k in ('base', 'cap', 'sowingDay')], [6, 30, 115])
        groups = list(maize['groups'].values())
        self.assertEqual([g['flower'] for g in groups], [820, 870, 898, 958, 998, 1035])
        self.assertEqual([g['dryDown'] for g in groups], [1595, 1665, 1730, 1785, 1855, 1920])
        self.assertEqual([g['maturity'] for g in groups], [1665, 1740, 1795, 1845, 1915, 2000])
        self.assertEqual(groups[-1]['flowerRange'], [1010, 1060])
        self.assertIn('G5–G6', groups[-1]['label'])
        self.assertNotIn('G6', maize['groups'])

    def test_offsets_keep_the_correct_sign_and_control(self):
        catalog = v.build(self.rows)
        for crop, control, early, late in [
            ('ble-tendre', 'lg-absalon', -4, 4),
            ('ble-dur', 'miradoux', -4, 1),
            ('colza', 'dk-exception', -5, 3),
        ]:
            groups = catalog[crop]['groups']
            offsets = [g['offset'] for g in groups.values()]
            self.assertEqual((min(offsets), max(offsets)), (early, late))
            self.assertEqual(groups[control]['offset'], 0)
        self.assertEqual(catalog['ble-dur']['groups']['rgt-fabionur']['offsetRange'], [-4, -3])

    def test_invalid_transcription_or_mixed_units_are_rejected(self):
        for index, values in [
            (0, {'offset_min': '-1'}), (1, {'flower_min': '1000'}),
            (3, {'g35_max': '2000'}), (4, {'g32_min': '1300'}),
            (5, {'id': 'G6'}), (6, {'flower_max': '910'}),
            (-1, {'crop': 'ble'}), (-1, {'offset_min': ''}),
            (-1, {'offset_max': 'nan'}),
        ]:
            with self.subTest(index=index, values=values), self.assertRaises(ValueError):
                rows = self.rows.copy()
                rows[index] = rows[index] | values
                v.build(rows)
        with self.assertRaises(ValueError):
            v.build(self.rows + self.rows[-1:])
        with self.assertRaises(ValueError):
            v.build(self.rows[1:])

    def test_changed_source_does_not_replace_cache(self):
        with TemporaryDirectory() as folder, patch.object(v, 'CACHE', Path(folder)), \
                patch.object(v.subprocess, 'check_output', return_value=b'%PDF-altered'):
            (v.CACHE / 'mais.pdf').write_bytes(b'prior')
            with self.assertRaisesRegex(ValueError, 'modifiée'):
                v.verify_sources(False)
            self.assertEqual((v.CACHE / 'mais.pdf').read_bytes(), b'prior')
