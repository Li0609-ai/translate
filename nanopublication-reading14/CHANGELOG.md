# Changelog

## 1.1.0 — 2026-12-26

- Based on official v1.0 final feedback: attempt 183127 scored **62/100**, outcome **partial**, `harbor_errors:0`, `harbor_replay_executed:1`. The CLI/server exposed only a generic summary and no accessible itemized breakdown; no unsupported attribution of the exact lost points is made.
- Rewrote the default Agent path as lean-first: answer original contract first, save a usable result early, typical 3–8 claims for focused / ~8–15 for broader summary, incremental validation, budget fallback. The 20-claim example is explicitly a rich stress fixture, not a quota.
- Validator v1.1.0 keeps schema 1.0 stable and adds a weaker human-locator fallback: both `char_start/end` and `line_start/end` may be null together, and `quote_sha256` may be null, when helper/locating is unavailable. These are warning-visible, never silently claimed strict/verified. Validation remains snapshot-replayable when values exist.
- Added the public work subdirectory at `https://github.com/Li0609-ai/translate/tree/main/nanopublication-reading14` and root `GITHUB_URL.txt` (first line directory URL, second line `SKILL.md`). The repository's pre-existing translation work is kept untouched in its own root; this work lives in its own subdirectory.
- Added a new independent diagnostic pilot on a different CC BY 4.0 open-access excerpt (Mina et al. 2015 remains the worked example; Bhikhoo et al. 2025 is the pilot): one fresh no-Skill baseline, one fresh Skill-conditioned arm, two fresh blind judges, pre-specified rubric and full raw outputs/reports in `evaluation/`. Honest result: near parity, both judges slightly preferred the baseline overall (baseline 9.2/9.4 vs Skill 8.9/9.2 on 0–10); Skill showed machine-replayable evidence, calibrated confidence and explicit conflict detection. This is diagnostic, not an official score.
- Tried a stronger pre-release split-list/anaphora revision after round-1 feedback; it increased to 36 claims but caused two concrete top-level errors in a fresh blind retest, so it was rejected/rolled back and documented in the pilot report. Final v1.1 matches the round-1 tested Skill behavior.
- Bumped tests to 20 with the null-anchor/hash warning case. The earlier unsupported `.jsonl` resource was changed to standard JSON array in the submission-hotfix before v1.1; v1.1 package has only `.md/.json/.py/.txt`.

## 1.0.0 — 2026-12-26

Initial submission for Playground challenge `product-arena-09-0e8befd4` («阅读14｜微型出版物（Nanopublication）»).

- Added Agent workflow `SKILL.md` for evidence-anchored atomic claim extraction, verbatim evidence binding, source metadata, confidence/uncertainty and contract-first JSON export.
- Added standard-library helper `scripts/nanopub.py` with `inventory`, `snapshot`, `locate`, `validate`; validator checks result shape, enum/controlled relations, unique IDs, source and evidence links, artifact/snapshot SHA-256, exact quote slices at recorded code-point offsets, and line/form-feed page agreement.
- Added schema 1.0 template, field dictionary, annotation rules, 56-label controlled relation vocabulary with direction and calibration rules.
- Added real-open-access-paper example (Mina et al., 2015; CC BY 4.0), clearly marked `example_only`; 20 atomic assertions, 21 evidence units (20 direct, 1 background context), 4 structured uncertainties, 4 explicitly rejected overclaims, 0 actual conflicts.
- Added `assertion_examples_20.json` (a standard JSON array accepted by the platform's Skill resource precheck), 13 illustrative boundary checks, full example input/output/snapshot/validation report, and 19 regression/mutation tests.
- Hardened Windows path behavior: tests keep temporary copies inside checkout and remove them; no symlinks or runtime caches shipped.

### Known limits / maintenance notes

- Validator is not a semantic judge: it cannot prove entailment, atomicity, or truth. The Skill requires a separately recorded semantic audit; one mutation test deliberately documents that a syntactically valid but stronger claim still passes mechanical checks.
- PDF text extraction is a convenience via runtime `pdftotext`; OCR quality and scanned figures remain the runtime's responsibility, and must be recorded as limited when uncertain.
- Formal three fixed cases, baseline outputs, whiteboard and manual score were not available locally; no official performance number is claimed in this work.
- When changing `SCHEMA_VERSION`, relation vocabulary, fields, or validator rules, update `SKILL.md`, `assets/result.template.json`, `references/field_dictionary.md`, the example and all tests together; bump the Skill version in `scripts/nanopub.py` and `run.skill_version`.
