# D.B.5.2 search-budget sensitivity observations

Executed 2026-11-30 in the repository Python environment using the private experimental `search_limits` seam on the existing R4 `_apply_recovery_aware_placement` pathway. The public `generate_training_days_v3` call does not accept or pass this argument; its defaults remain 37 evaluations, 240 raw attempts, 24 first-operation alternatives, 12 second-operation alternatives, and depth two.

## Configurations

| Evaluation limit | First-operation limit | Second-operation limit | Raw attempts | Depth | Rationale |
|---:|---:|---:|---:|---:|---|
| 13 | 8 | 4 | 52 | 2 | Small breadth; `1 + 8 + 4 = 13`. |
| 37 | 24 | 12 | 240 | 2 | Approved production default. |
| 73 | 48 | 24 | 292 | 2 | Doubles operation breadth without reducing generation opportunity. |
| 145 | 96 | 48 | 580 | 2 | Fourfold default evaluation breadth; depth remains two. |

Raw-attempt limits intentionally scale with breadth. These observations therefore measure the bundled experimental configuration, not evaluation count in isolation.

## Completed production-path fixture

Fixture: existing two-operation order-invariance strength/easy-rowing calendar (`test_recovery_candidate_two_operation_paths_have_canonical_order_invariance`), invoked through the production R4 candidate builder without supplied findings, comparator, eligibility, or selector substitution. It has two generated components and four reachable raw moves; it is a determinism/default-behavior control, not a sufficient multi-period stress fixture.

| Limit | Evaluations | Raw attempts | Candidate projections | Selected | Termination | Rejections | R5/R6 in search |
|---:|---:|---:|---:|---|---|---|---|
| 13 | 4 | 4 | 0 | `original` | `search_space_exhausted` | none | false |
| 37 | 4 | 4 | 0 | `original` | `search_space_exhausted` | none | false |
| 73 | 4 | 4 | 0 | `original` | `search_space_exhausted` | none | false |
| 145 | 4 | 4 | 0 | `original` | `search_space_exhausted` | none | false |

The selected identity, selection rationale, counts, termination, exact component conservation, and no-R5/R6 result were identical on repeat. Larger limits supplied no demonstrated benefit because the reachable search space exhausted at four candidates. This is evidence of determinism and diminishing returns for this fixture only; it is not a claim about multi-period coverage.

## D.B.5.2b counter definitions and expanded 37-limit observation

Instrumentation is present only when the private direct caller passes `benchmark_measurement=True`; ordinary R4 diagnostic output does not receive a measurement field. A **generation attempt** is a target that already passed basic target eligibility and is sent to the existing candidate builder. A **hard-ineligible candidate** is an attempted build rejected by its existing capacity/combination/sequence guard. A **distinct evaluation** is the original or a newly canonical candidate retained for findings/comparison. A **duplicate-generation attempt** is a successfully built candidate whose canonical identity was already present; it overlaps raw attempts but is not a distinct evaluation. First/second-operation counts are distinct alternatives retained at each depth. Therefore `original + first + second = distinct evaluations`, while raw attempts also include duplicate and hard-ineligible attempts.

For the 37/24/12/240 control: original evaluations = 1; first-operation evaluations = 2; second-operation evaluations = 1; distinct evaluations = 4; eligible evaluated = 4; raw attempts = 4; duplicates = 1; hard-ineligible = 0; actual maximum depth = 2. The sole allocation period received four attempts and four distinct candidate evaluations. Attempted operation coverage was two depth-one and two depth-two moves; evaluated coverage was two depth-one and one depth-two moves. Termination was `search_space_exhausted`, selected candidate was `original`, and no R5/R6 was called. A monotonic elapsed observation was 0.846 ms in this one run; it is preliminary and excluded from deterministic equality. Serialized size is measured externally in the D.B.5.2b note below; D.B.5.3 still owns repeated payload analysis.

Allocation-period **event counts** (`generation_attempts_by_allocation_period` and `distinct_evaluations_by_allocation_period`) count operations/components, not unique periods or candidate records. The separate `attempted_allocation_period_ids` and `evaluated_allocation_period_ids` fields are unique period identities. A multi-component candidate is credited only for the period(s) of its moved component(s), never every period represented in its unchanged calendar.

### D.B.5.2b closeout measurements

The existing maximum-combined-day guard produced a real hard-ineligible attempted alternative: the raw attempt was retained, `hard_ineligible_candidates` incremented, `maximum_combined_days_per_week` remained the rejection reason, and the candidate did not become a distinct/projection comparison candidate. An experimental `max_evaluations=2` fixture reached `evaluation_cap` with remaining raw budget; a separate `max_raw_generation_attempts=1` fixture reached `raw_generation_attempt_cap` with remaining evaluation budget. Neither termination claims infeasibility or exhausted global scope.

Payload size is measured outside the product payload using `fastapi.encoders.jsonable_encoder`, `json.dumps(sort_keys=True, separators=(",", ":"))`, and UTF-8 byte length without mutation. In the small-space control, ordinary recovery-placement payload was 35,956 bytes; the one-run instrumented payload was 37,408 bytes; added measurement content was 1,452 bytes. The elapsed-time representation can vary slightly. These are single-run observations only.

### D.B.5.2b multi-period coverage correctness

`test_benchmark_instrumentation_multi_period_coverage_tracks_only_moved_component_period` constructs three consecutive two-day allocation periods with generated rowing, strength, and rowing components (60 total minutes). Under a two-evaluation experimental cap, all three allocation segments remain in the selected candidate calendar, while the single retained relocation affects one period only. The unique attempted/evaluated period-ID sets both contain that one moved-component period; generation event count is 1 and distinct evaluation event count is 1 for that period. The other two represented-but-unchanged periods receive no affected-period credit. The run terminates at `evaluation_cap`, retains exact 60-minute conservation, calls no R5/R6, and repeats with identical non-timing mappings, coverage, comparison, selection, and termination. Ordinary output has no benchmark measurement field. This is instrumentation correctness only, not a multi-period search-sensitivity result.

### D.B.5.2c.1 retained small-space control

Machine-readable four-configuration control measurements are in [RECOVERY_AWARE_DB_SEARCH_BENCHMARK_CONTROL.json](RECOVERY_AWARE_DB_SEARCH_BENCHMARK_CONTROL.json). This is valid Scenario F duplicate-generation and Scenario I original-retention control evidence only: each configuration exhausted a four-candidate space, retained the original, recorded one duplicate attempt, and produced no search-budget sensitivity. It must not be substituted for the required A/D/E/G/H natural benchmark measurements or Scenario B.

## D.B.5.2c.1 Scenario A — natural explosive-strength / peak-power separation

The persistent, diagnostic-only harness is
[`scripts/benchmark_recovery_search.py`](../scripts/benchmark_recovery_search.py).
It invokes the existing private R4 owner with `search_limits` and
`benchmark_measurement=True`; it does not reimplement candidate generation,
projection, eligibility, findings, comparison, or selection. It currently exposes
Scenario `A` and accepts `--scenario A`, `--config {13|37|73|145|all}`, and a
required `--output` destination, so later scenarios can reuse the execution and
serialization infrastructure without changing production behavior.

Scenario A is the natural production evidence setup from
`test_r4_selects_naturally_supported_explosive_strength_peak_power_separation`:
65 minutes across 2026-01-05–07, with generated explosive strength and a
peak-power rowing component initially on 2026-01-05. The supplied lineage-keyed
evidence is `explosive_strength`, known neuromuscular qualification,
`benchmark_coach` provenance, and unknown within-day timing. The candidate moves
the strength component to 2026-01-07. The original supported material concern is
`peak_power_with_explosive_strength_neuromuscular_overlap`; the matched selected
finding is supported-not-applicable after candidate evaluation. This is a supported
relative placement result, not recovery feasibility or prescription acceptance.

Reproducible commands used:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/benchmark_recovery_search.py --scenario A --config all --output /private/tmp/db52c-scenario-a.json
PYTHONDONTWRITEBYTECODE=1 python3 scripts/benchmark_recovery_search.py --scenario A --config 37 --output /private/tmp/db52c-scenario-a-repeat.json
```

The retained machine-readable corpus is
[`RECOVERY_AWARE_DB_SEARCH_SCENARIO_A.json`](RECOVERY_AWARE_DB_SEARCH_SCENARIO_A.json).
It contains the structured search counters, mappings, findings, comparison,
uncertainty, conservation, R5/R6 flag, and external serialized byte counts for
each result.

| Evaluation limit | Actual evaluations (original / first / second) | Raw / duplicate / hard-ineligible attempts | Actual depth | Termination | Selected | Elapsed ms | Ordinary / instrumented bytes |
|---:|---|---|---:|---|---|---:|---:|
| 13 | 9 (1 / 4 / 4) | 13 / 5 / 0 | 2 | `search_space_exhausted` | strength to 2026-01-07 | refreshed in artifact | refreshed in artifact |
| 37 | 9 (1 / 4 / 4) | 13 / 5 / 0 | 2 | `search_space_exhausted` | strength to 2026-01-07 | refreshed in artifact | refreshed in artifact |
| 73 | 9 (1 / 4 / 4) | 13 / 5 / 0 | 2 | `search_space_exhausted` | strength to 2026-01-07 | refreshed in artifact | refreshed in artifact |
| 145 | 9 (1 / 4 / 4) | 13 / 5 / 0 | 2 | `search_space_exhausted` | strength to 2026-01-07 | refreshed in artifact | refreshed in artifact |

All four measurements have the same selected candidate
`cmp_679af35feb4dec5deadc6914@2026-01-07`, supported-dominance selection, one
affected allocation period (`r3:2026-01-05:2026-01-07`), and no hard-ineligible
reason. The candidate space exhausts before any configured limit becomes binding;
therefore this is not evidence that the four budgets are equivalent on a broader
corpus. Component identity and 65-minute physical-dose conservation hold, and no
R5/R6 call occurs. Material developmental-role uncertainty remains visible for the
rowing and strength lineages.

Repeating the 37-limit run produced identical candidate identity, mapping, findings,
comparison, counters, rationale, and termination when `elapsed_search_ms` is
excluded. Ordinary R4 output has no `measurement` field; instrumentation is present
only in the private benchmark invocation. Payload sizes and elapsed times are
preliminary single-run observations, not a performance claim.

## D.B.5.2c.1 natural runtime extension — D, E, G, H

The same persistent harness now registers the accepted production-path fixtures
`D`, `E`, `G`, and `H`. Each command checkpoints its four records:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/benchmark_recovery_search.py --scenario D --config all --output docs/RECOVERY_AWARE_DB_SEARCH_SCENARIO_D.json
PYTHONDONTWRITEBYTECODE=1 python3 scripts/benchmark_recovery_search.py --scenario E --config all --output docs/RECOVERY_AWARE_DB_SEARCH_SCENARIO_E.json
PYTHONDONTWRITEBYTECODE=1 python3 scripts/benchmark_recovery_search.py --scenario G --config all --output docs/RECOVERY_AWARE_DB_SEARCH_SCENARIO_G.json
PYTHONDONTWRITEBYTECODE=1 python3 scripts/benchmark_recovery_search.py --scenario H --config all --output docs/RECOVERY_AWARE_DB_SEARCH_SCENARIO_H.json
```

| Scenario / source regression | Limits 13 / 37 / 73 / 145: actual evals, raw attempts, selected result | Observed limit behavior |
|---|---|---|
| D — `test_r4_constructs_candidate_specific_recovery_contextual_findings` | 7 evals, 7 raw, 1 duplicate, 0 hard-ineligible at every limit; selected `cmp_ab39242784abf11581c5ced8@2026-01-06` by supported dominance | Every run exhausted the same depth-one space. The flexible and planned-rest concerns changed from supported concern to supported favorable; this is not recovery-feasibility proof. |
| E — `test_r4_runtime_complete_rest_proof_is_conserved_candidate_independent_and_nonselecting` | 1 eval, 42 raw, 0 duplicate, 42 hard-ineligible; original retained at every limit | The proof remained 501 authorized workload, 460 optimistic remaining capacity, and a 41-minute proven shortfall. It did not revise workload or act as a hard flexible-rest quota. |
| G — `test_r4_candidate_daily_contexts_are_isolated_and_preserve_canonical_evidence` | 9 evals, 13 raw, 5 duplicates, 0 hard-ineligible; original retained at every limit | Fixed authority/history were retained; unknown-duration authority remained unknown and the proof stayed evidence-unresolved. No nonzero rejection is claimed for this valid fixture. |
| H — `test_r4_keeps_competing_rest_benefit_and_new_primary_easy_uncertainty_visible` | 9 evals, 13 raw, 5 duplicates, 0 hard-ineligible; selected the two-operation calendar `cmp_679af35feb4dec5deadc6914@2026-01-05|cmp_a30bbc4ede652e0e6113fea5@2026-01-07` at every limit | Every run exhausted the same depth-two space. Its actual selected result is reported rather than forcing the single alternative or original retention. Material uncertainty remains in the corpus record. |

Machine-readable records are [D](RECOVERY_AWARE_DB_SEARCH_SCENARIO_D.json),
[E](RECOVERY_AWARE_DB_SEARCH_SCENARIO_E.json),
[G](RECOVERY_AWARE_DB_SEARCH_SCENARIO_G.json), and
[H](RECOVERY_AWARE_DB_SEARCH_SCENARIO_H.json). They retain configuration,
component mappings, counters, period/operation coverage, findings, comparison,
selection, proof, concise authority evidence, conservation, R5/R6 isolation, and
ordinary/instrumented size measurements. All 16 runs reached
`search_space_exhausted`; none reached a configured computational cap. Thus these
four fixtures do not challenge the reduced 13-evaluation configuration.

The 37-limit D repeat was deterministic for the required semantic evidence after
excluding elapsed time and its derived serialized-byte measure. Ordinary output
still omitted benchmark-only measurement data. Preliminary elapsed ranges were:
D 3.053–3.726 ms, E 2.499–2.552 ms, G 6.448–6.597 ms, and H 4.281–9.846 ms;
the one H cold-run observation is not a performance conclusion.

## D.B.5.2c.2 F duplicate-heavy and B meaningful depth-two scenarios

Counter correction: the prior D record had seven retained evaluations but only six
raw attempts because its explicit benchmark path was retained before the automatic
loop, yet was omitted from raw/depth instrumentation. This was a measurement
defect, not an overlapping-counter rule. Explicit paths now count each production
builder invocation and the retained final path candidate in the corresponding
depth counter. Refreshed A/D/G/H artifacts above reflect that correction; production
does not supply `candidate_paths`.

Scenario F is a seven-day, one-allocation-period generated calendar with 180 rowing
minutes and two 45-minute strength exposures (five movable components). It uses
ordinary production moves, capacity checks, canonical identity, and comparator;
no concern was fabricated. Scenario B is the H natural primary-easy/rest fixture
with the existing `DailyTrainingCapacity.prohibited_categories` contract: its third
day permits rowing but prohibits strength. This prevents the H single strength-to-day-three
shortcut while leaving the two-operation strength-to-day-one / rowing-to-day-three
candidate eligible.

| Scenario | Limits 13 / 37 / 73 / 145: evaluations, raw, duplicates, hard-ineligible | Limit result |
|---|---|---|
| F | 13/18/0/6; 37/53/0/17; 73/105/0/33; 145/239/24/71 | Every configuration hit `evaluation_cap`; 13 is a genuine reduced-budget limit. Original retention is accurate: no supported comparative improvement was established. |
| B | 6/8/3/0 at every limit | Every run exhausted the same depth-two space and selected the two-operation candidate by supported dominance. |

The H artifact cannot itself satisfy B: its single strength-to-2026-01-07 candidate
already had the same supported rest advantage. In B, the first strength-to-day-one
candidate has the rest improvements but an unmatched primary-easy combination
finding; rowing alone has no supported improvement. The selected two-operation
candidate retains the two rest improvements with no unmatched material finding.
Thus no eligible first-operation candidate establishes the selected supported
advantage. The depth-two result is required by actual comparator evidence, not by
path reachability alone.

Artifacts are [Scenario F](RECOVERY_AWARE_DB_SEARCH_SCENARIO_F.json) and
[Scenario B](RECOVERY_AWARE_DB_SEARCH_SCENARIO_B.json). Both retain mappings,
paths, operation counters, comparisons, findings, conservation, no-R5/R6, and
serialized sizes. They were run with the same four harness commands, substituting
`--scenario F` or `--scenario B`.

## D.B.5.2c.3 representative-corpus closeout

The machine-readable 32-combination matrix is
[RECOVERY_AWARE_DB_SEARCH_REPRESENTATIVE_CORPUS.json](RECOVERY_AWARE_DB_SEARCH_REPRESENTATIVE_CORPUS.json).
It references the corrected A/D/G/H source artifacts, the independent A/B/D/E/F/G/H
four-configuration runs, and the accepted four-configuration I control. The
automatic-only B discovery verification is retained separately in
[RECOVERY_AWARE_DB_SEARCH_SCENARIO_B_AUTOMATIC.json](RECOVERY_AWARE_DB_SEARCH_SCENARIO_B_AUTOMATIC.json)
and is not counted as an additional four combinations.

| Scenario | 13 / 37 / 73 / 145 termination | Discovery classification | Corpus conclusion |
|---|---|---|---|
| A | exhausted / exhausted / exhausted / exhausted | explicit path plus automatic traversal | natural explosive-strength/peak-power improvement selected |
| B | exhausted / exhausted / exhausted / exhausted | automatic only; separately repeated automatic-only | meaningful supported advantage requires the two-operation arrangement; automatic traversal selected it at every limit |
| D | exhausted / exhausted / exhausted / exhausted | explicit path plus automatic traversal | supported flexible/planned-rest improvement |
| E | exhausted / exhausted / exhausted / exhausted | automatic only | candidate-independent 501/460/41 mathematical proof; hard-ineligible reasons remain separate |
| F | evaluation cap at every configuration | automatic only | legitimate branching case; 13-limit is genuinely constrained; 145 run records 24 canonical duplicates |
| G | exhausted / exhausted / exhausted / exhausted | explicit path plus automatic traversal | authority/history/unknown-duration evidence preserved |
| H | exhausted / exhausted / exhausted / exhausted | explicit path plus automatic traversal | competing single-operation evidence differs from selected arrangement |
| I | exhausted / exhausted / exhausted / exhausted | automatic-only pre-expanded control | accepted appropriate-original-retention control |

The manifest has the full per-configuration values for distinct, first- and
second-operation evaluations, raw/duplicate/hard-ineligible attempts, depth,
period coverage, selected identity, selection state, improvement IDs, uncertainty
count, timing, serialized sizes, conservation, and R5/R6 isolation. Scenario I
predates expanded depth/period instrumentation; those fields are explicitly `null`,
not inferred.

Focused explicit-path regression now proves that an explicit builder invocation
increments raw/depth accounting, its automatic repeat is a duplicate rather than a
new distinct evaluation, an explicit hard-ineligible path is recorded, the original
remains separate, and ordinary automatic traversal retains its former counts. The
path is benchmark-only; it does consume the private experimental search budget.

Necessary automatic-only checks confirmed that the selected identity for A, D, G,
and H is independently reached at each of the four corresponding limits. Scenario
B's four primary records and its retained supplementary repeat are automatic-only
and select the same depth-two candidate at every limit. Thus explicit paths are
classified as supplied evidence in the A/D/G/H primary records, not as proof of
discovery, while the observed selected outcomes are independently reachable through
ordinary traversal. E, F, and I are also automatic-only primary records.

Representative observations: all non-F fixture spaces exhaust; F reaches evaluation
caps and demonstrates actual reduced-budget sensitivity; second-operation exploration
is materially useful in B; duplicate cost is fixture/order dependent; E's rejection
cost is distinct from its mathematical shortfall proof. The largest observed ordinary
diagnostic payload is F at 2,216,613 bytes (about 2.22 MB). These are not isolated
evaluation-budget experiments or a basis for a production budget/payload change.
Multi-period depth analysis remains D.B.5.2d; repeated runtime and payload analysis
remains D.B.5.3.

Closeout verification completed with:

```
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests/test_training_days.py::test_explicit_benchmark_paths_are_counted_and_deduplicated_without_changing_automatic_semantics
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests/test_training_days.py::test_benchmark_instrumentation_counts_hard_ineligible_and_distinguishes_caps tests/test_training_days.py::test_benchmark_instrumentation_multi_period_coverage_tracks_only_moved_component_period tests/test_training_days.py::test_recovery_candidate_two_operation_paths_have_canonical_order_invariance
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests/test_training_days.py
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests/test_v3_diagnostic.py::test_recovery_placement_is_bounded_conserved_and_never_materializes_candidates tests/test_v3_diagnostic.py::test_recovery_demand_context_is_additive_and_leaves_r2_through_acceptance_deterministic
PYTHONDONTWRITEBYTECODE=1 python3 scripts/benchmark_recovery_search.py --scenario B --automatic-only --config all --output /private/tmp/db52c3-b-automatic-verify.json
git diff --check
```

They completed respectively as 1 passed, 3 passed, 47 passed, 2 passed, successful
four-configuration artifact generation, and clean diff checking. These are focused
regressions and verification only; overlapping executions are not additional corpus
measurements.

## Scope not yet measured

The current R4 diagnostic payload does not expose allocation-period generation/evaluation coverage, operation-type counters, duplicate-generation count, or serialized payload size as first-class fields. The existing fixtures verify individual natural developmental/recovery improvements, proof classifications, deduplication, authority, and original retention, but do not form the requested three/four-period benchmark corpus with measured coverage. No values for scenarios D–K, later-period breadth, independent multi-period corrections, or depth effects are claimed here. Scenario A has the limited single-period measurements above; completing the broader representative corpus remains D.B.5.2 work rather than a physiological limitation.

No production limit, coaching policy, acceptance rule, prescription, live route, persistence behavior, or R5/R6 search behavior changed.

## D.B.5.2d multi-period and operation-depth measurements

The automatic-search C/J/K corpus is indexed by
[RECOVERY_AWARE_DB_SEARCH_MULTI_PERIOD_CORPUS.json](RECOVERY_AWARE_DB_SEARCH_MULTI_PERIOD_CORPUS.json).
It contains twenty primary runs: C (4), J at 7/14/28 days (12), and K (4). Full
candidate mappings, matched findings, concern coverage, period-event counters,
conservation, and R5/R6 isolation remain in the source artifacts rather than being
duplicated here.

| Fixture | Structure | 13 | 37 | 73 | 145 |
|---|---|---:|---:|---:|---:|
| C | 9 days / 3 periods; concern in period 3 | 13 cap, resolved | 37 cap, resolved | 73 cap, resolved | 73 exhausted, resolved |
| J-7 | 7 days / 1 period | 13 cap, resolved | 37 cap, resolved | 49 exhausted, resolved | 49 exhausted, resolved |
| J-14 | 14 days / 2 periods | 13 cap, resolved | 37 cap, resolved | 73 cap, resolved | 145 cap, resolved |
| J-28 | 28 days / 4 periods | 13 cap, not reached | 37 cap, resolved | 73 cap, resolved | 145 cap, resolved |
| K | 12 days / 4 periods; four independent concerns | 13 cap, 1 selected | 37 cap, 1 selected | 73 cap, 2 selected | 129 exhausted, 2 selected |

Scenario C uses three nonempty periods and puts the natural peak-power rowing /
explicit explosive-strength same-day concern in the last period. Automatic search
attempted and retained candidates affecting all three periods at every configuration;
it evaluated and selected a later-period strength relocation resolving that exact
stable finding. The first three configurations cap before exhausting the fixture;
the 145 configuration exhausts after 73 evaluations. This is evidence against
starvation in this fixture, not a claim of fair scheduling generally.

Scenario J has actual generated rowing and strength components in every period,
not padded dates. Its final-period concern is reached at every configuration except
the 28-day 13-evaluation run. That result is a documented breadth/ordering limit,
not an unresolved physiological concern. The 28-day ordinary/instrumented payloads
range from 966,825/968,507 bytes at 13 evaluations to
10,195,286/10,197,446 bytes at 145; elapsed search ranges from 24.089 ms to
702.765 ms. Calendar length, component inventory, evidence volume, and candidate
count all vary, so these are preliminary configuration measurements, not a
single-variable horizon claim.

Scenario K contains four independent stable concerns, one per period. At 37 and
above, actual evaluated candidates individually resolve every concern. The selected
depth-two candidate resolves one concern at 13/37 and two at 73/145; the other
individually correctable concerns remain visible. This establishes an operation-depth
representation limit for a hypothetical all-four correction, not infeasibility and
not a reason to score candidates by concern count. The 145 run exhausts after 129
evaluations with 112 duplicate attempts; no hard-ineligible attempts occurred in
this fixture.

Repeated C-13 and K-37 executions were identical after excluding elapsed time and
timing-dependent serialized sizes. Ordinary diagnostic output omitted benchmark
measurement fields; every primary run conserved the prescription and made no R5/R6
call during candidate search. The configurations vary associated limits together,
so this is configuration-level sensitivity only. No production budget, depth,
ordering, eligibility, comparator, selection, or payload policy changed.

## D.B.5.2e final assessment

[Final comparative assessment](RECOVERY_AWARE_DB_SEARCH_FINAL_COMPARATIVE_ASSESSMENT.md)
consolidates exactly 52 primary configurations: the accepted 32-record
representative corpus plus the 20 C/J/K multi-period records. Its engineering
recommendation is to retain production bounds and depth through D.C and the
supervised pilot. J-28 demonstrates a reduced-configuration later-period coverage
limit; K demonstrates that the 73/145 selected two-operation candidate supportedly
dominates K's production-selected one, without establishing a need for deeper search.
No search or payload change is authorized by these measurements. D.B.5.3 owns
separate execution, serialization, response-size, and component-level diagnostics.

## D.B.5.3a repeated local performance

[Repeated performance results](RECOVERY_AWARE_DB_SEARCH_PERFORMANCE_RESULTS.md)
and its raw machine-readable artifact measure 16 automatic-only cases with one
unwarmed observation, two warm-ups, and ten measured repetitions. The results keep
search, normalization, and serialization-plus-UTF-8 timing separate. They establish
local preliminary scaling and measurement overhead only; D.B.5.3b owns payload
component attribution and complete V3 response measurement.

D.B.5.3b adds exact R4 top-level component accounting and five actual complete-V3
local response-content measurements; see
[performance results](RECOVERY_AWARE_DB_SEARCH_PERFORMANCE_RESULTS.md). No payload
contract, response shape, or production behavior changed.

## D.B.5.3c readiness disposition

The final assessment retains the production 37/24/12/240/depth-two configuration.
The 28-day public response is measured at 528,376 bytes before the response wrapper,
and a matched local `JSONResponse` construction is 527,753 uncompressed bytes; this
is below the owner-supplied 4.5 MB published function-response limit. Internal R4
diagnostic bytes are not HTTP response bytes and are not used for that comparison.
No response-size blocker is demonstrated. A 30-second `maxDuration` is committed for
the API function, but plan/Fluid Compute/effective runtime/memory are dashboard
unknowns, so duration headroom remains a hosted-verification risk rather than an
established blocker. See the performance-results document for timing boundaries,
component facts, and deferred engineering opportunities.
