"""Phase 2 checks. All model fits and predictions use synthetic rows only."""
import hashlib
import unittest
from unittest.mock import patch

import numpy as np
from numpy.testing import assert_array_equal

import compass_data as data
import screen as s


class SplitTests(unittest.TestCase):
    def test_protocol_constants(self):
        self.assertEqual(s.SPLIT_KEY, 1729)
        self.assertEqual(s.SEEDS, tuple(range(1101, 1111)))
        self.assertEqual(s.RATES, (10, 30, 50))
        self.assertEqual(s.BUDGETS, (0, 1, 2, 4))
        self.assertEqual((s.THRESHOLD, s.DRAWS), (3.0, 4000))

    def test_duplicate_groups_are_indivisible_and_order_independent(self):
        raw = np.array([[str(i % 100), "x", "?"] for i in range(300)])
        parts, groups = s.partition("tiny", raw)
        slots = [int(hashlib.sha256(f"tiny\t1729\t{a}\tx\t?".encode()).hexdigest()[:16], 16)
                 % 100 for a in raw[:, 0]]
        expected = np.digitize(slots, [20, 80])
        assert_array_equal(np.sum(parts, axis=0), np.ones(len(raw)))
        assert_array_equal(np.argmax(parts, axis=0), expected)
        reversed_parts, reversed_groups = s.partition("tiny", raw[::-1])
        assert_array_equal(reversed_parts, np.asarray(parts)[:, ::-1])
        assert_array_equal(reversed_groups, groups[::-1])
        test_ids = raw[parts[-1], 0]
        assert_array_equal(groups[:, None] == groups, test_ids[:, None] == test_ids)

    def test_cached_development_split_sizes_without_fitting(self):
        expected = {
            "adult": (10081, 29109, 9652, 8240),
            "heart_disease": (185, 549, 186, 186),
            "online_shoppers": (2467, 7306, 2557, 2520),
            "wine_quality": (1283, 3913, 1301, 1080),
        }
        files = [*data.SOURCES["adult"]["files"],
                 *(spec["archive"]["filename"] for spec in data.SOURCES.values() if "archive" in spec)]
        if not all((data.CACHE / name).is_file() for name in files):
            self.skipTest("Run python compass_data.py first to enable the offline split check")
        with patch("urllib.request.urlopen", side_effect=AssertionError("No network in tests")):
            for name in data.NAMES:
                with self.subTest(name=name):
                    raw = data.load(name)[0]
                    parts, groups = s.partition(name, raw)
                    sizes = tuple(int(mask.sum()) for mask in parts)
                    self.assertEqual((*sizes, len(set(groups))), expected[name])
                    self.assertGreaterEqual(int((raw != "?").sum(axis=1).min()), max(s.BUDGETS))


class ScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = np.array([[str(i % 16), "a" if i % 3 else "b", "lo" if i % 16 < 8 else "hi",
                             "?" if i % 5 == 0 else "x", "constant", str(i % 2)] for i in range(96)])
        cls.codec = s.Codec(cls.raw, [0])
        cls.codes = cls.codec.encode(cls.raw)
        cls.imputers = s.Drafts(cls.codec, cls.codes)

    def test_codec_keeps_missing_unknown_and_hidden_distinct(self):
        fit = np.array([[str(i), "a"] for i in range(9)])
        codec = s.Codec(fit, [0])
        examples = np.array([["?", "?"], ["1", "new"], ["2", "a"], ["100", "new"]])
        codes = codec.encode(examples)
        assert_array_equal(codes, [[0, 0], [1, 1], [2, 2], [8, 1]])
        self.assertEqual(codec.tables[1], {"a": 2})
        codes[2, 1] = -1
        assert_array_equal(codec.indicators(codes).toarray().sum(axis=1), [2, 2, 1, 2])

    def test_schedules_share_rounding_and_keep_checks_independent(self):
        masks, order = s.schedules(self.codes, 1101, 0)
        again, repeated = s.schedules(self.codes, 1101, 0)
        assert_array_equal(order, repeated)
        eligible = self.codes != 0
        n = eligible.sum(axis=1)
        u = np.random.default_rng([1101, 0, 1]).random(len(n))
        q = np.random.default_rng([1101, 0, 2]).random(self.codes.shape)
        assert_array_equal(order, np.where(eligible, q, 2).argsort(axis=1).argsort(axis=1))
        previous = np.zeros_like(eligible)
        for rate in s.RATES:
            mask = masks[rate]
            assert_array_equal(mask, again[rate])
            self.assertFalse((mask & ~eligible).any())
            self.assertFalse((previous & ~mask).any())
            assert_array_equal(mask.sum(axis=1), np.floor(n * rate / 100 + u))
            previous = mask
        for seed, stream in [(1102, 0), (1101, 1)]:
            other, checks = s.schedules(self.codes, seed, stream)
            self.assertFalse(np.array_equal(masks[30], other[30]))
            self.assertFalse(np.array_equal(order, checks))
        with self.assertRaises(ValueError):
            s.schedules(self.codes[:, :3], 1101, 0)

    def test_both_imputers_hide_all_selected_truths(self):
        # These rows differ only at the two columns that must be imputed.
        rows = self.raw[[1, 13]]
        codes = self.codec.encode(rows)
        mask = np.zeros_like(codes, dtype=bool)
        mask[:, [0, 2]] = True
        assert_array_equal(codes[0, ~mask[0]], codes[1, ~mask[1]])
        for family in ("seen", "unseen"):
            dirty, predicted, stats = self.imputers.replace(rows, codes, mask, family)
            assert_array_equal(dirty[0], dirty[1])
            assert_array_equal(dirty[~mask], rows[~mask])
            assert_array_equal(self.codec.encode(dirty), predicted)
            self.assertEqual(stats["drafts"], 4)
            self.assertEqual(stats["raw_changed"], int((dirty != rows).sum()))
            self.assertEqual(stats["codes_changed"], int((predicted != codes).sum()))
        with self.assertRaises(ValueError):
            self.imputers.replace(self.raw, self.codes, self.codes == 0, "seen")

    def test_tree_imputers_never_chain_or_split_on_their_own_column(self):
        hidden = self.codes.copy()
        hidden[:, [0, 2]] = -1
        tree = self.imputers.trees[2]
        with patch.object(tree, "predict", wraps=tree.predict) as predict:
            self.imputers.predict(hidden, "seen")
            assert_array_equal(predict.call_args.args[0].toarray(),
                               self.codec.indicators(hidden).toarray())
        for j, tree in enumerate(self.imputers.trees):
            start = self.codec.offset[j]
            self.assertFalse(tree.feature_importances_[start:start + self.codec.widths[j]].any())

    def test_unseen_imputer_matches_smoothed_counts_on_visible_cells_only(self):
        hidden = self.codes[[1, 3, 7, 10, 11]].copy()
        hidden[:, [1, 2]] = -1
        predicted = self.imputers.predict(hidden, "unseen")
        for j in (1, 2):
            training = self.codes[self.codes[:, j] != 0]
            levels = np.unique(training[:, j])
            for i, row in enumerate(hidden):
                posterior = []
                for level in levels:
                    subset = training[training[:, j] == level]
                    score = (1 + len(subset)) / (len(training) + len(levels))
                    for k in np.flatnonzero(row >= 0):
                        count = int((subset[:, k] == row[k]).sum())
                        score *= (1 + count) / (len(subset) + self.codec.widths[k])
                    posterior.append(score)
                self.assertEqual(predicted[i, j], levels[np.argmax(posterior)])

    def test_exact_drafts_and_genuine_checks_still_consume_budget(self):
        mask = np.zeros(self.codes.shape, dtype=bool)
        mask[:, 4] = True
        order = np.tile([1, 2, 3, 5, 0, 4], (len(mask), 1))
        for family in ("seen", "unseen"):
            dirty, _, stats = self.imputers.replace(self.raw, self.codes, mask, family)
            self.assertEqual(stats["drafts"], len(mask))
            self.assertEqual((stats["raw_changed"], stats["codes_changed"]), (0, 0))
            for budget in s.BUDGETS:
                displayed, tags = s.verify(self.raw, dirty, mask, order, budget)
                assert_array_equal(displayed, self.raw)
                assert_array_equal(tags, mask if budget == 0 else np.zeros_like(mask))

    def test_verification_restores_only_the_prefix_and_protects_missing_values(self):
        masks, order = s.schedules(self.codes, 1101, 1)
        mask = masks[50]
        dirty = np.where(mask, "wrong", self.raw)
        for budget in s.BUDGETS:
            values, tags = s.verify(self.raw, dirty, mask, order, budget)
            checked = order < budget
            self.assertTrue((checked.sum(axis=1) == budget).all())
            self.assertFalse((checked & (self.raw == "?")).any())
            assert_array_equal(values[checked], self.raw[checked])
            assert_array_equal(values[~checked], dirty[~checked])
            assert_array_equal(tags, mask & ~checked)
        with self.assertRaises(ValueError):
            s.verify(self.raw, dirty, mask, np.tile([1, 2, 3, 0, 4, 5], (len(mask), 1)), 1)

    def test_blind_head_cannot_receive_provenance(self):
        tags = s.schedules(self.codes, 1101, 0)[0][30]
        with self.assertRaises(ValueError):
            s.design(self.codec, self.codes, "no_tags", tags)
        for arm in ("masked", "oracle"):
            with self.assertRaises(ValueError):
                s.design(self.codec, self.codes, arm)
        blind = s.design(self.codec, self.codes, "no_tags").toarray()
        masked = s.design(self.codec, self.codes, "masked", tags).toarray()
        oracle = s.design(self.codec, self.codes, "oracle", tags).toarray()
        assert_array_equal(oracle, np.hstack([blind, blind - masked]))
        assert_array_equal(masked.sum(axis=1), (~tags).sum(axis=1))
        y = (self.raw[:, 2] == "lo").astype(np.int8)
        models = s.fit_heads(self.codec, self.codes, tags, y)
        blind_id = s.ARMS.index("no_tags")
        a = s.classify(self.codec, models, self.codes, tags)
        b = s.classify(self.codec, models, self.codes, np.zeros_like(tags))
        assert_array_equal(a[blind_id], b[blind_id])


class BootstrapTests(unittest.TestCase):
    def test_crossed_draws_match_direct_row_expansion(self):
        # Unequal group sizes, noncontiguous copies and both signs in one group.
        groups = np.array([0, 1, 0, 2, 0])
        diff = np.array([[1, -1, 1, 0, -1], [0, 0, -1, 1, -1]])
        actual = s.paired_draws(diff, groups, seed=48100, draws=71)
        rng = np.random.default_rng(48100)
        expected = []
        for count in (64, 7):
            weights = rng.multinomial(2, [0.5, 0.5], size=count)
            ids = rng.integers(3, size=(count, 3))
            for multiplicity, selected in zip(weights, ids):
                seeds = np.repeat([0, 1], multiplicity)
                rows = np.concatenate([np.flatnonzero(groups == g) for g in selected])
                expected.append(100 * diff[seeds][:, rows].mean())
        np.testing.assert_allclose(actual, expected, atol=1e-12, rtol=0)
        assert_array_equal(actual, -s.paired_draws(-diff, groups, seed=48100, draws=71))
        with self.assertRaises(ValueError):
            s.paired_draws(diff, groups[:-1], seed=48100, draws=1)


if __name__ == "__main__":
    unittest.main()
