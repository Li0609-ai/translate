# 最小调用示例（SYNTHETIC EXAMPLE ONLY）

> **重要：整个示例是完全自造的软件教学材料。** 文中的“光驱动离子门”、名称、统计值（n=24、0.72±0.04 等）、公式、Table 1/Figure 1 与 `[1]` 都是虚构的；它既不是真实论文/实验，也不是 Playground 的正式固定案例、白板或官方评分结果。`[1]` 不对应任何真实文献。示例只演示接口、双语对齐、术语锁定、证据和 QA；不得把这些数字当科学事实或把示意输出当正式答案。

## 1. 输入

| 文件 | 说明 |
|---|---|
| `input_en.md` | 1 页、7 个结构单元的合成英文微型文本：标题、摘要标题/正文、模型标题/带三个行内公式的正文、含 Table 1/Figure 1/`[1]` 的表题与参数段、声明段。含统计数字、单位 mM/pF/ms、否定和情态 may。 |
| `task.example.md` | 示例任务：整篇译成简体中文，输出逐段双语对照、锁定术语、证据定位、状态和不确定性。 |
| `case.example.json` | 仅示例的 `case.json`。`case_id=SYNTHETIC-EXAMPLE-ONLY`，声明 `output_contract.required_top_level_fields` 以便演示 `--extra-results`。 |
| `extra_results.example.json` | 示例合同要求额外提供的顶层 `glossary/example_only/example_disclaimer`；内容取自真实示例术语表，仅用于演示合同接入。 |

## 2. 调用方式

在 Skill 根目录（评测时是 `/skills/weekly-skill`）执行。设 `PY=python3`；本机没有 `python3` 时用实际 Python 3 的路径。下面把工作目录写到系统临时目录，已有 `example_output/` 不会被覆盖。

```bash
PY=python3
SKILL=.                         # 评测时改为 /skills/weekly-skill
WORK="$(mktemp -d)"

# 1) 原文 → 稳定单元/锚点（7 units；以下是自造输入的预期统计）
$PY "$SKILL/scripts/rt.py" prepare --input "$SKILL/examples/minimal/input_en.md" \
  --out-dir "$WORK" --format markdown --source-language en --target-language zh-CN

# （可选）看算法候选草稿；候选需人工核对，不能直接当最终术语
$PY "$SKILL/scripts/rt.py" terms --source "$WORK/source_map.json" \
  --out "$WORK/glossary.draft.json" --limit 20

# 这里使用已人工审阅的示例术语表（实际任务应由你对真实原篇编写）
# 2) 生成有界批次 brief
$PY "$SKILL/scripts/rt.py" batches --source "$WORK/source_map.json" \
  --glossary "$SKILL/examples/minimal/example_output/glossary.json" \
  --out-dir "$WORK/batches" --max-units 6 --max-source-chars 3800

# 3) 人工翻译后写答案文件。示意答案已在 example_output/translations.jsonl.txt；
#    真实任务请读每个 brief_batch_*.md 并亲自逐句翻译。例如一个答案文件：
cat > "$WORK/batches/answers/batch_0001.md" <<'EOF'
@@UNIT U0001@@
（这里只写本单元的真实完整译文）
@@UNIT U0002@@
（...）
EOF
# 合并：$PY "$SKILL/scripts/rt.py" record --answer <answer.md> \
#   --translations "$WORK/translations.jsonl.txt" --source "$WORK/source_map.json"

# 4) 对随包示意译文重跑确定性质检（应 exit 0，overall=pass）
$PY "$SKILL/scripts/rt.py" check \
  --source "$SKILL/examples/minimal/example_output/source_map.json" \
  --glossary "$SKILL/examples/minimal/example_output/glossary.json" \
  --translations "$SKILL/examples/minimal/example_output/translations.jsonl.txt" \
  --out "$WORK/qa_report.json"

# 5) 组装（示例合同要求额外顶层字段；缺这些字段时 success 会被合同闸拒绝）
$PY "$SKILL/scripts/rt.py" publish \
  --source "$SKILL/examples/minimal/example_output/source_map.json" \
  --glossary "$SKILL/examples/minimal/example_output/glossary.json" \
  --translations "$SKILL/examples/minimal/example_output/translations.jsonl.txt" \
  --out-dir "$WORK/example_output" \
  --case "$SKILL/examples/minimal/case.example.json" --status success \
  --extra-results "$SKILL/examples/minimal/extra_results.example.json"
```

`publish` 会从真实 `case.json.output_contract` 自动识别常见 required fields；本示例缺少 `--extra-results` 时识别到缺 `glossary/example_only/example_disclaimer` 会 exit 2、不写最终 `result.json`。补齐后 `contract_audit.satisfied=true`。真实任务若合同是特殊嵌套格式，写 `contract_manifest.json` 并用 `--contract-manifest` 显式列出真实字段/必须存在的相对输出文件；不要把示例字段名套到正式案例。

## 3. 示意输出（EXAMPLE ONLY）

`example_output/` 是本 Skill 在合成输入上实际运行并发布的结果；**所有 output 都是示例，不是正式测试输出**。仅把本机绝对输入路径规范成相对 `examples/minimal/input_en.md` 便于分享，其余数值/译文/QA 未改。

| 文件 | 示意内容 |
|---|---|
| `result.json` | `case_id=SYNTHETIC-EXAMPLE-ONLY`；`status=success`；7 个 units、7 条证据、4 条锁定术语、0 个不确定性；`run_status.official_score=null`、`run_status.translation_revisions=0`。示例合同附加字段及 `contract_audit.satisfied=true` 也在。 |
| `translated_bilingual.md` | 可读的逐段原文/译文、稳定 U0001–U0007、页/段/小节及锁定术语依据定位。 |
| `qa_report.json` | 真正运行得到：`overall=pass`，error=0、warning=0、info=0；覆盖 7/7；锁定术语 4 个；9 个“单元×术语”命中全部使用首选译名（覆盖率 1.0）；`preservation` 显示数字/单位/公式/引用保留率均 1.0。 |
| `glossary.json` | 示例人工锁定的 T001–T004 及证据/禁用错译。 |
| `source_map.json` | 7 个源单元、实际页/段/行锚点、提取统计。 |
| `translations.jsonl.txt` | 可编辑的最终译文记录（正文仍是 UTF-8 JSON Lines；`.txt` 后缀用于静态资源白名单）；`notes/writer` 只作审计。 |

示意输出的关键片段（与 `example_output/result.json` 一致）：

```json
{
  "case_id": "SYNTHETIC-EXAMPLE-ONLY",
  "status": "success",
  "main_result": {"type": "unit_aligned_bilingual_translation", "unit_count": 7},
  "qa": {"overall": "pass", "counts": {"error": 0, "warning": 0, "info": 0}},
  "example_only": true
}
```

示意 U0003 的对照（仅展示输出格式与翻译口径）：

- 原文：`... the mean open probability was 0.72 ± 0.04 under blue light ... We did not observe opening in the absence of the cofactor.`
- 译文：`……蓝光下的平均开放概率为 0.72 ± 0.04……在辅因子不存在时，我们未观察到开放。`
- 锚点：page 1 / paragraph 3 / section Abstract；命中 T001 光驱动离子门、T002 开放概率、T003 辅因子、T004 蓝光（U0003 四条全用首选）。
- 证据：`result.json` 的 `evidence` 中 `E-U0003` 绑定同一原文引句与锚点。

## 4. 不是“只放行”：故意缺陷演示

`checks/defect_demo.broken_translations.jsonl.txt` 从干净示例故意引入**仅用于测试**的错误；`checks/defect_demo.qa_report.json` 是实际检查结果（exit 1）。

- `overall=fail`，**error=7，warning=9**（v1.1 起把可能出现自然等价改写的语义启发式归为 warning；结构/术语全漏或禁用/受保护记号缺失仍阻断）。
- 注入的例子：把锁定译名 `光驱动离子门` 改成禁用 `光控离子门`；把 `0.72` 改成 `0.70`；同一 U0003 的 blue light 第二次不写蓝光（术语出现次数不足）；把“未观察到……不存在时”改成肯定“观察到了……存在时”；把 `may` 改成“一定”、把“不能确立”“未测试”等否定删掉；把 `$E_{\mathrm{rev}}$` 改成 `$E$`；把 `[1]` 改成 `[2]`；把 `5 pF` 改成 `5 nF`。
- QA 实际抓到 7 个 error：`glossary_term_missing`、`glossary_forbidden_target`、`number_missing_or_changed`×2、`unit_symbol_missing_or_changed`、`formula_or_latex_missing_or_changed`、`citation_marker_missing_or_changed`；9 个 warning：`glossary_term_occurrence_shortfall`、`negation_cue_missing`×2、`hedge_or_evidential_cue_missing`、`number_added_or_changed`×2、`unit_symbol_added_or_changed`、`formula_added`、`citation_marker_added`。`preservation` 保留率：数字 12/14、单位 4/5、公式 2/3、引用 1/2，直接量化缺陷影响。
- 重现实跑：

```bash
PY=python3; SKILL=.
$PY "$SKILL/scripts/rt.py" check \
  --source "$SKILL/examples/minimal/example_output/source_map.json" \
  --glossary "$SKILL/examples/minimal/example_output/glossary.json" \
  --translations "$SKILL/examples/minimal/checks/defect_demo.broken_translations.jsonl.txt" \
  --out /tmp/defect_qa_report.json
# 预期 stdout 的 status=fail 且 exit 1；属故意失败，不是交付译文。
```

还可运行 `python3 -m unittest discover -s tests -v`：15 个测试会检验干净稿通过、上述缺陷被检出、`publish --status success` 对 QA fail/uncertain/合同缺字段均拒绝（exit 2）、补齐合同后可成功、带 reason 的 `partial` 可如实发布、启发式不误阻断等价改写、数字千分位/全角/负号/单字母单位/科学记数格式、希腊公式宏与不规则术语复数、真实论文试点促成的否定语境/复数缩写/因果表达、引用全半角/作者年规范化、跨页锚点、record 修订号与合并不损公式、缺失单元阻断。**这些只证明软件功能/合成示例，不证明对隐藏正式案例的准确率；官方固定案例评分以平台状态为准。**
