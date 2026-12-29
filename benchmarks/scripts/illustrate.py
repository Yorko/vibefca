"""Draw the report from frozen medians and one untimed, local lattice dump."""
import csv
from math import isclose, log, log10
from pathlib import Path
from statistics import geometric_mean, quantiles
import subprocess
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'figures'
NAMES = {
    'missmarple': 'Miss Marple', 'living': 'Living beings', 'animals': 'Animals',
    'a5': 'A5', 'seasoning': 'Seasoning', 'zoo': 'Zoo', 'bob-ross': 'Bob Ross',
    'segments': 'Segments', 'random50': 'Random 50', 'nursery': 'Nursery',
    'mushroom': 'Mushroom',
}
DENSITIES = range(1, 10)
INK, MUTED, RULE, STRIPE = '#112e42', '#425b6b', '#cfdae0', '#f3f7f9'
LATTICE, ENUM, CONTROL = '#006e63', '#4748a2', '#a3480a'


class Figure:
    """SVG primitives in a common 1080-unit frame. Keep labels as real text."""

    def __init__(self, height, section, detail, title, subtitle, description):
        self.root = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width='1080',
                               height=str(height), viewBox=f'0 0 1080 {height}', role='img',
                               **{'aria-labelledby': 'title desc', 'font-family': 'Helvetica Neue, Arial, sans-serif'})
        self.add('title', id='title').text = title
        self.add('desc', id='desc').text = description
        self.rect(0, 0, 1080, height, 'white')
        self.rect(36, 26, 6, 20, LATTICE)
        self.text(54, 43, section, 17, LATTICE, bold=True)
        self.text(1044, 43, detail, 18, MUTED, 'end')
        self.text(36, 90, title, 35, bold=True)
        self.text(36, 124, subtitle, 21, MUTED)

    def add(self, tag, *, parent=None, **attrs):
        return ET.SubElement(self.root if parent is None else parent, tag,
                             {k.replace('_', '-'): str(v) for k, v in attrs.items()})

    def text(self, x, y, label, size=20, color=INK, anchor='start', bold=False, **attrs):
        self.add('text', x=x, y=y, fill=color, font_size=size, text_anchor=anchor,
                 font_weight=700 if bold else 400, **attrs).text = str(label)

    def line(self, x1, y1, x2, y2, color, width=1.5, **attrs):
        self.add('line', x1=x1, y1=y1, x2=x2, y2=y2, stroke=color, stroke_width=width, **attrs)

    def rect(self, x, y, w, h, color, **attrs):
        self.add('rect', x=x, y=y, width=w, height=h, fill=color, **attrs)

    def dot(self, x, y, r, color, **attrs):
        return self.add('circle', cx=x, cy=y, r=r, fill=color, **attrs)

    def grid(self, rows, step, ticks, note):
        bottom = 232 + rows * step
        self.line(36, 188, 1044, 188, RULE)
        for i in range(0, rows, 2):
            self.rect(30, 232 + step * i, 1020, step, STRIPE)
        for x, tick in ticks:
            self.text(x, 218, tick, 18, MUTED, 'middle', True)
            self.line(x, 232, x, bottom, RULE)
        self.line(36, bottom, 1044, bottom, RULE)
        self.text(36, bottom + 36, note, 19, MUTED)

    def xml(self):
        ET.indent(self.root)
        return ET.tostring(self.root, encoding='unicode') + '\n'


def load_cases():
    with (ROOT / 'results/confirm.csv').open(newline='', encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    cases = {r['dataset']: r for r in rows}
    sweep = {f'r{d}-{i:02d}' for d in DENSITIES for i in range(50)}
    if len(rows) != len(cases) or set(cases) != sweep | set(NAMES):
        raise ValueError('Expected the 11 named cases and all 450 density cases exactly once')
    return cases


def speed(row, phase):
    # Use the original per-method medians, not the rounded speedup column.
    target = 'sieve' if phase == 'lattice' else 'frontier'
    best = row['fastest_' + phase]
    ratio = float(row[best + '_ns']) / float(row[target + '_ns'])
    if not isclose(ratio, float(row[phase + '_speedup']), rel_tol=0, abs_tol=0.00000051):
        raise ValueError('Inconsistent ratio for ' + row['dataset'])
    return ratio


def ranked_speedup(cases):
    """One x position per context, no binning or smoothing."""
    ratios = sorted(speed(row, 'lattice') for row in cases.values())
    n = len(ratios)
    mid = n // 2
    fig = Figure(596, 'VibeFCA   /   FULL LATTICE', '461 inputs   ·   11 trials per method',
                 'How much faster was lattice construction?',
                 'Fastest of 6 C++ baselines ÷ VibeFCA median   ·   All concepts and cover edges',
                 f'All {n} ratios exceed parity against the fastest available C++ baseline per input '
                 f'(NextClosure, FCbO, or In-Close paired with Lindig or Bordat). The slowest gain is '
                 f'{ratios[0]:.2f} times, the median {ratios[mid]:.2f} and the largest gain {ratios[-1]:.2f}.')
    points = [(96 + 918*i/(n-1), 474 - 86*(r-1)) for i,r in enumerate(ratios)]
    coords = ' '.join(f'{x:.3f},{y:.3f}' for x,y in points)
    fig.add('polygon', points=f'96,474 {coords} 1014,474', fill='#d6efe9')
    for k in [1,2,3,4]:
        y = 474 - (k-1)*86
        fig.text(73,y+7,f'{k}×',21,MUTED,'end',True)
        if k == 1:
            fig.line(96,y,1014,y,CONTROL,2.5,id='parity',stroke_dasharray='8 6')
        else:
            fig.line(96,y,1014,y,RULE,1.3)
    fig.add('polyline', id='ranked', points=coords, fill='none', stroke=LATTICE,
            stroke_width='4', stroke_linejoin='round', stroke_linecap='round')
    # Callouts stay above the curve, leaving the 1× reference unobstructed.
    for i, ident, text, tx, ty in [(0,'minimum','Minimum',148,354),
                                   (mid,'median','Median',555,278),
                                   (n-1,'maximum','Maximum',892,190)]:
        x,y = points[i]
        if i == n-1:
            fig.line(tx+60,y,x,y,LATTICE,1.5)
        else:
            fig.add('polyline', points=f'{x},{y} {x},{ty+16} {tx},{ty+16}',
                    fill='none', stroke=LATTICE, stroke_width=1.5)
        fig.dot(x,y,6,'white',stroke=LATTICE,stroke_width=3)
        fig.text(tx,ty-34,text,20,MUTED,'middle',True)
        fig.text(tx,ty,f'{ratios[i]:.2f}×',31,LATTICE,'middle',True,id=ident)
    fig.text(1000,462,'1×  equal time',19,CONTROL,'end',True)
    for x,label in [(96,'1'),(555,str(mid+1)),(1014,str(n))]:
        fig.text(x,504,label,19,MUTED,'middle')
    fig.text(555,542,'Contexts ranked by speedup, from smallest to largest',21,INK,'middle',True)
    fig.text(555,574,'Compared per input against the fastest of 6 C++ implementations (NextClosure / FCbO / In-Close × Lindig / Bordat)',17,MUTED,'middle')
    return fig.xml()


def upstream():
    """Plot absolute times, keeping the two distinct output contracts separate."""
    with (ROOT / 'results/upstream-ms.csv').open(newline='', encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    expected = set(NAMES) | {f'r{d}-00' for d in DENSITIES}
    if len(rows) != len(expected) or {r['dataset'] for r in rows} != expected:
        raise ValueError('Expected the 20 shared upstream inputs exactly once')

    fig = Figure(778, 'VibeFCA   /   UPSTREAM COMPARISON', 'Apple M3 Pro   ·   Lower is faster',
                 'Running times on 20 shared contexts',
                 'Time per call   ·   Logarithmic axis   ·   Each context has equal weight',
                 'VibeFCA and FCA4J build lattices. VibeFCA, In-Close5, ODIS and Caspailleur '
                 'also have enumeration timings. Diamonds summarize the 20 context medians.')

    def scale(ms):
        return round(578 + 64 * log10(ms), 3)

    def diamond(x, y, **attrs):
        fig.add('polygon', points=f'{x},{y-10} {x+10},{y} {x},{y+10} {x-10},{y}',
                fill=LATTICE, stroke='white', stroke_width=1.5, **attrs)

    fig.dot(44, 161, 5, MUTED)
    fig.text(60, 168, 'One context median', 20)
    diamond(317, 161)
    fig.text(336, 168, 'Geometric mean of 20 medians', 20, LATTICE, bold=True)

    panels = [
        ('lattice', 'Lattice construction', 240, [('sieve_ms', 'VibeFCA'),
            ('latticecbo', 'FCA4J · LatticeCbO CSR'), ('addextent', 'FCA4J · AddExtent')]),
        ('enumeration', 'Concept enumeration', 456, [('frontier_ms', 'VibeFCA'),
            ('inclose5', 'In-Close5'), ('ODIS-NextClosure', 'ODIS · NextClosure'),
            ('ODIS-FCbO', 'ODIS · FCbO'), ('Caspailleur-LCM', 'Caspailleur · LCM')]),
    ]
    for group, title, top, methods in panels:
        bottom = top + len(methods)*52
        fig.text(36, top-15, title, 21, INK, bold=True)
        fig.text(1040, top-15, 'Geo. mean (ms)', 19, LATTICE, 'end', True)
        fig.rect(30, top, 1020, 52, '#e2f3ef')
        for i in range(2, len(methods), 2):
            fig.rect(30, top+52*i, 1020, 52, STRIPE)
        for exponent, label in zip(range(-4, 5, 2), ('100 ns', '10 µs', '1 ms', '100 ms', '10 s')):
            x = scale(10**exponent)
            fig.text(x, top-15, label, 18, MUTED, 'middle', True)
            fig.line(x, top, x, bottom, RULE)
        fig.line(30, bottom, 1050, bottom, RULE)
        panel = fig.add('g', id=group)
        for i, (key, label) in enumerate(methods):
            series = fig.add('g', parent=panel, id=key)
            y = top+26+52*i
            fig.text(38, y+7, label, 20, LATTICE if i==0 else INK, bold=i==0, parent=series)
            times = {row['dataset']:float(row[key]) for row in rows}
            mean = geometric_mean(times.values())
            for name, ms in times.items():
                dot = fig.dot(scale(ms), y, 4.5, MUTED, opacity=.65, parent=series, id=f'{key}-{name}')
                ET.SubElement(dot, 'title').text = f'{label} · {name}: {ms:,.5g} ms'
            diamond(scale(mean), y, parent=series)
            fig.text(1040, y+7, f'{mean:.3f}', 21, LATTICE, 'end', True, parent=series, id=key+'-mean')
    fig.text(36, 754, 'Outputs differ by implementation. VibeFCA times exclude Python conversion.', 19, MUTED)
    return fig.xml()


def density(cases):
    fig = Figure(848, '01   /   DENSITY SWEEP', '50 × 20 matrices   ·   50 per density   ·   11 trials per method',
                 'Speedup by input density', 'Fastest matched control median ÷ candidate median   ·   Log scale   ·   1× is parity',
                 'Each pair shows the full lattice above intents alone. Lines span all 50 contexts; '
                 'thick bars show the middle half and circles the medians. At p = 0.9 the medians '
                 'are 2.44× and 8.07× respectively. The lowest individual ratio is 1.04× at p = 0.5.')
    for x, color, label in [(36, LATTICE, 'Full lattice (upper)'), (273, ENUM, 'Intents only (lower)')]:
        fig.rect(x, 155, 23, 10, color)
        fig.text(x + 34, 167, label, 19, color, bold=True)
    fig.line(540, 160, 576, 160, MUTED, 2)
    for x in (540, 576):
        fig.line(x, 154, x, 166, MUTED, 2)
    fig.text(586, 167, 'Min–max', 19)
    fig.rect(706, 153, 36, 14, MUTED)
    fig.text(752, 167, 'Middle 50%', 19)
    fig.dot(916, 160, 5, 'white', stroke=MUTED, stroke_width=2.5)
    fig.text(933, 167, 'Median', 19)

    def scale(value):
        return round(120 + 680 * log(value, 12), 3)

    fig.grid(9, 62, [(scale(v), f'{v}×') for v in (1, 1.5, 2, 3, 4, 6, 8, 12)],
             'p = probability of a present cell. Spread is across inputs, not trials. Columns at right give medians.')
    fig.text(59, 218, 'p', 20, MUTED, 'middle', True)
    fig.line(120, 232, 120, 790, MUTED, 2)
    for phase, label, color, offset, col in [('lattice', 'Lattice', LATTICE, -12, 893),
                                             ('enum', 'Intents', ENUM, 12, 996)]:
        fig.text(col, 218, label, 19, color, 'middle', True)
        for d in DENSITIES:
            values = [speed(cases[f'r{d}-{i:02d}'], phase) for i in range(50)]
            q1, mid, q3 = quantiles(values, method='inclusive')
            low, high = scale(min(values)), scale(max(values))
            key = f'{phase}-{d}'
            center = 263 + (d - 1) * 62
            y = center + offset
            if phase == 'lattice':
                fig.text(59, center + 7, f'0.{d}', 21, INK, 'middle', True)
            fig.line(low, y, high, y, color, 2, id=key + '-range')
            for x in (low, high):
                fig.line(x, y - 5, x, y + 5, color, 2)
            fig.line(scale(q1), y, scale(q3), y, color, 14, id=key + '-iqr')
            fig.dot(scale(mid), y, 5, 'white', stroke=color, stroke_width=2.5, id=key)
            fig.text(col, center + 7, f'{mid:.2f}×', 21, color, 'middle', True, id=key + '-label')
    return fig.xml()


def named(cases):
    fig = Figure(818, '02   /   NAMED CONTEXTS', '11 contexts   ·   11 trials per method',
                 'Time to build each named lattice',
                 'Median time per call, including enumeration and covers   ·   Log scale   ·   Lower is faster',
                 'Each circle is left of its corresponding square. Speedup ranges from 1.606× on '
                 'Miss Marple to 4.466× on A5. Mushroom takes 298.46 ms versus 853.44 ms.')
    fig.dot(44, 160, 8, LATTICE)
    fig.text(64, 167, 'VibeFCA', 20, LATTICE, bold=True)
    fig.rect(263, 153, 14, 14, CONTROL)
    fig.text(289, 167, 'Fastest of six matched controls', 20, CONTROL, bold=True)
    fig.text(1044, 167, 'Speedup = control ÷ VibeFCA', 19, MUTED, 'end')
    labels = ['100 ns', '1 µs', '10 µs', '100 µs', '1 ms', '10 ms', '100 ms', '1 s']
    fig.grid(11, 48, [(220 + i * 98, label) for i, label in enumerate(labels)],
             'Sorted by candidate time. Gaps show relative gains, not seconds saved.')
    fig.text(40, 218, 'Context', 19, MUTED, bold=True)
    fig.text(1040, 218, 'Speedup', 19, MUTED, 'end', True)

    def scale(ns):
        return round(220 + 98 * log10(float(ns) / 100), 3)

    for i, name in enumerate(sorted(NAMES, key=lambda k: float(cases[k]['sieve_ns']))):
        row = cases[name]
        left, right = scale(row['sieve_ns']), scale(row[row['fastest_lattice'] + '_ns'])
        y = 256 + 48 * i
        fig.text(40, y + 7, NAMES[name], 20)
        fig.line(left, y, right, y, MUTED, 3)
        fig.dot(left, y, 7.5, LATTICE, id=name + '-candidate')
        fig.rect(right - 6.5, y - 6.5, 13, 13, CONTROL, id=name + '-control')
        fig.text(1040, y + 7, f'{speed(row, "lattice"):.3f}×', 21, LATTICE, 'end', True, id=name + '-label')
    return fig.xml()


# Only the layout is hand-set. Keys are intents, not traversal-dependent node IDs.
POSITIONS = {
    (): (540, 218),
    (3,): (134, 340), (5,): (390, 340), (0,): (690, 340), (2,): (946, 340),
    (3, 5): (113, 512), (0, 3): (325, 512), (0, 5): (540, 512),
    (0, 2): (755, 512), (2, 5): (967, 512),
    (3, 4, 5): (159, 632), (1, 2, 5): (921, 632),
    tuple(range(6)): (540, 754),
}


def missmarple():
    path = ROOT / 'data/missmarple.cxt'
    lines = path.read_text(encoding='ascii').splitlines()
    if lines[2:4] != ['12', '6'] or len(lines) != 5 + 12 + 6 + 12:
        raise ValueError('Expected the normalized 12 × 6 Miss Marple context')
    rows = [{i for i, cell in enumerate(r) if cell == 'X'} for r in lines[-12:]]
    binary = ROOT / 'build/fca'
    if not binary.is_file():
        raise SystemExit('Missing benchmark driver. Run make native from the repository root.')
    dump = subprocess.check_output([binary, 'dump', path], text=True)
    nodes, edges = {}, []
    for line in dump.splitlines():
        kind, *fields = line.split()
        i, *rest = map(int, fields)
        if kind == 'intent':
            nodes[i] = tuple(sorted(rest))
        elif kind == 'edge':
            edges.append((i, rest[0]))
        else:
            raise ValueError('Unexpected dump record')
    if set(nodes.values()) != POSITIONS.keys() or len(nodes) != 13:
        raise ValueError('Unexpected Miss Marple lattice')
    if (len(set(edges)) != len(edges) or len(edges) != 21
            or any(not set(nodes[a]) < set(nodes[b]) for a, b in edges)):
        raise ValueError('Unexpected Miss Marple covers')

    fig = Figure(810, '03   /   HASSE DIAGRAM', '12 objects   ·   6 attributes   ·   13 concepts   ·   21 covers',
                 'The Miss Marple lattice',
                 'Read downwards: each line adds attributes with no closed intent in between.',
                 'All 13 closed intents with their extent sizes. The highlighted chain is the empty set, '
                 '{2}, {2, 5}, {1, 2, 5}, then all six attributes. Object counts fall from 12 to 3, 2, 1 and 0.')
    fig.text(36, 164, 'Node: {attribute indices}  |  object count', 19, bold=True)
    fig.line(797, 157, 837, 157, LATTICE, 5)
    fig.text(850, 164, 'One maximal chain', 19, LATTICE, bold=True)
    coords = {i: POSITIONS[intent] for i, intent in nodes.items()}
    chain = {(), (2,), (2, 5), (1, 2, 5), tuple(range(6))}

    # Fan edges out over the width of each label. A white under-stroke makes
    # crossings distinguishable from junctions even in monochrome.
    def port(i, neighbors, below):
        order = sorted(neighbors, key=coords.get)
        x, y = coords[i]
        return {j: (x + 27 * (k - (len(order) - 1) / 2), y + (24 if below else -24))
                for k, j in enumerate(order)}

    starts = {i: port(i, [b for a, b in edges if a == i], True) for i in nodes}
    ends = {i: port(i, [a for a, b in edges if b == i], False) for i in nodes}
    for a, b in edges:
        active = nodes[a] in chain and nodes[b] in chain
        fig.line(*starts[a][b], *ends[b][a], 'white', 11)
        fig.line(*starts[a][b], *ends[b][a], LATTICE if active else '#647d8e',
                 5 if active else 3, id=f'cover-{a}-{b}')
    for i, intent in nodes.items():
        x, y = coords[i]
        active = intent in chain
        width = 120 + 24 * max(0, len(intent) - 1)
        split = x + width / 2 - 46
        label = '{' + ', '.join(map(str, intent)) + '}' if intent else '∅'
        size = sum(set(intent) <= r for r in rows)
        fig.rect(x - width / 2, y - 24, width, 48, LATTICE if active else STRIPE,
                 stroke=LATTICE if active else '#688091', stroke_width=2, rx=10)
        fig.line(split, y - 14, split, y + 14, '#a6cac8' if active else '#a8bac5')
        fig.text(x - 23, y + 7, label, 20, 'white' if active else INK, 'middle', True, id=f'intent-{i}')
        fig.text(split + 23, y + 7, size, 20, 'white' if active else MUTED, 'middle', id=f'extent-{i}')
    return fig.xml()


if __name__ == '__main__':
    cases = load_cases()
    figures = {'speedup.svg': ranked_speedup(cases), 'upstream.svg': upstream(), 'density.svg': density(cases),
               'named.svg': named(cases), 'missmarple.svg': missmarple()}
    OUT.mkdir(exist_ok=True)
    for filename, svg in figures.items():
        (OUT / filename).write_text(svg, encoding='utf-8')
