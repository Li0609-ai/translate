# Real-paper diagnostic pilot — baseline vs Skill v1.1.0

**Status:** local, exploratory before v1.1 submission. This is **not** an official
platform score, hidden fixed case, whiteboard, or formal trial. The only
official history used here is the verified final v1.0 score **62/100,
outcome `partial`** on attempt 183127. No official v1.1 score is claimed in
this file.

## 1. Why this pilot exists

v1.0 supplied a 20-assertion public-paper example, 19 passing tests and strict
validation, but its official result was only partial (62). It also lacked a
real, independent before/after comparison. After adding the public repository
and a lighter first-delivery workflow, we ran one small external pilot on a
different real open-access paper to test whether the Skill actually helps a
model read and structure claims. We report the negative/mixed result, not a
victory.

The material is a 553-word (4,043-character) CC BY 4.0 excerpt from Bhikhoo et
al., *PLOS One* 2025, DOI `10.1371/journal.pone.0329599`, PMCID
`PMC12364349`. Exact attribution, scope and license are in
[`PILOT_SOURCE.md`](PILOT_SOURCE.md); raw text is
[`pilot_source_excerpt.md`](pilot_source_excerpt.md). It was selected after
v1.0 scoring and not used to design the v1.0 example. It contains no official
hidden case or answer. The task asked what the supplied excerpt reports about
microplastic-associated Enterobacteriaceae and antimicrobial resistance, with
atomic claims, exact evidence/locators, and honest boundaries.

## 2. Independent two-arm setup

- **Baseline arm:** one fresh subagent given only `task.md`, `case.json`, and
  the full source excerpt. It was explicitly forbidden to read any Skill,
  previous output, evaluation, or unrelated workspace file; it had no Skill
  instructions and no internet. It produced its own JSON structure, 43
  assertions, quotes, locators, limitations and 25 uncertainties. Its raw
  output is [`baseline_run/result.json`](baseline_run/result.json)
  (SHA-256 `0f172e01144f2b7318a4bd8d62ef192e30fefaa3b353bf2b7582efa20013f2de`).
- **Skill arm:** a different fresh subagent told to read and execute v1.1.0
  `SKILL.md` and its helper, with the same task/input and a separate output dir.
  It was forbidden to read the baseline or unrelated files and had no internet.
  It actually used `inventory`, `snapshot`, `locate` and `validate`, and
  delivered [`skill_run/result.json`](skill_run/result.json)
  (SHA-256 `c42dbb20e1bbc80c37ca475d9fc01e8ffe2e9e6fd0a3b7ad25767ecec1ad0bd5`):
  15 assertions, 16 evidence units (15 direct + 1 background), 6 structured
  uncertainties, 1 unresolved imipenem wording conflict, 6 explicit
  not-supported candidates, status `success`.
- Both arms used the same provider/model available to the harness
  (`deepseek-account/deepseek-flash`) and ran concurrently in the same
  environment. They did not see each other. No human expert, repetitions,
  significance test, or controlled time/token measurement was performed.

### Blind judging and balance

Before seeing the outputs we wrote the five-criterion 0–10 rubric in
[`PILOT_RUBRIC.md`](PILOT_RUBRIC.md) (directness/coverage, atomicity,
faithfulness/scope, traceability, boundary/structure). Two separate fresh
judges read only task, source, rubric and anonymized A/B JSON. We removed
explicit arm/provenance names and self-grading fields from judge copies and
balanced the order: judge 1 saw A=baseline/B=Skill; judge 2 saw
A=Skill/B=baseline ([`PILOT_MAPPING.json`](PILOT_MAPPING.json)). Formatting
differences may still partly reveal arm origins; judges were told to ignore
apparent provenance. Raw independent verdicts:
[`judge1_verdict.json`](judge1_verdict.json),
[`judge2_verdict.json`](judge2_verdict.json).

## 3. Actual results

Both arms are strong. The baseline is slightly preferred by both judges; the
Skill does not beat it on overall quality in this small diagnostic sample.

| Criterion (0–10) | Judge 1: baseline | Judge 1: Skill | Judge 2: baseline | Judge 2: Skill |
|---|---:|---:|---:|---:|
| Answer directness & coverage | 9.0 | 8.5 | 9.5 | 9.5 |
| Atomicity / usable claim units | 9.0 | 8.0 | 9.5 | 8.5 |
| Scientific faithfulness & scope | 9.0 | 9.5 | 9.0 | 9.0 |
| Evidence traceability | 9.5 | 9.5 | 9.5 | 9.5 |
| Boundary handling & structure | 9.5 | 9.0 | 9.5 | 9.5 |
| **Overall** | **9.2** | **8.9** | **9.4** | **9.2** |
| Preferred | **baseline** | | **baseline** | |

**Objective local checks (not judge scores):**

- Baseline 43/43 quotes were found as exact substrings of the supplied excerpt
  by an independent check; all 43 reported `excerpt_line` values matched the
  quote start. It reports 25 uncertainties; its own confidence labels are all
  high. Its compact quote/locator schema differs from the Skill's rich schema.
- Skill `nanopub.py validate` v1.1.0: **ok=true, 0 errors, 1 warning** on 15
  assertions/16 evidence units: all recorded hash, character-offset, line,
  relation-vocabulary and reference checks passed. The single warning is that
  the logical `/input/paper_excerpt.md` artifact path cannot be reopened on
  Windows outside the simulated mount; its snapshot is packaged and quote
  slices replay. Report: [`skill_run/validation_report.json`](skill_run/validation_report.json).
- Skill confidences: high 9, moderate 6 (baseline: high 43). This is
  calibration/explainability, not measured truth.

### What the judges actually liked or criticized

- **Both judges agree Skill is better or tied on faithful presentation and
  traceability:** it surfaces the Abstract's “resistant” wording for imipenem
  versus Results' “intermediate resistance” as an explicit unresolved conflict
  (not hidden in a limitation), keeps authors' conclusion-level claims
  attributed, and gives graded confidence bases. All quotes/hashes/offsets
  passed exact mechanical replay. One judge gave Skill higher scientific
  faithfulness (9.5 vs 9.0).
- **Both prefer baseline overall because of atomicity/breadth:** the baseline
  splits six dominant taxa and six “50% and more” antibiotics into separate
  claims, separates the 48 tested count, Kirby–Bauer method and 16-antibiotic
  panel, separates observation from interpretation, and gives a more granular
  25-item uncertainty register. Skill's 15 assertions included multi-item
  packages (e.g. six drugs or species in one claim, a method bundle, a result
  fused with authors' interpretation), so they are less piecewise-checkable.
  One judge also noted a conservative pronoun broadening (“some of these
  isolates” → “some of the tested isolates”) and three multi-sentence quotes
  naming only the last sentence; exact offsets kept traceability intact.
- The baseline itself had flaws the judges recorded (broad stage attribution in
  its main answer, less calibrated all-high confidence, peripheral background
  padding). Neither arm was error-free, and judges' scores are subjective
  diagnostic ratings, not ground truth.

## 4. Iteration actually attempted and rejected

Round-1 feedback prompted an exploratory stronger splitting register (separate
each list item/method fact/observation/interpretation; more explicit anaphora
and uncertainty handling). A fresh Skill arm then produced 36 highly atomic
assertions but **introduced concrete regressions**: it called the supplied
complete abstract truncated and, in `main_result.requested_fields`, reversed
“most susceptible to gentamycin/ciprofloxacin” to “low relative
susceptibility”. Two fresh blind judges again preferred baseline (overall
Skill 8.0 and 8.5 vs baseline 9.0 and 9.3). We **did not ship that revision or
hide the failed result**; the aggressive changes were rolled back before the
v1.1 release. Raw round-two artifacts remain in authoring `work/` and are not
part of this package. This is a real failure mode of prompt-only rules adding
more structure: more granularity did not improve reliability here.

## 5. Honest conclusion

This single small excerpt does **not** demonstrate that v1.1 improves overall
reading quality over a strong no-Skill baseline: both independent judges placed
it narrowly behind. It supports a narrower claim: the Skill produced
machine-replayable evidence, calibrated extraction confidence, surfaced a
material wording conflict, and explicitly rejected causal/clinical overreach.
It also reveals where it needs improvement: atomic enumeration/method splitting
and faithful paraphrase in the top-level summary. Official three-case results,
if any, come from the platform, not from this report. We make no claim of
statistical significance, generalizability, or measured speed/token savings.
