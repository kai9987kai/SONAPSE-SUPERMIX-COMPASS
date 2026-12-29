# COMPASS development data

All rows here are for development. These four datasets appeared in OUTBOUND.
Pooling their partitions makes them unsuitable as independent confirmation.
The loader does not impute missing values, create splits, fit encoders or
download any proposed confirmation dataset.

## Source credit and measured counts

The authors below provided the original data through the UCI Machine Learning
Repository under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Counts are from the files verified by [the loader](compass_data.py).

| UCI source and authors | Rows | Retained columns | Positive labels | Missing cells |
|---|---:|---:|---:|---:|
| [Adult](https://archive.ics.uci.edu/dataset/2/adult), B. Becker and R. Kohavi (1996) | 48,842 | 12 | 11,687 | 6,465 |
| [Heart Disease](https://archive.ics.uci.edu/dataset/45/heart+disease), A. Janosi, W. Steinbrunn, M. Pfisterer and R. Detrano (1989) | 920 | 13 | 509 | 1,759 |
| [Online Shoppers Purchasing Intention](https://archive.ics.uci.edu/dataset/468/online+shoppers+purchasing+intention+dataset), C. Sakar and Y. Kastro (2018) | 12,330 | 16 | 1,908 | 0 |
| [Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality), P. Cortez, A. Cerdeira, F. Almeida, T. Matos and J. Reis (2009) | 6,497 | 11 | 4,113 | 0 |

## Transformations

- Adult combines `adult.data` and `adult.test` in that order. Drop `fnlwgt` and
  the textual `education` column. Retain `education_num`. Remove the test header
  and the trailing period from test labels. Income above $50,000 is positive.
- Heart Disease concatenates all four processed files in Cleveland, VA Long
  Beach, Hungary and Switzerland order. A positive `num` gives label 1. Numeric
  category spellings such as `1.0` and `1` become identical. The loader recognizes
  the OUTBOUND missing sentinels `-9` and `-9.0` as `?`.
- Online Shoppers retains all months in file order and drops `Month`. A
  `Revenue` value of `TRUE` gives label 1.
- Wine Quality combines white followed by red in file order. Quality of at
  least 6 gives label 1. Wine color is absent from the features.

The tables keep repeated rows and original missing markers (`?`). The loader
strips surrounding spaces and normalizes numeric spelling in decimal notation.
All features are strings. The manifest lists their names and zero-based numeric
indices. All other columns are categorical. No source, site or partition IDs
are added as predictors.

## Verification

Run `python compass_data.py` to fetch or verify the five files in `.cache/uci/`
and print each table's shape, positive count and digest. A complete valid cache
works offline. [data_sources.json](data_sources.json) includes the UCI DOIs,
the exact URLs, sizes and SHA-256 values from the pinned OUTBOUND
[original manifest](https://github.com/kai9987kai/SONAPSE-SUPERMIX-OUTBOUND/blob/9ca9427e2799584725f055c08c8dfe703bed9f8c/configs/datasets_manifest.json)
and [v2 manifest](https://github.com/kai9987kai/SONAPSE-SUPERMIX-OUTBOUND/blob/9ca9427e2799584725f055c08c8dfe703bed9f8c/v2/configs/datasets_manifest_v2.json).
It also records hashes for the extracted members and parsed tables. The table
digest covers UTF-8 rows in load order, without a header, with one tab between
fields and LF after each binary target. All byte and count checks must pass
before the loader returns the table.
