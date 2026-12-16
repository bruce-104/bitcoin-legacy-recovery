# Replay the fixed-slice comparison

Run from the repository root with Python 3.10 or later and assertions enabled.

    python3 -I -B slices/check.py
    python3 -I -B slices/independent.py
    python3 -I -B slices/compare_prior.py

The first command checks the complete standalone fixture and compares three CSVs byte for byte. The second checks the expected allocation pairs, time cases, principal conservation and surviving outcomes without importing the model. Verification.txt gives the expected combined output.

* Orders.csv crosses C and L with two orders, second attempts in block 7 after the first claim or at 8, and zero or one block to rebuild when stale. The delay parameter has no effect on a valid quote. An immediate rebuild is an idealised control. No stale request is confirmed. Fees from U are distinct from the assumed external one-unit cost per successful challenge. No failed attempt or settlement is assigned an external charge. A dash means no rebuild. The fixture follows the external release funding convention.
* Reorg.csv starts after the 80 was claimed at 7. Both branch choices use the correct fee-only challenge so that staleness cannot explain expiry. Each method disconnects the height-8 challenge or the height-9 settlement, restores the same prefix, checks the other branch and then reverses the earlier 80 as a separate test. A failed request changes no state. A fresh calculation from numbered units checks the live set and accounts after each accepted or rejected event and each undo. Controls.csv tests identity, consent, classification, fees and duplicates.
* For consistency with our earlier two-release fixture the challenge window is the four heights after creation. The [source model](https://github.com/FF-GardenFn/shrincs-plus-research/blob/27f88e4d1e910301b49b6b4e38ad982d675001ad/proposal/background/migration/rate-limit/with-evidence/README.md#L28-L39) counts creation itself. Both tested rules use the same convention. Preserve the last eligible versus first ineligible distinction when comparing heights. Our scope is two releases with known classes, externally funded release fees, a fixed cap at approval and an unexpiring successor. No owner signature is refreshed on a rebuild. No real cryptography, transaction handling, network, wallet, chain selection or Bitcoin enforcement was tested.
* The third command compares nine distinct accepted running-allowance histories with the original model in pieces. Both source files used for the comparison are pinned by digest.

Read the [decision and worked example](Decision.md). The letter L denotes fixed slices here. In the separate height experiment it denotes the first-release approval.
