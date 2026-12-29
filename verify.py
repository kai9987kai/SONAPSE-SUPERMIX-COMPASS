"""Recount every curve from packed paired outcomes using Python alone."""
import hashlib
import json
from math import isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAMES = ("adult", "heart_disease", "online_shoppers", "wine_quality")


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def recount(folder=ROOT / "receipts"):
    doc = json.loads((folder / "headroom.json").read_bytes())
    src = json.loads((ROOT / "data_sources.json").read_bytes())
    for path, sha in doc["sha256"].items():
        data = (ROOT / path).read_bytes().replace(b"\r\n", b"\n")
        check(hashlib.sha256(data).hexdigest() == sha, f"Input drift: {path}")
    cfg = doc["config"]
    check(cfg["seeds"] == list(range(1101, 1111)) and cfg["rates_pct"] == [10, 30, 50] and
          cfg["families"] == ["seen", "unseen"] and cfg["budgets"] == [0, 1, 2, 4] and
          cfg["arms"] == ["no_tags", "oracle", "masked"] and
          cfg["primary"] == ["seen", 30, 0] and cfg["threshold_pp"] == 3 and
          set(doc["datasets"]) == set(NAMES), "Protocol mismatch")
    gaps, total = [], 0
    for name in NAMES:
        record = doc["datasets"][name]
        raw = (folder / f"{name}.bits").read_bytes()
        check(hashlib.sha256(raw).hexdigest() == record["bits_sha256"], f"Bitset drift: {name}")
        check(record["table_sha256"] == src["datasets"][name]["table_sha256"], "Source drift")
        n = record["split"]["eval"]["rows"]
        width = (n + 7) // 8
        check(record["correct_shape"] == [10, 2, 3, 4, 3, n] and len(raw) == 720 * width, "Shape mismatch")
        scores, offset, net = {}, 0, 0
        for i, seed in enumerate(cfg["seeds"]):
            for source in cfg["families"]:
                for rate in cfg["rates_pct"]:
                    for b in cfg["budgets"]:
                        terms = []
                        for arm in cfg["arms"]:
                            value = int.from_bytes(raw[offset:offset + width], "little")
                            check(value.bit_length() <= n, "Non-zero padding")
                            offset += width
                            key = source, str(rate), arm, b
                            scores[key] = scores.get(key, 0) + value.bit_count()
                            terms.append(value)
                            total += n
                        if [source, rate, b] == cfg["primary"]:
                            blind, oracle, _ = terms
                            win = (oracle & ~blind).bit_count()
                            loss = (blind & ~oracle).bit_count()
                            net += win - loss
                            check(record["paired"][i] == dict(seed=seed, oracle_only=win,
                                  blind_only=loss, tied=n-win-loss), "Pair mismatch")
        for (source, rate, arm, budget), hits in scores.items():
            point = record["curves"][source][rate][arm][cfg["budgets"].index(budget)]
            check(isclose(point, 100 * hits / (n * 10), abs_tol=1e-12, rel_tol=0), "Curve mismatch")
        gap = 100 * net / (n * 10)
        check(isclose(record["gap_pp"], gap, abs_tol=1e-12), "Gap mismatch")
        gaps.append(gap)
        print(f"{name}: {n:,} rows, {net:+d} net correct over ten seeds, {gap:+.4f} pp")
    macro = sum(gaps) / 4
    check(isclose(macro, doc["macro"]["gap_pp"], abs_tol=1e-12)
          and doc["macro"]["panels_at_least_3pp"] == sum(x >= 3 for x in gaps)
          and doc["macro"]["advance"] is (macro >= 3), "Gate mismatch")
    print(f"Verified {total:,} paired-arm outcomes across 288 accuracy points. Mean gap {macro:+.4f} pp.")
    return doc


if __name__ == "__main__":
    recount()
