"""Check the C histories against two pinned files from the original worked example."""
from pathlib import Path
from hashlib import sha256
import sys
HERE=Path(__file__).resolve().parent
src=HERE.parent/"pieces"
if not __debug__:
    raise SystemExit("Use assertions")
for n,v in zip(("draft19.py","fixture.py"),["00c1101b3ad1d6f0c8b957d46bd67dc2d9d7e94959b8d79f68ee562b2265c326","b3612bf55dc9d90de4137c0ea3dcd9f30d8470931efd062ad5512d3464b5cdae"]):
    assert sha256((src/n).read_bytes()).hexdigest()==v
sys.path[:0]=[str(src),str(HERE)]
from draft19 import APPROVED,Event,History,SPONSOR
import check
original=check.Ledger.at
verified=set()


def compare(self,*args):
    v=original(self,*args)
    if self.mode=="C":
        events=tuple(Event(h,q.piece.key,APPROVED,1,SPONSOR) if q.kind=="claim"
                     else Event(h,q.piece.key,None) for h,q in self.journal)
        _,t,live=History(4,events).replay()
        assert (t.paid_D,t.fee_from_U,t.paid_R,t.unresolved,t.external)==tuple(self.state.totals())
        assert sorted(live)==sorted(self.state.live)
        verified.add(events)
    return v


check.Ledger.at=compare
for fn in (check.orders,check.branches,check.checks):
    list(fn())
assert len(verified)==9
print("PASS 9 distinct running histories match the original accounting model")
