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

**D.A/D.A.1 status (November 29, 2026):** technical audit and refined implementation design complete in `RECOVERY_AWARE_CALENDAR_DISTRIBUTION_IMPLEMENTATION_DESIGN.md`. D.A.1 records DA-01–DA-05 and exact dependency, capacity-proof, search, comparison, authority/lineage, acceptance, and benchmark refinements pending final owner confirmation. It makes no runtime change. D.B remains blocked on the listed D.A.1 owner decisions.

**D.B status (complete, diagnostic-only):** the history/authority-only canonical ledger supports immutable pre-R4 recovery demand, independent recovery intent, protection requirements, dated constraints, sequence context and candidate projection. R4 performs a bounded, conserved candidate replay (37 evaluations, 240 raw attempts, depth two) with existing capacity, fixed-rest, combination-ceiling and sequence safeguards, without R5/R6. Completed matched-finding, reconciliation/acceptance, proof, benchmark, and documentation work is summarized in `RECOVERY_AWARE_DB_ENGINEERING_CLOSEOUT.md`. D.B may retain an original calendar or select an evidence-qualified placement alternative; it does not establish physiological compatibility, independent recovery feasibility, or an upstream workload revision.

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

### F.6.0 prospective developmental-demand evidence closeout

The original D.B.2c strength-relocation dependency was that prospective R4 strength components had no supported way to carry detailed purpose, relative loading, muscular demand, neuromuscular demand, familiarity, provenance, or uncertainty into candidate-local recovery characterization. The owner authorized a limited sequencing adjustment, F.6.0, to add only this evidence transport and existing-semantics characterization before continuing naturally supported coaching evaluation. It neither creates a strength prescription model nor changes R2/R3 dose, sequence policy, acceptance, or candidate-selection policy.

`prospective_developmental_demand_evidence` is an optional, lineage-keyed attachment. A key must exactly match an original R4 `source_lineage_id`; unmatched lineage is rejected rather than attached to another component. The supported fields are `strength_familiar` and `explosive_strength` (booleans); `developmental_role` (`primary_developmental`, `supporting_developmental`, `maintenance`, `technical`, `recovery`, `optional_supplemental`, or `unknown`); `strength_purpose_subtype`; `relative_loading` (`unknown`, `low`, `moderate`, or `high`); `muscular_demand_qualification` (`known`, `unknown`, `not_applicable`, or `not_substantial_by_default`); `neuromuscular_demand_qualification` (`known`, `unknown`, or `not_applicable`); plus string-sequence `evidence_provenance` and `uncertainty`. Absent attachment remains backward-compatible and unknown. Unsupported fields, types, values, and unmatched lineages are explicit validation errors; no attachment is silently attached to an unrelated component.

Normalization sorts fields and lineage keys, de-duplicates and sorts provenance/uncertainty text, and returns recursively immutable mappings/tuples. Thus representation is deterministic regardless of mapping insertion order. There is deliberately no structural conflict rule between developmental purpose and relative loading: for example, mobility/stability plus high relative loading is retained as two supplied dimensions for characterization, not categorically rejected. Genuine invalid vocabulary remains invalid; conflicting or unusable evidence is never converted into a favorable physiological finding.

The normalized attachment follows the stable component lineage through canonical prospective candidate projection. A relocation replaces the prior prospective exposure for that lineage rather than duplicating physical duration or evidence. `RecoveryDemandContext` preserves the supplied descriptors, provenance and uncertainty, and reuses existing muscular/neuromuscular dimension semantics where a supported qualification is present. `ProtectionRequirements` reuses its existing purpose/interaction characterization: familiar maintenance strength with easy endurance may be conditionally compatible; mobility/stability is technical context; explosive strength beside peak-power rowing yields the existing overlap consideration; unsupported or absent purpose/demand remains unresolved. Historical and authoritative exposures remain immutable shared evidence.

These are evidence-qualified distinctions only. **Known demand does not establish demand magnitude; relative loading does not establish a recovery interval; conditional compatibility does not establish physiological suitability; developmental purpose does not override other supported demand evidence; and this attachment does not establish combination authorization or calendar-selection superiority.** No numerical score, threshold, recovery interval, compatibility matrix, or acceptance authority was added.

Remaining F.6/R9H work includes richer athlete/coach interfaces, generated-workout developmental-role assignment, detailed strength programming/loading/familiarity evidence where not supplied, timing/separation, race episode demand, assessment authority and schedule context, and natural coaching-selection evidence. EC-01–EC-10 and the approved coaching principles remain unchanged.

### D.B.2 contextual-comparison closeout

D.B.2 now constructs immutable candidate-local findings from projected exposures and existing protection semantics, compares only matched evidence, removes dominated candidates only on supported dominance, and retains material uncertainty. Naturally supported selection is demonstrated only for separating an explicit explosive-strength/PP-rowing overlap by moving either eligible strength or eligible PP-rowing. Primary easy endurance is material but not automatically favorable; a supported developmental role is not placement suitability. Purposeful combinations remain provisional preference selections, not demonstrated physiological benefits. Fixed competition and assessment records remain preserved through candidate projection; unknown event demand, assessment full-session duration, timing, effort/authority context, and recurring external-coach structure remain unresolved.

No D.B.2 result establishes independent recovery feasibility, final acceptance, global optimality, a mandatory alternation pattern, or a universal recovery interval. Future owners: directional primary-easy and richer prospective roles/strength evidence (F.6/D.B.2c); timing, race episode demand and external coached commitments (R9H); assessment context (F.9/R9H); independent recovery feasibility (F.5c.E); and upstream dose/composition reconciliation (F.5d). EC-01–EC-10 remain unchanged.

### D.B.3a daily-context accounting and reporting closeout

`RecoveryDailyPlacementContext` is now immutable, deterministic and candidate-local. It reports available capacity and explicit gross/net semantics, fixed rest versus unavailability, known active physical minutes plus `active_physical_minutes_complete`, fixed-authority and generated subtotals, unallocated capacity, active IDs/roles, explicit active-recovery purpose, and historical-uncompleted audit IDs/count. Gross capacity subtracts known fixed commitments once; independently established net capacity is retained without a second subtraction. Unknown-duration authority stays a known physical occurrence, never receives invented minutes, makes minute completeness false and makes gross remaining capacity unresolved.

The active-demand cleanup separates `coverage.anticipated_exposure_count` from `coverage.historical_uncompleted_audit_count`. Planned-uncompleted prescriptions remain in the canonical ledger and audit reporting but do not contribute active anticipated count, active physical minutes, or active developmental-role inventory. Empty availability, unavailable time, and easy endurance do not silently become recovery or actual rest. Candidate projection creates independent daily contexts for the original and each bounded evaluated alternative; moves preserve component identity, lineage, category, modality, allocation segment, duration and F.6.0 attachment while completed history, commitments and assessment evidence remain shared. This is diagnostic-only and does not change selection authority, R5/R6 invocation, reconciliation or acceptance. D.B.3b retains the complete-rest capacity proof; D.B.3c and later handoff/acceptance work remain outstanding.

### D.B.3b.1 complete-rest accounting

`CompleteRestPeriodAccounting` now supplies immutable, deterministic candidate-local allocation-period reporting before any capacity proof. It distinguishes fixed complete rest, contract-supported planned opportunity, additional flexible preference, empty eligible capacity, movable generated work, authoritative/unknown physical commitments, active recovery, easy endurance, unavailable dates, historical audit-only records and explicit fixed-rest conflicts. Flexible preference remains non-hard; fixed rest is not double-counted unless the source contract explicitly says it satisfies the flexible request; and partial periods are not prorated. Capacity evidence preserves gross/net accounting, unknown-duration completeness and unallocated-capacity semantics. This package does not prove aggregate compatibility, select a rest date, change candidate selection, dose, reconciliation or acceptance; those remain D.B.3b.2/D.B.3c/F.5d work.

### D.C.4f partial-calendar-week flexible-rest applicability correction

Allocation-segment `period_coverage` remains a daily-context completeness signal; it is not evidence that the segment covers a complete calendar week. `CompleteRestPeriodAccounting` now reports the separate `calendar_week_coverage` and `flexible_rest_applicability` fields. If a segment does not contain a full Monday–Sunday calendar week and no fixed or otherwise established evidence satisfies the requested weekly rest, the requested weekly amount remains visible but `additional_flexible_rest_requested` is unresolved rather than prorated or reserved. Accordingly, the capacity proof does not deduct a flexible-rest day or emit an unconditional flexible-rest shortfall from that incomplete week; contextual findings do not describe the generic flexible weekly-rest preference as supported on that basis. Fixed/rest commitment evidence still has its established effect, and a separately supplied supported independent upper bound may still prove a shortfall without relying on the unresolved weekly request. This correction is diagnostic accounting and evidence classification only: it does not change prescription totals, R4 search bounds, placement authority, reconciliation/acceptance authority, public schema, routing, persistence, or the no-R5/R6 search boundary.

### D.B.3b.2 optimistic capacity proof

`CompleteRestCapacityProof` now produces immutable allocation-period upper-bound evidence. It compares authorized generated workload with capacity on an equivalent gross or net basis, reserves the lowest-capacity legally reservable dates only for the mathematical upper bound, and keeps the witness separate from actual R4 placement. It classifies supported preference satisfaction, proven aggregate shortfall, insufficient reservable dates, unresolved evidence, and sufficient aggregate capacity with placement/recovery still unproven. Gross capacity subtracts known commitments once; net capacity does not double-subtract; unknown-duration authority remains unresolved for gross but can coexist with independently established net capacity. A daily-context-complete allocation segment that is only a partial calendar week retains unresolved weekly-rest applicability unless established evidence satisfies it; partial or fixed-rest-counting uncertainty is retained unless an explicit supported independent upper bound proves a shortfall. This remains descriptive and cannot select, revise, reconcile, accept, or reduce a prescription.

### D.B.3b.3 integrated capacity-proof verification

Focused R4 verification now confirms that the proof is constructed from each candidate's immutable daily context and rest accounting, uses the generated authorized workload without changing it, and remains candidate-independent when a move preserves that workload and the legally usable capacity set. The runtime fixture records a 501-minute workload, a 460-minute upper bound after reserving one 70-minute date, and a 41-minute proven aggregate shortfall; a 450-minute variant remains aggregate-sufficient while placement stays unproven. Separate focused cases retain multiple-rest, fixed-rest, unavailable-date, partial-period, unknown-duration authority, independently established net-capacity, insufficient-date and fixed-rest-counting outcomes. The proof stays separate from hard eligibility/search reporting and cannot suppress an independently supported strength-placement selection, recommend dose reduction, establish feasibility, or confer acceptance.

### D.B.3c.1 recovery-specific contextual findings

Candidate construction now turns the existing immutable daily placement context, complete-rest accounting and optimistic proof into bounded `ContextualFinding` records. Stable allocation-period and date semantic IDs represent flexible-rest preference, supported planned opportunity, fixed/available/physical daily context, unresolved fixed-rest or partial-period semantics, and the capacity-proof classification. A supported planned opportunity can show a contextual calendar benefit when it satisfies an applicable flexible preference; it never establishes physiological adequacy, makes the preference hard, or makes extra rest automatically favorable. Active recovery remains physical training, primary/supporting easy endurance remains developmental rather than inferred recovery, unavailable time is not rest, and an unknown-duration commitment excludes rest while retaining uncertainty. A capacity shortfall is visible as a candidate-independent concern when workload/capacity are conserved; sufficient capacity is explicitly not recovery feasibility. These findings use the existing comparison semantics only: D.B.3c.1 introduces no selection rule, dose action, reconciliation, or acceptance behavior.

### D.B.3c.2 joint developmental and recovery comparison

The existing comparator now receives matched recovery evidence without weakening material-uncertainty or unmatched-evidence protection. An explicitly configured planned-rest date is represented for every candidate: it is a supported concern when an applicable preference cannot use that date and supported favorable when the candidate makes it a supported opportunity. This corrects an omission rather than treating newly introduced evidence as harmless. Capacity-proof confirmation of the same preference is deliberately `not_evaluated`, preventing duplicate recovery benefit; proof shortfall remains a separately matched, candidate-independent concern. Thus the ordinary comparator can select a candidate that satisfies an applicable planned flexible-rest preference when there is no supported disadvantage or unresolved comparison, while extra unallocated time after an already satisfied preference supplies no improvement. Existing hard eligibility, developmental concerns, unknown suitability, authoritative commitments, sequence constraints and bounded-search behavior remain before/alongside comparison; none are overridden by rest evidence.

### D.B.3c.3 final recovery-placement diagnostics

`recovery_placement_result` is now a bounded, deterministic summary of the existing placement payload: public original/selected identities, original/selected component-date mappings, exact physical and allocation-segment conservation, selected comparison, selection status, search coverage and explicit limitations that selection is neither recovery feasibility nor acceptance. `recovery_reconciliation_evidence` carries only actionable diagnostic references for proven capacity shortfall, insufficient eligible rest dates, unresolved capacity/rest semantics and selected comparative uncertainty. It preserves allocation-period identity, provenance and limitations with `diagnostic_only_reconciliation_not_started`; D.B.4 alone owns any reconciliation decision. The full payload retains per-candidate daily contexts, rest accounting/proof, contextual findings, eligibility and bounded projection summaries without duplicating those structures in the result summary. D.B.5 remains responsible for payload/performance benchmarking.

**D.B.5.2 status (November 30, 2026):** the accepted 52 primary configuration
records and final engineering assessment are retained in
`RECOVERY_AWARE_DB_SEARCH_FINAL_COMPARATIVE_ASSESSMENT.md`. The evidence supports
retaining the production 37/24/12/240/depth-two limits for D.C and supervised-pilot
use. Later-period breadth and structural multi-operation limitations are documented,
not treated as feasibility failures; D.B.5.3 owns separate performance/serialization
measurement before any owner-reviewed search or payload change.

The final integrated fixture confirms the joint boundary: moving strength off an applicable planned-rest date creates a supported recovery improvement, while concentrating it with primary easy endurance introduces newly visible interaction uncertainty. The rest-improving alternative is not dominant and is not selected merely for freeing the date. This is an evidence-qualified trade-off, not a physiological verdict; other bounded eligible candidates may still be evaluated under the existing selector.

### D.B.4.1 structured recovery reconciliation handoff

`RecoveryReconciliationHandoff` now derives immutable, deterministic, de-duplicated records from the selected recovery-placement payload. Stable problem IDs distinguish proven aggregate capacity shortfall, insufficient eligible rest dates, unresolved capacity/rest semantics, material comparative uncertainty, material evidence limitations, nonessential uncertainty and bounded search limitation. Each record retains public original/selected candidate identity, period identity where applicable, finding identity, provenance, limitations, materiality, downstream owner and `diagnostic_only_reconciliation_not_started`. Proven shortfall retains its original workload/basis/upper-bound evidence in the referenced proof; it is never converted to a dose recommendation. The existing diagnostic output consumes these bounded records. D.B.4.1 structures evidence only: F.5c.E/F.5d and the future D.B.4.2 acceptance integration retain feasibility, upstream-reconsideration and acceptance authority.

### D.B.4.2 narrow sole-authority acceptance integration

The sole acceptance authority remains `build_prescription_acceptance_decision`. It now accepts the selected `RecoveryReconciliationHandoff` as additional decision evidence. Only selected-candidate records classified as material unresolved comparative/evidence requirements enter its existing `review_required` pathway, with the existing acceptance status and a traceable `recovery_reconciliation_review:<problem_id>` requirement. Proven flexible-rest capacity shortfall, insufficient eligible dates, unresolved scheduling preference semantics, nonessential uncertainty and bounded-search limitation remain informational unless another existing acceptance contract independently makes them applicable material requirements. No new acceptance state, recovery veto, hard-rest quota, workload action or final acceptance is introduced. The narrow rationale codes distinguish applicable material handoff evidence from informational handoff evidence; D.B.4.3 retains positive-path verification.

### D.B.4.3 positive acceptance-path verification

The structured handoff now distinguishes an *established acceptance requirement* from a material comparative label. Only selected-candidate material evidence carrying an explicit existing requirement enters `build_prescription_acceptance_decision`; all other comparative uncertainty, shared unknowns, flexible-rest shortfall, aggregate-capacity proof, bounded-search limitation and nonessential uncertainty remain traceable informational evidence unless another authority independently makes them applicable. The current established recovery case is unresolved demanding-double authorization, with the existing sequence-context provenance and `required_demanding_double_authorization` requirement. This does not authorize the combination or establish suitability.

The focused controlled-integration fixture confirms both branches with unchanged 500-minute proposal and passing R3 allocation, R4 calendar, R5 materialization, R6 feasibility, structural validation and conservation: the authorization-unknown branch is `review_required` with no final accepted prescription; the otherwise identical established/no-handoff control is the existing `provisional` final controlled acceptance. The sole acceptance authority remains `build_prescription_acceptance_decision`, after R4 selection and before controlled final integration; R5/R6 run once only for the selected calendar and never in candidate search. The handoff retains candidate IDs, period/finding identity where present, provenance, limitations, downstream owner, authority status, and explicit review scope. F.5c.E retains independent recovery feasibility and F.5d retains upstream workload reconsideration.

### D.B.5.1 integrated traceability

The complete requirement-to-test matrix, D.A audit mapping, D.B A–AD invariant grouping, deferred owners, and task-relevant cumulative inventory are maintained in [D.B traceability](RECOVERY_AWARE_DB_TRACEABILITY.md). It records only exact test-backed behavior and does not promote D.B’s diagnostic-only selection/proof evidence into recovery feasibility, upstream revision, persistence, or live-planner authority.

Potential implementation/test files, subject to each task audit: `training_exposure_ledger.py`, `training_demand_characterization.py`, `training_baseline_evidence.py`, `dated_constraints.py`, `training_days.py`, `sequence_constraints.py`, `materialization_v3.py`, `diagnostic_v3.py`, `prescription_acceptance.py`, `controlled_prescription_integration.py`, `training_policy.py`, and focused `tests/` modules. No planner routing, API production behavior, browser fixture, profile serialization, data migration, or live-plan change belongs here.

### F.5c.E.A independent recovery-feasibility contracts

E.A adds only the immutable typed evidence layer in `recovery_feasibility.py`:
relationship-level `RecoveryFeasibilityFinding`, explicitly declared `RecoveryFeasibilityCoverage`, deterministic `RecoveryFeasibilityAggregate`, and the diagnostic-only `RecoveryFeasibility` container. The seven dispositions distinguish supported scoped opportunity, established applicable infeasibility, material unresolved feasibility, nonessential uncertainty, supported nonapplicability, not evaluated, and structural-prevented aggregate evaluation. Findings preserve candidate/prescription identity, stable semantic identity, scope, relationship/requirement authority, dates and exposure/component/period references, provenance, evidence references, limitations, uncertainty, downstream owner, and only an already-established acceptance requirement reference.

The owner-approved E.D01–E.D05 boundaries are enforced: a positive finding needs established applicability and sufficient relevant evidence; aggregate positivity needs complete declared coverage plus affirmative evidence for every applicable required relationship; unrelated nonessential uncertainty does not cancel a scoped conclusion; a preference/advisory limitation does not become a required-feasibility failure; unknown applicability cannot become supported nonapplicability; and acceptance references cannot create authority. Structural failure prevents a meaningful aggregate but preserves independently supported local findings. Complete-rest/capacity proof and bounded-search records can be represented as evidence without rerunning arithmetic, reclassifying partial periods, claiming dose action, or treating bounded search as infeasibility.

E.A does not evaluate a selected candidate, invoke R4/R5/R6, alter R6, modify the V3/public diagnostic, create an acceptance decision, alter prescription/calendar/search behavior, add recurring external-workout contracts, or begin F.5d. E.B will populate these contracts only after an owner-approved selected-candidate evaluator design.

### F.5c.E.B selected-candidate evaluation foundation

E.B now supplies the first pure, post-selection population of E.A's immutable
contract. It consumes existing selected R3/R4/R5/R6 and recovery artifacts as typed
source inputs and evaluates identity, existing structural/conservation checks, R5
completeness, controlled dated hard constraints, and the existing R6
quality-composition envelope. Existing complete-rest proof/accounting,
reconciliation and bounded-search evidence are preserved without rerunning capacity
arithmetic, converting preference limits to hard failures, or making dose
recommendations. Canonical authority lineage is preserved; ambiguous
authoritative/prospective overlap remains unresolved.

The evaluator is intentionally standalone: it does not invoke R4/R5/R6, alter their
results, execute search, call acceptance, alter V3/public serialization, or
integrate with orchestration. Contextual/multidimensional recovery relationships are
explicitly declared `not_evaluated` for E.C, so E.B cannot claim comprehensive
recovery feasibility, physiological suitability, recovery clearance, or final
prescription acceptance. F.5d remains the sole future owner of upstream
prescription reconsideration.

**E.B.1 verification:** actual R3/R4/R5 partial/full/partial controls now verify
per-period proof identity, partial-week uncertainty, and deterministic E.B output.
The complete-week case reproduces the existing 502/530/460/42 proof. Known
authoritative duration remains lineage-preserved; unknown duration is an explicit
duration-dependent unresolved limitation. These controls neither promote flexible
rest to hard eligibility nor complete the E.C contextual relationship inventory.

### Externally coached training — recorded cross-milestone requirements

This is a future integration record, not authorization to add profile fields,
physiological policy, scheduler behavior, or new acceptance rules in D.B.

| Requirement | Future owner(s) | Current contract/limitation |
|---|---|---|
| EC-01 recurring externally coached workouts; EC-02 fixed versus flexible scheduling | F.5c.D/E, R9H | `AuthoritativeComponentFact` and dated constraints represent fixed dated authority; recurring external commitment serialization is not yet available. |
| EC-03 variable duration/repetitions/intensity; EC-05 elapsed versus physical/work/recovery duration | F.6, F.7, R9H | Ledger separates physical and known work duration, but no external-workout structure, repetition, or recovery model is inferred. |
| EC-04 seasonal anticipated-demand change; EC-08 anticipated versus completed reconciliation | F.5d, F.9, R9H | Prospective and completed ledger statuses are distinct; changing an external forecast needs an authorized upstream owner. |
| EC-06 include external physical/quality work without duplication | F.5c.D/E, F.7 | Stable authority/ledger identities and prospective replacement prevent double accounting where an authoritative component exists; recurring external quality authority is deferred. |
| EC-07 arrange generated work around applicable external demand | F.5c.D/E, F.6 | Existing sequence/dated-authority guards can protect known inputs; exact external demand remains unknown unless supplied by a future contract. |
| EC-09 reconsider remaining training after material external change | F.5d, F.9 | D.B may report a handoff only; it cannot revise R2/R3 or silently rebalance work. |
| EC-10 preserve unknown coach structure | F.6, F.7, R9H | Unknown duration, effort, timing, repetitions and recovery remain unknown; no equivalent generated quality session may be presumed or added automatically. |

Illustrative future use case: a recurring Saturday coached ergometer relay is a
fixed weekly external commitment, roughly 60 elapsed minutes early in a season
and 90 later, with variable 3–4-minute high-rate hard-but-repeatable efforts,
mixed active/passive recovery and variable repetitions. It is provisionally
TR-oriented with anaerobic contribution, but its intensity distribution is
unknown and the coach owns workout structure. Elapsed duration is not physical
training duration. A future integrated plan must account for its known quality
exposure without duplicating it as another generated equivalent session. This
example establishes neither athlete-specific policy nor present D.B authority.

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

Completed D.B scope is recovery-aware R4 distribution and flexible-rest selection within its diagnostic/acceptance-evidence boundary. Deferred: F.5c.E independent recovery feasibility/final-acceptance integration; F.5d upstream revision/reconstruction; remaining F.6 developmental prescription/strength-demand responsibilities; F.7 intensity accounting; F.8 targets/monitoring; F.9 assessment scheduling/feedback; richer athlete-facing timing, permission provenance, competition, and related R9H controls; readiness UI; medical logic; lifting prescriptions; and demographic correction. Current canonical race-demand fields do not support OP-18 envelope classification, and no authoritative cycle persistence, health-return detail, or reference-dose selection has been added.

Before F.5c.A begins, project-owner review must approve this mapping, contract/status meanings, materiality approach, configuration boundary, and diagnostic/advisory scope. Technical review must confirm the R4/R6 seam and that E reaches the existing final acceptance path without duplicating it.

**D.B.5.3 closeout (December 1, 2026):** local repeated search, component, complete
V3, endpoint-response-construction, and narrow phase-timing evidence is consolidated
in `RECOVERY_AWARE_DB_SEARCH_PERFORMANCE_RESULTS.md`. The evidence supports retaining
the current bounded search for D.C and a supervised pilot, not implementing an
optimization. The repository configuration establishes a 30-second API function
duration only; hosted effective duration, Fluid Compute/plan state, memory and
end-to-end latency remain owner-verification items. The public 28-day response is
about 0.53 MB locally, while the larger internal R4 evidence is excluded from that
response. These observations establish neither recovery feasibility nor a new
acceptance, routing, persistence, or production-performance authority.

**D.B.5.4 engineering closeout (December 1, 2026):** the accepted final D.B scope,
fixed production search configuration, benchmark/performance boundaries, deferred
engineering opportunities, D.C verification inventory, hosted-verification checklist,
and downstream ownership are consolidated in
`RECOVERY_AWARE_DB_ENGINEERING_CLOSEOUT.md`. D.B remains distribution and diagnostic
integration only: it does not establish independent recovery feasibility or authorize
upstream workload revision. No runtime, policy, API, deployment, or acceptance change
is part of this closeout.

## F.5c.E.C.1 documentation and traceability closeout

E.C.1 is the bounded, independent selected-candidate contextual-evidence layer in
`recovery_feasibility.py`; it is not a new placement, demand, recovery-clearance,
acceptance, or orchestration authority. It inventories relevant same-day and
adjacent-day rowing/strength relationships independently of emitted protection
findings, including cross-allocation-period relationships. Matching uses normalized
component/exposure identities. Consequently missing protection evidence stays as an
applicable `not_evaluated` relationship, and a builder-produced supported concern
does not become positive feasibility.

The completed controls cover F.6.0 attachment-to-ledger-to-demand-to-protection-to-E
propagation; conditional compatibility with familiarity qualification; relocation
nonapplicability; authorized/prohibited/unknown demanding-double states; completed
versus uncompleted history; known/unknown-duration authority; distinct versus
shared authoritative/generated lineage; primary easy-aerobic protection; actual R4
comparison independence; and deterministic source preservation. The integrated
partial/full/partial production reference preserves 372/502/265 minutes (1139
total), its 530/460/42 capacity proof, F.5d-owned flexible-rest preference
limitation, and unresolved partial-week applicability.

The detailed E01–E20 source-and-test traceability is maintained in
`RECOVERY_FEASIBILITY_IMPLEMENTATION_DESIGN.md`. It records actual completed test
evidence only. E.C.2 remains responsible for complete-rest opportunity, active
recovery suitability, cumulative demand, and continuous recovery relationships;
E.C.3 for cycles, consolidation, competition, assessments, interruptions, and
special episodes; and E.D for aggregate feasibility/reconciliation semantics. An
obligation to evaluate a contextual relationship is not automatically a
physiological requirement, and protecting a primary developmental stimulus does not
itself establish a conflicting demand. No E.C.1 result establishes final recovery
feasibility, acceptance, or an upstream prescription action.

## F.5c.E.C.2 documentation and traceability closeout

E.C.2 completes bounded independent evidence for complete-rest opportunities, documented active recovery, continuous cumulative demand, and contextual recovery sequences. It reuses the canonical ledger, demand/protection/intent evidence, daily placement context, and existing rest accounting/proof; it does not modify R2/R3/R4/R5/R6, acceptance, orchestration, or public diagnostics.

Supported planned complete rest remains an opportunity rather than demonstrated physiological recovery. Empty/unavailable dates, unknown physical occurrence/duration, fixed-rest conflicts, flexible preference proofs, and unresolved partial-period obligations retain their existing meanings. Active recovery is physical training; explicit recovery purpose is not low intensity, and documented recovery-oriented activity is not established contextual suitability. Ordinary easy-aerobic work remains developmental. No complete-rest or active-recovery reset, cumulative-demand threshold, persistence/decay model, recovery interval, score, or clearance is inferred; missing activity does not establish rest and missing physiology is not established infeasibility.

Completed historical, authoritative, and prospective exposure remain continuous across allocation boundaries. Adjacent-day and one-intervening-date sequence limits are computational/evidence scope boundaries, not physiological persistence limits. Advisory unresolved cumulative/sequence evidence is not a mandatory prescription requirement. No new acceptance or prescription-modification authority is introduced.

The integrated 1139-minute partial/full/partial reference retains three allocation periods, E.C.1 developmental protection, exact exposure identity, the 530/460/42 flexible-rest proof with F5d ownership, and two unresolved partial periods. Its aggregate remains materially unresolved; repeat evaluation is deterministic and input-preserving. Detailed E21–E32 traceability and exact runtime controls are in `RECOVERY_FEASIBILITY_IMPLEMENTATION_DESIGN.md`.

E.C.3 remains responsible for developmental cycles, consolidation, competition, assessments, interruptions, and special episodes. E.D remains deferred for aggregate-feasibility/reconciliation semantics and must not convert E.C.2 advisory evidence into acceptance or upstream revision authority.

## F.5c.E.C.3 documentation and traceability closeout

E.C.3 completes the pure selected-candidate contextual-evidence adapters for
developmental cycle/consolidation, competition/connected episodes, performance
assessment, and interruption/restoration.  It uses existing recovery intent,
canonical ledger, demand, protection, dated/sequence, and allocation evidence only.
It does not run or alter R2/R3/R4/R5/R6, search, acceptance, orchestration, or
public serialization.

Cycle position and developmental accumulation remain intent/context, not readiness.
Consolidation and restoration can preserve a supported *relative* physical-duration
comparison only against an established comparable reference; missing reference
evidence remains unresolved, and a duration reduction does not prove physiological
demand reduction, recovery, or readiness.  Documented interruption is distinct from
sparse history; health-return context retains the existing restriction pathway;
planned-uncompleted work remains audit evidence without completed-demand or catch-up
obligation.

The accepted race metadata propagation correction preserves `race_exposure`,
`race_demand`, `episode_id`, and `priority` from the canonical ledger through
`RecoveryDemandContext`.  OP-18 stays advisory/shadow context and OP-19 stays
connected-event identity context: priority remains separate from physical demand,
known/unknown duration remains explicit, no event workload is duplicated, and taper
or restriction expiry establishes neither readiness nor clearance.  Existing applied
post-race guards remain hard when supplied by existing validation evidence.

Assessment protocol and maximal/submaximal/unspecified effort remain scoped
protection evidence.  Measurement duration is not total physical-session duration;
shared lineage remains unresolved rather than duplicate workload; planned-uncompleted
assessments remain audit-only.  No assessment policy, target, recovery interval, or
acceptance requirement is introduced.

The integrated partial/full/partial R3/R4/R5 reference preserves 372/502/265
physical minutes (1139 total), three allocation identities, a 1200-minute comparable
reference (61-minute relative duration difference), E.C.1 protection, E.C.2
opportunity/continuous-demand evidence, the 530/460/42 flexible-rest proof with
F5d ownership, and two unresolved partial periods.  Its aggregate remains materially
unresolved.  Repeated evaluation is deterministic and input-preserving.

Detailed E33–E46 implementation/test traceability and E.D interpretation deferrals
are recorded in `RECOVERY_FEASIBILITY_IMPLEMENTATION_DESIGN.md`.  E.D remains the
future owner of aggregate/reconciliation interpretation: coverage is not a
physiological requirement; primary-stimulus/assessment protection is not a proven
conflict; non-rest is not an independent rest obligation; active-recovery opportunity
is not suitability; advisory cumulative uncertainty is not mandatory feasibility;
relative duration/intents are not readiness; and materiality does not create
prescription-reconsideration authority.

## F.5c.E.D documentation and traceability closeout

E.D is complete as a pure aggregate/reconciliation evidence layer.  It verifies
complete declared required coverage, rejects undeclared hard/required findings, and
derives coverage from concrete contextual requirements after removing the obsolete
unconditional E.B contextual sentinel.  The actual aggregate controls establish:
complete required support remains scoped positive alongside advisory uncertainty or
a flexible-rest preference limitation; unresolved mandatory evidence remains
material; hard conflict takes precedence; developmental protection is not conflict;
missing coverage and empty scope are not positive; and supported nonapplicability is
distinct from no evaluation.  None of those outcomes establishes comprehensive
recovery, physiological readiness, a prescription change, or final acceptance.

The E-to-D.B adapter preserves existing semantic problem identity, provenance,
ownership, and the existing demanding-double acceptance mapping.  It associates E
evidence with existing problems, creates diagnostic-only records only for declared
coverage gaps, and does not create actionable records from advisory suitability
uncertainty, supported opportunities, developmental concerns, or an already visible
hard conflict.  Bounded search remains non-global-optimum evidence rather than
global infeasibility.

The integrated reference still conserves 372/502/265 physical minutes (1139 total)
across three allocation periods.  It retains the 530 gross/460 protected-rest bound,
the 42-minute flexible-rest preference shortfall and its F5d owner, two unresolved
unprorated partial periods, the 1200-minute comparable reference, and the 61-minute
relative duration reduction.  Its aggregate remains
`material_unresolved_feasibility` because concrete partial-period mandatory
relationships remain unresolved.  The preference shortfall is not promoted to a
hard violation; its one existing reconciliation record receives E evidence without
creating an acceptance requirement.  Repeated evaluation is deterministic and does
not mutate upstream artifacts.

The source/test matrix E47–E54 is in
`RECOVERY_FEASIBILITY_IMPLEMENTATION_DESIGN.md`.  E.E must only integrate bounded
pure evidence into the existing V3 diagnostic pathway.  E.F must integrate only
explicitly authorized existing acceptance requirements through the sole existing
acceptance authority; it must not promote advisory, preference, diagnostic-only, or
unresolved partial-period evidence into acceptance.  F5d retains authorized
problem-specific upstream reconsideration: neither a mathematical shortfall nor
advisory uncertainty authorizes automatic workload subtraction.  No R2/R3/R4/R5/R6,
acceptance, orchestration, routing, persistence, or public serialization behavior
changes in this closeout.

## F.5c.E.E V3 diagnostic integration closeout

E.E is complete as bounded diagnostic integration only.  V3 constructs the immutable
selected-candidate `RecoveryFeasibility` after existing R6 execution, prescription
acceptance, and controlled prescription integration.  It reuses the finalized R3/R4/
R5/R6 and recovery artifacts, the existing D.B handoff, and a deterministic
`r2-r3:sha256` prescription fingerprint.  The fingerprint identifies prescription
content; selected placement remains a distinct candidate identity.  E neither reruns
nor modifies R2–R6 and is not supplied to acceptance or controlled integration.

The bounded public `recovery_feasibility` field includes the evaluator version,
fingerprint, selected candidate, coverage, aggregate, all scoped findings, authority,
applicability, disposition, provenance, limitations, uncertainty, established
acceptance references, and compact reconciliation associations.  The existing public
D.B handoff is preserved unchanged.  Raw candidate projections, candidate-local
contexts, private search state, duplicate full handoffs, and full upstream artifacts
remain excluded.  The authenticated developer route remains read-only, no-store, and
deterministic; no live V2, routing, persistence, planner, policy, or acceptance
behavior changed.

The accepted November 16–December 13, 2026 representative reference has four
allocation periods and conserves 1,200 physical minutes across R2/R3/R4/R5.  It is
structurally `PASS`, conserves exactly, and has four successful R6 results.  E
records `material_unresolved_feasibility` despite 66/66 required relationships being
evaluated: complete declared coverage is not affirmative required-scope feasibility.
It contains 106 findings (57 material unresolved, 13 supported opportunity, 28
supported not applicable, eight not evaluated), with 92 advisory, nine required,
four preference, and one hard finding; it has five compact reconciliation
associations.  Existing acceptance remains `review_required` and controlled
integration remains `unresolved_candidate_pending_reconciliation`.

Matched compact local JSON measured 604,552 bytes without E and 776,876 with E
(+172,324 bytes, 28.504%); E is 172,300 bytes.  Findings account for 144,128 bytes,
aggregate 15,364, coverage 8,093, and associations 4,390.  The actual constructed
JSONResponse body was 776,821 bytes.  The measured E evaluator was 67.044 ms,
adapter increment 0.2245 ms, FastAPI normalization 33.207 ms, response construction
3.755 ms, complete diagnostic 14,035.754 ms, R3 2,783.721 ms, R4 11,023.606 ms,
and R5 122.472 ms.  These are local synthetic direct-construction observations, not
matched pre-E full-runtime, hosted, persistence-snapshot, network, memory, or
concurrency measurements; no optimization or search/payload change is authorized.

E55–E62 traceability in `RECOVERY_FEASIBILITY_IMPLEMENTATION_DESIGN.md` links the
V3 insertion, fingerprint, bounded public adapter, handoff association boundary,
authenticated endpoint, representative measurement, isolation, and deterministic
absent-internal compatibility controls.  E.F remains deferred to owner review of
actual acceptance dependencies.  It must retain the sole existing acceptance
authority, the existing demanding-double and hard-conflict mappings, immutable R6,
original reconciliation identities, and F5d ownership.  It must not promote advisory
uncertainty, developmental protection, preference limits, missing evaluation coverage,
or unresolved partial-period rest applicability into acceptance.  The representative
eight `not_evaluated` findings are distinct from missing declared required coverage;
the one hard finding and five reconciliation associations are diagnostic questions,
not new mandatory actions.

## F.5c.E.F acceptance integration closeout

E.F is complete.  E now executes once after finalized selected R4/R5/R6 evidence
and validation inputs but before the sole `build_prescription_acceptance_decision`
call.  It reuses immutable R6 results and the deterministic R2/R3 prescription
fingerprint, does not rerun R2--R6, and does not modify prescription or placement.
Its reconciliation adapter creates an acceptance-facing canonical view keyed by the
existing D.B `problem_id`; original D.B records remain separately preserved, retain
their source evidence and informational status, and receive E associations without
duplicate actionable records.  Controlled integration remains unchanged.

Only the existing `required_demanding_double_authorization` reference is allowed
from E into the current acceptance checks.  Unknown selected demanding-double
authorization contributes exactly one existing review reason; authorized evidence
does not create that requirement and does not claim compatibility or readiness.
No E aggregate, required-coverage, advisory, developmental-protection, local
opportunity, preference, partial-period, bounded-search, or diagnostic-only record
creates acceptance authority.  Dated hard constraints, structural/conservation, and
R6 retain their independent existing pathways, while flexible-rest/capacity evidence
retains F5d ownership.

The accepted Nov. 16--Dec. 13 representative preserves four periods, 1,200 conserved
minutes, structural `PASS`, four successful R6 outcomes, 106 E findings, 66/66
required evaluations, the original four acceptance review reasons, and exactly one
additional authorized demanding-double reason.  Its acceptance remains
`review_required`; controlled integration remains
`unresolved_candidate_pending_reconciliation`.  The public original D.B handoff and
bounded deterministic E serialization are unchanged.  The E.F.2 conflict fixture
preserves contradictory D.B classification/materiality/applicability/provenance,
attaches E evidence, and introduces no affirmative conclusion or review requirement.

Traceability E63--E70 is recorded in
`RECOVERY_FEASIBILITY_IMPLEMENTATION_DESIGN.md`.  E.G is limited to owner-authorized
full regression, selective staging/deployment, hosted identity and persisted-athlete
diagnostic verification, and performance/authority review.  F5d alone may later
perform authorized problem-specific upstream reconsideration; it must not subtract
workload automatically for capacity shortfall or advisory uncertainty, and it retains
the existing sole acceptance authority.
