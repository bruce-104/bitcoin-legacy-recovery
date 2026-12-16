"""Additional allocation checks. Run with python3 -I -B pieces/test_allocation.py."""
from itertools import permutations
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from draft19 import APPROVED, Event, History, split
from fixture import SPONSOR, Reject


class Allocation(unittest.TestCase):
    def test_all_totals(self):
        # Count each unit below and above the cap independently.
        for collected in range(101):
            paid = sum(i <= 75 for i in range(1, collected + 1))
            self.assertEqual(split(collected), (paid, collected - paid))
        for invalid in (-1, 101, 1.0, True):
            with self.assertRaises(Reject):
                split(invalid)

    def test_every_full_order(self):
        for order in permutations(("E1", "E2", "S2")):
            state = History(2)
            for height, ref in enumerate(order, 3):
                state = state.add(Event(height, ref, APPROVED))
            rows, totals, live = state.replay()
            self.assertFalse(live)
            self.assertEqual(totals, (100, 75, 25, 0, 0, 0, 0))
            self.assertEqual(sum(r.fee_from_U for r in rows), 25)

    def test_both_branch_orders(self):
        base = History(4).add(Event(6, "E1", None))
        def claim(h, ref):
            return Event(h, ref, APPROVED, 1, SPONSOR)
        for first, second in permutations(("S2", "E2")):
            original = base.add(claim(7, first))
            fork = original.undo_to(6)
            self.assertEqual(fork.replay()[1], (0, 0, 0, 10, 90, 0, 75))
            replacement = fork.add(claim(7, second))
            final = replacement.add(claim(8, first))
            self.assertEqual(final.replay()[1], (90, 75, 15, 10, 0, 2, 0))
            self.assertEqual(final.undo_to(7), replacement)
            with self.assertRaises(Reject):
                replacement.add(claim(8, second))
            self.assertEqual(final.undo_to(7).add(claim(8, first)), final)


if __name__ == "__main__":
    unittest.main(verbosity=2)
