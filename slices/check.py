"""Offline, synthetic allocation comparison. All authority and lineage are fixtures."""
import csv,io,sys
from pathlib import Path
from typing import NamedTuple
from dataclasses import dataclass

HERE=Path(__file__).resolve().parent
if not __debug__ or sys.argv[1:]:
    raise SystemExit("Use python3 -I -B slices/check.py")

# An interval is [low, high). Release the high end of the current successor.
class Piece(NamedTuple):
    key:str
    lo:int
    hi:int
    born:int
    last:int|None
    @property
    def value(self):
        return self.hi-self.lo


def split(parent,key,h):
    assert parent.last is None and h>parent.born and parent.value>10
    cut=parent.hi-10
    return Piece("E"+key,cut,parent.hi,h,h+4),Piece("S"+key,parent.lo,cut,h,None)


first,tail=split(Piece("U",0,100,0,None),"1",1)
escrow,successor=split(tail,"2",4)
assert (first.lo,escrow.lo,successor.lo)==(90,80,0)
PIECES={p.key:p for p in (first,escrow,successor)}
CONSENT=("U","D",75,"excess to fees")
R="R"


class Request(NamedTuple):
    kind:str
    piece:Piece
    recipient:str
    amount:int
    fee:int
    approval:tuple


@dataclass(frozen=True)
class State:
    live:tuple=("E1","E2","S2")
    paid:int=0
    fees:int=0
    settled:int=0
    sponsor:int=0

    def totals(self):
        live=sum(PIECES[k].value for k in self.live)
        assert self.paid+self.fees+self.settled+live==100
        assert 0<=self.paid<=75 and 0<=self.fees<=25 and 0<=self.sponsor<=2
        return [self.paid,self.fees,self.settled,live,self.sponsor]


def prepare(mode,state,k):
    p=PIECES[k]
    assert k in state.live and mode in ("C","L")
    base=state.paid if mode=="C" else p.lo
    amount=max(0,min(p.value,CONSENT[2]-base))
    return Request("claim",p,"D",amount,p.value-amount,CONSENT)


def settle(k):
    p=PIECES[k]
    return Request("settle",p,R,p.value,0,())


def validate(mode,state,h,q):
    p=q.piece
    if PIECES.get(p.key)!=p:
        return "wrong lineage"
    if p.key not in state.live:
        return "consumed"
    if h<=p.born:
        return "not mature"
    expired=p.last is not None and h>p.last
    if q.kind=="settle":
        return "ok" if expired and q==settle(p.key) else "invalid settlement"
    if q.kind!="claim" or q.approval!=CONSENT or q.recipient!="D":
        return "wrong approval"
    if expired:
        return "expired"
    return "ok" if q==prepare(mode,state,p.key) else "stale allocation"


def step(mode,state,h,q):
    reason=validate(mode,state,h,q)
    if reason!="ok":
        return state,reason
    claim=q.kind=="claim"
    out=State(tuple(k for k in state.live if k!=q.piece.key),
              state.paid+(q.amount if claim else 0),state.fees+q.fee,
              state.settled+(0 if claim else q.amount),state.sponsor+int(claim))
    out.totals()
    return out,"ok"


def fresh(mode,journal):
    # Independent arithmetic from accepted history using individual numbered units.
    remaining={"E1":set(range(90,100)),"E2":set(range(80,90)),"S2":set(range(80))}
    paid=fees=r=outside=0
    height=0
    for h,q in journal:
        assert height<=h
        height=h
        k=q.piece.key
        units=remaining.pop(k)
        assert q.piece==PIECES[k] and h>(1 if k=="E1" else 4)
        last={"E1":5,"E2":8,"S2":float("inf")}[k]
        if q.kind=="settle":
            assert h>last and q.recipient=="R" and (q.amount,q.fee)==(len(units),0)
            r+=len(units)
        else:
            assert h<=last and q.recipient=="D" and q.approval==CONSENT
            portion=(set(range(paid,paid+len(units))) if mode=="C" else units)
            credit=len(portion & set(range(75)))
            assert (credit,len(units)-credit)==(q.amount,q.fee)
            paid+=credit
            fees+=len(units)-credit
            outside+=1
    return State(tuple(remaining),paid,fees,r,outside)


class Ledger:
    def __init__(self,mode):
        self.mode=mode
        self.state=State()
        self.journal=[]
        self.undo=[]
        assert self.at(6,settle("E1"))=="ok"
    def at(self,h,q):
        assert not self.journal or self.journal[-1][0]<=h
        out,reason=step(self.mode,self.state,h,q)
        if reason=="ok":
            self.undo.append(self.state)
            self.journal.append((h,q))
            self.state=out
        else:
            assert out is self.state
        assert self.state==fresh(self.mode,self.journal)
        return reason
    def rollback(self,h):
        while self.journal and self.journal[-1][0]>h:
            self.journal.pop()
            self.state=self.undo.pop()
            assert self.state==fresh(self.mode,self.journal)


def pair(mode,first_key):
    b=Ledger(mode)
    other="S2" if first_key=="E2" else "E2"
    # Both proposals are quoted from the same end-of-height-6 state.
    a=prepare(mode,b.state,first_key)
    pending=prepare(mode,b.state,other)
    assert b.at(7,a)=="ok"
    assert b.at(7,a)=="consumed"
    return b,a,pending


def orders():
    yield "rule first second_try delay_if_stale first_D first_fee pending_D pending_fee verdict rebuilt_D rebuilt_fee retry_height outcome D fees R live sponsor".split()
    for mode in "CL":
        for k in ("E2","S2"):
            for attempt in (7,8):
                for delay in (0,1):
                    b,a,p=pair(mode,k)
                    verdict=b.at(attempt,p)
                    assert verdict==("ok" if mode=="L" else "stale allocation")
                    info=["-"]*3
                    outcome="prepared accepted"
                    if verdict!="ok":
                        q=prepare(mode,b.state,p.piece.key)
                        h=attempt+delay
                        info=[q.amount,q.fee,h]
                        reason=b.at(h,q)
                        if reason=="expired":
                            assert h==9 and k=="S2"
                            # No automatic conversion into a settlement.
                            assert b.state.totals()==[75,5,10,10,1]
                            assert b.at(9,settle("E2"))=="ok"
                            outcome="expired then separate settlement"
                        else:
                            assert reason=="ok"
                            outcome="rebuilt accepted"
                    missed=(mode=="C" and k=="S2" and attempt==8 and delay==1)
                    assert b.state.totals()==([75,5,20,0,1] if missed else [75,15,10,0,2])
                    yield [mode,k,attempt,delay,a.amount,a.fee,p.amount,p.fee,verdict,
                           *info,outcome,*b.state.totals()]


def branches():
    yield "rule original selected event verdict D fees R live sponsor".split()
    for mode in "CL":
        for old,new in (("claim","settle"),("settle","claim")):
            b,a,p=pair(mode,"S2")
            # Both branches keep S2 at height 7. Only E2 is reorganised.
            ready=prepare(mode,b.state,"E2")
            assert (ready.amount,ready.fee)==(0,10)
            assert (p==ready)==(mode=="L")
            def send(tag,h,q,expected):
                observed=b.at(h,q)
                assert observed==expected
                return [mode,old,new,tag,observed,*b.state.totals()]
            def suffix(prefix,choice):
                yield send(prefix+" early settlement 8",8,settle("E2"),"invalid settlement")
                if choice=="claim":
                    yield send(prefix+" challenge 8",8,ready,"ok")
                    yield send(prefix+" settlement 9",9,settle("E2"),"consumed")
                else:
                    yield send(prefix+" challenge 9",9,ready,"expired")
                    yield send(prefix+" settlement 9",9,settle("E2"),"ok")
            yield from suffix("old",old)
            b.rollback(7)
            assert b.state.totals()==[75,5,10,10,1]
            yield [mode,old,new,"restore 7","ok",*b.state.totals()]
            yield from suffix("selected",new)
            assert b.state.totals()==([75,15,10,0,2] if new=="claim" else [75,5,20,0,1])
            # Rewind the first claim too and switch order. A rebuilt fee-only
            # challenge from C is stale again, despite the surviving piece.
            b.rollback(6)
            expected="ok" if mode=="L" else "stale allocation"
            yield send("rewind S2 and retry E2",7,ready,expected)
            if mode=="C":
                assert b.at(7,p)=="ok"
            assert b.at(8,prepare(mode,b.state,"S2"))=="ok"
            assert b.state.totals()==[75,15,10,0,2]
            yield [mode,old,new,"opposite order","ok",*b.state.totals()]


def checks():
    yield ["mode","control","result"]
    for mode in "CL":
        b=Ledger(mode)
        p=prepare(mode,b.state,"E2")
        for name,q,reason in (
            ("destination",p._replace(recipient="other"),"wrong approval"),
            ("authority",p._replace(approval=()),"wrong approval"),
            ("shifted interval",p._replace(piece=Piece("E2",70,80,4,8)),"wrong lineage"),
            ("different expiry",p._replace(piece=Piece("E2",80,90,4,9)),"wrong lineage"),
            ("prior settlement",settle("E1"),"consumed"),
            ("settle successor",settle("S2"),"invalid settlement"),
            ("wrong fee",p._replace(fee=p.fee+1),"stale allocation")):
            assert b.at(7,q)==reason
            yield [mode,name,reason]
        # A fee-only allocation is still a real consumption. D changing by zero
        # cannot be used to infer it occurred.
        assert b.at(7,p)=="ok" and b.at(8,p)=="consumed"
        yield [mode,"duplicate","consumed"]


def run():
    files={}
    for label,fn in (("Orders",orders),("Reorg",branches),("Controls",checks)):
        rows=list(fn())
        stream=io.StringIO()
        csv.writer(stream,lineterminator="\n").writerows(rows)
        files[label+".csv"]=stream.getvalue().encode()
        print("PASS",label,len(rows)-1,"rows")
    print("PASS All journal states agree with replay from numbered units")
    print("PASS Owner / original fees / external settlement / live")
    print("Both recovered 75 / 15 / 10 / 0")
    print("Escrow settles instead 75 / 5 / 20 / 0")
    return files


if __name__=="__main__":
    for name,data in run().items():
        assert data==(HERE/name).read_bytes(),name
    print("PASS Saved CSVs reproduced")
