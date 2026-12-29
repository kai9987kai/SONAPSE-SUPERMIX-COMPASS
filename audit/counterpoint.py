"""Independent CPT1 inference on the published COUNTERPOINT panels (stdlib)."""
import gzip
import hashlib
import json
import subprocess
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources" / "COUNTERPOINT"
COMMIT = "5bcd742c8f2aef5173b2564b1329c70cfb350933"
SHIFTS = ("chain", "interrupt", "transfer")
WIDTH = 476


def decode(raw):
    # Header is CPT1, 18 states, 13 inputs, start state 0, no flags.
    if len(raw) != WIDTH or raw[:8] != b"CPT1\x12\x0d\x00\x00":
        raise ValueError("Invalid controller")
    transitions = list(zip(raw[8::2], raw[9::2]))
    if any(state >= 18 or action > 3 for state, action in transitions):
        raise ValueError("Invalid transition")
    return [transitions[i:i + 13] for i in range(0, 234, 13)]


def reference_trace(table, events):
    state = 0
    trace = []
    for event in events:
        state, action = table[state][event]
        trace.append((event, action))
    return trace


def passes(table, pair):
    for history in pair:
        state = 0
        for event, expected in history:
            state, action = table[state][event]
            if action != expected:
                return False
    return True


def replay(version):
    hashes = {}

    def read(name, expected=None):
        raw = (SOURCE / name).read_bytes()
        hashes[name] = hashlib.sha256(raw).hexdigest()
        if expected is not None and hashes[name] != expected:
            raise ValueError(f"Upstream digest mismatch for {name}")
        return raw

    folder = f"runs/{version}"
    freeze = json.loads(read(f"configs/freeze-{version}.json"))["files"]
    config = "configs/challenge-v2.json" if version == "v2" else "configs/frontier-v3.json"
    cfg = json.loads(read(config, freeze[config]))
    protocol = f"PROTOCOL-{version}.md"
    read(protocol, freeze[protocol])
    manifest = json.loads(read(f"{folder}/receipt.json"))["sha256"]

    def evidence(path):
        return read(f"{folder}/{path}", manifest[path])

    reference = decode(evidence("reference.cpt"))
    groups = json.loads(gzip.decompress(evidence("locked.json.gz")))
    primary = {name: [] for name in SHIFTS}
    for group in groups:
        if group["cell"] in primary:
            if len(group["words"]) != 2:
                raise ValueError("Expected paired histories")
            primary[group["cell"]].append(
                tuple(reference_trace(reference, word) for word in group["words"])
            )
    n = cfg["locked"]["n"]
    if any(len(rows) != n for rows in primary.values()) or cfg["primary"] != 16:
        raise ValueError("Population or budget changed")

    @lru_cache(maxsize=None)
    def score(raw):
        table = decode(raw)
        return {name: sum(passes(table, pair) for pair in rows)
                for name, rows in primary.items()}

    arms = ["targeted", "predictive"] + (["adaptive"] if version == "v2"
                                          else ["random", "weighted"])
    by_seed = {}
    for seed in cfg["seeds"]:
        if version == "v2":
            models = {arm: evidence(f"{seed}/16/{arm}.cpt") for arm in arms}
        else:
            # V3 serializes budget-major, then arm in frozen config order.
            bundle = evidence(f"{seed}/models.bin")
            size = WIDTH * len(cfg["arms"])
            offset = size * cfg["budgets"].index(16)
            if len(bundle) != len(cfg["budgets"]) * size:
                raise ValueError("Model bundle length mismatch")
            models = {}
            for arm in arms:
                start = offset + WIDTH * cfg["arms"].index(arm)
                models[arm] = bundle[start:start + WIDTH]
        by_seed[str(seed)] = {arm: score(model) for arm, model in models.items()}

    denominator = len(cfg["seeds"]) * len(SHIFTS) * n
    counts = {arm: [sum(row[arm].values()) for row in by_seed.values()] for arm in arms}
    totals = {arm: sum(seq) for arm, seq in counts.items()}
    rates = {arm: total / denominator for arm, total in totals.items()}
    contrasts = {}
    for arm in arms[1:]:
        differences = [x - y for x, y in zip(counts["targeted"], counts[arm])]
        contrasts[arm] = {
            "targeted_minus_control_pp": 100 * sum(differences) / denominator,
            "wins": sum(d > 0 for d in differences),
            "ties": differences.count(0),
            "losses": sum(d < 0 for d in differences),
        }
    return {
        "config": config, "primary_budget": cfg["primary"], "controller_bytes": WIDTH,
        "locked": cfg["locked"], "seeds": cfg["seeds"], "registered_gate": cfg["gate"],
        "targeted_meets_absolute_floor": rates["targeted"] >= cfg["gate"]["absolute"],
        "seed_pairs_per_arm": denominator, "complete_pairs": totals,
        "accuracy": rates, "contrasts": contrasts,
        "complete_by_seed_and_shift": by_seed, "sha256": hashes,
    }


def main():
    head = subprocess.check_output(["git", "-C", str(SOURCE), "rev-parse", "HEAD"],
                                   text=True).strip()
    if head != COMMIT:
        raise ValueError(f"Need COUNTERPOINT {COMMIT}, found {head}")
    result = {
        "commit": head, "source": "https://github.com/kai9987kai/SONAPSE-SUPERMIX-COUNTERPOINT",
        "evidence": "Independent inference from published learned bytes and locked histories. "
                    "All actions of both histories must match the supplied reference. No retraining.",
    }
    for version in ("v2", "v3"):
        result[version] = replay(version)
        print(version, result[version]["complete_pairs"], result[version]["accuracy"])
    expected = {"v2": (2742, 1560), "v3": (609929, 95556)}
    for version, expected_counts in expected.items():
        totals = result[version]["complete_pairs"]
        if (totals["targeted"], totals["predictive"]) != expected_counts:
            raise ValueError(f"{version} did not reproduce")
    path = ROOT / "receipts" / "counterpoint.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
