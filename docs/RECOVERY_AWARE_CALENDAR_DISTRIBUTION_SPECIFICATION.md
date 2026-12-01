# Recovery-aware calendar distribution — R9F.5c.D

Version 1.0 | November 29, 2026 | Coaching design approved; technical design pending D.A audit

## Scope and governing objective

Distribute prescribed developmental stimuli across available training opportunities to support execution, adaptation and recovery, while respecting athlete constraints and preserving the authorized prescription. Capacity is a ceiling, not a target. This specification consolidates the approved D.1–D.7 decisions; it does not supersede foundational training policies, operational guidance, RA-01–08 or T01–05. Existing policy owners and hard guards remain authoritative. No new physiological thresholds or composite fatigue score.

D operates inside existing R4 in the controlled V3 pathway only. Pre-placement A–C context must not depend on R4/R5 results; candidate-specific characterization may reuse shared semantics prospectively. E independently evaluates materialized R5/R6 results. Existing acceptance remains sole final authority. F.5d coordinates bounded upstream revision later. No live routing, persistence, schema or athlete-facing changes.

## Approved coaching decisions

| Area | Decisions |
|---|---|
| D.1 | Context-dependent demand distribution; individualized complete rest or appropriate recovery activity; evaluate developmental protection and recovery jointly. |
| D.2 | Evaluate preceding and upcoming demands jointly; consistency only between otherwise comparable arrangements; additional plan-managed rest when appropriate, authorized and feasible. |
| D.3 | Evaluate consecutive demand contextually; decision-specific materiality; resolve competing considerations using developmental and recovery intent, preserving unresolved trade-offs. |
| D.4 | Combine when developmental, recovery or practical benefits support it; order according to purpose and execution; meaningful avoidance preference, seek alternatives and report deviations. |
| D.5 | Consider compatible assessment integration before additional demand, with upstream authority; joint competition preparation/recovery; preserve authoritative cycle continuity and reconsider remaining needs using actual evidence. |
| D.6 | Dominance then contextual comparison; stability between comparable arrangements; reproducible provisional diagnostic selection with unresolved trade-offs retained. |
| D.7 | Joint dose/composition reconsideration through respective owners; decision-specific material evidence needs; preserve unresolved outcomes when evidence, authority or feasibility is insufficient. |

## Traceable requirements

### D.1 — Daily roles
- RD-01 Purpose before placement: use developmental objective and recovery intent.
- RD-02 Multiple daily roles: retain component roles and combined context.
- RD-03 Importance independent of intensity: easy endurance and technique may be primary.
- RD-04 Multidimensional demand: cardiovascular, metabolic, muscular, neuromuscular, mechanical, cumulative and technical characteristics where supported.
- RD-05 Intentional recovery: address relevant demands, not simplistic alternation.
- RD-06 Conditional distribution: concentrated, distributed or mixed patterns subject to context, authority and guards.
- RD-07 Evidence-qualified characterization: preserve unknown purpose, demand and readiness.
- RD-08 Prescription conservation: no independent dose or stimulus change.

### D.2 — Rest and recovery
- RD-09 Consider recovery jointly with placement.
- RD-10 Distinguish fixed rest, flexible requested rest, plan-managed rest and unallocated dates.
- RD-11 Active recovery does not fulfill requested complete rest.
- RD-12 Select rest contextually using preceding/upcoming demand, accumulation and constraints.
- RD-13 Evaluate cross-week and horizon relationships.
- RD-14 Require supported purpose and limited relevant demand for recovery-oriented activity.
- RD-15 Unused capacity does not justify adding training or eliminating recovery.
- RD-16 Distinguish established incompatibility, other conflicts, material unknowns and search exhaustion.
- RD-17 Planned recovery opportunity is not observed recovery or readiness.
- RD-18 Preserve original prescription and communicate required upstream reconsideration.

### D.3 — Demand distribution
- RD-19 Evaluate relevant overlapping demands rather than generic hard/easy categories.
- RD-20 Consider preceding training and upcoming execution requirements.
- RD-21 Evaluate cumulative sequence context as well as applicable pairs.
- RD-22 Separate evidence-qualified findings; no composite fatigue score.
- RD-23 Protect supported primary stimuli regardless of intensity.
- RD-24 Prefer arrangements supporting established recovery intent.
- RD-25 Distinguish material from nonessential unknowns for each decision.
- RD-26 Preserve actual, authoritative and prospective status across boundaries.
- RD-27 No universal hard/easy alternation or arbitrary consecutive-day maximum.
- RD-28 Use supported upstream information without inventing workout characteristics.

### D.4 — Combined training
- RD-29 Combine for supported developmental, recovery or practical advantage.
- RD-30 Permission and suitability are independent.
- RD-31 Strength purpose, familiarity and loading require supported evidence.
- RD-32 Contextual interference, not a universal compatibility matrix.
- RD-33 Order according to developmental purpose and both execution requirements.
- RD-34 Do not infer actual order or separation from date-only scheduling.
- RD-35 Preserve demanding-double authorization and existing safeguards.
- RD-36 Evaluate calendar-level recovery/protection benefits.
- RD-37 No universal combination quota; respect applicable athlete maximum.
- RD-38 Reuse shared interaction semantics.

### D.5 — Continuous sequencing
- RD-39 No weekly or horizon reset of relevant exposure/protection context.
- RD-40 Preserve completed facts, authoritative commitments and applicable protection on regeneration.
- RD-41 No automatic training debt or catch-up.
- RD-42 Competition priority and demand are independent.
- RD-43 Joint episode context without duplicate exposure, recovery or taper accounting.
- RD-44 Preserve existing competition safeguards; contextual demand guidance remains advisory.
- RD-45 Recognize known assessment demand.
- RD-46 Distinguish fixed, flexible, advisory, completed and unknown assessment authority.
- RD-47 Consider compatible assessment integration without unauthorized substitution or duplicate credit.
- RD-48 Respect authorized remaining prescription after interruption; no automatic restoration.
- RD-49 Preserve upstream partial-period prescription and existing partial-week policy.
- RD-50 Intended cycle, actual exposure and adaptation remain distinct; retain authoritative position only.

### D.6 — Selection
- RD-51 Single existing R4 placement owner.
- RD-52 Hard eligibility first.
- RD-53 Bounded meaningful alternatives, not exhaustive seasonal enumeration.
- RD-54 No unauthorized alteration of developmental stimuli.
- RD-55 Structured comparison without composite score.
- RD-56 Dominance only on comparable applicable findings.
- RD-57 Resolve trade-offs contextually; retain unresolved competing advantages.
- RD-58 Deterministic selection for identical inputs, policy and computational bounds.
- RD-59 Stability between otherwise comparable arrangements.
- RD-60 Distinguish search exhaustion from established infeasibility.
- RD-61 Preserve original identity, supported changes, limitations and rationale.
- RD-62 Selection is not independent physiological feasibility or final acceptance.

### D.7 — Reconciliation
- RD-63 Retain established decision ownership.
- RD-64 Distinguish placement, workload, composition, physiology, authority and evidence conflicts.
- RD-65 Structured stable findings with policy and evidence references.
- RD-66 Quantified capacity gaps are not recommended dose reductions.
- RD-67 Development-first reconsideration, not indiscriminate subtraction.
- RD-68 No unauthorized substitution by placement.
- RD-69 Preserve original and revised candidate provenance.
- RD-70 Conserve each authorized prescription independently downstream.
- RD-71 Future reconciliation bounded; avoid repeated identical revisions.
- RD-72 Materiality-directed evidence needs.
- RD-73 Existing final acceptance authority only.
- RD-74 Preserve explicit unresolved outcomes.

## Implementation semantics and audit questions

1. Reuse canonical dated constraints, exposure ledger, RecoveryDemandContext, RecoveryIntent, ProtectionRequirements and existing sequence guards. Pre-placement context is independent of generated R4/R5; derive candidate-specific prospective facts only from supported placement data. No R5/R6 calls inside a candidate search loop unless separately reviewed as a change to architecture (not authorized here).
2. Retain planned_uncompleted records for audit, never active demand or developmental protection. Consume explicit active_demand_eligible and status, not aggregate anticipated count. Correct aggregate reporting and inactive role inventory scope transparently; preserve canonical identity. Missing logs are not rest, zero workload, inactivity or clearance.
3. Fixed rest and explicit prohibitions are hard; flexible complete rest and combination avoidance are meaningful preferences, not hard prohibitions. Plan-managed rest is contextual and authorized. Distinguish unavailable, empty, intentionally selected rest and recovery-oriented activity. Known physical commitments count against complete rest; unknown duration must not become zero.
4. Preserve general permission, specific preference, demanding-double authority, hard guard, timing and suitability separately. OP-09 existing three-hour soft consideration only where applicable; date-only does not establish separation. OP-18 shadow ranges and OP-19 connected episodes remain existing policy; no new windows or stacked reductions.
5. Search may move/swap eligible components, reconsider flexible rest, combine/separate within existing placement authority, and distribute authorized duration only where existing prescription semantics allow. Do not change protected session frequency, duration, purpose, intensity, modality, category or fixed commitments without upstream authority. Audit which quantities are actually owned by R4 versus R3/R5/R6.
6. Compare hard-eligible candidates using comparable applicable findings. Material unknown is not favorable, adverse or not-applicable by default. Dominance requires no worse on all comparable material dimensions and better on at least one, without hiding unmatched material findings. Contextual trade-offs require supported rationale; otherwise choose a reproducible provisional diagnostic candidate and preserve unresolved findings. Ordinary preference, stability and canonical tie-break only for otherwise comparable candidates; stable fallback among unresolved alternatives must not imply superiority.
7. Use continuous context across weeks and horizon boundaries; preserve authorized weekly/partial-period allocations and actual commitments. No borrowing across periods to conceal conflict. Search bounds are computational parameters, not recovery windows; propose explicit deterministic candidate/evaluation limits, stable ordering, deduplication and termination. No global optimality claim. Runtime measurements separate from deterministic outputs.
8. Prove aggregate capacity incompatibility when possible, respecting rest eligibility, existing unavailable dates and commitments; distinguish an optimistic upper bound from achievable capacity. Do not double subtract already unavailable/fixed-rest capacity. Continue exploring other meaningful improvements even if flexible rest cannot fit. Preserve original candidate and exact physical/category conservation. Independent validators remain authoritative.

## Proposed contracts (field names subject to audit)

RecoveryPlacementResult: version/policy refs, original/selected candidate identity and prescription refs, supported daily roles and demand context, rest intent and fulfillment by period, applicable findings, placement changes/rationale, eligibility and conservation, comparison provenance, unresolved trade-offs, search operations/bounds/counts/termination, diagnostic-only and private-readiness-excluded flags. Preserve original and selected calendars; compact representative rejected-alternative summaries, not every search state.

RecoveryReconciliationHandoff: stable finding ID, classification, policy refs, dates/period, exposure IDs, original/selected candidate refs, supporting evidence, limitations/materiality, quantified incompatibility with proof scope if known, alternatives considered, responsible owner, requested decision review, authority status. Classify hard violation, established capacity incompatibility, strong preference conflict, contextual concern, material unresolved evidence/authority, nonessential uncertainty, search limitation; distinguish not applicable/not evaluated. D produces placement requests, E contributes independent findings later, F.5d consumes them; no automatic revision in D.

## Verification and rollout

D.A: source audit and technical specification only; no active behavior changes. Propose integration seam, authority map, comparison semantics, explicit search budgets, complexity/performance measurement, tests and deferred limitations. Obtain approval before D.B.

D.B: controlled V3 placement only. R2/R3 unchanged; R4 may change within authority, R5/R6 downstream results may legitimately differ. Preserve original candidate, guards, structural and conservation validation, existing acceptance owner, live planner and persistence. Do not claim E is implemented.

D.C: focused/full regression and production acceptance. Demonstrate positive improvement, no-improvement retention, feasible rest, proven rest incompatibility, category/commitment conflicts, compatible and prohibited combinations, unknown demanding-double authority, primary easy endurance, appropriate consecutive days, cross-week and horizon context, fixed/flexible/unknown assessment authority, competition episodes, inactive history exclusion, partial weeks, unresolved trade-offs, deterministic ties/search exhaustion, regeneration stability, exact conservation, practical search budgets, privacy and live isolation. Use positive synthetic fixtures as well as real production context. Tests must distinguish supported behavior in pure contracts from production input availability.

Production reference (previously accepted C.2): 2026-11-29 through 2026-12-31, capacity 2490, prescription 2357 = 1637 rowing + 585 strength + 135 aerobic, fingerprint b86b3e25b16919d9bf24, 46 generated components, four same-day rowing/strength interactions, 77 inactive historical prescriptions, final unresolved. Four complete weeks 504/501/501/501 min; maximum aggregate capacity with one weekday rest 460, weekend rest 440; minimum gaps 44/41/41/41 or 64/61/61/61 respectively. These are reference outcomes, not hard-coded fixture targets or recommended reductions. Same inputs required for exact comparison. Preserve Saturday strength prohibition, unknown supplemental authorization, category progression review and independent R6 evaluation. No unsupported acceptance.

Deferred: individual workout developmental roles, richer strength purpose/load/familiarity, race effort/episode/overlap, assessment authority and richer interactions, actual session timing, authoritative cycle persistence, health-return and category tolerance contracts, absolute dose revision, athlete-facing controls. Keep existing supported guards and dated context usable despite missing richer fields. Map deferrals to F.5c.E/F.5d/F.6/F.7/F.9/R9H as appropriate; do not declare contract-only capability production-complete.

This is a consolidated paraphrase of the approved coaching design, not a source audit or a replacement for existing policy documents. Exact implementation field names and search limits are intentionally left for D.A review.
