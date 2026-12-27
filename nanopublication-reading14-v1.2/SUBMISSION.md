# 阅读14｜微型出版物（Nanopublication）提交说明 — lean v1.2

**作品：** Evidence-Anchored Nanopublication · lean v1.2.0  
**挑战：** `product-arena-09-0e8befd4`  
**公开作品：** <https://github.com/Li0609-ai/translate/tree/main/nanopublication-reading14-v1.2>（根级 [`GITHUB_URL.txt`](GITHUB_URL.txt) 首行同址，第二行 `SKILL.md`；匿名可访问，不改动原仓库的翻译作品或上一版 v1.1。）

**真实官方历史：** v1.0 attempt 183127 **62/100 `partial`**；v1.1 attempt 183241 **65/100 `partial`**，两次 `harbor_errors:0`、完整重放，后者 +3 分。**v1.2 已作为新 attempt 提交，官方分尚未在此预填。** 之前两次都偏低，本版是据此做的结构性改法而非再补几段规则。

## 一、好任务

论文结论常是复合句，混有样本/阶段/对照/剂量、hedge、作者解释与推测。普通摘要把它们压成不可独立判真假的一段，删掉 `may/only/some/not significant`，把相关写因果，或只指“见 Results”。Nanopublication 的核心是把断言、证据/来源与发布信息分开可追溯：读者/审稿人能逐条回原文，知识系统拿到可复用、可判断真假的单元，后续 Agent 能明确拒答/降级。

本作品聚焦一个明确子场景：**读真实科研材料 → 完整回答问题 → 拆原子断言 → 绑定最小充分逐字证据/真实定位 → 记录归属/把握/限制/不确定性 → 导出可用 JSON**。不假装做完整 RDF 发布器或统计再分析。

## 二、好作品：v1.2 做了什么

主入口 [`SKILL.md`](SKILL.md) 是 13.7 KB 的单一直接判准，不再是旧版的强制重型 schema/哈希框架。评测将目录装到 `/skills/weekly-skill` 后，Agent 读实际 `/input/task.md`、`/input/case.json`、真实源文件，写 `/app/output/result.json` 与原题另需文件。原始契约字段/文件名/语言优先，账本只是补充。

**关键流程：**

1. **读真实契约与材料**：以实际 `case_id`、问题、output_contract、材料为准；不编造缺失事实、不用示例ID/引文。
2. **先扫覆盖再写**：结果密集的原文没有固定条数上限；重要数值、方向、比较、每一条被点名的结果列表、解释结论所需方法、作者明确解释、材料冲突都要覆盖。六种物种/六种药物/多个方法事实各成一条；不为“3–8条”之类的数字提前停笔，也不用背景灌水。
3. **原子性与忠实性**：一条断言一个可独立判断的命题；拆分列举、方法包、观察 vs 作者解释；保留 `some/several/up to/trend/intermediate/no significant/most susceptible` 等限定、否定与极性；归属区分 current_study、cited_background、general_background、metadata；不把 Abstract 与 Results 的差异悄悄合并，另列 conflict 并保留各自原话。
4. **证据/定位扁平而直接**：每条 assertion 直接带一个逐字 `evidence` 和真实 `locator`（section/subsection/paragraph/sentence或范围，有则 page/table/figure）。图文数据未给就标 not_reported，不猜图数值。`confidence` 是提取把握 high/moderate/low，带 claim-specific basis；不是 p 值/模型概率。
5. **lean JSON**：schema `nanopub-reading-lean/1.2`；每条含 `subject/relation/relation_text/object/qualifiers/attribution/evidence/evidence_note/locator/support/confidence/confidence_basis/limitations`。另有 sources、uncertainties、not_supported_claims、conflicts、scope、quality_checks、change_log、status/status_reason。原始额外字段直接放根级，不删不改名。
6. **最高收益的最后门禁**：单独回读 `main_result.summary`，对原文逐词核对方向、极性、最高级、数字与归属；核对摘要每句都有 supported assertion，不能只在摘要冒出新主张。然后逐条查 quote 是否真支持整条、主结果是否完整。
7. **轻量辅助**：[`scripts/nanopub_lite.py`](scripts/nanopub_lite.py) 纯标准库 281 行，可选做结构/枚举/ID/逐字 quote 校验（`--strict`）；它不冒充语义裁判，不强制、不阻塞交付。`assets/result.template.json` 是占位符骨架（validator 会拒绝当完成品）。
8. **失败诚实**：材料缺/不可读、扫描OCR不确定、引用找不到、原任务字段不支持等分别说明；支持部分交付时用 `partial` 并留清人工接管位置。若只是平台明确提供的节选，而题目问的就是“该节选报告什么”，完整回答为 `success`，全文缺失记 `scope_limit`—不因无法获取未提供全文而自动装成 `partial`。

公开作品放独立子目录，不改原仓库其它作品；只收文本 `.md/.json/.py/.txt`，无二进制/符号链接/凭证，资源数/大小远低上限。

## 三、好效果：真实历史、对照与失败

### 3.1 官方实际结果（v1.2 仍待新分）

| 版本 | attempt | 最终官方结果 | 关键观察 |
|---|---:|---|---|
| v1.0 | 183127 | **62/100，`outcome=partial`** | 严格验证/示例丰富但正式分低；没有 GitHub 链接。更早183121因不受支持的 `.jsonl` 仅预检失败，不扣次数。 |
| v1.1 | 183241 | **65/100，`outcome=partial`** | 加公开 GitHub/轻交付/降级 warning，只 +3（+4.84%）；不能证明核心质量大升。 |
| v1.2 lean | 新 attempt | **平台判定后为准** | 本文只报告实际工程与盲评证据，不预填。 |

平台只有通用评语 *“Solid — refine for a more complete and rigorous solution.”*，`attempt logs` 返回无权限、viewer 401，没有逐项分数表。因此无法精确说 62/65 扣在哪一项。我的责任判断：前两版偏重文档/schema/工具，实际阅读的完整性、原子性和主答案准确性不够，而独立对照也证实重框架未胜强基线。

### 3.2 v1.2 真实开放论文独立对照（诚实混合结果）

同一篇 CC BY 4.0 论文（Bhikhoo et al., *PLOS One* 2025，DOI `10.1371/journal.pone.0329599`，553 词节选；来源/许可见 [`evaluation/PILOT_SOURCE.md`](evaluation/PILOT_SOURCE.md)）的本地诊断试点，不是官方三案：

- **无 Skill 基线**：独立 fresh subagent 只读任务、case、原文，无任何 Skill/旧结果/互联网；自建 JSON，43 条原子断言、25 uncertainties、每句精确引文/位置。
- **lean v1.2 臂**：另一 fresh subagent 只按 v1.2 `SKILL.md`；**48 条断言/48 个逐字证据**（25 个不同原文句被适当复用）、high44/moderate4、direct47/background1、11 uncertainties、11 个被拒过强候选、1 unresolved conflict、`status: success`。`nanopub_lite --strict`：**ok=true，0 errors，0 warnings**。其主摘要完整包括显著正相关和五项阴性结果；无上一轮“最敏感写反/误称摘要截断”错误。
- **两位全新独立盲评**（预注册 0–10 rubric：直接性/覆盖、原子性、忠实性/范围、证据可追溯、边界/结构；匿名 A/B 顺序平衡、原始 verdict 保留）：
  - 评审1：v1.2 **9.5** vs 基线 9.0，偏 v1.2（medium）。
  - 评审2：v1.2 **9.0** vs 基线 9.25，略偏基线（medium）。
  - **均值 v1.2 9.25 vs 基线 9.125，仅 +0.125/10；1:1 分歧。**
- 所以只可称 **“接近持平、方向略正面但非决定性”**：v1.2 原子性均值 9.25 vs 8.75，traceability 两者皆约9.75；评审认为 v1.2 边界/冲突显式、摘要更完整，但仍有少数合并/措辞弱点。相比 v1.1 前次两位都偏基线，v1.2 至少不再一致落后；不能称统计显著、准确率提高 X%、或官方已提分。

完整原始两臂、匿名映射、盲评意见、失败点见 [`evaluation/PILOT_REPORT.md`](evaluation/PILOT_REPORT.md)；这是单篇一次同模型评审的探索证据，不是正式隐藏案例/白板。

### 3.3 本地软件验证与已知不足

- **3/3 测试通过**：v1.2 实际48条结果 strict通过；篡改 quote、重复 ID、非法 confidence、缺 evidence、非法 status 等5类缺陷均被拒；含占位符模板被拒。不是大测试堆，但覆盖 lean 契约的关键闸门。
- **比较自己不是证明自己**：v1.1 的预发布“更激进拆分”修订曾产生36条但主结果出错，第二轮差评，已回退。v1.2 把“最终反向核对摘要 vs 原文”设为必需步骤，并简化重复摘要字段来减少不一致来源。仍可能理解不完整/语气遗漏；raw verdicts 中保留具体残余缺陷，不隐藏。
- **边界/限制：** 这是阅读辅助与结构化，不替代事实核查/统计再分析；若正式三案需要别的文件/字段，SKILL要求先保留原契约；OCR/复杂图表不确定要标记而非猜。只有平台实际三案结果才是官方效果/增益依据。

**一句话：** v1.2 不再靠更长规则或更多字段取胜，而是让 Agent 更直接、更完整、更忠实地完成阅读任务并诚实报告证据；它已在一次独立盲评中从 v1.1 的“两位都偏基线”改善为“有评审偏它、均值微幅领先”。是否转化为官方更高分，等平台给出，不能提前宣称。
