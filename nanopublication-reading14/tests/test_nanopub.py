#!/usr/bin/env python3
"""Regression tests for the shipped helper and illustrative ledger.

Run from the Skill root:
    python3 -m unittest discover -s tests -v
No third-party test dependency is required.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import shutil
import sys
import unittest
import uuid
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "minimal_worked_example"
SPEC = importlib.util.spec_from_file_location("nanopub_helper", ROOT / "scripts" / "nanopub.py")
assert SPEC and SPEC.loader
np = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = np
SPEC.loader.exec_module(np)


class HelperTests(unittest.TestCase):
    def test_version_constants(self):
        self.assertEqual(np.VERSION, "1.1.0")
        self.assertEqual(np.SCHEMA_VERSION, "nanopub-evidence-ledger/1.0")

    def test_canonical_text_only_changes_line_endings_and_bom(self):
        raw = "\ufeffa\r\nb\rc  d\n"
        self.assertEqual(np.canonical_text(raw), "a\nb\nc  d\n")
        self.assertEqual(np.canonical_text("a\u00a0b\n"), "a\u00a0b\n")

    def test_exact_locate_codepoint_offsets_and_hash(self):
        text = (EXAMPLE / "evidence_snapshots" / "SRC-001.txt").read_text(encoding="utf-8")
        quote = "Huntington’s Disease is a dominantly inherited neurodegenerative disease"
        occ = np.locate_in_text(text, quote)
        self.assertEqual(len(occ), 1)
        pos = occ[0]
        self.assertEqual(text[pos["char_start"] : pos["char_end"]], quote)
        self.assertEqual(pos["line_start"], 23)
        self.assertEqual(pos["line_end"], 23)
        self.assertIsNone(pos["page"])
        self.assertEqual(pos["char_end"] - pos["char_start"], len(quote))
        self.assertEqual(np.sha256_text(quote), "468936d08d55a2883bfab0caa8419544913475b35e1c7dbf751e8a81e687cb6c")

    def test_nonverbatim_missing_quote_not_found(self):
        text = (EXAMPLE / "evidence_snapshots" / "SRC-001.txt").read_text(encoding="utf-8")
        self.assertEqual(np.locate_in_text(text, "This phrase is not in the excerpt."), [])


class ExampleTests(unittest.TestCase):
    def test_real_open_access_example_passes_strictly(self):
        rep = np.validate_result(EXAMPLE / "result.json", EXAMPLE / "input", ROOT / "assets" / "relation_vocabulary.json")
        self.assertTrue(rep["ok"], rep["errors"])
        self.assertEqual(rep["warnings"], [])
        self.assertEqual(rep["stats"]["assertions"], 20)
        self.assertEqual(rep["stats"]["evidence"], 21)
        self.assertEqual(rep["stats"]["support"], {"background": 1, "direct": 20})
        self.assertEqual(rep["stats"]["confidence"], {"high": 11, "moderate": 9})

    def test_example_is_explicitly_labelled(self):
        data = json.loads((EXAMPLE / "result.json").read_text(encoding="utf-8"))
        self.assertIs(data["example_only"], True)
        self.assertTrue(all(e["locator"]["artifact"] == "input/paper_excerpt.md" for a in data["assertions"] for e in a["evidence"]))
        self.assertTrue(all(e["support"] in {"direct", "indirect", "background"} for a in data["assertions"] for e in a["evidence"]))
        self.assertTrue(any("not a controlled comparison" in u["description"].lower() for u in data["uncertainties"]))

    def test_assertion_examples_has_20_reusable_records(self):
        path = ROOT / "examples" / "assertion_examples_20.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        self.assertIsInstance(rows, list)
        self.assertEqual(len(rows), 20)
        self.assertEqual([r["assertion_id"] for r in rows], [f"NP-{i:03d}" for i in range(1, 21)])
        self.assertTrue(all(r["example_only"] is True for r in rows))
        for row in rows:
            for e in row["evidence"]:
                self.assertEqual(e["quote_sha256"], np.sha256_text(e["quote"]))
                self.assertEqual(row["confidence"]["rating"], row["confidence"]["rating"].lower())
        result = json.loads((EXAMPLE / "result.json").read_text(encoding="utf-8"))
        self.assertEqual([r["assertion_id"] for r in rows], [a["assertion_id"] for a in result["assertions"]])

    def test_template_is_not_a_completed_result(self):
        rep = np.validate_result(ROOT / "assets" / "result.template.json")
        self.assertFalse(rep["ok"])
        self.assertGreater(len(rep["errors"]), 0)

    def test_illustrative_checks_only_reference_this_examples_evidence(self):
        checks = json.loads((ROOT / "examples" / "illustrative_checks.json").read_text(encoding="utf-8"))
        result = json.loads((EXAMPLE / "result.json").read_text(encoding="utf-8"))
        assertion_ids = {a["assertion_id"] for a in result["assertions"]}
        evidence_ids = {e["evidence_id"] for a in result["assertions"] for e in a["evidence"]}
        self.assertTrue(checks["example_only"])
        self.assertGreaterEqual(len(checks["checks"]), 12)
        for q in checks["checks"]:
            self.assertTrue(set(q["assertion_ids"]) <= assertion_ids)
            self.assertTrue(set(q["evidence_ids"]) <= evidence_ids)
            if q["expected_disposition"] == "not_supported":
                self.assertEqual(q["assertion_ids"], [])


class MutationTests(unittest.TestCase):
    def _copy(self):
        # Keep mutation copies inside the Skill checkout.  A normally-created
        # sibling directory is portable and avoids platform temp-directory ACL
        # quirks in sandboxed local test runners.
        test_dir = Path(__file__).resolve().parent
        dst = test_dir / "_mutation_work" / uuid.uuid4().hex / "example"
        dst.parent.mkdir(parents=True, exist_ok=True)

        def cleanup():
            shutil.rmtree(dst.parent, ignore_errors=True)
            try:
                dst.parent.parent.rmdir()  # remove _mutation_work when the last case is done
            except OSError:
                pass

        self.addCleanup(cleanup)
        shutil.copytree(EXAMPLE, dst)
        original = json.loads((dst / "result.json").read_text(encoding="utf-8"))
        return dst, original

    def _validate(self, dst, data):
        (dst / "result.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        return np.validate_result(dst / "result.json", dst / "input")

    def _messages(self, rep):
        return " | ".join(e["message"] for e in rep["errors"])

    def test_tampered_quote_is_rejected(self):
        dst, data = self._copy()
        data["assertions"][0]["evidence"][0]["quote"] += " STRENGTHENED"
        rep = self._validate(dst, data)
        self.assertFalse(rep["ok"])
        self.assertIn("does not equal SHA-256", self._messages(rep))
        self.assertIn("does not equal quote", self._messages(rep))

    def test_wrong_character_offset_is_rejected(self):
        dst, data = self._copy()
        data["assertions"][3]["evidence"][0]["locator"]["char_start"] += 1
        rep = self._validate(dst, data)
        self.assertFalse(rep["ok"])
        self.assertIn("does not equal quote", self._messages(rep))

    def test_wrong_line_number_is_rejected(self):
        dst, data = self._copy()
        data["assertions"][3]["evidence"][0]["locator"]["line_start"] += 1
        rep = self._validate(dst, data)
        self.assertFalse(rep["ok"])
        self.assertIn("line range mismatch", self._messages(rep))

    def test_missing_evidence_is_rejected(self):
        dst, data = self._copy()
        data["assertions"][0]["evidence"] = []
        rep = self._validate(dst, data)
        self.assertFalse(rep["ok"])
        self.assertIn("non-empty list", self._messages(rep))

    def test_duplicate_id_is_rejected(self):
        dst, data = self._copy()
        data["assertions"][1]["assertion_id"] = data["assertions"][0]["assertion_id"]
        rep = self._validate(dst, data)
        self.assertFalse(rep["ok"])
        self.assertIn("duplicate global id", self._messages(rep))

    def test_unknown_relation_is_rejected(self):
        dst, data = self._copy()
        data["assertions"][0]["predicate"]["relation"] = "strongly_causes_magic"
        rep = self._validate(dst, data)
        self.assertFalse(rep["ok"])
        self.assertIn("unknown relation", self._messages(rep))

    def test_tampered_snapshot_is_rejected(self):
        dst, data = self._copy()
        snap = dst / data["sources"][0]["snapshot"]["path"]
        snap.write_bytes(snap.read_bytes().replace(b"might explain", b"definitely causes"))
        rep = self._validate(dst, data)
        self.assertFalse(rep["ok"])
        self.assertIn("snapshot hash mismatch", self._messages(rep))

    def test_missing_claimed_contract_field_is_rejected(self):
        dst, data = self._copy()
        del data["uncertainties"]
        rep = self._validate(dst, data)
        self.assertFalse(rep["ok"])
        self.assertIn("required field is missing", self._messages(rep))

    def test_page_number_in_unpaginated_text_gives_warning(self):
        dst, data = self._copy()
        data["assertions"][0]["evidence"][0]["locator"]["page"] = 3
        rep = self._validate(dst, data)
        self.assertTrue(rep["ok"])
        self.assertTrue(any("no page separators" in w["message"] for w in rep["warnings"]))

    def test_unanchored_human_locator_is_allowed_but_warned(self):
        dst, data = self._copy()
        ev = data["assertions"][0]["evidence"][0]
        ev["quote_sha256"] = None
        for key in ("char_start", "char_end", "line_start", "line_end"):
            ev["locator"][key] = None
        rep = self._validate(dst, data)
        self.assertTrue(rep["ok"], rep["errors"])
        messages = " | ".join(w["message"] for w in rep["warnings"])
        self.assertIn("quote integrity cannot be recomputed", messages)
        self.assertIn("numeric span anchors not recorded", messages)

    def test_strengthened_negative_text_is_not_caught_by_syntax_alone(self):
        # Deliberately documents the validator's boundary: semantic strengthening must
        # be caught by the human/Agent audit in SKILL.md, not claimed as machine-proven.
        dst, data = self._copy()
        for a in data["assertions"]:
            if a["assertion_id"] == "NP-015":
                a["text"] = "Nanopublication makes reproducibility impossible."
        rep = self._validate(dst, data)
        self.assertTrue(rep["ok"])
        self.assertTrue(any(q["check"] == "semantic_audit" for q in data["quality_checks"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
