"""Synthetic inputs. The numbers are illustrative. No signing or chain data."""
from typing import NamedTuple

U, D, LIMIT, W = "U", "D", 100, 4
A, B, SPONSOR = object(), object(), object()


class Reject(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Reject(reason)


class Piece(NamedTuple):
    ref: str
    origin: str
    units: int
    last: int | None


def inventory(second):
    """Opening after R1, with or without R2. last is inclusive."""
    e1 = Piece("E1", U, 10, 1 + W)
    if not second:
        return e1, Piece("S1", U, 90, None)
    need(second in (2, 4), "second release height")
    return e1, Piece("E2", U, 10, second + W), Piece("S2", U, 80, None)


def fixed_output(escrow, destination, value):
    """Arithmetic control for one escrow. Assume all other evidence checks passed."""
    need(type(escrow) is int and escrow > 0, "escrow")
    need(type(value) is int and (destination, value) == (D, 75), "exact signed output")
    need(value <= escrow, "output exceeds escrow")
    return value, escrow - value
