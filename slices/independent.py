"""Independent checks on saved outputs. No imports from the experimental model."""
from pathlib import Path
import csv
from itertools import product
if not __debug__:
    raise SystemExit("Use assertions")
HERE=Path(__file__).resolve().parent


def read(n):
    with (HERE/(n+".csv")).open() as f:
        return list(csv.DictReader(f))


orders=read("Orders")
assert len(orders)==16
assert {(r["rule"],r["first"],r["second_try"],r["delay_if_stale"]) for r in orders}==set(
    product("CL",("E2","S2"),"78","01"))
for r in orders:
    c=r["rule"]=="C"
    small=r["first"]=="E2"
    first=(10,0) if small and c else (0,10) if small else (75,5)
    pending=(75,5) if small else (10,0) if c else (0,10)
    assert tuple(int(r[k]) for k in ("first_D","first_fee","pending_D","pending_fee"))==first+pending
    assert r["verdict"]==("stale allocation" if c else "ok")
    if c:
        assert (int(r["rebuilt_D"]),int(r["rebuilt_fee"]))==((65,15) if small else (0,10))
        assert int(r["retry_height"])==int(r["second_try"])+int(r["delay_if_stale"])
    else:
        assert r["retry_height"]=="-"
    late=c and not small and r["retry_height"]=="9"
    assert tuple(int(r[k]) for k in ("D","fees","R","live","sponsor"))==(
        (75,5,20,0,1) if late else (75,15,10,0,2))
print("PASS Independent allocation check for both orders and timing assumptions")

rows=read("Reorg")
for r in rows:
    assert sum(int(r[k]) for k in ("D","fees","R","live"))==100
for mode,survives in product("CL",("settle","claim")):
    group=[r for r in rows if (r["rule"],r["selected"])==(mode,survives)]
    assert len(group)==9
    assert group[3]["event"]=="restore 7"
    assert [r["verdict"] for r in group[4:7]]==(
        ["invalid settlement","expired","ok"] if survives=="settle"
        else ["invalid settlement","ok","consumed"])
    assert tuple(int(group[6][k]) for k in ("D","fees","R","sponsor"))==(
        (75,5,20,1) if survives=="settle" else (75,15,10,2))
print("PASS Independent surviving-window and conservation checks")
