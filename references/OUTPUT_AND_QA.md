# 输出合同与质检口径

本文件是 `SKILL.md` 的展开参考。`rt.py 1.2.0` 的持久化格式版本分别为 `rgt.source_map/v1`、`rgt.glossary/v1`、`rgt.qa/v1`、`rgt.result/v1`。实际案例的 `task.md`/`case.json` 合同始终优先。

## 1. 工作区文件

| 路径 | 产生者 | 用途 |
|---|---|---|
| `/app/work/source_map.json` | `prepare` | 实际原文单元、稳定编号、kind、锚点与抽取警告 |
| `/app/work/glossary.draft.json` | `terms` | 仅算法候选；不是术语决策，也不含自动译文 |
| `/app/work/glossary.json` | 翻译 Agent 审阅编写 | 真正术语表；只有 `status=locked` 且 `target_term` 非空才强制 |
| `/app/work/batches/brief_batch_XXXX.md` | `batches` | 当前批原文、命中术语、相邻边界与输出格式 |
| `/app/work/batches/answers/batch_XXXX.md` | 翻译 Agent | `@@UNIT U0001@@` 标记的人工撰写译文 |
| `/app/work/translations.jsonl.txt` | `record` 反复合并 | 每行一个单元的 `unit_id/target_text/status/notes/uncertainties/...`；内容为 JSON Lines，后缀用 `.txt` 符合文本资源白名单 |
| `/app/work/qa_report.json` | `check`/`publish` | error/warning/info、问题定位、覆盖率、术语命中统计、方法局限 |
| `/app/work/changes.jsonl` | 翻译 Agent | 真实发生的修订/术语决策/QA 复核记录，可传 `publish --changes` |
| `/app/work/extra_results.json` | 翻译 Agent | 实际任务合同额外顶层字段的映射，可传 `publish --extra-results` |
| `/app/output/result.json` | `publish` | 最终主结果与完整审计信封 |
| `/app/output/translated_bilingual.md` | `publish` | 阅读/复核友好的逐段双语 Markdown |
| `/app/output/glossary.json` | `publish` | 本次实际使用的术语表副本 |
| `/app/output/qa_report.json` | `publish` | 当前译文状态的 QA 报告 |
| `/app/output/source_map.json` | `publish` | 本次实际原文/锚点证据副本 |
| `/app/output/translations.jsonl.txt` | `publish` | 可继续编辑的逐段译文状态；UTF-8 JSON Lines 正文 |

这些是**运行时产物**；参赛 Skill 提交包只包含文本型 Skill、参考文档、脚本、测试及明确标注的合成示例，不包含隐藏案例的预制译文。

## 2. `result.json` 字段（默认信封）

| 字段 | 含义 |
|---|---|
| `schema_version` | `rgt.result/v1` |
| `case_id` | 来自实际 `case.json` 的标识；没有依据时脚本报错，不用占位假值 |
| `status` | `success / partial / uncertain / refused` 之一，须与 QA/覆盖一致 |
| `status_reason` | 非 success 时必填的真实原因；success 为 null |
| `source_document` | 实际路径、格式、语言、抽取工具/警告、范围说明 |
| `main_result` | `type/direction/unit_count/units/glossary`；主体是逐段对齐 |
| `main_result.units[]` | `unit_id/kind/source_text/target_text/translation_status/anchor/locked_terms_hit/notes/revision`（按实际存在） |
| `main_result.glossary` | 原始术语条目（含证据定位与状态） |
| `evidence[]` | `evidence_id/unit_id/relation/source_quote/anchor`：每段引句支持对应译文对齐，可回原文复核 |
| `uncertainties[]` | 译者标出的不确定/部分/未译、未锁定 proposed 术语、非 success 状态原因等；不把猜测写成事实 |
| `qa` | 当前 QA overall、计数、覆盖、术语摘要、受保护记号保留率、报告文件名与限制声明 |
| `run_status` | 本次运行状态、reason、实际完成时间、工具版本、产物状态、`translation_revisions` 实际修订次数；`official_score` 永远为 null，不宣称平台评分 |
| `change_log[]` | 实际修订/汇编记录；`record` 标出的 revision>1 自动进入记录，publish 追加真实汇编动作 |
| `artifacts` | 输出文件名映射；额外合同文件需自己补到实际交付目录并核对 |
| `input_output_contract_reference` | 仅当输入 case.json 有 `output_contract` 时原样参考；**参考不等于已实现合同字段** |
| `contract_audit` | 实际声明字段/文件的满足审计：`recognized/declared_required_fields/missing_required_fields/required_files/missing_required_files/extra_results_supplied/satisfied`；只要识别到必需字段，`success` 缺失即拒发 |
| `glossary` 等额外顶层键 | 只能由实际合同要求的 `--extra-results` 合并，不能覆盖保留字段 |

### 接入真实 `output_contract`

先读 `/input/task.md`/`case.json`，把要求的字段名/层级列成清单，再把真实翻译、证据、状态值放入 `/app/work/extra_results.json`。`publish` 会从 `case.json.output_contract` 的 `required_top_level_fields/required_fields/required/fields/properties` 等常见声明中自动识别顶层字段名；也可在 `/app/work/contract_manifest.json` 显式写 `{"required_fields":["真实字段A"],"required_files":["任务要求的相对输出文件名.md"]}` 并用 `--contract-manifest` 传入。自动识别或 manifest 只要识别到要求，`success` 时缺字段/缺非空文件就直接 exit 2；`contract_audit.satisfied` 记录结果。非 success 可如实发布但审计仍列缺项。例如实际合同（不是示例）要求顶层 `answer_zh`、`glossary_map`、`limitations`，则可用：

```json
{
  "answer_zh": "实际完整译文（从已定稿译文组装，不另编内容）",
  "glossary_map": {"实际英文术语": "实际锁定译名"},
  "limitations": ["实际存在的限制，如某页模糊"]
}
```

```bash
python3 "$SKILL_DIR/scripts/rt.py" publish ... --extra-results /app/work/extra_results.json --contract-manifest /app/work/contract_manifest.json
```

`extra_results.json` 是顶层对象；不能覆盖 `schema_version/case_id/status/status_reason/main_result/evidence/run_status/change_log`。如果合同要求别的文件名/目录，先将同一真实结果另存到指定位置（可在 manifest 的 `required_files` 列出由脚本检查非空），并保留默认审计文件。若合同规定的必填字段名与保留字段冲突，应人工构造满足原合同的最终文件并保留本 Skill 的审计证据，不可假装默认信封已满足。自动识别覆盖常见字段声明；特殊嵌套格式请在 manifest 明确写出实际顶层键，不能编造字段内容。

`run_status.official_score=null` 是故意设计：官方得分只由平台 `playground status` 返回，翻译 Agent 和本地脚本不填、不推算、不虚报。

## 3. `translations.jsonl.txt` 记录

最小：`{"unit_id":"U0001","target_text":"完整译文"}`（`status` 缺省为 `translated`）。

可选字段：

- `status`: `translated | preserved | partial | uncertain | not_translated`。
  - `translated`：有真实非空译文；
  - `preserved`：公式/代码/文献原文等确需形式保留的单元，需确属该类型；
  - `partial`：有部分译文但确知缺失，需 `notes`/`note` 说明；
  - `uncertain`：已给译文但有疑点，建议带 `notes` 与 `uncertainties` 字符串列表；
  - `not_translated`：可为空但必须附 `notes`/`note`，视为局部失败，不得整体报告 success。
- `notes`/`note`: 单条译者说明，会进入 publish 的 uncertainties。
- `uncertainties`: 字符串列表，进入全局 uncertainties。
- `writer`: record 写入来源，仅供审计。
- `revision`: 真实修订号，首次记录为 1；同 ID 的文本/状态/说明变化后再次 record 自动加 1，未变化不增。`last_change` 为 created/revised/unchanged，`last_edited_at` 为实际记录时间；publish 将真实修订写入 change_log 与 run_status.translation_revisions。

若用 `record --status uncertain` 写入整份答案，则整批单元都标 uncertain；更精确做法是记录后用 JSON 编辑单条。改错/重译后再次 `record` 同一 ID 会替换 `target_text` 并把状态设回该次 `--status`（默认 translated）；清掉不再真实的旧 note/uncertainty，以免结果自相矛盾。

## 4. QA 级别与问题代码

`overall=fail` 当且仅当至少一个 `error`；有 `warning` 无 error 是 `pass_with_warnings`；均为零是 `pass`。`info` 不阻断。`check` 默认 error 返回 1；`--strict` 时 warning 也返回 1。`publish --status success` 有两道硬门槛：① `overall` 不能为 fail；② **所有原文单元必须非空且状态只能是 translated/preserved**，且原题合同识别到的 required_fields/required_files 必须满足；否则 exit 2。非 success 必须给 reason，允许诚实发布部分/失败状态及完整 QA 报告。`uncertain/partial/not_translated` 非空不能借 warning 绕过第一道门。

**v1.1 起的分层原则（v1.2 延续）：** 缺段、未知 ID、空/占位译文、锁定术语完全漏译/撞禁用译法、确定的数字/单位/公式/引用缺失仍是阻断 error；语言表层可能是等价改写的启发式（术语同义复现次数、否定/模糊/方向/相关因果/only）改为 warning 供逐句复核，避免把自然中文误杀为 partial。若术语条目设置 `occurrence_enforcement:"strict"`，该条的重复出现次数不足会升级 error；默认 warning。

| 级别 | code（节选，脚本为准） | 含义/处理 |
|---|---|---|
| error | `missing_unit`, `extra_translation_id`, `empty_target`, `placeholder_target` | 覆盖/空译文/占位；补译真实原文或诚实标 not_translated+原因并整体降级 |
| error | `glossary_locked_without_target`, `glossary_conflicting_targets` | 术语锁定无译名或同源冲突；先修术语表 |
| error | `glossary_term_missing`, `glossary_forbidden_target` | 源命中但整单元未用锁定/允许译名，或用了锁定禁译；用正确术语回填 |
| warning（可选 strict error） | `glossary_term_occurrence_shortfall` | 有首选译名但出现次数少于源命中；可能自然代词/省略，须逐句核对；`occurrence_enforcement:"strict"` 时升级 error |
| info | `glossary_allowed_alternative` | 用了预先允许的等价译名；复核是否真有必要且全篇一致 |
| error / warning | `number_missing_or_changed` / `number_added_or_changed` | 数字或百分号丢失/改动为阻断；多出数字须核对是否擅增/格式影响 |
| error / warning | `unit_symbol_missing_or_changed` / `unit_symbol_added_or_changed` | 相邻常见单位符号丢失/改变为阻断；多出/换单位须复核 |
| error / warning | `formula_or_latex_missing_or_changed` / `formula_added` | 公式或 LaTeX 片段缺失/改动为阻断；多出须查是否擅加符号 |
| error / warning | `citation_marker_missing_or_changed` / `citation_marker_added` | 比较前规范化全半角括号/逗号/横线；方括号数字缺失/改动 error，作者年按首作者姓氏+年份集合比对（允许 et al.→等），仅 warning；多出 warning |
| warning | `acronym_not_visibly_preserved` | 正文大写缩写未原样出现；核对领域惯例、首次展开位置，标题全大写不计 |
| warning | `negation_cue_missing`, `negation_cue_added`, `negation_cue_count_shortfall` | 词表启发式；中文可自然合并多个否定或使用“不同/非常/是否”等非否定词形，均只 warning，须逐句核对范围 |
| warning | `hedge_or_evidential_cue_missing`, `hedge_cue_count_shortfall` | 源有 may/suggest 等而译文无/少于弱化语；核对证据强度，不升格 |
| warning | `direction_cue_missing`, `direction_cue_reversed` | 增减词面；increased survival↔降低死亡风险、reduced mortality↔提高生存率等可等价改写，只提示人工核对不阻断 |
| warning | `causality_upgraded`, `causality_downgraded`, `causality_cue_missing`, `causality_cue_added`, `association_cue_missing` | 相关/因果词表；关系/伴有/关联等自然译法计入关联，可能有未覆盖表达，只提示核对 relation 是否保持 |
| warning | `restrictive_only_cue_missing` | 源有 only/solely/exclusively，译文未检出仅/只/唯等；人工核对排他范围 |
| warning | `length_ratio_outlier` | 汉字/源词比异常（过短可能漏译、过长可能扩写）；正文短标题/公式/代码/文献行/表行跳过 |
| warning/info | `unit_not_translated`, `partial_without_note`, `unit_marked_partial`, `unit_marked_uncertain`, `unknown_translation_status` | 状态与说明需诚实一致；不一定阻断局部，但整体不能报 complete success |

## 5. 自动 QA 的能力边界

确定性质检用于防“低级但致命”的漏项，**不是语义充分证明**：

- 数字比较会将全角数字/百分号、千分位、等价小数/科学计数写法归一（`1,000`=`1000`、`50％`=`50%`、`10⁴`=`10^4`）并保留负号（`−5%`≠`+5%`）。不识别中文数词（建议保留阿拉伯数字）、拼写 units、复杂公式整体求值或基数/序数转换。多出的数字也可能是擅增，必须人工确认。
- 单位自动核对常见多字符符号（mM、pF、nF、mg、ms、μL、°C、%）**以及紧邻数字的单字母符号**（g、L、m、s、M 等，1990s 不算秒）并规范化词头大小写；英文拼写单位可合理翻译，留给人工量纲复核。试剂名称/基因名里的数字也会被当数字核对，不能擅自改写法。
- 引用覆盖方括号数字与简单作者年括号式，作者年保留首作者姓氏+年份，方括号引用缺失是 error、作者年缺失仅为 warning；上标数字引用若在纯文本抽取中退化为普通数字，必须对原页/版式核对，不能仅信自动结果。
- 公式保护显式 `$...$`/`$$...$$`/`\(...\)`/`\[...\]` 与部分 LaTeX 命令；常见希腊字母宏↔Unicode 字母视作等价，其他缺失/改动 error。图片化公式、被打乱的上下标、没有定界符的变量、货币美元符号等仍需实际视觉/OCR 与人工核对。
- 否定/模糊语是词表线索，可能误报或漏报；脚本对否定只按单元判定（同单元另一句的否定可能掩盖这一句缺失），所以每句范围、弱化/模糊词、因果/让步、指代、限定、比较方向必须人工检查。
- **关系守卫不是语义证明。** direction/causality/only 检查是词表启发式，全部只产生 warning，原因包括等价改写（提高生存率 vs 降低死亡率）、同义表达未覆盖（如关系/伴有）、词形多义（light-driven 非因果）。v1.2 用真实开放论文试点补入“促成/助长/加剧”、区分“不同/不同意”、归一复数缩写；仍不能因 warning 为 0 推断关系正确，也不能为消 warning 而改坏自然译文；需在 notes/变更记录说明真实判断。
- 术语仅强制 `locked` 且有目标；`proposed` 只是候选，不参与覆盖。精确字符串匹配要求显式采用首选（或 allowed），会提示缩写/词形；不同语境本当异译的词不要鲁莽锁同译名。术语统计只证明形式命中，不证明概念正确、概念等值或译名本身正确。
- `qa_report.preservation` 给出非空已译单元的 numeric_tokens/unit_symbols/formula_tokens/citation_markers 源总数、缺失改动数、保留总数与保留率；它可作可复核量化证据，但分母只含已评估非空单元，漏译由 coverage 单列，且不证明语义。
- 长度比是粗略捕获漏译/扩写的 warning，短句可能误报，省略/扩写也可能在阈值内。覆盖检查证明有非空译文，不证明它翻对了整段。

## 6. 人工语义复核表（每单元第二遍）

| 检查 | 自问 |
|---|---|
| 完整性/无增 | 每个限定从句/插入语/例子/转折都有吗？有没有原文没说的因果、评价、结论？ |
| 否定范围 | not/never/without/no evidence 的否定对象对吗？没有把“无显著差异”写成“相同/有效”？ |
| 情态/证据强度 | may/might/suggest/associated 仍是可能/提示/相关，还是被升成 proves/causes？ |
| 指代 | it/this/they/former/latter 的中文指代对象与原文一致？代词歧义是否重复名词？ |
| 比较/数量 | 比较对象、方向、基线、only/at least/all/some、增减、倍数、范围端点都对？ |
| 数字/单位 | 数字、符号、%±CI、n、p、单位词头大小写及量纲都对；没有擅自换算/舍入？ |
| 公式/引用/图表 | 公式逐字符保真；[n]/作者年不 shuffle；Figure/Table/Eq 标签与编号对应；题注/表头不漏？ |
| 术语 | 标题/摘要/正文/图注/结论同一 preferred；未锁定的新术语有依据或标不确定；缩写首次展开准确？ |
| 中文可读性 | 中文是否清晰、少翻译腔，同时没因顺口省略主语/否定/范围？ |

发现不确定：能查原文/版式/标准术语就查；查不到则保留可复核译文并向 `notes/uncertainties` 明示，不把推断伪装成报告事实。
