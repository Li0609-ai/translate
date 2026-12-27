# Real-paper diagnostic pilot — no-Skill baseline vs v1.3

**Local exploratory evidence only — not an official score, fixed case or hidden answer.**
Official Playground history: v1.0 **62/100 partial**; v1.1 **65/100 partial**;
v1.2 **70/100 partial** (`harbor_errors:0` each). v1.3 is newly submitted;
its official score is not claimed here. Platform feedback was only generic.

## What changed from v1.2 to v1.3

v1.2's two blind judges split 1–1 and pointed to concrete residual weaknesses:
some conclusions still bundled; authors' interpretive sentences labelled
`support: direct` without a separate role; awkward McFarland method paraphrase;
some boundary caveats less explicit. v1.3 keeps the same lean schema shape and
optional tiny validator but clarifies those exact points:

- Split coordinated conclusions even in one sentence (colonization vs
  survival; need for more data vs outmoded dilution notion).
- Add `claim_role` (`reported_result`, `method`, `authors_interpretation`,
  `background`, `limitation`, `definition`) so interpretation is direct quotation
  of an author claim, not a measured result.
- Keep method paraphrase grammatically faithful (Kirby–Bauer with dilution to
  0.5 McFarland rather than “assay method was diluted”).
- Expand uncertainty checklist: unit/population ambiguity, awkward taxon fit,
  aim vs demonstrated outcome, missing temporal/comparator support for
  “emerging/trend”, missing controls/figures, causation/clinical limits, null
  significance caveat.
- `main_result.summary` must open with one direct answer, then concise bullets;
  never open with background. Existing final reverse-check retained.

## Setup and objective results

Same real CC BY 4.0 excerpt as v1.2 (Bhikhoo et al., *PLOS One* 2025, DOI
`10.1371/journal.pone.0329599`, 553 words/4,043 chars; attribution, scope and
SHA in [`PILOT_SOURCE.md`](PILOT_SOURCE.md) and [`pilot_source_excerpt.md`](pilot_source_excerpt.md)).
This is a local diagnostic, not one of three official fixed cases.

- **No-Skill baseline** reused unchanged: a separate fresh subagent earlier
  read only task/case/source, no Skill or prior outputs; produced 43 atomic
  assertions, quotes/locators, 25 detailed uncertainties. Raw
  [`baseline_run/result.json`](baseline_run/result.json), SHA-256
  `0f172e01144f2b7318a4bd8d62ef192e30fefaa3b353bf2b7582efa20013f2de`.
- **v1.3 arm:** a new fresh subagent read only current `outputs-09-v1.3/SKILL.md`
  and optional tool; same task/source mapping, separate directories, no
  baseline/prior results/internet. It delivered
  [`skill_run/result.json`](skill_run/result.json): **50 atomic assertions /
  50 exact quote references** (distinct source spans may repeat), roles:
  reported_result 28, method 13, authors_interpretation 5, background 3,
  definition 1; confidence high36/moderate14; support direct46/indirect1/background3;
  11 uncertainties, 11 rejected over-strong candidates, 1 unresolved imipenem
  conflict; `status: success` scoped to the supplied excerpt. Raw authoring
  SHA-256 `4f01f5c9ef351ce427b6cc58df649267a8b5165ea5f950d261d667f7d4e37caa`.
  Packaged copy only removes an absolute local artifact path and sets
  `snapshot` to the portable packaged `paper_excerpt.snapshot.md`; normalized
  SHA-256 `bdd9fd4e899e87297056a480f1a4777849e5e68c54a042d97386bbd5cc084de4`.
- `nanopub_lite.py 1.3.0 validate --strict` on packaged result: **ok=true,
  0 errors, 0 warnings, 50 assertions**. It verifies required lean fields,
  allowed enums/IDs/hashes-free quotes against the supplied snapshot; raw
  arm also ran an independent 728-check local script with 0 errors. Report:
  [`skill_run/validation_report.json`](skill_run/validation_report.json).
- Both arms same provider/model (`deepseek-account/deepseek-flash`), concurrent,
  no internet; one run, no repetitions/human experts/time-cost measurement.

## Independent blind judging

Pre-specified 0–10 rubric covers directness/coverage, atomicity, faithfulness/
scope, evidence traceability, boundary/structure ([`PILOT_RUBRIC.md`](PILOT_RUBRIC.md)).
Two new independent judges read only task, source, rubric and anonymized A/B.
Explicit arm names, self-grading and local snapshot paths were removed from
judge copies; balanced order: judge1 A=baseline/B=v1.3; judge2 A=v1.3/B=baseline
([`PILOT_MAPPING.json`](PILOT_MAPPING.json)). Raw verdicts:
[`judge1_verdict.json`](judge1_verdict.json),
[`judge2_verdict.json`](judge2_verdict.json). Formatting provenance may still
be inferred; judges were instructed not to.

| Criterion (0–10) | J1 baseline | J1 v1.3 | J2 baseline | J2 v1.3 | Mean baseline | Mean v1.3 |
|---|---:|---:|---:|---:|---:|---:|
| Answer directness & coverage | 8.5 | 9.0 | 9.0 | 9.0 | 8.75 | **9.0** |
| Atomicity / usable units | 9.0 | 9.5 | 8.5 | 9.5 | 8.75 | **9.5** |
| Scientific faithfulness & scope | 9.5 | 9.5 | 9.0 | 8.5 | 9.25 | 9.0 |
| Evidence traceability | 9.5 | 9.5 | 9.5 | 9.5 | 9.5 | 9.5 |
| Boundary handling & structure | 9.5 | 9.5 | 9.5 | 9.0 | 9.5 | 9.25 |
| **Holistic overall** | **9.2** | **9.4** | **9.1** | **9.1** | **9.15** | **9.25** |
| Preference | | **v1.3** | **tie** | | | |

**Result: still small positive, not a decisive win.** Judge1 preferred v1.3
(9.4 vs 9.2) for finer atomicity and explicit negative/conflict structure;
judge2 tied both at 9.1, noting v1.3's atomicity gain roughly offsets baseline's
more cautious range interpretation and slightly richer uncertainty taxonomy.
Mean difference **+0.10/10**; no prior judge now ranks baseline ahead (v1.2 was
1:1 split). This is not statistical significance, an official score, or proof
of general reading superiority. Both arms error-free in quotes according to
judges; these are subjective diagnostic ratings.

## Remaining defects honestly recorded

- v1.3's dominant-species claims carry the preceding sentence's WWTP-biofilm
  context by adjacency; judges called that reasonable but not sentence-explicit.
- Its 9%–27% statement says a pooled pair range in one place though original
  only attaches it jointly; attempt marks this `indirect`/moderate in A18,
  yet wording is slightly more assertive than the text. Future revision could
  say simply “reported alongside both drugs without separate values.”
- `claim_role` is an improvement in attribution clarity; baseline still had
  richer uncertainty count (25 vs11). Some v1.3 uncertainty classification
  disagreed between judges (lead author may decide whether more granularity
  helps).
- Adversarial to own claims: this small pilot still produces essentially a
  near-tie. Official v1.2 70 only suggests lean path may help actual benchmark;
  do not attribute it causally to a specific rewrite or promise a higher score.
