"""Recompute OUTBOUND macro accuracies from frozen case predictions, without importing upstream code."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import mean
import gzip
import json
import subprocess

root = Path("sources/OUTBOUND")
rev = "9ca9427e2799584725f055c08c8dfe703bed9f8c"


def audit(suffix):
    base = root / ("v2" if suffix else "")
    sealed = base / "results/sealed"
    manifest = json.loads((sealed / f"SEALED_MANIFEST{suffix}.json").read_bytes())
    for name, expected in manifest["files"].items():
        if sha256((root / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"OUTBOUND upstream SHA mismatch: {name}")
    spec = json.loads((base / f"configs/protocol{suffix}.json").read_bytes())
    registry = json.loads((base / f"results/registry{suffix}.json").read_bytes())
    if suffix:
        regimes = dict.fromkeys(("online_shoppers", "wine_quality"), spec["primary_shifted_regimes"])
    else:
        regimes = dict.fromkeys(("C_adult", "C_heart_disease"), spec["family_c"]["primary_regimes"])
        regimes["B"] = spec["synthetic_task"]["family_b_primary_regimes"]
    arms = ("outbound" + suffix, "shuffled_typing", "abl_no_trust")
    count, right = Counter(), Counter()
    with gzip.open(sealed / "per_case_records.csv.gz", "rt", encoding="ascii") as stream:
        next(stream)
        for line_no, row in enumerate(stream, 1):
            ds, regime, budget, arm, seed, _, truth, pred, correct, *_ = row.split(",")
            if (truth == pred) != (correct == "1"):
                raise ValueError(f"incorrect label at {line_no}")
            if arm not in arms or regime not in regimes.get(ds, ()):
                continue
            target = spec["synthetic_task"]["family_b_budgets"][regime] if ds == "B" else 3
            if int(budget) == target:
                key = ds, regime, int(seed), arm
                count[key] += 1
                right[key] += truth == pred
    datasets = {}
    for ds, names in regimes.items():
        by_regime = {}
        for name in names:
            seeds = sorted({s for d, r, s, _ in count if d == ds and r == name})
            scores = {}
            for arm in arms:
                keys = [(ds, name, s, arm) for s in seeds]
                scores[arm] = 100 * mean(right[k] / count[k] for k in keys)
                assert all(count[k] == count[(*k[:3], arms[0])] for k in keys)
            by_regime[name] = dict(seeds=seeds, accuracy_pct=scores,
                                   n_per_arm=sum(count[k] for k in keys))
        avg = {arm: mean(r["accuracy_pct"][arm] for r in by_regime.values()) for arm in arms}
        datasets[ds] = dict(regimes=by_regime, macro_pct=avg,
                            typing_drop_pp=avg[arms[0]] - avg["shuffled_typing"],
                            no_trust_drop_pp=avg[arms[0]] - avg["abl_no_trust"])
    return dict(manifest=manifest, records_checked=line_no, published_verdict=registry["verdict"],
                datasets=datasets, aggregation="primary regimes, equal seeds within regime, B=3 for real tasks")


if __name__ == "__main__":
    assert subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() == rev
    out = dict(commit=rev, evidence="archived case predictions", v1=audit(""), v2=audit("_v2"))
    for result in [out["v1"], out["v2"]]:
        print(result["records_checked"], "records checked")
        for name, row in result["datasets"].items():
            print(name, row["macro_pct"], row["typing_drop_pp"])
    Path("receipts/outbound.json").write_bytes((json.dumps(out, indent=2, sort_keys=True) + "\n").encode())
