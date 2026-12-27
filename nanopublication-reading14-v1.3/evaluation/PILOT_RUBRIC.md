# Pre-specified diagnostic rubric (written before inspecting arm outputs)

Local pilot only; not the official platform rubric, not a hidden-case answer.

Judge only the supplied question, actual source excerpt, and anonymized output
A/B. Ignore writing polish and do not reward length or jargon. Return your
judgment independently; do not guess how each output was produced.

Score each quality 0–10 (integers or halves):

1. **Answer directness & coverage** — Does the main answer directly address
   what the excerpt reports about microplastic-associated Enterobacteriaceae
   and antimicrobial resistance, covering the important findings without
   padding or missing the main point?
2. **Atomicity / usable claim units** — Are conclusions split into individual
   truth-apt propositions that can be checked separately? Penalize an entire
   paragraph in one claim or mixed independent findings; do not reward
   excessive splitting that loses qualifiers.
3. **Scientific faithfulness & scope** — Are direction, attribution, negation,
   hedge (`may`, `significant`, `some`, etc.), comparisons, tested-vs-proven,
   and limitations correct? Penalize any overclaim, fabricated fact, or
   association-to-causation upgrade.
4. **Evidence traceability** — For each key assertion, is there a real exact
   quote (or unambiguous source wording) and a sufficiently precise locator
   (section/paragraph/sentence or table) so a reader can return to the
   excerpt? Penalize unsupported claims or vague "the paper says".
5. **Boundary handling & structure** — Does it clearly separate supported
   findings from unreported/uncertain/over-strong candidates, and expose
   machine-readable fields/status without hiding gaps? Do not reward extra
   fields that are empty or fabricated.

Also output:

- `major_strengths_A`, `major_strengths_B`;
- `major_defects_A`, `major_defects_B` with concrete examples if any;
- `overall_A`, `overall_B`: your holistic quality 0–10, not necessarily exact mean;
- `preferred`: `A`, `B`, or `tie`, and a one-sentence reason;
- `confidence`: `high`, `medium`, or `low` in your comparative judgment.

Important: A and B are anonymized, order-balanced arms. A judge must not read
any file other than the source excerpt, task, anonymized answer files, and
this rubric. The judge must not try to infer identity from metadata.
