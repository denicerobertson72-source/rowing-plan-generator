# D.B integrated requirements traceability

This appendix records D.B implementation evidence only. It does not amend the approved recovery-aware specification, RD-01–RD-74, or EC-01–EC-10. “Pass” means the named focused assertion has completed; it is not an independent recovery-feasibility, live-planner, persistence, or upstream prescription decision.

## D.A technical audit

| ID | Implemented contract | Exact verification | Type/result | Limitation/owner |
|---|---|---|---|---|
| DA-T01 | `generate_v3_diagnostic_report` supplies immutable pre-placement context to R4; R5/R6 remain downstream | `test_preplacement_recovery_bundle_is_constructed_before_r4_and_core_plan_is_equivalent_without_flexible_rest`; `test_recovery_placement_is_bounded_conserved_and_never_materializes_candidates` | integration, pass | no live routing |
| DA-T02 | `CompleteRestPeriodAccounting` and `CompleteRestCapacityProof` use same-basis gross/net evidence | `test_complete_rest_capacity_proof_reference_bounds_and_evidence_limits`; `test_complete_rest_capacity_proof_gross_net_equivalence_and_unknown_duration_behavior` | runtime/contract, pass | E/F.5d own feasibility/revision |
| DA-T03 | canonical identity, deduplication, 37/240/depth-two bounds | `test_recovery_candidate_two_operation_paths_have_canonical_order_invariance`; `test_recovery_placement_is_bounded_conserved_and_never_materializes_candidates` | runtime, pass | sensitivity benchmarks D.B.5.2 |
| DA-T04 | matched `ContextualFinding` comparison, no score/priority order | `test_comparator_requires_supported_improvement_and_preserves_material_uncertainty`; `test_comparator_records_competing_advantages_as_incomparable_without_a_priority_order` | contract, pass | no independent physiology |
| DA-T05–06 | R4-only placement, immutable lineage projection, authority preserved | `test_candidate_projection_replaces_moved_lineage_without_mutating_canonical_evidence`; `test_r4_candidate_daily_contexts_are_isolated_and_preserve_canonical_evidence` | runtime, pass | no split/merge |
| DA-T07 | selected handoff reaches sole acceptance authority | `test_selected_unresolved_demanding_double_authorization_requires_review_after_all_controlled_checks_pass` | controlled integration, pass | E/F.5d own later decisions |
| DA-T08 | deterministic bounded diagnostic evidence and explicit test anchors | `test_recovery_reconciliation_handoff_is_immutable_deterministic_and_deduplicated`; bounded-search test above | contract/runtime, pass | performance/payload benchmarks D.B.5.2/5.3 |

## D.B work-package matrix

| Requirement group | Implemented contract | Exact test evidence | Type/result | Deferred limitation/owner |
|---|---|---|---|---|
| D.B.0 canonical exposure/pre-placement | history/authority ledger, recovery demand/intent/protection before R4 | `test_preplacement_recovery_bundle_is_constructed_before_r4_and_core_plan_is_equivalent_without_flexible_rest`; `test_preplacement_characterizes_existing_evidence_without_generated_candidate_or_fatigue_score` | integration, pass | no readiness/private data |
| D.B.1 A–N eligibility, authority, conservation | candidate projection/replay and existing sequence/capacity/combination guards | `test_recovery_candidate_runtime_allows_generated_strength_relocation_with_exact_conservation`; `test_recovery_candidate_runtime_allows_quality_rowing_relocation_without_r5_or_r6`; `test_recovery_candidate_two_operation_paths_have_canonical_order_invariance`; `test_recovery_candidate_strength_relocation_replays_historical_sequence_guard_across_week_boundary`; `test_recovery_candidate_preserves_unknown_demanding_double_authorization` | runtime, pass | no new guards |
| D.B.2a A–K contextual findings | immutable normalized findings and candidate-local relationship reconstruction | `test_contextual_finding_is_deeply_normalized_immutable_and_deterministic`; `test_contextual_finding_accepts_each_contract_evidence_state`; `test_r4_constructs_candidate_specific_recovery_contextual_findings` | contract/runtime, pass | missing evidence stays unknown |
| D.B.2b A–R comparison/selection | supported dominance, incomparability, retention, deterministic provisional selection | `test_recovery_runtime_selects_supported_dominator_over_earlier_improving_candidate`; `test_recovery_selection_retains_original_when_eligible_moves_have_no_supported_reason`; comparator tests above | runtime/contract, pass | no global optimum claim |
| F.6.0 A–N evidence prerequisite | lineage-keyed immutable prospective strength attachment and existing-semantics characterization | `test_prospective_attachment_validates_freezes_and_canonicalizes`; `test_candidate_projection_preserves_explicit_prospective_strength_demand_evidence_when_moved`; `test_differentiated_strength_evidence_uses_the_production_characterization_path`; `test_differentiated_strength_attachment_rejects_invalid_values_without_cross_field_conflict` | production-path, pass | richer F.6/R9H data deferred |
| D.B.2c natural selection | explosive strength/quality separation and primary-easy materiality | `test_r4_selects_naturally_supported_explosive_strength_peak_power_separation`; `test_r4_selects_naturally_supported_quality_rowing_peak_power_separation`; `test_r4_primary_easy_endurance_is_material_but_has_no_unsupported_directional_selection` | natural runtime, pass | no universal spacing/feasibility inference |
| D.B.3a A–O daily context | gross/net accounting; active versus audit evidence; candidate isolation | `test_daily_context_gross_net_unknown_and_over_capacity_accounting`; `test_daily_context_distinguishes_rest_availability_purpose_and_historical_audit_evidence`; `test_mixed_status_daily_context_and_recovery_demand_exclude_historical_uncompleted_from_active_reporting`; `test_r4_candidate_daily_contexts_are_isolated_and_preserve_canonical_evidence` | production-path, pass | unavailable is not rest |
| D.B.3b proof | complete-rest classifications and candidate-independent upper bound | four `test_complete_rest_*`/`test_r4_runtime_complete_rest_proof_*` tests named above | runtime, pass | proof is not calendar feasibility |
| D.B.3c comparison/result | matched rest evidence, trade-offs, bounded result and reconciliation references | `test_r4_does_not_select_additional_rest_beyond_supported_preference`; `test_r4_keeps_competing_rest_benefit_and_new_primary_easy_uncertainty_visible`; `test_recovery_reconciliation_handoff_is_immutable_deterministic_and_deduplicated` | runtime, pass | no acceptance or recovery verdict |
| D.B.4 A–V reconciliation/acceptance | structured selected handoff; sole-authority requirement routing; matched positive control | `test_recovery_reconciliation_evidence_uses_existing_acceptance_materiality_pathway`; `test_comparative_material_uncertainty_requires_an_established_acceptance_requirement`; `test_selected_unresolved_demanding_double_authorization_requires_review_after_all_controlled_checks_pass` | controlled integration, pass | F.5c.E/F.5d own action |

## Consolidated A–AD invariants

| IDs | Test-backed assertion set |
|---|---|
| A–C | ledger identity/status and inactive-history exclusion: `test_completed_history_and_generated_calendar_remain_continuous_across_sunday_monday_boundary`, `test_planned_or_cancelled_work_never_receives_completed_credit_and_reported_baseline_stays_undated`, mixed-status daily-context test above |
| D–F | independent intent, candidate-local evidence, hard eligibility: pre-placement bundle test; `test_recovery_candidate_rejects_existing_maximum_combined_day_restriction`; sequence replay tests |
| G–H | gross/net/no double subtraction and unknown duration: daily gross/net and complete-rest gross/net tests |
| I–M | stable finding identity, natural improvements, trade-off/uncertainty: contextual finding immutability/comparator tests; explosive/quality/primary-easy tests; competing-rest test |
| N–P | dominance, deterministic provisional selection, original retention: dominator, provisional-combination, and original-retention tests |
| Q–R | complete-rest accounting/proof classifications: complete-rest accounting/proof tests and reconciliation handoff test |
| S–W | conservation, immutability, authority/sequence, dedup/order, bounds/no R5/R6: projection/daily-isolation, sequence, two-path order, and bounded-placement tests |
| X–AB | structured handoff, sole acceptance, positive/control, acceptance-specific materiality: D.B.4 tests above |
| AC–AD | diagnostic/private-data/live-planner isolation and no upstream revision: `test_recovery_demand_context_is_additive_and_leaves_r2_through_acceptance_deterministic`; `test_operational_dated_fixed_rest_is_consumed_by_controlled_calendar_without_live_planner_routing`; controlled-integration diagnostic-only tests |

## Deliberately unimplemented/downstream

F.5c.E owns independent recovery feasibility; F.5d owns authorized R2/R3 reconsideration; F.6/R9H own richer prospective developmental/timing/race evidence; F.9/R9H own assessment authority/context. EC-01–EC-10 remain bounded by known authority facts and no recurring external-workout schema. D.B.5.2 sensitivity experiments and D.B.5.3 runtime/payload measurements are not performed here.

## D.B.5.2 preliminary sensitivity artifact

[Search-budget observations](RECOVERY_AWARE_DB_SEARCH_BENCHMARK_RESULTS.md) records the completed four-configuration production-path determinism control and explicitly identifies unmeasured multi-period/coverage instrumentation. It is preliminary and does not alter the D.B.5.1 verification status.

The focused D.B.5.2b closeout additionally verifies hard-ineligible, evaluation-cap, raw-attempt-cap, external serialized-size, and three-period affected-coverage accounting through `test_benchmark_instrumentation_counts_hard_ineligible_and_distinguishes_caps` and `test_benchmark_instrumentation_multi_period_coverage_tracks_only_moved_component_period`. It does not claim the later D.B.5.2 multi-period sensitivity corpus or repeated benchmark work.

### D.B.5.2c.1 Scenario A harness and measurement

`scripts/benchmark_recovery_search.py` is the retained private diagnostic harness.
It exercised the actual natural explosive-strength/peak-power R4 fixture under
13/37/73/145 configurations and wrote the four structured results to
`RECOVERY_AWARE_DB_SEARCH_SCENARIO_A.json`. Every run retained the same supported
dominance selection (moving the strength lineage from 2026-01-05 to 2026-01-07),
exact 65-minute/component conservation, and no R5/R6 invocation. The 37-limit
repeat was deterministic excluding elapsed time; ordinary output omitted
benchmark-only measurement data. This is Scenario A single-period evidence only,
not a completed multi-scenario or multi-period sensitivity corpus.

### D.B.5.2c.1 D/E/G/H natural-runtime extension

The same private harness executed the accepted D flexible-rest improvement, E
501/460/41 capacity-shortfall proof, G mixed authority/history isolation, and H
competing rest/primary-easy fixture under all four experimental configurations.
The 16 records are retained in `RECOVERY_AWARE_DB_SEARCH_SCENARIO_{D,E,G,H}.json`.
All exhausted their reachable candidate spaces before a configured cap. D selected
the supported rest improvement; E retained the proven-shortfall original without
workload revision; G retained the authority-preserving original; H selected its
actual supported two-operation calendar. This remains bounded diagnostic evidence,
not a general search-budget, recovery-feasibility, or acceptance conclusion.

### D.B.5.2c.2 counter correction and F/B coverage

Explicit benchmark paths now participate in raw and depth instrumentation, fixing
the former D retained-evaluation mismatch without changing production behavior.
Scenario F supplies the first accepted evaluation-cap sensitivity result; its
13-limit configuration reaches `evaluation_cap` before the wider configurations.
Scenario B is a distinct, permission-constrained extension of H: first-operation
alternatives cannot establish the selected comparator advantage, while the actual
depth-two candidate does. Records are retained in
`RECOVERY_AWARE_DB_SEARCH_SCENARIO_F.json` and
`RECOVERY_AWARE_DB_SEARCH_SCENARIO_B.json`.

### D.B.5.2c.3 corpus closeout

`RECOVERY_AWARE_DB_SEARCH_REPRESENTATIVE_CORPUS.json` is the consolidated manifest
for exactly 32 independent A/B/D/E/F/G/H/I scenario/configuration records. It
identifies source artifacts, corrected-path refreshes, discovery classification, and
known unavailable pre-expanded I instrumentation. Repeated determinism checks and
the B automatic-only verification are supplementary, not extra corpus executions.
The dedicated explicit-path accounting regression establishes raw/depth/duplicate/
hard-ineligible lifecycle semantics without altering production defaults. F is the
sole representative evaluation-cap sensitivity fixture; B's automatic traversal
selects the meaningful depth-two candidate at all four limits. D.B.5.2d owns
multi-period analysis, and D.B.5.3 owns repeated performance/payload analysis.

### D.B.5.2d multi-period coverage and depth measurements

The private persistent harness now records automatic C/J/K measurements in
`RECOVERY_AWARE_DB_SEARCH_SCENARIO_C.json`, `..._J_7.json`, `..._J_14.json`,
`..._J_28.json`, and `..._K.json`, indexed by
`RECOVERY_AWARE_DB_SEARCH_MULTI_PERIOD_CORPUS.json`. These are twenty completed
primary configurations with the existing 13/37/73/145 experimental limits.

C is a three-period later-period concern fixture: automatic generation attempts,
retains, and selects a corrective alternative in the final period. J uses nonempty
7/14/28-day calendars with one/two/four real allocation periods; the final-period
concern is not reached only by the 28-day 13-evaluation run. K has four independent
supported concerns. Evaluated candidates individually resolve every K concern at
37+ configurations, while the actual selected depth-two result resolves one (13/37)
or two (73/145); this is recorded as a representation/depth limitation, never as
physiological infeasibility. C-13 and K-37 repeat deterministically excluding timing
and timing-dependent serialized sizes. The artifacts prove conservation and no
R5/R6 search calls; no production search behavior changed.

### D.B.5.2e final comparative assessment

`RECOVERY_AWARE_DB_SEARCH_FINAL_COMPARATIVE_ASSESSMENT.md` consolidates the 32
representative and 20 multi-period primary records without double-counting repeats.
It records the J-28 reduced-configuration coverage limit, K's supported dominance
of the 73/145 two-operation candidate over K-37's selected candidate, and the
depth-two structural limitation. The assessment recommends retaining current
production bounds/depth pending D.B.5.3 component-level measurement and owner
review; it introduces no production behavior change.

### D.B.5.3a repeated local performance

`RECOVERY_AWARE_DB_SEARCH_PERFORMANCE.json` retains raw observations for 16
automatic-only scenario/configuration cases, each with two warm-ups and ten measured
repetitions. `RECOVERY_AWARE_DB_SEARCH_PERFORMANCE_RESULTS.md` records boundaries,
environment, aggregate distributions, byte ranges, determinism/conservation, and
no-R5/R6 checks. These are local process measurements, explicitly not API latency or
component-level payload attribution; no production behavior changed.

### D.B.5.3b component and complete-response measurement

`RECOVERY_AWARE_DB_SEARCH_COMPONENT_AND_V3_PERFORMANCE.json` records ten ordinary
R4 decompositions and five actual `generate_v3_diagnostic_report` fixtures with
five local measured repetitions each. It reconciles R4 top-level serialized bytes,
records exact repeated-content hashes where applicable, and separately measures the
existing public diagnostic payload. The public payload does not contain internal R4
placement evidence verbatim; local response-content timing is not API latency.

## Cumulative D.B task-relevant inventory

Production: `rowing_plan/training_days.py`, `training_exposure_ledger.py`, `recovery_demand.py`, `protection_requirements.py`, `diagnostic_v3.py`, `prescription_acceptance.py`.

Tests: `tests/test_training_days.py`, `test_training_exposure_ledger.py`, `test_recovery_demand.py`, `test_contextual_findings.py`, `test_continuous_sequence_enforcement_v3.py`, `test_rowing_quality_integration_v3.py`, `test_v3_diagnostic.py`, `test_prescription_acceptance.py`, `test_controlled_prescription_integration.py`.

Documentation: this appendix, `RECOVERY_AWARE_IMPLEMENTATION_PLAN.md`, and `RECOVERY_AWARE_CALENDAR_DISTRIBUTION_IMPLEMENTATION_DESIGN.md`. Existing unrelated web/tooling working-tree files are intentionally excluded.

### D.B.5.3c performance and deployment-readiness closeout

The final assessment in `RECOVERY_AWARE_DB_SEARCH_PERFORMANCE_RESULTS.md` references
the 52 primary configurations, 160 repeated-search observations, ten component
analyses, and 25 complete-V3 observations without promoting warm-ups or supplementary
checks to primary evidence. The public endpoint uses the allowlisted, authenticated,
read-only persisted diagnostic route and returns `public_v3_diagnostic_payload` via
`JSONResponse`; raw `r4`/`r5` are excluded. Actual local response construction for
the 28-day synthetic fixture was 527,753 uncompressed bytes with `private, no-store`.
The repository establishes only `services/api/vercel.json` `maxDuration: 30`; hosted
effective duration, plan/Fluid Compute state, memory and end-to-end latency remain
owner-verification items. No planner, payload, API, acceptance, routing, persistence,
or deployment configuration was changed.

### D.B.5.4 final engineering closeout

`RECOVERY_AWARE_DB_ENGINEERING_CLOSEOUT.md` consolidates the accepted D.B
implementation/verification boundary, 52-primary/160-repeated/ten-component/
five-fixture/25-complete-V3 evidence inventory, production search decision, deferred
engineering opportunities, D.C inventory, hosted dashboard checklist, and downstream
ownership. It adds no runtime claim and does not revise this appendix's test-backed
traceability or the approved coaching specification.

### D.C.4b public recovery serialization

`public_v3_diagnostic_payload` now projects only the existing bounded R4 recovery
contract: `recovery_placement_result`, `recovery_reconciliation_evidence`, and
top-level `recovery_reconciliation_handoff`. It does not allowlist raw
`recovery_placement`, candidate projections/findings, daily contexts, per-candidate
rest accounting/proofs, or benchmark measurement fields. The source summaries are
reused without reinterpretation, so prescription acceptance and structural status
remain the existing diagnostic values.

`test_public_diagnostic_serializes_compact_recovery_result_without_raw_candidate_state`
verifies JSON-normalized conserved output, unchanged public acceptance, and raw-field exclusion.
`test_public_diagnostic_keeps_compact_recovery_proof_when_structure_fails` uses an
actual R4 structural failure plus a separate full-period 501/460/41 rest-capacity
proof. The compact evidence carries its supported shortfall classification,
allocation-period identity, provenance, diagnostic-only authority status, and
downstream owner rather than the raw numeric proof object.
`test_persisted_v3_diagnostic_exposes_only_compact_recovery_summaries`
verifies the authenticated read-only endpoint wrapper. The conserved four-period
synthetic V3 fixture added 57,063 response bytes (474,268 to 531,331; 12.032%) and
changed ten-run mean local serialization from 18.025 ms to 21.458 ms. Individual
compact encodings were 4,699 bytes for result, 1,652 for reconciliation evidence,
and 50,709 for handoff records. The focused structural adapter fixture added 16,032
bytes (324 to 16,356) while retaining failed structural and infeasible/null final
acceptance fields. Neither measurement is API latency. Exact persisted production
inputs remain unavailable; corrected hosted behavior still requires owner verification.

### D.C.4f partial-calendar-week rest-proof applicability

`test_complete_rest_proof_distinguishes_calendar_week_applicability_from_daily_context_coverage`
uses the production R4 path for five-day Wednesday–Sunday (372-minute) and four-day
Monday–Thursday (265-minute) allocation segments. In both cases daily-context
`period_coverage` is complete, but `calendar_week_coverage` is partial and the
remaining flexible weekly-rest obligation is unresolved; the proof does not reserve
a day or report a flexible-rest-derived unconditional shortfall. The same test
retains full-week 502/460/42 proven-shortfall behavior, fixed-rest satisfaction,
incomplete-daily-context uncertainty, and the independent 320-minute supported bound
exception. `test_v3_keeps_partial_allocation_period_rest_obligation_unresolved_without_reserving_capacity`
exercises the actual V3 report and compact public projection across partial/full/
partial allocation segments. Existing strength-selection and planned-rest comparison
fixtures confirm that the corrected partial-week uncertainty does not suppress an
independently supported placement decision or convert a generic weekly preference
into a supported improvement. This is evidence/accounting traceability only; it
does not establish recovery feasibility or acceptance.
