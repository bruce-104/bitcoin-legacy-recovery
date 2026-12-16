"""From the worked example directory run python3 -I -B pieces/replay.py."""
from pathlib import Path
import sys

if not __debug__:
    raise SystemExit("Assertions required")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from draft19 import APPROVED, Event, History, display
from fixture import A, B, Reject, SPONSOR, fixed_output, inventory


def check_fixed_output():
    # These are separate single-escrow hypotheticals. A partial descendant
    # does not become a valid challenge of the original outpoint here.
    assert fixed_output(100, "D", 75) == (75, 25)
    assert fixed_output(90, "D", 75) == (75, 15)
    assert fixed_output(80, "D", 75) == (75, 5)
    for args in [(10, "D", 75), (10, "D", 10), (80, "D", 65),
                 (10, "D", 0), (100, "other", 75)]:
        try:
            fixed_output(*args)
        except Reject:
            continue
        raise AssertionError(args)
    print("PASS  ES8 draft §§9 and 19 arithmetic control. Fixed output required.")


def rejects(book, event):
    before = book.replay()
    try:
        book.add(event)
    except Reject:
        assert book.replay() == before
        return
    raise AssertionError("unexpected acceptance")


def show(title, book, expected):
    rows, totals, live = book.replay()
    assert totals == expected, (title, totals)
    claims = [r for r in rows if not r.settled]
    assert len({r.ref for r in rows}) == len(rows)
    assert sum(r.destination for r in claims) == totals.paid_D
    assert sum(r.fee_from_U for r in claims) == totals.fee_from_U
    assert sum(r.face for r in rows) + totals.unresolved == 100
    print(f"{title:<24}", " ".join(f"{v:>4}" for v in totals))
    return claims


def main():
    check_fixed_output()
    print(display())
    assert [p.units for p in inventory(2)] == [10, 10, 80]
    assert [p.units for p in inventory(0)] == [10, 90]
    print("\nPASS  R2 inventory 10+10+80, undo 10+90.")
    print("Each line is a separate history or snapshot. Ufee excludes external sponsorship.")
    print("                         gross    D Ufee    R live  ext left")
    # Second release at height 4. E2 remains open through 8.
    a = APPROVED
    base = History(4).add(Event(6, "E1", None))
    assert a.destination == "D" and a.original == 100 and a.aggregate == 75
    for proof in (A, B):
        rejects(base, Event(7, "E2", proof))
    rejects(base, Event(7, "E1", a))
    rejects(base, Event(9, "E2", a))
    rejects(base, Event(7, "S2", a, 1))
    for first, second, expected in (
            ("E2","S2",[(10,0),(65,15)]),
            ("S2","E2",[(75,5),(0,10)])):
        one = base.add(Event(7, first, a))
        done = one.finish(8, a)
        claims = show(first+" then "+second, done, (90,75,15,10,0,0,0))
        assert [r.ref for r in claims] == [first,second]
        assert [(r.destination,r.fee_from_U) for r in claims] == expected
        assert done.finish(8, a) == done
        rejects(done, Event(8, second, a))
        print("   " + "   ".join(f"{r.ref}({r.face}) pays D {r.destination}, fee {r.fee_from_U}"
                                   for r in claims))
    full = History(2).finish(3,a)
    show("All three eligible",full,(100,75,25,0,0,0,0))

    # Reorg between claims. Remove the 80 claim (including its sponsor debit)
    # and put the 10 claim first in the replacement block.
    lost = base.add(Event(7,"S2",a,1,SPONSOR))
    show("Before reorg",lost,(80,75,5,10,10,1,0))
    fork = lost.undo_to(6)
    assert fork == base
    show("Remove first claim",fork,(0,0,0,10,90,0,75))
    retained = fork.add(Event(7,"E2",a,1,SPONSOR))
    show("Replacement first",retained,(10,10,0,10,80,1,65))
    rebuilt = retained.add(Event(8,"S2",a,1,SPONSOR))
    claims = show("Rebuilt",rebuilt,(90,75,15,10,0,2,0))
    assert [(r.destination,r.fee_from_U) for r in claims] == [(10,0),(65,15)]
    # Undo just the second claim, retaining the first debit and recalculating headroom.
    prefix = rebuilt.undo_to(7)
    assert prefix == retained
    show("Keep first only",prefix,(10,10,0,10,80,1,65))
    rejects(prefix,Event(8,"E2",a,1,SPONSOR))
    rejects(prefix,Event(8,"S2",a,2,SPONSOR))
    replayed = prefix.add(Event(8,"S2",a,1,SPONSOR))
    assert replayed == rebuilt
    rejects(replayed,Event(8,"S2",a))
    show("Restore second",replayed,(90,75,15,10,0,2,0))
    print("PASS  Both orders, fee-only last claim, cap, duplicate rejection and reorg accounting.")
    print("LIMIT  Mocked prior consent. Experimental allocation only. No Bitcoin validation.")


if __name__ == "__main__":
    main()
