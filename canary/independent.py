"""Check the branch table by enumeration without importing the validator."""
from itertools import permutations
from pathlib import Path
import csv

HERE = Path(__file__).resolve().parent
if not __debug__:
    raise SystemExit("Assertions required")

# The first signal of 'other' agrees with 'early'. Their later signals differ.
first = {"early": 2, "other": 2, "late": 4, "none": None}
signals = {"early": {2, 4}, "other": {2, 7}, "late": {4}, "none": set()}


def threshold(setting, prefix):
    if setting == "fixed":
        return 5
    if first[prefix] is None:
        return None
    return first[prefix] + int(setting[-1])


def histories(setting, h):
    result = {}
    for prefix in first:
        t = threshold(setting, prefix)
        plain = t is None or h < t
        for suffix in (["plain"] if plain else ["live", "settle", "challenge"]):
            result[prefix+"/"+suffix] = (
                prefix, t, "ordinary" if plain else "escrow", suffix)
    return result


def expected():
    rows = {}
    for setting in ("d0", "d2", "fixed"):
        for h in (4, 5, 6):
            paths = histories(setting, h)
            for a, b in permutations(paths, 2):
                ia, ta, ca, ea = paths[a]
                ib, tb, cb, eb = paths[b]
                differences = signals[ia] ^ signals[ib]
                if ca != cb:
                    differences.add(h)
                elif ea != eb:
                    differences.add(h+3 if "challenge" in (ea, eb) else h+4)
                fork = min(differences)-1
                key = (setting, str(h), a, b)
                values = (fork, ta, tb, ca, cb, int(ca != cb), 2*(12-fork))
                rows[key] = [str(x) if x is not None else "" for x in values]
    return rows


want = expected()
with (HERE/"Branches.csv").open() as f:
    rows = list(csv.reader(f))[1:]
assert len(rows) == len(want) == 748
for r in rows:
    assert want.pop(tuple(r[:4])) == r[4:], r
assert not want
assert sum(int(r[-1]) for r in rows) == 13724
assert sum(int(r[-2]) for r in rows) == 120
assert sum(int(r[-2]) for r in rows if r[0] == "fixed") == 0
print("PASS Independent trigger heights, fork points and classifications")
