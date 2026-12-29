"""Development only. Is there enough benefit from knowing which cells are drafts?"""
from hashlib import sha256
import warnings

import numpy as np
from scipy import sparse
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier

SPLIT_KEY = 1729
RATES = (10, 30, 50)
BUDGETS = (0, 1, 2, 4)
SEEDS = tuple(range(1101, 1111))
ARMS = ("no_tags", "oracle", "masked")
DRAWS = 4000
THRESHOLD = 3.0


def partition(name, raw):
    """Identical feature rows always go together, whatever their labels."""
    keys = [sha256(("\t".join([name, str(SPLIT_KEY), *row])).encode()).digest()
            for row in raw.tolist()]
    slot = np.array([int.from_bytes(k[:8], "big") % 100 for k in keys])
    parts = (slot < 20, (slot >= 20) & (slot < 80), slot >= 80)
    _, groups = np.unique(np.asarray(keys, dtype="V32")[parts[2]], return_inverse=True)
    return parts, groups.reshape(-1)


class Codec:
    """Learn a vocabulary and a raw representative for each supported code."""
    def __init__(self, fit, numeric):
        self.tables, self.representatives, widths = [], [], []
        for j, col in enumerate(fit.T):
            known = col[col != "?"]
            if not len(known):
                raise ValueError(f"No imputer data for column {j}")
            if j in numeric:
                values = known.astype(float)
                edges = np.unique(np.quantile(values, np.arange(1, 8) / 8))
                edges = edges[edges < values.max()]
                table = edges.tolist()
                codes = 1 + np.searchsorted(edges, values)
                width = len(edges) + 2
                reps = np.full(width, "?", dtype=fit.dtype)
                for code in np.unique(codes):
                    sample = known[codes == code]
                    reps[code] = sample[np.argsort(sample.astype(float))[len(sample) // 2]]
            else:
                # 0 denotes a natural missing value. 1 is an unseen category.
                table = {v: i + 2 for i, v in enumerate(sorted(set(known.tolist())))}
                width = 2 + len(table)
                reps = np.array(["?", "?", *table], dtype=fit.dtype)
            self.tables.append(table)
            self.representatives.append(reps)
            widths.append(width)
        self.widths = widths
        self.offset = np.cumsum([0, *widths[:-1]], dtype=np.int32)
        self.size = sum(widths)

    def encode(self, raw):
        codes = np.zeros(raw.shape, dtype=np.int32)
        for j, table in enumerate(self.tables):
            use = raw[:, j] != "?"
            values = raw[use, j]
            if isinstance(table, list):
                codes[use, j] = 1 + np.searchsorted(table, values.astype(float))
            else:
                codes[use, j] = [table.get(v, 1) for v in values]
        return codes

    def indicators(self, codes):
        # -1 is hidden, distinct from recorded natural missingness.
        rows, cols = np.nonzero(codes >= 0)
        return sparse.csr_matrix((np.ones(len(rows)), (rows, codes[rows, cols] + self.offset[cols])),
                                 shape=(len(codes), self.size))


class Drafts:
    """Two independently fitted imputer families with no access to labels."""
    def __init__(self, codec, fit):
        self.codec = codec
        self.trees, self.bayes = [], []
        for j, col in enumerate(fit.T):
            obs = col != 0
            inputs = fit[obs].copy()
            inputs[:, j] = -1
            target = col[obs]
            tree = DecisionTreeClassifier(max_depth=2, min_samples_leaf=10, random_state=SPLIT_KEY + j)
            tree.fit(codec.indicators(inputs), target)
            self.trees.append(tree)
            levels, inv, n = np.unique(target, return_inverse=True, return_counts=True)
            # One log-likelihood vector per observed predictor code and target class.
            weights = np.zeros((codec.size + 1, len(levels)))
            for k, width in enumerate(codec.widths):
                if k == j:
                    continue
                counts = np.ones((width, len(levels)))
                np.add.at(counts, (inputs[:, k], inv.reshape(-1)), 1)
                start = codec.offset[k]
                weights[start:start + width] = np.log(counts / counts.sum(axis=0))
            self.bayes.append((levels, np.log((n + 1) / (n.sum() + len(n))), weights))

    def predict(self, hidden, family):
        """Receives only the visible entries. No chained predictions."""
        result = hidden.copy()
        if family == "seen":
            matrix = self.codec.indicators(hidden)
        elif family == "unseen":
            ids = np.where(hidden < 0, self.codec.size, hidden + self.codec.offset)
        else:
            raise ValueError(family)
        for j in range(hidden.shape[1]):
            m = hidden[:, j] < 0
            if not m.any():
                continue
            if family == "seen":
                pred = self.trees[j].predict(matrix[m])
            else:
                levels, prior, weights = self.bayes[j]
                pred = levels[(prior + weights[ids[m]].sum(axis=1)).argmax(axis=1)]
            result[m, j] = pred
        return result

    def replace(self, raw, codes, mask, family):
        """Materialize actual replacements before classification, including exact guesses."""
        if (mask & (codes == 0)).any():
            raise ValueError("Draft of an originally missing cell")
        result = self.predict(np.where(mask, -1, codes), family)
        dirty = raw.copy()
        for j, reps in enumerate(self.codec.representatives):
            m = mask[:, j]
            dirty[m, j] = reps[result[m, j]]
        if not np.array_equal(self.codec.encode(dirty), result):
            raise ValueError("Inconsistent representative")
        stats = {"drafts": int(mask.sum()), "eligible": int((codes != 0).sum()),
                 "raw_changed": int((raw != dirty).sum()), "codes_changed": int((codes != result).sum())}
        return dirty, result, stats


def schedules(codes, seed, stream):
    """Independent mask selection, rounding and query streams, paired across rates."""
    rngs = [np.random.default_rng([seed, stream, k]) for k in range(3)]
    eligible = codes != 0
    n = eligible.sum(axis=1)
    if n.min() < max(BUDGETS):
        raise ValueError("Cannot spend the largest checking budget on all rows")

    def ranks(rng):
        return np.argsort(np.argsort(np.where(eligible, rng.random(codes.shape), 2), axis=1), axis=1)

    draft_order = ranks(rngs[0])
    u = rngs[1].random(len(codes))
    masks = {r: draft_order < np.floor(n * r / 100 + u)[:, None] for r in RATES}
    return masks, ranks(rngs[2])


def verify(raw, dirty, mask, order, budget):
    """The evaluator owns originals. A verification consumes one unit even on a hit."""
    checks = order < budget
    if (checks & (raw == "?")).any() or not np.all(checks.sum(axis=1) == budget):
        raise ValueError("Invalid check schedule")
    return np.where(checks, raw, dirty), mask & ~checks


def design(codec, codes, arm, tags=None):
    if arm == "no_tags":
        if tags is not None:
            raise ValueError("Blind head cannot receive tags")
        return codec.indicators(codes)
    if tags is None or tags.shape != codes.shape:
        raise ValueError("Missing tags")
    if arm == "masked":
        return codec.indicators(np.where(tags, -1, codes))
    if arm == "oracle":
        return sparse.hstack([codec.indicators(codes),
                              codec.indicators(np.where(tags, codes, -1))], format="csr")
    raise ValueError(arm)


def fit_heads(codec, codes, tags, y):
    models = {}
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        for arm in ARMS:
            matrix = design(codec, codes, arm, None if arm == "no_tags" else tags)
            models[arm] = LogisticRegression(C=1, solver="lbfgs", tol=1e-8, max_iter=1000).fit(matrix, y)
    return models


def classify(codec, models, codes, tags):
    return np.stack([models[arm].predict(design(codec, codes, arm, None if arm == "no_tags" else tags))
                     for arm in ARMS])


def paired_draws(differences, groups, seed, draws=DRAWS):
    """Resample seed axes and whole feature groups, avoiding row-level pseudoreplication."""
    seeds, rows = differences.shape
    sizes = np.bincount(groups)
    if rows != sizes.sum():
        raise ValueError("Group size mismatch")
    totals = np.stack([np.bincount(groups, weights=d) for d in differences])
    rng = np.random.default_rng(seed)
    out = np.empty(draws)
    for begin in range(0, draws, 64):
        width = min(draws - begin, 64)
        sw = rng.multinomial(seeds, np.full(seeds, 1 / seeds), size=width)
        ids = rng.integers(len(sizes), size=(width, len(sizes)))
        scores = np.take_along_axis(sw @ totals, ids, axis=1)
        out[begin:begin + width] = 100 * scores.sum(axis=1) / (seeds * sizes[ids].sum(axis=1))
    return out
