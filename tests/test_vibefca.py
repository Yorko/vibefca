import itertools
from pathlib import Path
import tempfile
import unittest

import vibefca as fs


def oracle(rows, width):
    """All row intersections (including the empty meet), then covers by definition."""
    objects = [frozenset(j for j, bit in enumerate(row) if bit) for row in rows]
    intents = {frozenset(range(width))}
    for obj in objects:
        intents |= {intent & obj for intent in intents}
    extents = {a: tuple(i for i, obj in enumerate(objects) if a <= obj) for a in intents}
    edges = {(a, b) for a in intents for b in intents
             if a < b and not any(a < mid < b for mid in intents)}
    return extents, edges


class LatticeTests(unittest.TestCase):
    def check_context(self, rows, width):
        extents, edges = oracle(rows, width)
        graph = fs.lattice((iter(row) for row in rows), n_attributes=width)
        self.assertIsInstance(graph, fs.Lattice)
        self.assertEqual((graph.n_objects, graph.n_attributes), (len(rows), width))
        self.assertEqual(len(graph), len(extents))
        self.assertEqual(fs.enumerate_masks(rows, n_attributes=width), graph.intent_masks)
        intents = graph.intents
        keys = tuple(map(frozenset, intents))
        self.assertCountEqual(keys, list(extents))
        for i, a in enumerate(keys):
            self.assertEqual(graph.intent(i), tuple(sorted(a)))
            self.assertEqual(intents[i], graph.intent(i))
            self.assertEqual(graph.intent_masks[i], sum(1 << j for j in a))
            self.assertEqual(graph.extent(i), extents[a])
        for i, j in graph.edges:
            self.assertTrue(0 <= i < len(graph) and 0 <= j < len(graph))
        self.assertCountEqual([(keys[i], keys[j]) for i, j in graph.edges], edges)

    def test_exhaustive_tiny_contexts(self):
        for n, m in itertools.product(range(4), repeat=2):
            for rows in itertools.product(list(itertools.product((0, 1), repeat=m)), repeat=n):
                with self.subTest(rows=rows, m=m):
                    self.check_context(rows, m)

    def test_empty_dimensions(self):
        self.assertEqual(fs.lattice([]).intents, ((),))
        self.assertEqual(fs.lattice([[], []]).extent(0), (0, 1))
        self.check_context([], 128)
        self.check_context([()] * 65, 0)

    def test_original_positions_are_preserved(self):
        rows = [[True, False], [0, 1], [1, 0]]
        graph = fs.lattice(rows)
        rows[0][0] = False
        self.assertEqual(graph.extent(graph.intent_masks.index(1)), (0, 2))
        self.assertEqual(graph.intent_masks, fs.enumerate_masks(['10', '01', '10']))

    def test_mask_and_extent_boundaries(self):
        for m in (63, 64, 65, 127, 128):
            for n in (64, 65, 130):
                with self.subTest(n=n, m=m):
                    rows = [[int(j in (0, 63, 64, m - 1, i % 5)) for j in range(m)]
                            for i in range(n)]
                    rows[-1] = [1] * m
                    rows[0] = [int(j == m - 1) for j in range(m)]
                    self.check_context(rows, m)

    def test_more_than_64_concepts(self):
        for width in (7, 128):
            rows = [[int(i != j) for j in range(width)] for i in range(7)]
            self.check_context(rows, width)
            self.check_context(rows * 10, width)

    def test_bad_dimensions_and_values(self):
        for solve in (fs.lattice, fs.enumerate_masks):
            for rows in ([[1], []], [[2]], [[-1]], ['1X'], [itertools.repeat(0)]):
                with self.assertRaises(ValueError):
                    solve(rows)
            for rows in (None, [0], [[0.0]], [[None]], '01'):
                with self.assertRaises(TypeError):
                    solve(rows)
            for width in (-1, 129, 10**100):
                with self.assertRaises(ValueError):
                    solve([], n_attributes=width)
            for width in (False, 1.0, '1'):
                with self.assertRaises(TypeError):
                    solve([], n_attributes=width)
            with self.assertRaises(ValueError):
                solve([[0]], n_attributes=0)
            with self.assertRaises(TypeError):
                solve([], 1)

    def test_object_limit(self):
        with self.assertRaises(ValueError):
            fs.lattice(itertools.repeat((), 1_000_001))

    def test_node_bounds(self):
        graph = fs.lattice([[1]])
        for get in (graph.intent, graph.extent):
            for node in (-1, 1, 10**100):
                with self.assertRaises(IndexError):
                    get(node)
            for node in (False, 0.0, '0'):
                with self.assertRaises(TypeError):
                    get(node)

    def test_native_checks_before_dispatch(self):
        from vibefca import _native

        for m, masks in ((-1, ()), (129, ()), (1, (2,)), (65, (1 << 65,))):
            with self.assertRaises(ValueError):
                _native.solve(m, masks, True)
        for m in (64, 128):
            for value in (-1, 1 << m):
                with self.assertRaises(OverflowError):
                    _native.solve(m, (value,), False)
            with self.assertRaises(TypeError):
                _native.solve(m, (None,), False)
        self.assertEqual(_native.solve(0, (), True), ((0,), ()))


class CxtTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'sample context.cxt'

    def test_cxt_uses_label_order_not_label_values(self):
        self.path.write_bytes(b'B\r\nname\r\n3\r\n2\r\n\r\nz\r\na\r\nz\r\nB\r\nA\r\nX.\r\n.x\r\nx.')
        graph = fs.lattice_from_cxt(self.path)
        self.assertEqual(graph, fs.lattice(['10', '01', '10']))
        self.assertEqual(graph.extent(graph.intent_masks.index(1)), (0, 2))

    def test_cxt_empty_dimensions(self):
        self.path.write_bytes(b'B\n\n0\n2\n\na\nb\n')
        self.assertEqual(fs.lattice_from_cxt(str(self.path)), fs.lattice([], n_attributes=2))
        self.path.write_bytes(b'B\n\n2\n0\n\na\nb\n\n\n')
        self.assertEqual(fs.lattice_from_cxt(self.path), fs.lattice([[], []]))

    def test_cxt_invalid_structure_and_dimensions(self):
        header = b'B\n\n1\n1\n\nobj\nattr\n'
        for bad in (b'', b'X\n', b'B\n\n1\n', b'B\n\n1\n1\nX\nobj\nattr\nX\n',
                    b'B\n\n-1\n1\n\n', b'B\n\n1000001\n0\n\n', b'B\n\n0\n129\n\n',
                    b'B\n\n0\n1\n\n', b'B\n\n+0\n0\n\n', b'B\n\n1\n0\n\no\n',
                    header, header + b'\n', header + b'1\n', header + b'..\n',
                    header + b'X\n\nextra\n'):
            self.path.write_bytes(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fs.lattice_from_cxt(self.path)

    def test_file_errors(self):
        with self.assertRaises(FileNotFoundError):
            fs.lattice_from_cxt(self.path)
        with self.assertRaises(TypeError):
            fs.lattice_from_cxt(0)
