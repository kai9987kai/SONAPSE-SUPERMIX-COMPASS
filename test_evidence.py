"""Check published evidence without fitting or importing either imputer or the scoring code."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import unittest

import numpy as np

from compass_data import load, NAMES
from ledger import materialize

ROOT = Path(__file__).resolve().parent
FOLDER = ROOT / "receipts"


def direct_intervals(d, groups, seed):
    """Independently count selections per group and reweight the original rows."""
    labels = {g: i for i, g in enumerate(sorted(set(groups)))}
    group_index = np.array([labels[g] for g in groups])
    n = len(labels)
    rng = np.random.default_rng(seed)
    totals = []
    for _ in range(4000 // 64 + 1):
        size = min(64, 4000 - len(totals))
        weights = rng.multinomial(10, [0.1] * 10, size=size)
        sets = rng.integers(n, size=(size, n))
        for counts, selected in zip(weights, sets):
            # Each occurrence of a group contributes every one of its rows.
            freq = np.bincount(selected, minlength=n)[group_index]
            net = counts @ (d @ freq)
            totals.append(100 * net / (10 * freq.sum()))
    return np.asarray(totals)


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((FOLDER / "headroom.json").read_bytes())

    def test_split_and_paired_intervals(self):
        panels = []
        for index, name in enumerate(NAMES):
            ds = self.report["datasets"][name]
            x, y, _, _ = load(name)
            groups = [sha256(f"{name}\t1729\t".encode() + "\t".join(row).encode()).digest()
                      for row in x.tolist()]
            buckets = np.array([int.from_bytes(g[:8], "big") % 100 for g in groups])
            for stage, start, end in [("imputer", 0, 20), ("fit", 20, 80), ("eval", 80, 100)]:
                ids = np.flatnonzero((buckets >= start) & (buckets < end))
                split = ds["split"][stage]
                self.assertEqual(len(ids), split["rows"])
                self.assertEqual(int(y[ids].sum()), split["positives"])
                self.assertEqual(sha256(ids.astype("<i8").tobytes()).hexdigest(), split["indices_sha256"])
            eval_groups = [groups[i] for i in ids]
            self.assertEqual(len(set(eval_groups)), ds["eval_groups"])
            raw = np.frombuffer((FOLDER / f"{name}.bits").read_bytes(), dtype=np.uint8)
            stacked = raw.reshape(10, 2, 3, 4, 3, -1)
            # With identical masks and checks, suppressing all drafts should make
            # these predictions identical regardless of the imputer's guesses.
            np.testing.assert_array_equal(stacked[:, 0, :, :, 2], stacked[:, 1, :, :, 2])
            primary = np.unpackbits(stacked[:, 0, 1, 0], axis=-1, count=len(ids), bitorder="little")
            difference = primary[:, 1].astype(np.int64) - primary[:, 0]
            self.assertEqual(ds["bootstrap_seed"], 48100 + index)
            draws = direct_intervals(difference, eval_groups, 48100 + index)
            np.testing.assert_allclose(np.quantile(draws, [0.025, 0.975]), ds["ci_pp"], rtol=0, atol=1e-12)
            panels.append(draws)
        ci = np.quantile(np.mean(panels, axis=0), [0.025, 0.975])
        np.testing.assert_allclose(ci, self.report["macro"]["ci_pp"], rtol=0, atol=1e-12)

    def test_corruption_counts(self):
        for ds in self.report["datasets"].values():
            for rates in ds["corruption"].values():
                for seen in ("fit", "seen", "unseen"):
                    seq = [rates[r][seen] for r in ("10", "30", "50")]
                    self.assertEqual(len({d["eligible"] for d in seq}), 1)
                    self.assertTrue(seq[0]["drafts"] < seq[1]["drafts"] < seq[2]["drafts"])
                    for row in seq:
                        self.assertTrue(0 <= row["codes_changed"] <= row["raw_changed"]
                                        <= row["drafts"] <= row["eligible"])
                for rate in rates.values():
                    for field in ("eligible", "drafts"):
                        self.assertEqual(rate["seen"][field], rate["unseen"][field])

    def test_ledger_counts(self):
        for name, contents in materialize(self.report, FOLDER).items():
            self.assertEqual((ROOT / name).read_bytes(), contents, name)
        with (FOLDER / "paired_counts.csv").open(encoding="utf-8") as stream:
            records = list(csv.DictReader(stream))
        self.assertEqual(len(records), 960)
        keys = set()
        for r in records:
            keys.add(tuple(r[k] for k in ("dataset", "seed", "generator", "rate_pct", "budget")))
            for arm in ("oracle", "masked"):
                self.assertEqual(int(r[f"{arm}_correct"]) - int(r["blind_correct"]),
                                 int(r[f"{arm}_only_vs_blind"]) - int(r[f"blind_only_vs_{arm}"]))
        self.assertEqual(len(keys), len(records))


if __name__ == "__main__":
    unittest.main()
