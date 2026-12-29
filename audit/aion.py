"""Reconstruct AION pilot success and modeled MACs without executing upstream code."""

import hashlib
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources" / "AION"
REVISION = "597c9daec944cf2bd0b48355bc81cc34de7a48e0"
PILOT = "evidence/E01_metacontrol_pilot.json"
CONFIG = "configs/pilot.json"
CORE = "src/aion/core/metacontroller.py"
LEARNED = "AION_LearnedValue"
STATIC = "B3_StaticEnsemble"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def reconstruct(system, row, costs, forced):
    # Each pilot seed has 256 episodes. Four decimal places distinguish all
    # possible integer success counts. Check uniqueness rather than guessing.
    n = row["episodes"]
    wins = [k for k in range(n + 1) if round(k / n, 4) == row["success_rate"]]
    check(len(wins) == 1, "Cannot infer a unique number of successes")
    counts = row["intervention_counts"]
    arm_macs = sum(costs[key] * count for key, count in counts.items())
    # AionBaseTrunk and InterventionValueNetwork default shapes in the pinned source.
    trunk = 3 * 44 * (64 + 44) + 44 * 5
    controller = 18 * 32 + 32 * 16 * 3
    logged_meta = row["metacontroller_macs_per_episode"]
    if system == STATIC:
        check(set(counts) == forced and len(set(counts.values())) == 1, "B3 arm mismatch")
        steps = next(iter(counts.values()))
        calls = 0
    else:
        # One value-net call per non-fallback step. Equal calls and steps is
        # checked below against the total, not guaranteed for arbitrary budgets.
        calls = steps = round(logged_meta * n / controller)
        check(steps <= sum(counts.values()) <= 2 * steps, "Unexpected tree depth")
    check(round(calls * controller / n, 1) == logged_meta, "Controller mismatch")
    total = steps * trunk + calls * controller + arm_macs
    check(round(total / n, 1) == row["mean_macs_per_episode"], "MAC total mismatch")
    return dict(wins=wins[0], episodes=n, steps=steps, intervention_macs=arm_macs,
                trunk_macs=steps * trunk, controller_macs=calls * controller, total_macs=total)


def main():
    commit = subprocess.check_output(["git", "-C", str(SOURCE), "rev-parse", "HEAD"],
                                     text=True).strip()
    check(commit == REVISION, "AION revision mismatch")
    paths = [PILOT, CONFIG, CORE, "src/aion/datasets/envs.py", "src/aion/nexus/resources.py",
             "experiments/e01_metacontrol.py", "baselines/e01_baselines.py", "SHA256SUMS"]
    data = {p: (SOURCE / p).read_bytes() for p in paths}
    hashes = {p: hashlib.sha256(raw).hexdigest() for p, raw in data.items()}
    for path, raw in data.items():
        original = subprocess.check_output(["git", "-C", str(SOURCE), "show", f"HEAD:{path}"])
        check(raw == original, f"AION checkout changed at {path}. Use core.autocrlf=false.")
    for path in (PILOT, CONFIG):
        check(f"{hashes[path]}  {path}" in data["SHA256SUMS"].decode().splitlines(),
              f"Published hash mismatch for {path}")
    cfg = json.loads(data[CONFIG])
    report = json.loads(data[PILOT])
    check(report["profile"] == cfg["profile"] == "pilot", "Wrong profile")
    check([r["seed"] for r in report["seed_runs"]] == report["seeds"] == cfg["seeds"],
          "Seed mismatch")
    table = re.findall(r'InterventionSpec\(\d+, "(\w+)", (\d+)', data[CORE].decode())
    costs = {name: int(cost) for name, cost in table}
    check(len(costs) == 16, "Unexpected intervention catalog")
    forced = {table[i][0] for i in (2, 3, 4, 5, 6, 8, 11, 10)}
    systems = {}
    for name in (LEARNED, STATIC):
        seeds = {}
        for run in report["seed_runs"]:
            row = run["systems"][name]["mixed_corruption"]
            check(row["episodes"] == cfg["test_episodes"], "Wrong episode count")
            seeds[str(run["seed"])] = reconstruct(name, row, costs, forced)
        episodes = sum(r["episodes"] for r in seeds.values())
        wins = sum(r["wins"] for r in seeds.values())
        macs = sum(r["total_macs"] for r in seeds.values()) / episodes
        systems[name] = dict(by_seed=seeds, episodes=episodes, wins=wins,
                             success=wins / episodes, mean_macs_per_episode=macs)
    a, b = systems[LEARNED], systems[STATIC]
    savings = 100 * (1 - a["mean_macs_per_episode"] / b["mean_macs_per_episode"])
    delta = 100 * (a["wins"] - b["wins"]) / a["episodes"]
    paired = report["paired_statistical_tests"][f"{LEARNED}_vs_{STATIC}"]
    check((a["success"], b["success"]) == (paired["mean_a"], paired["mean_b"]),
          "Success reconstruction differs from the published paired means")
    check(round(savings, 2) == report["compute_savings_vs_static_ensemble_pct"],
          "Reconstructed savings differ from published savings")
    receipt = dict(
        repository="https://github.com/kai9987kai/SONAPSE-SUPERMIX-AION", commit=commit,
        input_sha256=hashes, config=cfg, experiment="E01", regime="mixed_corruption",
        test_environment_seeds={"first": 2_000_000, "count": cfg["test_episodes"],
                                "stride": 1, "shared_across_training_seeds": True},
        evidence_level="Arithmetic reconstruction from per-seed summaries and intervention counts",
        limits="No retraining, episode-level replay, hardware measurement or matched-success saving.",
        systems=systems, learned_minus_static_pp=delta, modeled_mac_savings_pct=savings,
    )
    output = ROOT / "receipts" / "aion.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n",
                      encoding="utf-8", newline="\n")
    print(f"AION E01 learned {a['success']:.6%} vs static {b['success']:.6%}, "
          f"{savings:.2f}% fewer modeled MACs")


if __name__ == "__main__":
    main()
