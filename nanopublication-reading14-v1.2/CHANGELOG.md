# Changelog

## 1.2.0 — 2026-12-27

- Official v1.1 result was **65/100, partial** (attempt 183241; `harbor_errors:0`, complete replay). That is +3 over v1.0's 62, but still low and still not evidence of a core quality jump. The independent v1.1 pilot had both blind judges narrowly preferring a strong no-Skill baseline.
- Rewrote as a lean candidate. New schema `nanopub-reading-lean/1.2` is flat: each assertion holds its quote, real locator, attribution, support level, confidence and basis directly. Heavy nested schema/hash/offset requirements removed from the default path. `nanopub_lite.py` is optional structural/verbatim checking only.
- New `SKILL.md` prioritizes complete answers and atomic coverage (including each named species/drug/method item separately), result vs interpretation separation, conservative pronouns, source wording for polarity, honest excerpt scope, and a final reverse audit of `main_result.summary` against the source.
- Added template and 3 lean validator regression checks; 5 mutated structural/quote cases rejected, template rejects placeholders, actual pilot result passes strict with 0 errors/warnings.
- New independent v1.2 pilot on the same real CC BY 4.0 microplastics excerpt: baseline 43 claims vs v1.2 48 claims. Two fresh blind judges split 1–1; mean overall v1.2 9.25 vs baseline 9.125 (+0.125/10), not a decisive win. One judge favored v1.2 (9.5 vs 9.0), the other baseline (9.25 vs 9.0). Report and raw outputs/verdicts retained; no official score claimed.
- New public GitHub subdirectory `nanopublication-reading14-v1.2/` with `GITHUB_URL.txt`; earlier v1.1 and original translation work remain untouched.

## Earlier official results (kept for honest history)

- **v1.1.0:** attempt 183241 scored **65/100**, `outcome=partial`, final. It added GitHub work URL, lighter delivery notes, human-locator fallback and a real-paper v1.1 pilot whose two blind judges preferred baseline; a stronger list-splitting prerelease variant caused top-level factual regressions and was rolled back before release.
- **v1.0.0:** attempts 183121 (precheck format failure for unsupported `.jsonl`, no quota charged) and 183127 (after hotfix to `.json`, scored **62/100**, `partial`).
- These are actual Playground attempts on account `Weh`; they are official outcomes only for those submitted versions, never to be reported as the new v1.2 score.
