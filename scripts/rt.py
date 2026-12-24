#!/usr/bin/env python3
"""rt.py 1.2.0 — evidence-grounded research translation workflow (stdlib only).

This is a working aid for a translation agent, not a machine translator.
Subcommands:
  prepare  extract stable, anchor-bearing source units from TXT/MD/PDF
  terms    propose candidate glossary terms (curation is required)
  batches  build bounded, context-aware translation briefs
  record   merge marked-up translations from one answer file into state
  check    run deterministic coverage, terminology and preservation checks
  publish  assemble result.json, bilingual Markdown and audit artifacts

Only Python 3.9+ is required for text inputs. PDF input additionally uses an
already-installed PyMuPDF (fitz) or pypdf; no package is installed at runtime.
"""
from __future__ import annotations

import argparse
import collections
import datetime as _dt
import hashlib
import json
import os
import re
import sys
import unicodedata
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

VERSION = "1.2.0"
SCHEMA_SOURCE = "rgt.source_map/v1"
SCHEMA_GLOSSARY = "rgt.glossary/v1"
SCHEMA_QA = "rgt.qa/v1"
SCHEMA_RESULT = "rgt.result/v1"
MARKER_RE = re.compile(r"^\s*@@UNIT\s+([^\s@]+)@@\s*$")


class RTError(Exception):
    """Expected, actionable workflow error."""


def utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise RTError(f"找不到文件: {path}") from exc
    except json.JSONDecodeError as exc:
        raise RTError(f"JSON 解析失败: {path}: {exc}") from exc


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def compact(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def emit(obj: Any) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def load_source(path: Path) -> Dict[str, Any]:
    obj = read_json(path)
    if not isinstance(obj, dict) or not isinstance(obj.get("units"), list):
        raise RTError(f"source_map 格式无效: {path}")
    seen = set()
    for u in obj["units"]:
        if not isinstance(u, dict) or not u.get("unit_id") or not isinstance(u.get("text"), str):
            raise RTError("source_map 含有缺少 unit_id/text 的单元")
        if u["unit_id"] in seen:
            raise RTError(f"source_map unit_id 重复: {u['unit_id']}")
        seen.add(u["unit_id"])
    return obj


def source_texts(source: Dict[str, Any]) -> Dict[str, str]:
    return {u["unit_id"]: u["text"] for u in source["units"]}


# ---------------------------------------------------------------------------
# prepare: extraction and stable anchors
# ---------------------------------------------------------------------------

BULLET_RE = re.compile(r"^\s*(?:[-+*]|\d+[.)])\s+(.+)$")
HEADING_RE = re.compile(r"^\s*(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$")
HR_RE = re.compile(r"^\s{0,3}(?:-{3,}|\*{3,}|_{3,})\s*$")
REF_HEADING_RE = re.compile(r"^(?:\d+(?:\.\d+)*\.?\s*)?(?:references?|bibliography|literature cited|参考文献|參考文獻)\s*[.:]?\s*$", re.I)


def _clean_inline_lines(lines: Sequence[str]) -> str:
    parts = [re.sub(r"[ \t]+", " ", line.strip()) for line in lines if line.strip()]
    return re.sub(r"[ \t]+", " ", " ".join(parts)).strip()


def _make_unit(uid_no: int, text: str, kind: str, page: int, section: Optional[str],
               paragraph: int, **extra: Any) -> Dict[str, Any]:
    anchor: Dict[str, Any] = {"page": page, "paragraph": paragraph, "section": section}
    line_start = extra.pop("line_start", None)
    line_end = extra.pop("line_end", None)
    if line_start is not None:
        anchor["line_start"] = line_start
    if line_end is not None:
        anchor["line_end"] = line_end
    anchor.update(extra)
    return {"unit_id": f"U{uid_no:04d}", "order": uid_no, "kind": kind, "text": text, "anchor": anchor}


def _stats(units: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    text = "\n".join(u["text"] for u in units)
    words = len(re.findall(r"\b[\w'-]+\b", text, flags=re.UNICODE))
    pages = [u.get("anchor", {}).get("page") for u in units if isinstance(u.get("anchor", {}).get("page"), int)]
    return {"units": len(units), "words": words, "characters": len(text), "pages": max(pages) if pages else 0}


def _parser_warnings(units: Sequence[Dict[str, Any]]) -> List[str]:
    warnings: List[str] = []
    if not units:
        return ["没有提取到任何非空单元；请检查输入、文字层或抽取方式。"]
    texts = [u["text"] for u in units]
    if len(set(texts)) < len(texts):
        warnings.append("存在文本完全相同的单元；请核对原文是否确有重复，勿擅自删除。")
    short_fragment = sum(1 for t in texts if len(t) < 25)
    if short_fragment > max(8, len(units) // 2):
        warnings.append("较多单元很短，可能是排版造成的断行；请对照原文/版面确认分段，必要时改用版式抽取结果。")
    joined = "\n".join(texts)
    if "\ufffd" in joined or "\x00" in joined:
        warnings.append("文本含替换字符或空字符，可能抽取/编码受损。")
    return warnings


def _parse_paged_text(raw: str, fmt: str, source_name: str) -> Tuple[List[Dict[str, Any]], List[str]]:
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    # Form feed is the conventional page separator produced by PDF text tools.
    text = text.replace("\f", "\n\f\n")
    lines = text.split("\n")
    units: List[Dict[str, Any]] = []
    warnings: List[str] = []
    page = 1
    section: Optional[str] = None
    in_refs = False
    para_lines: List[str] = []
    para_meta: Dict[str, Any] = {}
    in_fence = False
    fence_marker = ""
    code_lines: List[str] = []
    code_start = 0
    in_math = False
    math_lines: List[str] = []
    math_start = 0
    last_table_line = -10

    def push(content: str, kind: str, pg: int, start: int, end: int, **extra: Any) -> None:
        nonlocal section, in_refs
        content = content.strip("\n")
        if not content.strip():
            return
        if kind == "heading":
            section = content.strip()
            in_refs = bool(REF_HEADING_RE.match(section))
        elif kind not in {"title"} and in_refs:
            kind = "reference"
        units.append(_make_unit(len(units) + 1, content.strip(), kind, pg, section, len(units) + 1,
                                line_start=start + 1, line_end=end + 1, **extra))

    def flush(end_index: int) -> None:
        nonlocal para_lines, para_meta
        if not para_lines:
            return
        content = _clean_inline_lines(para_lines)
        kind = para_meta.get("kind", "body")
        if kind != "list_item" and kind != "table_row":
            content = content.strip()
        push(content, kind, para_meta.get("page", page), para_meta.get("start", 0), end_index,
             **({"bullet": True} if kind == "list_item" else {}))
        para_lines = []
        para_meta = {}

    for i, original in enumerate(lines):
        if original == "\f":
            flush(i - 1)
            page += 1
            last_table_line = -10
            continue
        line = original
        stripped = line.strip()
        if in_fence:
            if FENCE_RE.match(line):
                mark = FENCE_RE.match(line).group(1)  # type: ignore[union-attr]
                if mark[0] == fence_marker[0] and len(mark) >= len(fence_marker):
                    ended_page = page
                    push("\n".join(code_lines), "code", ended_page, code_start, i)
                    in_fence = False
                    code_lines = []
                else:
                    code_lines.append(line.rstrip())
            else:
                code_lines.append(line.rstrip())
            continue
        if in_math:
            if stripped == "$$":
                push("$$\n" + "\n".join(math_lines) + "\n$$", "formula", page, math_start, i)
                in_math = False
                math_lines = []
            else:
                math_lines.append(line.rstrip())
            continue
        if not stripped:
            flush(i - 1)
            continue
        fm = FENCE_RE.match(line)
        if fm:
            flush(i - 1)
            in_fence = True
            fence_marker = fm.group(1)
            code_lines = []
            code_start = i
            continue
        hm = HEADING_RE.match(line)
        if hm:
            flush(i - 1)
            heading_text = hm.group(2).strip()
            kind = "title" if not units and len(hm.group(1)) == 1 else "heading"
            push(heading_text, kind, page, i, i, heading_level=len(hm.group(1)))
            continue
        if stripped == "$$":
            flush(i - 1)
            in_math = True
            math_lines = []
            math_start = i
            continue
        if stripped.startswith("$$") and stripped.endswith("$$") and stripped.count("$$") >= 2 and len(stripped) > 4:
            flush(i - 1)
            push(stripped, "formula", page, i, i)
            continue
        if stripped.startswith("|") and stripped.endswith("|") and stripped.count("|") >= 2:
            flush(i - 1)
            if TABLE_SEP_RE.match(stripped):
                last_table_line = i
                continue
            kind = "table_row" if last_table_line == i - 1 else "table_header"
            push(stripped, kind, page, i, i)
            last_table_line = i
            continue
        if HR_RE.match(line):
            flush(i - 1)
            continue
        bm = BULLET_RE.match(line)
        if bm:
            flush(i - 1)
            para_meta = {"kind": "list_item", "page": page, "start": i}
            para_lines = [bm.group(1).strip()]
            continue
        if not para_lines:
            para_meta = {"kind": "body", "page": page, "start": i}
        para_lines.append(line)
    if in_fence:
        warnings.append("代码围栏未闭合；已把余下文本作为代码单元保留。")
        push("\n".join(code_lines), "code", page, code_start, len(lines) - 1)
    if in_math:
        warnings.append("块公式 $$ 未闭合；已把余下文本作为公式单元保留。")
        push("$$\n" + "\n".join(math_lines), "formula", page, math_start, len(lines) - 1)
    flush(len(lines) - 1)
    return units, warnings


def _pdf_page_blocks_pypdf(path: Path) -> Tuple[List[Tuple[int, str]], List[str], int]:
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception as exc:  # pragma: no cover - environment-dependent
        raise RTError("PDF 抽取需要当前 Python 已安装 PyMuPDF 或 pypdf；也可先用运行环境的版式抽取工具转为带分页符的文本再运行 prepare。") from exc
    reader = PdfReader(str(path))
    blocks: List[Tuple[int, str]] = []
    warnings: List[str] = []
    for num, pg in enumerate(reader.pages, 1):
        try:
            page_text = pg.extract_text(extraction_mode="layout")
        except TypeError:  # older pypdf
            page_text = pg.extract_text()
        except Exception as exc:
            warnings.append(f"第 {num} 页抽取失败: {exc}")
            continue
        if not page_text or not page_text.strip():
            warnings.append(f"第 {num} 页没有可用文字层；扫描页需 OCR，不能把空白当作无内容。")
            continue
        pieces = re.split(r"\n\s*\n+", page_text.replace("\r\n", "\n").replace("\r", "\n"))
        for piece in pieces:
            cleaned = _clean_inline_lines(piece.split("\n"))
            if cleaned:
                blocks.append((num, cleaned))
    return blocks, warnings, len(reader.pages)


def _pdf_page_blocks_fitz(path: Path) -> Tuple[List[Tuple[int, str]], List[str], int]:
    import fitz  # type: ignore
    doc = fitz.open(str(path))
    blocks: List[Tuple[int, str]] = []
    warnings: List[str] = []
    try:
        for num, pg in enumerate(doc, 1):
            raw_blocks = pg.get_text("blocks", sort=True)
            count = 0
            for b in raw_blocks:
                if len(b) >= 7 and b[6] != 0:
                    continue
                txt = str(b[4]).strip() if len(b) >= 5 else ""
                if not txt:
                    continue
                # A layout block can contain more than one paragraph.
                for piece in re.split(r"\n\s*\n+", txt.replace("\r\n", "\n").replace("\r", "\n")):
                    cleaned = _clean_inline_lines(piece.split("\n"))
                    if cleaned:
                        blocks.append((num, cleaned))
                        count += 1
            if count == 0:
                warnings.append(f"第 {num} 页没有可用文字层；扫描页需 OCR，不能把空白当作无内容。")
        page_count = len(doc)
    finally:
        doc.close()
    return blocks, warnings, page_count


def _extract_pdf(path: Path) -> Tuple[List[Dict[str, Any]], List[str], str, int]:
    fitz_error = ""
    try:
        blocks, warnings, page_count = _pdf_page_blocks_fitz(path)
        method = "PyMuPDF get_text(blocks, sort=True)"
    except ImportError:
        try:
            blocks, warnings, page_count = _pdf_page_blocks_pypdf(path)
            method = "pypdf extract_text(layout) + blank-line paragraphs"
        except RTError:
            raise
    except Exception as exc:
        fitz_error = str(exc)
        try:
            blocks, warnings, page_count = _pdf_page_blocks_pypdf(path)
            method = f"pypdf fallback after PyMuPDF error: {exc}"
        except RTError:
            raise
    units: List[Dict[str, Any]] = []
    section: Optional[str] = None
    in_refs = False
    for num, text in blocks:
        kind = "body"
        clean = text.strip()
        if REF_HEADING_RE.match(clean):
            kind = "heading"
            section = clean
            in_refs = True
        elif in_refs:
            kind = "reference"
        elif not units and len(clean) <= 400:
            kind = "title"
        elif len(clean) <= 140 and not clean.endswith((".", "。", "?", "？", "!", "！")) and len(clean.split()) <= 18:
            kind = "heading"
            section = clean
        elif re.match(r"(?i)^(?:fig(?:ure)?\.?|table|extended data (?:fig(?:ure)?|table))\s*[A-Z]?\d+", clean):
            kind = "table_caption" if re.match(r"(?i)^table", clean) else "caption"
        elif clean.startswith("$$") and clean.endswith("$$"):
            kind = "formula"
        units.append(_make_unit(len(units) + 1, clean, kind, num, section, len(units) + 1))
    if fitz_error:
        warnings.append(f"PyMuPDF 抽取异常，已回退 pypdf: {fitz_error}")
    warnings.append("PDF 文字层由脚本抽取；双栏/图表/公式可能错序，正式使用前必须按页对照版面或运行环境提供的版式抽取工具。")
    return units, warnings, method, page_count


def cmd_prepare(args: argparse.Namespace) -> int:
    src = Path(args.input).expanduser().resolve()
    if not src.is_file():
        raise RTError(f"输入文件不存在: {src}")
    out_dir = Path(args.out_dir).resolve()
    fmt = args.format
    if fmt == "auto":
        ext = src.suffix.lower()
        if ext == ".pdf":
            fmt = "pdf"
        elif ext in {".md", ".markdown"}:
            fmt = "markdown"
        elif ext in {".txt", ".text", ""}:
            fmt = "text"
        else:
            raise RTError(f"无法从扩展名判断格式: {src.suffix}；请用 --format text|markdown|pdf 指定")
    warnings: List[str] = []
    page_count = None
    if fmt == "pdf":
        units, warnings, method, page_count = _extract_pdf(src)
    else:
        raw = src.read_text(encoding="utf-8-sig")
        units, warnings = _parse_paged_text(raw, fmt, src.name)
        method = f"built-in {fmt} block parser"
    warnings = warnings + _parser_warnings(units)
    stats = _stats(units)
    if page_count is None:
        page_count = stats["pages"]
    digest = hashlib.sha256(("\n".join(u["text"] for u in units)).encode("utf-8")).hexdigest()[:12]
    title = next((u["text"] for u in units if u["kind"] == "title"), None)
    source = {
        "schema_version": SCHEMA_SOURCE,
        "document_id": f"doc-{digest}",
        "title": title,
        "source_path": str(src),
        "source_format": fmt,
        "source_language": args.source_language,
        "target_language": args.target_language,
        "created_at": utc_now(),
        "extraction": {"tool": f"rt.py {VERSION} prepare", "method": method,
                       "page_count": page_count, "warnings": warnings,
                       "note": "文本与结构只来自实际输入；本工具不翻译、不补写。"},
        "stats": stats,
        "units": units,
    }
    out = out_dir / "source_map.json"
    write_json(out, source)
    emit({"status": "prepared" if units else "empty", "source_map": str(out), "stats": stats,
          "warnings": warnings, "next": "阅读 source_map.json 核对范围/分段，再用 rt.py terms 准备术语候选。"})
    return 0 if units else 2


# ---------------------------------------------------------------------------
# terms: candidate extraction only (no automatic translation)
# ---------------------------------------------------------------------------

EN_STOP = set("""a an the of in on for to and or but with by from as at is are was were be been being that this these those it its their our we they which who whom whose than then into within between among through during after before under over about also can could may might will would should not no nor more most less least such using used use study studies result results method methods data show shows showed shown suggest suggests suggested significant significantly however therefore compared respectively here there has have had do does did both each other others same further furthermore moreover thus while whereas because if when where what how one two three many much several some any all only very well more most new novel high higher low lower increase increased increases decrease decreased decreases observed observation reported report present presents presented found find""".split())
STOP_FOR_EDGE = EN_STOP | {"of", "in", "on", "for", "to", "and", "or", "the", "a", "an", "with", "by", "from", "as", "at", "that", "this", "these", "those", "is", "are", "was", "were", "be", "been", "its", "their", "our", "we", "they", "which", "who", "than", "then", "not", "no", "more", "most", "such", "using", "used"}
ARTICLE_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9-]*(?:\s+[A-Za-z][A-Za-z0-9-]*){0,5})\s*\(([A-Z][A-Z0-9-]{1,9})\)")
TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[-’'][A-Za-z0-9]+)*")


def _suggest_terms(source: Dict[str, Any], limit: int) -> List[Dict[str, Any]]:
    units = source["units"]
    norm_surface: Dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    rows: List[Tuple[str, str, List[int]]] = []
    for idx, u in enumerate(units):
        text = u["text"]
        for m in ARTICLE_RE.finditer(text):
            full = m.group(1).strip()
            full_words = full.split()
            while full_words and full_words[0].lower() in STOP_FOR_EDGE:
                full_words.pop(0)
            while full_words and full_words[-1].lower() in STOP_FOR_EDGE:
                full_words.pop()
            if len(full_words) >= 2:
                rows.append((" ".join(full_words), "long", [idx]))
            rows.append((m.group(2), "acro", [idx]))
        # n-grams inside each sentence-like segment
        for sent in re.split(r"[.!?;:()\[\]{}]", text):
            toks = [m.group(0) for m in TOKEN_RE.finditer(sent)]
            for n in range(1, 5):
                for j in range(0, max(0, len(toks) - n + 1)):
                    gram = toks[j:j + n]
                    kept = list(gram)
                    lo = [g.lower() for g in kept]
                    while lo and lo[0] in STOP_FOR_EDGE:
                        lo.pop(0)
                        kept.pop(0)
                    while lo and lo[-1] in STOP_FOR_EDGE:
                        lo.pop()
                        kept.pop()
                    if not lo:
                        continue
                    if n == 1:
                        w = lo[0]
                        if len(w) < 5 or w in EN_STOP or any(ch.isdigit() for ch in w):
                            continue
                    else:
                        if len(" ".join(lo)) < 7 or all(w in EN_STOP for w in lo):
                            continue
                    surface = " ".join(kept)
                    key = " ".join(lo).lower()
                    norm_surface[key][surface] += 1
                    rows.append((surface, "ngram", [idx]))
    stats: Dict[str, Dict[str, Any]] = {}
    for surface, kind, idxs in rows:
        key = re.sub(r"\s+", " ", surface.strip().lower())
        # Find the canonical key in norm_surface when available.
        entry = stats.setdefault(key, {"count": 0, "kinds": set(), "units": set(), "surfaces": collections.Counter(), "raw_kind": kind})
        entry["count"] += 1
        entry["kinds"].add(kind)
        entry["units"].update(idxs)
        entry["surfaces"][surface] += 1
    heading_words: collections.Counter = collections.Counter()
    heading_units = {u["unit_id"] for u in units if u["kind"] in {"title", "heading"}}
    for u in units:
        if u["kind"] in {"title", "heading"}:
            for m in TOKEN_RE.finditer(u["text"]):
                w = m.group(0).lower()
                if len(w) >= 4:
                    heading_words[w] += 1
    title_bonus_units = {u["unit_id"] for u in units if u["kind"] in {"title", "heading", "caption", "table_caption"}}
    scored: List[Tuple[float, str, Dict[str, Any]]] = []
    title_key = (source.get("title") or "").lower()
    for key, entry in stats.items():
        words = key.split()
        if not words:
            continue
        # Drop pure numeric tokens and tokens that got reduced to stop words.
        if any(w in STOP_FOR_EDGE for w in words) or all(w in EN_STOP for w in words):
            continue
        count = len(entry["units"])  # document frequency, not raw occurrence count
        if len(words) > 1 and count < 2:
            continue
        if len(words) == 1 and count < 2:
            continue
        if len(words) == 1 and len(words[0]) < 5:
            continue
        if len(words) == 1 and entry["kinds"] == {"ngram"} and entry["count"] < 2:
            continue
        relevant_units = [units[i] for i in sorted(entry["units"])]
        heading_hit = any(u["unit_id"] in heading_units for u in relevant_units)
        title_hit = any(u["unit_id"] in title_bonus_units for u in relevant_units) or (key in title_key)
        score = float(count) * (1.0 + 0.3 * (len(words) - 1)) * min(12.0, len(key) / max(1, len(words)))
        if heading_hit:
            score *= 1.35
        if title_hit:
            score *= 1.15
        if "acro" in entry["kinds"]:
            score *= 1.4
        # Prefer the most common surface spelling, with acronym case preserved.
        display = entry["surfaces"].most_common(1)[0][0]
        if re.fullmatch(r"[A-Z][A-Z0-9-]+", display):
            key_display = display
        elif any(c.isupper() for c in display):
            key_display = display
        else:
            key_display = key
        ev = []
        for i in sorted(entry["units"])[:4]:
            u = units[i]
            ev.append({"unit_id": u["unit_id"], "anchor": dict(u["anchor"])})
        scored.append((score, key_display, {"source_term": key_display, "kind": "candidate_acronym_or_phrase", "document_frequency": count, "evidence": ev, "note": "algorithmic candidate only; verify it is a domain term"}))
    scored.sort(key=lambda x: (-x[0], x[1].lower()))
    out = []
    for k, (_, _, item) in enumerate(scored[:limit], 1):
        item["term_id"] = f"T{k:03d}"
        out.append(item)
    return out


def cmd_terms(args: argparse.Namespace) -> int:
    source = load_source(Path(args.source).resolve())
    candidates = _suggest_terms(source, args.limit)
    draft = {
        "schema_version": SCHEMA_GLOSSARY,
        "document_id": source.get("document_id"),
        "source_language": source.get("source_language"),
        "target_language": source.get("target_language", "zh-CN"),
        "status": "draft_requires_curation",
        "instructions": "这些只是重复片段候选，不是已确认术语，更不是译文。请增删并填写 target_term；仅将确认要强制执行的条目标为 locked。status=proposed 的条目不参与强制检查。",
        "terms": [{
            "term_id": c["term_id"], "source_term": c["source_term"], "source_variants": [], "target_term": "",
            "allowed_targets": [], "forbidden_targets": [], "match_case": False, "enforcement": "strict",
            "status": "proposed", "evidence": c["evidence"],
            "note": "候选，需核对领域含义后填写译名并锁定",
        } for c in candidates],
    }
    out = Path(args.out).resolve()
    write_json(out, draft)
    emit({"status": "draft_only", "out": str(out), "candidate_count": len(candidates),
          "top_candidates": [{"term_id": c["term_id"], "source_term": c["source_term"], "document_frequency": c["document_frequency"]} for c in candidates[:args.limit]],
          "next": "逐条核对候选，补齐真正的领域术语并填写 target_term；不要把所有重复词都锁定。"})
    return 0


# ---------------------------------------------------------------------------
# glossary / translations / matching helpers
# ---------------------------------------------------------------------------

def load_glossary(path: Path) -> Dict[str, Any]:
    g = read_json(path)
    if not isinstance(g, dict) or not isinstance(g.get("terms"), list):
        raise RTError(f"glossary 格式无效: {path}")
    ids = set()
    for t in g["terms"]:
        if not isinstance(t, dict) or not t.get("term_id") or not t.get("source_term"):
            raise RTError("glossary 条目需要 term_id 与 source_term")
        if t["term_id"] in ids:
            raise RTError(f"term_id 重复: {t['term_id']}")
        ids.add(t["term_id"])
        for fld in ("source_variants", "allowed_targets", "forbidden_targets"):
            if t.get(fld) is not None and not isinstance(t.get(fld), list):
                raise RTError(f"{t['term_id']}.{fld} 必须是字符串列表")
    return g


def _term_regex(term: Dict[str, Any], strings: Optional[Sequence[str]] = None) -> Optional[re.Pattern]:
    variants = list(strings) if strings is not None else [term["source_term"]] + list(term.get("source_variants") or [])
    variants = [v.strip() for v in variants if isinstance(v, str) and v.strip()]
    if not variants:
        return None
    parts = []
    for v in variants:
        m = re.match(r"^(.*?)([A-Za-z]+)$", v)
        forms = {v}
        if m:
            prefix, word = m.group(1), m.group(2)
            low = word.lower()
            forms.update(prefix + x for x in (word + "s", word + "es"))
            if len(low) > 1 and low.endswith("y") and low[-2] not in "aeiou":
                forms.add(prefix + word[:-1] + "ies")
            if low.endswith("sis") or low.endswith("xis"):
                forms.add(prefix + word[:-2] + "es")
            if low.endswith(("ium", "eum")):
                forms.add(prefix + word[:-2] + "a")
            if low.endswith(("on", "um")) and len(word) > 3:
                forms.add(prefix + word[:-2] + "a")
            if low.endswith("us") and len(word) > 3:
                forms.add(prefix + word[:-2] + "i")
        escaped_forms = [re.escape(f).replace(r"\ ", r"\s+") for f in sorted(forms, key=len, reverse=True)]
        parts.append("(?:" + "|".join(escaped_forms) + ")")
    flags = 0 if term.get("match_case") else re.IGNORECASE
    try:
        return re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(parts) + r")(?![A-Za-z0-9])", flags)
    except re.error as exc:
        raise RTError(f"术语 {term.get('term_id')} 无法生成匹配式: {exc}") from exc


def _locked_terms(g: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [t for t in g["terms"] if str(t.get("status", "")).lower() == "locked"]


def _term_hits(text: str, term: Dict[str, Any]) -> int:
    rx = _term_regex(term)
    return len(rx.findall(text)) if rx else 0


def _has_any(text: str, values: Iterable[str]) -> Optional[str]:
    for v in values:
        if isinstance(v, str) and v and v in text:
            return v
    return None


def _rendering_count(text: str, preferred: str, allowed: Iterable[str]) -> int:
    """Count non-overlapping locked renderings (longest first)."""
    remaining = text
    total = 0
    for form in sorted({preferred, *[a for a in allowed if isinstance(a, str) and a]}, key=len, reverse=True):
        if not form:
            continue
        n = remaining.count(form)
        total += n
        remaining = remaining.replace(form, "\x00")
    return total


def _target_term_occurrences(text: str, term: Dict[str, Any]) -> int:
    """Count explicit preferred/allowed renderings plus retained Latin acronym variants.

    A standard acronym such as WWTP/WWTPs next to or instead of the Chinese full
    name is an explicit term realization, not a pronoun omission.
    """
    preferred = str(term.get("target_term") or "")
    allowed = [a for a in (term.get("allowed_targets") or []) if isinstance(a, str) and a]
    remaining = text
    total = 0
    for form in sorted({preferred, *allowed}, key=len, reverse=True):
        if not form:
            continue
        total += remaining.count(form)
        remaining = remaining.replace(form, "\x00")
    acronyms = set()
    for v in term.get("source_variants") or []:
        if not isinstance(v, str) or len(v) < 2:
            continue
        base = v[:-1] if v.endswith("s") else v
        if re.fullmatch(r"[A-Z][A-Z0-9-]+", base):
            acronyms.add(base)
    for base in sorted(acronyms, key=len, reverse=True):
        rx = re.compile(r"(?<![A-Za-z])" + re.escape(base) + r"(?:s|es)?(?![A-Za-z])")
        found = rx.findall(remaining)
        total += len(found)
        remaining = rx.sub("\x00", remaining)
    return total


def read_translations(path: Path) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    records: Dict[str, Dict[str, Any]] = {}
    order: List[str] = []
    if not path.exists():
        return records, order
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise RTError(f"translations 第 {n} 行 JSON 无效: {exc}") from exc
        if not isinstance(obj, dict) or not isinstance(obj.get("unit_id"), str):
            raise RTError(f"translations 第 {n} 行必须有 unit_id")
        text = obj.get("target_text")
        if text is None:
            text = obj.get("text")
        if not isinstance(text, str):
            text = ""
        status = obj.get("status", "translated")
        rec = dict(obj)
        rec["unit_id"] = obj["unit_id"]
        rec["target_text"] = text
        rec["status"] = status
        if rec["unit_id"] not in records:
            order.append(rec["unit_id"])
        records[rec["unit_id"]] = rec
    return records, order


def write_translations(path: Path, records: Dict[str, Dict[str, Any]], order: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    seen = set()
    lines = []
    for uid in order:
        if uid in records and uid not in seen:
            lines.append(compact(records[uid]))
            seen.add(uid)
    for uid, rec in records.items():
        if uid not in seen:
            lines.append(compact(rec))
            seen.add(uid)
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# batches: bounded translation briefs
# ---------------------------------------------------------------------------

def _code_fence(text: str) -> str:
    longest = max([len(m.group(0)) for m in re.finditer(r"`+", text)] + [0])
    return "`" * max(3, longest + 1)


def _md_inline(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def cmd_batches(args: argparse.Namespace) -> int:
    source = load_source(Path(args.source).resolve())
    glossary = load_glossary(Path(args.glossary).resolve())
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "answers").mkdir(parents=True, exist_ok=True)
    locked = [t for t in _locked_terms(glossary) if isinstance(t.get("target_term"), str) and t["target_term"].strip()]
    units = source["units"]
    groups: List[List[Dict[str, Any]]] = []
    cur: List[Dict[str, Any]] = []
    cur_chars = 0
    for u in units:
        n = len(u["text"])
        if cur and (len(cur) >= args.max_units or cur_chars + n > args.max_source_chars):
            groups.append(cur)
            cur = []
            cur_chars = 0
        cur.append(u)
        cur_chars += n
    if cur:
        groups.append(cur)
    index = {"schema_version": "rgt.batches/v1", "created_at": utc_now(), "source_document_id": source.get("document_id"),
             "max_units": args.max_units, "max_source_chars": args.max_source_chars, "batches": []}
    for num, group in enumerate(groups, 1):
        bid = f"batch_{num:04d}"
        ids = [u["unit_id"] for u in group]
        start_i = next(i for i, u in enumerate(units) if u["unit_id"] == ids[0])
        end_i = start_i + len(group) - 1
        brief: List[str] = []
        brief.append(f"# 翻译批次 {num:04d} / {len(groups):04d}\n")
        brief.append("> 本文件是 `rt.py batches` 生成的工作提示，不是译文或正式结果。只翻译下面“待译单元”；不要替平台编造案例或分数。\n")
        brief.append(f"- 文档：{source.get('document_id')}；源语言：{source.get('source_language')}；目标语言：{source.get('target_language', 'zh-CN')}")
        brief.append(f"- 本批 {len(group)} 个单元：{ids[0]} … {ids[-1]}（源文字符 {sum(len(u['text']) for u in group)}）")
        brief.append(f"- 建议答案文件：`{out_dir / 'answers' / (bid + '.md')}`（用 `rt.py record --answer ...` 合并）\n")
        if start_i > 0:
            prev = units[start_i - 1]
            tail = prev["text"] if len(prev["text"]) <= 1200 else "…" + prev["text"][-1200:]
            brief.append(f"## 前文边界（仅供承接上下文，不要在本批重复翻译）\n\n{prev['unit_id']} · {prev['kind']} · p.{prev['anchor'].get('page')}\n\n{tail}\n")
        if end_i < len(units) - 1:
            nxt = units[end_i + 1]
            head = nxt["text"] if len(nxt["text"]) <= 1200 else nxt["text"][:1200] + "…"
            brief.append(f"## 后文边界（仅供承接上下文，不要在本批提前翻译）\n\n{nxt['unit_id']} · {nxt['kind']} · p.{nxt['anchor'].get('page')}\n\n{head}\n")
        brief.append("## 已锁定术语（全篇强制）\n")
        if locked:
            brief.append("| ID | 原文术语/变体 | 必须采用的译名 | 其他允许形式 |")
            brief.append("|---|---|---|---|")
            for t in locked:
                variants = "；".join([t["source_term"]] + list(t.get("source_variants") or []))
                allowed = "；".join(t.get("allowed_targets") or []) or "—"
                brief.append(f"| {t['term_id']} | {_md_inline(variants)} | {_md_inline(t['target_term'])} | {_md_inline(allowed)} |")
        else:
            brief.append("（当前没有 locked 术语；请先回到术语锁定步骤。未锁定的 proposed 条目不能充当译名依据。）")
        brief.append("\n## 本批待译单元\n")
        for u in group:
            hits = []
            for t in locked:
                if _term_hits(u["text"], t):
                    hits.append(f"{t['term_id']} → {t['target_term']}")
            a = u["anchor"]
            brief.append(f"### {u['unit_id']} · {u['kind']} · 页 {a.get('page')} · 段 {a.get('paragraph')} · 小节 {a.get('section') or '—'}\n")
            fence = _code_fence(u["text"])
            brief.append("原文（只读）：\n")
            brief.append(f"{fence}text\n{u['text']}\n{fence}\n")
            brief.append("本单元命中的锁定术语：" + ("；".join(hits) if hits else "无") + "\n")
        brief.append("## 输出要求（本批一次性完成）\n")
        brief.append("- 只输出本批每个 `unit_id` 的**完整中文译文**；用下面这种独占一行的标记分隔，标记外不要写解释、不要重复原文：")
        brief.append("- 建议直接写入上面指定的答案文件，每行都保持原文中的数字、单位、引用标记、公式与限定关系。\n")
        brief.append("````text")
        for uid in ids:
            brief.append(f"@@UNIT {uid}@@")
            brief.append("在此写该单元的完整译文")
        brief.append("````\n")
        brief.append("- 例如数字 `25%` 不能丢；`[3]` 仍写 `[3]`；`$v = d/t$` 保留同一公式；`may` 不能升格为 `proves`；`not`、`only`、`at least` 的限定范围不能改写。")
        brief.append("- 若某术语译法确实没有把握：保留锁定译名，同时在 `translations.jsonl.txt` 该单元记录的 `notes` 或 `uncertainties` 中明确写出，不要把猜测说成定论。\n")
        path = out_dir / f"brief_{bid}.md"
        write_text(path, "\n".join(brief))
        index["batches"].append({"batch_id": bid, "brief": path.name, "suggested_answer": f"answers/{bid}.md", "unit_ids": ids,
                                 "source_chars": sum(len(u["text"]) for u in group)})
    write_json(out_dir / "batch_index.json", index)
    emit({"status": "batched", "batch_count": len(groups), "out_dir": str(out_dir), "index": str(out_dir / "batch_index.json"),
          "batches": [{"batch_id": b["batch_id"], "brief": b["brief"], "units": len(b["unit_ids"]), "source_chars": b["source_chars"]} for b in index["batches"]],
          "next": "按顺序读取 brief，一次完成一批后写答案并用 rt.py record 合并；不要跳过单元。"})
    return 0


def cmd_record(args: argparse.Namespace) -> int:
    answer_path = Path(args.answer).resolve()
    if not answer_path.is_file():
        raise RTError(f"answer 文件不存在: {answer_path}")
    raw = answer_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    parsed: Dict[str, str] = {}
    current: Optional[str] = None
    buf: List[str] = []
    duplicate: List[str] = []
    for line in raw.split("\n"):
        m = MARKER_RE.match(line)
        if m:
            if current is not None:
                parsed[current] = "\n".join(buf).strip()
            current = m.group(1)
            if current in parsed or any(x == current for x in duplicate):
                duplicate.append(current)
            buf = []
        elif current is not None:
            buf.append(line)
    if current is not None:
        parsed[current] = "\n".join(buf).strip()
    if not parsed:
        raise RTError("答案中没有找到 `@@UNIT U0001@@` 形式的标记；请按批次 brief 的输出格式重写。")
    if duplicate:
        raise RTError(f"答案中同一单元出现多次: {', '.join(dict.fromkeys(duplicate))}")
    src_texts = source_texts(load_source(Path(args.source).resolve())) if args.source else {}
    if src_texts:
        unknown = [u for u in parsed if u not in src_texts]
        if unknown:
            raise RTError(f"答案含未知 unit_id: {', '.join(unknown)}")
    trans_path = Path(args.translations).resolve()
    existing, order = read_translations(trans_path)
    now = utc_now()
    change_counts = {"created": 0, "revised": 0, "unchanged": 0}
    for uid, text in parsed.items():
        old = existing.get(uid)
        rec = dict(old) if old else {"unit_id": uid}
        old_sig = None if old is None else (str(old.get("target_text", "")), str(old.get("status", "translated")),
                                             str(old.get("notes") or old.get("note") or ""),
                                             tuple(old.get("uncertainties") or []))
        rec["target_text"] = text
        rec["status"] = args.status
        rec["writer"] = f"rt.py record from {answer_path.name}"
        if args.note:
            rec["notes"] = args.note
        elif args.status == "translated":
            # A clean re-record supersedes stale uncertainty annotations from an older revision.
            rec.pop("notes", None)
            rec.pop("note", None)
            rec.pop("uncertainties", None)
        new_sig = (text, args.status, str(rec.get("notes") or rec.get("note") or ""), tuple(rec.get("uncertainties") or []))
        old_revision = int(old.get("revision", 0) or 0) if old else 0
        if old is None:
            rec["revision"] = 1
            rec["last_change"] = "created"
            change_counts["created"] += 1
        elif old_sig != new_sig:
            rec["revision"] = max(1, old_revision + 1)
            rec["last_change"] = "revised"
            change_counts["revised"] += 1
        else:
            rec["revision"] = max(1, old_revision)
            rec["last_change"] = "unchanged"
            change_counts["unchanged"] += 1
        rec["last_edited_at"] = now
        existing[uid] = rec
        if uid not in order:
            order.append(uid)
    if src_texts:
        order = [u for u in src_texts if u in existing] + [u for u in order if u not in src_texts]
    write_translations(trans_path, existing, order)
    remaining_without_record = [u for u in src_texts if u not in existing]
    emit({"status": "recorded", "answer": str(answer_path), "parsed_units": len(parsed), "merged_units": len(existing),
          "changes": change_counts,
          "empty_targets": [u for u, t in parsed.items() if not t.strip()],
          "remaining_without_record": remaining_without_record, "translations": str(trans_path),
          "next": "本批完成可继续下一批；全部完成后运行 rt.py check。"})
    return 0 if not any(not t.strip() for t in parsed.values()) else 1


# ---------------------------------------------------------------------------
# check: deterministic structural and preservation QA
# ---------------------------------------------------------------------------

NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_.])(?<!\d)[+\-−]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)(?:[eE][+\-−]?\d+)?(?:[%‰])?")
# Common unit symbols are kept verbatim in scientific Chinese. Single-letter
# symbols are included with adjacency to digits; ordinary spelled-out units
# (days -> 天) remain a manual check.
_UNIT_SYMBOLS = sorted({
    "%", "‰", "°C", "°F", "℃", "°", "g", "L", "l", "m", "s", "M", "K", "A", "V", "W", "J", "N", "U", "d", "h",
    "mM", "μM", "µM", "nM", "pM", "fM", "mol", "mmol", "μmol", "µmol", "nmol", "pmol",
    "mg", "μg", "µg", "ng", "pg", "kg", "mL", "μL", "µL", "nL", "pL", "dL", "mm", "cm", "km", "nm", "μm", "µm",
    "ms", "μs", "µs", "ns", "ps", "min", "Hz", "kHz", "MHz", "GHz", "THz", "Pa", "kPa", "MPa", "GPa", "hPa",
    "mbar", "mmHg", "Torr", "mV", "μV", "µV", "kV", "mA", "μA", "µA", "nA", "pA", "kW", "mW", "μW", "µW", "MW",
    "GW", "pF", "nF", "μF", "µF", "mF", "kJ", "MJ", "cal", "kcal", "Da", "kDa", "MDa", "bp", "kb", "Mb", "Gb",
    "kbp", "ppm", "ppb", "ppt", "IU", "rpm", "eV", "keV", "MeV", "GeV", "TeV", "Å", "mS", "μS", "µS", "nS",
}, key=len, reverse=True)
UNIT_RE = re.compile(r"(?<=[0-9])\s*(" + "|".join(re.escape(u) for u in _UNIT_SYMBOLS) + r")(?![A-Za-zμµ])")
CITATION_RE = re.compile(r"\[\s*\d+(?:\s*[-–—,;]\s*\d+)*\s*\]|\([^()]{0,100}?\b(?:19|20)\d{2}[a-z]?(?:[;,]\s*[^()]{0,80}?\b(?:19|20)\d{2}[a-z]?)*\)")
FORMULA_RE = re.compile(r"\$\$[^$]+\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|(?<!\\)\$[^$\n]+?(?<!\\)\$|\\(?:[A-Za-z]+|[{}[\],;])")
_GREEK_LATEX = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "θ", "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ", "omicron": "ο", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "upsilon": "υ", "phi": "φ", "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω"}
ACRONYM_RE = re.compile(r"(?<![A-Za-z])[A-Z]{2,}[A-Z0-9-]*(?:s)?(?![A-Za-z])")
ACRONYM_IGNORE = {"ABSTRACT", "INTRODUCTION", "DISCUSSION", "RESULTS", "METHODS", "CONCLUSION", "CONCLUSIONS", "SUPPLEMENTARY", "REFERENCES", "BIBLIOGRAPHY", "AND", "OR", "NOT", "IN", "OF", "TO", "THE", "AS", "BY", "FOR", "ON", "WITH", "FROM", "AT", "IS", "ARE", "SI", "PDF", "HTML", "TODO", "TBD"}
NEG_SOURCE_RE = re.compile(r"(?i)\b(?:not|no|never|without|neither|nor|none|cannot|can't|couldn't|didn't|doesn't|don't|isn't|aren't|wasn't|weren't|won't|wouldn't|shouldn't|hardly|barely|unlikely|fail(?:s|ed)?\s+to|absence\s+of|lack(?:s|ed|ing)?(?:\s+of)?)\b")
NEG_TARGET_RE = re.compile(r"不|未|无|沒|没|非|否|缺乏|缺少|难以|避免|防止|排除|毫无|毫无")
NONNEG_ZH_RE = re.compile(r"不断|不少|不久|不过|不论|不管|无论|未来|是否|否则|非常|不同(?!意(?!见))")
HEDGE_SOURCE_RE = re.compile(r"(?i)\b(?:may|might|could|possibly|perhaps|probably|likely|unlikely|suggest(?:s|ed|ing)?|appear(?:s|ed)?|seem(?:s|ed)?|potentially|putative|propose(?:s|d)?|hypothesi[sz]e|estimates?|estimated|approximately|roughly|perhaps|tends?|tended|often|sometimes|generally)\b")
HEDGE_TARGET_RE = re.compile(r"可能|或许|也许|大概|似乎|看似|提示|表明|显示|倾向|推测|估计|大约|约|左右|有望|潜在|假设|通常|往往|有时|一般|有望|或许")
UP_SOURCE_RE = re.compile(r"(?i)\b(?:increas(?:e|es|ed|ing)|higher|elevat(?:e|es|ed|ing)|greater|grow(?:s|ing|n)?|rose|risen|ris(?:e|es|ing)|enhanc(?:e|es|ed|ing)|promot(?:e|es|ed|ing)|upregulat(?:e|es|ed|ing)|improv(?:e|es|ed|ing)|prolong(?:s|ed|ing)?|extend(?:s|ed|ing)?|accelerat(?:e|es|ed|ing)|facilitat(?:e|es|ed|ing)|boost(?:s|ed|ing)?|augment(?:s|ed|ing)?|longer|faster)\b")
DOWN_SOURCE_RE = re.compile(r"(?i)\b(?:decreas(?:e|es|ed|ing)|lower(?:s|ed|ing)?|reduc(?:e|es|ed|ing|tion)|diminish(?:es|ed|ing)?|declin(?:e|es|ed|ing)|drop(?:s|ped|ping)?|inhibit(?:s|ed|ing)?|suppress(?:es|ed|ing)?|impair(?:s|ed|ing)?|attenuat(?:e|es|ed|ing)|mitigat(?:e|es|ed|ing)|shorten(?:s|ed|ing)?|shorter|slower|smaller|less|fewer|downregulat(?:e|es|ed|ing)|delay(?:s|ed|ing)?)\b")
UP_TARGET_RE = re.compile(r"增加|增高|升高|提高|提升|增强|促进|上调|上升|增长|增大|增多|扩大|延长|加快|加速|改善|更强|更高|较高|更大|较大|更多|较多|多于|超过|高于|更长|较长|更快|较快")
DOWN_TARGET_RE = re.compile(r"降低|减少|减小|下降|下调|抑制|损害|缩短|减缓|变慢|更低|较低|更小|较小|更少|较少|减弱|削弱|恶化|减轻|迟缓|少于|低于|更短|较短")
ASSOC_SOURCE_RE = re.compile(r"(?i)\b(?:associat(?:e|es|ed|ion|ions)|correlat(?:e|es|ed|ion|ions)|linked\s+(?:to|with)|related\s+to|relationship(?:s)?|accompanied\s+by)\b")
ASSOC_TARGET_RE = re.compile(r"相关|关联|伴随|伴有|伴发|伴|有关|联系|关系")
CAUSE_SOURCE_RE = re.compile(r"(?i)\b(?:caus(?:e|es|ed|ing|ality|al)|leads?\s+to|led\s+to|resulted\s+in|resulting\s+in|driv(?:e|es|ing)|driven\s+by|induc(?:e|es|ed|ing)|trigger(?:s|ed|ing)?|promot(?:e|es|ed|ing)|attributable\s+to|contribut(?:e|es|ed|ing)\s+to|gives?\s+rise\s+to|because\s+of|due\s+to)\b")
CAUSE_TARGET_RE = re.compile(r"导致|引起|造成|致使|诱发|引发|触发|促进|促使|促成|助长|加剧|推动|催生|使得|原因是|归因于|因果|因为|由于|由[^。；，,]{0,24}驱动|驱动(?:了|着|出|产生)")
ONLY_SOURCE_RE = re.compile(r"(?i)\b(?:only|solely|exclusively)\b")
ONLY_TARGET_RE = re.compile(r"仅|只|唯|专门|不外乎")
PLACEHOLDER_RE = re.compile(r"^\s*(?:\[?(?:TODO|TBD|待翻译|待译|译文|翻译|译文待补|NA|N/A|\.{3}|…)\]?)\s*$", re.I)
ALLOWED_STATUSES = {"translated", "preserved", "partial", "uncertain", "not_translated"}


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", "", s)


def _citation_counter(text: str) -> collections.Counter:
    """Normalize bracket/author-year citation markers without requiring typographic identity."""
    normalized = (text.replace("［", "[").replace("］", "]").replace("（", "(").replace("）", ")")
                  .replace("，", ",").replace("；", ";").replace("–", "-").replace("—", "-").replace("−", "-"))
    out: collections.Counter = collections.Counter()
    for m in CITATION_RE.finditer(normalized):
        raw = m.group(0)
        if raw.startswith("["):
            out["bracket:" + _norm_ws(raw)] += 1
        else:
            years = re.findall(r"(?:19|20)\d{2}[a-z]?", raw, flags=re.I)
            if years:
                inner = raw[1:-1].strip()
                name = re.match(r"([A-Za-zÀ-ÖØ-öø-ÿ\u3400-\u9fff'’\-]+)", inner)
                surname = name.group(1).lower() if name else "?"
                out["author-year:" + surname + ":" + ",".join(sorted(y.lower() for y in years))] += 1
    return out


_SUPERSCRIPT_TRANS = str.maketrans({"⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9", "⁻": "-", "⁺": "+"})


def _normalize_math_text(text: str) -> str:
    """Normalize fullwidth digits/percent and superscript exponents for comparison only."""
    text = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+", lambda m: "^" + m.group(0).translate(_SUPERSCRIPT_TRANS), text)
    return unicodedata.normalize("NFKC", text).replace("−", "-")


def _canonical_number(raw: str) -> str:
    token = raw.replace("％", "%").replace("−", "-")
    suffix = ""
    if token.endswith(("%", "‰")):
        suffix, token = token[-1], token[:-1]
    try:
        value = Decimal(token.replace(",", "")).normalize()
        core = format(value, "f")
    except (InvalidOperation, ValueError):
        core = token.replace(",", "")
    if core in {"-0", "+0"}:
        core = "0"
    return core + suffix


def _numbers(text: str) -> collections.Counter:
    text = _normalize_math_text(text)
    text = re.sub(r"(?<=\d)\s+([%‰])", r"\1", text)
    return collections.Counter(_canonical_number(x) for x in NUMBER_RE.findall(text))


def _unit_symbol(text: str) -> str:
    text = text.replace("µ", "μ").replace("℃", "°C")
    return {"l": "L", "μl": "μL", "ml": "mL", "dl": "dL"}.get(text, text)


def _units(text: str) -> collections.Counter:
    text = unicodedata.normalize("NFKC", text)
    out: collections.Counter = collections.Counter()
    for m in UNIT_RE.finditer(text):
        sym = _unit_symbol(m.group(1))
        if sym == "s" and m.start(1) > 0 and text[m.start(1) - 1].isdigit():
            j = m.start(1) - 1
            while j >= 0 and text[j].isdigit():
                j -= 1
            digits = text[j + 1:m.start(1)]
            if len(digits) == 4 and 1900 <= int(digits) <= 2099:
                continue  # decades such as 1990s, not seconds
        out[sym] += 1
    return out


def _target_negation_cues(text: str) -> List[str]:
    """Negation-like Chinese cues after masking common lexicalized non-negations."""
    return NEG_TARGET_RE.findall(NONNEG_ZH_RE.sub("\u3000", text))


def _formula_counter(text: str) -> collections.Counter:
    out: collections.Counter = collections.Counter()
    spans: List[Tuple[int, int]] = []
    greek = set(_GREEK_LATEX.values())
    for m in FORMULA_RE.finditer(text):
        raw = m.group(0).strip()
        spans.append(m.span())
        simple = re.fullmatch(r"\\([A-Za-z]+)", raw)
        inner = raw[1:-1].strip() if len(raw) >= 2 and raw[0] == "$" and raw[-1] == "$" else ""
        if simple and simple.group(1) in _GREEK_LATEX:
            out[_GREEK_LATEX[simple.group(1)]] += 1
        elif len(inner) == 1 and inner in greek:
            out[inner] += 1
        else:
            out[raw] += 1
    for i, ch in enumerate(text):
        if ch in greek and not any(start <= i < end for start, end in spans):
            out[ch] += 1
    return out


def _acronyms(text: str) -> set:
    out = set()
    for a in ACRONYM_RE.findall(text):
        # A retained plural acronym (WWTPs) still realizes the singular source
        # acronym (WWTP); uppercase words ending in S, e.g. RESULTS, stay intact.
        canonical = a[:-1] if a.endswith("s") else a
        if canonical not in ACRONYM_IGNORE and a not in ACRONYM_IGNORE:
            out.add(canonical)
    return out


def _issue(issues: List[Dict[str, Any]], severity: str, code: str, message: str, unit_id: Optional[str] = None, **details: Any) -> None:
    item: Dict[str, Any] = {"severity": severity, "code": code, "message": message}
    if unit_id is not None:
        item["unit_id"] = unit_id
    if details:
        item["details"] = details
    issues.append(item)


def evaluate_translation(source: Dict[str, Any], glossary: Dict[str, Any], records: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    issues: List[Dict[str, Any]] = []
    units = source["units"]
    terms = locked_terms = _locked_terms(glossary)
    # Glossary structural validation is part of QA, never silently ignored.
    for t in glossary["terms"]:
        st = str(t.get("status", "")).lower()
        if st == "locked":
            if not str(t.get("target_term") or "").strip():
                _issue(issues, "error", "glossary_locked_without_target", f"术语 {t['term_id']} 已锁定但 target_term 为空", term_id=t["term_id"])
    by_source: Dict[str, set] = collections.defaultdict(set)
    for t in locked_terms:
        if not str(t.get("target_term") or "").strip():
            continue
        variants = [t["source_term"]] + list(t.get("source_variants") or [])
        key = re.sub(r"\s+", " ", "|".join(variants).strip().lower())
        by_source[key].add(t["target_term"])
    for key, vals in by_source.items():
        if len(vals) > 1:
            _issue(issues, "error", "glossary_conflicting_targets", f"同一源术语被锁定为多个不同译名: {sorted(vals)}", source_key=key)
    src_ids = [u["unit_id"] for u in units]
    valid_ids = set(src_ids)
    for uid in records:
        if uid not in valid_ids:
            _issue(issues, "error", "extra_translation_id", f"译文含原文中不存在的 unit_id: {uid}", uid)
    # Coverage and per-unit checks.
    translated_count = 0
    translated_ids: List[str] = []
    hits_total = 0
    hits_covered = 0
    canonical_hits = 0
    per_unit_terms: Dict[str, List[str]] = {}
    preservation = {
        "numeric_tokens": {"source_total": 0, "missing_or_changed": 0},
        "unit_symbols": {"source_total": 0, "missing_or_changed": 0},
        "formula_tokens": {"source_total": 0, "missing_or_changed": 0},
        "citation_markers": {"source_total": 0, "missing_or_changed": 0},
    }
    for u in units:
        uid = u["unit_id"]
        rec = records.get(uid)
        st_text = u["text"]
        if rec is None:
            _issue(issues, "error", "missing_unit", "原文单元没有对应译文记录", uid)
            continue
        target = rec.get("target_text", "")
        if not isinstance(target, str):
            target = ""
        status = str(rec.get("status", "translated"))
        if status not in ALLOWED_STATUSES:
            _issue(issues, "warning", "unknown_translation_status", f"未知翻译状态 {status!r}，按需人工核对", uid)
        if not target.strip():
            if status == "not_translated" and str(rec.get("notes") or rec.get("note") or "").strip():
                _issue(issues, "warning", "unit_not_translated", "该单元明确标为未翻译并附有说明；不得把整个任务报为成功完成", uid)
            else:
                _issue(issues, "error", "empty_target", "译文为空；如确实无法翻译，应使用 not_translated 并写明说明", uid)
            continue
        if PLACEHOLDER_RE.match(target):
            _issue(issues, "error", "placeholder_target", "译文仍是占位文本，不是实际翻译", uid)
        if status == "uncertain":
            _issue(issues, "info", "unit_marked_uncertain", "译者把本单元标为不确定；请确认 uncertainties 中保留了具体原因", uid)
        if status == "partial":
            _issue(issues, "warning", "unit_marked_partial", "译者把本单元标为部分完成；请确保 notes 说明缺失部分", uid)
            if not str(rec.get("notes") or rec.get("note") or rec.get("uncertainties") or "").strip():
                _issue(issues, "warning", "partial_without_note", "partial 单元没有说明缺失或不确定处", uid)
        translated_count += 1
        translated_ids.append(uid)
        # --- locked terminology ---
        unit_hits: List[str] = []
        for t in locked_terms:
            if not str(t.get("target_term") or "").strip():
                continue
            count = _term_hits(st_text, t)
            if not count:
                continue
            tid = t["term_id"]
            unit_hits.append(tid)
            hits_total += 1
            canonical = t["target_term"]
            allowed = list(t.get("allowed_targets") or [])
            found = canonical in target
            if found:
                canonical_hits += 1
                hits_covered += 1
            else:
                alt = _has_any(target, allowed)
                if alt is not None:
                    hits_covered += 1
                    _issue(issues, "info", "glossary_allowed_alternative", f"源术语命中，采用已允许的替代译名「{alt}」（首选「{canonical}」）", uid, term_id=tid, source_term=t["source_term"], expected=canonical, found=alt)
                else:
                    _issue(issues, "error", "glossary_term_missing", f"原文出现锁定术语「{t['source_term']}」，译文未使用锁定译名「{canonical}」或其 allowed_targets", uid, term_id=tid, source_term=t["source_term"], expected=canonical)
            target_occurrences = _target_term_occurrences(target, t)
            if 0 < target_occurrences < count:
                occurrence_severity = "error" if str(t.get("occurrence_enforcement", "")).lower() == "strict" else "warning"
                _issue(issues, occurrence_severity, "glossary_term_occurrence_shortfall",
                       f"锁定术语「{t['source_term']}」在本单元原文出现 {count} 次，但译文只出现 {target_occurrences} 次锁定译名；请显式保持每次术语翻译，勿无依据地省并为代词/笼统说法",
                       uid, term_id=tid, source_occurrences=count, target_occurrences=target_occurrences, expected=canonical)
            for bad in t.get("forbidden_targets") or []:
                if isinstance(bad, str) and bad and bad in target:
                    _issue(issues, "error", "glossary_forbidden_target", f"译文出现禁止译法「{bad}」", uid, term_id=tid)
        per_unit_terms[uid] = unit_hits
        # --- numeric tokens ---
        ns, nt = _numbers(st_text), _numbers(target)
        missing_num = ns - nt
        added_num = nt - ns
        preservation["numeric_tokens"]["source_total"] += sum(ns.values())
        preservation["numeric_tokens"]["missing_or_changed"] += sum(missing_num.values())
        if missing_num:
            _issue(issues, "error", "number_missing_or_changed", "原文数字/百分号未在译文中原样出现: " + ", ".join(sorted(missing_num)), uid, tokens=sorted(missing_num))
        if added_num:
            _issue(issues, "warning", "number_added_or_changed", "译文出现原文没有的数字记号（可能来自格式或擅自扩写）: " + ", ".join(sorted(added_num)), uid, tokens=sorted(added_num))
        # --- unit symbols adjacent to numeric tokens ---
        us, ut = _units(st_text), _units(target)
        preservation["unit_symbols"]["source_total"] += sum(us.values())
        preservation["unit_symbols"]["missing_or_changed"] += sum((us - ut).values())
        if us - ut:
            _issue(issues, "error", "unit_symbol_missing_or_changed", "原文数字后的单位符号未在译文中原样保留: " + ", ".join(sorted((us - ut).elements())) + "；请核对量纲、前缀和大小写（如 mM 与 M、pF 与 nF 不同）", uid, units=sorted((us - ut).elements()))
        if ut - us:
            _issue(issues, "warning", "unit_symbol_added_or_changed", "译文出现原文数字后没有的单位符号: " + ", ".join(sorted((ut - us).elements())) + "；请确认不是单位被替换或误读", uid, units=sorted((ut - us).elements()))
        # --- citation markers ---
        cs = _citation_counter(st_text)
        ct = _citation_counter(target)
        preservation["citation_markers"]["source_total"] += sum(cs.values())
        preservation["citation_markers"]["missing_or_changed"] += sum((cs - ct).values())
        missing_citations = cs - ct
        missing_bracket_citations = sorted(k for k in missing_citations if k.startswith("bracket:"))
        missing_author_citations = sorted(k for k in missing_citations if k.startswith("author-year:"))
        if missing_bracket_citations:
            _issue(issues, "error", "citation_marker_missing_or_changed", "原文方括号数字引用标记未原样保留: " + ", ".join(missing_bracket_citations), uid, markers=missing_bracket_citations)
        if missing_author_citations:
            _issue(issues, "warning", "citation_marker_missing_or_changed", "原文作者-年括号标记的首作者或年份未对应上（也可能是普通年份旁注）；请人工核对: " + ", ".join(missing_author_citations), uid, markers=missing_author_citations)
        if ct - cs:
            _issue(issues, "warning", "citation_marker_added", "译文出现原文没有的括号引用式标记: " + ", ".join(sorted((ct - cs).elements())), uid, markers=sorted((ct - cs).elements()))
        # --- formulas ---
        fs, ft = _formula_counter(st_text), _formula_counter(target)
        preservation["formula_tokens"]["source_total"] += sum(fs.values())
        preservation["formula_tokens"]["missing_or_changed"] += sum((fs - ft).values())
        if fs - ft:
            _issue(issues, "error", "formula_or_latex_missing_or_changed", "公式/LaTeX 片段未原样保留: " + ", ".join(sorted((fs - ft).elements())), uid, tokens=sorted((fs - ft).elements()))
        if ft - fs:
            _issue(issues, "warning", "formula_added", "译文含原文没有的公式/LaTeX 片段: " + ", ".join(sorted((ft - fs).elements())), uid, tokens=sorted((ft - fs).elements()))
        # --- acronyms (low-noise warning) ---
        missing_acr = sorted(_acronyms(st_text) - _acronyms(target))
        # Only report compact acronyms actually present as tokens in target; a glossary target containing the acronym is fine.
        if missing_acr and u.get("kind") not in {"title", "heading"}:
            _issue(issues, "warning", "acronym_not_visibly_preserved", "这些大写缩略词没有原样出现在译文中，请核对是否应首次保留原文缩写: " + ", ".join(missing_acr), uid, tokens=missing_acr)
        # --- negation and modality cues (heuristics; semantic review remains required) ---
        neg_s = len(NEG_SOURCE_RE.findall(st_text))
        neg_t_raw = len(NEG_TARGET_RE.findall(target))
        neg_t = len(_target_negation_cues(target))
        if neg_s and not neg_t_raw:
            _issue(issues, "warning", "negation_cue_missing", "原文有否定/缺失线索，译文未见否定标记；请人工核对否定范围，不能把它译成肯定（启发式，可能漏检自然合译）", uid)
        elif neg_t and not neg_s:
            _issue(issues, "warning", "negation_cue_added", "译文出现否定标记而原文启发式规则未发现否定词；请核对是否擅加否定或原文用了未覆盖的表达", uid)
        elif neg_t and neg_t < neg_s:
            _issue(issues, "warning", "negation_cue_count_shortfall", f"原文有 {neg_s} 处否定/缺失线索，译文只检出 {neg_t} 处否定标记；中文可能把多个否定自然合并，请逐句核对是否漏掉限定", uid, source_cues=neg_s, target_cues=neg_t)
        hedge_s = len(HEDGE_SOURCE_RE.findall(st_text))
        hedge_t = len(HEDGE_TARGET_RE.findall(target))
        if hedge_s and not hedge_t:
            _issue(issues, "warning", "hedge_or_evidential_cue_missing", "原文有模糊/推测/证据强度表达，译文未见对应弱化语；请确认没有把 suggests/may 等升格为确定结论", uid)
        elif hedge_t and hedge_t < hedge_s:
            _issue(issues, "warning", "hedge_cue_count_shortfall", f"原文有 {hedge_s} 处推测/证据强度线索，译文只检出 {hedge_t} 处弱化语；逐句核对是否把某处 may/suggest 等升格", uid, source_cues=hedge_s, target_cues=hedge_t)
        # --- lexical relation guards: direction, association vs causation, restrictive 'only' ---
        up_s, down_s = len(UP_SOURCE_RE.findall(st_text)), len(DOWN_SOURCE_RE.findall(st_text))
        up_t, down_t = len(UP_TARGET_RE.findall(target)), len(DOWN_TARGET_RE.findall(target))
        if up_s and not down_s and down_t and not up_t:
            _issue(issues, "warning", "direction_cue_reversed", "原文只见升高/增加/增强方向，译文却只见降低/减少/减弱方向；可能是降低死亡风险等等价改写，请核对增减方向、比较对象与数值", uid, source_up=up_s, target_down=down_t)
        elif down_s and not up_s and up_t and not down_t:
            _issue(issues, "warning", "direction_cue_reversed", "原文只见降低/减少/减弱方向，译文却只见升高/增加/增强方向；可能是提高生存率等等价改写，请核对增减方向、比较对象与数值", uid, source_down=down_s, target_up=up_t)
        elif up_s and not down_s and not up_t and not down_t:
            _issue(issues, "warning", "direction_cue_missing", "原文的升高/增加方向在译文中未检出对应方向词；请确认未弱化、改写方向或遗漏", uid)
        elif down_s and not up_s and not up_t and not down_t:
            _issue(issues, "warning", "direction_cue_missing", "原文的降低/减少方向在译文中未检出对应方向词；请确认未弱化、改写方向或遗漏", uid)
        assoc_s, cause_s = bool(ASSOC_SOURCE_RE.search(st_text)), bool(CAUSE_SOURCE_RE.search(st_text))
        assoc_t, cause_t = bool(ASSOC_TARGET_RE.search(target)), bool(CAUSE_TARGET_RE.search(target))
        if assoc_s and not cause_s:
            if cause_t and not assoc_t:
                _issue(issues, "warning", "causality_upgraded", "原文只报告相关/伴随关系，译文却写成因果/导致关系；请核对是否把 association 升格为 causation", uid)
            elif not assoc_t and not cause_t:
                _issue(issues, "warning", "association_cue_missing", "原文明确是相关/伴随关系，译文中未检出相关/关联/伴随/关系等表达；请人工核对是否保留关联而非省略或改写结论", uid)
            elif cause_t:
                _issue(issues, "warning", "causality_cue_added", "原文只报告相关/伴随关系，译文同时出现因果表达；请核对是否多加了因果断言", uid)
        elif cause_s and not assoc_s:
            if assoc_t and not cause_t:
                _issue(issues, "warning", "causality_downgraded", "原文有因果/驱动表达，译文只见相关表达；请确认没有弱化成仅相关", uid)
            elif not assoc_t and not cause_t:
                _issue(issues, "warning", "causality_cue_missing", "原文有因果/驱动表达，译文未检出因果或相关表达；请逐句核对关系是否被弱化或遗漏", uid)
        elif not assoc_s and not cause_s and cause_t:
            _issue(issues, "warning", "causality_cue_added", "原文未检出因果/相关表达，译文出现因果词；请核对是否擅加因果断言", uid)
        if ONLY_SOURCE_RE.search(st_text) and not ONLY_TARGET_RE.search(target):
            _issue(issues, "warning", "restrictive_only_cue_missing", "原文有 only/solely/exclusively 限定，译文未检出 仅/只/唯 等限定词；请核对排他范围", uid)
        # --- crude length-ratio outlier screen ---
        kind = u.get("kind", "body")
        words = len(re.findall(r"\b[\w'-]+\b", st_text, flags=re.UNICODE))
        han = len(re.findall(r"[\u3400-\u9fff]", target))
        if kind not in {"title", "heading", "formula", "code", "reference", "table_row"} and words >= 8 and han > 0:
            ratio = han / words
            if ratio < 0.55 or ratio > 3.4:
                _issue(issues, "warning", "length_ratio_outlier", f"汉字数/源词数 = {ratio:.2f}，偏离常见范围；可能漏译或扩写，请逐句核对", uid, han_chars=han, source_words=words, ratio=round(ratio, 3))
    # General glossary usage summary (locked terms not occurring in scope are allowed but surfaced).
    term_summary = []
    for t in locked_terms:
        target = str(t.get("target_term") or "")
        if not target:
            continue
        occurrences = sum(_term_hits(u["text"], t) for u in units)
        term_summary.append({"term_id": t["term_id"], "source_term": t["source_term"], "target_term": target,
                             "source_occurrences": occurrences, "locked": True})
    for item in preservation.values():
        item["retained_total"] = item["source_total"] - item["missing_or_changed"]
        item["retention_rate"] = round(item["retained_total"] / item["source_total"], 4) if item["source_total"] else None
    counts = collections.Counter(i["severity"] for i in issues)
    ordered = {u["unit_id"]: idx for idx, u in enumerate(units)}
    issues.sort(key=lambda i: (ordered.get(i.get("unit_id", ""), -1), i["severity"], i["code"]))
    overall = "fail" if counts.get("error", 0) else ("pass_with_warnings" if counts.get("warning", 0) else "pass")
    report = {
        "schema_version": SCHEMA_QA,
        "checked_at": utc_now(),
        "tool": f"rt.py {VERSION} check",
        "overall": overall,
        "counts": {"error": counts.get("error", 0), "warning": counts.get("warning", 0), "info": counts.get("info", 0)},
        "coverage": {"source_units": len(units), "translated_nonempty": translated_count,
                     "missing_ids": [u for u in src_ids if u not in records],
                     "untranslated_ids": [u for u in src_ids if u in records and not str(records[u].get("target_text", "")).strip()]},
        "terminology": {"locked_terms": len([t for t in locked_terms if str(t.get("target_term") or "").strip()]),
                        "source_unit_term_hits": hits_total, "hits_using_canonical_or_allowed": hits_covered,
                        "hits_using_canonical": canonical_hits,
                        "hit_coverage_rate": round(hits_covered / hits_total, 4) if hits_total else None,
                        "terms": term_summary},
        "preservation": preservation,
        "method_limits": ["自动检查是必要下界，不是语义正确性的充分证明。", "数字检查只比较可见数字记号，不能替代单位、指代、比较对象、因果/让步、否定范围的人工核对。", "术语检查只对 status=locked 且 target_term 非空的条目生效；其精确匹配要求译文在原文出现术语时显式使用锁定译名。", "否定、模糊、增减方向、相关/因果与 only 均为词表启发式，可能误报/漏报；error 也须结合原文确认，warning 须逐条语义复核，不能当作已证明。"],
        "issues": issues,
    }
    return report


def cmd_check(args: argparse.Namespace) -> int:
    source = load_source(Path(args.source).resolve())
    glossary = load_glossary(Path(args.glossary).resolve())
    records, _ = read_translations(Path(args.translations).resolve())
    report = evaluate_translation(source, glossary, records)
    out = Path(args.out).resolve()
    write_json(out, report)
    emit({"status": report["overall"], "report": str(out), "coverage": report["coverage"], "counts": report["counts"],
          "terminology": {k: v for k, v in report["terminology"].items() if k != "terms"},
          "issues_by_code": dict(collections.Counter(i["code"] for i in report["issues"])),
          "blocking_errors": [i for i in report["issues"] if i["severity"] == "error"][:20],
          "next": "逐单元修复所有 error，并对 warning 逐条核对；然后重新 check 再 publish。"})
    if report["counts"]["error"]:
        return 1
    if args.strict and report["counts"]["warning"]:
        return 1
    return 0


# ---------------------------------------------------------------------------
# publish: final result envelope and audit artifacts
# ---------------------------------------------------------------------------

def find_case_id(data: Any) -> Optional[str]:
    if not isinstance(data, dict):
        return None
    for key in ("case_id", "caseId"):
        v = data.get(key)
        if isinstance(v, (str, int)) and str(v).strip():
            return str(v)
    for key in ("input", "case", "meta", "metadata", "task"):
        if isinstance(data.get(key), dict):
            found = find_case_id(data[key])
            if found:
                return found
    for key in ("id", "challenge_id"):
        v = data.get(key)
        if isinstance(v, (str, int)) and str(v).strip():
            return str(v)
    return None


def _bilingual_markdown(source: Dict[str, Any], glossary: Dict[str, Any], records: Dict[str, Dict[str, Any]], report: Dict[str, Any], case_id: str, status: str) -> str:
    out: List[str] = []
    out.append("# 科研文献双语对照译文 / Evidence-anchored bilingual translation\n")
    out.append(f"- case_id: `{case_id}`")
    out.append(f"- status: `{status}`")
    out.append(f"- source: `{source.get('source_path')}`")
    out.append(f"- target language: `{source.get('target_language', 'zh-CN')}`")
    out.append(f"- units: {len(source['units'])}; QA: `{report['overall']}` (errors {report['counts']['error']}, warnings {report['counts']['warning']})")
    out.append("\n> 每段按稳定编号对齐。英文原文来自实际输入抽取；中文为翻译工作结果。原文证据定位见段首锚点及 `result.json`/`source_map.json`。\n")
    out.append("## 全篇术语表（锁定项）\n")
    locked = [t for t in glossary["terms"] if str(t.get("status", "")).lower() == "locked" and t.get("target_term")]
    if locked:
        out.append("| ID | 原术语 | 译名 | 依据定位 |")
        out.append("|---|---|---|---|")
        for t in locked:
            where = "；".join(f"{e.get('unit_id', '')} p.{e.get('anchor', {}).get('page', '?')}" for e in (t.get("evidence") or []) if isinstance(e, dict)) or "见术语表"
            out.append(f"| {t['term_id']} | {_md_inline(t['source_term'])} | {_md_inline(t['target_term'])} | {_md_inline(where)} |")
    else:
        out.append("（未锁定术语；此情况必须如实记录，不能声称已完成术语约束。）")
    out.append("\n## 逐段双语对照\n")
    for u in source["units"]:
        rec = records.get(u["unit_id"], {})
        target = rec.get("target_text", "")
        st = rec.get("status", "missing")
        a = u["anchor"]
        out.append(f"### {u['unit_id']} · {u['kind']} · 页 {a.get('page')} · 段 {a.get('paragraph')} · 小节 {a.get('section') or '—'}\n")
        out.append("**原文 / Source**\n")
        fence = _code_fence(u["text"])
        out.append(f"{fence}text\n{u['text']}\n{fence}\n")
        out.append(f"**译文 / Translation**（status: `{st}`）\n")
        if target.strip():
            fence2 = _code_fence(target)
            out.append(f"{fence2}text\n{target}\n{fence2}\n")
        else:
            out.append("_[未翻译；原因见 result.json 的 uncertainties / run_status。]_\n")
        note = rec.get("notes") or rec.get("note")
        if note:
            out.append(f"> 译者注/不确定性: {str(note).replace(chr(10), ' ')}\n")
    return "\n".join(out).rstrip() + "\n"


def _read_changes(path: Optional[str]) -> List[Any]:
    if not path:
        return []
    p = Path(path).resolve()
    if not p.exists():
        raise RTError(f"changes 文件不存在: {p}")
    raw = p.read_text(encoding="utf-8-sig").strip()
    if not raw:
        return []
    try:
        obj = json.loads(raw)
        if isinstance(obj, list):
            return obj
        if isinstance(obj, dict) and isinstance(obj.get("changes"), list):
            return obj["changes"]
    except json.JSONDecodeError:
        pass
    out = []
    for n, line in enumerate(raw.splitlines(), 1):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise RTError(f"changes 第 {n} 行 JSON 无效: {exc}") from exc
    return out


def _collect_required_fields(case_data: Any) -> List[str]:
    """Best-effort extraction of explicitly declared top-level field names."""
    names: List[str] = []
    if not isinstance(case_data, dict):
        return names
    oc = case_data.get("output_contract")
    containers = [case_data, oc] if isinstance(oc, dict) else [case_data]
    if isinstance(oc, list):
        names.extend(x for x in oc if isinstance(x, str) and x.strip())
    for container in containers:
        for key in ("required_top_level_fields", "required_fields", "required", "fields", "properties"):
            val = container.get(key)
            if isinstance(val, list):
                names.extend(x for x in val if isinstance(x, str) and x.strip())
            elif isinstance(val, dict):
                names.extend(str(k) for k in val.keys() if str(k).strip())
    return list(dict.fromkeys(names))


def _load_contract_manifest(path: Optional[str]) -> Tuple[List[str], List[str]]:
    if not path:
        return [], []
    obj = read_json(Path(path).resolve())
    if isinstance(obj, list):
        fields, files = obj, []
    elif isinstance(obj, dict):
        fields = obj.get("required_fields", [])
        files = obj.get("required_files", [])
    else:
        raise RTError("--contract-manifest 必须是字段名列表，或含 required_fields/required_files 的对象")
    if not isinstance(fields, list) or not all(isinstance(x, str) and x.strip() for x in fields):
        raise RTError("contract manifest.required_fields 必须是字符串列表")
    if not isinstance(files, list) or not all(isinstance(x, str) and x.strip() for x in files):
        raise RTError("contract manifest.required_files 必须是相对输出目录的字符串列表")
    return fields, files


def cmd_publish(args: argparse.Namespace) -> int:
    source_path = Path(args.source).resolve()
    glossary_path = Path(args.glossary).resolve()
    trans_path = Path(args.translations).resolve()
    source = load_source(source_path)
    glossary = load_glossary(glossary_path)
    records, order = read_translations(trans_path)
    report = evaluate_translation(source, glossary, records)
    status = args.status
    reason = (args.reason or "").strip() or None
    if status == "success" and report["overall"] == "fail":
        raise RTError("QA 仍有 error，不能发布为 success。请修复后重跑 check/publish；若确实材料不足或只能部分完成，用 --status partial|uncertain --reason 说明。")
    if status == "success":
        incomplete_ids = []
        for u in source["units"]:
            rec = records.get(u["unit_id"])
            if (rec is None or not str(rec.get("target_text", "")).strip()
                    or str(rec.get("status", "translated")) not in {"translated", "preserved"}):
                incomplete_ids.append(u["unit_id"])
        if incomplete_ids:
            raise RTError("以下单元缺失/空译文/状态为 partial|uncertain|not_translated，不能发布为 success：" + ", ".join(incomplete_ids) + "。请用 --status partial|uncertain --reason 诚实发布，或补全后重查。")
    if status != "success" and not reason:
        raise RTError(f"--status {status} 时必须用 --reason 写明具体原因或人工接管位置。")
    case_path = Path(args.case).resolve() if args.case else None
    case_data = read_json(case_path) if case_path else {}
    case_id = args.case_id or (find_case_id(case_data) if isinstance(case_data, dict) else None)
    if not case_id:
        raise RTError("无法从 case.json 确定 case_id；请用 --case-id 显式传入实际输入标识，勿编造。")
    extra: Dict[str, Any] = {}
    if args.extra_results:
        x = read_json(Path(args.extra_results).resolve())
        if not isinstance(x, dict):
            raise RTError("--extra-results 必须是 JSON 对象（顶层必需字段映射）。")
        reserved = {"schema_version", "case_id", "status", "status_reason", "main_result", "evidence", "run_status", "change_log"}
        conflict = sorted(reserved & set(x))
        if conflict:
            raise RTError("extra-results 不能覆盖保留字段: " + ", ".join(conflict))
        extra = x
    manifest_fields, manifest_files = _load_contract_manifest(args.contract_manifest)
    required_fields = list(dict.fromkeys(_collect_required_fields(case_data) + manifest_fields))
    required_files = list(dict.fromkeys(manifest_files))
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    now = utc_now()
    # Persistent audit artifacts (all UTF-8 text).
    write_json(out_dir / "qa_report.json", report)
    write_json(out_dir / "glossary.json", glossary)
    write_json(out_dir / "source_map.json", source)
    write_translations(out_dir / "translations.jsonl.txt", records, order)
    md = _bilingual_markdown(source, glossary, records, report, case_id, status)
    write_text(out_dir / "translated_bilingual.md", md)
    units_out = []
    evidence = []
    uncertainties: List[Dict[str, Any]] = []
    all_uncertainties: List[Dict[str, Any]] = []
    for u in source["units"]:
        uid = u["unit_id"]
        rec = records.get(uid)
        if rec is None:
            target = ""
            st = "missing"
            notes = None
        else:
            target = rec.get("target_text", "")
            st = rec.get("status", "translated")
            notes = rec.get("notes") or rec.get("note")
        tids = []
        for t in _locked_terms(glossary):
            if str(t.get("target_term") or "").strip() and _term_hits(u["text"], t):
                tids.append(t["term_id"])
        item = {"unit_id": uid, "kind": u["kind"], "source_text": u["text"], "target_text": target, "translation_status": st, "anchor": dict(u["anchor"]), "locked_terms_hit": tids}
        if notes:
            item["notes"] = notes
        if rec and rec.get("revision"):
            item["revision"] = rec["revision"]
        units_out.append(item)
        if target.strip():
            evidence.append({"evidence_id": f"E-{uid}", "unit_id": uid, "relation": "source segment supporting the aligned target translation", "source_quote": u["text"], "anchor": dict(u["anchor"])})
        if rec:
            if st in {"uncertain", "partial", "not_translated"}:
                all_uncertainties.append({"unit_id": uid, "type": f"translation_{st}", "detail": str(notes or f"单元状态为 {st}；详见译文记录与 QA。")})
            if isinstance(rec.get("uncertainties"), list):
                for x in rec["uncertainties"]:
                    if isinstance(x, str) and x.strip():
                        all_uncertainties.append({"unit_id": uid, "type": "translator_noted_uncertainty", "detail": x.strip()})
    for t in glossary["terms"]:
        if str(t.get("status", "")).lower() == "proposed" and isinstance(t.get("target_term"), str) and t["target_term"].strip():
            all_uncertainties.append({"type": "glossary_proposed_not_locked", "term_id": t["term_id"], "detail": f"候选译名「{t['target_term']}」尚未锁定，不能作为全篇一致性已通过的证据。"})
    if reason:
        all_uncertainties.append({"type": f"run_status_{status}", "detail": reason})
    # Preserve uniqueness while keeping insertion order.
    seen_u = set()
    for x in all_uncertainties:
        key = json.dumps(x, ensure_ascii=False, sort_keys=True)
        if key not in seen_u:
            uncertainties.append(x)
            seen_u.add(key)
    changes = _read_changes(args.changes)
    translation_revisions = 0
    for u in source["units"]:
        rec = records.get(u["unit_id"])
        if not rec:
            continue
        rev = int(rec.get("revision", 0) or 0)
        translation_revisions += max(0, rev - 1)
        if rev > 1:
            changes.append({"time": rec.get("last_edited_at", now), "actor": "rt.py record", "action": "revised unit translation", "unit_id": u["unit_id"], "revision": rev, "writer": rec.get("writer")})
    changes.append({"time": now, "actor": f"rt.py {VERSION} publish", "action": "assembled checked translation state into final artifacts", "qa_overall": report["overall"], "declared_status": status})
    result: Dict[str, Any] = {
        "schema_version": SCHEMA_RESULT,
        "case_id": case_id,
        "status": status,
        "status_reason": reason,
        "source_document": {"document_id": source.get("document_id"), "title": source.get("title"), "path": source.get("source_path"), "format": source.get("source_format"), "source_language": source.get("source_language"), "target_language": source.get("target_language", "zh-CN"), "extraction": source.get("extraction"), "document_scope": "all units in source_map.json; no outside content introduced"},
        "main_result": {"type": "unit_aligned_bilingual_translation", "direction": f"{source.get('source_language')} -> {source.get('target_language', 'zh-CN')}", "unit_count": len(units_out), "units": units_out, "glossary": glossary["terms"]},
        "evidence": evidence,
        "uncertainties": uncertainties,
        "qa": {"overall": report["overall"], "counts": report["counts"], "coverage": report["coverage"], "terminology": {k: v for k, v in report["terminology"].items() if k != "terms"}, "report_file": "qa_report.json", "note": "确定性检查仅提供下界；语义与关系仍需逐句复核。"},
        "run_status": {"status": status, "reason": reason, "completed_at": now, "tool": f"rt.py {VERSION} publish", "artifact_state": "final", "translation_revisions": translation_revisions, "official_score": None},
        "change_log": changes,
        "artifacts": {"result": "result.json", "bilingual_translation": "translated_bilingual.md", "glossary": "glossary.json", "qa_report": "qa_report.json", "source_map": "source_map.json", "translations_editable": "translations.jsonl.txt"},
    }
    # Keep a non-authoritative reference to the supplied case contract when present.
    if isinstance(case_data, dict) and "output_contract" in case_data:
        result["input_output_contract_reference"] = case_data["output_contract"]
    result.update(extra)
    missing_fields = [k for k in required_fields if k not in result]
    missing_files: List[str] = []
    for rel in required_files:
        candidate = (out_dir / rel).resolve()
        try:
            candidate.relative_to(out_dir)
        except ValueError:
            raise RTError(f"contract manifest.required_files 必须是输出目录相对路径: {rel}")
        if not candidate.is_file() or candidate.stat().st_size == 0:
            missing_files.append(rel)
    contract_recognized = bool(required_fields or required_files)
    contract_audit = {"recognized": contract_recognized,
                      "declared_required_fields": required_fields,
                      "missing_required_fields": missing_fields,
                      "required_files": required_files,
                      "missing_required_files": missing_files,
                      "extra_results_supplied": sorted(extra.keys()),
                      "satisfied": (not missing_fields and not missing_files) if contract_recognized else None}
    if status == "success" and (missing_fields or missing_files):
        details = []
        if missing_fields:
            details.append("缺少顶层字段: " + ", ".join(missing_fields) + "（用 --extra-results 提供实际值）")
        if missing_files:
            details.append("缺少或空的合同文件: " + ", ".join(missing_files) + "（先实际生成到输出目录）")
        raise RTError("原题 output_contract 尚未满足，不能发布为 success：" + "；".join(details) + "。若无法补齐请用非 success 状态并说明。")
    result["contract_audit"] = contract_audit
    write_json(out_dir / "result.json", result)
    emit({"status": "published", "out_dir": str(out_dir), "case_id": case_id, "declared_status": status, "qa_overall": report["overall"],
          "units": len(units_out), "evidence_items": len(evidence), "uncertainties": len(uncertainties), "artifacts": list(result["artifacts"].values()),
          "contract_audit": contract_audit,
          "note": "如原题 output_contract 还要求其它顶层字段，用 --extra-results 从实际结果提供后重新 publish，并逐项自检。"})
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="rt.py", description="证据锚定的科研文献双语翻译工作流；不调用模型、不编造译文。")
    p.add_argument("--version", action="version", version=f"rt.py {VERSION}")
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("prepare", help="从实际文本/Markdown/PDF 提取稳定编号和锚点")
    a.add_argument("--input", required=True, help="实际输入 txt/md/pdf")
    a.add_argument("--out-dir", required=True, help="工作目录，如 /app/work")
    a.add_argument("--format", choices=["auto", "text", "markdown", "pdf"], default="auto")
    a.add_argument("--source-language", default="und", help="实际源语言代码，如 en；不确定用 und")
    a.add_argument("--target-language", default="zh-CN")
    a.set_defaults(func=cmd_prepare)
    a = sub.add_parser("terms", help="仅生成术语候选草稿，需 Agent 人工核对并填写译名后锁定")
    a.add_argument("--source", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--limit", type=int, default=36)
    a.set_defaults(func=cmd_terms)
    a = sub.add_parser("batches", help="按字符/单元上限切翻译批次并生成 brief")
    a.add_argument("--source", required=True)
    a.add_argument("--glossary", required=True)
    a.add_argument("--out-dir", required=True)
    a.add_argument("--max-units", type=int, default=12)
    a.add_argument("--max-source-chars", type=int, default=8000)
    a.set_defaults(func=cmd_batches)
    a = sub.add_parser("record", help="解析 @@UNIT U0001@@ 答案文件并合并到 translations.jsonl.txt")
    a.add_argument("--answer", required=True)
    a.add_argument("--translations", required=True)
    a.add_argument("--source", default=None)
    a.add_argument("--status", choices=["translated", "preserved", "partial", "uncertain"], default="translated")
    a.add_argument("--note", default=None)
    a.set_defaults(func=cmd_record)
    a = sub.add_parser("check", help="运行覆盖、术语、数字、引用、公式、否定/模糊等检查")
    a.add_argument("--source", required=True)
    a.add_argument("--glossary", required=True)
    a.add_argument("--translations", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--strict", action="store_true", help="warning 也返回非零，便于严格 CI")
    a.set_defaults(func=cmd_check)
    a = sub.add_parser("publish", help="组装 result.json、双语 Markdown 与审计文件")
    a.add_argument("--source", required=True)
    a.add_argument("--glossary", required=True)
    a.add_argument("--translations", required=True)
    a.add_argument("--out-dir", required=True)
    a.add_argument("--case", default=None, help="/input/case.json；用于保留真实 case_id 与合同参考")
    a.add_argument("--case-id", default=None, help="case.json 中找不到时的实际输入标识")
    a.add_argument("--status", choices=["success", "partial", "uncertain", "refused"], default="success")
    a.add_argument("--reason", default=None)
    a.add_argument("--extra-results", default=None, help="原题 output_contract 要求的附加顶层字段 JSON")
    a.add_argument("--contract-manifest", default=None, help="JSON: required_fields（顶层键名）与/或 required_files（输出目录相对路径）")
    a.add_argument("--changes", default=None, help="实际修订记录 JSON/JSONL（可选）")
    a.set_defaults(func=cmd_publish)
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except RTError as exc:
        print(f"rt.py error: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
