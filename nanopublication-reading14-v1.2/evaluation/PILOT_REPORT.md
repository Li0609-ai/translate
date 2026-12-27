# Real-paper diagnostic pilot — no-Skill baseline vs lean v1.2

**Local exploratory report, not an official platform score or hidden case.**
Official history: v1.0 attempt 183127 final **62/100, partial**; v1.1 attempt
183241 final **65/100, partial**; v1.2 is newly submitted and its official
score is not claimed here. Both official attempts completed with
`harbor_errors: 0`; platform feedback was only the generic “Solid — refine…”
line and no accessible item breakdown.

## Why another rewrite

v1.0/v1.1 supplied extensive schema, validators and rich examples, yet official
scores were modest and `partial`. In the earlier v1.1 pilot (same material as
below, separate authoring evidence), both blind judges narrowly preferred a
strong no-Skill baseline; its report also showed that adding more aggressive
atomicity rules caused regressions. Therefore v1.2 removes mandatory heavy
tooling/hash/schema fields and becomes one concise, direct-reading checklist
with a flat lean JSON contract and tiny optional structural validator.

## Setup (independent, same source/model/environment)

- **Baseline arm:** fresh subagent, given only `task.md`, `case.json`, full
  `paper_excerpt.md`; forbidden from reading any Skill, prior outputs or
  unrelated files; no internet. It produced its own JSON with 43 assertions,
  quotes, locators, 25 uncertainties. Raw:
  [`baseline_run/result.json`](baseline_run/result.json), SHA-256
  `0f172e01144f2b7318a4bd8d62ef192e30fefaa3b353bf2b7582efa20013f2de`.
- **v1.2 Skill arm:** another fresh subagent, read only lean
  `outputs-09-v1.2/SKILL.md` (and its optional tool), given the same task/input
  in a separate dir, forbidden baseline/prior results/internet. It produced
  48 atomic assertions, 48 verbatim evidence units (one per assertion; 25
  distinct source spans reused appropriately), 44 high + 4 moderate
  extraction-confidence ratings, 47 direct + 1 background support, 11 typed
  uncertainties, 11 rejected over-strong candidates, 1 unresolved imipenem
  conflict, `status: success`. Raw:
  [`skill_run/result.json`](skill_run/result.json). The packaged copy only
  replaces an absolute local snapshot path with the portable relative
  `paper_excerpt.snapshot.md`; raw authoring SHA-256 was
  `f2d40dc166332240f1bc1a4911595b14219389891d653d71849741fb084070cc`,
  packaged normalized SHA-256
  `138c2e99a97f337e8086dbba12e5d0cf82e6fa79bc0d00ea98a0ae374a345de8`.
- Optional `nanopub_lite.py validate --strict` on packaged result:
  **ok=true, 0 errors, 0 warnings**, 48 assertions, snapshot exists. Every
  evidence quote occurs verbatim in the excerpt snapshot; 25 distinct quote
  strings cover 48 assertions. It checks structure/verbatim, not semantics.
  Report: [`skill_run/validation_report.json`](skill_run/validation_report.json).
- Both arms used the same available provider/model
  (`deepseek-account/deepseek-flash`), concurrently, no internet. One pilot,
  no repetitions, no human experts, no measured timing/token comparison.

## Blind judging

Pre-specified 0–10 rubric: directness/coverage, atomicity, scientific
faithfulness/scope, evidence traceability, boundary handling/structure
([`PILOT_RUBRIC.md`](PILOT_RUBRIC.md)). Two new independent fresh judges read
only task, source, rubric and anonymized A/B JSON. Explicit arm names,
self-grading and local snapshot paths were removed from judge copies; order
balanced: judge 1 A=baseline/B=v1.2, judge 2 A=v1.2/B=baseline
([`PILOT_MAPPING.json`](PILOT_MAPPING.json)). Formatting still differs between
arms; judges were told to ignore apparent provenance. Raw verdicts:
[`judge1_verdict.json`](judge1_verdict.json),
[`judge2_verdict.json`](judge2_verdict.json).

| Criterion (0–10) | J1 baseline | J1 v1.2 | J2 baseline | J2 v1.2 | Mean baseline | Mean v1.2 |
|---|---:|---:|---:|---:|---:|---:|
| Answer directness & coverage | 9.0 | 9.5 | 9.0 | 8.5 | 9.0 | 9.0 |
| Atomicity / usable units | 9.0 | 9.5 | 8.5 | 9.0 | 8.75 | **9.25** |
| Scientific faithfulness & scope | 9.5 | 9.5 | 9.5 | 9.0 | 9.5 | 9.25 |
| Evidence traceability | 10.0 | 10.0 | 9.5 | 9.5 | 9.75 | 9.75 |
| Boundary handling & structure | 9.5 | 9.5 | 9.5 | 9.0 | 9.5 | 9.25 |
| **Holistic overall** | **9.0** | **9.5** | **9.25** | **9.0** | **9.125** | **9.25** |
| Preferred | | **v1.2** | **baseline** | | | |

**Result: mixed / extremely narrow.** One judge favored v1.2 by 0.5, the other
preferred baseline by 0.25; mean overall difference only **+0.125/10** in
favor of v1.2. This is not a decisive win, statistical evidence, or official
score. It does suggest the lean rewrite is at least competitive with a strong
baseline, unlike v1.1 where both prior judges preferred baseline. Do not claim
“X% accuracy improvement” or generalize from one excerpt.

### What judges actually observed

- J1 preferred v1.2 for higher atomicity, explicit conflict and
  not-supported separation; both gave traceability 10/10. J2 said v1.2
  boundary analysis was sharper/machine-readable (undefined MDR, field/clinical
  limits, Pseudomonas vs Enterobacteriaceae ambiguity, no temporal support for
  “emerging”, absent quantification) and its main answer complete including
  negative correlation findings, but still scored baseline higher overall for
  slight atomicity/breadth.
- **Remaining v1.2 defects:** some assertions still bundle close findings
  (e.g. colonization+survival in one authors' conclusion; policy need +
  dilution judgment); a few paraphrases weaken precision (the McFarland
  dilution was compressed into “assay method was diluted”); authors'
  interpretive sentences are marked `support: direct` rather than a distinct
  interpretation category; a couple of important boundary caveats are less
  explicit than baseline (Pseudomonas inclusion and tested-unit mapping).
  These are concrete targets for future work, not hidden by a “pass”.
- Baseline strengths: 43 single-checkable claims including separate
  list/method facts; 25 detailed uncertainties. Its weaknesses: all high
  confidence, occasional implicit stage attribution/background padding.

## Honest bottom line and safety

v1.2 is a smaller, more focused Skill that now matches/very slightly edges a
strong baseline by average of two subjective judges while spending far less
machinery. That is encouraging but not proof of official improvement; only the
platform's actual attempt score can indicate that. If v1.2 official remains
low/partial, the binding limit is likely task execution/content quality rather
than schema or docs, and further prompt mutations without item-level grader
feedback risk regression. No hidden case, external source fact, or official
score was fabricated in this pilot.
