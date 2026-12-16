# Bitcoin legacy recovery

Offline synthetic checks of legacy recovery accounting, reorgs and timing. All approvals and canary signals are fixtures. No keys, Bitcoin node, transaction construction or network are needed.

Run all checks from this directory with Python 3.10 or later, using the standard library and assertions enabled.

```sh
python3 -I -B run_all.py
```

| Experiment | Main result |
|---|---|
| [Canary trigger](canary/README.md) | Revalidate the spend form when T moves. In 748 branch switches, 120 changed which form was required. |
| [Fixed slices and running allowance](slices/Decision.md) | Fixed slices kept both prepared allocations valid when the other claim confirmed. They still require timely inclusion. |
| [First-release height](height/README.md) | A height restriction can govern one approved spend. It does not establish that the recovery rule is active. |
| [Original fee example](#one-approval-two-claims) | The two claim orders agree on the final destination amount when both complete. |

The canary test keeps the draft rules active and varies the trigger. The height experiment varies whether the proposed protection is active. The allocation models extend the single-escrow example to multiple pieces. Their accounting assumptions are separate.

## One approval, two claims

This is a synthetic accounting example for the [capped per-piece rule C](https://github.com/FF-GardenFn/shrincs-plus-research/tree/27f88e4d1e910301b49b6b4e38ad982d675001ad/proposal/background/migration/rate-limit/with-evidence) with external release fees. It separates the fixed-output check in ES8 from a proposed extension for successive releases. No keys, signatures, node or network are involved.

Run from the directory containing `pieces` with Python 3.10 or later and assertions enabled.

```sh
python3 -I -B pieces/replay.py
python3 -I -B pieces/test_allocation.py
```

Compare the replay with [expected.txt](expected.txt). The additional tests cover every integer collection from 0 to 100, all six orders of three pieces and both replacement orders after a reorganisation.

## Original draft reference

The original fee example used an earlier draft revision. In [Jonathan Bulkeley's ES8 §19 draft, challenge steps 7 and 8](https://github.com/jonathanbulkeley/pq-settlement/blob/7022c731e642f78149c0824058d7088ac612c09f/ES8.md#L377-L378), a single escrow must cover the signed output. The remainder becomes a fee. [Section 9](https://github.com/jonathanbulkeley/pq-settlement/blob/7022c731e642f78149c0824058d7088ac612c09f/ES8.md#L147-L156) requires an exact match of value and destination. In isolation, an escrow of 100 and a signed output of 75 give a fee of 25. An escrow of 10 cannot satisfy that same output. The arithmetic control assumes all other evidence checks passed.

The draft does not specify following a release through successive outpoints, dividing that output between claims or maintaining a cumulative counter. [Jonathan's reply](https://delvingbitcoin.org/t/3637/20) agrees with the allocation below and recommends claiming the final eligible piece even if it pays only a fee. [The separate remainder proposal](https://github.com/jonathanbulkeley/pq-settlement/blob/02539d1ff78bfc6218f06d779a34e571481c1b00/REMAINDER_DRAFT.md) describes the unresolved outpoint problem.

## Proposed approval and allocation

Original value 100. Pay D up to 75 in total. All value collected above 75 goes to transaction fees. No change is returned. Collecting 100 costs 25 from the coin. Collecting 90 costs 15. The same mocked approval covers the final eligible piece, including a piece that contributes only fees. A sponsor's additional fee is separate.

After each canonical claim, D has received the smaller of 75 and the cumulative amount collected. The rest of that collection is fee. Each row records only the increments. An escrow that settled elsewhere does not enter the collection.

| Order after 10 settles elsewhere | Payments to D | Fees from the coin | Total to D |
|---|---|---|---:|
| 10 then 80 | 10 + 65 | 0 + 15 | 75 |
| 80 then 10 | 75 + 0 | 5 + 10 | 75 |

In this fixture, claims start one block after release and run through four blocks after release, inclusive. A successor has no expiry. With releases at 1 and 4, the first escrow settles at 6 and both remaining pieces can be recovered at 7 and 8. These heights illustrate eligibility only. No actual inclusion is assumed outside the fixture.

Removing the first 80 claim restores 75 of headroom, removes 5 of coin fee and reverses a separate sponsor debit. A replacement 10 claim leaves 65 of headroom. The rebuilt 80 then pays 65 and contributes 15 in fees. Undoing only that second claim keeps the earlier 10. The replay checks both rollbacks, duplicate rejection, the fee-only last piece, the full 100 collection and separate sponsor accounting.

This example assumes authentic lineage and prior consent. It supplies no mechanism to verify either, no guarantee that every eligible piece will be collected and no proposed Bitcoin transaction encoding. Section 19 is a draft extension outside revision 8.5.
