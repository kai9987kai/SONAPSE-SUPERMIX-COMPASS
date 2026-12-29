"""Keep all signed contrasts and per-seed paired counts, including exact ties."""
import argparse
import csv
from io import StringIO
from pathlib import Path

from render import NAMES
from verify import recount

ROOT = Path(__file__).resolve().parent


def materialize(doc, folder):
    cfg = doc["config"]
    lines = ["""# Negative and null results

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
"""]
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["dataset", "seed", "generator", "rate_pct", "budget", "n",
                     "blind_correct", "oracle_correct", "masked_correct",
                     "oracle_only_vs_blind", "blind_only_vs_oracle",
                     "masked_only_vs_blind", "blind_only_vs_masked"])
    for key, name in NAMES.items():
        ds = doc["datasets"][key]
        n = ds["split"]["eval"]["rows"]
        width = (n + 7) // 8
        raw = (folder / f"{key}.bits").read_bytes()
        rows = (int.from_bytes(raw[i:i+width], "little") for i in range(0, len(raw), width))
        lines.extend([f"### [{name}](plots/{key}.svg)", "",
                      "| Generator | Draft rate | Oracle B0 | B1 | B2 | B4 | Masked B0 | B1 | B2 | B4 |",
                      "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for seed in cfg["seeds"]:
            for family in cfg["families"]:
                for rate in cfg["rates_pct"]:
                    for budget in cfg["budgets"]:
                        blind, oracle, masked = next(rows), next(rows), next(rows)
                        vals = (blind, oracle, masked, oracle & ~blind, blind & ~oracle,
                                masked & ~blind, blind & ~masked)
                        writer.writerow([key, seed, family, rate, budget, n, *(v.bit_count() for v in vals)])
        for source, label in [("seen", "Tree"), ("unseen", "Naive Bayes")]:
            for rate, record in ds["curves"][source].items():
                gaps = [a - b for arm in ("oracle", "masked") for a, b in
                        zip(record[arm], record["no_tags"], strict=True)]
                lines.append(f"| {label} | {rate}% | " +
                             " | ".join(f"{x:+.3f}" if x else "0.000" for x in gaps) + " |")
        lines.append("")
    lines.extend(["## Unanswered questions", "",
                  "H1, H2 and H3 remain untested. The unseen-imputer curves above compare",
                  "screening classifiers. They cannot show transfer of a learned trust scorer.",
                  "The stopping rule prevented model development, selection-policy comparisons,",
                  "deployment sizing and sealed inference. There was no post-seal bug or rerun.", ""])
    return {"NEGATIVE_RESULTS.md": "\n".join(lines).encode(),
            "receipts/paired_counts.csv": output.getvalue().encode()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the two derived files")
    args = parser.parse_args()
    for name, contents in materialize(recount(), ROOT / "receipts").items():
        if args.write:
            (ROOT / name).write_bytes(contents)
        elif (ROOT / name).read_bytes() != contents:
            raise ValueError(f"Ledger mismatch at {name}")
        print(name, "rebuilt" if args.write else "matches")
