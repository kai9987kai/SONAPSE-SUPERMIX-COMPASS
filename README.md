# SUPERMIX-COMPASS · Bar not met

**Knowing which values were imputed improved mean accuracy by 0.062 percentage
points. The development test required 3.000.** At 30% drafts and zero checks,
the 95% paired interval spanned −0.494 to +0.625 points. All four development
datasets fell below the threshold. The [brief](BRIEF.md) requires stopping
here, before building a trust scorer or opening any sealed data.

[**Offline report**](REPORT.html) · [Verdict](VERDICT.md) ·
[Negative results](NEGATIVE_RESULTS.md) · [Frozen protocol](PREREG.md)

On GitHub, download `REPORT.html` and open it locally to use the dataset
controls. The report embeds all five charts. The [validation records](validation/README.md)
include the original study ZIP, CPU replay logs, checksums and screenshots.

![Mean and dataset-level differences between the tag oracle and the blind classifier](plots/headroom.svg)

## What we learned

[OUTBOUND supplies trust tags](AUDIT.md). Its randomized control redraws the
tags with coin flips. A loss under that control tells us that wrong flags can
hurt. We asked the more direct question of what happens when a classifier
gets true provenance instead of receiving no flags at all.

On the fixed development comparison, giving the classifier the correct tags
helped **Adult** a little. **Heart Disease** was too imprecise to establish
a benefit. **Online Shoppers** and **Wine Quality** scored slightly lower
with the flags. These results concern artificially imputed cells on real UCI
rows and the fitted screening classifiers. H1–H3 remain unanswered.

## Explore the results

Each chart includes the 10%, 30% and 50% draft rates, shallow tree and
held-out naive Bayes imputers, and budgets of 0, 1, 2 and 4 cells per row.
Every arm checks the same randomly selected cells, revealing their originals.
An unchanged value still costs a check.

| Accuracy by budget | Evaluation rows | Oracle minus blind at the primary setting |
|---|---:|---:|
| [Adult](plots/adult.svg) | 9,652 | +0.222 pp |
| [Heart Disease](plots/heart_disease.svg) | 186 | +0.484 pp |
| [Online Shoppers](plots/online_shoppers.svg) | 2,557 | −0.266 pp |
| [Wine Quality](plots/wine_quality.svg) | 1,301 | −0.192 pp |

The mean gives each dataset equal weight. This choice was [committed before
fitting](PREREG.md) because the brief specifies one three-point threshold
without a pooling rule. Each of the 13,696 evaluation rows appears repeatedly
under paired conditions. The independent unit for the row resampling is a
group of identical feature vectors.

## Reproduce on CPU

Use 64-bit Python 3.12 with pip and venv, Git with sparse checkout support,
and internet access for the first run. From this directory run

```sh
python reproduce.py
```

The script checks [dependency versions](requirements.txt) and creates a
private environment under `.cache/replay-venv` if needed. It downloads
pinned source revisions and verified UCI files, replays the five audit
receipts, fits the development heads, compares every correctness bit and
interval, rebuilds the charts and HTML in a temporary directory, and runs
the tests. The recorded output files stay in place. Exact comparisons
intentionally flag differences across numerical environments.

| For a narrower check | Command |
|---|---|
| Recount the 288 accuracy points offline, standard library only | `python verify.py` |
| Verify every ledger entry without fitting | `python ledger.py` |
| Replay upstream evidence only | `python audit/replay.py` |
| Refit the development screen without the upstream audit | `python reproduce.py --development-only` |
| Use an isolated environment even if installed versions match | `python reproduce.py --isolated` |

## Evidence and scope

- [Audit](AUDIT.md) records each checkout and distinguishes case-level scoring,
  independent inference and reconstruction from available aggregates.
  [Prior work](PRIOR_ART.md) places the question in the literature.
- [Data notes](DATA.md) and [manifest](data_sources.json) cover sources,
  acknowledgments, targets, original missingness and SHA-256 digests.
- [Main receipt](receipts/headroom.json) contains the protocol and code
  fingerprints, splits, seeds, actual corruption counts, accuracy curves and
  bootstrap intervals. [Paired counts](receipts/paired_counts.csv) gives each
  seed and condition in spreadsheet-readable form.
- The four `.bits` files in [receipts](receipts/) store correctness in
  seed, imputer, rate, budget, arm and evaluation-row order. Each row vector
  starts at a byte boundary, least significant bit first. [The independent
  tests](test_evidence.py) rebuild the intervals by counting sampled group
  multiplicities on the individual rows.

The run used protocol commit `352d3f2` and implementation `c625e56`.
[The Phase 2 receipt](receipts/headroom.json) preserves both full hashes.
No learned verification policy, model release or sealed benchmark is claimed.
