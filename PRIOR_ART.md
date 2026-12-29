# Phase 1 · What remains to test?

**Proceed to a development screen.** The potential contribution is a controlled comparison on hidden imputation provenance. The individual techniques already have close precedents. I found no exact counterpart to this joint comparison in the work below. This is a targeted search, so priority remains uncertain.

| Primary source | What it already covers | Distinction relevant here |
|---|---|---|
| [Ma et al., EDDI, ICML 2019](https://proceedings.mlr.press/v97/ma19c.html) | Partial VAE and information gain for acquiring additional information about a target | Here every eligible field starts with an apparent value. A query replaces a proxy by its original. |
| [Covert et al., ICML 2023](https://proceedings.mlr.press/v202/covert23a.html) | Learns dynamic greedy selection from conditional mutual information | This is a natural competing policy. One can encode the displayed row as free features and originals as costly features. |
| [Krishnan et al., ActiveClean, 2016](https://arxiv.org/abs/1601.03797) | Prioritizes cleaning records while incrementally training convex models | COMPASS would freeze the classifier and pay per cell of the current inference row. |
| [Northcutt et al., Confident Learning, 2021](https://arxiv.org/abs/1911.00068) | Estimates label noise and ranks suspect labels | In this test the class label is fixed. Features can have hidden provenance. |
| [Mahdavi et al., Raha, SIGMOD 2019](https://dspace.mit.edu/entities/publication/f19685bd-d937-4287-b6dc-0563809e1987) | Learns cell error detection from detector outputs and annotated examples | A draft can equal the original. An error label and an imputation label have different meanings. |
| [Yoon et al., GAIN, ICML 2018](https://proceedings.mlr.press/v80/yoon18a.html) | A discriminator identifies observed versus imputed entries with hints as part of imputation training | This is a direct precedent for the trust target. COMPASS hides all draft hints at deployment and would measure downstream value. |
| [Yoon et al., VIME, NeurIPS 2020](https://papers.neurips.cc/paper_files/paper/2020/hash/7d97667a3e056acab9aaf653807b4a03-Abstract.html) | Recovers corruption masks for tabular representation learning | Mask prediction is established. Its utility for scarce original-value queries across imputers is the question. |
| [Eduardo et al., RVAE, AISTATS 2020](https://proceedings.mlr.press/v108/eduardo20a.html) | Infers per-cell outlier probabilities in mixed tables and repairs entries | Here a selected cell returns an exact value and pays one unit, even on a correct guess. |
| [Chauhan et al., Interactive Concept Bottleneck Models, AAAI 2023](https://arxiv.org/abs/2212.07430) | Acquires true concepts at inference using uncertainty, impact on a prediction, and cost | This closely anticipates the selector. In COMPASS only an unknown subset of supplied inputs are predictions. |
| [Di Zio and Guarnera, selective editing, 2013](https://www.istat.it/wp-content/uploads/2013/12/jos-2013-0039.pdf) | Uses contamination risk and influence to prioritize survey follow-up | The objective there concerns aggregate estimates. Here accuracy is measured per decision. |

## Specific claim at stake

With no source flags at inference, can a CPU model within 64 KB recover the gain of an oracle **provenance** tag, direct two original-value checks better than the strongest matched alternative and keep the effect under an unseen imputer? A positive answer would provide evidence for a particular deployment constraint. It would establish neither a novel selection principle nor an ability to identify arbitrary real-world mistakes.

A prerequisite is that revealing provenance actually helps. If the untagged classifier already learns the characteristic imputed values, or if those values retain useful signal, the denominator for oracle recovery can be tiny. The next gate checks it before any learned selector is built.
