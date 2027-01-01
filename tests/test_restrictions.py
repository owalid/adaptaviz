"""Offline checks for VigiEau daily pressure histories and the irrigation scenario."""
import calendar
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts import restrictions as r


class RestrictionsTests(unittest.TestCase):
    def test_calendar_requires_explicit_observations_and_separates_water_sources(self):
        dates = ['2024-02-28', '2024-02-29', '2024-03-01']
        rows = [dict(date=d, SOU=a, SUP=b, AEP='crise') for d, a, b in
                zip(dates, [None, 'vigilance', 'alerte'], ['alerte_renforcee', 'crise', None])]
        observed = r.decode(json.dumps(rows), dates)
        np.testing.assert_array_equal(observed, [[3, 0], [4, 1], [0, 2]])
        for sequence in [rows[:1] + rows[2:], rows[:1] + rows, rows[::-1]]:
            with self.assertRaises(ValueError):
                r.decode(json.dumps(sequence), dates)
        rows[0]['SUP'] = 'inconnu'
        with self.assertRaises(KeyError):
            r.decode(json.dumps(rows), dates)

    def test_archive_rows_survive_split_boundaries(self):
        data = [dict(commune=dict(code=c, nom='Saint-François'), restrictions=[])
                for c in ('01001', '2A004')]
        stream = io.BytesIO(json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode())
        self.assertEqual([(json.loads(k)['code'], json.loads(v)) for k, v in r.records(stream, 3)],
                         [('01001', []), ('2A004', [])])
        with self.assertRaises(ValueError):
            list(r.records(io.BytesIO(stream.getvalue()[:-2])))

    def test_intervals_count_communes_once_and_end_inclusively(self):
        values = np.array([[0, 0, 0], [0, 1, 0], [0, 1, 0], [2, 0, 1],
                           [0, 0, 0], [0, 0, 3]], dtype='uint16')
        self.assertEqual(r.intervals(values, 3), [[2, 3, 0, 33.33, 0],
                                                [4, 4, 66.67, 0, 33.33], [6, 6, 0, 0, 100]])
        with self.assertRaises(ValueError):
            r.intervals(values, 0)

    def test_sprinkler_source_is_not_the_drip_or_collective_rule(self):
        header = 'thematique,usage,alerte,alerte_renforcee,crise,concerne_exploitation\n'
        text = ('Irrigation,Irrigation par aspersion des cultures.,Interdit entre 11h et 18h.,'
                'Interdit entre 9h et 20h.,Interdit.,True\n')
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'guide.csv'
            path.write_text(header + text.replace('aspersion', 'goutte à goutte'))
            with self.assertRaises(ValueError):
                r.sprinkler(path)
            path.write_text(header + text)
            self.assertEqual(r.sprinkler(path), [7, 11, 24])

    def test_published_intervals_and_coverage(self):
        data = json.loads(r.OUT.read_bytes())
        self.assertEqual(data['source'], r.HISTORY)
        self.assertEqual(data['guide']['sprinkler'], [7, 11, 24])
        coverage = data['coverage']
        self.assertEqual(len(coverage), 714)
        # Controlled against 177 municipal records before national aggregation.
        beauce = data['series']['2022']['28342']
        self.assertEqual(coverage['28342'], [177, 177])
        self.assertIn([216, 230, 3.95, 16.95, 79.1], beauce['SUP'])
        self.assertEqual(beauce['SOU'], [])
        self.assertTrue(all(0 <= n <= expected for n, expected in coverage.values()))
        self.assertEqual(set(data['series']), set(map(str, r.YEARS)))
        for year, zones in data['series'].items():
            self.assertEqual(set(zones), {code for code, (n, _) in coverage.items() if n})
            days = 366 if calendar.isleap(int(year)) else 365
            for source in r.WATERS:
                sums = [0, 0, 0]
                stats = data['summary'][year][source]
                self.assertEqual(stats['areas'], sum(bool(z[source]) for z in zones.values()))
                for code, values in zones.items():
                    last = 0
                    n = coverage[code][0]
                    for first, end, *parts in values[source]:
                        self.assertTrue(last < first <= end <= days)
                        self.assertEqual(len(parts), 3)
                        self.assertTrue(min(parts) >= 0 and 0 < sum(parts) <= 100.011)
                        for i, p in enumerate(parts):
                            sums[i] += round(n * p / 100) * (end - first + 1)
                        last = end
                self.assertEqual(sums, stats['daysByLevel'][1:])
