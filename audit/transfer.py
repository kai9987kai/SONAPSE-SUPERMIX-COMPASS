"""Recompute TRANSFER's clean split means from its pinned seed registry."""
import hashlib
import itertools
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources" / "TRANSFER"
COMMIT = "92dc0384c98627bc4270691b444c4caee59bd450"
SEEDS = [101, 202, 303, 404, 505]
SPLITS = ["sealed_test_id", "sealed_test_ood_layout", "sealed_test_ood_class"]
REGIMES = ["clean", "noise_5", "noise_10", "inverted_col", "delay_1"]
BASE, TRANSFER, NATIVE = "byte_matched_gru", "recon_transfer", "native_ceiling"
ARMS = [BASE, TRANSFER, NATIVE]


def main():
    head = subprocess.check_output(["git", "-C", str(SOURCE), "rev-parse", "HEAD"])
    if head.decode().strip() != COMMIT:
        raise ValueError(f"Expected TRANSFER at {COMMIT}")
    hashes = {}

    def read(path):
        # Use Git objects to avoid operating-system line ending differences.
        raw = subprocess.check_output(["git", "-C", str(SOURCE), "show", f"HEAD:{path}"])
        hashes[path] = hashlib.sha256(raw).hexdigest()
        return raw

    for path in ("README.md", "PREREGISTRATION.md", "VERDICT.md", "src/models.py",
                 "src/train_and_eval.py", "src/eval_utils.py", "src/generate_manifests.py",
                 "src/task_env.py"):
        read(path)
    manifests = {}
    for split, digest in json.loads(read("manifests/SHA256SUMS.json")).items():
        path = f"manifests/{split}.json"
        data = json.loads(read(path))
        if (hashes[path] != digest or split != data["name"]
                or len(data["episodes"]) != data["n"]):
            raise ValueError(f"Manifest mismatch in {path}")
        manifests[split] = {"seed": data["seed"], "episodes": data["n"]}

    rows = json.loads(read("results/sealed_results_registry.json"))
    successes = {}
    sizes = {}
    for row in rows:
        arm = row["arm"]
        if arm not in ARMS:
            continue
        split = row["split"]
        key = (split, row["regime"], arm, row["seed"])
        n = manifests[split]["episodes"]
        value = row["success"] * n
        if key in successes or not value.is_integer() or not 0 <= value <= n:
            raise ValueError(f"Invalid or duplicate result at {key}")
        successes[key] = int(value)
        if sizes.setdefault(arm, row["bytes"]) != row["bytes"]:
            raise ValueError(f"Varying byte count in {arm}")
    if set(successes) != set(itertools.product(SPLITS, REGIMES, ARMS, SEEDS)):
        raise ValueError("Unexpected split, regime, arm or seed coverage")

    results = {}
    for split in SPLITS:
        total = len(SEEDS) * manifests[split]["episodes"]
        results[split] = {}
        for regime in REGIMES:
            counts = {arm: [successes[split, regime, arm, s] for s in SEEDS] for arm in ARMS}
            rates = {arm: 100 * sum(c) / total for arm, c in counts.items()}
            results[split][regime] = {
                "successes_by_seed": counts,
                "success_pct": rates,
                "baseline_minus_transfer_pp": rates[BASE] - rates[TRANSFER],
                "retention_pct": 100 * sum(counts[TRANSFER]) / sum(counts[NATIVE]),
            }
        print(split, results[split]["clean"]["success_pct"])

    receipt = {
        "repository": "https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER",
        "commit": COMMIT,
        "sha256": hashes,
        "evidence": "Published per-seed registry reaggregation. No episode replay or retraining.",
        "config": {
            "seeds": SEEDS,
            "manifests": manifests,
            "headline_regime": "clean",
            "retention": "100 * total recon_transfer successes / total native_ceiling successes",
            "ood_minimum_pct": 70,
            "max_steps": 24,
            "baseline_implementation": "Elman tanh recurrent head despite the arm name",
            "estimated_bytes_from_registry": sizes,
            "quoted_bytes_from_readme": {BASE: 5292, TRANSFER: 5916, NATIVE: 5292},
        },
        "registry_rows": len(rows),
        "audited_rows": len(successes),
        "results": results,
        "baseline_wins_all_clean_split_means": all(
            r["clean"]["baseline_minus_transfer_pp"] > 0 for r in results.values()
        ),
        "both_clean_ood_retention_minima_met": all(
            results[s]["clean"]["retention_pct"] >= 70 for s in SPLITS[1:]
        ),
    }
    dest = ROOT / "receipts" / "transfer.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes((json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode())


if __name__ == "__main__":
    main()
