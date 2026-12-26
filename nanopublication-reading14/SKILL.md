---
name: evidence-anchored-nanopublication
description: >-
  Build an evidence-anchored nanopublication ledger from actual scientific
  papers or reading-case inputs. Use for atomic claim decomposition, verbatim
  evidence binding, page/section/table/figure locators, source metadata,
  hedging and uncertainty, conflict handling, and machine-readable JSON export.
  Triggers include nanopublication, 微型出版物, 科研阅读, 断言拆解, 证据绑定,
  原文定位, 可核验引用, claim verification, and evidence-grounded extraction.
---

# Evidence-Anchored Nanopublication

**Skill v1.1.0 · result schema `nanopub-evidence-ledger/1.0` (stable)**

**Default goal: deliver a usable, faithful answer within the runtime budget.**
The ledger serves the reading task; do not let schema perfection, exhaustive
extraction, or optional tooling delay the answer. Read the actual task first,
save a useful `/app/output/result.json` early, then improve it incrementally.

## 1. Read the real contract first

Read `/input/task.md`, `/input/case.json`, and the actual material files.

- Copy the real `case_id`, requested answer, `output_contract`, required file names, evidence scope, language and budgets. Never reuse an example ID or answer.
- **Original fields come first.** Every field required by the original contract must appear at the root of `/app/output/result.json` with its original name. Add the ledger fields below without renaming or dropping them.
- If the task asks for prose/table/translation/specific answer values, answer those first in `main_result` and the original fields. The assertion ledger is supporting evidence, not a substitute for the requested deliverable.
- Also write any additional files the task requires under `/app/output` with the exact requested names. Never modify `/input`.
- If a required value is not supported by the material, keep the field with `null`/an empty value, give the reason in `status_reason`, and use `partial` or `cannot_determine`. Do not invent it.

Use this checklist: `[case_id, exact questions/output fields, required files, material files, language, evidence scope, budget, forbidden fabrications]`.

## 2. Prepare material in proportion to the task

Run `inventory` once when practical (set `SKILL_DIR` to this file's directory):

```bash
python3 "$SKILL_DIR/scripts/nanopub.py" inventory --input-dir /input --out /app/work/inventory.json
```

Read the actual files with the runtime's tools. File names or labels are not evidence. For each relied-on source, create a canonical UTF-8 text snapshot (BOM removed, CRLF→LF, every other character unchanged):

```bash
python3 "$SKILL_DIR/scripts/nanopub.py" snapshot --input /input/PAPER.pdf --out /app/output/evidence_snapshots/SRC-001.txt
```

PDF uses `pdftotext -layout` if available. If not, use the runtime's PDF/OCR tool and pass its extracted UTF-8 text with `--text-file`. A scanned page needs OCR; without usable OCR, mark `extraction_limited`, lower confidence, and do not fabricate text or page numbers. For a text/Markdown source, `page:null` is honest.

## 3. Answer the task before expanding the ledger

Write a one-line plan and a short scope note (`scope`): the task, sources/sections you will read, and material excluded.

- Aim for the **smallest complete answer**: directly answer each requested question, then attach only the assertions needed to support it.
- Typical scale: **3–8 assertions** for a focused question; about **8–15** for a broader finding summary; more only when the task explicitly asks for exhaustive extraction or the material genuinely requires it. Never target a count like 20 at the expense of finishing the requested output. The 20-row example is a stress/interface sample, not a quota.
- Use the authors' result/conclusion only where that section states it. Abstract, main text, tables and figures are different evidence scopes. Do not use generic background to pad missing results.
- Put absent, unreported or over-strong candidates in `not_supported_claims`/`uncertainties`, not in `assertions`.
- **Checkpoint:** as soon as you have a usable answer and its main evidence, write `/app/output/result.json`. Refine that existing file rather than waiting for a perfect final write.

## 4. Atomic, faithful assertions

Each `assertions[]` item is **one truth-apt subject–predicate–object proposition** that can be checked without resolving another unrelated claim.

1. Split independent findings, populations, outcomes or comparators. “X increased and Y decreased” is two. Keep one comparison's comparator and direction together. Keep a real joint condition explicit; don't split it into overstated unconditional pieces.
2. Preserve truth-changing qualifiers: species/model and population, dose/exposure, comparator, outcome, time/stage, setting, modality, uncertainty. Put them in `qualifiers` (recommended keys: `population`, `condition_or_context`, `time_or_stage`, `modality`, `scope`, `measurement`).
3. **Never strengthen:** `might/may/can/suggests`, “is associated with”, “in this model/run”, and “does not guarantee” must survive. Never rewrite association as causation, possibility as proof, a subgroup as everyone, or “does not guarantee” as “cannot”.
4. Resolve pronouns in `text` (replace “these changes” with its referent). Keep `quote` verbatim; include adjacent context as a separate evidence unit when needed.
5. Record attribution: `current_study` (authors' own method/result), `cited_background` (authors attribute it to others), `general_background` (definition), `metadata`.
6. Normalize explicitly: `predicate.text` keeps source relation wording; `predicate.relation` is a controlled coarse label from `assets/relation_vocabulary.json` (or use `other`; never force causality). Put only source-reported entity IDs in `identifiers`; otherwise `[]`.
7. Deduplicate equivalent assertions after extraction. Near-duplicates with different scope stay separate.

`claim_type`: `observation`, `association`, `causal`, `comparative`, `quantitative`, `mechanistic`, `definition`, `methodological`, `limitation`, `negative_result`, `other`. `polarity`: `positive`, `negative`, `mixed`, `uncertain`, `not_applicable`. Prefer a narrower directly worded assertion over a broad headline claim.

## 5. Bind exact evidence and a real locator

Use the **smallest contiguous source span that, with stated context, warrants the whole assertion**. Not the whole paragraph by default; not a keyword fragment that drops comparator, negation or hedge. For tables/figures, quote actual caption/cell/row text and record the table/figure ID plus headers/row/column in `locator` and `rationale`. If headers cannot fit one contiguous quote, use multiple evidence units.

For each quote, the helper returns exact positions and hash:

```bash
python3 "$SKILL_DIR/scripts/nanopub.py" locate \
  --snapshot /app/output/evidence_snapshots/SRC-001.txt --quote-file /app/work/quote.txt
```

Record `quote`, `quote_sha256`, `locator.source_id`, `artifact`, `section`, `paragraph`/`sentence` where knowable, `page`/`page_label` when actual, `char_start`, `char_end`, `line_start`, `line_end`. Offsets are half-open Unicode code points in that snapshot; lines/pages are 1-based. If `count > 1`, add context until unique. If `found:false`, fix the transcription/extraction or do not promote the claim — never guess offsets.

- If the helper is unavailable or time is tight, **still deliver the exact human-readable locator** (artifact + section/paragraph/sentence/table/figure). Set unavailable numeric fields and `quote_sha256` to `null`; do not fabricate numbers. This unanchored mode may pass validation with warnings but is weaker.
- `evidence[].support`: `direct` = the span explicitly states the assertion after pronoun resolution; `indirect` = a stated inference step is required (write it, lower confidence); `background` = context needed to interpret a direct quote, not the empirical warrant itself.
- Each assertion needs at least one direct or explicitly reasoned indirect unit. Write `rationale` as a specific bridge from quote words to the assertion and state what is not covered. Set `minimal_sufficient:true` only after checking.
- No usable evidence → `not_supported_claims[]` with `text`, `reason`, `closest_evidence_ids`. Sources genuinely contradicting each other → separate attributed assertions plus `conflicts[]`; do not silently choose or average them.

## 6. Metadata, confidence, boundaries

For each source record `source_id`, title, authors, year, venue, version, license, retrieved_at, identifiers actually available (`doi`,`pmid`,`pmcid`,`url`), artifact path+SHA-256, and snapshot path+SHA-256 with extraction method. Missing metadata is `null`/`[]` plus `metadata_missing` uncertainty — never a guessed DOI, author or year.

`confidence` is **our extraction warrant**, not a statistical probability and not a judgment that the paper is true. `{rating: high|moderate|low, basis: "...specific reason..."}`: high = direct explicit unambiguous wording with verified locator; moderate = direct but hedged/conceptual/secondary/limited/single-run; low = indirect, ambiguous or damaged extraction (consider omitting). Keep study statistics (CI, p, n, effect) in `qualifiers.measurement` or `limitations`; do not turn them into a fake confidence score. `limitations` says what the assertion does not establish.

`uncertainties[]`: `{id,type,description,affected_ids,handling}`, with `type` from `not_reported`, `ambiguous`, `conflicting`, `insufficient_evidence`, `metadata_missing`, `scope_limit`, `extraction_limited`, `other`. Include gaps that affect the answer; `affected_ids:[]` means global.

`status`: `success` = requested deliverable complete and supported; `partial` = some useful deliverable exists but coverage/evidence/fields are incomplete; `cannot_determine` = material readable but evidence cannot decide the requested conclusion; `refused` = explicit policy/eligibility reason; `failed` = no deliverable. `status_reason` gives the concrete reason. Do not claim success for a guess.

## 7. Assemble `/app/output/result.json`

Copy `assets/result.template.json` and replace placeholders. All root keys below must exist; original contract fields also exist at root.

| root field | minimum content |
|---|---|
| `schema_version`,`case_id` | constant `nanopub-evidence-ledger/1.0`; actual case ID |
| `status`,`status_reason` | honest enum and concrete explanation |
| `main_result` | `summary` directly answers each request; `key_assertions` IDs; original requested values also root |
| `sources[]` | actual metadata + artifact/snapshot hashes; nulls when unreported |
| `assertions[]` | each atomic claim, subject/predicate/object, qualifiers, attribution, evidence, source_ids, confidence, limitations |
| `uncertainties[]`,`not_supported_claims[]`,`conflicts[]` | honest boundaries; empty array when truly none |
| `scope` | `requested_task`, `included_sources`, `included_sections`, `excluded`, `selection_rationale` |
| `quality_checks[]` | checks actually performed, `{check,method,result,notes}` |
| `change_log[]` | at least actual initial assembly/revision `{revision,change}` |

For real runs `example_only` is omitted or `false`; never include example IDs/quotes/outputs. Use `null` for not reported (not `"unknown"` strings), `[]` for truly none, UTF-8 JSON with no comments/duplicate keys. Reference details: `references/field_dictionary.md`; edge-case rules: `references/annotation_rules.md`.

## 8. Check, repair, deliver

Mechanical check (when the script runs):

```bash
python3 "$SKILL_DIR/scripts/nanopub.py" validate --result /app/output/result.json --input-dir /input \
  --json-out /app/work/validation_report.json
```

Exit 0 means structural checks and any recorded span/hash bindings passed. It checks required fields/enums, controlled relations, unique IDs, artifact/snapshot hashes, exact `snapshot[char_start:char_end] == quote`, lines/pages when recorded, and references. Missing numeric anchors/hashes are warnings, not proof of a bad claim. Fix errors when practical; never spend the whole budget polishing structure.

Then do the semantic gate yourself (required, not automated):
1. Does `main_result` + original fields answer every actual subquestion, in the requested language and files?
2. Is each assertion atomic and faithful to its exact quote (subject/direction, comparator, negation, hedge, population, time, dose)?
3. Does each assertion have a usable locator and evidence chain? Are cited claims attributed as background rather than new results?
4. Are unreported/conflicting/over-strong candidates outside factual assertions and in the right boundary list? Is `status` honest?
5. After edits, rerun check if available and make `quality_checks` state what actually happened. Do not write `pass` before running; if a tool was not run, say `not_run`/describe manual check.

If the budget is nearly exhausted, stop expanding coverage, save the best honest partial result, and report the concrete remaining gap. A partial grounded answer beats an unfinished perfect schema.

## 9. Failure handling

| situation | action |
|---|---|
| missing input / unreadable file | state actual missing path; answer from what exists or `cannot_determine`; never invent facts |
| scanned PDF/no text layer | OCR if runtime has it; record engine/pages; uncertain OCR = `extraction_limited` + lower confidence |
| quote not found/garbled | go back to actual artifact; copy from snapshot; never edit quote/offset to pass. Unsupported → boundary list |
| only indirect evidence | label `indirect`, state inferential bridge and limitation; omit from factual claims if too weak |
| missing metadata/value | null/[] + uncertainty + handling; keep `partial` when needed |
| conflicting sources | attributed assertions + `conflicts` entry; no invented consensus |
| required field can't be filled | keep original field null/empty + reason; `partial`, not fabricated |
| helper/validator unavailable | complete original task and honest human-located ledger; mark machine checks `not_run`; avoid claiming verified spans |
| unexpected failure | save partial deliverable already written; `partial` if some deliverable exists else `failed`; record actual error/location |

## Files

- `assets/result.template.json` — copyable shape (placeholders; not a result).
- `assets/relation_vocabulary.json` — 56 controlled relations + direction/hedge rules; `other` fallback.
- `references/field_dictionary.md` — full field constraints and null/[] policy.
- `references/annotation_rules.md` — atomicity, evidence sufficiency, tables/figures, attribution, conflicts.
- `examples/minimal_worked_example/` — **illustrative only**, rich 20-assertion worked example (not a formal case/quota).
- `examples/assertion_examples_20.json` — example records in a standard JSON array.
- `evaluation/` — a small real-paper baseline-vs-Skill pilot; diagnostic only, not official score or hidden answer.

Three platform fixed cases are provided only at evaluation time. Never present an example or pilot excerpt as a formal answer.
