"""Offline checks for the Météo-France daily station reduction."""
from calendar import isleap
import gzip
import json
import hashlib
import unittest

from scripts import daily


class DailyTests(unittest.TestCase):
    def test_quality_triplet_and_true_zero(self):
        row = b'01000001;EXEMPLE;46.1;5.9;210;20120229;0.0;1;-1.2;0;;;10.3;1;\n'
        candidates = [daily.HEADER + b'\n', row,
                      row.replace(b';0.0;1;', b';0.0;9;'),
                      row.replace(b';-1.2;0;', b';-1.2;2;'),
                      row.replace(b';10.3;1;', b';;1;'),
                      row.replace(b'20120229', b'20080229')]
        stream = gzip.compress(b''.join(candidates))
        rows = gzip.decompress(daily.compact_csv(stream, 2010, 2025)).splitlines()
        self.assertEqual(len(rows), 1)
        station, obs = daily.candidates('01', rows, {})['01000001']
        self.assertEqual(station['days'], 1)
        self.assertEqual(daily.validated(obs[daily.DATES[b'20120229']]), (-12, 103, 0))
        with self.assertRaises(ValueError):
            daily.candidates('01', rows + rows, {})
        for malformed in [(23, 12, 5), (10, 23, -4)]:
            with self.assertRaises(ValueError):
                daily.validated(malformed)

    def test_whole_day_replacement_and_no_invented_rain(self):
        a = dict(id='1', days=2, lat=45, lon=3, alt=100)
        b = dict(id='2', days=1, lat=46, lon=3, alt=200)
        station, values = daily.choose({'1': (a, {1: (1, 2, 0), 2: (1, 4, 3)}),
                                        '2': (b, {0: (2, 3, 5)})}, (45, 3))
        self.assertEqual(station['replacements'], {'20100101': '2'})
        self.assertEqual(values[:4], [(20, 30, 50), (10, 20, 0), (10, 40, 30), None])

    def test_published_calendar_and_provenance(self):
        report = json.loads(gzip.decompress(daily.OUT.read_bytes()))
        expected = set(daily.DEPS) - {'20'} | {'2A', '2B'}
        self.assertEqual(set(report['stations']), expected)
        self.assertEqual(report['source'], hashlib.sha256(json.dumps(report['sources']).encode()).hexdigest())
        if any(s[0] == daily.SNAPSHOT.name for s in report['sources']):
            self.assertIn([daily.SNAPSHOT.name, '2025', hashlib.sha256(daily.SNAPSHOT.read_bytes()).hexdigest()],
                          report['sources'])
        for dep, station in report['stations'].items():
            self.assertEqual(dep, station['dep'])
            self.assertEqual(station['days'] + len(station['replacements']), len(daily.DAYS))
            self.assertTrue(set(station['replacements']).issubset(daily.DAYS))
        self.assertEqual(set(report['series']), {str(y) for y in range(daily.START, daily.END+1)})
        for year, deps in report['series'].items():
            self.assertEqual(set(deps), expected)
            n = 365 + isleap(int(year))
            for record in deps.values():
                self.assertEqual(len(record), n*3)
                self.assertTrue(all(isinstance(x, int) for x in record))
                self.assertTrue(all(-550 <= lo <= hi <= 550 and 0 <= rain <= 10000
                                    for lo, hi, rain in zip(record[:n], record[n:2*n], record[2*n:])))
