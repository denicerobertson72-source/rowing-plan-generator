# D.B.5.3a repeated local search and serialization measurements

Raw observations and summaries are in
`RECOVERY_AWARE_DB_SEARCH_PERFORMANCE.json`. This document reports local process
measurements, not hosted API latency.

## Method

Every one of the 16 automatic-only cases had one unwarmed observation, two
unmeasured warm-ups, and ten measured repetitions. Fixture construction was outside
the search timing boundary and each invocation rebuilt its fixture. Search time is
`perf_counter_ns` immediately around `_apply_recovery_aware_placement`. Normalization
times `fastapi.encoders.jsonable_encoder` on the returned `recovery_placement`;
serialization times sorted compact `json.dumps` plus UTF-8 encoding. Filesystem
writing was outside all timed scopes.

Environment: local macOS 15.7.3 arm64; Python 3.9.6; FastAPI 0.128.8. No memory
measurement was selected because no existing low-perturbation facility was available.

## Measured medians

Times are milliseconds, from ten local observations. `O/I` is ordinary/instrumented
search; `Norm` and `JSON` are ordinary normalization and serialization-plus-UTF-8.

| Case | O/I search | Norm | JSON | Ordinary/instrumented bytes |
|---|---:|---:|---:|---:|
| A/37 | 6.578 / 6.599 | 4.828 | 0.587 | 127,141 / 128,593–128,595 |
| B/37 | 3.928 / 4.067 | 3.294 | 0.391 | 84,004 / 85,454–85,456 |
| F/13 | 8.031 / 8.120 | 8.063 | 0.893 | 206,237 / 207,697–207,699 |
| F/37 | 32.073 / 32.524 | 21.834 | 2.370 | 566,761 / 568,235 |
| F/73 | 95.575 / 95.426 | 42.335 | 5.074 | 1,115,550 / 1,117,026 |
| F/145 | 324.962 / 325.913 | 83.389 | 10.134 | 2,216,613 / 2,218,101–2,218,103 |
| G/37 | 8.851 / 8.946 | 6.133 | 0.761 | 163,922 / 165,374–165,378 |
| J-7/37 | 37.213 / 37.234 | 28.404 | 3.259 | 713,296 / 714,764–714,768 |
| J-14/37 | 69.271 / 68.523 | 54.095 | 6.277 | 1,357,864 / 1,359,560–1,359,564 |
| J-28/13 | 39.365 / 39.657 | 38.170 | 4.341 | 966,825 / 968,505–968,507 |
| J-28/37 | 137.988 / 141.725 | 105.197 | 12.012 | 2,638,788 / 2,640,920–2,640,936 |
| J-28/73 | 334.926 / 336.725 | 206.982 | 23.936 | 5,141,934 / 5,144,088–5,144,090 |
| J-28/145 | 909.266 / 931.946 | 413.736 | 44.948 | 10,195,286 / 10,197,444–10,197,446 |
| K/37 | 88.641 / 96.614 | 65.308 | 7.876 | 1,754,146 / 1,756,288–1,756,292 |
| K/73 | 235.701 / 238.004 | 124.847 | 15.759 | 3,445,399 / 3,447,553–3,447,555 |
| K/145 | 657.739 / 668.661 | 228.912 | 27.558 | 6,073,157 / 6,075,323–6,075,325 |

The raw artifact supplies minima, means, maxima, sample standard deviations, and
nearest-rank empirical p95 values for every timed measure. Ten samples are
preliminary local variability evidence, not a production tail-latency distribution.

## Observations

* Instrumentation added roughly 1.4–2.2 KB per record and usually small local
  search-time overhead; isolated measurement variability is visible, so small timing
  deltas are not interpreted directionally.
* At configuration 37, J median ordinary search rises from 37.213 ms (7 days) to
  69.271 ms (14) and 137.988 ms (28); ordinary bytes rise from 713,296 to
  1,357,864 and 2,638,788. Calendar size, candidate evidence, and comparisons all
  vary, so no single-cause attribution is made.
* Expanded F, J-28, and K configurations increase search, normalization,
  serialization, and bytes alongside candidate work and termination behavior.
* All repetitions preserved selected identity/mapping, findings/selection semantics,
  counters, termination, conservation, affected-period evidence, and no-R5/R6
  isolation. Ordinary output never contained the benchmark measurement field.

D.B.5.3b should perform component-level payload attribution and complete V3 response
measurement before any payload or search-policy proposal. No optimization is implied
by these measurements.

## D.B.5.3c deployment-readiness assessment

This closeout consolidates the accepted 52 primary search-sensitivity combinations,
16 repeated search-performance combinations (160 measured repetitions), ten R4
component analyses, and five complete-V3 fixtures (25 measured repetitions). The
primary corpus, warm-ups, one unwarmed observation per repeated case, correctness
reruns, and supplementary measurements remain distinct in their source artifacts;
none is recounted as new corpus evidence here.

### Matched-fixture phase observation

The existing `diagnostic_timing_ms` contract was observed once on each actual local
7/14/28-day complete-V3 fixture. This is a narrow phase attribution observation, not
a latency distribution and not a sum of independent timers. The total wall times were
3,535.508 / 7,085.207 / 14,138.547 ms; the corresponding R4 timings were
2,803.698 / 5,596.924 / 11,184.774 ms. R3 allocation was 690.263 / 1,406.149 /
2,791.486 ms and R5 selected-calendar materialization was 30.424 / 60.932 / 122.464
ms. The other separately timed values were: R2 2.283/6.967/13.319 ms; input/history
normalization 1.307/2.258/4.117 ms; R6 quality 3.895/7.061/14.857 ms; baseline and
tolerance 0.164/0.219/0.172 ms; primitive conversion 2.023/2.710/4.613 ms; and
human-readable rendering 0.033/0.042/0.088 ms.

`r4_training_days` therefore is the principal *measured* contributor in the matched
28-day observation (about 11.18 s of 14.14 s), with R3 allocation the next observed
contributor. The accepted 28-day median complete-construction time is 14.489 s, but
it is from a different repeated sample and must not be divided by a J-28 search time
or treated as an exact phase percentage. Exposure-ledger/recovery-intent/demand/
protection work is included in the broad `current_training_history_normalization`
timing; downstream workout feasibility, structural validation, post-materialization
characterization, reconciliation, prescription acceptance, and public-payload
construction do not have independent timers. `jsonable_encoder` and compact UTF-8
serialization were separately measured in the complete fixture at 17.488 and 2.713
ms median for 28 days. Timers overlap in their enclosing report-generation scope;
they are evidence of relative local work, not additive accounting.

### Response and representation evidence

The J-28/37 internal R4 object is 2,638,788 bytes: contextual findings 1,155,356,
daily placement context 730,206, complete-rest accounting 485,788, and capacity
proof 142,740 bytes. The expanded J-28/145 maximum is about 10.20 MB. The examined
contextual-finding and daily-context candidate records had no exact whole-record
duplicates. This does not establish that every nested fact is unique or that any
evidence may safely be removed or deduplicated.

In contrast, the accepted 28-day complete public diagnostic is 528,376 bytes before
the actual response wrapper. A local construction of the endpoint's
`JSONResponse(jsonable_encoder(public_v3_diagnostic_payload(report)))` produced a
527,753-byte uncompressed body, `application/json`, `Content-Length: 527753`, and
`Cache-Control: private, no-store`; it contained neither `recovery_placement` nor
benchmark measurement fields. The small difference is fixture/serialization-instance
specific. This is response construction only: it excludes network, hosted runtime,
database snapshot loading, and transport compression.

### Recommendation and limits

Retain 37 evaluations, 240 raw attempts, 24/12 operation alternatives, and depth two
for D.C and the supervised pilot. Defer conflict-directed prioritization, iterative
global refinement, internal diagnostic restructuring, and public-payload changes.
R4/R3 are the first evidence-supported targets if later hosted measurement demonstrates
a practical duration problem; there is no demonstrated response-size blocker and no
memory measurement. The repository fixes API `maxDuration` at 30 seconds, but does
not establish the Vercel plan, Fluid Compute state, effective duration, memory, or
hosted end-to-end latency. Owner verification of those dashboard settings is required
before a production acceptance claim. The local 14.489-second 28-day median is
compatible with the configured 30-second ceiling only as a local, synthetic,
read-only indication; it does not establish hosted duration headroom.

## D.B.5.3b component attribution and complete V3 scope

`RECOVERY_AWARE_DB_SEARCH_COMPONENT_AND_V3_PERFORMANCE.json` contains ten ordinary
R4 component decompositions and five complete-V3 cases. Exact top-level accounting
reconciles value bytes plus JSON key/container syntax to each complete R4 object.
The largest measured R4 contributors are candidate-local contextual findings, daily
placement contexts, complete-rest accounting, and complete-rest capacity proofs.
For example, J-28/145 is 10,195,286 bytes: contextual findings 4,553,015, daily
contexts 2,865,714, rest accounting 1,900,736, and capacity proof 571,680 bytes.
Those are measured top-level contributions, not permission to remove or deduplicate
the evidence.

Complete V3 uses actual `generate_v3_diagnostic_report` followed by the existing
`public_v3_diagnostic_payload` response content and compact UTF-8 serialization.
Five local measured repetitions follow two warm-ups for each synthetic 3/7/14/28-day
and mixed-authority/history fixture. Median complete-construction times were
1,674.98 / 3,563.90 / 7,133.80 / 14,488.94 / 3,148.68 ms; public response sizes
were 166,484 / 219,786 / 322,860 / 528,376 / 231,609 bytes. These are direct local
construction measurements, not endpoint/network latency. The public payload does
not expose the internal recovery-placement object verbatim, so its internal size is
reported separately rather than incorrectly counted as a public response component.
