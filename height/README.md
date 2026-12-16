# Earliest permissible first release

**Yes for a specific release approval created with the height condition. No for every spend of the old bare-P2PK output.** A previously issued approval cannot be amended in place.

## Which approval matters

This timing experiment separates A, the direct payout and historical evidence, from L, the approval to split U into a 10-unit escrow and 90-unit successor. These letters are local to that study. The fixed-slice rule discussed separately also uses the letter L.

Use the height condition in the actual first split authorised by L. If the owner approves only a rescue to D, that approval does not authorise a different pair of outputs. Putting a date in the recovery policy, carrier evidence or direct approval alone cannot constrain when the split confirms. If only the old payout approval exists, the staged route still lacks its own valid first spend.

## What existing rules enforce

For an intended first eligible block H, use a height-mode nLockTime of H − 1, with the original input's sequence non-final. The concrete scalar tested is 0xfffffffe. It keeps absolute locktime effective and disables BIP68 relative delay on that input. Use ordinary legacy SIGHASH_ALL without ANYONECANPAY for a fixed input set and both release outputs. Under the usual signature assumptions this binds the locktime, the input sequences, the original outpoint and both output amounts and scripts. Changing the locktime or making the signed input final changes the signed message. Any fee funding inputs must already be determined for this choice of signature scope.

The finality comparison is strictly less than the candidate block height. A locktime of 4 is too early in block 4 and eligible in block 5, assuming all other checks pass. With all input sequences final, absolute locktime alone imposes no delay. The tested upper boundary is H = 500,000,000 since the encoded locktime must be below 500,000,000. The model excludes timestamp mode. A wallet broadcast date does not bind a disclosed copy.

The clock controls eligibility of that spend only. Bare P2PK has no CHECKLOCKTIMEVERIFY condition to retrofit. A new script can place restrictions on a new output. It cannot rewrite U or invalidate an older usable approval. Another valid spend remains possible, especially if the old signing key is compromised. This also provides no proof of when an approval was created or who held the key.

## Decision and tests

With the prior positive floor disabled, the scalar finality check reproduced all 60 placements and 406 branch switches, with 9,916 intermediate comparisons. Across targets 3 and 5 it blocked all 16 early placements. Wallet delay alone and an initially all-final approval each allowed all 16 under the timing check. The 204 changes in admission status across the full matrix include the no-minimum and delayed or inactive cases. They are counts from synthetic paths, not probabilities.

After a completed recovery was disconnected, the identical height-5 approval was blocked at 4 on the inactive branch but eligible at 5, where it received no new protection. **Use a bound on the first spend only where each relevant history will enforce both children by H or independently reject the split.** If activation can disappear, the time condition alone is insufficient. Neither an enforceable lineage policy nor the proposed aggregate release mechanism is supplied by current locktime rules.

## Source checks

* Bitcoin Core [block validation](https://github.com/bitcoin/bitcoin/blob/f0de87f040621468b956f01f526a43a010310501/src/validation.cpp#L4137-L4158), [absolute and relative locks](https://github.com/bitcoin/bitcoin/blob/f0de87f040621468b956f01f526a43a010310501/src/consensus/tx_verify.cpp#L23-L73), [sequence constants](https://github.com/bitcoin/bitcoin/blob/f0de87f040621468b956f01f526a43a010310501/src/primitives/transaction.h#L70-L95) and [threshold](https://github.com/bitcoin/bitcoin/blob/f0de87f040621468b956f01f526a43a010310501/src/script/script.h#L44-L49).
* Core [legacy field coverage](https://github.com/bitcoin/bitcoin/blob/f0de87f040621468b956f01f526a43a010310501/src/script/interpreter.cpp#L1265-L1354), [signature hash and verification](https://github.com/bitcoin/bitcoin/blob/f0de87f040621468b956f01f526a43a010310501/src/script/interpreter.cpp#L1672-L1721), [P2PK template](https://github.com/bitcoin/bitcoin/blob/f0de87f040621468b956f01f526a43a010310501/src/script/solver.cpp#L36-L47) and Peter Todd’s [BIP 65](https://bips.dev/65/).
* Jonathan Bulkeley’s [ES8 revision 8.5 §3](https://github.com/jonathanbulkeley/pq-settlement/blob/7f699401f4434aa1efa06a0de087725e5533928b/ES8.md#L45-L56), [challenge evidence](https://github.com/jonathanbulkeley/pq-settlement/blob/7f699401f4434aa1efa06a0de087725e5533928b/ES8.md#L133-L137) and [signature modes](https://github.com/jonathanbulkeley/pq-settlement/blob/7f699401f4434aa1efa06a0de087725e5533928b/ES8.md#L174-L176). A commitment can bind a transaction presented as evidence. Core checks block inclusion finality on the actual transaction being mined. It does not automatically apply a nested evidence transaction’s locktime to a separate spend.

The source review is independent of the model. No Core code or external implementation was run. Authentication, ordinary validity, complete policy binding and the new recovery rules remain assumptions.

## Running the timing checks

Run `python3 -I -B height/check.py` from the root. The two saved tables under activation supply the original hypothetical placements and branch switches. The scalar model disables the earlier positive floor and tests the earliest eligible block separately. It compares the results with the included CSVs. The approval projection models field coverage by equality. No signature or consensus implementation is being executed. The label A in the inherited lineage code is a toy original identifier. DIRECT in the timing code represents the separate payout. The ordinary use of the original is an independent control. This scenario assumes ordinary outputs if the proposed rules have never activated. It is separate from [ES8 with activation already in force](../canary/README.md).
