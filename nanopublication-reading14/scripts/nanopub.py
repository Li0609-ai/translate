#!/usr/bin/env python3
"""Deterministic helper for the Evidence-Anchored Nanopublication Skill.

Only the Python standard library is required.  The helper does not extract
claims or judge scientific truth; those require reading the actual source.
It makes the mechanical parts reproducible:

  * inventory source files and hash them;
  * make a line-ending-canonical text snapshot (optionally from a PDF via
    the external ``pdftotext`` program when available);
  * locate an exact quote and return half-open character offsets, lines and
    form-feed page numbers;
  * validate the nanopublication result contract and verify every binding
    against its packaged snapshot.

Exit codes: 0 success, 1 validation/locate failure, 2 usage or runtime error.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import mimetypes
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

VERSION = "1.1.0"
SCHEMA_VERSION = "nanopub-evidence-ledger/1.0"
SKILL_NAME = "evidence-anchored-nanopublication"
HERE = Path(__file__).resolve().parent
SKILL_ROOT = HERE.parent
DEFAULT_VOCAB = SKILL_ROOT / "assets" / "relation_vocabulary.json"

STATUSES = {"success", "partial", "cannot_determine", "refused", "failed"}
CLAIM_TYPES = {
    "observation",
    "association",
    "causal",
    "comparative",
    "quantitative",
    "mechanistic",
    "definition",
    "methodological",
    "limitation",
    "negative_result",
    "other",
}
POLARITIES = {"positive", "negative", "mixed", "uncertain", "not_applicable"}
SUPPORT_TYPES = {"direct", "indirect", "background"}
CONFIDENCE_RATINGS = {"high", "moderate", "low"}
ATTRIBUTIONS = {
    "current_study",
    "cited_background",
    "general_background",
    "metadata",
    "not_applicable",
}
UNCERTAINTY_TYPES = {
    "not_reported",
    "ambiguous",
    "conflicting",
    "insufficient_evidence",
    "metadata_missing",
    "scope_limit",
    "extraction_limited",
    "other",
}


class JsonReadError(ValueError):
    pass


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise JsonReadError(f"duplicate JSON key: {key!r}")
        out[key] = value
    return out


def _reject_constant(value: str) -> None:
    raise JsonReadError(f"non-standard JSON constant is not allowed: {value}")


def load_json(path: Path) -> Any:
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise JsonReadError(f"cannot read {path}: {exc}") from exc
    try:
        return json.loads(
            raw,
            object_pairs_hook=_no_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except JsonReadError:
        raise
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise JsonReadError(f"invalid JSON in {path}: {exc}") from exc


def emit(obj: Any, *, stream: Any = None) -> None:
    stream = stream or sys.stdout
    stream.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def canonical_text(text: str) -> str:
    """Normalize only encoding-level details; never collapse prose spacing."""
    if text.startswith("\ufeff"):
        text = text[1:]
    return text.replace("\r\n", "\n").replace("\r", "\n")


def path_for_display(path: Path, base: Path) -> str:
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def inventory(input_dir: Path, out: Path) -> dict[str, Any]:
    if not input_dir.is_dir():
        raise RuntimeError(f"input directory does not exist or is not a directory: {input_dir}")
    files: list[dict[str, Any]] = []
    for p in sorted(input_dir.rglob("*")):
        if not p.is_file():
            continue
        # Do not include our output if the caller writes it beneath input_dir.
        try:
            if out.resolve() == p.resolve():
                continue
        except OSError:
            pass
        data = p.read_bytes()
        suffix = p.suffix.lower()
        if suffix in {".txt", ".md", ".json", ".jsonl", ".csv", ".tsv", ".xml", ".html", ".htm", ".py"}:
            kind = "text"
        elif suffix == ".pdf":
            kind = "pdf"
        elif suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp"}:
            kind = "image"
        else:
            kind = "other"
        files.append(
            {
                "path": p.relative_to(input_dir).as_posix(),
                "bytes": len(data),
                "sha256": sha256_bytes(data),
                "kind": kind,
                "media_type": mimetypes.guess_type(p.name)[0] or "application/octet-stream",
            }
        )
    report = {
        "inventory_version": "1.0",
        "generated_by": f"{SKILL_NAME}/{VERSION}",
        "generated_at_utc": _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat(),
        "input_dir": str(input_dir.resolve()),
        "files": files,
        "count": len(files),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return report


def _extract_pdf_text(path: Path) -> str:
    exe = shutil.which("pdftotext")
    if not exe:
        raise RuntimeError(
            "PDF snapshot needs the pdftotext executable. If it is unavailable, "
            "extract text with the runtime's PDF tool and pass that text with "
            "--text-file; record the extraction method and do not guess."
        )
    proc = subprocess.run(
        [exe, "-layout", "-enc", "UTF-8", str(path), "-"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        message = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"pdftotext failed with exit {proc.returncode}: {message[:500]}")
    try:
        return proc.stdout.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RuntimeError(f"pdftotext output was not valid UTF-8: {exc}") from exc


def snapshot(input_path: Path | None, text_file: Path | None, out: Path) -> dict[str, Any]:
    if (input_path is None) == (text_file is None):
        raise RuntimeError("provide exactly one of --input or --text-file")
    source = input_path or text_file
    assert source is not None
    if not source.is_file():
        raise RuntimeError(f"source file not found: {source}")
    if input_path is not None and input_path.suffix.lower() == ".pdf":
        raw_text = _extract_pdf_text(input_path)
        method = "pdftotext -layout -enc UTF-8"
    else:
        raw_text = source.read_text(encoding="utf-8-sig")
        method = "UTF-8 text read; line endings canonicalized only"
    text = canonical_text(raw_text)
    out.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    out.write_bytes(data)
    report = {
        "snapshot_version": "1.0",
        "path": str(out.resolve()),
        "sha256": sha256_bytes(data),
        "chars": len(text),
        "lines": text.count("\n") + (1 if text and not text.endswith("\n") else 0),
        "form_feed_pages": (
            (text.count("\f") if text.endswith("\f") else text.count("\f") + 1)
            if "\f" in text
            else None
        ),
        "source_path": str(source.resolve()),
        "source_sha256": sha256_bytes(source.read_bytes()),
        "extraction_method": method,
        "normalization": "strip BOM; CRLF/CR -> LF; all spacing, punctuation, and Unicode preserved",
        "offset_unit": "Unicode code points in the UTF-8-decoded snapshot, half-open [start,end)",
    }
    return report


def locate_in_text(text: str, quote: str) -> list[dict[str, Any]]:
    q = canonical_text(quote)
    if not q:
        raise RuntimeError("quote is empty")
    occurrences: list[dict[str, Any]] = []
    cursor = 0
    while True:
        pos = text.find(q, cursor)
        if pos < 0:
            break
        end = pos + len(q)
        line_start = text.count("\n", 0, pos) + 1
        line_end = text.count("\n", 0, end - 1) + 1 if end > pos else line_start
        page = text.count("\f", 0, pos) + 1 if "\f" in text else None
        occurrences.append(
            {
                "char_start": pos,
                "char_end": end,
                "line_start": line_start,
                "line_end": line_end,
                "page": page,
                "page_index_base": 1 if page is not None else None,
            }
        )
        cursor = pos + 1
        if len(occurrences) >= 100:
            break
    return occurrences


def locate(snapshot_path: Path, quote: str) -> dict[str, Any]:
    raw = snapshot_path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise RuntimeError(f"snapshot is not valid UTF-8: {exc}") from exc
    q = canonical_text(quote)
    occurrences = locate_in_text(text, q)
    return {
        "found": bool(occurrences),
        "count": len(occurrences),
        "unique": len(occurrences) == 1,
        "quote": q,
        "quote_chars": len(q),
        "quote_sha256": sha256_text(q),
        "snapshot": str(snapshot_path.resolve()),
        "snapshot_sha256": sha256_bytes(raw),
        "offset_unit": "Unicode code points, half-open [char_start,char_end)",
        "occurrences": occurrences,
        "note": (
            "No exact match. Use the verbatim span from this snapshot, repair "
            "extraction artifacts, or mark the evidence unavailable; never guess offsets."
            if not occurrences
            else "Record one occurrence. If count > 1, add surrounding context until unique."
        ),
    }


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _sha_hex(value: Any) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[0-9a-f]{64}", value))


def _resolve(base: Path, ref: str) -> Path:
    p = Path(ref)
    return p if p.is_absolute() else base / p


class Validation:
    def __init__(self) -> None:
        self.errors: list[dict[str, str]] = []
        self.warnings: list[dict[str, str]] = []

    def error(self, path: str, message: str) -> None:
        self.errors.append({"path": path, "message": message})

    def warn(self, path: str, message: str) -> None:
        self.warnings.append({"path": path, "message": message})

    def require_keys(self, obj: Any, keys: list[str], path: str) -> bool:
        if not isinstance(obj, dict):
            self.error(path, "must be a JSON object")
            return False
        ok = True
        for key in keys:
            if key not in obj:
                self.error(f"{path}.{key}", "required field is missing")
                ok = False
        return ok


def _load_vocab(vocab_path: Path | None) -> tuple[set[str], dict[str, Any] | None]:
    path = vocab_path or DEFAULT_VOCAB
    if not path.is_file():
        return set(), None
    data = load_json(path)
    items = data.get("relations", data) if isinstance(data, dict) else data
    allowed: set[str] = set()
    if isinstance(items, list):
        for item in items:
            if isinstance(item, str):
                allowed.add(item)
            elif isinstance(item, dict) and isinstance(item.get("relation"), str):
                allowed.add(item["relation"])
    return allowed, data if isinstance(data, dict) else {"relations": items}


def validate_result(result_path: Path, input_dir: Path | None = None, vocab_path: Path | None = None) -> dict[str, Any]:
    v = Validation()
    stats: dict[str, Any] = {}
    report: dict[str, Any] = {
        "validator": f"{SKILL_NAME}/{VERSION}",
        "schema_version": SCHEMA_VERSION,
        "result_path": str(result_path.resolve()),
        "ok": False,
        "errors": v.errors,
        "warnings": v.warnings,
        "stats": stats,
    }
    try:
        result = load_json(result_path)
    except JsonReadError as exc:
        v.error("$", str(exc))
        return report
    if not isinstance(result, dict):
        v.error("$", "root must be a JSON object")
        return report

    root_required = [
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
    v.require_keys(result, root_required, "$")
    if result.get("schema_version") != SCHEMA_VERSION:
        v.error("$.schema_version", f"expected {SCHEMA_VERSION!r}")
    case_id = result.get("case_id")
    if not (_nonempty_string(case_id) or _is_int(case_id)):
        v.error("$.case_id", "must be a non-empty string or integer copied from the input")
    status = result.get("status")
    if status not in STATUSES:
        v.error("$.status", f"must be one of {sorted(STATUSES)}")
    if not _nonempty_string(result.get("status_reason")):
        v.error("$.status_reason", "must explain the status")
    if result.get("example_only") not in (None, True, False):
        v.error("$.example_only", "if present must be a boolean")

    main_result = result.get("main_result")
    if isinstance(main_result, dict):
        if not _nonempty_string(main_result.get("summary")):
            v.error("$.main_result.summary", "must answer the task or state why it cannot")
        if "key_assertions" in main_result and not isinstance(main_result["key_assertions"], list):
            v.error("$.main_result.key_assertions", "must be a list of assertion_id values")
    elif "main_result" in result:
        v.error("$.main_result", "must be an object")

    base = result_path.resolve().parent
    all_ids: set[str] = set()
    sources = result.get("sources")
    source_map: dict[str, dict[str, Any]] = {}
    snapshot_text: dict[str, str] = {}
    if isinstance(sources, list):
        stats["sources"] = len(sources)
        if not sources and status in {"success", "partial"}:
            v.error("$.sources", "successful/partial output needs at least one inspected source")
        for i, src in enumerate(sources):
            sp = f"$.sources[{i}]"
            if not isinstance(src, dict):
                v.error(sp, "must be an object")
                continue
            req = ["source_id", "title", "authors", "year", "venue", "version", "identifiers", "artifact", "snapshot", "license", "retrieved_at"]
            v.require_keys(src, req, sp)
            sid = src.get("source_id")
            if not _nonempty_string(sid):
                v.error(sp + ".source_id", "must be a non-empty string")
                continue
            if sid in source_map:
                v.error(sp + ".source_id", f"duplicate source_id {sid!r}")
                continue
            source_map[sid] = src
            all_ids.add(sid)
            if not _nonempty_string(src.get("title")):
                v.warn(sp + ".title", "missing/empty title; add a metadata_missing uncertainty")
            if not isinstance(src.get("authors"), list) or not src.get("authors"):
                v.warn(sp + ".authors", "missing/empty author list; add a metadata_missing uncertainty")
            if not (_is_int(src.get("year")) or src.get("year") is None):
                v.error(sp + ".year", "must be an integer or null")
            ids = src.get("identifiers")
            if not isinstance(ids, dict):
                v.error(sp + ".identifiers", "must be an object (may contain null values)")
            elif not any(value not in (None, "", [], {}) for value in ids.values()):
                v.warn(sp + ".identifiers", "no identifier recorded; add a metadata_missing uncertainty if central")
            art = src.get("artifact")
            if not isinstance(art, dict):
                v.error(sp + ".artifact", "must be an object with path and sha256")
            else:
                v.require_keys(art, ["path", "sha256"], sp + ".artifact")
                if not _nonempty_string(art.get("path")):
                    v.error(sp + ".artifact.path", "must identify the actual input artifact")
                elif _sha_hex(art.get("sha256")):
                    ap = _resolve(base, art["path"])
                    if ap.is_file():
                        actual = sha256_bytes(ap.read_bytes())
                        if actual != art["sha256"]:
                            v.error(sp + ".artifact.sha256", f"artifact hash mismatch; actual {actual}")
                    else:
                        v.warn(sp + ".artifact.path", "artifact not available at validation time; snapshot remains checkable")
                else:
                    v.error(sp + ".artifact.sha256", "must be a lowercase 64-hex SHA-256")
            snap = src.get("snapshot")
            if isinstance(snap, dict):
                v.require_keys(snap, ["path", "sha256"], sp + ".snapshot")
                if not _nonempty_string(snap.get("path")):
                    v.error(sp + ".snapshot.path", "must be a relative path to packaged text snapshot")
                elif not _sha_hex(snap.get("sha256")):
                    v.error(sp + ".snapshot.sha256", "must be a lowercase 64-hex SHA-256")
                else:
                    snp = _resolve(base, snap["path"])
                    if not snp.is_file():
                        v.error(sp + ".snapshot.path", f"snapshot not found relative to result.json: {snap['path']}")
                    else:
                        raw = snp.read_bytes()
                        actual = sha256_bytes(raw)
                        if actual != snap["sha256"]:
                            v.error(sp + ".snapshot.sha256", f"snapshot hash mismatch; actual {actual}")
                        try:
                            snapshot_text[sid] = raw.decode("utf-8")
                        except UnicodeDecodeError as exc:
                            v.error(sp + ".snapshot.path", f"not valid UTF-8: {exc}")
            elif "snapshot" in src:
                v.error(sp + ".snapshot", "must be an object")
    else:
        v.error("$.sources", "must be a list")

    assertions = result.get("assertions")
    evidence_ids: set[str] = set()
    support_counts: Counter[str] = Counter()
    confidence_counts: Counter[str] = Counter()
    if isinstance(assertions, list):
        stats["assertions"] = len(assertions)
        if not assertions and status == "success":
            v.warn("$.assertions", "status is success but there are no assertions")
        seen_texts: dict[str, str] = {}
        for i, a in enumerate(assertions):
            ap = f"$.assertions[{i}]"
            if not isinstance(a, dict):
                v.error(ap, "must be an object")
                continue
            req = ["assertion_id", "text", "claim_type", "subject", "predicate", "object", "polarity", "qualifiers", "attribution", "evidence", "source_ids", "confidence", "limitations"]
            v.require_keys(a, req, ap)
            aid = a.get("assertion_id")
            if not _nonempty_string(aid):
                v.error(ap + ".assertion_id", "must be a non-empty string")
            elif aid in all_ids:
                v.error(ap + ".assertion_id", f"duplicate global id {aid!r}")
            else:
                all_ids.add(aid)
            text = a.get("text")
            if not _nonempty_string(text):
                v.error(ap + ".text", "must be a non-empty assertion")
            else:
                if len(text) > 500:
                    v.warn(ap + ".text", "long assertion (>500 chars); re-check atomicity")
                if re.search(r"[.!?]\s+[A-Z][a-z]", text):
                    v.warn(ap + ".text", "possible multi-sentence assertion; split unless one truth-apt proposition")
                norm = re.sub(r"\W+", " ", text.casefold()).strip()
                if norm in seen_texts:
                    v.warn(ap + ".text", f"normalized text duplicates {seen_texts[norm]}")
                else:
                    seen_texts[norm] = str(aid)
            if a.get("claim_type") not in CLAIM_TYPES:
                v.error(ap + ".claim_type", f"must be one of {sorted(CLAIM_TYPES)}")
            if a.get("polarity") not in POLARITIES:
                v.error(ap + ".polarity", f"must be one of {sorted(POLARITIES)}")
            if a.get("attribution") not in ATTRIBUTIONS:
                v.error(ap + ".attribution", f"must be one of {sorted(ATTRIBUTIONS)}")
            for role in ("subject", "object"):
                ent = a.get(role)
                if not isinstance(ent, dict):
                    v.error(ap + "." + role, "must be an entity object")
                    continue
                v.require_keys(ent, ["name", "entity_type", "identifiers"], ap + "." + role)
                if not _nonempty_string(ent.get("name")):
                    v.error(ap + "." + role + ".name", "must be a non-empty string")
                if not _nonempty_string(ent.get("entity_type")):
                    v.error(ap + "." + role + ".entity_type", "must be a non-empty string")
                if not isinstance(ent.get("identifiers"), list):
                    v.error(ap + "." + role + ".identifiers", "must be a list (empty if the source reports none)")
            pred = a.get("predicate")
            if isinstance(pred, dict):
                v.require_keys(pred, ["text", "relation"], ap + ".predicate")
                if not _nonempty_string(pred.get("text")):
                    v.error(ap + ".predicate.text", "must preserve the source's relation wording")
                relation = pred.get("relation")
                allowed_rel, _ = _load_vocab(vocab_path)
                if not _nonempty_string(relation):
                    v.error(ap + ".predicate.relation", "must be a controlled relation id")
                elif allowed_rel and relation not in allowed_rel:
                    v.error(ap + ".predicate.relation", f"unknown relation {relation!r}; use 'other' plus predicate.text, never silently invent")
            elif "predicate" in a:
                v.error(ap + ".predicate", "must be an object")
            if not isinstance(a.get("qualifiers"), dict):
                v.error(ap + ".qualifiers", "must be an object, even when all values are null")
            conf = a.get("confidence")
            if isinstance(conf, dict):
                v.require_keys(conf, ["rating", "basis"], ap + ".confidence")
                if conf.get("rating") not in CONFIDENCE_RATINGS:
                    v.error(ap + ".confidence.rating", f"must be one of {sorted(CONFIDENCE_RATINGS)}")
                else:
                    confidence_counts[str(conf["rating"])] += 1
                if not _nonempty_string(conf.get("basis")):
                    v.error(ap + ".confidence.basis", "must give a claim-specific reason, not a probability")
            elif "confidence" in a:
                v.error(ap + ".confidence", "must be an object")
            if not isinstance(a.get("limitations"), list):
                v.error(ap + ".limitations", "must be a list (may be empty)")
            src_ids = a.get("source_ids")
            if not isinstance(src_ids, list) or not src_ids:
                v.error(ap + ".source_ids", "must be a non-empty list of source ids")
                src_ids = []
            for sid in src_ids:
                if sid not in source_map:
                    v.error(ap + ".source_ids", f"unknown source_id {sid!r}")
            evs = a.get("evidence")
            if not isinstance(evs, list) or not evs:
                v.error(ap + ".evidence", "must be a non-empty list; unsupported claims belong in not_supported_claims")
                evs = []
            direct_seen = False
            indirect_seen = False
            for j, ev in enumerate(evs):
                ep = f"{ap}.evidence[{j}]"
                if not isinstance(ev, dict):
                    v.error(ep, "must be an object")
                    continue
                req_e = ["evidence_id", "quote", "quote_sha256", "locator", "support", "rationale", "minimal_sufficient"]
                v.require_keys(ev, req_e, ep)
                eid = ev.get("evidence_id")
                if not _nonempty_string(eid):
                    v.error(ep + ".evidence_id", "must be a non-empty string")
                elif eid in evidence_ids:
                    v.error(ep + ".evidence_id", f"duplicate evidence_id {eid!r}")
                else:
                    evidence_ids.add(eid)
                quote = ev.get("quote")
                if not _nonempty_string(quote):
                    v.error(ep + ".quote", "must be a non-empty verbatim span")
                    continue
                if ev.get("quote_sha256") is None:
                    v.warn(
                        ep + ".quote_sha256",
                        "not recorded; quote integrity cannot be recomputed, but the exact quote is still required",
                    )
                elif ev.get("quote_sha256") != sha256_text(quote):
                    v.error(ep + ".quote_sha256", "does not equal SHA-256 of the UTF-8 quote")
                if "…" in quote or "..." in quote:
                    v.warn(ep + ".quote", "ellipsis present; only a contiguous verbatim span may be quoted")
                support = ev.get("support")
                if support not in SUPPORT_TYPES:
                    v.error(ep + ".support", f"must be one of {sorted(SUPPORT_TYPES)}")
                else:
                    support_counts[str(support)] += 1
                    direct_seen = direct_seen or support == "direct"
                    indirect_seen = indirect_seen or support == "indirect"
                if ev.get("minimal_sufficient") is not True:
                    v.warn(ep + ".minimal_sufficient", "must be true for usable evidence; explain non-minimal spans")
                if not _nonempty_string(ev.get("rationale")):
                    v.error(ep + ".rationale", "must explain how this quote warrants the assertion")
                loc = ev.get("locator")
                lp = ep + ".locator"
                if not isinstance(loc, dict):
                    v.error(lp, "must be an object with source and precise positions")
                    continue
                req_l = ["source_id", "artifact", "section", "paragraph", "sentence", "page", "page_label", "table", "figure", "char_start", "char_end", "line_start", "line_end"]
                for k in req_l:
                    if k not in loc:
                        v.error(lp + "." + k, "required locator field missing (use null when not reported, never guess)")
                sid = loc.get("source_id")
                if sid not in source_map:
                    v.error(lp + ".source_id", f"unknown source_id {sid!r}")
                    continue
                if sid not in src_ids:
                    v.error(lp + ".source_id", "must also be listed in the assertion's source_ids")
                src = source_map[sid]
                art = src.get("artifact") if isinstance(src.get("artifact"), dict) else {}
                if loc.get("artifact") != art.get("path"):
                    v.error(lp + ".artifact", "must exactly match the corresponding source artifact.path")
                if sid not in snapshot_text:
                    continue
                st = snapshot_text[sid]
                cs, ce = loc.get("char_start"), loc.get("char_end")
                ls, le = loc.get("line_start"), loc.get("line_end")
                numeric_anchors = [cs, ce, ls, le]
                if all(item is None for item in numeric_anchors):
                    # v1.1.0: exact human locator + quote may still be delivered
                    # when the helper cannot be run. This is weaker evidence and
                    # is therefore warning-visible; it is never silently "pass --strict".
                    v.warn(
                        lp,
                        "numeric span anchors not recorded; exact human locator remains, but slice/hash replay is unavailable",
                    )
                    continue
                if not all(_is_int(item) for item in numeric_anchors):
                    v.error(lp, "char_start/char_end/line_start/line_end must all be integers from locate or all null")
                    continue
                if not (0 <= cs < ce <= len(st)):
                    v.error(lp, f"invalid half-open code-point range [{cs},{ce}) for snapshot length {len(st)}")
                    continue
                if st[cs:ce] != quote:
                    v.error(lp, "snapshot[char_start:char_end] does not equal quote; binding is not verifiable")
                exp_ls = st.count("\n", 0, cs) + 1
                exp_le = st.count("\n", 0, ce - 1) + 1
                if ls != exp_ls or le != exp_le:
                    v.error(lp, f"line range mismatch; recompute with locate (expected {exp_ls}-{exp_le})")
                page = loc.get("page")
                if "\f" in st:
                    exp_page = st.count("\f", 0, cs) + 1
                    if page != exp_page:
                        v.error(lp + ".page", f"page mismatch for form-feed snapshot; expected {exp_page}")
                elif page is not None:
                    v.warn(lp + ".page", "snapshot has no page separators; page number cannot be mechanically verified")
            if evs and not direct_seen:
                v.warn(ap + ".evidence", "no direct evidence; label inference/limitations and lower confidence")
            if indirect_seen and isinstance(conf, dict) and conf.get("rating") == "high":
                v.warn(ap + ".confidence", "high confidence with only indirect evidence; re-check")
    else:
        v.error("$.assertions", "must be a list")

    for key in ("uncertainties", "not_supported_claims", "conflicts", "quality_checks", "change_log"):
        if key in result and not isinstance(result.get(key), list):
            v.error(f"$.{key}", "must be a list")

    uncertainties = result.get("uncertainties")
    if isinstance(uncertainties, list):
        stats["uncertainties"] = len(uncertainties)
        for i, u in enumerate(uncertainties):
            up = f"$.uncertainties[{i}]"
            if not isinstance(u, dict):
                v.error(up, "must be an object")
                continue
            v.require_keys(u, ["id", "type", "description", "affected_ids", "handling"], up)
            if u.get("type") not in UNCERTAINTY_TYPES:
                v.error(up + ".type", f"must be one of {sorted(UNCERTAINTY_TYPES)}")
            if not _nonempty_string(u.get("description")) or not _nonempty_string(u.get("handling")):
                v.error(up, "description and handling must be non-empty")
            if not isinstance(u.get("affected_ids"), list):
                v.error(up + ".affected_ids", "must be a list of ids (empty means global)")

    for key in ("not_supported_claims", "conflicts"):
        items = result.get(key)
        if isinstance(items, list):
            for i, item in enumerate(items):
                if not isinstance(item, dict):
                    v.error(f"$.{key}[{i}]", "must be an object")
    if isinstance(result.get("conflicts"), list):
        stats["conflicts"] = len(result["conflicts"])
    if isinstance(result.get("not_supported_claims"), list):
        stats["not_supported_claims"] = len(result["not_supported_claims"])
    if isinstance(result.get("scope"), dict):
        for k in ("requested_task", "included_sections", "excluded", "selection_rationale"):
            if k not in result["scope"]:
                v.error("$.scope." + k, "required field is missing")
    else:
        v.error("$.scope", "must be an object")
    if isinstance(result.get("quality_checks"), list):
        stats["quality_checks"] = len(result["quality_checks"])
        if status in {"success", "partial"} and not result["quality_checks"]:
            v.warn("$.quality_checks", "record the actual self-check results before delivery")
    if isinstance(result.get("change_log"), list) and not result["change_log"]:
        v.warn("$.change_log", "record at least the initial assembly/revision")

    if isinstance(main_result, dict) and isinstance(main_result.get("key_assertions"), list) and isinstance(assertions, list):
        known = {a.get("assertion_id") for a in assertions if isinstance(a, dict)}
        for aid in main_result["key_assertions"]:
            if aid not in known:
                v.error("$.main_result.key_assertions", f"unknown assertion_id {aid!r}")

    if isinstance(result.get("quality_checks"), list):
        for i, q in enumerate(result["quality_checks"]):
            if not isinstance(q, dict) or not _nonempty_string(q.get("check")) or not _nonempty_string(q.get("method")) or not _nonempty_string(q.get("result")):
                v.error(f"$.quality_checks[{i}]", "must contain non-empty check, method, result")

    stats.update(
        {
            "evidence": sum(support_counts.values()),
            "support": dict(sorted(support_counts.items())),
            "confidence": dict(sorted(confidence_counts.items())),
            "errors": len(v.errors),
            "warnings": len(v.warnings),
        }
    )
    if input_dir is not None:
        case_path = input_dir / "case.json"
        if case_path.is_file():
            try:
                case_obj = load_json(case_path)
                if isinstance(case_obj, dict):
                    for key in ("case_id", "id"):
                        if key in case_obj and str(case_obj[key]) != str(case_id):
                            v.error("$.case_id", f"does not match input case.json {key}={case_obj[key]!r}")
                    contract = case_obj.get("output_contract")
                    if isinstance(contract, dict):
                        for key in contract:
                            if key not in result:
                                v.error("$." + key, "missing original output_contract field at result.json root")
            except JsonReadError as exc:
                v.warn("$", f"could not compare case.json: {exc}")
        else:
            v.warn("$.case_id", "input_dir has no case.json; no cross-check performed")
    stats["errors"] = len(v.errors)
    stats["warnings"] = len(v.warnings)
    report["ok"] = not v.errors
    return report


def _read_quote(args: argparse.Namespace) -> str:
    if getattr(args, "quote_file", None):
        raw = Path(args.quote_file).read_text(encoding="utf-8-sig")
        return raw.rstrip("\r\n")
    if getattr(args, "quote", None) is not None:
        return args.quote
    if getattr(args, "stdin", False):
        return sys.stdin.read().rstrip("\r\n")
    raise RuntimeError("provide --quote, --quote-file, or --stdin")


def cmd_inventory(args: argparse.Namespace) -> int:
    rep = inventory(Path(args.input_dir), Path(args.out))
    emit({"ok": True, "out": str(Path(args.out).resolve()), "count": rep["count"], "files": rep["files"]})
    return 0


def cmd_snapshot(args: argparse.Namespace) -> int:
    rep = snapshot(Path(args.input) if args.input else None, Path(args.text_file) if args.text_file else None, Path(args.out))
    emit({"ok": True, **rep})
    return 0


def cmd_locate(args: argparse.Namespace) -> int:
    quote = _read_quote(args)
    rep = locate(Path(args.snapshot), quote)
    if args.occurrence is not None:
        if not 1 <= args.occurrence <= rep["count"]:
            rep["selected"] = None
            rep["error"] = "requested occurrence does not exist"
            emit(rep)
            return 1
        rep["selected"] = rep["occurrences"][args.occurrence - 1]
    emit(rep)
    return 0 if rep["found"] else 1


def cmd_validate(args: argparse.Namespace) -> int:
    rep = validate_result(Path(args.result), Path(args.input_dir) if args.input_dir else None, Path(args.vocab) if args.vocab else None)
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    emit(rep)
    if not rep["ok"]:
        return 1
    if args.strict and rep["warnings"]:
        return 1
    return 0


def cmd_version(_: argparse.Namespace) -> int:
    emit({"skill": SKILL_NAME, "version": VERSION, "schema_version": SCHEMA_VERSION, "python": sys.version.split()[0]})
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"{SKILL_NAME} {VERSION}")
    sub = p.add_subparsers(dest="command", required=True)
    x = sub.add_parser("version", help="print helper/schema version")
    x.set_defaults(func=cmd_version)
    x = sub.add_parser("inventory", help="list and SHA-256 every input file")
    x.add_argument("--input-dir", required=True)
    x.add_argument("--out", required=True)
    x.set_defaults(func=cmd_inventory)
    x = sub.add_parser("snapshot", help="make a canonical UTF-8 text snapshot")
    x.add_argument("--input", help="text or PDF artifact")
    x.add_argument("--text-file", help="already-extracted UTF-8 text")
    x.add_argument("--out", required=True)
    x.set_defaults(func=cmd_snapshot)
    x = sub.add_parser("locate", help="find an exact quote and return codepoint offsets/lines/page")
    x.add_argument("--snapshot", required=True)
    x.add_argument("--quote", help="literal quote text")
    x.add_argument("--quote-file", help="UTF-8 file containing only the literal quote")
    x.add_argument("--stdin", action="store_true", help="read literal quote from stdin")
    x.add_argument("--occurrence", type=int, help="1-based occurrence to select")
    x.set_defaults(func=cmd_locate)
    x = sub.add_parser("validate", help="mechanically validate result.json and all evidence bindings")
    x.add_argument("--result", required=True)
    x.add_argument("--input-dir", help="optional /input directory for case_id/output_contract cross-checks")
    x.add_argument("--vocab", help="optional controlled relation vocabulary JSON")
    x.add_argument("--json-out", help="also write the validation report here")
    x.add_argument("--strict", action="store_true", help="nonzero exit if any warnings remain")
    x.set_defaults(func=cmd_validate)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, RuntimeError, JsonReadError) as exc:
        emit({"ok": False, "exception": type(exc).__name__, "message": str(exc)}, stream=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
