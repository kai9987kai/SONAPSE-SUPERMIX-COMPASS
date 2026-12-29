# Negative and null results

**Phase 2 failed the +3.00 percentage point requirement.** With 30% drafts from the
training family and no checks, the oracle hurt average accuracy on Online Shoppers
and Wine Quality. The intervals for Heart Disease, Online Shoppers, Wine Quality
and the four-dataset mean include zero. Adult showed a small positive difference.
Every individual estimate fell below the required gain.

The [verdict](VERDICT.md) explains the decision. The [frozen rule](PREREG.md)
uses only the primary point. Each panel below retains every rate, generator,
budget and arm. Positive differences favor the column named in the heading.
A zero is an exact tie in the net correct count. A negative difference is a loss.
These secondary comparisons are descriptive and correlated. No checkpoint,
threshold or panel was selected from them.

## Previous work

- [OUTBOUND](AUDIT.md) recorded two negative verdicts. On Heart and Wine the
  no-trust ablation surpassed supplied tags despite losses under random bits.
- [COUNTERPOINT](audit/COUNTERPOINT.md) V2 failed its floor. V3 fell just
  short of the Weighted comparator.
- [AION](audit/AION.md) saved modeled operations at a substantial accuracy cost.
  Individual episode vectors were unavailable for interval reconstruction.
- [TRANSFER](audit/TRANSFER.md) missed the transfer threshold. Its named GRU
  comparator was an ungated recurrent head.
- [Supermix context](audit/CONTEXT.md) shows inconclusive v91 wiring evidence,
  no matched Expanse retraining comparison and increased reported v64
  recitation despite falling loss. The v64 source omits per-prompt data.

## Development ledger

All values are differences in percentage points from the blind classifier with
the **same budget**. Tree drafts were used in training. Naive Bayes drafts
were reserved for evaluation. The masked control discards drafts using their
true tags. It is privileged like the oracle.

[Per-seed integer results](receipts/paired_counts.csv) contain both directions
of each paired disagreement, all arm totals, the evaluation denominator and
the budget for every condition. [The protocol, hashes and curves](receipts/headroom.json)
and [bit-level recount](verify.py) are the underlying record. Rates and budgets
share random draws. Counts over seeds include repeat evaluations of the same rows.

### [Adult](plots/adult.svg)

| Generator | Draft rate | Oracle B0 | B1 | B2 | B4 | Masked B0 | B1 | B2 | B4 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tree | 10% | +0.165 | +0.159 | +0.149 | +0.133 | +0.092 | +0.071 | +0.109 | +0.095 |
| Tree | 30% | +0.222 | +0.208 | +0.208 | +0.264 | +0.028 | +0.128 | +0.148 | +0.184 |
| Tree | 50% | +0.286 | +0.257 | +0.296 | +0.215 | +0.055 | +0.100 | +0.079 | -0.306 |
| Naive Bayes | 10% | +0.117 | +0.121 | +0.115 | +0.111 | +0.108 | +0.096 | +0.120 | +0.108 |
| Naive Bayes | 30% | +0.186 | +0.223 | +0.291 | +0.312 | +0.245 | +0.337 | +0.382 | +0.341 |
| Naive Bayes | 50% | +0.208 | +0.194 | +0.186 | +0.137 | +1.151 | +1.125 | +1.000 | +0.331 |

### [Heart Disease](plots/heart_disease.svg)

| Generator | Draft rate | Oracle B0 | B1 | B2 | B4 | Masked B0 | B1 | B2 | B4 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tree | 10% | -0.753 | -0.538 | -0.538 | -0.269 | +0.269 | +0.376 | +0.323 | +0.699 |
| Tree | 30% | +0.484 | +0.645 | +0.806 | +0.484 | +1.075 | +1.022 | +1.022 | +1.022 |
| Tree | 50% | -0.161 | +0.323 | +0.269 | +0.538 | +0.699 | +1.290 | +1.667 | +1.022 |
| Naive Bayes | 10% | -1.075 | -0.968 | -0.914 | -0.591 | -0.323 | 0.000 | 0.000 | +0.269 |
| Naive Bayes | 30% | -0.269 | -0.591 | -0.108 | -0.323 | +0.699 | +0.269 | +0.645 | +0.323 |
| Naive Bayes | 50% | -1.290 | -0.914 | -0.376 | -0.699 | -0.538 | -0.108 | +0.968 | +0.054 |

### [Online Shoppers](plots/online_shoppers.svg)

| Generator | Draft rate | Oracle B0 | B1 | B2 | B4 | Masked B0 | B1 | B2 | B4 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tree | 10% | -0.188 | -0.184 | -0.168 | -0.113 | -0.352 | -0.352 | -0.321 | -0.293 |
| Tree | 30% | -0.266 | -0.285 | -0.258 | -0.242 | -0.278 | -0.282 | -0.254 | -0.356 |
| Tree | 50% | -0.164 | -0.297 | -0.227 | -0.239 | -0.199 | -0.344 | -0.313 | -0.329 |
| Naive Bayes | 10% | -0.285 | -0.278 | -0.274 | -0.203 | +0.094 | +0.059 | +0.016 | -0.012 |
| Naive Bayes | 30% | +0.008 | -0.020 | -0.082 | -0.059 | +1.416 | +1.298 | +1.138 | +0.907 |
| Naive Bayes | 50% | +0.180 | +0.090 | +0.082 | +0.160 | +1.830 | +1.682 | +1.439 | +1.130 |

### [Wine Quality](plots/wine_quality.svg)

| Generator | Draft rate | Oracle B0 | B1 | B2 | B4 | Masked B0 | B1 | B2 | B4 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Tree | 10% | +0.200 | +0.215 | +0.123 | +0.038 | +0.300 | +0.277 | +0.154 | -0.038 |
| Tree | 30% | -0.192 | -0.115 | +0.054 | +0.300 | -0.438 | -0.315 | -0.108 | +0.100 |
| Tree | 50% | +0.400 | +0.123 | +0.407 | +0.692 | +0.131 | +0.246 | +0.730 | +0.361 |
| Naive Bayes | 10% | +0.415 | +0.392 | +0.323 | +0.077 | +0.453 | +0.469 | +0.384 | +0.015 |
| Naive Bayes | 30% | -0.031 | +0.038 | +0.430 | +0.238 | -0.453 | -0.315 | +0.023 | +0.177 |
| Naive Bayes | 50% | -0.461 | -0.415 | -0.246 | +0.261 | +0.269 | +0.484 | +0.869 | +1.076 |

## Unanswered questions

H1, H2 and H3 remain untested. The unseen-imputer curves above compare
screening classifiers. They cannot show transfer of a learned trust scorer.
The stopping rule prevented model development, selection-policy comparisons,
deployment sizing and sealed inference. There was no post-seal bug or rerun.
