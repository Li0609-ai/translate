#!/usr/bin/env python3
"""Stdlib-only regression tests for the shipped rt.py.

Run from the Skill root:
    python3 -m unittest discover -s tests -v
The synthetic example is a software fixture, never a formal case result.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import shutil
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples" / "minimal"
OUT = EX / "example_output"
SPEC = importlib.util.spec_from_file_location("rt_under_test", ROOT / "scripts" / "rt.py")
assert SPEC and SPEC.loader
rt = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rt)


def run(argv):
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = rt.main([str(a) for a in argv])
    return code, stdout.getvalue(), stderr.getvalue()


def read_jsonl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


@contextlib.contextmanager
def scratch_dir():
    """Workspace-local scratch; tempfile's mode-0700 dirs are awkward in Windows sandboxes."""
    base = ROOT / "tests" / "_scratch"
    base.mkdir(exist_ok=True)
    p = base / ("run-" + uuid.uuid4().hex)
    p.mkdir()
    try:
        yield str(p)
    finally:
        shutil.rmtree(p, ignore_errors=True)


class CleanExampleTests(unittest.TestCase):
    def test_clean_example_qa_is_pass(self):
        with scratch_dir() as td:
            report_path = Path(td) / "qa.json"
            code, _, _ = run(["check", "--source", OUT / "source_map.json", "--glossary", OUT / "glossary.json",
                              "--translations", OUT / "translations.jsonl.txt", "--out", report_path])
            self.assertEqual(code, 0)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["overall"], "pass")
            self.assertEqual(report["counts"], {"error": 0, "warning": 0, "info": 0})
            self.assertEqual(report["coverage"]["translated_nonempty"], 7)
            self.assertEqual(report["coverage"]["missing_ids"], [])
            self.assertEqual(report["terminology"]["source_unit_term_hits"], 9)
            self.assertEqual(report["terminology"]["hits_using_canonical_or_allowed"], 9)

    def test_shipped_example_result_envelope_and_contract_extension(self):
        result = json.loads((OUT / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["case_id"], "SYNTHETIC-EXAMPLE-ONLY")
        self.assertTrue(result["example_only"])
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["main_result"]["unit_count"], 7)
        self.assertEqual(len(result["main_result"]["units"]), 7)
        self.assertEqual(len(result["evidence"]), 7)
        self.assertEqual(len(result["main_result"]["glossary"]), 4)
        self.assertEqual(len(result["glossary"]), 4)  # supplied by --extra-results as the example contract asks
        self.assertIn("change_log", result)
        self.assertEqual(result["run_status"]["official_score"], None)
        for artifact in result["artifacts"].values():
            self.assertTrue((OUT / artifact).is_file(), artifact)

    def test_formula_identity_in_clean_example(self):
        records = {r["unit_id"]: r["target_text"] for r in read_jsonl(OUT / "translations.jsonl.txt")}
        src = json.loads((OUT / "source_map.json").read_text(encoding="utf-8"))
        u5 = next(u for u in src["units"] if u["unit_id"] == "U0005")
        for formula in ("$I = g_0 p_{\\mathrm{open}} (V - E_{\\mathrm{rev}})$", "$p_{\\mathrm{open}}$", "$E_{\\mathrm{rev}}$"):
            self.assertEqual(u5["text"].count(formula), 1)
            self.assertEqual(records["U0005"].count(formula), 1)

    def test_numeric_format_equivalence_and_signed_unit_safety(self):
        def evaluate(text, target):
            return rt.evaluate_translation({"units": [{"unit_id": "U1", "kind": "body", "text": text}]},
                                            {"terms": []}, {"U1": {"target_text": target}})

        # Equivalent typographic forms of the same quantities must not block.
        report = evaluate("The dose was 1,000 mg and inhibition was 50%.", "剂量为1000 mg，抑制率为50％。")
        self.assertNotIn("number_missing_or_changed", {i["code"] for i in report["issues"]})
        self.assertNotIn("number_added_or_changed", {i["code"] for i in report["issues"]})
        self.assertNotIn("unit_symbol_missing_or_changed", {i["code"] for i in report["issues"]})
        report = evaluate("The reported coefficient was 1.2 × 10^4.", "报告的系数为1.2×10⁴。")
        self.assertEqual(report["counts"]["error"], 0)
        # A sign flip or a unit prefix change is substantive, including single-letter units.
        report = evaluate("The change was −5%.", "变化为+5%。")
        self.assertIn("number_missing_or_changed", {i["code"] for i in report["issues"] if i["severity"] == "error"})
        report = evaluate("The reagent mass was 5 g.", "试剂质量为5 mg。")
        self.assertIn("unit_symbol_missing_or_changed", {i["code"] for i in report["issues"] if i["severity"] == "error"})

    def test_greek_macro_and_irregular_plurals(self):
        report = rt.evaluate_translation({"units": [{"unit_id": "U1", "kind": "body", "text": r"The \alpha subunit increased."}]},
                                          {"terms": []}, {"U1": {"target_text": "α亚基增加。"}})
        self.assertEqual(report["counts"]["error"], 0)
        self.assertEqual(rt._term_regex({"source_term": "antibody"}).findall("Antibodies and antibody"), ["Antibodies", "antibody"])
        self.assertEqual(rt._term_regex({"source_term": "analysis"}).findall("analyses and analysis"), ["analyses", "analysis"])
        self.assertEqual(rt._term_regex({"source_term": "bacterium"}).findall("bacteria and bacterium"), ["bacteria", "bacterium"])

    def test_real_pilot_refinements_for_negation_acronyms_and_causal_gloss(self):
        report = rt.evaluate_translation(
            {"units": [{"unit_id": "U1", "kind": "body", "text": "Ten different antibiotics were tested in different classes."}]},
            {"terms": []}, {"U1": {"target_text": "检测了10种不同类别的抗生素。", "status": "translated"}})
        codes = {i["code"] for i in report["issues"]}
        self.assertNotIn("negation_cue_added", codes)  # 不同 here means different, not a negation
        report = rt.evaluate_translation(
            {"units": [{"unit_id": "U1", "kind": "body", "text": "We do not agree with this interpretation."}]},
            {"terms": []}, {"U1": {"target_text": "我们不同意这一解释。", "status": "translated"}})
        self.assertNotIn("negation_cue_missing", {i["code"] for i in report["issues"]})
        report = rt.evaluate_translation(
            {"units": [{"unit_id": "U1", "kind": "title", "text": "Marine outfall discharges contribute to coastal pollution."}]},
            {"terms": []}, {"U1": {"target_text": "海洋排污口的排放是沿海微塑料污染的促成因素", "status": "translated"}})
        self.assertNotIn("causality_cue_missing", {i["code"] for i in report["issues"]})
        self.assertEqual(rt._acronyms("WWTPs and WWTP"), {"WWTP"})
        term = {"source_term": "wastewater treatment plant", "source_variants": ["WWTP", "WWTPs"], "target_term": "污水处理厂"}
        self.assertEqual(rt._target_term_occurrences("污水处理厂（WWTPs）和污水处理厂（WWTP）", term), 4)


class DefectDetectionTests(unittest.TestCase):
    def test_seeded_defects_are_caught(self):
        with scratch_dir() as td:
            report_path = Path(td) / "qa.json"
            code, _, _ = run(["check", "--source", OUT / "source_map.json", "--glossary", OUT / "glossary.json",
                              "--translations", EX / "checks" / "defect_demo.broken_translations.jsonl.txt", "--out", report_path])
            self.assertEqual(code, 1)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["overall"], "fail")
            self.assertEqual(report["counts"]["error"], 7)
            self.assertEqual(report["counts"]["warning"], 9)
            codes = {i["code"] for i in report["issues"]}
            for expected in ("glossary_term_missing", "glossary_forbidden_target", "glossary_term_occurrence_shortfall",
                             "number_missing_or_changed", "unit_symbol_missing_or_changed", "formula_or_latex_missing_or_changed",
                             "citation_marker_missing_or_changed", "negation_cue_missing", "hedge_or_evidential_cue_missing"):
                self.assertIn(expected, codes)

    def test_publish_refuses_failing_success_but_honest_partial_is_allowed(self):
        with scratch_dir() as td:
            target = Path(td) / "out"
            common = ["publish", "--source", OUT / "source_map.json", "--glossary", OUT / "glossary.json",
                      "--translations", EX / "checks" / "defect_demo.broken_translations.jsonl.txt", "--out-dir", target]
            code, _, err = run(common + ["--case", EX / "case.example.json", "--status", "success"])
            self.assertEqual(code, 2)
            self.assertIn("QA 仍有 error", err)
            self.assertFalse((target / "result.json").exists())
            code, _, _ = run(common + ["--case", EX / "case.example.json", "--status", "partial", "--reason", "演示用缺陷稿：仅用于验证诚实降级"])
            self.assertEqual(code, 0)
            result = json.loads((target / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "partial")
            self.assertEqual(result["run_status"]["status"], "partial")
            self.assertEqual(result["qa"]["overall"], "fail")
            self.assertTrue(any(x.get("type") == "run_status_partial" for x in result["uncertainties"]))
            self.assertTrue(result["contract_audit"]["recognized"])
            self.assertIn("glossary", result["contract_audit"]["missing_required_fields"])
            self.assertFalse(result["contract_audit"]["satisfied"])

    def test_contract_gate_blocks_success_until_fields_supplied(self):
        with scratch_dir() as td:
            target = Path(td) / "out"
            common = ["publish", "--source", OUT / "source_map.json", "--glossary", OUT / "glossary.json",
                      "--translations", OUT / "translations.jsonl.txt", "--out-dir", target,
                      "--case", EX / "case.example.json", "--status", "success"]
            code, _, err = run(common)
            self.assertEqual(code, 2)
            self.assertIn("output_contract 尚未满足", err)
            self.assertIn("glossary", err)
            self.assertFalse((target / "result.json").exists())
            code, _, _ = run(common + ["--extra-results", EX / "extra_results.example.json"])
            self.assertEqual(code, 0)
            result = json.loads((target / "result.json").read_text(encoding="utf-8"))
            self.assertTrue(result["contract_audit"]["satisfied"])
            self.assertEqual(result["contract_audit"]["missing_required_fields"], [])

    def test_success_gate_rejects_uncertain_or_untranslated_status(self):
        with scratch_dir() as td:
            rows = read_jsonl(OUT / "translations.jsonl.txt")
            rows[0]["status"] = "uncertain"  # non-empty text, heuristic guards alone would not be an error
            trans = Path(td) / "edited.txt"
            trans.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
            target = Path(td) / "out"
            code, _, err = run(["publish", "--source", OUT / "source_map.json", "--glossary", OUT / "glossary.json",
                                "--translations", trans, "--out-dir", target, "--case", EX / "case.example.json",
                                "--status", "success", "--extra-results", EX / "extra_results.example.json"])
            self.assertEqual(code, 2)
            self.assertIn("不能发布为 success", err)
            self.assertIn("U0001", err)
            self.assertFalse((target / "result.json").exists())

    def test_heuristic_guards_warn_without_blocking_equivalent_rewrites(self):
        source = {"units": [{"unit_id": "U1", "kind": "body", "text": "The drug increased overall survival and we examined the relationship between dose and response."}]}
        records = {"U1": {"unit_id": "U1", "target_text": "该药降低了死亡风险，并且我们考察了剂量与反应之间的关系。", "status": "translated"}}
        report = rt.evaluate_translation(source, {"terms": []}, records)
        self.assertEqual(report["counts"]["error"], 0)
        codes = {i["code"] for i in report["issues"]}
        self.assertIn("direction_cue_reversed", codes)  # natural equivalent rewrite is flagged for review only
        self.assertNotIn("association_cue_missing", codes)  # 关系 is a valid association wording
        self.assertNotIn("causality_cue_added", codes)

    def test_citation_matching_normalizes_fullwidth_and_author_year(self):
        source = {"units": [{"unit_id": "U1", "kind": "body", "text": "Previous studies (Smith et al., 2020) reported this; see [1]."}]}
        records = {"U1": {"unit_id": "U1", "target_text": "既有研究（Smith 等，2020）报告了这一点；见［1］。", "status": "translated"}}
        report = rt.evaluate_translation(source, {"terms": []}, records)
        codes = {i["code"] for i in report["issues"]}
        self.assertNotIn("citation_marker_missing_or_changed", codes)
        self.assertNotIn("citation_marker_added", codes)
        self.assertEqual(report["preservation"]["citation_markers"]["source_total"], 2)
        self.assertEqual(report["preservation"]["citation_markers"]["missing_or_changed"], 0)


class WorkflowComponentTests(unittest.TestCase):
    def test_prepare_page_anchors_formula_and_reference(self):
        with scratch_dir() as td:
            src = Path(td) / "mini.txt"
            src.write_text("# Synthetic title\n\nFirst page paragraph with $E=mc^2$ [1].\n\f# Second heading\n\nSecond page paragraph was not observed.\n\n## References\n\n[1] Invented reference, 2024.\n", encoding="utf-8")
            code, _, _ = run(["prepare", "--input", src, "--out-dir", td, "--source-language", "en"])
            self.assertEqual(code, 0)
            m = json.loads((Path(td) / "source_map.json").read_text(encoding="utf-8"))
            self.assertEqual(m["stats"]["units"], 6)
            self.assertEqual(m["units"][0]["kind"], "title")
            self.assertEqual(m["units"][1]["anchor"]["page"], 1)
            self.assertEqual(m["units"][2]["anchor"]["page"], 2)
            self.assertIn("$E=mc^2$", m["units"][1]["text"])
            self.assertEqual(m["units"][-1]["kind"], "reference")
            self.assertEqual(m["extraction"]["page_count"], 2)

    def test_record_merges_marked_answers_without_dropping_formula(self):
        with scratch_dir() as td:
            trans = Path(td) / "translations.jsonl.txt"
            ans = Path(td) / "answer.md"
            ans.write_text("@@UNIT U0001@@\n合成标题\n\n@@UNIT U0002@@\n第一行\n第二行 $E=mc^2$。\n", encoding="utf-8")
            code, _, _ = run(["record", "--answer", ans, "--translations", trans])
            self.assertEqual(code, 0)
            rows = read_jsonl(trans)
            self.assertEqual([r["unit_id"] for r in rows], ["U0001", "U0002"])
            self.assertEqual(rows[1]["target_text"], "第一行\n第二行 $E=mc^2$。")
            self.assertEqual(rows[0]["status"], "translated")
            self.assertEqual(rows[0]["revision"], 1)
            self.assertEqual(rows[0]["last_change"], "created")
            # Re-recording unchanged text is stable; a real edit increments revision metadata.
            code, _, _ = run(["record", "--answer", ans, "--translations", trans])
            self.assertEqual(code, 0)
            self.assertEqual(read_jsonl(trans)[0]["revision"], 1)
            ans.write_text("@@UNIT U0001@@\n合成标题（修订）\n", encoding="utf-8")
            code, _, _ = run(["record", "--answer", ans, "--translations", trans])
            self.assertEqual(code, 0)
            revised = read_jsonl(trans)
            self.assertEqual(revised[0]["target_text"], "合成标题（修订）")
            self.assertEqual(revised[0]["revision"], 2)
            self.assertEqual(revised[0]["last_change"], "revised")
            self.assertEqual(revised[1]["revision"], 1)
            # Duplicate markers are rejected rather than silently overwriting.
            ans.write_text("@@UNIT U0001@@\n一\n@@UNIT U0001@@\n二\n", encoding="utf-8")
            code, _, err = run(["record", "--answer", ans, "--translations", trans])
            self.assertEqual(code, 2)
            self.assertIn("出现多次", err)

    def test_missing_unit_is_a_blocking_error(self):
        with scratch_dir() as td:
            rows = read_jsonl(OUT / "translations.jsonl.txt")[:-1]
            partial = Path(td) / "partial.jsonl"
            partial.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
            report_path = Path(td) / "qa.json"
            code, _, _ = run(["check", "--source", OUT / "source_map.json", "--glossary", OUT / "glossary.json",
                              "--translations", partial, "--out", report_path])
            self.assertEqual(code, 1)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["coverage"]["missing_ids"], ["U0007"])
            self.assertTrue(any(i["code"] == "missing_unit" and i.get("unit_id") == "U0007" for i in report["issues"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
