# What survives a canary reorganisation?

**Recompute the trigger from the selected headers and revalidate each proposed spend.** In the tested ES8 subset, crossing the trigger changes which form the validator can accept. A disconnected escrow cannot be converted into a valid ordinary payment merely by editing its classification.

This tests [Jonathan Bulkeley’s two questions](https://delvingbitcoin.org/t/3637/23) against [ES8 revision 8.5](https://github.com/jonathanbulkeley/pq-settlement/blob/7f699401f4434aa1efa06a0de087725e5533928b/ES8.md). The draft is assumed active throughout, independently of the canary. The [trigger rule](https://github.com/jonathanbulkeley/pq-settlement/blob/7f699401f4434aa1efa06a0de087725e5533928b/ES8.md#L115-L128) uses the first canary header on the selected chain plus d unless a fixed height is set. At h = T the post-trigger checks already apply. No canary and no fixed height means no trigger. A sum above the unsigned 32-bit limit also means no trigger.

## One original worth 100

Set d = 2, test a spend at height 5 and use W = 4. The original has no qualifying direct rescue included at height 5. The two candidate forms are an ordinary spend without a bundle and a fully funded E5 escrow with a matching bundle. All unrelated checks are assumed to pass.

| First surviving canary | T | Plain at 5 | Bundled E5 at 5 |
|---|---|---|---|
| 2 | 4 | Missing required bundle | Accepted |
| 4 | 6 | Accepted | Premature bundle |
| None | None | Accepted | Premature bundle |

[Section 4](https://github.com/jonathanbulkeley/pq-settlement/blob/7f699401f4434aa1efa06a0de087725e5533928b/ES8.md#L73-L75) also excludes an unnamed escrow output. [The bundle rules](https://github.com/jonathanbulkeley/pq-settlement/blob/7f699401f4434aa1efa06a0de087725e5533928b/ES8.md#L96-L103) mean that these are different candidate spends of the same original. The model rejects invalid attempts without changing the selected state. An ordinary spend confirmed at 5 before a new T of 6 remains ordinary at 6.

The early history contains canaries at both 2 and 4. Disconnecting to height 1 removes both headers. The replacement history includes a canary at 4. An alternative with no canary leaves T unset. Reversing the switch discards the ordinary payment before validating the escrow form again. The [worked trace](Trace.csv) shows balances after each switch.

## At the deadline

For this full-value escrow, s = 5 + 4 = 9. A mocked valid E1 challenge at 8 pays 75 to D with 25 in fees. A settlement at 8 is premature. On a replacement branch without that challenge, the challenge at 9 is expired and a separate settlement at 9 can pay 100 to the releaser. Reversing the reorg restores the other outcome. There is no height at which both paths are valid for the same live escrow.

This is a single-escrow ES8 example. The [two-release comparison](../slices/Decision.md) is a separate extension. It also tests the 8/9 boundary, with a 10-unit escrow still live after an 80-unit successor was claimed.

## Coverage

| Trigger setting | Directed switches | Changes in required spend form |
|---|---:|---:|
| Canary plus 0 | 270 | 54 |
| Canary plus 2 | 202 | 66 |
| Fixed T = 5 | 276 | 0 |
| Total | 748 | 120 |

The [branch table](Branches.csv) covers spends at 4, 5 and 6 over four header schedules, with outstanding, challenged and settled escrows where allowed. Every ordered pair of distinct valid histories within each setting and spend height was checked. The 13,724 intermediate states matched a fresh calculation from each selected prefix. A second checker independently reconstructs expected fork points and trigger classes. Counts describe a finite test grid, not reorg rates. A change between two escrow outcomes alone does not count as a change of spend form.

Run `python3 -I -B run_all.py` from the repository root, or run `python3 -I -B canary/check.py` and `python3 -I -B canary/independent.py` for this study only.

The model starts with supplied canary flags and selected branches. It assumes otherwise valid E5 evidence, a valid E1 anchor at height 1, a fixed destination and fee terms, and prior consent. It tests no canary detection, header work, chain selection, signatures, real transactions, E3 re-escrow, canary signalling mechanism or Bitcoin implementation. The unrelated height-lock experiment changes the activation assumption itself and does not supply the trigger here.
