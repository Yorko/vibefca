"""VibeFCA: exact concept lattices with zero-based object and attribute IDs."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from operator import index
from os import PathLike, fspath

from . import _native

__all__ = ["Lattice", "lattice", "lattice_from_cxt", "enumerate_masks"]

_MAX_OBJECTS = 1_000_000
_MAX_ATTRIBUTES = 128
_Rows = Iterable[Iterable[int] | str]
_Masks = tuple[int, ...]


def _index(value: int) -> int:
    if isinstance(value, bool):
        raise TypeError("expected an integer, not a boolean")
    return index(value)


@dataclass(frozen=True, slots=True)
class Lattice:
    """Native node order. Edges go from a smaller to a larger intent by inclusion."""

    n_attributes: int
    intent_masks: _Masks
    edges: tuple[tuple[int, int], ...]
    _rows: _Masks = field(repr=False)

    def __len__(self) -> int:
        return len(self.intent_masks)

    @property
    def n_objects(self) -> int:
        return len(self._rows)

    def _mask(self, node: int) -> int:
        node = _index(node)
        if not 0 <= node < len(self):
            raise IndexError("node ID out of range")
        return self.intent_masks[node]

    def intent(self, node: int) -> tuple[int, ...]:
        """Return the node's attribute positions, in ascending order."""
        mask = self._mask(node)
        return tuple(j for j in range(mask.bit_length()) if mask & (1 << j))

    @property
    def intents(self) -> tuple[tuple[int, ...], ...]:
        """Expand all masks to attribute positions on demand, in node order."""
        return tuple(self.intent(i) for i in range(len(self)))

    def extent(self, node: int) -> tuple[int, ...]:
        """Scan original rows, retaining every matching position, including duplicates."""
        mask = self._mask(node)
        return tuple(i for i, row in enumerate(self._rows) if row & mask == mask)


def _pack(rows: _Rows, n_attributes: int | None) -> tuple[int, _Masks]:
    if isinstance(rows, str):
        raise TypeError("expected an iterable of rows, not a single string")
    if n_attributes is not None:
        n_attributes = _index(n_attributes)
        if not 0 <= n_attributes <= _MAX_ATTRIBUTES:
            raise ValueError("n_attributes must be in 0..128")

    masks = []
    for i, row in enumerate(rows):
        if i >= _MAX_OBJECTS:
            raise ValueError("at most 1,000,000 objects are supported")
        limit = _MAX_ATTRIBUTES if n_attributes is None else n_attributes
        if isinstance(row, str):
            width = len(row)
            if width > limit or row.strip("01"):
                raise ValueError(f"invalid binary string or width at row {i}")
            mask = int(row[::-1] or "0", 2)
        else:
            width = mask = 0
            for value in row:
                if width >= limit:
                    raise ValueError(f"row {i} exceeds {limit} attributes")
                bit = index(value)
                if bit not in (0, 1):
                    raise ValueError(f"expected 0 or 1 at row {i}, column {width}")
                mask |= bit << width
                width += 1
        if n_attributes is None:
            n_attributes = width
        elif width != n_attributes:
            raise ValueError(f"expected {n_attributes} attributes at row {i}, got {width}")
        masks.append(mask)
    return n_attributes or 0, tuple(masks)


def _lattice(width: int, masks: _Masks) -> Lattice:
    intents, edges = _native.solve(width, masks, True)
    return Lattice(width, intents, edges, masks)


def lattice(rows: _Rows, *, n_attributes: int | None = None) -> Lattice:
    """Build from equal-width 0/1 integer or boolean rows, or binary strings.

    Width defaults to the first row's length, or zero for no objects. Supply
    n_attributes to specify an empty context's width or check a nonempty one.
    """
    return _lattice(*_pack(rows, n_attributes))


def enumerate_masks(rows: _Rows, *, n_attributes: int | None = None) -> _Masks:
    """Return only intent masks (bit j = attribute j), without computing covers."""
    return _native.solve(*_pack(rows, n_attributes), False)


def lattice_from_cxt(path: str | bytes | PathLike) -> Lattice:
    """Read a Burmeister B context (X/x/.) by position, ignoring label contents."""
    with open(fspath(path), "rb") as stream:
        def line() -> bytes:
            raw = stream.readline()
            if not raw:
                raise ValueError("truncated CXT")
            return raw.removesuffix(b"\n").removesuffix(b"\r")

        def count(limit: int) -> int:
            value = line()
            if not value.isdigit() or int(value) > limit:
                raise ValueError("invalid or unsupported CXT dimension")
            return int(value)

        if line() != b"B":
            raise ValueError("not a Burmeister CXT")
        line()  # context name
        n, m = count(_MAX_OBJECTS), count(_MAX_ATTRIBUTES)
        if line():
            raise ValueError("expected a blank line after CXT dimensions")
        for _ in range(n + m):
            line()  # object and attribute labels may use arbitrary encodings

        bits = bytes.maketrans(b"Xx.", b"110")
        masks = []
        for i in range(n):
            row = line()
            if len(row) != m or row.strip(b"Xx."):
                raise ValueError(f"invalid CXT row {i}")
            masks.append(int(row[::-1].translate(bits) or b"0", 2))
        if any(record.rstrip(b"\r\n") for record in stream):
            raise ValueError("extra CXT records")
    return _lattice(m, tuple(masks))
