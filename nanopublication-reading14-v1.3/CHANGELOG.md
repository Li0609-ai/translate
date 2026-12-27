# Changelog

## 1.3.0 — 2026-12-27

- Official v1.2 result: attempt **183608** final **70/100**, `outcome: partial`, `harbor_errors:0`; real improvement from 62→65→70 but still not high. v1.2 two-judge local pilot had split 1–1 (v1.2 mean 9.25 vs baseline 9.125).
- Targeted v1.3 refinements from v1.2 blind defects: split coordinated conclusions within one sentence; add `claim_role` (report result / method / authors interpretation / background / limitation / definition); avoid misleading method paraphrase; expand bounded-uncertainty checklist (unit/population ambiguity, taxon mismatch, aim vs demonstrated, temporal support, controls/figures, causation/clinical limits, null significance); main summary must open with direct answer then concise bullets.
- Schema bumped to `nanopub-reading-lean/1.3`; optional validator v1.3.0 now checks allowed `claim_role` (optional with warning for older outputs), version/schema; template updated.
- New fresh v1.3 pilot on same real CC BY 4.0 microplastics excerpt: 50 assertions; role 28 reported_result /13 method /5 authors_interpretation /3 background /1 definition; high36 moderate14; direct46 indirect1 background3; 11 uncertainties, 11 unsupported candidates, 1 unresolved conflict; status success; strict validator ok0/0. Raw SHA-256 `4f01f5c9…7caa`.
- New two fresh blind judges vs same baseline: J1 v1.3 9.4 vs baseline9.2 prefers v1.3; J2 tie 9.1–9.1. Mean v1.3 9.25 vs baseline9.15 (+0.10/10), 1 win 1 tie; not decisive, not official. Raw outputs/verdicts/report retained including remaining defects.
- New public GitHub subdir `nanopublication-reading14-v1.3/`; prior v1.2/v1.1 and original translation work preserved.

## Earlier official results (history only)

- **v1.2.0 lean:** attempt 183608 scored **70/100**, `outcome: partial`; improved official direction but still partial. It added lean schema, public diagnostic near-tie, and a new public GitHub link.
- **v1.1.0:** attempt 183241 scored **65/100**, `outcome: partial`.
- **v1.0.0:** attempt 183127 scored **62/100**, `outcome: partial`; 183121 was only an unsupported `.jsonl` format precheck failure with no quota charge.
- All scored attempts: `harbor_errors:0`, completed replay. Never report an earlier version's score as v1.3's score.
