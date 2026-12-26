# 字段字典 · `nanopub-evidence-ledger/1.0`

本字典与 `scripts/nanopub.py` v1.1.0 配套（schema 常量仍为稳定的 `1.0`）。`R` 表示必需字段；允许额外字段，但不得改变这里的语义。真实运行中 `example_only` 省略或为 `false`；示例包为 `true`。

**v1.1 的节奏：** 先按实际任务交付；断言通常 3–8 条（聚焦问题）或 8–15 条（宽泛发现总结），不把示例的 20 条当配额。可用 `locate` 时记录完整哈希/偏移；工具不可用或预算紧时，仍保留逐字 quote 与真实的人类可读定位，把不可计算的数值字段置 `null` 并在 `quality_checks` 如实记 `not_run`，不要猜。数值锚点为 null 会产生 warning（不是 success 的机检证据），源码仍可校核。

## 1. 根对象

| 字段 | 类型 / 约束 | 定义 |
|---|---|---|
| `schema_version` R | 常量 `nanopub-evidence-ledger/1.0` | 本文档描述的导出格式版本。 |
| `example_only` | boolean | 仅示例/演示为 `true`；正式案例输出省略或 `false`。 |
| `case_id` R | 非空字符串或整数 | 从实际输入 `case.json` 的 `case_id`/`id` 或任务明确给定的标识复制；不得用示例 ID 代替。 |
| `status` R | `success` / `partial` / `cannot_determine` / `refused` / `failed` | 见 §8。 |
| `status_reason` R | 非空字符串 | 具体说明为何是该状态，尤其是缺口/边界。 |
| `main_result` R | object | `summary` 为直接回答（非空）；`key_assertions` 为支撑主结果的 assertion_id 数组；可有 `requested_fields`。原始契约要求的字段同时放根级。 |
| `sources` R | array | 每篇实际读取的材料一条来源记录；见 §2。 |
| `assertions` R | array | 可独立判真假的断言；见 §3。 |
| `uncertainties` R | array | 未报告、歧义、冲突、缺元数据等；无则 `[]`。见 §5。 |
| `not_supported_claims` R | array | 考虑过但未升级为 assertion 的候选；元素含 `text`,`reason`,`closest_evidence_ids`。无则 `[]`。 |
| `conflicts` R | array | 真实矛盾；元素至少含 `id`,`assertion_ids`,`description`,`status`。无则 `[]`。不要把普通不确定性写成冲突。 |
| `scope` R | object | `requested_task`（实际任务）、`included_sources`、`included_sections`、`excluded`、`selection_rationale`。 |
| `quality_checks` R | array | 实际做过的检查，每项含 `check`,`method`,`result`,`notes`（notes 可空）。验证器通过前不得写 pass。 |
| `change_log` R | array | 实际修订，`revision`（整数）与 `change`（非空）。 |
| `run` | object | 可含 `skill_name`,`skill_version` 及实际 runner；不得伪造。 |

原始 `output_contract` 的每个根字段必须原样保留。若本账本字段与原始约定同名但语义不同，优先遵守原始契约，并把本文档的账本放入自己的约定字段；在 `quality_checks` 或 `status_reason` 说明。不得偷偷重命名契约字段。

## 2. `sources[]`

| 字段 | 类型 / 约束 | 定义 |
|---|---|---|
| `source_id` R | 唯一非空字符串，如 `SRC-001` | 本结果内的来源键。 |
| `title` | 字符串或 `null` | 来源实际标题；没有则 null + uncertainty。 |
| `authors` | 字符串/对象数组；可为 `[]` | 实际署名；不要补造。 |
| `year` | 整数或 `null` | 实际发表/发布年份。 |
| `venue` / `version` / `license` | 字符串或 `null` | 期刊/ venue、版本/发布日期、许可；来源未述则 null。 |
| `retrieved_at` | ISO 日期/时间字符串或 `null` | 实际访问/读取日期；示例用实际访问日期。 |
| `identifiers` R | object | 至少含键 `doi`,`pmid`,`pmcid`,`url`；值可为 null。可加 `isbn`,`arxiv`,`internal_id`。 |
| `artifact` R | object `{path, sha256}` | `path` 是实际读取的 `/input/...` 文件（示例里可为相对 result 的 artifact）；`sha256` 是原文件字节的 64 位小写十六进制 SHA-256。 |
| `snapshot` R | object `{path, sha256, normalization, extraction_method}` | `path` 相对 `result.json` 所在目录；`sha256` 为该 UTF-8 文本文件的字节哈希；后两项写真实处理。 |

## 3. `assertions[]`

| 字段 | 类型 / 约束 | 定义 |
|---|---|---|
| `assertion_id` R | 全局唯一，如 `NP-001` | 稳定标识。 |
| `text` R | 非空字符串 | 独立的单条可判真假断言；通常一句；保留语气、条件、群体、时间、范围；不得整段摘要。语言默认跟源文/任务；若任务要翻译，可另设译文，但不要用译文替代原引文。 |
| `claim_type` R | 枚举 | `observation` 观察/测量；`association` 关联；`causal` 因果；`comparative` 比较；`quantitative` 定量/性能；`mechanistic` 机制；`definition` 定义；`methodological` 方法；`limitation` 限制；`negative_result` 阴性/否证；`other`。 |
| `subject` R | entity object | 关系主体；见 §4。 |
| `predicate` R | `{text, relation}` | `text` 保留原文关系词/短语；`relation` 必须来自 `assets/relation_vocabulary.json`，否则 `other` + `text`。方向为 `subject --relation--> object`。 |
| `object` R | entity object | 关系客体/结果/比较者；无明确对象时写一个忠实名词短语，不用 `null` 吞掉关系。 |
| `polarity` R | `positive` / `negative` / `mixed` / `uncertain` / `not_applicable` | 断言极性；“没有关联/不保证”是 `negative`。不确定性放 `modality`，不要伪造成 `mixed`。 |
| `qualifiers` R | object | 始终存在，即使值均 null。推荐键：`population`,`condition_or_context`,`time_or_stage`,`modality`,`scope`,`measurement`。值可为字符串、数字、列表或 null；不要埋没改变真值的条件。 |
| `attribution` R | `current_study` / `cited_background` / `general_background` / `metadata` / `not_applicable` | 谁的断言。当前论文引用别人的结果必须标 `cited_background`。 |
| `evidence` R | 非空数组 | 支撑该断言的最小充分逐字证据；见 §4。没有可绑定证据就不要放入 assertions。 |
| `source_ids` R | 非空字符串数组 | 必须含每条 evidence 的 `locator.source_id`，且指向 `sources[]`。 |
| `confidence` R | `{rating, basis}` | `rating` ∈ `high`/`moderate`/`low`；`basis` 是该条的具体提取把握依据，**不是**统计概率、不是 p 值、不是模型置信度。 |
| `limitations` | 字符串数组 | 必须存在（可空）；说明该断言不能推出什么、时间/条件/证据限制。 |

### Entity object

`{ "name": "...", "entity_type": "gene|disease|process|study|intervention|...", "identifiers": [] }`。
`name`、`entity_type` 非空字符串；`identifiers` 为数组，每项可为 `{"scheme":"GO","value":"GO:0006914","provenance":"原文/表位置"}`，仅用原文提供的标识。没有就 `[]`；不得从外部记忆补一个“看起来对”的 ID。`entity_type` 可使用领域词，没有固定闭集。

## 4. `evidence[]` 与 `locator`

| 字段 | 类型 / 约束 | 定义 |
|---|---|---|
| `evidence_id` R | 全局唯一，如 `EV-NP001-A` | 绑定这条证据实例。 |
| `quote` R | 非空字符串，必须逐字连续 | 从来源 snapshot 原样复制的原文片段；不改拼写、标点、否定、限定词。同一个断言证据跨不相邻位置时拆多个 evidence，不拼造省略号。 |
| `quote_sha256` R | 64 位小写 hex 或 `null` | 对 `quote` 的 UTF-8 字节做 SHA-256，可用 `locate` 得到；v1.1 工具不可用时可置 null（warning）。 |
| `locator` R | object | 可机检和人类可读的位置；见下。 |
| `support` R | `direct` / `indirect` / `background` | 引文是否直接明说、需推理、还是背景。见 SKILL §5。 |
| `rationale` R | 非空字符串 | 说明哪些词直接支持断言的哪部分；推断写清桥接步骤与缺口。 |
| `minimal_sufficient` R | boolean | 所选片段是否删除任何部分就不再充分/不完整。需真实检查；不要习惯性写 true。 |

`locator` 必需键（值可为 null）：

| 字段 | 定义 |
|---|---|
| `source_id` R | 指向 `sources[]`，并属于该 assertion 的 `source_ids`。 |
| `artifact` R | 必须与对应 `sources[].artifact.path` 完全一致。 |
| `section` R | 实际章节名/标题；没有标题可用输入给定标签。 |
| `paragraph` / `sentence` | 该章节内段落序号/段内句序（从 1 起）；不适用或不能判定时 null。不要伪造。 |
| `page` / `page_label` | PDF 物理页（1 起）与显示页码（如 `e123`）；没有分页的 md/txt 为 null。`page` 能用 snapshot 分页符检查就可机检。 |
| `table` / `figure` | 表/图编号；正文为 null。表内单元需在 rationale 说明表头、行、列。 |
| `char_start` / `char_end` R | 整数，或在未使用 locate 时两字段一起为 `null`（warning）。在规范化 snapshot 中为半开区间 `[start,end)`，单位是 Unicode 码点；必须 `snapshot[start:end] == quote`。 |
| `line_start` / `line_end` R | 整数，或与上面一起为 `null`。snapshot 的 1 起闭区间行号；必须与字符偏移一致。 |

## 5. 边界与审计字段

`uncertainties[]`：`{id, type, description, affected_ids, handling}`。
`type` ∈ `not_reported`,`ambiguous`,`conflicting`,`insufficient_evidence`,`metadata_missing`,`scope_limit`,`extraction_limited`,`other`。`handling` 写清已如何标记/降级，或需要用户补什么；不要只写“未知”。

`not_supported_claims[]`：`{text, reason, closest_evidence_ids}`；用于材料未报告、仅标题/摘要暗示、证据不足、过强外推的候选。

`conflicts[]`：`{id, assertion_ids, description, status}`。`status` 可用 `unresolved`/`resolved_by_scope`/`reported_as_conflict` 等自解释字符串。只有实际来源内容不相容才记冲突；不同研究条件不一不自动等于矛盾。

`scope`：`requested_task` 非空字符串；`included_sources`、`included_sections`、`excluded` 是数组；`selection_rationale` 非空字符串。明确选择范围避免假装读完整篇。

`quality_checks[]`：`{check, method, result, notes}`。建议至少一条 `schema_and_evidence_verification`（实际运行 validator 的最终报告）和一条 `semantic_audit`（逐条复核原子性、忠实性、证据充分性、边界）。`result` 要如实写 `pass`/`fail`/`not_run` 并说明。

`change_log[]`：`{revision, change, recorded_at?}`。至少记录初次组装；修订后追加，不覆盖历史。

## 6. 受控关系词表

以 `assets/relation_vocabulary.json` 为准（v1.0，含方向规则与定义）。它不是 OWL/RDF 本体，不声称替代正式 Nanopublication 的 RDF 结构；它是本 Skill 的轻量可读、可验证语义层。不得把 `associated_with` 强写成 `causes`；不得把 “can/may” 写成确定因果。没有合适标签就用 `other`，在 `predicate.text` 与 rationale 保留原文。实体 ID 只写来源明确给出的；普通论文没有稳定标识符时 `identifiers: []` 是诚实的。

## 7. 示例与空值

- 正式运行的 null：应在 `uncertainties` 或 `limitations` 解释该缺口；不是错误本身。
- `[]` 是“确实没有/不适用”；null 是“未报告/无法取得”。不要用空字符串、`"N/A"`、`"unknown"` 混同。
- 示例输出中 `example_only: true`；正式输出不得带示例来源、示例 ID 或示例引文。

## 8. 状态语义

| status | 必须满足 |
|---|---|
| `success` | 实际任务的可交付内容完整；关键结论均有证据并可机检；无未处理的关键冲突/缺口。 |
| `partial` | 有真实可用部分；某些请求字段、材料、证据范围或元数据缺失，原因与接管位置明确。 |
| `cannot_determine` | 材料可读，但已读证据不足以判定所问结论；不把猜测写成事实。 |
| `refused` | 因明确政策/资格原因拒答；`status_reason` 说明范围。 |
| `failed` | 没有可交付结果（技术失败等）；若已有部分结果应 prefer `partial` 并保存。 |

验证器检查结构与引文可回放，不替代人工对科学忠实性和完整性的判断。
