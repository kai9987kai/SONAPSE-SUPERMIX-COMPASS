# Bar not met · Stop at Phase 2

**Revealing which cells were imputed changed average accuracy from 80.297% to
80.359%.** The gain was **+0.062 percentage points** (descriptive 95% interval
**−0.494 to +0.625**). The [development protocol](PREREG.md) required **+3.000**
at 30% drafts, before any verification. None of the four datasets reached the
threshold individually. The same decision follows for any nonnegative weighting
of the four dataset differences that sums to one.

[Open the offline report](REPORT.html) · [Primary receipt](receipts/headroom.json) ·
[Negative and null results](NEGATIVE_RESULTS.md) · [Per-seed counts](receipts/paired_counts.csv)

![Oracle minus blind accuracy with paired intervals and the three-point threshold](plots/headroom.svg)

## Which decisions changed?

Each classifier saw the same development rows corrupted with the same shallow
tree predictions. The oracle could learn separate adjustments for imputed values.
The blind classifier received no provenance. “Only” counts how often that
classifier was the only one of the pair to get a decision right. Those counts
include ten corruptions per evaluation row.

| Development dataset | Rows | Blind accuracy | Oracle accuracy | Oracle only | Blind only | Difference (pp) | 95% interval (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Adult](plots/adult.svg) | 9,652 | 83.619% | 83.841% | 1,463 | 1,249 | +0.222 | [+0.042, +0.402] |
| [Heart Disease](plots/heart_disease.svg) | 186 | 80.323% | 80.806% | 62 | 53 | +0.484 | [−1.398, +2.366] |
| [Online Shoppers](plots/online_shoppers.svg) | 2,557 | 86.832% | 86.566% | 223 | 291 | −0.266 | [−0.640, +0.097] |
| [Wine Quality](plots/wine_quality.svg) | 1,301 | 70.415% | 70.223% | 555 | 580 | −0.192 | [−1.268, +0.887] |
| **Equal dataset mean** | | **80.297%** | **80.359%** | | | **+0.062** | **[−0.494, +0.625]** |

Adult is the clearest positive finding. Providing provenance gave a net 214
additional correct decisions in 96,520 paired evaluations. Heart had a larger
point estimate but only nine net additional successes, with substantial
uncertainty. On the other two panels the oracle gave up more correct decisions
than it gained.

## Why the prerequisite matters

A draft is a prediction, and a prediction can be right. The tag identifies the
source of a value. It does not say whether that value changed, whether the
classifier can distinguish it at its input resolution, or whether it changes the
answer. The recorded replacements show the size of these distinctions.

| Panel | Eligible cells drafted | Raw value changed among drafts | Encoded value changed among drafts |
|---|---:|---:|---:|
| Adult | 30.01% | 38.97% | 36.49% |
| Heart Disease | 30.08% | 58.52% | 53.38% |
| Online Shoppers | 30.03% | 50.53% | 42.67% |
| Wine Quality | 30.02% | 97.76% | 79.20% |

These are ratios of sums in the tree evaluation arm at 30% across all ten seeds
(`datasets.*.corruption.<seed>.30.seen` in the [receipt](receipts/headroom.json)).
Matching values explain why counting every draft as an error would overstate
corruption. They cannot by themselves explain the result. Even on Wine, where
most draft codes differed, the oracle lost slightly. This experiment did not
isolate a causal explanation for the small gains.

## What else held

The following are diagnostics from the same frozen fits. The first table row
contains the primary contrast. Checks were random, paired and equally costly,
including checks of already correct values.

| Generator at 30% drafts | Blind B=0 | Oracle B=0 | Ignore drafts B=0 | Blind B=2 | Blind B=4 | Oracle B=4 |
|---|---:|---:|---:|---:|---:|---:|
| Shallow tree, seen | 80.297% | 80.359% | 80.394% | 80.639% | 80.907% | 81.109% |
| Naive Bayes, held out | 79.918% | 79.891% | 80.394% | 80.294% | 80.708% | 80.750% |

- Four random checks raised blind mean accuracy by **0.610 pp** for tree
  drafts. This suggests some recoverable information in the originals. It
  gives no estimate of the best possible checking policy.
- With the unseen imputer, providing tags at zero checks changed mean accuracy
  by **−0.026 pp**. Ignoring tagged drafts eliminates dependence on the
  replacement values, which accounts for its identical scores across generators.
- At zero checks on the seen generator, the other draft rates gave mean
  oracle differences of **−0.144 pp** at 10% and **+0.090 pp** at 50%.
  All four budgets and both generators appear in the [ledger](NEGATIVE_RESULTS.md).
  No diagnostic replaced the primary contrast.

## Strength of evidence

The four tables contain real observations and artificially substituted cells.
The [input manifest](data_sources.json) records the downloaded files and parsed
tables. The grouped partition keeps duplicate feature rows together. The
imputers, classifier fits and development evaluation use disjoint rows.
Ten seeds vary masking and check order within that single partition. The 4,000
paired bootstrap draws per panel resample seeds and groups of identical feature
rows. The intervals condition on the observed partition and fitted heads.
Heart's small evaluation set warrants particular caution. No interval here is
a multiplicity-adjusted confirmatory result.

The oracle is a fitted, regularized logistic classifier with access to true
draft flags. It has extra coefficients and can generalize worse, especially on
small samples. It measures the value of tags in this model family. Other
models could make different use of the same information.
Discretization can hide raw changes. Pooling the development files does not
reproduce the earlier temporal, hospital or cultivar shifts.

## Decision against the full bar

| Requirement | Status |
|---|---|
| Phase 0 supplied-tag premise | Established from the [OUTBOUND code and predictions](AUDIT.md). |
| Phase 1 distinct research question | [Prior work](PRIOR_ART.md) supports a narrow benchmark question. No priority claim. |
| Phase 2 oracle gain ≥3 pp | **Failed.** All four panels and their mean fell below it. |
| H1, recovery of the oracle gain | Untested. The denominator was small or negative and no trust scorer was trained. |
| H2, advantage over the strongest alternative at two checks | Untested. No learned selector or competitive baseline tournament was run. |
| H3, loss of gain under shuffled learned scores | Untested. No learned trust scores exist. |
| H1 and H2 under unseen imputation | Untested. The development stress test evaluated the screening heads only. |
| Sealed evidence and deployment size | Unreached. No sealed dataset was opened, no Holm family was tested and no 64 KB deployment claim is made. |

The [brief](BRIEF.md) requires stopping at this point. The research question
about **learning** which cells to verify remains unanswered. This record is
a negative result for the prerequisite under the registered development design.
It does not support a general conclusion that active verification cannot work.
