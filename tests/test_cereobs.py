"""The calendars remain entirely independent from 2020–25 observations."""
import csv
from datetime import date
import json
import unittest

from scripts import cereobs


class CereObsTests(unittest.TestCase):
    def setUp(self):
        with cereobs.OBSERVED.open(encoding='utf-8', newline='') as stream:
            self.data = list(csv.DictReader(stream))

    def test_published_data_have_regional_support_only(self):
        self.assertEqual(cereobs.generate(), cereobs.OUT.read_bytes())
        crops = json.loads(cereobs.generate())['crops']
        self.assertEqual(set(crops), {'ble-tendre', 'mais', 'orge-hiver', 'orge-printemps'})
        self.assertEqual(len(crops['ble-tendre']['departments']), 27)
        self.assertEqual(len(crops['mais']['departments']), 14)
        codes = {dep['code'] for dep in json.loads((cereobs.ROOT / 'data/departements.json').read_bytes())}
        for item in crops.values():
            self.assertNotIn('national', item)
            self.assertTrue(set(item['departments']) <= codes)
            for record in item['departments'].values():
                self.assertLessEqual(record['last'], 2019)
                self.assertGreaterEqual(record['first'], 2010)
                self.assertLessEqual(record['years'], record['last'] - record['first'] + 1)

    def test_medians_subregions_and_rounding(self):
        crops = cereobs.build(reversed(self.data))
        maize = crops['mais']['departments']
        self.assertEqual(maize['33']['years'], 10)
        self.assertEqual(maize['33']['day'], 198)  # 16.5 July rounded to 17 July
        self.assertFalse(maize['33']['approximate'])
        self.assertEqual(maize['68']['day'], 192)
        self.assertTrue(maize['68']['approximate'])
        wheat = crops['ble-tendre']['departments']
        self.assertEqual(wheat['28']['day'], 137)
        self.assertEqual(wheat['16']['label'], 'Poitou-Charentes')
        self.assertEqual(wheat['33']['label'], 'Nouvelle-Aquitaine')
        self.assertEqual(wheat['88']['years'], 3)
        leap = next(r for r in self.data if r['year'] == '2012')
        self.assertEqual(cereobs.day_of_year(leap), date(2001, 7, 22).timetuple().tm_yday)

    def test_later_harvests_cannot_leak_into_the_model(self):
        expected = cereobs.build(self.data)
        for row in self.data:
            if int(row['year']) >= 2020:
                row['value'] = '07-30'
        self.assertEqual(cereobs.build(self.data), expected)

    def test_invalid_or_partial_series(self):
        for rows in [self.data[:-1], self.data + [self.data[0]]]:
            with self.assertRaises(ValueError):
                cereobs.build(rows)
        for changes in [{'territory': 'cvl'}, {'value': '42-03'}, {'stage': 'epiaison'}]:
            with self.assertRaises(ValueError):
                cereobs.build([self.data[0] | changes, *self.data[1:]])
        with self.assertRaises(ValueError):
            cereobs.day_of_year(self.data[-1] | {'value': '20000'})
