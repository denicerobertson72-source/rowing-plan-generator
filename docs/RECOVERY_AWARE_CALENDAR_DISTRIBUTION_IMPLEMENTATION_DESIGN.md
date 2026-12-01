# Recovery-aware calendar distribution implementation design

**R9F.5c.D.A | November 29, 2026 | Technical audit and design only**

## 1. Scope, baseline, and source audit

Baseline: `355b5e43dd0c8dffb700a54e3664c440b4d0c605`. This design implements no runtime behavior. It preserves RA-01–08, T-01–05, RD-01–74, existing guards, controlled V3 isolation, and the sole final-acceptance owner.

The accepted C.2 production artifact is not available locally; its stated results are a reference only and must not be reconstructed or hard-coded. The canonical distribution specification is present as an untracked owner document. Existing unrelated web modifications and local artifacts are outside D.A.

## 2. Existing source architecture

| Concern | Current owner and reusable mechanism | D.B disposition |
|---|---|---|
| R4 calendar | `generate_training_days_v3` in `rowing_plan/training_days.py` | Extend this one controlled V3 owner only. |
| Capacity/rest/prohibitions | `DailyTrainingCapacity.usable_minutes` and `.permits` | Retain fixed rest and dated category/modality prohibitions. |
| Authority | `AuthoritativeComponentFact` seeded before generated components | Preserve unchanged; unknown-duration authority remains a rest-capacity commitment, never zero. |
| Combination | `CombinedDayPreferences`, `_can_combine`, candidate sort keys | Reuse; retain permission/preference/authorization/guard/timing/suitability as separate fields. |
| Continuous guards | `OperationalSequenceContext` and `evaluate_sequence_constraint` | Reuse unchanged for completed and projected context. |
| Alternative engine | `place_continuous_training_needs` in `continuous_placement.py` | It is bounded beam search for abstract needs, not R4; do not route D through it. |
| R5/R6 | `materialize_training_days_v3`; existing R6 quality path | Evaluate only after selected R4 candidate; never inside D candidate search. |
| Validation | `diagnostic_v3.py` conservation/structural validation and controlled integration | Retain unchanged. |

R4 is primarily a deterministic greedy capability-first placement algorithm, with bounded local partition/subset enumeration for selected duration partitions. It seeds authorities/races, checks capacity, permissions, combination preference, then sequence eligibility while generating components. It is neither a global calendar optimizer nor a recovery-aware search today.

## 3. Authority map

| Decision | Current owner | D.B may | Must preserve / upstream owner |
|---|---|---|---|
| Total physical dose | R2 | none | exact total; F.5d changes only |
| Category/period totals | R3 allocation | choose eligible dates only | exact segment/category totals; R3 |
| Modality, purpose, intensity | R3/R5/R6 | retain existing placement-supported value | no substitution/invention; upstream/R5/R6 |
| Frequency/duration/split | R3/R4 current component semantics | only existing authorized R4 partitioning | no independent protected-frequency or duration change |
| Fixed commitments/rest | dated constraints/authority | none | fixed exactly |
| Flexible rest/combination | profile/dated constraints | compare as strong preferences | no conversion to hard ban or selected rest without authority |
| Quality and assessment | R6/canonical authority | pass context to existing paths | no added/replaced workout |
| Acceptance | controlled integration | none | E/final owner only |

Current production data cannot reliably populate individual developmental roles, detailed strength load/familiarity, race demand/overlap, within-day timing, assessment authority, readiness, persistent cycle position, or health-return detail.

## 4. A–C/C.2 integration seam and daily context

Build an immutable `RecoveryDailyPlacementContext` immediately before R4 from pre-placement `RecoveryDemandContext`, `RecoveryIntent`, `ProtectionRequirements`, normalized dated constraints, `OperationalSequenceContext`, allocation segments, capacities and authorities. It contains status-qualified actual/authoritative/prospective exposure references, supported role/purpose references, multidimensional demand descriptors, fixed/flexible/plan-managed rest intent, capacity/unavailability, material versus nonessential unknowns, and policy provenance. Empty is not rest or readiness.

For each candidate, derive only prospective component/date relationships supported by R4 inputs; reuse C.2 interaction applicability (same-day, guard-relevant adjacent, explicit relationship), never an independent compatibility model. After selection, R5 materialization produces the existing post-materialization prospective demand/protection diagnostics. E remains the only independent recovery feasibility/acceptance stage.

For D.B, correct C.2 reporting by excluding inactive historical-uncompleted records from active-demand counts and role/interaction applicability while retaining their canonical identity and audit visibility. They are neither rest nor completed training.

### D.B.3a daily placement context (implemented diagnostic accounting)

`RecoveryDailyPlacementContext` is an immutable, candidate-local diagnostic record keyed by candidate ID and date. It reports usable capacity, explicit gross-versus-net accounting semantics, fixed-rest and unavailability status, known active physical minutes, whether those minutes are complete, fixed-authority and generated prospective subtotals, unallocated capacity (or `None` when unsupported), active exposure IDs and roles, recovery-purpose IDs, and historical-uncompleted audit IDs/counts. A gross capacity subtracts known fixed commitments once; independently supplied net capacity does not subtract them again. Unknown-duration authoritative occurrence is preserved, excludes a complete-rest interpretation, marks physical-minute completeness false, and leaves gross remaining capacity unresolved; it never becomes zero minutes.

Empty capacity is neither recovery intent nor actual rest; unavailable is not fixed rest; and explicit recovery purpose is distinct from easy endurance, including primary easy endurance. `planned_uncompleted` records remain canonical audit evidence through `historical_uncompleted_*` fields but are excluded from `active_anticipated_exposure_count`, active physical minutes and `active_role_inventory`. Unknown roles of genuinely active exposure remain explicitly represented as `unknown`.

The bounded R4 diagnostic payload retains the selected `daily_placement_context` and a deterministic `daily_placement_context_by_candidate` for original and evaluated candidates. Candidate projection replaces moved generated lineage, preserves supplied F.6.0 evidence, completed history, authorities and assessment evidence, and never calls R5/R6. This context is descriptive only: D.B.3b owns complete-rest capacity proof and D.B.3c/reconciliation/acceptance remain deferred.

### D.B.3b.1 complete-rest accounting (implemented; no proof yet)

`CompleteRestPeriodAccounting` is an immutable, deterministic per-candidate/per-allocation-period diagnostic. It classifies fixed complete rest, supported planned opportunities, additional flexible preference, empty eligible dates, movable generated-training dates, authoritative commitments, unknown-duration physical occurrence, active recovery, easy endurance, unavailable dates and fixed-rest conflicts. Known occurrence excludes complete rest even with unknown duration; active recovery and easy endurance are physical training; unavailable/empty history do not establish rest; and planned-uncompleted evidence remains audit-only. A fixed rest date counts toward flexible preference only when the explicit rest contract says so. Partial periods retain the original preference as unresolved without proration.

Capacity evidence for immediately eligible dates carries the established gross/net semantics, remaining-capacity value and completeness flag. This is input preparation only: it does not run the optimistic proof, relocate components, select a rest date, alter dose, or modify acceptance. D.B.3b.2 owns any aggregate capacity conclusion.

### D.B.3b.2 optimistic aggregate capacity proof (implemented diagnostic)

`CompleteRestCapacityProof` compares authorized generated workload to effective capacity on the same basis. For gross capacity it subtracts known fixed commitment minutes once; for independently established net capacity it does not subtract them again. It excludes fixed/unavailable dates, reserves the required number of legally reservable dates at the lowest effective capacity, and reports the resulting upper bound. The selected dates are mathematical witnesses only, never a calendar recommendation.

The proof reports distinct supported-rest, proven aggregate-shortfall, insufficient-eligible-date, unresolved-evidence, and aggregate-sufficient/placement-unproven outcomes. Unknown-duration authority invalidates a gross bound but may coexist with independently established net capacity; missing/partial/fixed-counting evidence remains unresolved unless a separately supplied supported independent upper bound proves impossibility. A positive aggregate margin establishes neither placement, recovery feasibility, selection superiority nor acceptance, and a shortfall never recommends dose reduction.

### D.B.3b.3 runtime integration verification

The proof is built for the original and each evaluated candidate from that candidate's daily context and period accounting. A relocation that conserves generated prescription and leaves the legal capacity inputs unchanged therefore yields the same authorized workload and upper bound; this is a proof property, not a selection preference. Focused R4 fixtures cover a 501-minute/460-minute/41-minute shortfall, a sufficient-but-placement-unproven variant, and a naturally supported strength move that remains selectable despite its independent aggregate shortfall. Existing bounded search and hard-eligibility diagnostics continue to report placement/search outcomes separately, so a capacity proof cannot be misreported as a sequence conflict, exhausted search, feasibility result, or acceptance decision.

### D.B.3c.1 recovery finding construction

R4 candidate construction now emits immutable recovery `ContextualFinding` records from the candidate-local daily context, rest accounting and capacity proof. Identities are stable per allocation period (or period/date), while applicability/evidence are recalculated after a move. The records distinguish satisfied and unsatisfied applicable flexible preference, supported planned opportunity, explicit fixed rest, physical active recovery/easy endurance, unavailable time, authoritative unknown-duration occurrence, unresolved counting/partial-period semantics, and proof outcome. They carry source provenance from the existing daily-context/accounting/proof contracts. The proof remains descriptive: a conserved shortfall is the same concern across equivalent candidates, and an aggregate-sufficient bound becomes `not_evaluated` rather than recovery feasibility. No recovery-specific comparator or selector rule is added in D.B.3c.1; normal matching retains unresolved/unmatched trade-offs for D.B.3c.2.

### D.B.3c.2 matched joint comparison

An explicit planned-rest constraint now has a finding for every candidate rather than appearing only once it becomes feasible. The unchanged semantic ID lets the existing comparator distinguish a real change in applicability from omitted evidence: blocked planned rest is a supported concern for an applicable preference; candidate-supported planned rest is supported favorable. The capacity proof is not a second favorable finding for that same benefit, so it remains visible but non-decisive when it merely confirms satisfaction. This preserves comparison safeguards while allowing a naturally matched recovery improvement to participate with developmental findings. Extra opportunities beyond an already satisfied preference remain non-improving, and shortfall/unknown evidence, hard eligibility and selection limits retain their existing independent roles.

### D.B.3c.3 result and reconciliation diagnostics

The final R4 payload exposes `recovery_placement_result` as a compact reference summary, not a second decision model. It provides public candidate identity, original/selected component-date mappings, exact conservation, selected comparison, search evidence and non-feasibility/non-acceptance limitations. `recovery_reconciliation_evidence` contains only period-scoped shortfall/insufficient/unresolved proof evidence and selected comparative uncertainty, retaining provenance and `diagnostic_only_reconciliation_not_started`. Detailed candidate contexts, findings and proofs remain once in their bounded native payload locations. No upstream revision, reconciliation decision, acceptance conclusion or performance optimization is introduced; those belong to D.B.4 and D.B.5.

An integrated production fixture also establishes the intended trade-off behavior: a move can free an applicable planned complete-rest date while creating a new primary-easy interaction uncertainty. The matched rest benefit is retained, the new uncertainty is retained, and that alternative cannot claim supported dominance. This uses existing protection construction and comparison safeguards, not an added recovery hierarchy.

### D.B.4.1 structured reconciliation handoff

`RecoveryReconciliationHandoff` is a compact immutable projection of selected R4 evidence, not a reconciler. Stable semantic record IDs separate mathematical shortfall, insufficient rest-date eligibility, unresolved capacity/rest semantics, material comparative/evidence uncertainty, nonessential uncertainty and bounded-search limitation. The records point to the existing detailed proof, contextual findings, comparison and candidate evidence, retaining period/finding identity, provenance, materiality, limitations, owner boundary and diagnostic-only status. The diagnostic adapter exposes these records directly. It does not revise prescription dose/composition, choose a remedy, establish feasibility, invoke acceptance, or replace F.5c.E/F.5d/D.B.4.2 responsibilities.

### D.B.4.2 existing acceptance authority integration

The handoff is consumed only by `build_prescription_acceptance_decision`, after R4/R5 evidence exists. Applicable selected material-unresolved comparative/evidence records become ordinary `review_required` decision evidence in that existing authority. Capacity shortfall associated with flexible preference, insufficient eligible dates, nonessential uncertainty and bounded search remain informational records, preserving their traceability without becoming hard infeasibility or an independent acceptance veto. Selection, dominance, provisional contextual selection, conservation and sufficient aggregate capacity never confer acceptance. No new status/policy branch is introduced; the additive review requirement is stable per handoff problem ID and D.B.4.3 remains responsible for the distinct positive-path check.

### F.6.0 evidence attachment (implemented additive prerequisite)

F.6.0 resolves only the prospective-strength evidence transport gap identified while attempting D.B.2c natural coaching evidence. It is an owner-authorized sequencing adjustment, not a new placement, physiological, or acceptance owner. The optional `prospective_developmental_demand_evidence` attachment is keyed by an existing R4 component `source_lineage_id`, so an alternative preserves the same supplied evidence when that component moves. It carries supported strength familiarity/explosiveness, developmental role, purpose subtype, relative loading, muscular and neuromuscular demand qualification, provenance, and uncertainty.

The attachment is validated before candidate projection: exact lineage association, supported field/type/value vocabulary, canonical sorted representation, and recursively immutable values. Missing attachment remains compatible with existing callers and remains unknown. An unmatched lineage cannot attach to another component. Purpose and relative loading are separate dimensions; mobility/stability plus high relative loading is not a structural contradiction. Invalid/unusable descriptors are rejected or remain explicitly unknown, never favorable by default.

Projection replaces a moved lineage's prospective exposure and preserves completed historical and authoritative evidence; it neither duplicates duration nor invokes R5/R6. `RecoveryDemandContext` carries the supplied fields/provenance/uncertainty and applies only existing qualified muscular/neuromuscular dimension semantics. `ProtectionRequirements` consumes existing purpose/interaction semantics, without inferring magnitude, recovery interval, authorization, suitability, or selection superiority. Known qualification is evidence status, not a demand magnitude; relative loading is not an interval; conditional compatibility is not physiological suitability; and developmental purpose does not override other supported evidence.

Consequently F.6.0 supplies bounded candidate evidence but does not establish a natural calendar improvement, demanding-double authorization, independent recovery feasibility, or final acceptance. Richer strength prescription/developmental evidence, timing, race/assessment context, and any policy that turns evidence into a coaching-selection conclusion remain F.6/R9H/D.B.2c responsibilities.

### D.B.2 final comparison boundary

Candidate findings are recomputed from candidate-local projected exposure facts. The only naturally demonstrated directional result is removal of the existing PP-rowing/explosive-strength overlap consideration after an eligible relocation; it remains a relative placement result, not recovery clearance. Material primary easy-endurance importance, competition demand gaps, assessment duration/effort/timing gaps, and purpose-combination suitability remain visible rather than receiving an arbitrary priority. Eligible consecutive training and original calendars are retained when alternatives have no supported comparable advantage; fewer consecutive days, fewer interactions, or separation alone do not establish superiority. Assessment physiological evidence is passed into each candidate-local demand rebuild so identity/protocol evidence is preserved while dates and relationships are recomputed.

Deferred ownership remains F.6 (richer prospective roles/strength evidence), R9H (timing, event episodes, external coached commitments), F.9/R9H (assessment authority and schedule context), F.5c.E (independent feasibility/acceptance), and F.5d (upstream reconciliation). No numerical score, new threshold, spacing rule, or acceptance owner is introduced.

## 5. Flexible-rest feasibility

For each requested complete-rest period, calculate an optimistic upper bound from effective daily capacity after unavailable/fixed-rest dates and known authoritative commitments, without double subtraction. Unknown-duration physical commitments mark the date occupied/materially unresolved; they are never zero. Compare the remaining upper bound with the original authorized period/category totals.

`proven_capacity_incompatibility` requires an upper-bound shortfall. A sufficient upper bound is not proof of placability: run bounded R4 candidate comparison and report `search_exhausted` or a typed constraint conflict separately. Continue comparison for non-rest improvements even when rest cannot be fulfilled. A gap is a reconciliation finding, never a recommended dose reduction.

## 6. Candidate generation and comparison

Preserve the original R4 calendar as candidate zero. Generate only existing-authorized local operations: move an eligible non-authoritative component, swap two eligible placements, reconsider flexible-rest date, combine/separate where existing preferences/capacity permit, and use existing duration partitioning. Do not cross allocation periods, move fixed facts, alter totals/category/modality/purpose/intensity, or call R5/R6 inside search.

Hard eligibility precedes comparison. Eliminate a candidate only when a comparable candidate is no worse on every applicable material finding and better on one. Unmatched material unknowns prevent dominance. Then compare supported developmental protection and recovery-intent findings, meaningful flexible-rest/combination-avoidance preference, ordinary preferences, regeneration stability, and finally canonical candidate identity. Conflicting supported advantages yield `unresolved_tradeoff`; deterministic selection is provisional, not superior or accepted.

Proposed D.B computational budget for owner approval: generate at most 24 deduplicated one-operation alternatives plus original; at most 12 second-operation alternatives from the best eligible first-operation states; maximum 37 candidate evaluations; stable ordering by operation type, component identity, then ISO dates. Continuous context is the existing normalized/projection state, not a new physiological lookback. Complexity is O(C × components × eligible dates × existing sequence check); bounded candidate count makes practical cost predictable. Exhaustion is not infeasibility.

## 7. Result and reconciliation contracts

`RecoveryPlacementResult` should serialize version/policy refs; original/selected IDs and calendar provenance; original authorized prescription reference; compact daily role/demand refs; rest request/fulfillment; changes/rationale; hard eligibility/conservation; comparable findings and unresolved trade-offs; search bounds/count/termination; representative rejected alternatives; `diagnostic_only` and `private_readiness_used=false`. It must not serialize every search state.

`RecoveryReconciliationHandoff` should carry stable ID, classification, policy/date/exposure IDs, candidate refs, evidence/limitations/materiality, quantified proof scope where applicable, alternatives, owner, requested review and authority status. Classifications: hard violation, established capacity incompatibility, unfulfilled strong preference, contextual concern, material unresolved evidence/authority, nonessential uncertainty, search limitation, not applicable/not evaluated. Route dose to R2, composition to R3, placement to R4, materialization to R5, physiology to R6/E, and acceptance only to existing controlled integration/F.5d.

## 8. Controlled integration, decomposition, and tests

D.B seam: after existing R3/R6 inputs are available and before current generated R4 placement finalizes, construct context, retain original result, select only a hard-eligible candidate, then call existing R5/R6/validation interfaces once for the selected result. Live V2, persistence, APIs, profile schema, final acceptance and private-readiness behavior remain untouched. D.C verifies focused/full regressions and production comparison.

Proposed tests: feasible rest improvement; proven aggregate versus category/duration incompatibility; fixed/flexible commitment authority; compatible/prohibited/unknown double distinctions; primary easy-endurance protection; contextual consecutive/cross-week exposure; inactive history exclusion and missing-not-rest; race/assessment identity; partial-period conservation; dominance, unknowns, unresolved trade-offs, stable ties/regeneration; search exhaustion; exact conservation; deterministic serialization excluding timings; benchmark budget; live/persistence/private-readiness isolation; pure-contract versus production-availability cases.

### D.B.4 acceptance evidence boundary

Selected recovery reconciliation evidence is constructed after R4 candidate evaluation/selection, passed unchanged to the existing prescription-acceptance authority, and then referenced by controlled R3–R6 integration. It has no independent acceptance or workload authority. A material comparison classification is diagnostic-only unless that exact problem carries an established existing acceptance requirement. Unresolved demanding-double authorization is the verified required-authorization case; unresolved comparative evidence, flexible-rest preference/proof, bounded search and nonessential uncertainty are not automatic acceptance vetoes. The positive control keeps the identical authorized proposal and all R3–R6/structural/conservation outcomes, while removing the applicable authorization requirement; it retains the existing provisional final-controlled state. R5/R6 are never invoked in R4 candidate search.

The maintained D.B requirement-to-test matrix is [RECOVERY_AWARE_DB_TRACEABILITY.md](RECOVERY_AWARE_DB_TRACEABILITY.md). It separately records verified contracts, controlled evidence, natural-runtime evidence, and intentionally deferred owners without changing the approved design.

## 9. Owner decisions required before D.B

1. Approve the proposed 24/12/37 computational budget or substitute explicit bounds.
2. Approve whether explicit contextual relationship IDs are an available D.B input or remain diagnostic-only until a future source contract.
3. Confirm R4's existing duration partitioning is the full authorized scope for any split/merge operation.
4. Approve typed treatment of unknown-duration authoritative commitments in flexible-rest upper-bound proof.
5. Confirm how a reproducibly selected unresolved candidate is displayed without implying superiority or acceptance.

## 10. Deferred limitations

F.6: workout roles and richer strength context. R9H: race/episode/timing inputs. F.9/R9H: assessment authority/interactions. F.5c.E: independent recovery evaluation. F.5d: authorized upstream dose/composition reconciliation. No D.B implementation may claim these production capabilities.

## 11. D.A.1 technical dispositions — pending final owner confirmation

### D.B.0 implemented pre-placement seam

`build_continuous_training_exposure_ledger` now accepts `training_days=None`, producing the same canonical history, authority and assessment ledger without generated calendar exposures. `generate_v3_diagnostic_report` builds this snapshot and its `RecoveryDemandContext` immediately before calling `generate_training_days_v3`, then supplies it through the new immutable `recovery_context` parameter. D.B.0 intentionally leaves R4 behavior unchanged; the parameter is reserved for approved later D.B candidate work. The existing post-R4 ledger and post-materialization refinement remain on the selected-candidate path, so generated/R5 information is not available to the pre-placement snapshot.

### D.B.0 completion — pre-placement context and candidate projection

Before R4, `diagnostic_v3.generate_v3_diagnostic_report` now constructs baseline/tolerance evidence, the independent `RecoveryIntent`, and `ProtectionRequirements` from the history/authority-only ledger and existing R2/R3 proposal. They are passed as an immutable three-part `recovery_context`; R4 deliberately does not consume it in D.B.0. Category-progression compatibility remains after R4/R5 because it describes the selected proposal and must not become circular placement input.

`project_prospective_candidate_exposure_ledger` provides a pure Stage-B test capability. It accepts only R4 component/date facts, identifies a component by stable `source_lineage_id`, replaces rather than duplicates a prior prospective placement, recomputes candidate-local daily facts, and preserves actual/authoritative evidence. It does not generate alternatives, invoke R5/R6, infer unavailable demand, select a candidate, prove rest capacity, or affect acceptance. The selected-candidate post-materialization ledger continues to refine the same `component:<id>` exposure rather than create additional training credit.

| ID | Proposed disposition |
|---|---|
| DA-01 | Production default evaluates at most 37 full candidates: original, up to 24 one-operation, and up to 12 two-operation alternatives. Sensitivity fixtures use 13/37/73/145 only as benchmarks. |
| DA-02 | Explicit relationship IDs are usable only when an existing supported contract supplies valid type, provenance, active status and applicability. No inferred IDs or interference. |
| DA-03 | Retain current R4 allocation semantics. Initial D.B prefers placement-only operations; split/merge/frequency/duration/modality/purpose/intensity authority is deferred unless the source audit proves an existing authorization. |
| DA-04 | Any known authoritative physical occurrence excludes that date from requested complete rest, even with unknown duration. Unknown duration remains unknown; upper-bound proof states its assumptions. |
| DA-05 | A reproducible provisional candidate may be selected after unresolved trade-offs, but selection, supported improvement, E feasibility, and final acceptance remain distinct. |

### DA-T01 — exact integration dependency

`diagnostic_v3.generate_v3_diagnostic_report` currently obtains normalized/current state, R2, R3 allocation, R6-derived rowing quality plans, capacity/dated constraints/authorities, then calls `training_days.generate_training_days_v3`; R5 is `materialization_v3.materialize_training_days_v3`; downstream structural/conservation and `controlled_prescription_integration.build_controlled_prescription_integration` consume their results. D.B must insert an optional recovery-aware comparison *inside the existing R4 owner after its normal original candidate is constructible and before its selected calendar is returned*. Candidate generation may use upstream R2/R3, quality-plan inputs, capacities, authorities, sequence context, and pre-placement A–C context only. It must not require or repeatedly call R5/R6. The original R4 result is candidate zero, retained with its existing component/calendar identity; alternatives are immutable derived states, not a parallel scheduler.

### DA-T02 — rest-capacity proof

For a period and a requested set of rest dates, define `effective_capacity(d)` as `DailyTrainingCapacity.usable_minutes` after unavailable/fixed-rest status. A known authoritative occurrence makes `d` ineligible for requested complete rest. If its duration is known and already counted in the R3 gross period total, subtract it once from both gross demand and effective capacity accounting through the existing R4 authority reservation; if it is additional to the prescription, subtract it only from capacity and report additional-authority scope. If duration/accounting provenance is unknown, do not assign minutes: mark proof scope materially unresolved and exclude that date from rest eligibility.

With one accounting basis only, `upper_bound = sum(effective_capacity(non_rest_eligible_dates)) - known_additional_authority_minutes`. Compare it to the corresponding remaining unallocated authorized demand; never compare gross demand to net capacity. A negative upper-bound margin proves aggregate incompatibility only when every excluded date and authority accounting is known. A nonnegative margin proves neither category/modality feasibility nor placement feasibility. Multiple rest dates repeat the eligibility exclusion over their union. Fixed rest satisfies a flexible request only if the underlying rest contract says it counts; otherwise it is an unavailable date, not fulfillment. Example: 500 gross with a 60-minute counted authority on a 600-capacity non-rest set has 440 remaining demand and 540 remaining capacity, not 500 versus 540 or 440 versus 600. An unknown-duration authority excludes its date and prevents a quantitative proof rather than becoming zero.

### DA-T03 — deterministic coverage

Full evaluation budget is 37; raw generation attempts are capped at 240; search depth is two operations. Canonical candidate identity is a sorted tuple of stable underlying component lineage plus proposed dates and existing partition signature. Duplicates and hard-ineligible states count toward generation attempts but not full evaluations. Generate conflict-directed operations from affected periods/dates first, then rotate remaining affected periods and operation classes in stable hash/lineage/date order; this prevents chronological starvation without per-week quota. Retain a coverage record by affected period and operation class. Rank eligible first-operation states only by hard-safe comparable findings and canonical identity; choose distinct state/period representatives before filling remaining second-operation slots. Terminate at budget, exhausted operations, or no eligible state. Report `budget_exhausted` separately from infeasibility; no optimality claim.

### DA-T04 — comparison procedure

Stable finding key: `(requirement_class, policy_id, subject_lineage_ids, date_or_period, relationship_scope)`. Each candidate must evaluate the same required finding set; an absent key is `not_evaluated`/`missing`, never favorable. A supported removal is favorable only when the candidate's date/lineage evaluation explicitly yields `not_applicable` with evidence. Material unknown/missing/unmatched findings prevent dominance; nonessential unknowns remain visible but do not decide it.

```text
eligible = candidates without known hard violation
for a,b in eligible:
  a dominates b only if all comparable material findings are no worse,
  at least one is supported-better, and a has no unmatched material concern
remove dominated candidates
compare remaining jointly: supported developmental protection, recovery intent,
requested complete-rest fulfillment, meaningful combination avoidance, uncertainty
if a supported resolution is not established: retain typed unresolved trade-off
use ordinary convenience, regeneration stability, then canonical identity only among comparable candidates
```

Worked results: (1) same findings plus fulfilled flexible rest dominates an otherwise identical calendar; (2) protected primary easy endurance versus fulfilled rest is incomparable unless supported context resolves it; (3) a candidate missing a strength-demand assessment does not beat one with a known concern; (4) identical comparable calendars tie by stable identity. No numerical fatigue score or fixed developmental-over-rest hierarchy is used.

### DA-T05/06 — concrete R4 authority and lineage

`generate_training_days_v3` owns date assignment and current component construction from allocation segments; `allocation_segment_id`, `stable_component_identity`, `_make_component`, `eligible_days`, `remaining`, `_can_combine`, and existing duration partition helpers reveal the current invariants. Initial D.B authorizes only moving/swapping generated eligible components and reconsidering flexible rest/combination through those existing checks. It does not authorize frequency change, splitting/merging, or new duration redistribution beyond an already-selected current R4 partition. `AuthoritativeComponentFact` never moves.

Alternative state maps immutable stable underlying lineage to one proposed placement. A move replaces, never supplements, that lineage in the candidate. Completed history and authorities are shared immutable facts. Candidate-specific prospective exposure records are recomputed from proposed dates with active-demand eligibility, then passed to shared C.2 semantics; original interaction findings are never reused. This preserves common finding scope and prevents missing diagnostics from appearing beneficial.

### DA-T07 — acceptance integrity

Existing controlled integration already distinguishes `r4_feasibility`, R5/R6 feasibility, structural/conservation validation, and prescription acceptance. D.B must add no acceptance decision: a selected candidate with material unresolved authority/evidence remains a diagnostic candidate and emits a typed placement/reconciliation finding. It may be structurally conserved and R6-feasible without being represented as E-recovery-feasible or finally accepted. A positive fixture must show this explicitly.

### DA-T08 — traceable tests and benchmarks

| Scenario | Expected result | RD/policy | Proposed location |
|---|---|---|---|
| One-operation rest/combination improvement | supported candidate beats original | RD-09–18,29–38,51–62 | `test_recovery_placement_v3.py` |
| Two-operation and later-week improvement | bounded coverage finds/reports it | RD-13,39–40,53,58–60 | same |
| Aggregate rest shortfall / category conflict | typed proof versus non-proof | RD-10–18,49,66 | same |
| Duplicate-heavy, mixed known/unknown authority | dedupe; unresolved unknown retained | RD-07,25–26,60,72 | same |
| Primary easy, prohibited/unknown double, assessment/race | guards/authority preserved | RD-03,29–47 | same + existing sequence tests |
| Inactive history/missing logs/partial period | no active credit; exact conservation | RD-26,39–41,49,70 | V3 diagnostic tests |
| Incomparable trade-off/original appropriate | provisional or original with rationale | RD-55–61,74 | placement tests |
| Long horizon | deterministic bounded overhead | RD-53,58–60 | benchmark-marked test |

For each 13/37/73/145 benchmark, configure attempts at 4× the evaluation budget, depth two, and record attempts, unique/full evaluations, duplicate/ineligible counts, period/operation coverage, supported improvements, unresolved trade-offs, runtime overhead, payload size, and deterministic selected identity. These are measurements to collect in D.B/D.C, not asserted performance results or production defaults.

**D.B.5.2d measurement note (November 30, 2026):** the private C/J/K automatic
multi-period corpus now records these fields for 20 configurations in
`RECOVERY_AWARE_DB_SEARCH_MULTI_PERIOD_CORPUS.json` and its referenced source
artifacts. The observations remain configuration-level benchmark evidence, not a
production-limit recommendation; D.B.5.2e owns comparative engineering assessment.

**D.B.5.2e assessment note (November 30, 2026):** the completed 52-record
comparison is retained in `RECOVERY_AWARE_DB_SEARCH_FINAL_COMPARATIVE_ASSESSMENT.md`.
It identifies bounded breadth and depth limitations but recommends no default search
change pending D.B.5.3 measurement and owner review.

**D.B.5.3a measurement note (December 1, 2026):** repeated local automatic-search,
normalization, serialization, and byte measurements for 16 accepted cases are in
`RECOVERY_AWARE_DB_SEARCH_PERFORMANCE_RESULTS.md` and its raw artifact. They are
preliminary engineering evidence only; D.B.5.3b owns component attribution and full
V3 response measurement.

**D.B.5.3b measurement note (December 1, 2026):** exact ordinary R4 component
accounting and complete local V3 public-response-content measurements are retained
in `RECOVERY_AWARE_DB_SEARCH_COMPONENT_AND_V3_PERFORMANCE.json`. They establish no
payload redesign; D.B.5.3c owns deployment-readiness conclusions.

**D.B.5.3c deployment-readiness note (December 1, 2026):** the final local phase
observation attributes the largest measured portion of a matched 28-day complete V3
fixture to R4 (11,184.774 ms of 14,138.547 ms), with R3 allocation at 2,791.486 ms;
timers overlap and several downstream phases are not separately measured. Public
payload construction excludes the internal recovery-placement object. The 28-day
public body was 527,753 bytes in actual local `JSONResponse` construction, not the
3,909,234-byte internal R4 diagnostic, and no response-size blocker is demonstrated.
Keep the bounded 37/240/24/12/depth-two search and defer search/payload optimization
unless hosted evidence demonstrates a practical blocker. No independent recovery
feasibility, acceptance, routing, persistence, or placement-policy authority is
created by these measurements.

**D.B.5.4 closeout note (December 1, 2026):** the engineering closeout record is
`RECOVERY_AWARE_DB_ENGINEERING_CLOSEOUT.md`. It confirms the existing bounded
distribution architecture and 37/240/24/12/depth-two production configuration, and
records D.C plus hosted verification rather than performing them. It preserves the
boundary between selected-calendar distribution, independent recovery feasibility,
upstream prescription reconsideration, and the existing sole acceptance authority.
