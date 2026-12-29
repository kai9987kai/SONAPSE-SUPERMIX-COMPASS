# COMPASS validation records

The [original study ZIP](SUPERMIX-COMPASS.zip) contains all 49 tracked files
at commit `8ba7d0dbad12bdc94be5d3ece5ca07a70b50d02a`. This directory was
added afterward to preserve the verification records. The complete Git
history includes the pre-fit protocol and the later experiment commit.

The [manifest](validation.json) identifies the source versions, environment
and SHA-256 digests. The repository copies of the logs use LF line endings.
The isolated run omits five package setup lines containing local paths.
The manifest records the hashes of both the original and distributed logs.

| Evidence | What was checked |
|---|---|
| [Isolated replay](replay.log) | Fresh checkout and pinned Python environment, five upstream receipts, exact development outputs and the initial 12 tests |
| [Full replay](final-replay.log) | The expanded 15-test suite, decision bits, intervals, plots, report and ledger |
| [Archive checks](archive-check.log) | Extracted ZIP, 15 tests and detection of three deliberate single-bit edits to disposable copies |
| [Repeat run](run-20261229-1748.log) | A further full CPU replay at the study commit |

These runs establish reproducibility on one host. The [development stopping
rule](../PREREG.md) prevented a sealed study.

## Inspect a full Git clone

From the repository root, run `python validation/check_docs.py` to check the
commit order, archive, evidence hashes, local links and reported numbers.
This check needs the full history. Use `python verify.py` for a standard-library
recount from the archive or `python reproduce.py` for a full CPU replay.

The optional `python validation/preview.py` requires Playwright and Chromium.
It checks dataset selection, image loading, mobile layout and print visibility,
and writes new screenshots under `work/preview/`.

[Summary](screenshots/summary.png) · [Adult](screenshots/adult.png) ·
[Heart Disease](screenshots/heart_disease.png) ·
[Online Shoppers](screenshots/online_shoppers.png) ·
[Wine Quality](screenshots/wine_quality.png)
