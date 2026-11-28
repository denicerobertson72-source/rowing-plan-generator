# Training policy v3

`rowing_plan.training_policy.DEFAULT_TRAINING_POLICY` is the auditable policy
vocabulary for the replacement planner.  It is descriptive only: no live V2
route, placement rule, session generator, or persistence path consumes it in
this milestone.

Its architectural interpretation is development-first: goals, competition context, assessments, training evidence, technical development, and response determine the appropriate stimulus; sustainable workload, recovery, and feasibility constrain and qualify it. Capacity is a ceiling rather than a target. R2/R3 conservation describes the current approved candidate dose, while future controlled integration must conserve the final accepted prescription and preserve any justified revision's provenance rather than refilling removed minutes.

Every rule has a version, class, rationale, overrideability, and source IDs.
The source IDs below are resolved against `sources/source_register.csv`; an
`scheduler_v2:*` label is an internal implementation provenance label, not a
research citation.

| Rule | Class | Value / range | Source(s) | Rationale | Overrideable? | Used by future layer |
| --- | --- | --- | --- | --- | --- | --- |
| generic bands are not measured thresholds | research constrained | configuration is not an athlete test | S020 | avoids treating generic bands as measured thresholds | coach | phase/dose interpretation |
| completed work drives history | research constrained | only completed work becomes completed load | S018 | separates prescription from actual physiological credit | no | state reduction |
| low intensity remains predominant | evidence-informed heuristic | no universal intensity ratio | S010, S011 | distribution varies by athlete and context | coach | multi-week dose validation |
| ordinary need horizon | evidence-informed heuristic | 14 continuous days | existing app policy | horizon is not a display-week duty | coach | undated need windows |
| load target range | evidence-informed heuristic | 80% minimum / 110% maximum of individualized target | S010 | range avoids a brittle universal minute prescription | coach | continuous 7/14-day load targets |
| low-intensity minimum | evidence-informed heuristic | 70% of target as an app starting range | S010, S011 | protects predominant low intensity without claiming a universal 80/20 rule | coach | residual aerobic generation |
| progression guard | evidence-informed heuristic | 15% increase; 65% baseline floor | S010 | recent load tempers abrupt change while one low week does not erase baseline | coach | target derivation |
| residual aerobic split | software implementation choice | 30-minute minimum / 60-minute preferred exposure | internal implementation | converts a meaningful continuous residual into placeable work without a weekly count | coach | residual aerobic generation |
| baseline fallback | evidence-informed heuristic | experience-specific app defaults only if profile has no baseline | existing app policy | fallback is explicitly not a research-derived universal volume | coach | target derivation |
| continuous distribution target | software implementation choice | dose-derived exposure/gap preference | internal implementation | distinguishes avoidable clustering from justified recovery without a weekly stencil | coach | continuous placement |
| taper frequency retention | research constrained | reduce volume while retaining useful frequency where recovery permits | S009 | a taper is not automatically a cessation of movement | coach | V3 taper sequence interpretation |
| second unexplained taper OFF day | evidence-informed heuristic | strong soft penalty outside final 48h | internal implementation | favors low-cost continuity only when recovery, authority, availability, and dose allow it | coach | V3 continuous placement |
| taper physical-exposure planning | evidence-informed heuristic | represent approved generic low-intensity residual credit with catalog-feasible physical exposures | S009 | preserves movement frequency without increasing approved dose or weakening purpose-specific UT2 credit | coach | V3 exposure planning |
| partition search and tie-break | software implementation choice | catalog minima, bounded deterministic search, credit-conservation validation | internal implementation | execution mechanics only; not a physiological prescription | no | V3 taper redistribution |
| dedicated UT2 / long aerobic starting credit | evidence-informed heuristic | 90 / 75 minutes | existing app policy | athlete capacity may reduce either starting magnitude | coach | aerobic need generation |
| AT/TR/AN/PP are categories, not protocols | evidence-informed heuristic | bounded categories | S014–S016, S020 | avoids copied universal exposure protocols | coach | quality-need generation |
| quality starting credit | evidence-informed heuristic | 35 minutes | existing app policy | phase and athlete response may reduce or defer it | coach | quality-need generation |
| concurrent work is individualized | research constrained | account for recovery/interference | S017 | strength/endurance interaction is contextual | coach | strength need generation |
| rolling 14-day strength target | evidence-informed heuristic | target 4, minimum 3 | S017; existing app policy | explicit app default, not a biological law | coach | strength dose validation |
| taper strength continuity | evidence-informed heuristic | target 1, minimum 0 | S017 | taper may retain reduced strength exposure; exact count is not universal | coach | strength need generation |
| race excludes new hard work | evidence-informed heuristic | quality/strength protected after a race | S009, S019 | recovery protects against automatic hard additions | coach | recovery constraints |
| race-priority recovery span | evidence-informed heuristic | A/B/C spans are configurable | existing app policy | numerical spans are not universal prescriptions | coach | recovery constraints |
| soft race-recovery transition | evidence-informed heuristic | A/B/C configurable spans; 0.5 reduced-credit suggestion | existing app policy | lower-load transition remains distinct from hard exclusion | coach | sequence constraints |
| multiple-race additional recovery | evidence-informed heuristic | one additional day | existing app policy | repeated race load can extend the recovery consequence | coach | sequence constraints |
| reduce volume; retain useful intensity/frequency | research constrained | taper principle | S009 | taper does not mean stopping training | coach | taper need generation |
| exact taper windows | evidence-informed heuristic | A/B/C configurable windows | existing app policy | exact timing remains context-specific | coach | taper configuration |
| taper volume multiplier | evidence-informed heuristic | 0.6 starting multiplier | existing app policy | no universal percentage is claimed | coach | undated taper needs |
| race stress is counted once | software implementation choice | normalized one-record stress | internal `scheduler_v2:*` | protects de-duplication, not physiology | no | history normalization |
| no-next-day quality/strength | software implementation choice | continuous implementation guard | `scheduler_v2:*` | current guard is not a physiological duration claim | coach | candidate validation |
| 2K is an integrated anchor | research constrained | actual 2K remains primary | S012, S013, S026, S029 | integrated rowing-performance signal | athlete test update | progression inputs |
| short power is supplemental | research constrained | does not replace 2K | S021–S023, S026–S028 | refines within-athlete profile | athlete test update | progression inputs |
| athlete-relative development focus | evidence-informed heuristic | valid 2K, 30R20, 60-second and 7-stroke relationships only | S030, S021–S023, S026–S028 | ranks compatible workout form using the athlete's own tests; it is not a universal weakness classifier | coach | V3 selector only |
| individualized coaching emphasis | coach or athlete preference | explicit focus may override heuristic focus | S030 | documented coaching principle supports individualized emphasis, not proprietary algorithms | coach or athlete | V3 selector only |
| individual needs, sport demands, tolerance and monitoring | research constrained | primary programming inputs | S032 | NSCA position statement supports individualized needs analysis and monitoring rather than categorical programming | coach | policy interpretation / future readiness layer |
| no categorical female load reduction | research constrained | no sex, menstrual-cycle, contraception, menopause or age multiplier | S026, S031, S032 | sex-specific context may matter, but categorical assumptions are not an individual prescription | not applicable | policy boundary |
| optional reported symptom/readiness context | coach or athlete preference | optional and separately reported | S031, S032 | symptoms, sleep, recovery and health context may warrant individualized review | athlete or coach | future readiness layer |
| strength continuity is individualized and rolling | evidence-informed heuristic | preserve meaningful strength dimension when endurance rises, subject to recovery and authority | S017, S031, S032 | supports continuity without turning evidence into a fixed frequency | coach | strength need interpretation |
| availability, commitments, bands, and user fixes | coach or athlete preference | athlete-specific | athlete or coach input | authority/preferences are outside physiology | athlete or coach | constraint interpretation |
| tie breaking, search width, serialization | software implementation choice | deterministic execution | internal implementation | execution property only | no | solver/audit infrastructure |
| cross-training capability capture | coach or athlete preference | optional modality, familiarity, and preference | S033–S035 | captures available activities without treating them as a prescription | athlete or coach | M1 profile/history only |
| cross-training is general, not rowing-specific exposure | research constrained | no rowing-dose equivalence or rowing-zone conversion | S034, S036 | modality specificity is retained; non-rowing history is descriptive only | no | M1 history accounting |
| conservative unfamiliar-modality handling | evidence-informed heuristic | retain unfamiliarity; do not assume regular tolerance | S033, S035 | new activities need gradual context-aware introduction | coach | future capability review only |
| total endurance is one physical budget | software implementation choice | use the approved rowing-load envelope as the initial total-endurance envelope | existing V3 load target; S033-S036 | this is a reconciliation boundary, not an added prescription | no | M2 endurance-demand diagnostics |
| recommended future physical dose | software implementation choice | one non-overlapping segment sequence; block totals are derived sums | R2A policy decision | one future physical-minute authority replaces parallel prescription ledgers in the reset path | coach | R2/R3 handoff |
| current training is evidence, not prescription | research constrained | sufficient completed history outranks estimates; incomplete history is mixed | S018, S032 | completed work informs the next recommendation without satisfying future prescribed minutes | no | R2 dose derivation |
| fixed dose override feasibility | coach or athlete preference | reject fixed requests above usable capacity or hard restrictions | athlete or coach input | a fixed request is never silently capped and represented as honoured | athlete or coach | R2 dose derivation |
| rowing-specific work is protected before substitution | research constrained | no universal rowing/cross-training percentage | S033-S036 | sport specificity, technique, racing, and categorical work remain distinct from general aerobic support | coach | future cross-training substitution policy |
| athlete-relative composition emphasis | evidence-informed heuristic | one phase-compatible development role within existing load ceilings | S030, S032 | valid 2K/30R20/60-second/7-stroke relationships may alter compatible role emphasis; no published dose formula is claimed | coach | M2.8 TrainingNeeds |
| allocation conserves R2 physical dose | software implementation choice | rowing-specific + strength + general aerobic + explicit other equals each R2 segment | R2/R3 contract | categories partition one approved physical dose; no category creates a second budget | no | R3 allocation |
| strength allocation is individualized | research constrained | demonstrated tolerance, goals, restrictions, and season context inform strength allocation | S017, S031, S032 | concurrent strength/endurance prescription is individualized rather than a universal count | coach | R3 allocation |
| rowing-specific protection before substitution | research constrained | retain sport-specific work before discretionary cross-training | S033-S036 | cross-training is not rowing-equivalent | coach | R3 allocation |
| allocation exposure/floor/transition defaults | evidence-informed heuristic | discrete strength exposure, rowing floor, general-aerobic latitude, and transition rationale are versioned app rules | S009, S010, S017, S032-S036 | no source establishes universal category ratios or change limits | coach | R3 allocation |
| fixed/minimum strength conflict is explicit | software implementation choice | fixed/minimum exposure × duration cannot silently exceed R2 or protected rowing floor | athlete or coach input | impossible allocation is returned before placement | no | R3 allocation |

## Deliberate boundaries

- There is no default Monday–Sunday physiology, required weekly OFF day, or
  athlete-specific calendar embedded in policy.
- Exact dose counts, exposure counts, recovery spans, and taper lengths that
  are not directly established by a registered source remain heuristics or
  preferences.
- Sex-specific physiology may affect context and individual response, but no
  sex, menstrual-cycle, contraception, menopause, or age multiplier is
  automatically applied. S031/S032 support individual needs analysis,
  sport demands, dosing tolerance and monitoring—not categorical prescription.
- Menstrual tracking and sensitive health context are optional. Phase-based
  resistance prescription, contraception rules, menopause penalties, RED-S
  diagnosis, and inferred bone-risk/medical restrictions are outside scope.
- Load targets are continuous decision budgets: each combines a trailing
  completed window with the following same-length prospective interval. They
  are not a pure future-only quota and never infer Monday–Sunday identity.
- Known coaching commitments may count toward total rowing envelope when their
  duration is known, but do not receive dedicated-UT2 or quality credit unless
  their actual content supports it.
- When taper and an active recovery constraint overlap, they modify the same
  volume budget non-compoundingly: the stronger applicable reduction wins.
- Distribution targets are soft chronological preferences derived from dose and
  practical session capacity. They do not prescribe named weekdays or a fixed
  sessions-per-week template.
- Taper frequency retention is decided before placement by physical-exposure
  planning. Only generic low-intensity residual credit may be represented as
  multiple catalog-feasible easy exposures; categorical dedicated-UT2 credit
  is not silently converted to UT3. Exposure children conserve parent credit
  and must be feasible inside every applicable rolling-load maximum.
- A second consecutive empty available taper date is a soft sequence signal,
  not a universal rest-day prohibition. Recovery, fixed rest, authority,
  unavailability, high load, and the final 48-hour race window may all justify
  leaving it empty.
- V3's performance limiter is a versioned app heuristic based only on the
  valid within-athlete relationship actually available. A 2K alone remains an
  integrated anchor; a component test alone is conservative context; a 2K
  plus that component can inform only that component's emphasis. It does not
  predict a 2K, infer lactate threshold from 30R20, or apply
  population/age/sex labels. Missing tests never reduce the normal training
  dose or manufacture conclusions about another component.
- M1 cross-training records optional athlete capability and completed
  general-aerobic history only. It creates no TrainingNeed, load target,
  placement, materialized workout, or fixed weekday. General-aerobic and
  rowing minutes are descriptive dimensions, never additive physical duration;
  a 50-minute easy erg can appear in both dimensions while remaining 50
  minutes. Non-rowing HR/RPE is preserved but does not acquire rowing-zone
  credit.
- M2 derives one total physical endurance budget from the existing approved
  `TrainingLoadTarget`; it does not add a rowing target and a cross-training
  target together. A fact may be both rowing-specific and general aerobic but
  its physical duration is identity-reconciled once. Rowing-specific authority
  and selected categorical work are protected first; only the remaining
  low-intensity physical dose is an *eligible future substitution* diagnostic.
  This product reconciliation is a software/coach-facing heuristic, not a
  universal percentage or modality conversion claim. M2 still creates no
  cross-training need, selection, placement, materialization, or fixed day.
- Current rowing environment is an athlete-entered modality constraint, not a
  calendar-season inference: `erg` means erg-only, `on_water` means
  on-water-only, and `mixed` uses the date/weekday rowing-mode declaration.
  Erg satisfies rowing-specific physiological purposes (UT2/UT1/AT/TR/AN/PP)
  when available, but does not claim boat-skill equivalence. Course practice
  and explicitly on-water coached authority remain on-water commitments and
  are never silently converted. Date-specific availability is the existing
  extension point for future seasonal modality availability; no universal
  winter months are encoded.
- M2.8 treats every performance test as optional evidence: 2K is an integrated
  anchor, 30R20 is aerobic-strength/endurance evidence, 60-second work is
  anaerobic-lactic evidence, and 7-stroke work is peak-power evidence. A
  supported relationship may request one *phase-compatible* development role
  inside existing total-load, low-intensity, quality, recovery, and
  race/taper guards; it does not require a complete battery. This exact
  mapping is a transparent app heuristic, not a published formula or
  population classification. Race/taper/recovery override long-term focus.

## Audit contract

`validate_training_policy` rejects a research rule without a registered source,
software rules presented as research, non-preference rules that prescribe a
named weekday, numeric operational rules without a rationale/classification,
and duplicate keys in a version.  `TrainingPolicy.to_dict()` sorts rules within
each section so snapshots are deterministic regardless of construction order.
