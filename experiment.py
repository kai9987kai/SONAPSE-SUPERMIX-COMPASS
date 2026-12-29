"""Run the frozen development screen. Never opens a confirmation dataset."""
import os
for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "BLIS_NUM_THREADS"):
    os.environ[variable] = "1"

from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from compass_data import NAMES, SOURCES, load
from screen import (ARMS, BUDGETS, DRAWS, RATES, SEEDS, SPLIT_KEY, THRESHOLD, Codec, Drafts,
                    classify, fit_heads, paired_draws, partition, schedules, verify)

ROOT = Path(__file__).resolve().parent
FREEZE = "352d3f29182e57ed92dee80973dc449301ec309f"
FAMILIES = ("seen", "unseen")


def digest(data):
    return sha256(data).hexdigest()


def interval(samples):
    return np.percentile(samples, [2.5, 97.5]).tolist()


def fingerprint():
    files = ["PREREG.md", "compass_data.py", "data_sources.json", "screen.py",
             "experiment.py", "requirements.txt"]
    return {p: digest((ROOT / p).read_bytes().replace(b"\r\n", b"\n")) for p in files}


def panel(name, folder):
    raw, y, features, numeric = load(name)
    (imp, fit, ev), groups = partition(name, raw)
    codec = Codec(raw[imp], numeric)
    x = codec.encode(raw)
    generators = Drafts(codec, x[imp])
    clean_fit, clean_eval, zfit, zeval = raw[fit], raw[ev], x[fit], x[ev]
    pred = np.empty((len(SEEDS), len(FAMILIES), len(RATES), len(BUDGETS), len(ARMS),
                     int(ev.sum())), dtype=np.int8)
    details = {}
    for i, seed in enumerate(SEEDS):
        train_masks, _ = schedules(zfit, seed, 0)
        eval_masks, order = schedules(zeval, seed, 1)
        details[str(seed)] = {}
        for r, rate in enumerate(RATES):
            mask = train_masks[rate]
            _, train, counts = generators.replace(clean_fit, zfit, mask, "seen")
            models = fit_heads(codec, train, mask, y[fit])
            stats = {"fit": counts}
            for f, family in enumerate(FAMILIES):
                mask = eval_masks[rate]
                dirty, _, stats[family] = generators.replace(clean_eval, zeval, mask, family)
                for b, budget in enumerate(BUDGETS):
                    displayed, tags = verify(clean_eval, dirty, mask, order, budget)
                    pred[i, f, r, b] = classify(codec, models, codec.encode(displayed), tags)
            details[str(seed)][str(rate)] = stats
        print(f"{name}: {i+1}/{len(SEEDS)} seeds", flush=True)

    # Each bit is the correctness of one decision. No raw rows or patient labels saved.
    correct = pred == y[ev]
    bits = np.packbits(correct, axis=-1, bitorder="little").tobytes()
    (folder / f"{name}.bits").write_bytes(bits)
    curves = {}
    for f, family in enumerate(FAMILIES):
        curves[family] = {}
        for r, rate in enumerate(RATES):
            acc = 100 * correct[:, f, r].mean(axis=(0, -1))
            curves[family][str(rate)] = {a: acc[:, k].tolist() for k, a in enumerate(ARMS)}
    primary = correct[:, FAMILIES.index("seen"), RATES.index(30), BUDGETS.index(0)]
    diffs = primary[:, ARMS.index("oracle")].astype(int) - primary[:, ARMS.index("no_tags")]
    bootstrap_seed = 48100 + NAMES.index(name)
    draws = paired_draws(diffs, groups, bootstrap_seed)
    row = {
        "table_sha256": SOURCES[name]["table_sha256"], "features": features,
        "split": {k: {"rows": int(m.sum()), "positives": int(y[m].sum()),
                      "indices_sha256": digest(np.flatnonzero(m).astype("<i8").tobytes())}
                  for k, m in zip(("imputer", "fit", "eval"), (imp, fit, ev))},
        "eval_groups": int(groups.max() + 1), "encoded_width": codec.size,
        "bootstrap_seed": bootstrap_seed, "correct_shape": list(correct.shape),
        "bits_sha256": digest(bits), "corruption": details, "curves": curves,
        "gap_pp": 100 * float(diffs.mean()), "ci_pp": interval(draws),
        "paired": [{"seed": s, "oracle_only": int((d == 1).sum()), "blind_only": int((d == -1).sum()),
                    "tied": int((d == 0).sum())} for s, d in zip(SEEDS, diffs)],
    }
    return row, draws


def run(folder, revision):
    folder.mkdir(parents=True, exist_ok=True)
    report = {"freeze": FREEZE, "run_commit": revision, "sha256": fingerprint(),
              "config": {"split_key": SPLIT_KEY, "seeds": list(SEEDS), "families": list(FAMILIES),
                         "rates_pct": list(RATES), "budgets": list(BUDGETS), "arms": list(ARMS),
                         "primary": ["seen", 30, 0], "bootstrap_draws": DRAWS,
                         "threshold_pp": THRESHOLD, "bits": "seed,family,rate,budget,arm,row; little, padded by row axis"},
              "datasets": {}}
    draws = []
    with ProcessPoolExecutor(max_workers=min(3, os.cpu_count() or 1)) as pool:
        jobs = {name: pool.submit(panel, name, folder) for name in NAMES}
        for name, job in jobs.items():
            row, samples = job.result()
            draws.append(samples)
            report["datasets"][name] = row
    gaps = [row["gap_pp"] for row in report["datasets"].values()]
    macro = float(np.mean(gaps))
    report["macro"] = {"gap_pp": macro, "ci_pp": interval(np.mean(draws, axis=0)),
                       "panels_at_least_3pp": sum(d >= THRESHOLD for d in gaps),
                       "advance": macro >= THRESHOLD}
    print(report["macro"])
    (folder / "headroom.json").write_bytes((json.dumps(report, indent=2, allow_nan=False) + "\n").encode())
    return report


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) == 2 else ROOT / "work" / "new"
    if (output / "headroom.json").exists():
        raise SystemExit("Use a new results directory to avoid overwriting an earlier run.")
    files = list(fingerprint())
    subprocess.run(["git", "diff", "--exit-code", "HEAD", "--", *files], cwd=ROOT, check=True)
    subprocess.run(["git", "ls-files", "--error-unmatch", *files], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    run(output, commit)
