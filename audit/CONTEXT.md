# Supermix context checks

Run `python audit/context.py` from the project root. The script retrieves missing files under `sources/context`, checks SHA-256, and writes a [receipt](../receipts/context.json) with revisions, URLs, settings and results. It reads archived records without executing downloaded code or retraining models.

## v91 matched training

The [protocol](https://github.com/kai9987kai/Supermix/blob/09fbca973d83a404550fbb85d61ab7b5ad4fc061/docs/V91_MALECNS_CONNECTOME.md) gives training seed 57 and evaluation seed 65. The audit compares the numeric predictions in the [A and B logs](https://github.com/kai9987kai/Supermix/tree/09fbca973d83a404550fbb85d61ab7b5ad4fc061/output/v91_malecns) against their stored targets at absolute tolerance 0.000001. It verifies identical prompts and targets in order, checks the archived correctness flags and collapses repeated source, task and prompt combinations only when the target and scores agree. The archived comparator's transcript hashes match after converting LF to CRLF.

| Inputs | Real A correct | Rewired B correct | A only | B only | Exact two-sided McNemar p |
|---|---:|---:|---:|---:|---:|
| 630 draws | 589 | 594 | 2 | 7 | 0.1796875 |
| 628 unique | 587 | 592 | 2 | 7 | 0.1796875 |

The [model card](https://huggingface.co/Kai9987kai/supermix-v91/blob/9ea711e3964882fb4ad11691f41c3e928c0d4e18/README.md) pairs unique-input numerators with the draw count. The unique-input comparison gives a real-minus-rewired gap of −0.80 percentage points. This run supplies no evidence for an accuracy advantage from real wiring. It cannot establish equivalence.

## Expanse inference ablation

The [evaluation code](https://huggingface.co/Kai9987kai/supermix-expanse/blob/1227254ec554296e8247b2a51a0faaf48da43aa2/code/expanse/eval_expanse.py) swaps the trained model's graph at inference. The [report](https://huggingface.co/Kai9987kai/supermix-expanse/blob/1227254ec554296e8247b2a51a0faaf48da43aa2/eval_report.json) records evaluation seed 2026 and rewiring seed 0. The [card](https://huggingface.co/Kai9987kai/supermix-expanse/blob/1227254ec554296e8247b2a51a0faaf48da43aa2/README.md) uses common tokenizer coverage where possible and Expanse's own coverage for code. The following differences use the reported reply-token losses in nats.

| Development source | Rows covered | Real | Rewired | Rewired minus real |
|---|---:|---:|---:|---:|
| Replay | 100 shared | 0.418228 | 0.436795 | +0.018568 |
| Fly | 62 shared | 1.198271 | 1.229046 | +0.030775 |
| Code | 77 Expanse | 4.005557 | 4.074649 | +0.069091 |
| Connectome | 37 shared | 0.570905 | 0.591742 | +0.020838 |
| Connectome | 99 Expanse | 0.608098 | 0.625977 | +0.017879 |

No biomedical rows had coverage. Loss increased after rewiring on each measurable source, contradicting the brief's blanket null description. This measures the sensitivity of one checkpoint to a graph swap. Aggregate losses alone cannot identify a benefit from training on the real graph or establish statistical significance.

## v64 checkpoint comparison

The [published checkpoint table](https://github.com/kai9987kai/Supermix/blob/09fbca973d83a404550fbb85d61ab7b5ad4fc061/docs/V64_LOSS_VERSUS_QUALITY.md) shows development loss falling from 1.0762 to 0.9910 between steps 5,500 and approximately 10,000. The rounded mean verbatim rates imply 0.76 / 0.14 ≈ 5.43 times the earlier rate, consistent with the stated 5.4×. Of ten prompts, two and then four replies were too short to judge. Only the arithmetic is independently checked. The table omits a seed and per-prompt records, and the judgeable samples differ.
