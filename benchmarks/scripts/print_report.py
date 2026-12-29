"""Typeset the three-page vector brief for the recorded run (requires librsvg)."""
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path
from xml.etree import ElementTree as ET

from illustrate import ROOT, OUT, INK, MUTED, RULE, LATTICE, Figure

# Narrative specific to the frozen run; the detailed tables live in benchmarks/report.md.
PAGES = [
    ('density', 'VibeFCA', 'Exact concept lattices on 461 binary contexts',
     [('461 / 461', 'faster lattice medians'), ('2.064×', 'median lattice speedup'),
      ('1.363×', 'smallest lattice speedup')],
     'A different bottleneck at high density',
     ['At 90% density, the median gain was 8.07× for finding intents, but only 2.44× for',
      'building the lattice. Packing 64 combinations of missing attributes into a word',
      'accelerated enumeration. The algorithm still had to find every immediate link.'],
     'Each comparison uses the fastest matched control on that input. The 450 random',
     'matrices above dominate the aggregate. The other 11 contexts appear on page 2.'),
    ('named', 'Where time was saved', 'Named contexts range from 13 to 238,710 concepts',
     [('2.067×', 'median lattice speedup'), ('853.44 ms', 'Mushroom · best control'),
      ('298.46 ms', 'Mushroom · VibeFCA')],
     'The largest ratio is not the largest saving',
     ['A5 was 4.47× faster, but saved only about 2.5 microseconds. Mushroom saved',
      'about 555 milliseconds per call while returning 238,710 concepts and 1,370,991',
      'covers. Both timings include enumeration, indexing, edge construction and teardown.'],
     'Controls: NextClosure, FCbO and a vertical In-Close variant, each paired with Lindig',
     'or Bordat. The separate upstream programs differ in output and are not controls.'),
    ('missmarple', 'From concepts to covers', 'A worked example from the 12-row Miss Marple context',
     [('13', 'distinct closed intents'), ('21', 'immediate links'),
      ('1.606×', 'full-lattice speedup')],
     'Read down the green chain',
     ['The empty intent matches every object. Requiring attribute 2 leaves three objects;',
      'requiring 5 as well leaves two. The intent {2, 5} lies between {2} and {1, 2, 5}, so',
      'there is no direct cover between the latter two. A line crossing is not a concept.'],
     'The candidate won at least 10 of 11 lattice rounds on each input. Enumeration alone',
     'had four overlapping middle ranges. These were tuning inputs, not a holdout set.'),
]


def page(number, spec):
    key, title, subtitle, metrics, heading, body, line1, line2 = spec
    fig = Figure(1527, 'VIBEFCA     /     BENCHMARK BRIEF', f'{number:02}    /    03',
                 title, subtitle, heading)
    fig.root.set('width', '210mm')
    fig.root.set('height', '297mm')
    fig.line(36, 154, 1044, 154, RULE)
    for x, (value, label) in zip((36, 380, 724), metrics):
        fig.text(x, 219, value, 44, LATTICE, bold=True)
        fig.text(x, 255, label, 22, MUTED)
    fig.line(36, 285, 1044, 285, RULE)
    # Reuse the exact chart geometry. Inline only the generated SVG children.
    chart = ET.parse(OUT / (key + '.svg')).getroot()
    group = fig.add('g', transform='translate(0 301)')
    for node in chart:
        node.tag = node.tag.removeprefix('{http://www.w3.org/2000/svg}')
        if node.tag not in ('title', 'desc'):
            group.append(node)
    fig.line(36, 1158, 1044, 1158, RULE)
    fig.text(36, 1207, heading, 29, INK, bold=True)
    for i, text in enumerate(body):
        fig.text(36, 1250 + 33*i, text, 23)
    for i, text in enumerate((line1,line2)):
        fig.text(36, 1378 + 31*i, text, 22, MUTED)
    fig.line(36, 1450, 1044, 1450, RULE)
    fig.text(36, 1490, 'Apple M3 Pro   /   C++20   /   1 thread   /   11 shuffled rounds', 18, MUTED)
    fig.text(1044, 1490, 'Methods: benchmarks/report.md', 18, MUTED, 'end')
    return fig.xml()


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        pages = []
        for i, spec in enumerate(PAGES, 1):
            target = Path(tmp, f'page-{i}.svg')
            target.write_text(page(i, spec), encoding='utf-8')
            pages.append(target)
        subprocess.run(['rsvg-convert', '-f', 'pdf', '-o', ROOT / 'benchmarks.pdf', *pages], check=True)
