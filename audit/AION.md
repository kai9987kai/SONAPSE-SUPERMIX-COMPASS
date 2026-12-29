# AION E01 pilot

**The rounded claim checks out.** On mixed-corruption episodes the learned controller saved 69.12% of the modeled multiply–accumulates (MACs) while losing 28.046875 percentage points of success to the static ensemble. This comparison cannot establish savings at equal performance.

| System | Successes | Success | Modeled MACs per episode |
|---|---:|---:|---:|
| AION_LearnedValue | 842 / 1,280 | 65.78125% | 478,609.678125 |
| B3_StaticEnsemble | 1,201 / 1,280 | 93.828125% | 1,550,070.046875 |

Run `python audit/aion.py` from the project root to rebuild the [receipt](../receipts/aion.json). The script checks the pinned revision, compares input bytes to the Git objects and verifies the published configuration and pilot checksums.

## Reconstruction

The [pilot](https://github.com/kai9987kai/SONAPSE-SUPERMIX-AION/blob/597c9daec944cf2bd0b48355bc81cc34de7a48e0/evidence/E01_metacontrol_pilot.json) covers training seeds 7, 19, 31, 43 and 59. All five use the same 256 environments, numbered 2,000,000 through 2,000,255. Each four-decimal success fraction admits exactly one integer numerator. The script reconstructs the ten counts before checking the paired summary.

For costs, the [controller](https://github.com/kai9987kai/SONAPSE-SUPERMIX-AION/blob/597c9daec944cf2bd0b48355bc81cc34de7a48e0/src/aion/core/metacontroller.py) charges 14,476 MACs per trunk step and 2,112 per value-network call. We multiply logged intervention frequencies by the source catalog costs and add the trunk and controller charges. The controller charge identifies the call count. Using one call per learned step recovers every reported per-seed cost to its published precision. The [static policy](https://github.com/kai9987kai/SONAPSE-SUPERMIX-AION/blob/597c9daec944cf2bd0b48355bc81cc34de7a48e0/baselines/e01_baselines.py#L115-L128) forces eight arms per step, each with the same count. Savings use one minus the ratio of total charges over equal episode counts.

## Limits

This audit reanalyzes archived data. The [evaluation code](https://github.com/kai9987kai/SONAPSE-SUPERMIX-AION/blob/597c9daec944cf2bd0b48355bc81cc34de7a48e0/experiments/e01_metacontrol.py#L204-L208) removes episode vectors, so paired intervals cannot be independently recovered from these summaries. No retraining or hardware profiling was performed. The synthetic navigation result motivates checking both accuracy and cost in COMPASS. It supplies no estimate of the benefit on tabular data.
