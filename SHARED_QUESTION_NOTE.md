# Shared-question sensitivity

The A2 intervention contains 99 question-by-dataset rows but only 87 distinct question texts. Twelve texts occur in both TREC Coarse and TREC Fine. The sealed analysis resampled rows within datasets, so this exploratory check keeps observations with the same text together.

| Contrast | Sealed point and 95% interval | Shared-text sensitivity |
| --- | --- | --- |
| Removal | +12.3 pp (+6.3 to +18.8) | +12.3 pp (+6.5 to +18.6) |
| Insertion | +2.2 pp (−0.2 to +5.1) | +2.2 pp (approximately 0.0 to +4.8) |

The removal contrast remains positive in this sensitivity analysis. Insertion remains close to zero at the lower bound. These intervals do not establish a symmetric intervention effect.

This is a post hoc check of saved outputs. It resamples distinct text hashes within dataset-membership strata, retaining the original row-weighted estimand. It conditions on the observed membership counts and does not capture uncertainty over memorized contexts, backbones, or alternative question sets. The sealed analysis and its conclusions remain unchanged.

Run `python3 -B scripts/check_shared_question_uncertainty.py --check` with NumPy installed. The [saved report](results/shared-question-sensitivity.json) includes input hashes, the seed, and the resampling design.
