"""Synthetic selected-branch adapter for the inherited lineage model."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/"lineage"))
from lineage_model import A,B,Chain,Coin,Op,GRANTS,Refused,Hold,require,digest

FIRST=Op("release",A,(("p",10),("u",90)),GRANTS[A])
PLAIN=Op("ordinary",A,FIRST.outputs)
SECOND=Op("release","u",(("m",10),("j",80)))
# Height 1 is a synthetic summary of the selected prehistory. No deployment protocol.
RULES={"fixed":{"common":3},"variable":{"early":3,"late":5,"off":None}}
END=13


class Branch:
    def __init__(self,rule,floor=0):
        self.rule=rule
        self.floor=floor    # assumed independent earliest-height condition for FIRST
        self.chain=Chain()
        self.blocks=[]
        self.start=None
        self.born=None

    @property
    def height(self):
        return len(self.blocks)

    @property
    def tip(self):
        return self.blocks[-1][0] if self.blocks else "initial"

    def active(self,h):
        return self.start is not None and h>=self.start

    def state(self):
        return (self.tip,self.start,self.born,self.chain.state())

    def connect(self,parent,body):
        if parent!=self.tip:
            raise Hold("different prefix")
        h=self.height+1
        old=(self.start,self.born)
        newtip=digest([self.rule,self.floor,parent,h,body])
        if h==1:
            require(body in RULES[self.rule],"prehistory")
            self.start=RULES[self.rule][body]
        elif self.born is None:
            if body:
                require(len(body)==1 and body[0].src==A,"expected original")
                op=body[0]
                if op.kind=="release":
                    require(h>=self.floor,"independent floor")
                    if not self.active(h):
                        # Original data stays in the block. The older evaluator enforces
                        # only the ordinary split here. Its base validity is assumed.
                        op=Op("ordinary",op.src,op.outputs)
                self.chain.connect(self.chain.tip,(op,))
                self.born=h
        else:
            # Inherited time is relative. Its height 1 means admission block.
            self.chain.connect(self.chain.tip,body)
        self.blocks.append((newtip,old,body))

    def disconnect(self,tip):
        if not self.blocks or tip!=self.tip:
            raise Hold("wrong rollback")
        _,old,_=self.blocks[-1]
        if self.born is not None:
            self.chain.disconnect(self.chain.tip)
        self.blocks.pop()
        self.start,self.born=old

    def receipt(self):
        if self.born is None:
            return "none"
        op=self.blocks[self.born-1][2][0]
        if op.kind!="release":
            return "ordinary"
        if op!=FIRST:
            return "unverified"
        return "admitted" if A in self.chain.books else "recorded"

    def eligible_through(self):
        coin=self.chain.live.get("p")
        return self.born+coin.last-1 if coin and coin.policy else None


def plan(signal,h,op=FIRST):
    return (signal,)+((),)*(h-2)+((op,),)+((),)*(END-h)


def replay(rule,floor,blocks):
    b=Branch(rule,floor)
    for body in blocks:
        b.connect(b.tip,body)
    return b


def claim(ref,paid,fee,extra=0):
    return Op("claim",ref,(),GRANTS[A],("D",paid,fee,extra))


def plain_use(ref):
    return Op("ordinary",ref,(("other",10 if ref=="p" else 90),))


def complete(b):
    # Called directly after an admitted R1. Replay the same legal schedule as before.
    require(b.receipt()=="admitted" and b.height==b.born,"no active first release")
    for body in ((),(),(SECOND,),(claim("p",10,0),),(),
                 (claim("j",65,15,1),),(claim("m",0,10,1),)):
        b.connect(b.tip,body)
    return b.chain.books[A]
