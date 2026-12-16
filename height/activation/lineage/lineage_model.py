"""Synthetic lineage and reversible accounting. No Bitcoin parsing or cryptography of consent."""
import json
from hashlib import sha256
from typing import NamedTuple

A,B="toy:0","toy:1"
# Model a previously verified agreement per original. These labels carry no real authority.
GRANTS={k:(k,"mock-75","D",100,75,4,"fee-excess",2) for k in (A,B)}
GENESIS={A:100,B:100,"x":100,"y":10}


class Refused(ValueError): pass
class Hold(Exception): pass


def require(ok,why):
    if not ok:
        raise Refused(why)


class Coin(NamedTuple):
    value:int
    policy:tuple=()
    role:str="ordinary"
    born:int=0
    last:int|None=None


class Book(NamedTuple):
    paid:int=0
    settled:int=0
    fees:int=0
    sponsor:int=0


class Op(NamedTuple):
    kind:str
    src:str
    outputs:tuple=()   # opaque label and units, in protocol order
    approval:tuple=()
    payment:tuple=()   # recipient, amount, fee from original, separate sponsor units


def digest(data):
    return sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def step(h,op,live,books,seen):
    if op.src not in live:
        raise Hold("input unavailable")
    c=live.pop(op.src)
    def emit(i,coin):
        ref,units=op.outputs[i]
        require(type(ref)==str and ref and ref not in seen,"duplicate output")
        require(type(units)==int and units==coin.value,"face value")
        live[ref]=coin
        seen.add(ref)
    if op.kind=="ordinary":
        require(not c.policy and not op.approval and not op.payment,"ordinary scope")
        require(all(type(n)==int and n>0 for _,n in op.outputs)
                and sum(n for _,n in op.outputs)==c.value,"ordinary total")
        for i,(_,n) in enumerate(op.outputs):
            emit(i,Coin(n))
        return
    if op.kind=="release":
        require(len(op.outputs)==2 and not op.payment,"two children")
        if not c.policy:
            key=op.src
            require(key in GRANTS and key not in books and c.value==100 and h==1,
                    "unrecognised first release")
            policy=GRANTS[key]
            require(op.approval==policy,"no matching admission")
            books[key]=Book()
            number="1"
        else:
            require(c.role=="S1" and c.value==90 and h in (2,4)
                    and not op.approval,"wrong successor")
            policy=c.policy
            number="2"
        emit(0,Coin(10,policy,"E"+number,h,h+policy[5]))
        emit(1,Coin(c.value-10,policy,"S"+number,h))
        return
    require(c.policy and h>c.born and not op.outputs,"not a mature protected input")
    policy=c.policy
    key=policy[0]
    prev=books[key]
    expired=c.last is not None and h>c.last
    require(len(op.payment)==4 and all(type(n)==int and n>=0 for n in op.payment[1:]),
            "payment form")
    if op.kind=="settle":
        require(expired and not op.approval and op.payment==("R",c.value,0,0),"settlement")
        books[key]=prev._replace(settled=prev.settled+c.value)
    else:
        require(op.kind=="claim" and not expired and op.approval==policy,"claim authority or time")
        pay=min(c.value,policy[4]-prev.paid)
        extra=op.payment[3]
        # External approval is mocked for 0 or 1 unit per claim.
        require(extra in (0,1) and prev.sponsor+extra<=policy[7] and
                op.payment[:3]==(policy[2],pay,c.value-pay),"allocation")
        books[key]=Book(prev.paid+pay,prev.settled,prev.fees+c.value-pay,prev.sponsor+extra)


def check(live,books):
    for c in live.values():
        if c.policy:
            k=c.policy[0]
            require(k in books and GRANTS[k]==c.policy,"scope")
    for k,b in books.items():
        pieces=[c for c in live.values() if c.policy and c.policy[0]==k]
        require(len({c.role for c in pieces})==len(pieces),"duplicate role")
        require(b.paid+b.settled+b.fees+sum(c.value for c in pieces)==100
                and b.paid<=75 and b.sponsor<=2,"principal")


def old_values(before,after):
    return {k:before.get(k) for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}


def restore(current,delta):
    result=current.copy()
    for k,v in delta.items():
        if v is None:
            del result[k]
        else:
            result[k]=v
    return result


class Chain:
    """Connect into working copies. Retain only per-block changes for reversal."""
    def __init__(self):
        self.live={k:Coin(n) for k,n in GENESIS.items()}
        self.books={}
        self.seen=set(GENESIS)
        self.tip="start"
        self.height=0
        self.undo=[]

    def state(self):
        return digest([self.height,self.tip,self.live,self.books,sorted(self.seen)])

    def connect(self,parent,body):
        if parent!=self.tip:
            raise Hold("wrong parent")
        live,books,seen=self.live.copy(),self.books.copy(),self.seen.copy()
        h=self.height+1
        for op in body:
            step(h,op,live,books,seen)
        check(live,books)
        tip=digest([parent,h,body])
        self.undo.append((tip,parent,self.state(),old_values(self.live,live),
                          old_values(self.books,books),seen-self.seen))
        self.live,self.books,self.seen,self.height,self.tip=live,books,seen,h,tip

    def disconnect(self,expected):
        if expected!=self.tip or not self.undo or self.undo[-1][0]!=expected:
            raise Hold("no matching undo")
        _,parent,prior,coins,accounts,added=self.undo[-1]
        live,books=restore(self.live,coins),restore(self.books,accounts)
        seen=self.seen-added
        if digest([self.height-1,parent,live,books,sorted(seen)])!=prior:
            raise Hold("parent state mismatch")
        self.live,self.books,self.seen,self.tip=live,books,seen,parent
        self.height-=1
        self.undo.pop()
