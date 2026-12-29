# TRANSFER audit

**The frozen-head candidate missed the registered transfer threshold.** A smaller recurrent baseline beat it on all three clean split means. The label `byte_matched_gru` overstates what the code implements.

From the COMPASS project root run `python audit/transfer.py` with [TRANSFER commit 92dc0384](https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER/tree/92dc0384c98627bc4270691b444c4caee59bd450) checked out at `sources/TRANSFER`. The [receipt](../receipts/transfer.json) contains the input SHA-256 hashes, seeds, counts and all regime means for the three arms. The script checks all seven manifest digests and the complete 225-row grid of the three arms in the [published registry](https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER/blob/92dc0384c98627bc4270691b444c4caee59bd450/results/sealed_results_registry.json). It recomputes the statistics from archived seed aggregates. Per-episode outcomes were unavailable and training was not repeated.

| Clean split | Recurrent baseline | Frozen transfer | Native head | Transfer / native |
|---|---:|---:|---:|---:|
| In distribution | 60.23% | 31.88% | 48.44% | 65.81% |
| Unseen layout | 33.59% | 18.55% | 29.38% | 63.16% |
| Unseen class | 19.38% | 9.34% | 14.26% | 65.48% |

Each mean covers five seeds on the same 512 episodes per split. Dividing unrounded success totals gives slightly different retention values from the [README](https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER/blob/92dc0384c98627bc4270691b444c4caee59bd450/README.md), whose values agree with dividing rounded percentages. Both shifted splits fall below the [registered 70% minimum](https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER/blob/92dc0384c98627bc4270691b444c4caee59bd450/PREREGISTRATION.md). The comparison depends on regime. With the inverted sensor column on unseen classes, transfer wins 4.61% to 3.67%.

The [baseline training code](https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER/blob/92dc0384c98627bc4270691b444c4caee59bd450/src/train_and_eval.py#L204-L221) calls `train_head_bptt`, which constructs an [Elman tanh recurrent head](https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER/blob/92dc0384c98627bc4270691b444c4caee59bd450/src/models.py#L71-L90) without GRU gates. The registry and [byte formula](https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER/blob/92dc0384c98627bc4270691b444c4caee59bd450/src/train_and_eval.py#L160-L175) give 5,612 and 6,236 bytes for the baseline and transfer. The README reports 5,292 and 5,916, respectively. Each difference equals the 320-byte activation allowance. The formula estimates runtime overhead. These figures establish neither exact size matching nor measured deployed footprints.
