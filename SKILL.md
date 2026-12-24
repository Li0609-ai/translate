---
name: evidence-grounded-paper-translation
description: Evidence-grounded bilingual scientific-paper translation with locked terminology, stable paragraph anchors, and deterministic QA. Use for translating a research paper, abstract, excerpt, table or caption into Simplified Chinese with verifiable source alignment, protected numbers/formulas/citations, and honest uncertainty.
---

# 证据锚定的科研文献翻译

## 0. 一句话定位

本 Skill 聚焦一个方向：**全篇一致、逐段可回溯的双语对照翻译**。脚本负责分段编号、携带上下文、保存答案和确定性质检；**译文必须由你阅读真实原文后逐句撰写**，脚本不会翻译，也不提供预制答案。先求准确、完整、术语稳定，再求中文流畅；绝不补造未报告的信息或分数。

三个不变量：

1. **只用实际输入。** `/input/task.md` 与 `/input/case.json` 是任务合同；论文或其节选必须从 `/input` 下实际文件读取。不要根据题目标签、常识或示例输出补造实验、数值、引用、图表或结论。
2. **每个实质原文单元都有可定位译文。** 稳定 `unit_id` 同时绑定原文、译文、页码/段落/小节锚点；不重排、不合并、不漏段、不重复。
3. **锁定术语与受保护内容真正被执行。** 不是把术语写在提示里：`target_term` 必须在每次命中的译文中显式出现；数字、单位符号、公式、引用标记由 `rt.py check` 回查。质检未通过不得发布为 `success`。

**本文件的通用默认规则从属于实际任务书。** 若隐藏任务指定了别的目标语言、范围、字段、文件名或审计要求，以实际任务书为准，并保留本 Skill 的证据定位、术语锁定与诚实状态原则。

## 1. 先读合同（不要先动笔翻译）

按顺序实际打开并阅读：

1. `/input/task.md`（含任务说明与输出字段/格式要求）；
2. `/input/case.json`（实际输入标识、材料位置、任务参数、`output_contract` 或模板）；
3. `/input` 下的真实材料。不要假设 PDF 内容、语言或页数。

用一份简短计划确定：`case_id` 的真实取值、源/目标语言、**准确范围**（全文？摘要？某节？）、必须输出哪些字段或文件、是否存在平台校验器。不要编造 `case_id`；找不到时检查嵌套字段，仍找不到再要求显式实际标识。

在整个运行中使用这些目录：`/app/work` 放中间状态，`/app/output` 放最终结果。设 `SKILL_DIR=/skills/weekly-skill`（本 Skill 的评测安装目录）。开始前检查：

```bash
python3 "$SKILL_DIR/scripts/rt.py" --version
```

需要 Python 3.10+；文本流程只用标准库。PDF 的 `prepare` 还需要环境已有的 PyMuPDF 或 pypdf；不存在时改用运行环境提供且实际可用的 PDF 抽取工具，不要把示例当成 PDF 解析结果。不要联网安装未知依赖，不要输出任何凭证。**先做环境快检**：查看 `/input` 实际材料和当前环境提供的 PDF/OCR/命令行工具；若只有抽取库而输出错序，回退到版式抽取，不要先手动重排原文。

## 2. 端到端命令地图

下面 `<material>` 是你从真实输入确认的材料路径。每完成一批就落盘，便于预算不足时诚实交付部分结果。

```bash
SKILL=/skills/weekly-skill
WORK=/app/work
OUT=/app/output

# ① 提取原文、稳定编号和锚点
python3 "$SKILL/scripts/rt.py" prepare --input "<material>" --out-dir "$WORK" \
  --source-language en --target-language zh-CN

# ② 自动术语候选只是草稿；由你核对、补译名并锁定，另存为 $WORK/glossary.json
python3 "$SKILL/scripts/rt.py" terms --source "$WORK/source_map.json" --out "$WORK/glossary.draft.json" --limit 36

# ③ 生成有界、带边界上下文和锁定术语的批次 brief
python3 "$SKILL/scripts/rt.py" batches --source "$WORK/source_map.json" \
  --glossary "$WORK/glossary.json" --out-dir "$WORK/batches" \
  --max-units 12 --max-source-chars 8000

# ④ 自己读 brief、逐句翻译、写带标记的答案；record 合并而不丢公式/换行
python3 "$SKILL/scripts/rt.py" record --answer "$WORK/batches/answers/batch_0001.md" \
  --translations "$WORK/translations.jsonl.txt" --source "$WORK/source_map.json"

# ⑤ 确定性检查；返回 1 表示有阻断 error，逐项修正后重查
python3 "$SKILL/scripts/rt.py" check --source "$WORK/source_map.json" \
  --glossary "$WORK/glossary.json" --translations "$WORK/translations.jsonl.txt" \
  --out "$WORK/qa_report.json"

# ⑥ 只在确实满足合同时发布。任何非 success 状态都必须有真实 reason
python3 "$SKILL/scripts/rt.py" publish --source "$WORK/source_map.json" \
  --glossary "$WORK/glossary.json" --translations "$WORK/translations.jsonl.txt" \
  --out-dir "$OUT" --case /input/case.json --status success \
  --extra-results "$WORK/extra_results.json" [--contract-manifest "$WORK/contract_manifest.json"] [--changes "$WORK/changes.jsonl"]
```

若 `python3` 不存在，用该环境实际可用的 Python 3 命令（例如 `python`）。不要把“脚本跑完”误当作“翻译正确”：脚本只做原文结构/规则核对，语义关系仍须你自己复核。

### 2.1 预算快路径（短摘要/节选 ≤12 单元且 ≤8000 源字符）

1. `prepare` 后直接读 `source_map.json`；**跳过 `terms` 草稿和 `batches` brief 的额外请求**，自己从真实原文挑 3–8 个核心术语，写简短 `glossary.json`（每个 locked 条目必须有 `target_term` 与证据定位）。
2. 一次通读全部单元，在一次模型回复里写完带 `@@UNIT…@@` 的完整答案（保留公式、数字、引用与前后口径），`record → check`。
3. `check` 的 warning 是复核提示，不是都要改写成别的句式；核对后把真实判断写入 notes，若 error 才必修。不要把 `--strict` 用于运行中循环，只在确有需要时最终 CI 用。
4. 上述命令地图的 `terms/batches` 主要给长论文：每批一次回复，默认批次已比较保守；若总长 40k 源字符可由你按 3–5 批处理并减少中间 `check`，但每批结束都要 `record` 保存，最终完整 `check`。不要逐段调用，也不要在短案例上把简单任务扩成二十多轮。

## 3. 阶段一：准备原文并审计抽取

- `prepare` 将 TXT/Markdown/PDF 变成 `source_map.json`：`unit_id`（U0001…）、顺序、`kind`、`text`、`anchor`（page、paragraph、section、行号等）、`extraction.warnings`。编号一经生成不得手改；若重新抽取，后面译文与检查必须全部一起重跑。
- **PDF**：**优先**使用运行环境实际提供的 `pdf-text-tool`/版式抽取/渲染/OCR 等工具得到保有页码的真实文本；它们的工具名/入口以实际环境与 `/input` 说明为准。`prepare` 自带 PyMuPDF/pypdf 是离线便利回退，可能按空行过度切段或读错双栏顺序；用前先看 `extraction.warnings` 并对照实际页面/渲染预览确认阅读顺序、标题、题注、表头、脚注与参考文献。版式工具的输出可用换页符 `\f` 分页保存后作为 `--input`；如果只有抽取库且输出错序，回退到版式工具，不要默认为 pypdf 结果可靠。
- **扫描页/无文字层**：`extraction.warnings` 说某页为空时，不得把空白写成“该页无内容”。尝试当前环境真正可用的 OCR；若仍不可得或 OCR 不确认，记录受影响页、保留已可靠部分，最终用 `partial`/`uncertain` + `reason`，指出人工接管位置。
- **范围**：只翻实际任务要求的全文/段落区间。若仅要求节选，不能把未要求的其他节混入主结果；如需要限定输入，保留真实页码锚点并明确 scope。若任务要求全文，标题、摘要、正文、图表题注/表头、脚注与文末内容都不能无故丢。页眉页脚/重复行疑似抽取噪声也须看实际版面，不能凭猜测删原文。
- **结构审计**：读 `source_map.json` 统计并抽查首、中、尾与跨页处：总单元数、种类、页码范围、空白/warnings、公式和引用符号是否保真。发现分段不合理（整页粘成一段、公式拆碎、双栏串行），先改抽取方式，不要硬译错版。
- 若案例材料是内联 JSON/另一个格式，先把**实际原文**忠实落为工作区文本（保留分页信息），再 `prepare`；不得凭 schema 名称想象正文。

## 4. 阶段二：先抽术语并锁定，再翻译

`rt.py terms` 只给重复片段/缩写候选，噪声是正常的（会包含 model、example 等泛词）。**候选≠术语≠已确认译名。** 你必须读原文，整理成 `glossary.json`，至少保留 `term_id/source_term/target_term/status/evidence` 等字段。

```json
{
  "schema_version": "rgt.glossary/v1",
  "source_language": "en",
  "target_language": "zh-CN",
  "terms": [
    {
      "term_id": "T001",
      "source_term": "locked domain term",
      "source_variants": ["plural or spelling variant"],
      "target_term": "全篇唯一首选译名",
      "allowed_targets": [],
      "forbidden_targets": ["易混错译"],
      "match_case": false,
      "enforcement": "strict",
      "status": "locked",
      "evidence": [{"unit_id": "U0001", "anchor": {"page": 1, "paragraph": 1}}],
      "note": "领域含义/选词依据"
    }
  ]
}
```

- 推荐对全文锁定约 8–30 个真正承载领域含义的反复术语；短摘要/节选可更少。数量不是硬指标，**不要为了好看锁泛词、普通动词或算法 n-gram**（如 results、study、model、example）。
- 只把有把握且需要统一的核心术语 `status: locked`；`target_term` 必须非空。无把握时保留 `status: proposed` 并在 notes/uncertainties 写清疑点，不要把猜测定为强制译名。
- 同源术语全篇只能有一个首选 `target_term`；`source_variants` 放复数/缩写/连字符等真实变体（常规英语复数脚本也会容错）。`allowed_targets` 只给公认等价形式，能不用就不用，避免破坏一致性。`forbidden_targets` 可锁定容易误用的译法（例如把 gate 写成 channel）。
- 标准拉丁缩写、基因/蛋白符号、单位符号按领域惯例保留，不强行音译。锁定后每处命中都应显式使用首选译名（包括标题、摘要、图注、结论）。中文需要代词时，优先重复明确术语；脚本会在命中次数多于译文显式出现次数时阻断。
- `evidence` 写出现位置（真实 `unit_id`/页码），这是译名可复核性的一部分。若后来改动术语目标，重新运行 `batches`/`check`，记录真实原因。

## 5. 阶段三：按语义完整、有界批次翻译

`batches` 输出 `brief_batch_XXXX.md` 和索引：包含锁定术语表、本批全部单元原文、前后边界原文（不是全文，前批内容由你已写的译文保持）。**每次只翻当前 brief 的本批单元**；边界单元仅用于衔接理解，不重复输出。默认每批最多 12 单元/8000 源字符；长文/高难材料可减小。为节省 64 次请求预算，**一批在一次模型回复中完成**，不要把每段拆成单独请求；每批保存后继续。先翻译的批次还要复用到后续，使跨页/跨栏的术语、指代、时态与展开缩写连续。

在答案文件里严格用独占行标记（`record` 解析）：

```text
@@UNIT U0001@@
这里写 U0001 的完整译文，可以包含 $E=mc^2$ 这样的原公式。

@@UNIT U0002@@
这里写 U0002 的完整译文。
```

`record` 会拒绝重复标记（不会静默覆盖），把新译文合并到 `translations.jsonl.txt`；可对整份答案传 `--status uncertain|partial`，或之后用 JSON 编辑单条记录的 `notes`/`uncertainties`。若只完成部分批次，保留已记录内容，不要输出空标记或“待翻译”。`preserved` 只用于公式/代码/参考文献条目等原文形式上保留的单元，不能拿它掩盖未译正文。

### 5.1 逐句翻译判准（每单元都适用）

**先读懂再落笔。** 可先在心里/工作笔记按句切分原意，再组织中文；不要逐词硬译。排比、长从句可重排成分，但下面每项必须等价：

- **命题与关系**：保留谁对谁做了什么、比较对象和基线、条件/因果/相关/让步/转折/目的。`associated with` 不升级成 `causes`；`did not establish` 不写成 `established`；`only`、`at least`、`up to`、`all/some`、`higher than` 的范围与方向不能丢。指代 `it/they/this/former/latter` 要还原为正确对象，宁可在中文重复名词。
- **否定、限定与证据强度**：`not/no/never/without/neither/cannot/fail to/absence of` 以及 `only` 等限定必须落在同一命题上；`may/might/could/suggest/appear/likely/potential/estimated/approximately` 等保持推测/概数语气，不升格为“证明/确定/总是”。双重否定、否定转移、否定只修饰哪部分是高风险点。
- **数字与单位**：阿拉伯数字、正负号、小数/千分位、范围连接、±、置信区间、n、p 值、倍率与百分数按原文保留；不四舍五入、不换算、不补单位。保留单位符号及大小写/词头：mM≠M、pF≠nF、mg≠μg、ms≠s、°C/%、μ 与 µ 视为同一微符号。英文拼写单位（days/dose units 等）可译为自然中文单位，但仍须保持数值与量纲。`rt.py` 比较可见数字及相邻常见单位符号；单字母单位/拼写单位/希腊变量等仍需人工核对。
- **公式与符号**：`$...$`、`$$...$$`、`\(...\)`、`\[...\]`、LaTeX 命令原样搬入译文，不 translate 变量或改括号/上下标；只翻公式周围文字。行内引用编号 `(1)`、公式编号另核对。抽取丢了公式、上下标或变量，先回原页确认，不能凭背景知识造公式。
- **引用、图表与表头**：`[1]`、`[2–4]`、作者-年份等引用标记保持原样；引用编号不能重排/改成别的编号，作者年不改年份。图表题注、表头、行列名、脚注都要译；`Figure 1/Table 1/Eq. (2)` 的编号与指向对应，中文可自然写“图 1/表 1/式 (2)”。不能补造图中趋势、表格未给出的值或参考文献。
- **参考文献**：默认保留作者、刊名、卷页、DOI/URL 与编号原文；若任务要求译题名，只译可确认的作品标题，不音译作者、不捏造出处。正文引用标记与文末条目编号必须对得上（脚本只抓正文标记表面形式，对不上要你回查）。
- **结构完整**：一个 `unit_id` 对应到完整译文，不把前段挪到后段、不把一段拆给多个 `unit_id`、不省略重复句或看似样板句。标题/摘要/正文/图注中锁定术语同形；Markdown 加粗/列表结构可保留。不要添加原文没有的结论、例子、背景解释或“译者认为…”。必要的译者说明只放 notes/uncertainties，不混入 `target_text`。
- **中文表达**：简体中文（除非合同另定），科技术语用规范表达，长英语被动/名词化可转为自然中文主动/动词句，但施事、时态与结构不能因此改变。若一个**未锁定**术语没有把握，不要把它捏造成确定术语：可在 `notes`/`uncertainties` 记录疑点，将译文标 `uncertain`，必要时在括号保留原文术语并说明待确认；对已锁定术语必须使用锁定首选译名。可用 `中文（English term）` 首次标注未锁定的标准缩写，但不能改变锁定术语出现次数。中文全角标点时仍保持公式/引用标记逐字符原样。

**高风险句子慢一点。** 统计/临床句子逐项核对分组、n、效应方向、CI/p、显著≠临床重要；机制句子核对必要/充分、促进/抑制、剂量/时间、在体/体外；方法/结论中避免把局限写成缺陷或把可能写成必然。必要时用反向自问：“若我只读中文，会得到与原句相反的结论吗？会多/少一个条件吗？”

## 6. 阶段四：QA、修订与再次检查

`check` 写 `qa_report.json`，只对 `status: locked` 且有 `target_term` 的术语强制生效。它会检查：

- 逐单元覆盖/重复/未知 ID、空译文、占位文本、状态（missing/partial/uncertain/not_translated 需诚实说明）；
- 锁定术语是否用首选或允许形式、是否出现禁止译法；源命中是否全漏译或出现禁用译法为 error，重复出现次数不足（可能自然代词省略）默认只 warning，可用术语字段 `occurrence_enforcement:"strict"` 自行升级；
- 数字记号/常见单位符号、括号引用标记、公式/LaTeX 片段原样保留（缺失为 error，多出通常为 warning）；
- 大写缩写、否定/模糊/增减方向/相关因果/only 线索、粗略汉字/源词长度异常：**全部只是 warning**。引用比较已规范化全半角括号/逗号/横线，作者年可按年份集合比对；
- `preservation` 统计数字/单位/公式/引用源记号总数、保留率，作为可核验量化指标；`terminology` 统计术语命中覆盖率。

**流程纪律**

1. 有 `error` 必须逐个打开对应 `unit_id` 的真实原文核对并修正；`pass` 只在零 error/零 warning 时出现。`pass_with_warnings` 不是自动通过，逐条看清楚；但**词表启发式 warning 不是硬错**：例如 `increased survival` 译成“降低了死亡风险”、`relationship` 译成“关系”、`neither A nor B` 合并成“均未”都可能正确，不得仅为消 warning 改坏译文。对照原文后把理由记录到 notes/changes 即可。`--strict` 仅用于明确要零 warning 的 CI，运行中不必用。
2. 自动检查是下界。数字相同不代表单位/比较对象/否定范围对；词表没报也不代表语义对。对**每个单元**做独立第二遍语义核对：否定与限定、指代、因果/相关、数量比较、数字单位、公式引用、术语与完整性。优先看高数字密度句、含 only/not/unless/may/did not 的句子、跨页接续、图表题注。
3. 修订用 `record` 重写该单元或直接改 `translations.jsonl.txt` 的字段，再 `check`；保留确切的修订原因到 `changes.jsonl`（真实发生的更正，不要编造）。启发式误报若原文/译文确无误，在 notes 或 `changes.jsonl` 写理由；不要为过检改坏正确译文，也不要静默关闭真实 error。若术语首选本身错，修正术语并全篇重查、记录理由。
4. `not_translated` 可以中文为空但必须带说明，仅用于诚实局部失败；`partial/uncertain` 需 notes 或 uncertainties。**只要仍有未译正文或阻断 error，就不能报告 `success`。**

## 7. 阶段五：发布、合同对齐与交付自检

`publish` 由已检查状态生成（不要手写冒充结果）：`result.json`、`translated_bilingual.md`、`glossary.json`、`qa_report.json`、`source_map.json`、`translations.jsonl.txt`。这里 `.txt` 是 UTF-8 JSON Lines 正文，使用 `.txt` 后缀是为了通过平台的文本 Skill 资源白名单。

- `result.json` 顶层含 `schema_version/case_id/status/status_reason/source_document/main_result/evidence/uncertainties/qa/run_status/change_log/artifacts`。`main_result.units` 每项有原文、译文、类型、锚点、翻译状态、命中术语；`evidence` 每项把原文引句与定位绑定到对应译文；`run_status.official_score` 永远不伪造（由平台填）。
- **原题 `output_contract` 是硬门槛。** 先读实际 task.md/case.json 的字段名、层级与文件名。`publish` 会自动写入真实 `case_id`，并从 `output_contract` 常见 `required_top_level_fields/required_fields/required/fields/properties` 识别顶层必需字段；若你的合同是特殊嵌套格式，写 `/app/work/contract_manifest.json`，如 `{"required_fields":["真实字段A"],"required_files":["必须存在的相对输出文件.txt"]}`，传 `--contract-manifest`。把合同要求的附加顶层字段按实际结果写到 `/app/work/extra_results.json` 再传 `--extra-results`；值必须来自真实翻译/证据，不得写空壳或示例值。若合同要求别的输出文件（如 `answer.md`/`translation.json`），先另存同一真实内容到 `/app/output` 指定名并列入 manifest；`result.json.contract_audit` 会显示识别项/缺项/是否满足，`success` 时缺任何识别到的 field/file 都会 exit 2。若合同禁止额外字段，以实际说明为准调整/裁剪，但不删证据与诚实状态。
- **状态语义**：只有全范围非空且每单元状态为 `translated` 或 `preserved`、无阻断 error、必要语义复核完成才 `--status success`。`partial/uncertain/not_translated` 即使非空/只有 warning，脚本也不让以 `success` 发布。材料/OCR/预算部分失败但已有可信部分 → `partial` 或 `uncertain`，`--reason` 写具体缺哪页/哪单元、已尝试什么、人工如何接管；完全无法安全完成 → `refused` 并说明。发布非 success 后检查 `status_reason/run_status/uncertainties` 与 `contract_audit` 是否一致。
- `--changes` 可传真实 JSON/JSONL 修订记录；`record` 每次真实创建/改稿会写 `revision/last_change/last_edited_at`，publish 自动将 revision>1 纳入 `change_log` 与 `run_status.translation_revisions`。不要漏 `uncertainties`：包括 uncertain/partial/not_translated 单元、尚未锁定的 proposed 术语、抽取警告/OCR 疑点等。
- **交付前最后核对**：
  1. `python3 -m json.tool /app/output/result.json >/dev/null`（或等价 JSON 解析）成功；逐项对照 task.md/case.json 必需字段与文件名。
  2. `main_result.unit_count` 等于实际译文单元数并等于 `source_map.units`；全部范围有非空 target（除非诚实未译并说明）；无重复/缺失。
  3. `qa.overall` 与 `status` 匹配，`evidence` 定位齐全，术语表/QA 报告均为真实运行版本。
  4. 对最终 Markdown/译文再读首尾与跨页单元，确认没有丢公式、把猜测写成事实、或输出凭证/示例冒充正式结果。
  5. 给出简短真实交付说明（覆盖范围、状态、主要不确定性）；不要虚报自动评分或基准收益。

## 8. 失败与异常处置速查

| 情形 | 动作 |
|---|---|
| PDF 页无文字层/模糊/OCR 不可用 | 保留可靠页结果；记录空白页/警告，尝试实际可用的 OCR；仍不确则 `partial/uncertain` + reason，不能捏造。 |
| 双栏串行、跨页断句、表格错位 | 对照实际页面/渲染/其他抽取工具修正 `source_map`；确认不了的范围明示局限，不默默漏译。 |
| 公式/表格是图片、文字层缺符号 | 只有实际可读/可确认才转录；否则在对应单元/uncertainties 标未确认，绝不凭领域猜。 |
| 原文缺失、损坏、语言混杂 | 只译可靠可读部分并标语言；不猜缺失文本。`partial`/`uncertain`/`refused` 说明人工位置。 |
| 参考文献无法解析 | 保留可见原始条目、不补作者/年份/DOI；缺少的引用关系警告写清。 |
| Python/工具缺失或运行失败 | 读 stderr；文本流程可用 Python 3 标准库。不要假称工具已运行；至少诚实保存已得译文与限制。 |
| 预算将尽 | 每批早保存；完成可交付子集，用 `check` 记录，再 `publish --status partial --reason "已译 U…，尚缺…"`；不要空转或伪造成功。 |

## 9. 附带资源与最小示例

- `scripts/rt.py`：本 Skill 全过程实际使用的唯一主脚本（无模型/网络调用）；`python3 scripts/rt.py --help` 查看参数。
- `references/OUTPUT_AND_QA.md`：输出字段、QA 级别、合同字段接入与人工语义复核表。
- `references/MAINTENANCE.md`：术语格式/匹配规则、阈值、版本、修改与再验证方法。
- `examples/minimal/README.md`：完全自造合成文本的输入、命令和示意输出（**EXAMPLE ONLY，不是正式案例答案**）；另有 `checks/defect_demo.*` 展示故意错误如何被检出。
- `evaluation/PILOT_REPORT.md`：一篇 CC BY 真实开放获取论文短节选上的小型外部对照试点（含经匿名盲评的负结果、边界及 v1.2 噪音修复证据）；**非官方固定案例、非正式分数**。
- `tests/test_rt.py`：15 项标准库回归测试；可在 Skill 根运行 `python3 -m unittest discover -s tests -v`。测试/示例都不得提交为正式答案，也不得把自造缺陷稿当真实基线。

**结束条件**：真实 `case_id` 的结果与必要审计文件已写入 `/app/output`，合同字段逐项核对，状态与 QA/不确定性一致。达不到 `success` 时，交付诚实标注的部分成果与可接管的精确位置；这比虚构完成更符合科研翻译规范。
