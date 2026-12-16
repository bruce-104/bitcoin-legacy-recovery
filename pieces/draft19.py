"""Experimental multi-piece allocation. Extends the single-escrow fee example."""
from dataclasses import dataclass
from typing import NamedTuple
from fixture import U, D, LIMIT, W, SPONSOR, inventory, need


@dataclass(frozen=True, eq=False)
class Approval:
    origin: str = U
    destination: str = D
    original: int = LIMIT
    aggregate: int = 75
    window: int = W
    rule: str = "claim every eligible piece, all excess to transaction fees"


# Identity represents one prior approval. It cannot be substituted for A or B.
APPROVED = Approval()


def split(collected):
    need(type(collected) is int and 0 <= collected <= APPROVED.original, "collection")
    paid = min(collected, APPROVED.aggregate)
    return paid, collected - paid


def display():
    a = APPROVED
    return "\n".join((
        "Proposed multi-piece approval   |   Synthetic units",
        f"Original value of {a.origin}                     {a.original}",
        f"Authorised aggregate payment to {a.destination} up to  {a.aggregate}",
        f"Everything collected above {a.aggregate} goes to transaction fees. No change is returned.",
        f"Maximum transaction fee from {a.origin} if all {a.original} are collected    {split(a.original)[1]}",
        f"Transaction fee from {a.origin} if 90 are collected                {split(90)[1]}",
        "I authorise collection of every eligible piece, even if its entire value goes to fees.",
        "Any external sponsor pays separately."))


class Event(NamedTuple):
    height: int
    ref: str
    approval: object       # None is a scheduled settlement to R
    external: int = 0
    sponsor: object = None


class Row(NamedTuple):
    height: int
    ref: str
    face: int
    destination: int
    fee_from_U: int
    settled: int
    external: int


class Totals(NamedTuple):
    collected: int
    paid_D: int
    fee_from_U: int
    paid_R: int
    unresolved: int
    external: int
    cap_left: int


@dataclass(frozen=True)
class History:
    second: int
    events: tuple = ()

    def replay(self):
        # Discard derived balances on every read. Only canonical events supply debits.
        need(self.second in (2, 4), "fixture release height")
        live = {p.ref: p for p in inventory(self.second)}
        rows = []
        last = self.second
        collected = paid = fees = settled = outside = 0
        for e in self.events:
            need(type(e.height) is int and e.height >= last, "event order")
            last = e.height
            p = live.pop(e.ref, None)
            need(p is not None and p.origin == APPROVED.origin, "absent or already spent")
            need(e.height > (1 if e.ref == "E1" else self.second), "too early")
            expired = p.last is not None and e.height > p.last
            need(type(e.external) is int and 0 <= e.external <= 2 - outside, "sponsor budget")
            need(not e.external or e.sponsor is SPONSOR, "sponsor permission")
            if e.approval is None:
                need(expired and not e.external, "settlement")
                settled += p.units
                rows.append(Row(last, p.ref, p.units, 0, 0, p.units, 0))
            else:
                need(e.approval is APPROVED and not expired, "consent or window")
                # A zero destination increment still consumes this live piece.
                collected += p.units
                d, f = split(collected)
                rows.append(Row(last, p.ref, p.units, d-paid, f-fees, 0, e.external))
                paid, fees = d, f
                outside += e.external
            row = rows[-1]
            need(row.face == row.destination + row.fee_from_U + row.settled, "entry")
            need(min(row.destination, row.fee_from_U) >= 0, "negative increment")
        unresolved = sum(p.units for p in live.values())
        need(paid + fees + settled + unresolved == LIMIT, "principal")
        need(sum(r.external for r in rows) == outside, "sponsor")
        return tuple(rows), Totals(collected, paid, fees, settled, unresolved, outside,
                                    APPROVED.aggregate - paid), live

    def add(self, event):
        updated = History(self.second, self.events + (event,))
        updated.replay()
        return updated

    def undo_to(self, height):
        # Only the claims suffix can change in this worked example.
        need(type(height) is int and height >= self.second, "outside replay range")
        kept = History(self.second, tuple(e for e in self.events if e.height <= height))
        kept.replay()
        return kept

    def finish(self, height, approval):
        # Never stop on reaching the cap. No new consent is requested.
        need(approval is APPROVED, "approval")
        state = self
        _, _, live = self.replay()
        for p in live.values():
            if height > (1 if p.ref == "E1" else self.second) and (
                    p.last is None or height <= p.last):
                state = state.add(Event(height, p.ref, approval))
        return state
