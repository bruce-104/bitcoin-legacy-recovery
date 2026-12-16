"""Scalar policy model only. No transaction format, hashes for signing, keys or network."""
from dataclasses import dataclass
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/"activation"))
from boundary import A,Branch,FIRST,Refused,plan,complete,END

THRESHOLD=500_000_000
FINAL=0xffffffff
NONFINAL=FINAL-1
SPLIT=FIRST.outputs
DIRECT=(("D",100),)  # separate exact-payout A from the earlier first-release experiment


@dataclass(frozen=True)
class Scope:
    # Symbolic projection for one legacy ALL approval. All other fields held fixed.
    original:str
    outputs:tuple
    lock:int
    owner_sequence:int


def signed_scope(first,outputs=SPLIT):
    if type(first)!=int or not 1<=first<=THRESHOLD:
        raise ValueError("outside height domain")
    return Scope(A,outputs,first-1,NONFINAL)


def finality(lock,sequences,height):
    """Core's absolute locktime condition, height mode only. Other checks assumed."""
    if type(lock)!=int or not 0<=lock<THRESHOLD:
        raise ValueError("not height mode")
    if not sequences or any(type(n)!=int or not 0<=n<=FINAL for n in sequences):
        raise ValueError("invalid sequence data")
    if type(height)!=int or height<=0:
        raise ValueError("positive candidate height required")
    return lock==0 or lock<height or all(n==FINAL for n in sequences)


def release(approved,offered,height):
    # Equality stands in for field coverage. No ECDSA or signature evaluation.
    if approved!=offered:
        return "scope mismatch"
    if (offered.original,offered.outputs)!=(A,SPLIT):
        return "different action"
    if not finality(offered.lock,(offered.owner_sequence,),height):
        return "too early"
    return "eligible"


class Timed(Branch):
    def __init__(self,rule,authorised):
        super().__init__(rule,floor=0)  # turn off the earlier assumed positive floor
        self.authorised=authorised

    def connect(self,parent,body):
        if self.height and self.born is None and body and body[0]==FIRST:
            if release(self.authorised,self.authorised,self.height+1)!="eligible":
                raise Refused("too early")
        super().connect(parent,body)


def replay(rule,approved,blocks):
    b=Timed(rule,approved)
    for body in blocks:
        b.connect(b.tip,body)
    return b
