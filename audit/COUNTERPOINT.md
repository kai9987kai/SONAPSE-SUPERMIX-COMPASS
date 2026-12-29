# COUNTERPOINT audit

**The cited percentages reproduce on the V3 synthetic panel.** Targeted did not
beat the strongest active control. V2 failed its registered absolute accuracy
requirement.

The [pinned checkout](https://github.com/kai9987kai/SONAPSE-SUPERMIX-COUNTERPOINT/tree/5bcd742c8f2aef5173b2564b1329c70cfb350933)
contains the [V2 protocol](https://github.com/kai9987kai/SONAPSE-SUPERMIX-COUNTERPOINT/blob/5bcd742c8f2aef5173b2564b1329c70cfb350933/PROTOCOL-v2.md)
and [V3 protocol](https://github.com/kai9987kai/SONAPSE-SUPERMIX-COUNTERPOINT/blob/5bcd742c8f2aef5173b2564b1329c70cfb350933/PROTOCOL-v3.md).
Run `python -B audit/counterpoint.py` from the project root to recreate the
[receipt](../receipts/counterpoint.json). It includes source hashes, the complete
training seed list, layout keys, per-seed and per-shift counts, and paired
contrasts.

| Protocol | Seed–pair evaluations per arm | Targeted | Predictive | Additional controls |
|---|---:|---:|---:|---|
| V2 | 11,520 | 2,742 (23.80%) | 1,560 (13.54%) | Adaptive 15.23% |
| V3 | 614,400 | 609,929 (99.27%) | 95,556 (15.55%) | Random 18.32%, Weighted 99.32% |

Both tests use 16 replay units. Each arm must match **every action** from the
supplied reference on both histories of a pair. Chain, interrupt and transfer
receive equal weight. Each V2 seed saw the same 384 pairs per shift and each
V3 seed the same 2,048 per shift. These are repeated evaluations across training
seeds, so the sample counts above do not represent independent layouts.

V2 gained 10.26 percentage points over Predictive across ten seeds. Its 23.80%
accuracy fell far short of the required 90%. V3 beat Predictive on 98 seeds
and tied on two. Against Weighted, V3 won once, tied 98 times and lost once,
with a mean gap of −0.048 percentage points. That misses the ten-point
promotion threshold against the validation winner in the
[V3 report](https://github.com/kai9987kai/SONAPSE-SUPERMIX-COUNTERPOINT/blob/5bcd742c8f2aef5173b2564b1329c70cfb350933/VERDICT-v3.md).

The audit validates config and protocol hashes against `configs/freeze-v*.json`
and reads raw `runs/v*/locked.json.gz`, `reference.cpt` and trained tables
after checking them against the upstream run receipts. It independently
decodes the V2 controller files and the V3 budget-major bundles, following
`counterpoint/export.py` and `frontier/campaign.py`. It uses no saved prediction
scores. This reproduces inference on existing controllers and cohorts. It does
not repeat acquisition, training or interval estimation. The question grammar
and symbolic prior were supplied, and the result by itself says nothing about
detecting unmarked drafts in real tables.
