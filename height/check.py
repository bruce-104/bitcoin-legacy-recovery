"""Replay the saved branch matrix with the old assumed floor disabled."""
from pathlib import Path
from dataclasses import replace
import csv,io,sys

HERE=Path(__file__).resolve().parent
if not __debug__ or sys.argv[1:]:
    raise SystemExit("Use python3 -I -B height/check.py")
sys.path.insert(0,str(HERE))
from model import (THRESHOLD,FINAL,NONFINAL,DIRECT,SPLIT,Scope,signed_scope,finality,
                   release,replay,plan,complete,Refused,END)
from boundary import FIRST,PLAIN


def read(name):
    with (HERE/"activation"/(name+".csv")).open() as f:
        return list(csv.DictReader(f))


def controls():
    rows=[["case","candidate_height","observed"]]
    def check(label,h,out,expected):
        assert out==expected,(label,out,expected)
        rows.append([label,h,out])
    L=signed_scope(5)
    A=signed_scope(5,DIRECT)
    old=replace(L,lock=0)
    for h,status in [(4,"too early"),(5,"eligible"),(6,"eligible")]:
        check("bound L",h,release(L,L,h),status)
    for label,obj in [("lower lock",replace(L,lock=3)),
                      ("remove lock",old),("change sequence",replace(L,owner_sequence=FINAL)),
                      ("different original",replace(L,original="other")),
                      ("different successor",replace(L,outputs=(("p",10),("other",90)))),
                      ("different split",replace(L,outputs=(("p",11),("u",89))))]:
        check(label,4,release(L,obj,4),"scope mismatch")
    check("A presented for L",5,release(A,L,5),"scope mismatch")
    check("A alone",5,release(A,A,5),"different action")
    check("retrofit old L",5,release(old,L,5),"scope mismatch")
    check("older copy unchanged",4,release(old,old,4),"eligible")
    check("separate valid authorisation",4,release(signed_scope(3),signed_scope(3),4),"eligible")
    for label,obj in [("all final",replace(L,owner_sequence=FINAL)),("wallet delay only",old),
                      ("height only in A",old),("height only in recovery metadata",old)]:
        check(label,4,release(obj,obj,4),"eligible")
    late=replace(L,lock=5)
    check("lock equals H",5,release(late,late,5),"too early")
    check("lock equals H",6,release(late,late,6),"eligible")
    for seqs,expected in [((FINAL,FINAL),True),((NONFINAL,FINAL),False),
                          ((FINAL,NONFINAL),False),((NONFINAL,NONFINAL),False)]:
        check("input final flags "+" ".join(str(int(x==FINAL)) for x in seqs),4,
              finality(4,seqs,4),expected)
    for label,func in [("time threshold",lambda:finality(THRESHOLD,(NONFINAL,),5)),
                       ("target too high",lambda:signed_scope(THRESHOLD+1)),
                       ("no sequence",lambda:finality(4,(),5))]:
        try:
            func()
        except ValueError:
            rows.append([label,5,"outside model"])
        else:
            raise AssertionError(label)
    # Admission at height 5, rollback, replacement proposals at 4 and 5 on an inactive branch.
    x=replay("variable",L,plan("early",5)[:5])
    assert tuple(complete(x))==(75,0,25,2)
    while x.height:
        x.disconnect(x.tip)
    for block in plan("off",4)[:3]:
        x.connect(x.tip,block)
    before=x.state()
    try:
        x.connect(x.tip,(FIRST,))
    except Refused as exc:
        assert str(exc)=="too early" and x.state()==before
    else:
        raise AssertionError("earlier re-entry")
    check("reorg at 4 after undo",4,x.receipt(),"none")
    x.connect(x.tip,())
    x.connect(x.tip,(FIRST,))
    check("reorg at 5 without enforcement",5,x.receipt(),"recorded")
    assert not x.chain.books
    p=replay("variable",L,plan("off",4,PLAIN)[:4])
    check("separately valid ordinary use of U",4,p.receipt(),"ordinary")
    return rows


def sweep():
    rows=["H lock candidate eligible".split()]
    for h in (1,2,3,5,7,12,100,THRESHOLD-1,THRESHOLD):
        item=signed_scope(h)
        for k in range(max(1,h-1),h+2):
            ok=release(item,item,k)=="eligible"
            assert ok==(k>=h)
            rows.append([h,item.lock,k,int(ok)])
    return rows


def scenarios():
    # Controls model a disclosed, otherwise admissible L. No wallet broadcast assumption.
    rows=["rule floor prefix first previous bound wallet_only all_final".split()]
    for r in read("Admission"):
        rule=r["rule"]
        floor=int(r["floor"])
        h=int(r["first"])
        base=signed_scope(floor or 1)
        results=[]
        for obj in [base,replace(base,lock=0),replace(base,owner_sequence=FINAL)]:
            blocks=plan(r["prefix"],h)
            b=replay(rule,obj,blocks[:h-1])
            assert b.floor==0
            checkpoint=b.state()
            try:
                b.connect(b.tip,blocks[h-1])
            except Refused as exc:
                assert str(exc)=="too early" and b.state()==checkpoint
                results.append("blocked")
                continue
            results.append(b.receipt())
            if b.receipt()=="admitted":
                assert tuple(complete(b))==(75,0,25,2)
            else:
                assert b.receipt()=="recorded" and not b.chain.books
        assert results[0]==r["result"] and results[1]==results[2]!="blocked"
        rows.append([rule,floor,r["prefix"],h,r["result"],*results])
    return rows


def switches():
    rows=["rule floor source selected old new changed checkpoints".split()]
    for r in read("Switches"):
        rule=r["rule"]
        floor=int(r["floor"])
        item=signed_scope(floor or 1)
        def history(label):
            prefix,h=label.split("-")
            return plan(prefix,int(h))
        left,right=history(r["source"]),history(r["selected"])
        fork=next(i for i,(x,y) in enumerate(zip(left,right)) if x!=y)
        assert fork==int(r["fork"])
        b=replay(rule,item,left)
        origin=b.receipt()
        for h in range(END-1,fork-1,-1):
            b.disconnect(b.tip)
            assert b.state()==replay(rule,item,left[:h]).state()
        assert b.state()==replay(rule,item,right[:fork]).state()
        for h in range(fork+1,END+1):
            b.connect(b.tip,right[h-1])
            assert b.state()==replay(rule,item,right[:h]).state()
        changed=int(origin!=b.receipt())
        assert changed==int(r["changed"])
        rows.append([rule,floor,r["source"],r["selected"],origin,b.receipt(),changed,
                     2*(END-fork)])
    return rows


def run():
    data={}
    for tag,produce in [("Controls",controls),("Boundaries",sweep),("Placements",scenarios),
                        ("Reorgs",switches)]:
        table=produce()
        print("PASS",tag,len(table)-1)
        if tag=="Reorgs":
            print("Rechecked states and admission changes",sum(r[-1] for r in table[1:]),
                  sum(r[-2] for r in table[1:]))
        if tag=="Placements":
            for f in (3,5):
                group=[r for r in table[1:] if r[1]==f]
                early=[r for r in group if r[3]<f]
                print("Target, placements, early, early eligible bound / wallet / all-final",
                      f,len(group),len(early),*(sum(r[i]!="blocked" for r in early)
                                                for i in (5,6,7)))
        f=io.StringIO()
        csv.writer(f,lineterminator="\n").writerows(table)
        data[tag+".csv"]=f.getvalue().encode()
    return data


if __name__=="__main__":
    for name,body in run().items():
        assert (HERE/name).read_bytes()==body,name
    print("PASS Four saved tables reproduced")
