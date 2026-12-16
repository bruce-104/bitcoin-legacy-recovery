"""Offline ES8 trigger experiment using supplied header flags and mocked evidence."""
from dataclasses import dataclass, replace
from pathlib import Path
import csv
import io
from itertools import permutations
import sys

LIMIT = (1 << 32) - 1
WINDOW = 4
END = 12
HERE = Path(__file__).resolve().parent


def trigger(first, delay, fixed=None):
    if fixed is not None:
        return fixed
    if first is None or first + delay > LIMIT:
        return None
    return first + delay


@dataclass(frozen=True)
class Block:
    canary: bool = False
    action: str = "empty"


@dataclass(frozen=True)
class View:
    height: int = 0
    first: int | None = None
    kind: str = "unspent"
    born: int | None = None
    direct: int = 0
    owner: int = 0
    fees: int = 0
    settled: int = 0

    def principal(self):
        held = 100 if self.kind in ("unspent", "escrow") else 0
        return held + self.direct + self.owner + self.fees + self.settled


class Invalid(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


def advance(prev, block, delay, fixed):
    h = prev.height + 1
    first = prev.first
    if first is None and block.canary:
        first = h
    threshold = trigger(first, delay, fixed)
    after = threshold is not None and h >= threshold
    state = replace(prev, height=h, first=first)
    action = block.action
    if action == "empty":
        return state
    if action in ("plain", "E5", "unnamed"):
        require(state.kind == "unspent", "original already used")
        # These are three distinct proposed forms for the same synthetic U.
        # E5 includes an otherwise valid bundle naming a full-value escrow.
        require(action != "unnamed", "unnamed escrow")
        if action == "plain":
            require(not after, "missing bundle")
            return replace(state, kind="ordinary", direct=100)
        require(after, "bundle before trigger")
        return replace(state, kind="escrow", born=h)
    require(state.kind == "escrow", "no live escrow")
    settlement_height = state.born + WINDOW
    if action == "challenge":
        # Assume a valid E1 rescue anchored at height 1, before all tested T.
        require(after and 1 < threshold, "no qualifying anchor")
        require(h < settlement_height, "challenge expired")
        return replace(state, kind="recovered", owner=75, fees=25)
    require(action == "settle", "unknown action")
    require(h >= settlement_height, "early settlement")
    return replace(state, kind="settled", settled=100)


class Chain:
    def __init__(self, delay, fixed=None):
        self.delay = delay
        self.fixed = fixed
        self.blocks = []
        self.views = [View()]

    @property
    def tip(self):
        return self.views[-1]

    def connect(self, block):
        new = advance(self.tip, block, self.delay, self.fixed)
        assert new.principal() == 100
        self.blocks.append(block)
        self.views.append(new)

    def disconnect(self):
        self.blocks.pop()
        self.views.pop()

    def reject(self, candidate, reason):
        before = (tuple(self.blocks), tuple(self.views))
        try:
            self.connect(candidate)
        except Invalid as err:
            assert str(err) == reason
        else:
            raise AssertionError("accepted an invalid candidate")
        assert before == (tuple(self.blocks), tuple(self.views))


def oracle(blocks, delay, fixed):
    """Recompute from the selected prefix, without the incremental state machine."""
    n = len(blocks)
    first = next((h for h, b in enumerate(blocks, 1) if b.canary), None)
    changes = [(h, b.action) for h, b in enumerate(blocks, 1) if b.action != "empty"]
    if not changes:
        return View(n, first)
    h, form = changes[0]
    cutoff = fixed if fixed is not None else (first + delay if first else LIMIT + 1)
    if h < cutoff:
        assert form == "plain" and len(changes) == 1
        return View(n, first, "ordinary", direct=100)
    assert form == "E5"
    if len(changes) == 1:
        return View(n, first, "escrow", h)
    assert len(changes) == 2
    at, outcome = changes[1]
    if at - h < WINDOW:
        assert outcome == "challenge" and cutoff > 1
        return View(n, first, "recovered", h, owner=75, fees=25)
    assert outcome == "settle"
    return View(n, first, "settled", h, settled=100)


def check_tip(chain):
    assert chain.tip == oracle(chain.blocks, chain.delay, chain.fixed)
    assert len(chain.views) == len(chain.blocks) + 1


# Later is deliberately also a second signal on the early branch.
SIGNALS = {"early": (2, 4), "late": (4,), "none": (), "other": (2, 7)}
SETTINGS = {"d0": (0, None), "d2": (2, None), "fixed": (2, 5)}


def histories(delay, fixed, spend):
    paths = {}
    for name, flags in SIGNALS.items():
        # The fixture builder uses a direct inequality. No validator result is an input.
        needed = spend >= fixed if fixed is not None else any(h <= spend-delay for h in flags)
        endings = ("live", "challenge", "settle") if needed else ("plain",)
        for end in endings:
            ops = {spend: "E5" if needed else "plain"}
            if end == "challenge":
                ops[spend+WINDOW-1] = end
            if end == "settle":
                ops[spend+WINDOW] = end
            paths[name+"/"+end] = tuple(Block(h in flags, ops.get(h, "empty"))
                                       for h in range(1, END+1))
    return paths


def replay(path, delay, fixed):
    c = Chain(delay, fixed)
    for b in path:
        c.connect(b)
        check_tip(c)
    return c


def compare():
    yield "setting spend old new fork old_T new_T before after changed checked".split()
    for setting, (delay, fixed) in SETTINGS.items():
        for spend in (4, 5, 6):
            paths = histories(delay, fixed, spend)
            for a, b in permutations(paths, 2):
                left, right = paths[a], paths[b]
                fork = next(i for i, pair in enumerate(zip(left, right)) if pair[0] != pair[1])
                chain = replay(left, delay, fixed)
                old_t = trigger(chain.tip.first, delay, fixed)
                before = chain.views[spend].kind
                for _ in range(END-fork):
                    chain.disconnect()
                    check_tip(chain)
                assert tuple(chain.blocks) == right[:fork]
                for block in right[fork:]:
                    chain.connect(block)
                    check_tip(chain)
                assert chain.views == replay(right, delay, fixed).views
                after = chain.views[spend].kind
                new_t = trigger(chain.tip.first, delay, fixed)
                yield [setting, spend, a, b, fork, old_t, new_t, before, after,
                       int(before != after), 2*(END-fork)]


def examples():
    yield "step tip first T status ordinary owner fee settlement".split()
    paths = histories(2, None, 5)
    c = Chain(2)
    def row(step):
        check_tip(c)
        v = c.tip
        return [step, v.height, v.first, trigger(v.first, 2), v.kind,
                v.direct, v.owner, v.fees, v.settled]
    for i, key in enumerate(("early/challenge", "late/plain", "none/plain",
                             "early/settle", "early/challenge")):
        path = paths[key]
        if i:
            fork = next(n for n, pair in enumerate(zip(c.blocks, path)) if pair[0] != pair[1])
            while c.tip.height > fork:
                c.disconnect()
                check_tip(c)
            yield row("undo")
        for block in path[c.tip.height:]:
            if c.tip.height == 4:
                if block.action == "E5":
                    c.reject(Block(False, "plain"), "missing bundle")
                else:
                    c.reject(Block(False, "E5"), "bundle before trigger")
                c.reject(Block(False, "unnamed"), "unnamed escrow")
            if c.tip.height == 7 and c.tip.kind == "escrow":
                c.reject(Block(False, "settle"), "early settlement")
            if c.tip.height == 8 and c.tip.kind == "escrow":
                c.reject(Block(False, "challenge"), "challenge expired")
            if c.tip.height == 7 and c.tip.kind == "ordinary":
                c.reject(Block(False, "challenge"), "no live escrow")
            if c.tip.height == 8 and c.tip.kind == "recovered":
                c.reject(Block(False, "settle"), "no live escrow")
            c.connect(block)
            check_tip(c)
            if c.tip.height in (5, 8, 9):
                yield row(key)
        assert c.views == replay(path, 2, None).views


def boundaries():
    assert trigger(None, 2) is None and trigger(None, 2, 5) == 5
    assert trigger(LIMIT-2, 2) == LIMIT and trigger(LIMIT-1, 2) is None
    for delay, h in ((0, 5), (1, 4), (3, 2)):
        c = replay([Block(i == h) for i in range(1, 5)], delay, None)
        c.reject(Block(h == 5, "plain"), "missing bundle")
        c.connect(Block(h == 5, "E5"))
        assert c.tip.born == 5 and c.tip.first == h
    c = replay([Block(), Block(True), Block(), Block(True)], 2, None)
    assert c.tip.first == 2
    c.disconnect()
    assert c.tip.first == 2
    c.connect(Block())
    c.connect(Block(False, "E5"))
    c.reject(Block(False, "E5"), "original already used")
    c.reject(Block(False, "plain"), "original already used")


def run():
    boundaries()
    print("PASS Trigger boundaries, repeated signals and atomic rejection")
    results = {}
    for name, fn in (("Trace", examples), ("Branches", compare)):
        rows = list(fn())
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\n").writerows(rows)
        results[name+".csv"] = buf.getvalue().encode()
        if name == "Branches":
            print("PASS Directed switches, intermediate checks, regime changes",
                  len(rows)-1, sum(r[-1] for r in rows[1:]), sum(r[-2] for r in rows[1:]))
            for key in SETTINGS:
                group = [r for r in rows[1:] if r[0] == key]
                print(key, "switches", len(group), "changes", sum(r[-2] for r in group))
    return results


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:]:
        raise SystemExit("Run python3 -I -B canary/check.py with assertions enabled")
    for name, data in run().items():
        assert (HERE/name).read_bytes() == data, name
    print("PASS Saved trace and branch table match")
