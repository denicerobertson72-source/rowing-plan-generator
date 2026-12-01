# D.B.5.2 final comparative engineering assessment

This assessment consolidates benchmark evidence only. It neither changes the
production 37/24/12/240/depth-two limits nor asserts recovery feasibility,
prescription acceptance, or a global coaching optimum.

## Inventory and evidence

There are exactly 52 primary combinations: 32 in
`RECOVERY_AWARE_DB_SEARCH_REPRESENTATIVE_CORPUS.json` (A/B/D/E/F/G/H/I × four)
and 20 in `RECOVERY_AWARE_DB_SEARCH_MULTI_PERIOD_CORPUS.json` (C × four,
J-7/J-14/J-28 × four, K × four). Automatic-only/determinism/reference runs are
supplementary. Corrected A/D/G/H records replace superseded path-counter values;
unavailable I depth/period fields remain null.

The common experimental configurations are 13/8/4/52, 37/24/12/240,
73/48/24/292, and 145/96/48/580 (evaluations/first/second/raw), each at depth two.
They vary associated limits together, so results are configuration sensitivity—not
isolated evaluation-budget causation.

## Demonstrated search value and limitations

* **J-28:** at 13, no final-period concern operation was attempted and the original
  was retained. At 37, twelve final-period attempts produced the strength move
  `cmp_8ee75cdf4dbb38458f8926b4@2026-01-28`; its stable same-day peak-power /
  explosive-strength finding changed from supported concern to supported not
  applicable, with supported dominance over original. The saved 13 run terminated
  at its evaluation cap; this is a demonstrated bounded breadth/ordering limit.
* **K:** production configuration 37 selected the period-four rowing move
  `cmp_5f7f2d0352dcab00571dbdbf@2026-01-16`. At 73/145, automatic search selected
  that move plus the period-three strength move
  `cmp_c19c58a6da2f1b77e34683f4@2026-01-13`. Direct comparator replay establishes
  the latter candidate's supported dominance over the production-selected candidate:
  one additional supported improvement, no disadvantage, material unknown,
  unmatched material, or incomparability. It was not reached under the production
  configuration because the applicable second-operation alternative was outside
  its evaluated bounded candidate set; no claim is made about all other paths.
* **B/K depth:** B supplies a meaningful two-operation supported improvement.
  K shows individual correction candidates in all four periods at 37+, but a
  depth-two selected candidate resolves at most two concerns. Resolving all four
  would require more than two independent relocations; that is structural
  representational evidence, not proof that a four-operation calendar would be
  feasible or superior.
* **C/J/K coverage:** C reaches its later-period correction even at 13, while
  J-28/13 does not. K reaches all periods at 37+, but duplicate work rises to 112
  attempts at 145. Therefore affected-period breadth and meaningful corrective
  coverage must remain distinct.

## Engineering alternatives

| Option | Evidence-based assessment | Owner-review status |
|---|---|---|
| A. Retain current configuration | Preserves deterministic, bounded behavior and covers demonstrated B/C/J-14 improvements. It misses J-28/13 and K's second supported correction. | Retain for current supervised pilot. |
| B. Increase breadth, same depth | Addresses J-28/13-style bounded coverage; increases runtime/payload and duplicate work. Does not represent K's all-four arrangement. | Promising; wait for D.B.5.3. |
| C. Improve conflict-directed priority | Could target later unresolved supported concerns within existing bounds. Requires proving no harm to sequence/cross-period context, deterministic ordering, conservation, and deduplication. | Owner review and focused pilot required. |
| D. Increase depth | Represents more independent K corrections, but expands cross-period interactions and cycle/termination risk. Current evidence does not establish superiority of deeper calendars. | Not justified now. |
| E. Bounded iterative refinement | Could accept one supported improvement, rebuild global evidence, and repeat under canonical-state/cycle limits. It may avoid full-tree expansion, but has local-optimum/path-dependence and new-interaction risks. | Design/owner review required; no implementation yet. |
| F. Per-period decomposition | May improve local coverage but can violate continuous sequence, authority, and cross-period protection semantics; independent optimization cannot be assumed conservative globally. | Not justified. |

Any future refinement must retain original lineage, canonical-state history, bounded
iteration/termination, global candidate-local reconstruction after each move,
unresolved-tradeoff visibility, exact conservation, and independent R5/R6,
recovery-feasibility, and acceptance authority boundaries.

## Scalability and D.B.5.3 priorities

Observed search elapsed time is not serialization time or end-to-end API latency.
Ordinary diagnostic size is not a causal decomposition of payload. The relevant
observations are F's 2,216,613-byte ordinary maximum and J-28's 966,825 to
10,195,286 bytes with 24.089 to 702.765 ms search elapsed time. D.B.5.3 should
measure separately: search execution, serialization duration, complete response
size, and component-level diagnostic contributors (candidate findings, daily context,
projection summaries, comparisons, and measurement payload). No payload cause or
optimization is concluded here.

## Recommendation

Retain production bounds and depth for D.C and a supervised pilot. Record the
demonstrated J-28 breadth limitation and K depth-two limitation as pilot utility
constraints, not blockers. Defer any search-policy, breadth, depth, iterative, or
payload change until D.B.5.3 measurement and owner review. F.5c.E/F.5d retain
their independent feasibility/revision ownership.
