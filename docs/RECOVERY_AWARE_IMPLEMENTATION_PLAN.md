# Recovery-Aware Implementation Plan

**Polarized Periodized Rowing Plan | R9F.5c.0 | Draft | November 28, 2026**

**Status:** F.5c.A–C diagnostic/advisory contracts are implemented and focused-regression verified on the working tree; F.5c.D–E remain unstarted. This is separate from the approved recovery specification and does not authorize production routing, persistence, policy-parameter changes, or modification of live prescriptions.

## 1. Baseline and scope

Repository baseline audited: `7f40b0729e7cae8d175797560a5d41ff6d9a6f20`.

| Source | Repository version and role |
|---|---|
| `RECOVERY_AWARE_PLANNING_SPECIFICATION.md` | R9F.5c v1.0, 2026-11-28; RA-01 through RA-08 and F.5c.A–E boundaries |
| `TRAINING_POLICY_FRAMEWORK.md` | R9F.5a.2 v1.0, 2026-11-26; approved F1–F55 foundation |
| `SCIENTIFIC_EVIDENCE_REVIEW.md` | R9F.5a.4a v1.0, 2026-11-26; applicability and limitations |
| `OPERATIONAL_TRAINING_POLICIES.md` | R9F.5a.4b v1.0, 2026-11-26; OP-01–OP-35 pilot guidance |
| `CROSS_POLICY_CONFLICT_REVIEW.md` | R9F.5a.4c v1.0, 2026-11-26; proposed conflict guidance pending approval/audit |

F.5c creates diagnostic evidence, advisory intent, protections, placement findings, and independent recovery findings. It does not revise R2 total dose, R3 composition/stimulus, a live plan, or final acceptance. Such revisions remain F.5d work through existing owners. No new numerical thresholds, fatigue score, rest minimum, demographic multiplier, medical pathway, or readiness-data authorization is proposed.

## 2. Existing implementation inventory

`generate_v3_diagnostic_report` in `rowing_plan/diagnostic_v3.py` is the integration spine: it normalizes canonical history/authority, resolves dated constraints, obtains R2/R3/R6, runs R4 (`generate_training_days_v3`) and R5 (`materialize_training_days_v3`), then creates diagnostic ledger/demand/evidence and runs existing acceptance/control integration. It is explicitly diagnostic-only and must remain so through F.5c.

| Responsibility | Existing symbols | Disposition |
|---|---|---|
| Canonical exposure ledger | `TrainingExposure`, `ExposureStatus`, `ExposureSource`, `build_continuous_training_exposure_ledger` in `training_exposure_ledger.py` | **Reusable.** Deduplicates historical facts, commitments, R4 and assessments; preserves actual/future identity. |
| Demand and physiological context | `characterize_training_demand` in `training_demand_characterization.py`; `reduce_physiological_state` in `physiological_state.py` | **Extend.** Existing result is descriptive and no-recovery-judgment; no duplicate ledger or score. |
| Historical windows/tolerance | `build_training_baseline_and_tolerance_evidence`, `TrainingBaselineEvidence`, `TrainingToleranceEvidence` in `training_baseline_evidence.py` | **Reusable/extend.** Existing 7/14/28/56/84-day evidence windows preserve sparse-history uncertainty. |
| Developmental recommendation | `build_development_recommendation`, `DevelopmentRecommendation` in `development_recommendation.py` | **Reusable.** Purpose input only; not a dose owner. |
| Baseline/sustainable dose | `build_sustainable_dose_decision`, `SustainableDoseDecision` in `sustainable_training_dose.py` | **Reusable.** R2 remains sole total-dose owner. |
| Category progression | `build_category_progression_diagnostic`, `CategoryProgressionDecision` in `category_progression.py` | **Reusable/extend at handoff.** Original proposal and unresolved evidence are already traceable. |
| Dated constraints/rest | `characterize_dated_training_constraints`, `evaluate_controlled_dated_constraints` in `dated_constraints.py` | **Reusable.** Canonical source/effective constraints, rest intent, combined/double authority and validation. |
| R4 placement/shared sequence | `generate_training_days_v3`, `DailyTrainingCapacity`, `CombinedDayPreferences`, `OperationalSequenceContext`, `AuthoritativeComponentFact` in `training_days.py`; `evaluate_sequence_constraint` in `sequence_constraints.py` | **Extension point.** This is the only F.5c.D placement owner. |
| Continuous placement search | `place_continuous_training_needs` in `continuous_placement.py` | **Reference/deferred.** Do not call as a parallel R4 scheduler. |
| R5 materialization | `materialize_training_days_v3`, `MaterializationContext`, `MaterializedTrainingDayPlanResult` in `materialization_v3.py` | **Reusable.** Exact identity/duration and prospective demand refinement. |
| R6 quality feasibility | `generate_rowing_quality_plan`, `RowingQualityPlanningContext` in `rowing_quality_v3.py` | **Reusable.** Existing quality envelope remains authoritative. |
| Acceptance/reconciliation | `build_prescription_acceptance_decision`; `build_controlled_prescription_integration`, `ControlledPrescriptionIntegration` | **Reusable extension point.** Sole final disposition path. |
| Authority, assessments/episodes | `normalize_planning_inputs`, `NormalizedPlanningContext` in `planning_normalization.py`; ledger assessment reconciliation | **Reusable.** No duplicate episode load or fabricated authority. |
| Policy versioning | `TrainingPolicy`, `TrainingPolicyRule`, `validate_training_policy`, `DEFAULT_TRAINING_POLICY` in `training_policy.py` | **Extend only after approval.** Existing version/rule/source contract. |

## 3. RA-01–RA-08 traceability

| Approval | Policy anchors | Implementation consequence |
|---|---|---|
| RA-01: one cycle; independent trajectories | F2,6,8,15–18,21; OP-02–05 | B describes one cycle and category/purpose descriptors, without changing R2/R3. |
| RA-02: provisional experience-informed template | F4–5,9–11,16,33,52; OP-02,06 | B records provisionality/review; sparse history never establishes extended tolerance. |
| RA-03: ordinary resumption distinct from progression | F9–10,23; OP-04,06 | B states resumption conditions; health restrictions remain separate. |
| RA-04: flexible rest is a strong preference | F18–19,21,27; C25 | D seeks it, otherwise reports conflict and F.5d handoff; never hardens/ignores it. |
| RA-05: multidimensional provenance-aware demand | F20,26,33; OP-08,12–13 | A extends descriptors, retaining unknown strength load and no aggregate fatigue score. |
| RA-06: retain guards and shadow compare | F28–29,37; OP-09,18; C07,12 | C preserves current guards and emits comparison diagnostics; dates never prove separation. |
| RA-07: F.5d owns revisions | F6,21–22,42,54; C25,29 | A–E issue typed handoffs; they do not silently delete, transfer, substitute, or reduce dose. |
| RA-08: material vs nonessential unknowns | F4–5,10,23,47–48,52; OP-06,27 | E marks only applicable material uncertainty review-required; nonessential absence alone does not block maintenance. |

Supporting operational/conflict anchors include OP-03 (no refill), OP-09 (combined training/time unknown), OP-14 (quality includes events/tests), OP-18–19 (legacy race protection), OP-34–35 (assessment/episode identity), and C06–C13/C21–C29. The evidence review supports contextual descriptive demand, not universal recovery kinetics or a score.

## 4. Proposed typed contracts

`RecoveryDemandContext` is implemented for F.5c.A as an immutable/serializable diagnostic contract. The remaining names are design contracts. All use existing `to_dict()` practice and include version, policy/source references, and `diagnostic_only=True`.

| Contract | Inputs | Output and consumer |
|---|---|---|
| `RecoveryDemandContext` (A) | canonical ledger, physiological state, R4/R5, events/assessments, baseline/tolerance | per-exposure/date demand descriptors, coverage, prospective demand, material gaps, provenance; B/C/D/E |
| `RecoveryIntent` (B) | A, development recommendation, sustainable dose, category progression, restrictions/authority | one cycle/template, trajectories, review opportunities, reference-dose provenance, provisionality, upstream implications; advisory only |
| `ProtectionRequirements` (C) | A/B, R3 roles, canonical constraints, commitments, actual history, existing guards | hard-guard refs, soft preferences, protected IDs/ranges, timing/authority uncertainty, shadow findings, conflicts; D/E |
| `RecoveryPlacementResult` (D) | R2/R3 fingerprint, daily capacity, dated constraints, C, sequence/authority | R4 linkage, rest result, variation rationale, sequence/constraint results, conservation, preference deviations, reconciliation needs |
| `RecoveryFeasibility` (E) | original fingerprint, R4/R5/R6, dated validation, A/B/C, authority | independent applicable findings, status, evidence limits, acceptance impact, resolution owner; existing controlled integration |
| `RecoveryReconciliationHandoff` | any A–E conflict | original fingerprint, affected IDs, required owner, prohibited silent action, revalidation requirements; F.5d only |

Common fields: stable exposure/component/assessment/episode IDs; actual/authoritative/generated status; date plus time-resolution caveat; physical/work/elapsed-duration distinction; category/modality/purpose/role; measured/reported/derived/estimated provenance; policy IDs; and known/unknown coverage. R5-refined demand is anticipated prospective demand, never completed load.

## 5. Exact F.5c.A–E integration points

### A — recovery demand and evidence

Extend `build_continuous_training_exposure_ledger` and `characterize_training_demand`, or add a pure adjacent adapter consuming both. Reuse `build_training_baseline_and_tolerance_evidence`. `TrainingExposure` remains the only ledger identity. Describe cardiovascular/metabolic, muscular, neuromuscular, accumulated overall, technical/cognitive demand as separately qualified dimensions; retain unknown strength load, duration, timing and structure. Race/assessment episodes remain grouped occurrences, not extra load. Do not alter `reduce_physiological_state` or create a fatigue/ACWR model.

### B — loading-cycle and recovery intent

Build after baseline/tolerance, developmental recommendation, sustainable dose and category progression in `generate_v3_diagnostic_report`. It may emit `upstream_review_required` implications but cannot mutate `generate_recommended_training_dose_v3` or `generate_training_allocation_v3` results. F.5d alone may construct/revalidate an authorized revised candidate.

F.5c.B implements this as the diagnostic-only `RecoveryIntent` contract plus a separate advisory compatibility result. Intent is selected from canonical evidence and explicit context before considering the existing R2/R3 candidate; the compatibility result may identify a review implication but cannot revise, gate, or accept that candidate. OP-02 and OP-03 values are serialized only as their approved configurable guidance with their policy IDs, no selected midpoint or new threshold.

### C — protection before R4

Build after R3 roles and before R4, using `NormalizedPlanningContext`, `OperationalSequenceContext`, `PhysiologicalState`, dated constraints and `evaluate_sequence_constraint`. Supply only an audited additive protected-context seam to `generate_training_days_v3`; do not replace hard rules. Compare OP-18 demand guidance in shadow mode while retaining hard A/B/C 3/2/1, soft 5/3/2, multi-race and same-/next-day protections. Permission, preference, demanding-double authorization, suitability and known timing are separate; a date never proves three-hour separation.

### D — recovery-aware R4 distribution

Modify only `generate_training_days_v3` after C is approved. Use `DailyTrainingCapacity`, `CombinedDayPreferences`, `AuthoritativeComponentFact` and `OperationalSequenceContext` to seek meaningful variation and a flexible-rest opportunity while retaining fixed/locked sessions, eligibility, fixed rest, hard constraints, sequence, event protection and exact conservation. Do not use `place_continuous_training_needs` as a second scheduler, postprocess a calendar, substitute modality, reduce/transfer dose, or add catch-up work. If flexible rest cannot coexist with the original hard-feasible prescription, retain the original candidate and return a preference conflict plus handoff.

### E — independent materialized-candidate evaluation

Run after R5 and existing R6 beside `evaluate_controlled_dated_constraints`. Recompute from materialized components/R5 physiological work rather than trusting R4 metadata. Assess fixed/flexible rest, adjacent/cumulative demand, protected roles, combined interactions, weekly intent, events, horizon continuity, material evidence gaps, structural validation and conservation. Add `RecoveryFeasibility` as one named stage to `build_controlled_prescription_integration`; do not create another acceptance decision. Material unresolved findings keep the existing final disposition review-required/null; nonessential missing observations alone need not block eligible provisional maintenance.

## 6. Guards

- Preserve actual, authoritative future, generated future, original and modified identities; never double-count race/assessment episodes.
- Preserve R3 feasibility, R4 placement, R5 exact-duration, R6 envelope, dated-constraint, structural, conservation and controlled-final-acceptance checks.
- Fixed rest/hard restrictions are hard; flexible rest is a visible preference conflict if unfulfilled.
- Existing race and sequence guards remain active; demand rules are diagnostics until separately approved.
- Do not infer timing, strength load, rest, completion, tolerance, authorization, readiness consent, medical clearance, or recovery from missing data/expiry.
- No silent deletion, movement, splitting, substitution, catch-up, or reallocation. Capacity conflict is not physiological intolerance.
- Preserve date-only caveats, partial-week/cross-boundary continuity and determinism.

## 6.1 Recorded technical design decisions

- **T-01 — decision-specific materiality:** distinguish known conflict, material uncertainty, nonessential uncertainty and nonapplicability by the affected requirement and decision; field absence alone is not materiality. F.5c.A records scoped limitations only. F.5c.E later owns acceptance impact.
- **T-02 — bounded placement ranking:** hard feasibility precedes contextual ranking. Recovery/developmental intent may inform a deterministic bounded comparison of protected work, flexible rest, demand distribution and ordinary preferences. It uses no aggregate fatigue score; search exhaustion is not established infeasibility. Exact scoring/bounds remain F.5c.D decisions.
- **T-03 — cycle continuity:** a future contract must retain authoritative cycle identity/intended position separately from completed exposure and demonstrated adaptation. F.5c.B remains advisory and diagnostic-only; no cycle persistence is introduced now and missing context remains unknown/prospective.
- **T-04 — shared protection semantics:** reuse authoritative existing guard semantics before placement where inputs permit, then independently evaluate materialized results after R5/R6. Preserve R6 ownership; do not create circular dependencies or duplicate final acceptance.
- **T-05 — configuration boundary:** reuse existing versioned policy configuration where applicable. Coaching guidance is configurable; evidence integrity, authority, restrictions, conservation and no-fabricated-recovery are architectural invariants. No new numerical defaults are authorized.

F.5c.A uses one consistent characterization capability at two stages: pre-placement evidence needs no R4/R5 candidate, while post-materialization refinement labels candidate characteristics as anticipated. Recovery intent remains conceptually independent of proposed dose; a later advisory B diagnostic may compare compatibility but cannot derive intent merely from generated workload. Calendar placement, recovery feasibility and final acceptance remain separate outcomes; upstream revision remains F.5d.

## 7. Risks, dependencies, and owner decisions

| Item | Decision required |
|---|---|
| Recovery materiality | Approve requirement classes and which applicable uncertainties are material. |
| R4 ranking | Approve bounded recovery ranking/tie-break/complexity without a new threshold. |
| Cycle continuity | Decide whether B is evidence-only diagnostic or needs a future persisted cycle-context contract. |
| R4/R6 order | Technical review selects additive protected-context and post-materialization seams without a circular planner. |
| Policy config | Approve new rule IDs/values/source records before changing `TrainingPolicy`. |
| Production-shaped reference | Use R9H.0.1 only for regression; never hard-code its dates/minutes or call it accepted. |
| F.5d | Keep reconstruction, revisions, provenance and revalidation outside F.5c. |

## 8. Incremental plan and expected file inventory

1. **A:** pure demand/evidence adapter; likely `training_demand_characterization.py` plus `diagnostic_v3.py`; focused ledger/demand/evidence tests.
2. **B:** pure advisory intent near baseline/sustainable-dose diagnostics; prove R2/R3 and conservation unchanged for fixed fixtures.
3. **C:** pure protection builder using normalized context, dated constraints and sequence policy; run shadow comparisons before any R4 input extension.
4. **D:** bounded `training_days.py` change only after approval; keep `continuous_placement.py` outside the active path unless later audit proves ownership equivalence.
5. **E:** independent post-R5/R6 validator in `diagnostic_v3.py`; extend `controlled_prescription_integration.py` only to consume its typed result.
6. **F.5d (deferred):** authorized upstream reconsideration, revised provenance and full revalidation.

### A–C checkpoint boundary (verified November 28, 2026)

- **A complete:** `recovery_demand.py` supplies canonical, identity-preserving pre-placement evidence and post-materialization prospective refinement. It does not infer recovery, fabricate history, consume private readiness, or change a prescription.
- **B complete:** `recovery_intent.py` supplies advisory, evidence-qualified intent, OP-02 template candidates, and OP-03 ranges without selecting a midpoint or changing R2/R3/final acceptance. Authoritative cycle persistence remains deferred; missing cycle position remains unknown.
- **C complete at diagnostic contract scope:** `protection_requirements.py` references the authoritative `DEFAULT_TRAINING_POLICY` values and `evaluate_sequence_constraint` owner. The inventory reports hard no-next-day quality and strength spacing (one day), race hard recovery A/B/C (3/2/1 days), soft recovery A/B/C (5/3/2 days), and the one-day multiple-race extension. It reports date-only timing as unknown; demanding-double authorization and preferences never bypass the current guard.
- **C limitations:** no R4 placement input is changed and no flexible-rest date is selected. OP-18 remains shadow-only and reports insufficient evidence when production race type/effort/episode demand is absent. Existing guards and known protection windows remain usable without those richer fields. Existing sequence enforcement continues to cover completed and projected cross-week context.
- **D dependency:** consume the A–C contracts only through an approved additive seam in `generate_training_days_v3`, preserve all current hard guards and exact R2/R3/R5 conservation, then evaluate post-materialization protection without creating a second scheduler.

### C.1 contextual protection completion

`ProtectionRequirements` now has shared pre-placement and post-materialization diagnostic stages. It characterizes explicit supported developmental roles (without inventing missing production roles), contextual rowing/strength interactions, assessment identities and effort/duration distinctions, OP-18 shadow ranges when a pure supported event-demand input exists, and OP-19 connected/interacting competition contexts. The post stage remains prospective and cannot establish completion, suitability, recovery, acceptance, or placement.

The existing `evaluate_sequence_constraint` and `DEFAULT_TRAINING_POLICY` remain sole owners of hard/soft sequence enforcement. C.1 reports their values and comparisons only. Production canonical inputs currently do not provide developmental-role assignments, race event type/effort/episode demand, detailed strength purpose/load, timing/separation, or all assessment authority/context fields; those produce explicit unknown/insufficient findings. Pure fixtures demonstrate the supported contract without expanding production schemas. F.5c.D may consume these typed considerations only after a separately approved R4 seam; F.5c.E retains independent feasibility and final-acceptance ownership.

### Owner disposition — A–C/C.1 regression checkpoint accepted

The owner accepts C.1 conditional diagnostic capability and the current production-input limitations. A–C/C.1 is approved as **ready for full regression** with the following explicitly deferred: generated-workout role assignment (F.6); rich race type/effort/episode demand and within-day timing (remaining R9H); richer competition-window and strength-purpose/load context (F.6/R9H); assessment authority/scheduling context (F.9/R9H); and richer nearby-assessment interactions (F.5c.D/E and F.9).

Known dated assessment exposures continue to inform applicable diagnostic protection and interaction considerations without fabricated authority or timing. Missing production fields remain unknown. Pure supported-input characterization is distinct from production integration, and no deferred capability is described as implemented merely because a policy or contract exists. This disposition changes neither guards, routing, persistence, acceptance, R2/R3/R4/R5/R6 behavior, nor the F.5c.D boundary.

### C.2 interaction applicability and diagnostic integrity

Interaction findings are decision-specific rather than a rowing-by-strength Cartesian product. A pair is emitted only for a same-day combined-training relationship, an adjacent relationship to which existing sequence semantics apply, or an explicit supported relationship reference. Each emitted finding carries relationship and date-gap provenance. Longer-term records remain in canonical history and cumulative demand, but do not become an immediate interaction merely because their categories differ.

`planned_uncompleted` records remain auditable canonical history and are explicitly marked historical-uncompleted/non-active for recovery-demand and protection purposes. They do not receive completed-exposure, active-demand, developmental-protection, or concurrent-training credit. This is not a rest or inactivity inference. Unknown strength purpose is retained at the exposure or applicable-interaction scope, not replicated over unrelated pairs.

Potential implementation/test files, subject to each task audit: `training_exposure_ledger.py`, `training_demand_characterization.py`, `training_baseline_evidence.py`, `dated_constraints.py`, `training_days.py`, `sequence_constraints.py`, `materialization_v3.py`, `diagnostic_v3.py`, `prescription_acceptance.py`, `controlled_prescription_integration.py`, `training_policy.py`, and focused `tests/` modules. No planner routing, API production behavior, browser fixture, profile serialization, data migration, or live-plan change belongs here.

## 9. Regression strategy

| Area | Existing test anchors | Required result |
|---|---|---|
| Ledger/demand | `test_training_exposure_ledger.py`, `test_training_demand_characterization.py`, `test_training_baseline_evidence.py` | actual/future identity, unknowns, coverage, no invented rest/double count |
| Constraints/rest | `test_dated_constraints.py`, `test_v3_diagnostic.py` | fixed rest hard; flexible feasible/infeasible; partial week; Saturday strength prohibition; original candidate retained |
| Sequence/protection | `test_sequence_constraints.py`, `test_physiological_state.py`, `test_continuous_sequence_enforcement_v3.py` | guards unchanged; shadow result cannot weaken guard; timing unknown remains unknown |
| R4/R5/R6 | `test_training_days.py`, `test_materialization_v3.py`, `test_rowing_quality_v3.py` | exact conservation, locked authority, labelled prospective demand, R6 authority retained |
| Acceptance | `test_prescription_acceptance.py`, `test_controlled_prescription_integration.py` | hard failure blocks; material unknown reviews; nonessential unknown can remain provisional; no parallel acceptance |
| Production-shaped diagnostic | `test_v3_diagnostic.py` plus R9H.0.1 fixture | flexible-rest conflict visible, Saturday prohibition enforced, no allocation mutation |

Every task must test diagnostic-only/no-persistence behavior, determinism, original fingerprint retention, and unchanged baseline R2–R6 fields except approved additive diagnostics. Full Python/browser regression is post-integration, not an F.5c.0 action.

## 10. Deferred responsibilities and review gate

Deferred: F.5c.D recovery-aware R4 distribution and flexible-rest selection; F.5c.E independent recovery feasibility/final-acceptance integration; F.5d upstream revision/reconstruction; F.6 blocks/strength purposes; F.7 intensity accounting; F.8 targets/monitoring; F.9 assessment scheduling/feedback; richer profile controls, timing/timezone and permission provenance; routing cutover; readiness UI; medical logic; lifting prescriptions; demographic correction. Current canonical race-demand fields do not support OP-18 envelope classification, and no authoritative cycle persistence, health-return detail, or reference-dose selection has been added.

Before F.5c.A begins, project-owner review must approve this mapping, contract/status meanings, materiality approach, configuration boundary, and diagnostic/advisory scope. Technical review must confirm the R4/R6 seam and that E reaches the existing final acceptance path without duplicating it.
