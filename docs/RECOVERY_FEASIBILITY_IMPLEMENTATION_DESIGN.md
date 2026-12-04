# F.5c.E — Recovery Feasibility Implementation Design

## E.A contract boundary

E.A implements the approved immutable evidence contract, not a recovery evaluator.
`RecoveryFeasibilityFinding` is a stable, candidate- and prescription-keyed
relationship conclusion. It carries declared scope, requirement authority,
applicability, disposition, evidence sufficiency, date/exposure/component/period
references, provenance, limitations, uncertainty, downstream owner, and an optional
reference to an already-established acceptance requirement. The only currently
recognized acceptance reference is the existing
`required_demanding_double_authorization`; the contract cannot create a new one.

`RecoveryFeasibilityCoverage` declares required relationships and whether their
coverage is complete. `aggregate_recovery_feasibility` is pure and deterministic:
it cannot infer complete scope from empty findings, cannot convert unknown
applicability into nonapplicability, and cannot permit a positive aggregate while a
declared required relationship is absent, unevaluated, materially unresolved, or
lacks affirmative evidence. A structural failure produces a structural-prevented
aggregate while retaining independently supported local findings. Preference and
advisory limitations remain visible but do not alone establish required-feasibility
failure. No score, threshold, physiological interval, recovery clearance, or
prescription action is encoded.

## Dispositions and invariants

| Disposition | Required invariant |
|---|---|
| `supported_feasible_opportunity` | Applicable relationship and sufficient evidence; scoped only. |
| `established_applicable_infeasibility` | Applicable relationship and sufficient supporting evidence; a preference is still not a hard/required failure. |
| `material_unresolved_feasibility` | Insufficient or unevaluated evidence; a declared required relationship with unknown applicability remains unresolved, never favorable. |
| `nonessential_uncertainty` | Limited evidence retained without canceling an otherwise complete scoped conclusion. |
| `supported_not_applicable` | Nonapplicability itself is supported; unknown is invalid. |
| `not_evaluated` | No silent conversion to pass. |
| `structural_failure_prevents_meaningful_evaluation` | Aggregate limitation only; local evidence is preserved. |

The contract represents complete-rest proof classifications, partial-calendar-week
applicability, and bounded-search limits as existing evidence references. It does
not duplicate proof arithmetic, prorate partial periods, or turn a shortfall into a
dose instruction.

## E.A traceability

`tests/test_recovery_feasibility.py` covers E.A requirements A–S: positive
relationship/aggregate evidence; empty/incomplete/unevaluated/material-unknown
coverage; nonessential uncertainty; established required failure; preference versus
required authority; nonapplicability; structural preservation; deterministic ordering
and deep immutability; contradictory-state rejection; existing acceptance-reference
validation; and capacity/search evidence distinctions. The contract has no R4/R5/R6
invocation, calendar/search mutation, or acceptance call.

## Future integration

E.B should add a pure selected-candidate evaluator after selected R4, R5
materialization, post-materialization recovery demand/protection construction, and
existing R6 output. It must reuse—not duplicate—R6 composition evidence, R4 rest
accounting/proofs, canonical ledger identity, and existing guards. Only a later,
separately authorized increment may map an E finding to the existing sole
`build_prescription_acceptance_decision` authority. F.5d remains the only owner of
upstream prescription revision.

## Current evidence limits

No recurring external-workout schema, actual within-day timing, rich race episode
demand, assessment authority/timing, demonstrated physiological recovery, or
universal recovery interval is available. Missing external evidence remains specific
to the relationship: unrepresented exposure, unknown duration, unknown demand,
unknown quality structure, or unknown timing must not be inferred as absence or
feasibility.

## E.B selected-candidate evaluation foundation

E.B adds `SelectedCandidateEvaluationInput` and the pure
`evaluate_selected_candidate_recovery_feasibility` function. The input carries the
already-authorized R3 allocation/fingerprint, selected R4 calendar and candidate
identity, selected R5 materialization, existing R6 results, existing
structural/conservation/dated-constraint artifacts, canonical exposure evidence,
recovery demand/intent/protection evidence, existing complete-rest accounting and
proof, reconciliation handoff, and bounded-search evidence. The evaluator does not
call R4, R5, R6, candidate search, an acceptance authority, persistence, or a
public diagnostic serializer.

The foundation evaluates only selected-candidate identity, existing structural
validation, exact prescription conservation, selected materialization completeness,
controlled dated hard constraints, and the existing R6 quality-composition envelope.
It reuses rest-proof classifications without recomputing arithmetic: a proven
shortfall remains a preference limitation with the explicit F.5d upstream owner;
partial-week applicability remains materially unresolved; bounded search remains a
nonessential, non-global-optimum limitation. Canonical authoritative exposure
lineage is retained as advisory evidence. Mixed authoritative/prospective lineage
is material unresolved rather than silently positive.

Multidimensional developmental/recovery relationships are deliberately emitted as
an explicit `not_evaluated` required finding for E.C. Consequently E.B coverage is
always incomplete and cannot establish comprehensive recovery feasibility, overall
physiological suitability, a recovery interval, a prescription change, or final
acceptance. It also leaves all suitability of competitions, assessments, strength,
quality, easy endurance, external work, and unknown within-day timing to subsequent
approved evaluators.

`tests/test_selected_candidate_recovery_feasibility.py` exercises actual R3/R4/R5
and controlled dated-constraint artifacts, identity mismatch, structural failure
with preserved rest proof, authority-lineage overlap, partial-period uncertainty,
and bounded-search limits. The evaluator's output is immutable and deterministic;
source artifacts remain diagnostic evidence rather than a second authority.

### E.B.1 verification controls

E.B.1 adds a deterministic partial/full/partial production-path reference (five
days, one complete Monday--Sunday week, four days), using actual R3/R4/R5 rest
accounting, capacity proof and reconciliation artifacts. The complete-week control
reproduces 502 prescribed minutes, 530 gross capacity, 460 optimistic capacity
after one protected rest day, and a 42-minute proven shortfall. Partial periods
remain unresolved rather than prorated. The evaluator retains the proof's preference
authority and F.5d owner without recalculating it or promoting it to a hard failure.

Known-duration authoritative exposures retain stable identity as scoped advisory
evidence; an authoritative occurrence with unknown physical duration is explicitly
material-unresolved for duration-dependent interpretation, never converted to zero
or a positive capacity allowance. Distinct authoritative and generated lineages may
coexist; only overlap of the same lineage is treated as ambiguous. E.B still does
not evaluate broader contextual recovery relationships; its independent inventory is
therefore deliberately incomplete.

## E.C.1a contextual inventory boundary

E.C.1a begins the independent contextual inventory with selected-calendar
same-day rowing/strength pairs. The inventory is constructed before and apart
from `ProtectionRequirements` findings: a missing matching interaction remains
an explicit applicable, `not_evaluated` required relationship rather than being
silently removed or counted as positive coverage. This is intentionally bounded
to relevant selected same-day pairs, not a universal exposure-pair matrix.

Existing `ProtectionRequirements` output is reused as evidence, not relabelled
as a new policy. Conditional compatibility may be a narrow supported opportunity
only where its source contract has established the relevant conditions; it remains
limited by unknown timing and does not establish execution suitability or recovery.
Protection statuses requiring review are preserved as advisory, nonessential
uncertainty rather than overstated as established feasibility failure. The E.A
contract currently has no distinct "supported concern" disposition; any richer
representation requires owner review. Existing demanding-double authorization is
kept separate from compatibility and suitability, using only the established
acceptance reference.

### E.C.1a.1 supported developmental concern

The owner-authorized `supported_developmental_concern` disposition records
affirmative, applicable, sufficient evidence of a developmental protection concern
without asserting physiological impossibility or an established required/hard
violation. It preserves advisory/preference authority in aggregate evidence and
does not create an acceptance reference, F.5d owner, or acceptance outcome.
Missing evidence remains unresolved rather than becoming a concern; known hard
violations retain the existing infeasibility disposition. Consequence/magnitude,
execution suitability, and timing uncertainty remain separately explicit.

### E.C.1a.2 controls

The contextual adapter now recognizes supported nonapplicability only when supplied
selected-candidate applicability evidence establishes that the matching components
occupy different dates. An absent interaction record alone remains insufficient.
The resulting finding expressly does not establish between-day recovery. Existing
demanding-double authorization is represented as authorized, prohibited, or unknown
without equating any state to compatibility, execution suitability, order, or
separation. Broader cross-period and historical contextual evaluation remains E.C.1b.

## E.C.1b closeout — contextual evidence inventory

E.C.1b completes the bounded independent contextual inventory for selected-candidate evaluation. `recovery_feasibility.py` constructs expected same-day and adjacent-day rowing/strength relationships independently of whether `ProtectionRequirements` emits a finding. It uses normalized component/exposure identity matching, so the `component:` ledger spelling and a component identity refer to the same relationship. A matched builder finding is retained as its actual supported disposition; absent matching evidence leaves the applicable relationship explicitly `not_evaluated`. This is not an all-pairs matrix.

Supported protection evidence produces `supported_developmental_concern`, never a positive feasibility conclusion. Conditional compatibility is limited to the matching evidence scope and preserves timing/execution-suitability limitations. Missing familiarity, purpose, loading, or demand evidence remains unresolved; established infeasibility remains distinct. The actual F.6.0 lineage-keyed attachment is carried through canonical projection, recovery-demand construction, and the protection builder before E consumes it. Familiarity that is false or unavailable is not converted to the familiar-maintenance control result.

The inventory covers selected same-day and adjacent relationships, including relationships crossing allocation-period boundaries. A moved relationship may be `supported_not_applicable` only when candidate evidence establishes its changed date applicability; removal from an interaction list is not enough. Existing demanding-double authorization stays distinct as authorized, prohibited, or unknown; neither a preference nor compatibility supplies authorization.

Completed historical physical exposure participates continuously with prospective selected exposure while planned-but-uncompleted historical prescription remains audit-only. Authoritative physical exposure participates with its provenance and known versus unknown duration preserved. Distinct authoritative and generated exposures can coexist; shared lineage is explicitly unresolved, rather than deduplicated into a favorable conclusion. Authoritative commitment status is recognized from the canonical `authoritative_commitment` representation as well as the authority field.

Primary easy-aerobic rowing remains a primary developmental stimulus when supplied as such; easy intensity does not make it active recovery or supplementary work. An affirmative cardiovascular compatibility scope cannot erase an independent muscular/neuromuscular concern. The independent E evaluator does not run R4 and does not inherit R4 comparative rank: an actual R4 supported relocation remains only a relative calendar result, while E preserves remaining unresolved absolute recovery scope.

The integrated reference uses actual partial/full/partial R3/R4/R5 artifacts of 372, 502, and 265 physical minutes (1139 total). Its full week retains the existing 530 gross/460 protected-rest-capacity proof and 42-minute flexible-rest preference shortfall with F.5d ownership. The two partial-period rest obligations remain unresolved, not prorated. Contextual findings coexist with structural, conservation, capacity-proof, and materialization evidence without changing their authority. Repeated E evaluation is deterministic and does not mutate source calendar, ledger, demand, protection, or R4 search evidence.

### E.C.1 traceability (E01–E20)

| ID | Implemented scope and source symbol | Test evidence |
|---|---|---|
| E01 | Independent selected same-day relationship inventory, `_expected_same_day_relationship_findings` | `test_expected_same_day_relationship_inventory_survives_missing_protection_evidence` |
| E02 | Supported developmental concern and aggregate preservation, `_contextual_protection_findings`, `aggregate_recovery_feasibility` | `test_supported_developmental_concern_is_preserved_without_becoming_required_infeasibility` |
| E03 | Concern, uncertainty, and established-infeasibility distinction | `test_required_failure_is_preserved_and_favorable_finding_cannot_cancel_it`; `test_unevaluated_or_materially_unresolved_required_evidence_blocks_positive_aggregation` |
| E04 | Conditional compatibility and actual F.6.0-to-E path | `test_f60_attachment_demand_protection_and_evaluator_matched_path` |
| E05 | Familiar, false/unavailable familiarity evidence qualification | `test_actual_protection_builder_conditional_compatibility_is_scoped_and_missing_familiarity_is_not_positive` |
| E06 | Relocated relationship nonapplicability | `test_explicit_selected_date_evidence_supports_nonapplicability_without_claiming_recovery` |
| E07 | Authorized/prohibited/unknown demanding-double separation | `test_demanding_double_authority_states_remain_distinct_from_compatibility` |
| E08 | Adjacent selected rowing/strength inventory | `test_actual_adjacent_quality_strength_relationship_is_independently_inventoried` |
| E09 | Cross-period adjacent protection | `test_actual_adjacent_quality_strength_relationship_spans_allocation_periods_without_duplicate_inventory` |
| E10 | Normalized component/exposure evidence matching, `_has_matching_contextual_evidence` | `test_actual_adjacent_quality_strength_relationship_is_independently_inventoried` |
| E11 | Completed historical exposure participation | `test_completed_historical_strength_participates_in_adjacent_protection_evaluation` |
| E12 | Planned-uncompleted historical audit-only exclusion | `test_uncompleted_historical_strength_remains_audit_evidence_not_completed_adjacent_demand` |
| E13 | Known/unknown-duration authoritative participation | `test_known_duration_authoritative_strength_participates_in_adjacent_protection_evaluation`; `test_unknown_duration_authoritative_strength_preserves_concern_and_duration_uncertainty` |
| E14 | Distinct versus shared authoritative/generated lineage | `test_distinct_authoritative_and_generated_strength_exposures_coexist_without_false_overlap`; `test_ambiguous_authoritative_generated_shared_lineage_remains_unresolved_not_positive` |
| E15 | `authoritative_commitment` status recognition, `_authoritative_exposure_findings` | `test_distinct_authoritative_and_generated_exposures_coexist_without_false_overlap_and_unknown_duration_stays_unknown` |
| E16 | Primary easy-aerobic developmental protection | `test_primary_easy_aerobic_role_is_preserved_as_protection_concern_with_scoped_compatibility` |
| E17 | R4 comparison independence | `test_actual_r4_supported_relocation_remains_independent_of_absolute_e_feasibility` |
| E18 | 1139-minute partial/full/partial integrated reference | `test_multi_period_selected_contextual_evaluation_preserves_proofs_conservation_and_identity` |
| E19 | 42-minute flexible-rest preference and unresolved partial periods | `test_multi_period_runtime_preserves_individual_proofs_partial_applicability_and_determinism` |
| E20 | Determinism and source-input preservation | `test_identical_inputs_are_deterministic_and_do_not_mutate_typed_source_artifacts`; `test_multi_period_selected_contextual_evaluation_preserves_proofs_conservation_and_identity` |

### Deferred responsibilities

E.C.2 retains complete-rest opportunity, active-recovery suitability, cumulative demand, and continuous recovery-relationship evaluation. E.C.3 retains developmental cycles, consolidation, competition, assessments, interruptions, and special episodes. E.D retains aggregate feasibility and reconciliation semantics. An obligation to evaluate a contextual relationship is not itself a physiological requirement that must be satisfied. Likewise, protection of a primary developmental stimulus does not itself establish an affirmative conflicting demand. These deferred evaluators must preserve the distinction between supported concern and unresolved suitability; none is implemented by E.C.1.

## E.C.2 — recovery opportunities and continuous-demand evidence

E.C.2 extends the same pure post-selection evaluator. It consumes existing canonical ledger, `RecoveryDemandContext`, `ProtectionRequirements`, `RecoveryIntent`, daily placement, complete-rest accounting, and proof evidence; it changes neither R2/R3/R4/R5/R6, acceptance, orchestration, nor public serialization. `_complete_rest_opportunity_findings` distinguishes fixed rest, affirmatively supported planned rest, empty or unavailable dates, active recovery, easy endurance, known occurrence with unknown duration, and fixed-rest conflict. Planned rest is not demonstrated physiological recovery; flexible-rest proof retains its preference authority, independent upper-bound semantics, unresolved/unprorated partial periods, and F5d ownership.

`_active_recovery_findings` keeps explicit recovery purpose distinct from low intensity: active recovery remains physical training and ordinary easy-aerobic work remains developmental. Documented recovery-oriented activity and contextual suitability are separate; purpose, duration, and intent do not establish suitability, while missing relevant demand remains unresolved.

`_continuous_cumulative_demand_findings` preserves completed historical, authoritative, and prospective physical exposure across allocation boundaries with supplied cardiovascular, metabolic, muscular, neuromuscular, mechanical, and technical evidence. `_contextual_recovery_sequence_findings` adds only adjacent-day and one-intervening-date context. These are computational/evidence scope boundaries, not physiological recovery intervals or demand-persistence limits. Neither complete rest nor active recovery automatically resets demand; missing activity establishes neither rest nor recovery. No persistence, magnitude, threshold, decay model, score, interval, or clearance is invented.

The partial/full/partial R3/R4/R5 reference remains 372/502/265 physical minutes (1139 total), three allocation identities, 530 gross/460 protected-rest capacity, a 42-minute flexible-rest preference shortfall with `F5d_authorized_upstream_prescription_reconsideration`, and two unresolved partial periods. E.C.1 protection and E.C.2 findings coexist with structural, conservation, and reconciliation evidence. The aggregate remains materially unresolved; repeated evaluation is deterministic and input-preserving. No E.C.2 finding creates an acceptance reference or prescription-modification authority.

### E.C.2 traceability (E21–E32)

| ID | Source symbol/scope | Runtime evidence |
|---|---|---|
| E21 | `_complete_rest_opportunity_findings` | `test_supported_planned_complete_rest_opportunity_uses_actual_daily_accounting_evidence`; `test_unknown_or_active_physical_evidence_cannot_establish_complete_rest` |
| E22 | Fixed conflict, flexible proof and partial periods | `test_fixed_complete_rest_conflict_remains_hard_while_flexible_shortfall_stays_preference`; `test_multi_period_runtime_preserves_individual_proofs_partial_applicability_and_determinism` |
| E23 | `_active_recovery_findings`, opportunity versus suitability | `test_explicit_active_recovery_is_a_scoped_opportunity_not_inferred_recovery`; `test_missing_active_recovery_demand_preserves_purpose_but_not_contextual_suitability` |
| E24 | Easy developmental work remains non-recovery | `test_easy_primary_developmental_training_is_not_reclassified_as_active_recovery` |
| E25 | Unknown demand and fixed-rest active-recovery conflict | `test_unknown_recovery_demand_and_fixed_rest_conflict_remain_nonpositive` |
| E26 | `_continuous_cumulative_demand_findings` | `test_continuous_cumulative_demand_inventory_preserves_adjacent_physical_context_across_periods` |
| E27 | Missing dimensions/no reset inference | `test_continuous_cumulative_demand_missing_dimension_remains_unresolved_without_reset_inference` |
| E28 | `_contextual_recovery_sequence_findings`, cross-period context | `test_contextual_sequence_preserves_cross_period_continuity_and_existing_protection_concern` |
| E29 | Intervening planned rest | `test_contextual_sequence_retains_supported_rest_opportunity_without_claiming_recovery` |
| E30 | Active-recovery/easy-developmental distinction | `test_contextual_sequence_distinguishes_active_recovery_and_ordinary_easy_training` |
| E31 | Unknown intervening physical evidence | `test_contextual_sequence_preserves_unknown_intervening_physical_evidence_without_rest_inference` |
| E32 | 1139-minute integration/determinism | `test_multi_period_selected_contextual_evaluation_preserves_proofs_conservation_and_identity`; `test_integrated_e_c2_opportunities_remain_scoped_and_deterministic` |

E.C.3 retains developmental cycles, consolidation, competition, assessments, interruptions, and special episodes. E.D remains responsible for later aggregate feasibility/reconciliation semantics; neither may turn E.C.2 advisory uncertainty into acceptance or upstream-revision authority.

## E.C.3 — cycles, special episodes, and restoration evidence

E.C.3 completes bounded contextual evidence for developmental-cycle intent,
consolidation, competition, assessment, interruption, and restoration.  It extends
only the pure selected-candidate evaluator.  `_developmental_cycle_and_consolidation_findings`,
`_competition_and_connected_episode_findings`, `_assessment_exposure_findings`,
and `_interruption_and_restoration_findings` consume existing
`RecoveryIntent`, canonical ledger, `RecoveryDemandContext`,
`ProtectionRequirements`, dated-validation, allocation, and selected-calendar
artifacts.  None invokes R2/R3/R4/R5/R6, recalculates a taper/recovery window,
changes a workload, creates acceptance authority, or writes public diagnostics.

Developmental accumulation and an authoritative cycle position are scoped intent
evidence, not adaptation or readiness.  Overall and demand-specific consolidation
remain separate from demonstrated recovery.  A comparable physical-duration
reduction is affirmative only when an established comparable reference exists; it
does not establish physiological demand reduction, suitability, or a dose action.
Missing reference evidence remains materially unresolved.

`recovery_demand.py` now preserves the existing canonical race metadata
(`race_exposure`, `race_demand`, `episode_id`, and `priority`) for the downstream
diagnostic builders.  This is a propagation correction, not a new race schema or
policy.  OP-18 output remains advisory/shadow competition context; OP-19 remains
the existing connected-episode grouping, preserving event identities without
adding physical workload or stacking taper/recovery.  Priority remains distinct
from physical demand.  Known and unknown race duration/demand remain distinct;
unknown duration produces duration-dependent unresolved evidence.  Taper intent,
including any lower comparable physical duration, never establishes readiness.
An already-applied post-race hard restriction retains its existing hard authority;
expiry does not establish recovery clearance.

Assessment evidence retains protocol, maximal/submaximal/unspecified effort, and
measurement duration where actually supplied.  A test-result duration is not the
total physical-session duration.  Supported protocol/effort evidence is an
advisory developmental-protection concern, not assessment interference, recovery
suitability, or readiness.  Shared assessment lineage is unresolved and does not
duplicate workload.  Planned-uncompleted assessments remain audit evidence, not
completed physical demand.

Documented ordinary interruption is distinct from sparse/missing history; missing
records do not establish inactivity.  Ordinary restoration, health-return context,
and planned consolidation remain separate.  Health return preserves the existing
restriction pathway and does not gain date-based clearance.  Planned-uncompleted
work remains audit-only with no catch-up or training-debt obligation.  Relative
restoration evidence against a prior tolerated reference is explicitly limited to
that comparison; it does not authorize a progression, prescription, or recovery
claim.

The integrated partial/full/partial control retains 372/502/265 physical minutes
(1139 total), three allocation identities, the existing complete-week 530/460/42
capacity proof, the F5d-owned flexible-rest preference shortfall, and two
unresolved partial-period rest obligations.  With a 1200-minute comparable
reference it records only a 61-minute relative physical-duration reduction.  It
retains E.C.1 primary-stimulus protection and E.C.2 rest/continuous-demand evidence;
the aggregate remains materially unresolved.  Repeated evaluation is deterministic
and does not mutate inputs.

### E.C.3 traceability (E33–E46)

| ID | Source symbol/scope | Runtime evidence |
|---|---|---|
| E33 | `_developmental_cycle_and_consolidation_findings`: accumulation and authoritative/provisional cycle | `test_developmental_accumulation_intent_preserves_authoritative_cycle_context`; `test_provisional_cycle_position_remains_unresolved_without_reclassifying_accumulation_as_infeasible` |
| E34 | Overall/demand-specific consolidation and comparable duration evidence | `test_consolidation_comparable_reduction_is_scoped_and_missing_reference_remains_unresolved`; `test_demand_specific_consolidation_does_not_require_reduction_of_unrelated_demands` |
| E35 | Canonical race metadata propagation in `build_recovery_demand_context` | `test_competition_taper_context_preserves_priority_demand_separation_without_readiness_claim`; `tests/test_recovery_demand.py`; `tests/test_protection_requirements.py` |
| E36 | `_competition_and_connected_episode_findings`: OP-18 priority/demand and taper distinction | `test_competition_taper_context_preserves_priority_demand_separation_without_readiness_claim`; `test_insufficient_competition_demand_remains_unresolved_without_positive_feasibility` |
| E37 | OP-19 connected episode identity/no stacked workload; known/unknown duration | `test_connected_competition_episode_preserves_each_event_once_without_stacking_recovery` |
| E38 | Applied hard post-race restriction remains hard | `test_existing_applied_post_competition_guard_remains_hard_without_creating_clearance` |
| E39 | `_assessment_exposure_findings`: protocol/effort and total-duration separation | `test_completed_maximal_assessment_protocol_reaches_e_with_unknown_total_session_duration`; `test_assessment_effort_distinctions_remain_scoped` |
| E40 | Assessment shared lineage and planned-uncompleted audit status | `test_shared_assessment_lineage_and_uncompleted_assessment_do_not_duplicate_completed_physical_demand` |
| E41 | `_interruption_and_restoration_findings`: documented ordinary interruption and comparative restoration | `test_documented_ordinary_interruption_preserves_scoped_restoration_and_comparative_reference` |
| E42 | Sparse history versus health-return restriction context | `test_missing_history_and_health_return_remain_distinct_unresolved_contexts` |
| E43 | Planned-uncompleted workload has no completed-demand/catch-up role | `test_planned_uncompleted_training_remains_audit_only_without_catch_up_obligation` |
| E44 | E.C.1/E.C.2/E.C.3 multi-period coexistence | `test_integrated_e_c3_multi_period_context_preserves_cycle_rest_and_protection_scopes` |
| E45 | 1139/1200 relative-duration evidence, 42-minute proof, partial periods | `test_integrated_e_c3_multi_period_context_preserves_cycle_rest_and_protection_scopes` |
| E46 | Determinism and immutable source preservation | `test_integrated_e_c3_multi_period_context_preserves_cycle_rest_and_protection_scopes`; `test_identical_inputs_are_deterministic_and_do_not_mutate_typed_source_artifacts` |

### E.D interpretation deferrals

E.D, not E.C, owns later reconciliation/aggregate interpretation.  In particular:

- Evaluation coverage is not itself a physiological requirement.
- Primary-stimulus protection is not affirmative conflicting demand.
- Assessment protection consideration is not established interference.
- A date that is not complete rest does not decide a separate rest obligation.
- Documented active-recovery opportunity is not contextual suitability.
- Advisory unresolved cumulative demand is not a mandatory feasibility requirement.
- Comparable physical-duration reduction is not physiological demand reduction.
- Consolidation, taper, and restoration intent are not demonstrated readiness.
- Existing hard restrictions retain authority; advisory/shadow considerations do not.
- Materiality does not create authority to require prescription reconsideration.

No E.C.3 finding creates a new acceptance requirement, aggregation correction,
reconciliation behavior, upstream prescription action, or clearance.

## E.D — scoped aggregate feasibility and reconciliation closeout

E.D completes deterministic aggregation and a pure adapter from selected-candidate
E evidence to the existing D.B reconciliation handoff.  It does not change the
selected prescription, R2/R3/R4/R5/R6 algorithms, acceptance decision, production
orchestration, routing, persistence, or public serialization.

`RecoveryFeasibilityCoverage` now rejects a complete declaration unless every
declared required relationship was evaluated.  `aggregate_recovery_feasibility`
also rejects a hard/required finding that was not declared in that coverage.  The
former unconditional E.B contextual `not_evaluated` sentinel was removed: required
coverage is now derived from concrete contextual evaluation requirements.  This is
an evaluation-contract correction, not a new physiological requirement.

The resulting aggregate precedence is explicit.  An established hard/required
conflict wins; an unresolved required relationship remains material; otherwise a
complete required scope may be supported even while advisory physiological
uncertainty, developmental protection, or a preference limitation remains visible.
Supported nonapplicability is affirmative evaluated evidence, while empty scope is
only `not_evaluated`.  A scoped positive result is neither comprehensive
physiological recovery nor final prescription acceptance.

The E.D.3a aggregate controls produced these actual outcomes:

| Control | Actual aggregate disposition |
|---|---|
| Complete required support plus advisory physiological uncertainty | `supported_feasible_opportunity` |
| Unresolved mandatory requirement | `material_unresolved_feasibility` |
| Local supported opportunity plus independent hard conflict | `established_applicable_infeasibility` |
| Complete required support plus flexible-rest preference shortfall | `supported_feasible_opportunity` |
| Developmental protection without established conflicting demand | `supported_feasible_opportunity` |
| Missing required evaluation coverage despite favorable findings | `not_evaluated` |
| All declared relationships supported not applicable | `supported_not_applicable` |
| Empty or undeclared required scope | `not_evaluated` |

`build_recovery_feasibility_reconciliation_handoff` preserves existing semantic D.B
problem IDs, owner, provenance, and acceptance mapping.  It associates E findings
with an existing matching record; only declared missing coverage receives a
diagnostic-only coverage record, and the pre-existing demanding-double acceptance
mapping can be represented where its established requirement is materially
unresolved.  Advisory suitability uncertainty, developmental concerns, supported
opportunities, and existing hard conflicts do not create duplicate actionable
records.  Bounded search remains a limitation, not proof of global infeasibility.

The integrated partial/full/partial reference continues to conserve 372/502/265
minutes (1139 total), retain three allocation identities, preserve the 530/460/42
capacity proof, two unresolved unprorated partial-period obligations, and the
1200-minute comparable reference with its 61-minute relative physical-duration
reduction.  Its corrected aggregate is `material_unresolved_feasibility` because
the two concrete partial-period required relationships remain unresolved—not
because the 42-minute preference limitation is promoted to a hard violation.  The
single existing 42-minute reconciliation problem retains
`F5d_authorized_upstream_prescription_reconsideration`; E evidence attaches to that
record without creating a new acceptance requirement.  The comparative reduction
does not establish physiological readiness or erase independent limitations.

### E.D traceability (E47–E54)

| ID | Source symbol/scope | Runtime evidence |
|---|---|---|
| E47 | `RecoveryFeasibilityCoverage.__post_init__`: complete declared coverage | `test_complete_coverage_cannot_omit_declared_required_evaluation` |
| E48 | `aggregate_recovery_feasibility`: undeclared hard/required rejection and precedence | `test_hard_or_required_finding_must_be_declared_in_coverage`; `test_required_failure_is_preserved_and_favorable_finding_cannot_cancel_it` |
| E49 | Required support with advisory uncertainty, preference limit, concern, nonapplicability, or empty scope | `test_nonessential_uncertainty_does_not_cancel_supported_complete_required_scope`; `test_supported_required_scope_remains_positive_alongside_flexible_rest_preference_shortfall`; `test_supported_developmental_concern_is_preserved_without_becoming_required_infeasibility`; `test_supported_nonapplicability_is_not_unknown_applicability`; `test_empty_or_incomplete_coverage_never_establishes_feasibility` |
| E50 | Mandatory unresolved/missing-coverage aggregation | `test_unevaluated_or_materially_unresolved_required_evidence_blocks_positive_aggregation`; `test_expected_same_day_relationship_inventory_survives_missing_protection_evidence` |
| E51 | `build_recovery_feasibility_reconciliation_handoff`: existing D.B identity association | `test_exact_complete_week_proof_is_consumed_without_recomputing_or_promoting_authority`; `test_structural_failure_does_not_erase_independent_complete_rest_shortfall_evidence` |
| E52 | Existing demanding-double mapping; advisory non-actionability | `test_contextual_protection_consumes_existing_interaction_evidence_without_creating_new_policy`; `test_primary_easy_aerobic_with_missing_strength_evidence_remains_materially_unresolved` |
| E53 | Integrated 1139-minute aggregate, single F5d-owned 42-minute problem, deterministic immutability | `test_integrated_e_c3_multi_period_context_preserves_cycle_rest_and_protection_scopes` |
| E54 | Diagnostic-only missing-coverage record and bounded-search limitation | `test_expected_same_day_relationship_inventory_survives_missing_protection_evidence`; `test_partial_week_and_search_cap_remain_explicitly_limited_not_global_infeasibility_proofs` |

### Deferred authority boundaries

E.E must integrate this pure evaluator into the existing V3 diagnostic path while
preserving upstream outputs, selected prescription, R6 evidence, existing acceptance
behavior, and bounded diagnostics.  E.F alone may feed explicitly authorized
existing acceptance requirements into the sole prescription-acceptance decision; it
must retain mandatory hard-conflict resolution and must not promote advisory,
preference, or diagnostic-only coverage evidence—or unresolved partial-period
flexible-rest applicability—into acceptance requirements or a second decision.
F5d remains the owner of problem-specific upstream prescription reconsideration:
the mathematical capacity shortfall does not subtract workload automatically, and
advisory physiological uncertainty does not authorize a prescription modification.

## E.E — bounded V3 diagnostic integration and verification

E.E integrates the immutable `RecoveryFeasibility` result into the pure V3
diagnostic only after the existing R6 result, prescription acceptance, and controlled
prescription-integration evidence have been created.  In
`generate_v3_diagnostic_report`, `SelectedCandidateEvaluationInput` reuses the actual
selected R3 allocation, R4 calendar, R5 materialization, R6 results, canonical
ledger, post-materialization recovery-demand/protection artifacts, recovery intent,
dated constraints, capacity-proof evidence, and existing D.B reconciliation handoff.
The evaluator does not rerun R2–R6 or feed a result back into acceptance or controlled
integration.

`_authorized_prescription_fingerprint` produces a deterministic
`r2-r3:sha256:<digest>` identity from prescription-defining R2/R3 information.  It
deliberately excludes candidate placement, R4 search observations, R5 materialization,
runtime measurement, and object identity.  Thus a selected-placement identity and an
authorized-prescription identity remain distinct.  The internal result is immutable;
it remains diagnostic-only and creates no acceptance decision.

`public_v3_diagnostic_payload` publishes the explicit bounded
`recovery_feasibility` projection: evaluator version, selected-candidate identity,
authorized-prescription fingerprint, declared/evaluated coverage, aggregate,
individual scoped findings, applicability, disposition, materiality/authority,
source/evidence references, limitations, uncertainty, acceptance references, and
compact E-to-reconciliation associations.  It publishes every scoped finding rather
than dropping hard, required, unresolved, advisory, or preference evidence for size.
The original D.B `recovery_reconciliation_handoff` remains its existing public field
unchanged.  The E projection contains associations only, not a duplicate complete
handoff.  It excludes raw R4 candidate projections, candidate-local contexts, private
search state, full upstream prescription/materialization/R6 artifacts, and benchmark
measurement state.

The existing authenticated developer diagnostic route retains its allowlist/owner
checks, read-only transaction, `Cache-Control: private, no-store`, and FastAPI JSON
encoding boundary.  It exposes the same bounded projection without routing,
persistence, live-V2, planner, coaching-policy, acceptance, or controlled-integration
changes.  Repeated output is deterministic apart from explicitly optional timing
fields.

### Representative E.E reference and measurements

The accepted local direct-construction reference spans November 16–December 13, 2026
(28 days, four R3 allocation periods).  It conserves 1,200 physical minutes through
R2, R3, R4, and R5; structural validation is `PASS`, conservation passes, and R6
succeeds in all four periods.  E records `material_unresolved_feasibility`, with
66/66 declared required relationships evaluated.  That is complete declared coverage,
not affirmative required-scope feasibility: the same result contains 57 material
unresolved, 13 supported-feasible-opportunity, 28 supported-not-applicable, and eight
not-evaluated findings.  Authority counts are 92 advisory, nine required, four
preference, and one hard; five compact reconciliation associations are present.  The
existing acceptance remains `review_required` and controlled integration remains
`unresolved_candidate_pending_reconciliation`.

The matched same-report compact JSON measured 604,552 bytes without E and 776,876
bytes with it: +172,324 bytes (28.504%).  The E field itself is 172,300 bytes.  The
largest E sections were findings (144,128 bytes), aggregate (15,364), coverage
(8,093), and reconciliation associations (4,390).  The constructed JSONResponse body
was 776,821 bytes.  On this observation, E evaluation was 67.044 ms, adapter-only
projection increment 0.2245 ms, `jsonable_encoder` 33.207 ms, JSONResponse
construction 3.755 ms, full diagnostic 14,035.754 ms, R3 2,783.721 ms, R4
11,023.606 ms, and R5 122.472 ms.

These are local synthetic direct-construction measurements.  They are not a matched
pre-E full-runtime comparison, hosted latency, persistence-snapshot performance,
network, memory, or concurrency measurement.  Historical hosted-payload observations
are not matched baselines.  No payload truncation, compression, search-budget change,
or speculative optimization is authorized from this evidence.

### E.E traceability (E55–E62)

| ID | Source symbol/scope | Runtime evidence |
|---|---|---|
| E55 | `generate_v3_diagnostic_report`: post-R6/post-acceptance immutable selected-candidate input | `test_internal_recovery_feasibility_reuses_final_selected_evidence_without_changing_v3_or_public_output` |
| E56 | `_authorized_prescription_fingerprint`: R2/R3 identity distinct from selected placement | `test_internal_recovery_feasibility_reuses_final_selected_evidence_without_changing_v3_or_public_output` |
| E57 | `_public_recovery_feasibility_payload` and `public_v3_diagnostic_payload`: bounded scoped finding/coverage/aggregate projection | `test_public_recovery_feasibility_projection_is_bounded_deterministic_and_preserves_existing_handoff` |
| E58 | E reconciliation associations versus original D.B handoff | `test_public_recovery_feasibility_projection_is_bounded_deterministic_and_preserves_existing_handoff`; `test_exact_complete_week_proof_is_consumed_without_recomputing_or_promoting_authority` |
| E59 | Authenticated persisted route, FastAPI encoding, no-store, read-only repository | `test_persisted_v3_diagnostic_serializes_actual_bounded_recovery_feasibility`; `test_persisted_v3_diagnostic_uses_only_read_repository_and_wrapper` |
| E60 | 28-day four-period public diagnostic measurement | accepted E.E.3a local direct-construction command; `tests/test_v3_diagnostic.py` regression |
| E61 | Isolation from acceptance/controlled integration and private-state exclusion | `test_public_recovery_feasibility_projection_is_bounded_deterministic_and_preserves_existing_handoff`; `test_persisted_v3_diagnostic_serializes_actual_bounded_recovery_feasibility` |
| E62 | Deterministic bounded serialization with absent-internal compatibility | `test_public_recovery_feasibility_projection_is_bounded_deterministic_and_preserves_existing_handoff`; `test_persisted_v3_diagnostic_exposes_only_compact_recovery_summaries` |

### E.F authority review remains deferred

E.F must review the actual execution dependencies before any acceptance integration.
Prescription acceptance remains the sole decision authority; only explicitly
established acceptance requirements, including the existing demanding-double
authorization mapping and existing hard-conflict pathways, may participate.  Advisory
uncertainty, developmental protection, preference limitations, diagnostic-only
coverage records, and unresolved partial-period rest applicability do not create an
acceptance mapping.  Existing R6 evidence is immutable; original reconciliation
identities must be retained without duplicate actionable problems.  F5d remains the
sole authorized upstream prescription-reconsideration milestone.

For owner review, E.F must identify the actual unresolved required relationships
behind the representative aggregate; distinguish its eight `not_evaluated` findings
from missing declared required coverage (which was absent at 66/66); explain the
single existing hard finding and its disposition; and distinguish five E
reconciliation associations from mandatory actionable resolution requirements.  E.E
does not change evaluator, acceptance, or reconciliation behavior to answer those
questions.

## E.F — explicit existing-acceptance integration and closeout

E.F supersedes only E.E's temporary post-acceptance ordering statement.  The pure
E evaluator now runs once at the pre-acceptance seam, after the selected R4 calendar,
R5 materialization, immutable R6 results, dated validation, structural/conservation
validation, canonical ledger, demand, protection, intent, rest accounting/proof,
and original D.B handoff are available.  It does not rerun or alter R2--R6, placement,
or the authorized prescription.  `_authorized_prescription_fingerprint` continues to
identify only deterministic R2/R3 prescription content.

`RecoveryFeasibility.reconciliation_handoff` is the acceptance-facing canonical
evidence view.  It is keyed by the existing D.B `problem_id`, preserves each original
D.B record and its provenance/applicability/classification/materiality, and attaches
E finding IDs and evidence references without duplicate actionable records.  The
original D.B handoff remains separately represented in V3 and public diagnostic
output.  Informational D.B records remain present; an E association is not a second
acceptance decision.

`build_prescription_acceptance_decision` remains the sole acceptance authority and
continues to apply its existing applicability, materiality, classification, and
acceptance-reference checks.  The only E-origin reference presently allowed is the
already-established `required_demanding_double_authorization`.  It may yield the
existing `recovery_reconciliation_review:required_demanding_double_authorization`
need when the selected evidence is materially unresolved.  E aggregate state,
coverage, advisory physiology, developmental protection, local opportunities,
flexible-rest preference, partial-period uncertainty, bounded search, and
diagnostic-only coverage do not create acceptance authority.  Controlled integration
is unchanged and consumes the resulting sole acceptance decision; F5d retains any
authorized upstream prescription reconsideration.

The E.F.2 controls verified that dated-hard, structural, conservation, and R6
failures retain their independent existing governing authority.  Unknown
demanding-double authorization adds exactly one established review requirement;
authorized evidence removes that unresolved requirement but does not establish
physiological compatibility or readiness.  Advisory uncertainty remains
informational, developmental protection does not itself establish interference,
flexible-rest limitations retain F5d ownership, partial-period uncertainty creates
no hard rest obligation, missing coverage creates no acceptance mapping, and an
otherwise acceptable candidate can reach the existing controlled-acceptance path.
The conflicting D.B/E control retains the source classification, materiality,
applicability, and provenance, attaches the E identity, and creates no invented
acceptance requirement.

The accepted 28-day reference (Nov. 16--Dec. 13, 2026) remains four periods and
1,200 conserved R2/R3/R4/R5 minutes, structural `PASS`, four successful R6 outcomes,
106 E findings, and 66/66 required evaluations.  E remains
`material_unresolved_feasibility`: the unresolved required finding is demanding-double
authorization; the single hard dated-constraint finding is supported; the eight
`not_evaluated` daily-rest findings are advisory and outside required coverage; and
the five associations are not five mandatory prescription problems.  Acceptance is
`review_required` for the existing baseline/tolerance, complete-week, workload, and
session-duration reasons plus exactly the authorized demanding-double review reason.
Controlled integration remains `unresolved_candidate_pending_reconciliation`.

### E.F traceability (E63--E70)

| ID | Governing scope / symbol | Runtime evidence |
|---|---|---|
| E63 | Planning specification §10; `generate_v3_diagnostic_report` pre-acceptance E seam | `test_internal_recovery_feasibility_reuses_final_selected_evidence_without_changing_v3_or_public_output` |
| E64 | Existing sole authority: `build_prescription_acceptance_decision` | `test_recovery_reconciliation_evidence_uses_existing_acceptance_materiality_pathway`; `test_selected_unresolved_demanding_double_authorization_requires_review_after_all_controlled_checks_pass` |
| E65 | Canonical D.B/E `problem_id` association | `test_evidence_for_existing_d_b_problem_is_associated_once_before_existing_acceptance` |
| E66 | Conflict preservation without overwrite or invented authority | `test_conflicting_d_b_record_remains_canonical_and_cannot_be_overwritten_by_e_evidence` |
| E67 | Existing hard/structural/conservation/R6 authorities | `test_applicable_dated_hard_restriction_independently_blocks_final_controlled_acceptance`; `test_each_actual_downstream_failure_is_independent_and_prevents_acceptance` |
| E68 | Authorized and unknown demanding-double controls | `test_established_demanding_double_authorization_does_not_create_unresolved_acceptance_requirement`; `test_demanding_double_authority_states_remain_distinct_from_compatibility` |
| E69 | Advisory/preference/coverage/partial-period isolation | `test_recovery_shortfall_preference_and_search_evidence_are_informational_to_acceptance`; `test_partial_week_and_search_cap_remain_explicitly_limited_not_global_infeasibility_proofs` |
| E70 | Representative/public determinism and original handoff preservation | `test_public_recovery_feasibility_projection_is_bounded_deterministic_and_preserves_existing_handoff`; persisted endpoint control |

E.G remains verification/deployment work only: full Python/browser regression,
selective owner-authorized staging/deployment, hosted identity and persisted-athlete
diagnostic checks, and diagnostic/acceptance/performance review.  It does not alter
live V2 or persistence boundaries.  F5d remains the future owner of problem-specific
upstream reconsideration, preserving objectives, hard constraints, stable identities,
provenance, determinism, and this sole acceptance authority; neither capacity
shortfall nor advisory uncertainty authorizes automatic workload reduction.
