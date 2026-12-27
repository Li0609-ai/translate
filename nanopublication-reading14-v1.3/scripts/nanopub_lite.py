#!/usr/bin/env python3
"""Tiny structural validator for the lean v1.2 nanopublication result.

Standard library only; no network/model calls. It checks shape/IDs and, when a
source snapshot is available, that every lean evidence quote is a verbatim
substring. It is NOT a semantic judge of atomicity or entailment.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

VERSION = "1.3.0"
SCHEMA = "nanopub-reading-lean/1.3"
STATUSES = {"success", "partial", "cannot_determine", "refused", "failed"}
ATTR = {"current_study", "cited_background", "general_background", "metadata"}
SUPPORT = {"direct", "indirect", "background"}
CONF = {"high", "moderate", "low"}
CLAIM_ROLES = {
    "reported_result",
    "method",
    "authors_interpretation",
    "background",
    "limitation",
    "definition",
}
UTYPES = {
    "not_reported",
    "ambiguous",
    "conflicting",
    "insufficient_evidence",
    "metadata_missing",
    "scope_limit",
    "extraction_limited",
    "other",
}
ROOT = [
    "schema_version",
    "case_id",
    "status",
    "status_reason",
    "main_result",
    "sources",
    "assertions",
    "uncertainties",
    "not_supported_claims",
    "conflicts",
    "scope",
    "quality_checks",
    "change_log",
]
ASSERT = [
    "id",
    "text",
    "subject",
    "relation",
    "object",
    "attribution",
    "evidence",
    "locator",
    "support",
    "confidence",
    "confidence_basis",
    "limitations",
]


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate(path):
    errors, warnings = [], []

    def err(where, message):
        errors.append({"path": where, "message": message})

    def warn(where, message):
        warnings.append({"path": where, "message": message})

    raw = path.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8-sig"), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
    except Exception as exc:
        return {"validator": f"nanopub_lite/{VERSION}", "ok": False, "errors": [{"path": "$", "message": str(exc)}], "warnings": []}
    if not isinstance(data, dict):
        return {"validator": f"nanopub_lite/{VERSION}", "ok": False, "errors": [{"path": "$", "message": "root must be object"}], "warnings": []}

    def placeholders(value, where="$"):
        if isinstance(value, str):
            if re.search(r"<[^<>]+>", value):
                err(where, "template placeholder remains; copy and replace with actual content")
        elif isinstance(value, dict):
            for key, item in value.items():
                placeholders(item, where + "." + str(key))
        elif isinstance(value, list):
            for i, item in enumerate(value):
                placeholders(item, f"{where}[{i}]")

    placeholders(data)
    for k in ROOT:
        if k not in data:
            err("$." + k, "required field missing")
    if data.get("schema_version") != SCHEMA:
        err("$.schema_version", f"expected {SCHEMA!r}")
    if not nonempty(str(data.get("case_id", ""))):
        err("$.case_id", "must be non-empty actual case id (string/integer)")
    if data.get("status") not in STATUSES:
        err("$.status", "invalid status")
    if not nonempty(data.get("status_reason")):
        err("$.status_reason", "must explain status")
    if not isinstance(data.get("main_result"), dict) or not nonempty(data["main_result"].get("summary")):
        err("$.main_result.summary", "must directly answer the task")
    sources = data.get("sources")
    source_ids = set()
    snapshot_text = {}
    if not isinstance(sources, list):
        err("$.sources", "must be list")
        sources = []
    if not sources and data.get("status") in {"success", "partial"}:
        err("$.sources", "need at least one actual source")
    for i, s in enumerate(sources):
        p = f"$.sources[{i}]"
        if not isinstance(s, dict):
            err(p, "must be object")
            continue
        sid = s.get("source_id")
        if not nonempty(sid):
            err(p + ".source_id", "must be non-empty")
        elif sid in source_ids:
            err(p + ".source_id", "duplicate")
        else:
            source_ids.add(sid)
        if not isinstance(s.get("identifiers", {}), dict):
            err(p + ".identifiers", "must be object if present")
        snap = s.get("snapshot")
        if nonempty(snap):
            sp = Path(snap)
            if not sp.is_absolute():
                sp = path.parent / sp
            try:
                snapshot_text[sid] = sp.read_text(encoding="utf-8")
            except OSError:
                warn(p + ".snapshot", "optional snapshot not readable; quote substring check skipped for this source")
    assertions = data.get("assertions")
    ids = []
    normalized = {}
    counts = Counter()
    if not isinstance(assertions, list):
        err("$.assertions", "must be list")
        assertions = []
    if data.get("status") in {"success", "partial"} and not assertions:
        warn("$.assertions", "status indicates deliverable but no assertions")
    for i, a in enumerate(assertions):
        p = f"$.assertions[{i}]"
        if not isinstance(a, dict):
            err(p, "must be object")
            continue
        for k in ASSERT:
            if k not in a:
                err(p + "." + k, "required field missing")
        aid = a.get("id")
        if not nonempty(aid):
            err(p + ".id", "must be non-empty")
        elif aid in ids:
            err(p + ".id", "duplicate id")
        else:
            ids.append(aid)
        text = a.get("text")
        if not nonempty(text):
            err(p + ".text", "must be non-empty")
        else:
            norm = re.sub(r"\W+", " ", text.casefold()).strip()
            if norm in normalized:
                warn(p + ".text", f"normalized duplicate of {normalized[norm]}")
            normalized[norm] = aid
            if len(text) > 450:
                warn(p + ".text", "long claim; recheck atomicity")
            if re.search(r"[.!?]\s+[A-Z][a-z]", text):
                warn(p + ".text", "possible multi-sentence claim; split unless single proposition")
        for k in ("subject", "relation", "object"):
            if not nonempty(a.get(k)):
                err(p + "." + k, "must be non-empty")
        if a.get("attribution") not in ATTR:
            err(p + ".attribution", "invalid attribution")
        if "claim_role" in a and a.get("claim_role") not in CLAIM_ROLES:
            err(p + ".claim_role", "invalid claim_role")
        elif "claim_role" not in a:
            warn(p + ".claim_role", "recommended v1.3 label: reported_result/method/authors_interpretation/background/limitation/definition")
        if a.get("support") not in SUPPORT:
            err(p + ".support", "invalid support")
        if a.get("confidence") not in CONF:
            err(p + ".confidence", "invalid confidence")
        if not nonempty(a.get("confidence_basis")):
            err(p + ".confidence_basis", "specific non-empty basis required")
        if not nonempty(a.get("evidence_note", "")):
            warn(p + ".evidence_note", "recommended: explain quote -> claim bridge")
        if not isinstance(a.get("limitations"), list):
            err(p + ".limitations", "must be list (may be empty)")
        if "qualifiers" in a and not isinstance(a["qualifiers"], dict):
            err(p + ".qualifiers", "must be object if present")
        q = a.get("evidence")
        quotes = [q] if isinstance(q, str) else q if isinstance(q, list) and q and all(isinstance(x, str) for x in q) else None
        if not quotes or not all(nonempty(x) for x in quotes):
            err(p + ".evidence", "must be exact non-empty quote string")
        loc = a.get("locator")
        if not isinstance(loc, dict):
            err(p + ".locator", "must be object")
        else:
            if not nonempty(loc.get("section")):
                err(p + ".locator.section", "must name actual section")
        counts[str(a.get("support"))] += 1
    # If snapshots exist, lazily verify unique quotes against every available snapshot.
    if snapshot_text and assertions:
        for i, a in enumerate(assertions):
            if not isinstance(a, dict):
                continue
            q = a.get("evidence")
            quotes = [q] if isinstance(q, str) else q if isinstance(q, list) else []
            for j, quote in enumerate(quotes):
                if isinstance(quote, str) and quote and not any(quote in t for t in snapshot_text.values()):
                    err(f"$.assertions[{i}].evidence", f"quote {j+1} not found verbatim in available snapshot")
    counts = Counter()
    uncertainties = data.get("uncertainties")
    if not isinstance(uncertainties, list):
        err("$.uncertainties", "must be list")
        uncertainties = []
    for i, u in enumerate(uncertainties):
        p = f"$.uncertainties[{i}]"
        if not isinstance(u, dict):
            err(p, "must be object")
            continue
        if u.get("type") not in UTYPES:
            err(p + ".type", "invalid uncertainty type")
        if not nonempty(u.get("description")):
            err(p + ".description", "must be non-empty")
        if "handling" in u and not isinstance(u["handling"], str):
            err(p + ".handling", "must be string")
        counts["uncertainties"] += 1
    for key, needed in [("not_supported_claims", ["text", "reason"]), ("conflicts", ["description"])]:
        arr = data.get(key)
        if not isinstance(arr, list):
            err("$." + key, "must be list")
            continue
        for i, o in enumerate(arr):
            if not isinstance(o, dict):
                err(f"$.{key}[{i}]", "must be object")
                continue
            for need in needed:
                if not nonempty(o.get(need)):
                    err(f"$.{key}[{i}].{need}", "must be non-empty")
            if key == "conflicts":
                for aid in o.get("assertion_ids", []):
                    if aid not in ids:
                        err(f"$.conflicts[{i}].assertion_ids", f"unknown assertion id {aid!r}")
    scope = data.get("scope")
    if not isinstance(scope, dict):
        err("$.scope", "must be object")
    else:
        for k in ("included", "excluded"):
            if not isinstance(scope.get(k), list):
                err("$.scope." + k, "must be list")
        if not nonempty(scope.get("rationale")):
            err("$.scope.rationale", "must be non-empty")
    for k in ("quality_checks", "change_log"):
        if not isinstance(data.get(k), list):
            err("$." + k, "must be list")
    if isinstance(data.get("quality_checks"), list) and not data["quality_checks"]:
        warn("$.quality_checks", "record checks actually performed")
    return {
        "validator": f"nanopub_lite/{VERSION}",
        "schema_version": SCHEMA,
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "stats": {"assertions": len(assertions), "sources": len(sources), "uncertainties": len(uncertainties), "confidence": dict(Counter(str(a.get("confidence")) for a in assertions if isinstance(a, dict))), "support": dict(Counter(str(a.get("support")) for a in assertions if isinstance(a, dict)))},
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=f"nanopub_lite {VERSION}")
    sub = p.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("--result", required=True)
    v.add_argument("--strict", action="store_true")
    v.add_argument("--json-out")
    args = p.parse_args(argv)
    path = Path(args.result)
    if not path.is_file():
        print(json.dumps({"ok": False, "errors": [{"path": "$", "message": f"file not found: {path}"}]}))
        return 2
    report = validate(path)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["ok"]:
        return 1
    if args.strict and report["warnings"]:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
