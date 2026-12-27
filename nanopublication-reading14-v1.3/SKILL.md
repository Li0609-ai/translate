---
name: evidence-anchored-nanopublication
description: >-
  Read actual scientific material and return a lean evidence-anchored
  nanopublication ledger: direct answer, atomic claims, verbatim quotes with
  real locators, attribution, confidence, limitations and honest uncertainty.
  Use for nanopublication, 微型出版物, 科研阅读, 断言拆解, 证据绑定,
  原文定位, claim extraction or evidence-grounded structured JSON.
---

# Evidence-Anchored Nanopublication — lean v1.3.0

**Primary rule: answer the real task accurately, then make each important
finding an atomic claim tied to exact source words.** Do not spend the budget
on elaborate tooling. No helper is mandatory. The final JSON and a short
self-check are mandatory.

Schema: `nanopub-reading-lean/1.3`. UTF-8, real JSON, no comments.

## 1. Read the actual task and material

Read `/input/task.md`, `/input/case.json`, and every relevant material file
with the available file/PDF tools. Record: real `case_id`; exact questions and
`output_contract`; any required extra file names; allowed evidence scope;
language; budget. Never modify `/input`, never use an example ID/quote, never
use outside knowledge to fill gaps.

Write all final files to `/app/output`. `/app/output/result.json` must contain
the original required contract fields at its root with their original names.
If the task asks translation, calculation, a table, specific answer values or
plain prose as well as claims, deliver that requested form first. Our ledger
supports the answer; it does not replace it.

## 2. Scan for coverage before writing

Skim the whole supplied scope once. Make a quick mental list of explicit main
findings relevant to the question. Include:

- each distinct empirical result, direction, comparison, count/percentage,
  named entity, time point, outcome, and material limitation or explicit
  negative finding;
- each separately checkable list item: if six species or six drugs are named,
  each gets its own membership/resistance claim rather than one six-item blob;
- the few method facts needed to interpret the answer (tested N, assay/design,
  conditions, comparator), each as a separate claim;
- the authors' explicit conclusions/interpretations, separately attributed;
- material contradictions between Abstract/Results/text/tables.

Background/policy statements are optional and must not crowd out requested
findings. **There is no fixed claim quota:** a focused question may need 3–8
claims, but a multi-result excerpt legitimately produces 20–40 atomic entries.
Never stop at an arbitrary number while important requested findings are
uncovered; never pad with peripheral restatements. Cover all main findings and
still finish.

If the supplied material is explicitly an excerpt and the task asks what it
reports, a complete answer about that excerpt is `success`; missing full
Methods/Discussion/figures are recorded as `scope_limit` uncertainties, not an
automatic `partial`. Use `partial` only when the requested deliverable or
needed evidence is actually incomplete; `cannot_determine` when readable
material cannot decide the conclusion; `refused`/`failed` only for their
literal reasons. `status_reason` states the fact.

## 3. Write atomic, faithful claims

Each `assertions[]` entry is one independently evaluable proposition: usually
`subject --relation--> object` with qualifiers. A reader should be able to
mark this item true/false without resolving another unrelated finding.

1. **Split enumerations and bundles.** “Species were A, B, C” → separate claim
   per species. “≥50% were resistant to drugs A, B, C” → separate resistance
   claim per drug. “48 samples underwent Kirby–Bauer at 0.5 McFarland against
   16 antibiotics” → separate claims for the tested N, assay/condition, and
   panel. Split coordinated conclusions even in one sentence: “they colonize X
   **and** survive in Y” is two claims; “more data are needed **and** the old
   notion is outdated” is two. A single comparison with its
   estimate/CI/comparator stays one.
2. **Separate result from interpretation.** “Observed intermediate resistance;
   this demonstrates emerging resistance” → claim one: observed category
   (authors' reported result), claim two: authors' interpretive statement
   attributed to them. Do not fuse a measurement with an escalated conclusion.
3. **Keep every truth-changing qualifier:** population/taxon/sample, stage or
   time point, dose/condition, comparator, direction, count, denominator,
   unit, uncertainty. State them in plain text and/or a compact `qualifiers`
   object. Do not invent values when unreported.
4. **Never strengthen or reverse:** keep `may/might/can/suggest/associated/
   intermediate/only/some/up to/trend/no significant` and negation. Never make
   association causal, possibility proof, subgroup universal, “not significant”
   no effect, or “most susceptible” its opposite. If the source says
   “intermediate resistance”, do not call it “resistant” except when explicitly
   attributing the Abstract's wording as different; expose that difference.
5. **Resolve references carefully.** Replace pronouns with their real
   antecedent. Do not broaden “some of these isolates” into a different set.
   Quote the antecedent context when needed or call the referent ambiguous.
6. **Attribution** is `current_study` for the authors' own method/result,
   `cited_background` for what they attribute to others,
   `general_background` for definitions/framing, `metadata` for bibliographic
   facts. A title/aim is not evidence that the aim succeeded.
7. **Label `claim_role` too:** `reported_result`, `method`, `authors_interpretation`,
   `background`, `limitation`, `definition`. A sentence such as “findings
   highlight that X…” or “this is demonstrating emerging Y” is an
   `authors_interpretation`, not an independently measured result. Its
   `support` may be `direct` because the sentence directly states the authors'
   interpretation; `claim_role` plus attribution make clear what is warranted.
   Keep observed category and interpretation as separate assertions.
8. **Paraphrase method wording without changing its subject.** If source says
   “method diluted to the 0.5 McFarland standard”, prefer “the excerpt
   describes Kirby–Bauer disk diffusion with dilution to the 0.5 McFarland
   standard” over “the assay method was diluted” (which can imply the reagent,
   not the inoculum, was diluted). When unsure, quote the phrase or attribute
   it to the source instead of inventing a cleaner mechanism.
9. Only report source-stated stable IDs; otherwise leave identifiers empty.
   Use the source's own nouns including unavoidable spelling variants from
   OCR; do not correct a value silently.

Good: “In the authors' reported run, the query completed within 15 seconds.”
Bad: “The query generally takes 15 seconds.”  
Good: “The Abstract says isolates were resistant to imipenem.” plus a separate
“The Results describe intermediate resistance to imipenem.” plus a conflict.
Bad: “The paper proves the isolates were resistant.”

## 4. Bind exact evidence and a real locator

For every assertion put `evidence` as **one exact contiguous quote copied from
the supplied text** (not a paraphrase; no added ellipsis). It should be enough
to warrant every part of the claim; shared sentence for each item of a list is
fine. If one quote cannot cover a compound-supported statement, split the
claim or add a second evidence object. For a table/figure quote the actual
caption/cells/row as provided and name its ID; mention needed headers/row/col
in `evidence_note`. If figure data are not present, say not reported—do not
read unavailable pixels.

`locator` is an object with real values where available:
`section`, `subsection`, `paragraph`, `sentence` (integer or range string like
`"4-5"`), `page` (actual 1-based physical page or null), `table`, `figure`.
For plain text/Markdown without pages, page null. Do not fabricate positions.
Character offsets/hash are optional; only include them if actually computed.

`support` is `direct` (quote states it), `indirect` (one inference step:
explain it and lower confidence), or `background` (context only). An empirical
claim needs direct or explicit indirect support; otherwise put the candidate
in `not_supported_claims` with `text` and `reason`. Authors' interpretation
is a separate `claim_role` (not a claim that the interpretation is proven).

`confidence` is only high/moderate/low **extraction warrant**, with
`confidence_basis` specific to the claim: high for direct explicit unambiguous
wording, moderate for hedged/interpretive/secondary/ambiguous/single-run,
low for weak indirect/damaged text (or omit). It is not a statistical
probability or study-quality score; keep the paper's p-values/CIs/counts in
the claim.

## 5. Return the lean JSON

Example placeholder shape (replace every `<...>`; do not literally output
template):

```json
{
  "schema_version": "nanopub-reading-lean/1.3",
  "case_id": "<actual id>",
  "status": "success|partial|cannot_determine|refused|failed",
  "status_reason": "<concrete reason>",
  "main_result": { "summary": "<direct answer; plus original requested answer fields here or at root>" },
  "sources": [{
    "source_id": "S1", "title": "<...>", "authors": ["<...>"], "year": 2025,
    "venue": "<journal etc>", "identifiers": {"doi": "<... or null>", "pmid": "<... or null>", "url": "<... or null>"},
    "version": "<... or null>", "license": "<... or null>",
    "artifact": "<actual /input path or null>", "snapshot": "<optional actual package-relative text path or null>"
  }],
  "assertions": [{
    "id": "A01", "text": "<one atomic sentence>",
    "subject": "<entity/group>", "relation": "<controlled-style label or source relation>", "relation_text": "<source wording>", "object": "<entity/outcome/comparator>",
    "qualifiers": {"population": "<or null>", "condition": "<or null>", "time_or_stage": "<or null>", "modality": "<or null>", "scope": "<or null>", "measurement": "<or null>"},
    "attribution": "current_study|cited_background|general_background|metadata",
    "claim_role": "reported_result|method|authors_interpretation|background|limitation|definition",
    "evidence": "<exact verbatim quote>", "evidence_note": "<why this quote warrants the claim>",
    "locator": {"section": "<...>", "subsection": "<or null>", "paragraph": 1, "sentence": "1", "page": null, "table": null, "figure": null},
    "support": "direct|indirect|background", "confidence": "high|moderate|low",
    "confidence_basis": "<specific reason>", "limitations": ["<what this does not establish>"]
  }],
  "uncertainties": [{"type": "not_reported|ambiguous|conflicting|insufficient_evidence|metadata_missing|scope_limit|extraction_limited|other", "description": "<...>", "affected_ids": ["A01"], "handling": "<...>"}],
  "not_supported_claims": [{"text": "<over-strong/absent candidate>", "reason": "<...>"}],
  "conflicts": [{"assertion_ids": ["A01","A02"], "description": "<...>", "status": "unresolved|resolved_as_reported"}],
  "scope": {"included": ["<read sources/sections>"], "excluded": ["<...>"], "rationale": "<why this scope answers>"},
  "quality_checks": [{"check": "semantic_audit", "method": "<what you actually did>", "result": "pass|issues_found_fixed|not_run"}],
  "change_log": [{"revision": 1, "change": "<actual initial assembly/revision>"}]
}
```

Required root keys: `schema_version`, `case_id`, `status`, `status_reason`,
`main_result`, `sources`, `assertions`, `uncertainties`,
`not_supported_claims`, `conflicts`, `scope`, `quality_checks`, `change_log`.
Extra original fields are welcome; never omit required originals.
**`main_result.summary` starts with one direct answer sentence, not background
or a generic method recap.** Then use concise newline-separated plain-text
bullets for the few key results (both important positive and negative ones),
keeping hedges/attribution. It may also contain original requested fields.
`main_result.key_assertion_ids`, if present, lists IDs carrying the answer.
Every substantive summary statement must correspond to a supported assertion;
all fields must be true to the material; use null/[] for genuinely
not-reported/none.

`sources[]`: actual supplied title/authors/year/venue/version/license/DOI etc;
null if missing. `artifact` is actual input path. `snapshot` optional path to
text you used for quote verification. `uncertainties` should distinguish
material gaps rather than one blanket sentence. Check these categories when
relevant: undefined threshold/denominator/count; ambiguous unit/population
(e.g. “species” vs isolates vs tested samples); a named taxon/entity that does
not cleanly fit the framing population; aim/capacity vs demonstrated outcome;
lack of temporal/comparator evidence for “emerging/new/trend”; missing figure,
control or quantitative data; association not causation and absence of
field/clinical/transfer evidence; nonsignificance not proving no association.
`not_supported_claims` records over-strong causal/clinical/universal claims
you refused to promote. `conflicts` only real source disagreements; preserve
both attributed assertions. No actual uncertainty → `[]`, no padding.

## 6. High-yield final audit (do this)

1. **Top-answer reverse check.** Re-read `main_result.summary` alone against
   the actual source, word by word: its opening sentence directly answers the
   question rather than recapping background; then check
   direction/polarity/superlative/numbers,
   “most susceptible” vs opposite, resistant vs sensitive, increase/decrease,
   significant/not, yes/no. Fix any mismatch. Every substantive statement in
   the summary should correspond to a supported assertion; don't introduce
   extra claims only in the summary.
2. **Per-assertion check.** For each: is it single/truth-apt? Does exact quote
   support whole claim including qualifiers? Did I split list items, method
   facts, observation vs interpretation? Is attribution right?
3. **Completeness check.** Are all main numeric findings and named result
   lists represented? Are requested fields/files present? Don't over-extract
   background at cost of answer.
4. **Boundary check.** Missing/ambiguous/conflicting/over-strong items in
   proper fields; status honest; no guessed metadata.
5. Save `/app/output/result.json` again. If you fixed an error, record it in
   `change_log` and update `quality_checks` honestly (do not claim checks you
   did not perform).

Optional mechanical check (not required if Python/file unavailable):

```bash
python3 scripts/nanopub_lite.py validate --result /app/output/result.json
```

It checks only required lean fields/types/IDs and obvious empty values; it is
not a semantic judge. A warning/error is feedback to repair, never a reason to
invent content or stall delivery.

## 7. Failures and limits

- No readable material / missing requested input: say exact missing thing,
  deliver whatever real part exists or `cannot_determine`; never fabricate.
- Scanned PDF/OCR uncertain: use real OCR if available, mark
  `extraction_limited`, lower confidence, don't guess values.
- Quote not found: recopy from actual supplied text; if no support, keep
  candidate in `not_supported_claims`. Do not alter source text.
- Output contract differs: its names/language/files win; put our ledger at
  root additionally without renaming originals.
- Budget tight: prioritize direct requested answer, main numeric/list claims,
  exact quotes and truthful partial boundaries. Save final useful JSON before
  trying optional extras.

This is a lean reading Skill, not an RDF publisher, statistical reanalysis or
truth oracle. Never present example/pilot output as an official case answer.
