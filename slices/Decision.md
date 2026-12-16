# Does fixing the slice remove the rebuild?

**Yes for the allocation change in this example.** Both challenges can be prepared together. Under Faycal’s fixed slices, confirming either one leaves the other’s quoted payment and fee intact. With the running allowance, the second quote becomes stale in either order. Neither method extends a deadline.

## Same starting point

Follow [Bruce’s example](https://delvingbitcoin.org/t/3637/22), [Jonathan’s window question](https://delvingbitcoin.org/t/3637/23) and [Faycal’s alternative](https://delvingbitcoin.org/t/3637/24). The original is 100, the destination is D and the cap is 75. Releases at heights 1 and 4 leave two 10-unit escrows and the 80-unit successor. The first 10 settled to R at 6. Both remaining challenges are prepared at the end of 6. The first confirms at 7. The second escrow can be challenged through 8. It may settle to R from 9. The successor has no expiry.

[ES8 revision 8.5 §§8–9](https://github.com/jonathanbulkeley/pq-settlement/blob/7f699401f4434aa1efa06a0de087725e5533928b/ES8.md#L133-L156) requires the evidence-fixed outputs for a challenge, with the escrow surplus going to fee. Its [escrow descriptor](https://github.com/jonathanbulkeley/pq-settlement/blob/7f699401f4434aa1efa06a0de087725e5533928b/ES8.md#L58-L75) describes a full-value escrow. It does not define these two competing multi-piece allocations. Both extend the allocation idea to this synthetic fixture.

* **C, running allowance.** At creation each piece has a value. At claim time pay the smaller of its value and 75 less the total already paid to D on the selected branch. The rest of the piece goes to fees.
* **L, fixed slices.** Each release takes the high end of its parent. The first escrow holds [90,100), the second [80,90) and the successor [0,80). Each claim pays the length of its intersection with [0,75) to D. The balance goes to fees. This follows [Faycal’s interval assignment](https://github.com/FF-GardenFn/shrincs-plus-research/blob/27f88e4d1e910301b49b6b4e38ad982d675001ad/proposal/background/migration/rate-limit/with-evidence/model.py#L72-L84) and [allocation](https://github.com/FF-GardenFn/shrincs-plus-research/blob/27f88e4d1e910301b49b6b4e38ad982d675001ad/proposal/background/migration/rate-limit/with-evidence/model.py#L105-L135). With the cap fixed, the split on a successful claim is known from creation. Settlement is a different outcome.

| Rule and order | First payment / fee | Second as prepared | Second required |
|---|---:|---:|---:|
| C, 10 then 80 | 10 / 0 | 75 / 5 | 65 / 15 |
| C, 80 then 10 | 75 / 5 | 10 / 0 | 0 / 10 |
| L, 10 then 80 | 0 / 10 | 75 / 5 | 75 / 5 |
| L, 80 then 10 | 75 / 5 | 0 / 10 | 0 / 10 |

## The block that matters

When both challenges confirm, each rule finishes at **75 to D, 15 in fees and 10 already settled to R**. External sponsorship totals 2 separately.

With the 80 first under C, the pending 10 now owes zero to D and 10 to fees. If the mismatch is found at 7, a one-block rebuild can still confirm at 8. If first tried at 8, that same delay takes it to 9. The attempt is expired. The balance is then 75 to D, 5 in fees, 10 settled and 10 still live. Only a separate valid settlement makes that **75 to D, 5 in fees and 20 to R**. External sponsorship totals 1. With the 10 first, the delayed replacement spends the successor, which stays eligible.

A reorg replacing a valid height-8 challenge with a branch where it first appears at 9 permits settlement at 9. The reverse switch removes settlement and restores the height-8 challenge. Both match fresh replay. Fixed slices avoid repricing but still lose the window if confirmation itself is late. In this example the 80 alone covers D’s cap. The difference is where the last 10 goes, not a loss of 10 to D.

**Recommendation.** Continue comparing fixed slices for independently prepared claims. Require an authenticated, non-overlapping partition at every release, a fixed original, destination and cap, correct classification, unique consumption and branch-specific expiry. C also needs an accurate running total. L removes that shared payment counter. Neither creates its own enforcement if the protecting rules disappear. The tests assume the classification rule. They do not prove it can be deployed.

A further trade-off is visible before the successor confirms. Taking the 10 first under L pays D zero immediately, compared with 10 under C. Final equality assumes the 80 is eventually claimed. The tests establish no general ranking or probability of delay.
