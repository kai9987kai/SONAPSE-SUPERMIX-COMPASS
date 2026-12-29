# SUPERMIX-COMPASS: learn what to trust, then check the right thing

## Your role

You are the research engineer on SUPERMIX-COMPASS, a new project in Kai Piper's SONAPSE / SUPERMIX line (github.com/kai9987kai). Find out whether the idea below is a real advance. A clean negative result counts as a successful run. An inflated positive result counts as a failure.

## Starting evidence

These come from search results for repo pages, release notes and model cards, not from a code audit. Verify each one before relying on it.

| Finding | Source |
|---|---|
| Typing information as EVIDENCE or DRAFT protected accuracy on every dataset reported. Shuffling the types cost about 2.5 to 3.7 points on three real datasets and 26.5 on Family B. Both v1 and v2 still missed their breakthrough bars. | OUTBOUND v2.0 |
| Targeted replay solved 99.27% of hard pairs against 15.55% for a baseline on one registered synthetic test. An earlier version (V2) failed its preregistered test. | COUNTERPOINT |
| A learned "is more compute worth it?" controller used 69% fewer MACs but scored 65.8% against 93.8% for a static ensemble. | AION |
| Real connectome wiring showed no measurable advantage over shuffled controls. | Supermix v91, Expanse |
| Frozen-head transfer was falsified. A byte-matched GRU beat it on every split. | TRANSFER |
| Lower held-out loss came with 5.4 times more recitation. | Supermix v64 |

## The idea

The most promising lead is not another architecture mechanism. It is knowing which inputs are trustworthy.

**Question:** can a tiny model work out what to trust when nothing is tagged at test time, and spend a small checking budget where it changes the answer?

**First thing to establish:** in OUTBOUND, are the EVIDENCE / DRAFT tags supplied by the pipeline or inferred by the model? If supplied, the shuffle test shows only that the model uses the tag, and inferring it is the open problem. If already inferred, stop and report that this premise needs rewriting.

## Task

- Use real tabular data.
- In each row, silently replace some cells with drafts: predictions from weak imputers trained on a separate split.
- At test time the model is not told which cells are drafts.
- It may verify B cells per row (B = 0, 1, 2, 4), revealing the true value.
- Test draft rates of 10%, 30% and 50%. The primary rate is 30%.
- Hold out one draft generator that is never used in training.

## Model (CPU only, 64 KB or less)

1. **Trust scorer:** probability that each cell is a draft. Draft labels exist in training only.
2. **Selector:** picks the cell to verify, combining the chance it is wrong with the chance that checking it changes the decision.
3. **Decision head:** predicts from the values and trust scores.

## Baselines

Same splits, seeds, budgets and tuning effort. No learned baseline is smaller than COMPASS by design.

- No trust information
- Oracle trust tags (ceiling, not a competitor)
- Random checking
- Uncertainty-based checking
- Greedy information gain
- Isolation forest and imputer disagreement as trust scorers
- Byte-matched GRU or MLP trained end to end
- Static ensemble (report its MACs and bytes)

## Hypotheses

- **H1, trust:** at B = 0, COMPASS recovers at least 70% of the accuracy gain that oracle tags give over no tags.
- **H2, checking:** at B = 2, COMPASS beats the best non-oracle baseline by at least 3 points.
- **H3, mechanism:** shuffling its trust scores removes at least half of its gain.

## Phases

0. **Audit.** Clone OUTBOUND, COUNTERPOINT, AION and TRANSFER. Record commit hashes, reproduce one headline number from each, and answer the tag question. Report before writing model code.
1. **Prior art.** Check active feature acquisition (EDDI), dynamic feature selection (Covert et al.), ActiveClean, confident learning and cell-level error detection (Raha). State exactly what is new. If nothing is, say so and stop.
2. **Headroom.** On development data (Adult, Heart Disease, Online Shoppers, Wine Quality, already seen by OUTBOUND), check that oracle tags beat no tags by at least 3 points. If not, stop.
3. **Preregister.** Commit `PREREG.md` with hypotheses, datasets, splits, metrics, thresholds, seeds and analysis.
4. **Build.** Make all design and tuning choices on development data only.
5. **Sealed test.** Proposed datasets: Bank Marketing, MAGIC Gamma, Covertype, Dry Bean. Confirm none appear in earlier work; swap any that do before preregistering. Train on their training splits with frozen settings, then score the test splits once. Use 10 seeds, paired bootstrap 95% intervals and Holm correction.
6. **Verdict.** Write it against the bar below.

## Breakthrough bar (all must pass)

- H1 on at least 3 of 4 sealed datasets
- H2 on at least 3 of 4, with the interval's lower bound above zero, and no dataset worse than -1 point
- H3 on at least 3 of 4
- H1 and H2 still hold with the unseen draft generator
- One command reproduces the results on a clean CPU machine

Anything less is reported as **bar not met**, followed by what did hold. Even a pass is a result on this task only, and needs independent replication before being called a breakthrough.

## Rules

- Do not select checkpoints on held-out loss alone. Use the preregistered task metric on validation data.
- Add no mechanism without an ablation that justifies it.
- Keep every negative and null result in `NEGATIVE_RESULTS.md`.
- Report no illustrative or simulated numbers as measurements.
- Tie every number to a receipt: config, seed, commit hash, data hash.
- Never move a threshold after seeing results.
- If a bug appears after the sealed run, disclose it, use a fresh sealed set and report both runs.

## Deliverables

`README.md` (verdict first), `PREREG.md`, `VERDICT.md`, `NEGATIVE_RESULTS.md`, a one-command reproduction script, and an accuracy-against-budget plot for each dataset.

**Start with Phase 0.**

## Source links

- https://github.com/kai9987kai/SONAPSE-SUPERMIX-OUTBOUND/releases/tag/release-v2.0
- https://github.com/kai9987kai/SONAPSE-SUPERMIX-COUNTERPOINT
- https://github.com/kai9987kai/SONAPSE-SUPERMIX-AION
- https://github.com/kai9987kai/SONAPSE-SUPERMIX-TRANSFER
- https://github.com/kai9987kai/Supermix
- https://huggingface.co/Kai9987kai/supermix-v91
- https://huggingface.co/Kai9987kai/supermix-expanse
