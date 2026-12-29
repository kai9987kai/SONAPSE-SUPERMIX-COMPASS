# Phase 0 · Do we know where the tags come from?

**The OUTBOUND simulator supplies the provenance bit.** This clears the premise gate. The question of predicting that bit when it is hidden survives the audit. None of the headline numbers below demonstrates that ability.

## Follow one observation

In the [release-v2.0 checkout](https://github.com/kai9987kai/SONAPSE-SUPERMIX-OUTBOUND/tree/9ca9427e2799584725f055c08c8dfe703bed9f8c), [v2 data.py, lines 298–326](https://github.com/kai9987kai/SONAPSE-SUPERMIX-OUTBOUND/blob/9ca9427e2799584725f055c08c8dfe703bed9f8c/v2/outbound_v2/data.py#L298-L326) draws a draft mask, sets `obs_trust` to zero at those positions, then independently decides which drafts to corrupt. An unchanged draft can still have tag zero. [The agent, lines 480–514](https://github.com/kai9987kai/SONAPSE-SUPERMIX-OUTBOUND/blob/9ca9427e2799584725f055c08c8dfe703bed9f8c/v2/outbound_v2/arms.py#L480-L514) reads that bit and stores tagged drafts separately. Its posterior estimates how reliable those drafts are.

The [v1 real simulator](https://github.com/kai9987kai/SONAPSE-SUPERMIX-OUTBOUND/blob/9ca9427e2799584725f055c08c8dfe703bed9f8c/outbound/families/real_afa.py#L402-L423) and [synthetic simulator](https://github.com/kai9987kai/SONAPSE-SUPERMIX-OUTBOUND/blob/9ca9427e2799584725f055c08c8dfe703bed9f8c/outbound/families/synthetic.py#L270-L287) likewise set trust. In [v1](https://github.com/kai9987kai/SONAPSE-SUPERMIX-OUTBOUND/blob/9ca9427e2799584725f055c08c8dfe703bed9f8c/outbound/arms/outbound_agent.py#L1165-L1180) and v2, `shuffled_typing` redraws fair random bits. This can change prevalence, acquisition choices, and decisions. A comparison with randomized misinformation answers a different question from comparison with no provenance.

## What reproduced

[OUTBOUND receipt](receipts/outbound.json) · [Independent scoring code](audit/outbound.py). Both sealed file manifests verify. For all 7,666,668 v1 and 2,021,376 v2 rows, the archived correctness indicator matched the prediction against its label. Real tasks use budget 3, averaging equally over available seeds in each registered primary shifted regime and then equally over regimes. Family B uses its registered budgets. Source verdicts were negative in both versions.

| Panel | Supplied (%) | Random bits (%) | Ignore trust (%) | Supplied − random (pp) | Supplied − ignore (pp) |
|---|---:|---:|---:|---:|---:|
| Family B | 82.24 | 55.77 | 75.50 | +26.46 | +6.74 |
| Adult | 79.83 | 76.16 | 76.39 | +3.67 | +3.44 |
| Heart Disease | 56.73 | 55.88 | 57.67 | +0.86 | −0.94 |
| Online Shoppers | 81.37 | 78.43 | 77.37 | +2.94 | +4.00 |
| Wine Quality | 57.42 | 54.88 | 58.97 | +2.54 | −1.56 |

Differences use unrounded means. The negative last-column entries invalidate a blanket tag advantage. OUTBOUND reveals selected features under scripted shifts. COMPASS starts with values already present and would verify their originals. The two budgets have different meanings.

| Checkout | Pinned commit | Independent calculation and limitation |
|---|---|---|
| [OUTBOUND](receipts/outbound.json) | `9ca9427e2799584725f055c08c8dfe703bed9f8c` | Case-level scoring above. Models were not retrained. |
| [COUNTERPOINT](audit/COUNTERPOINT.md) | `5bcd742c8f2aef5173b2564b1329c70cfb350933` | Replayed V3 controllers on locked histories. Targeted got 99.27% vs 15.55% Predictive and 99.32% Weighted. V2 missed the absolute floor. |
| [AION](audit/AION.md) | `597c9daec944cf2bd0b48355bc81cc34de7a48e0` | Rebuilt pilot success and cost from seed summaries and counts. 69.12% fewer modeled MACs accompanied 65.78% vs 93.83% success. |
| [TRANSFER](audit/TRANSFER.md) | `92dc0384c98627bc4270691b444c4caee59bd450` | Recomputed clean seed means. Retention on the two shifts was 63.16% and 65.48%. A smaller ungated RNN won all three clean splits despite its GRU label. |

[Additional checks](audit/CONTEXT.md) qualify the context. Supermix v91 failed to show an advantage over matched rewired training. Expanse lost performance when rewired at inference. That perturbation cannot compare two separately trained systems. The reported v64 recitation ratio follows from rounded rates in a small published table.

**Sealed-data warning.** [OUTBOUND's amendment](https://github.com/kai9987kai/SONAPSE-SUPERMIX-OUTBOUND/blob/9ca9427e2799584725f055c08c8dfe703bed9f8c/v2/PREREGISTRATION_AMENDMENT_v2.1.md#L8-L10) records using Bank Marketing for development. It is ineligible for a fresh sealed panel even though OUTBOUND says it never opened the final portion. A new panel would require a replacement and a full overlap check before registration.
