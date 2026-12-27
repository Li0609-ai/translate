#!/usr/bin/env python3
"""Regression checks for the lean v1.3 contract (standard library only)."""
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
SPEC = importlib.util.spec_from_file_location("nanopub_lite", ROOT / "scripts" / "nanopub_lite.py")
assert SPEC and SPEC.loader
nl = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = nl
SPEC.loader.exec_module(nl)
EXAMPLE = ROOT / "evaluation" / "skill_run" / "result.json"


class LiteTests(unittest.TestCase):
    def test_pilot_artifact_passes_strict(self):
        rep = nl.validate(EXAMPLE)
        self.assertTrue(rep["ok"], rep["errors"])
        self.assertEqual(rep["warnings"], [])
        self.assertEqual(rep["stats"]["assertions"], 50)

    def test_mutations_are_rejected(self):
        original = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        work = Path(__file__).parent / "_lite_tmp" / uuid.uuid4().hex
        work.mkdir(parents=True)
        def cleanup():
            shutil.rmtree(work, ignore_errors=True)
            try:
                work.parent.rmdir()
            except OSError:
                pass

        self.addCleanup(cleanup)
        target = work / "result.json"
        shutil.copyfile(EXAMPLE.parent / "paper_excerpt.snapshot.md", work / "paper_excerpt.snapshot.md")
        cases = []
        x = copy.deepcopy(original); x["assertions"][0]["evidence"] = "not in the excerpt"; cases.append(("quote", x))
        x = copy.deepcopy(original); x["assertions"][1]["id"] = x["assertions"][0]["id"]; cases.append(("duplicate id", x))
        x = copy.deepcopy(original); x["assertions"][0]["confidence"] = "certain"; cases.append(("confidence", x))
        x = copy.deepcopy(original); del x["assertions"][0]["evidence"]; cases.append(("missing evidence", x))
        x = copy.deepcopy(original); x["status"] = "done"; cases.append(("status", x))
        for label, data in cases:
            target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            rep = nl.validate(target)
            self.assertFalse(rep["ok"], label)
            self.assertGreater(len(rep["errors"]), 0, label)

    def test_template_is_not_a_completed_deliverable(self):
        rep = nl.validate(ROOT / "assets" / "result.template.json")
        self.assertFalse(rep["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
