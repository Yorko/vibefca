"""Read-only checks of the published figures against the samples and CXT."""
import csv
from collections import defaultdict
from math import log, log10
from pathlib import Path
import re
from statistics import geometric_mean, median, quantiles
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
DOCS = ROOT
ENUM = ('next', 'fcbo', 'inclose')
LATTICE = [f'{e}_{o}' for e in ENUM for o in ('lindig', 'bordat')]


def samples(filename):
    times = defaultdict(lambda: defaultdict(list))
    with (ROOT / 'results' / filename).open(newline='') as stream:
        for row in csv.DictReader(stream):
            name = Path(row['file']).stem
            times[name, row.get('process')][row['method']].append(float(row['ns']))
    return times


def speed(times, controls, candidate):
    return min(median(times[c]) for c in controls) / median(times[candidate])


def figure(name):
    return ET.parse(DOCS / 'figures' / f'{name}.svg').getroot()


def element(svg, ident):
    return svg.find(f".//*[@id='{ident}']")


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = {name: times for (name, _), times in samples('confirm-raw.csv').items()}
        cls.report = (DOCS / 'report.md').read_text(encoding='utf-8')

    def test_links_and_accessibility(self):
        images = re.findall(r'!\[([^\]]*)\]\(([^)]+)\)', self.report)
        self.assertGreaterEqual(len(images), 3)
        for link in re.findall(r'\]\(([^)]+)\)', self.report):
            self.assertTrue((DOCS / link.split('#')[0]).is_file(), link)
        for alt, path in images:
            self.assertTrue(alt.strip())
            root = ET.parse(DOCS / path).getroot()
            self.assertEqual(root.get('role'), 'img')
            self.assertTrue(root.get('viewBox'))
            for tag in ('title', 'desc'):
                item = root.find('{*}' + tag)
                self.assertTrue(item.text.strip())
                self.assertIn(item.get('id'), root.get('aria-labelledby').split())
            ids = [e.get('id') for e in root.iter() if 'id' in e.attrib]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertIsNone(root.find('.//{*}script'))

    def test_aggregates_and_density_marks(self):
        svg = figure('density')
        self.assertEqual(len(self.raw), 461)
        for times in self.raw.values():
            self.assertEqual(len(times), 11)
            self.assertTrue(all(len(t) == 11 for t in times.values()))
        for phase, refs, target in [('enum', ENUM, 'frontier'), ('lattice', LATTICE, 'sieve')]:
            ratios = {k: speed(t, refs, target) for k, t in self.raw.items()}
            vals = ratios.values()
            self.assertGreater(min(vals), 1)
            self.assertIn(f'461/461 | {median(vals):.3f}× | {geometric_mean(vals):.3f}× | '
                          f'{min(vals):.3f}× (`{min(ratios, key=ratios.get)}`) | '
                          f'{max(vals):.3f}× (`{max(ratios, key=ratios.get)}`)', self.report)
            for d in range(1, 10):
                data = [ratios[f'r{d}-{i:02d}'] for i in range(50)]
                q1, mid, q3 = quantiles(data, method='inclusive')
                key = f'{phase}-{d}'
                marks = [(key + '-range', min(data), max(data)), (key + '-iqr', q1, q3)]
                for ident, low, high in marks:
                    line = element(svg, ident)
                    for attr, val in [('x1', low), ('x2', high)]:
                        self.assertAlmostEqual(float(line.get(attr)), 120 + 680 * log(val, 12), delta=.01)
                self.assertAlmostEqual(float(element(svg, key).get('cx')), 120 + 680 * log(mid, 12), delta=.01)
                self.assertEqual(element(svg, key + '-label').text, f'{mid:.2f}×')

    def test_readme_speedups(self):
        svg = figure('speedup')
        expected = sorted(speed(t, LATTICE, 'sieve') for t in self.raw.values())
        points = element(svg, 'ranked').get('points').split()
        self.assertEqual(len(points), len(expected))
        for i, (point, ratio) in enumerate(zip(points, expected)):
            x, y = map(float, point.split(','))
            self.assertAlmostEqual(x, 96 + 918*i/(len(expected)-1), delta=.01)
            self.assertAlmostEqual(y, 474 - (ratio-1)*86, delta=.01)
        for key, value in [('minimum', min(expected)), ('median', median(expected)), ('maximum', max(expected))]:
            self.assertEqual(element(svg, key).text, f'{value:.2f}×')
        self.assertEqual(float(element(svg, 'parity').get('y1')), 474)

    def test_named_markers_and_speedups(self):
        svg = figure('named')
        named = {k: t for k, t in self.raw.items() if not re.fullmatch(r'r\d-\d\d', k)}
        self.assertEqual(len(named), 11)
        for key, t in named.items():
            best = min(LATTICE, key=lambda c: median(t[c]))
            candidate = element(svg, key + '-candidate')
            control = element(svg, key + '-control')
            for x, method in [(float(candidate.get('cx')), 'sieve'),
                              (float(control.get('x')) + float(control.get('width')) / 2, best)]:
                self.assertAlmostEqual(x, 220 + 98 * log10(median(t[method]) / 100), delta=.01)
            ratio = f'{speed(t, LATTICE, "sieve"):.3f}×'
            self.assertEqual(element(svg, key + '-label').text, ratio)
            row = next(line for line in self.report.splitlines() if line.startswith(f'| `{key}` |'))
            self.assertIn(f'`{best}` | {median(t[best])/1000:,.3f} | '
                          f'{median(t["sieve"])/1000:,.3f} | {ratio}', row)

    def test_overlap_and_separate_recheck(self):
        checks = samples('recheck.csv')
        weak = {k for k, t in self.raw.items()
                if min(sorted(t[c])[2] for c in ENUM) <= sorted(t['frontier'])[8]}
        self.assertEqual(weak, {k for k, _ in checks})
        self.assertEqual(len(weak), 4)
        for key in weak:
            runs = [checks[key, str(i)] for i in range(5)]
            pooled = {c: [ns for t in runs for ns in t[c]] for c in (*ENUM, 'frontier')}
            ratios = [speed(t, ENUM, 'frontier') for t in runs]
            t = self.raw[key]
            wins = sum(ns < min(t[c][i] for c in ENUM) for i, ns in enumerate(t['frontier']))
            middle = min(sorted(t[c])[2] for c in ENUM) / sorted(t['frontier'])[8]
            self.assertIn(f'| `{key}` | {speed(t, ENUM, "frontier"):.3f}× | {wins}/11 | '
                          f'{middle:.3f} | {speed(pooled, ENUM, "frontier"):.3f}× | '
                          f'{min(ratios):.3f}–{max(ratios):.3f}× |', self.report)

    def test_readme_upstream_runtimes(self):
        svg = figure('upstream')
        readme = (ROOT.parent / 'README.md').read_text(encoding='utf-8')
        self.assertIn('](benchmarks/figures/upstream.svg)', readme)
        self.assertEqual(svg.get('role'), 'img')
        self.assertTrue(svg.find('{*}desc').text.strip())
        with (ROOT / 'results/upstream-ms.csv').open(newline='') as stream:
            rows = {r['dataset']:r for r in csv.DictReader(stream)}
        self.assertEqual(len(rows), 20)
        groups = {'lattice': ('sieve_ms', 'addextent', 'latticecbo'),
                  'enumeration': ('frontier_ms', 'inclose5', 'ODIS-NextClosure',
                                  'ODIS-FCbO', 'Caspailleur-LCM')}
        for group, methods in groups.items():
            panel = element(svg, group)
            for method in methods:
                series = element(panel, method)
                times = {key:float(row[method]) for key,row in rows.items()}
                styles = set()
                for key, ms in times.items():
                    marker = element(series, method+'-'+key)
                    self.assertAlmostEqual(float(marker.get('cx')), 578 + 64*log10(ms), delta=.01)
                    styles.add(tuple(marker.get(attr) for attr in ('fill', 'r', 'opacity')))
                self.assertEqual(len(styles), 1, 'All contexts should use the same marker')
                mean = geometric_mean(times.values())
                self.assertEqual(element(series, method+'-mean').text, f'{mean:.3f}')
                self.assertIsNone(element(series, method+'-example'))

    def test_upstream_table_in_milliseconds(self):
        with (ROOT / 'results/upstream-ms.csv').open(newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 20)
        self.assertEqual(sum(float(r['addextent']) < float(r['latticecbo']) for r in rows), 7)
        for key in ('zoo', 'mushroom'):
            row = next(r for r in rows if r['dataset'] == key)
            self.assertEqual(float(row['sieve_ms']), median(self.raw[key]['sieve']) / 1e6)
            cells = [f'{float(row[c]):,.3f}' for c in ('sieve_ms', 'addextent', 'latticecbo')]
            self.assertIn(f'| `{key}` | ' + ' | '.join(cells) + ' |', self.report)

    def test_hasse_is_exact_transitive_reduction(self):
        svg = figure('missmarple')
        lines = (ROOT / 'data/missmarple.cxt').read_text().splitlines()
        rows = [{i for i, bit in enumerate(row) if bit == 'X'} for row in lines[-12:]]
        closed = {frozenset(range(6))}
        for row in rows:
            closed |= {intent & row for intent in closed}
        nodes = {}
        for label in svg.findall('.//{*}text'):
            if label.get('id', '').startswith('intent-'):
                ident = label.get('id').split('-')[1]
                intent = frozenset(map(int, re.findall(r'\d+', label.text)))
                nodes[ident] = intent
                self.assertEqual(int(element(svg, 'extent-' + ident).text), sum(intent <= r for r in rows))
        self.assertEqual(set(nodes.values()), closed)
        self.assertEqual(len(nodes), 13)
        covers = {(a, b) for a in closed for b in closed if a < b and not any(a < c < b for c in closed)}
        edges = []
        for line in svg.findall('.//{*}line'):
            if line.get('id', '').startswith('cover-'):
                _, a, b = line.get('id').split('-')
                self.assertLess(float(line.get('y1')), float(line.get('y2')))
                edges.append((nodes[a], nodes[b]))
        self.assertEqual(len(edges), 21)
        self.assertEqual(set(edges), covers)
