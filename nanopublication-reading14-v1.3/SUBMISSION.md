# 阅读14｜微型出版物（Nanopublication）提交说明 — lean v1.3

**作品：** Evidence-Anchored Nanopublication · lean v1.3.0  
**挑战：** `product-arena-09-0e8befd4`  
**公开作品：** <https://github.com/Li0609-ai/translate/tree/main/nanopublication-reading14-v1.3>（根 [`GITHUB_URL.txt`](GITHUB_URL.txt) 首行同址、第二行 `SKILL.md`；匿名可读，不改旧版本与原翻译作品）。

**真实官方历史：** v1.0 attempt 183127 **62/100 partial**；v1.1 attempt 183241 **65/100 partial**；v1.2 attempt 183608 **70/100 partial**。三次 `harbor_errors:0`、完整重放。**v1.3 是新提交，官方分不在本文预填。** 70 仍一般，所以继续优化，但方向是修正证据所指向的具体缺陷，不宣称官方必然更高。

## 一、好任务

真实论文结论常把多个发现、样本/阶段、比较、剂量、hedge、作者解释塞在一句。普通摘要压成不可独立判真假的一段，删掉 `some/may/only/not significant/intermediate`，把相关写因果，或只指“见 Results”。Nanopublication 需要把断言、证据/来源和发布信息分开且可回查：读者/审稿人能逐条回原句验证；知识系统拿到可复用、可判断真假的单元；后续 Agent 知道何时拒答或降级。

本题我们聚焦明确子场景：**读取真实科研材料→完整直接回答任务→拆原子且忠实的断言→绑定最小充分逐字证据和真实位置→记录归属、把握、限制、不确定性/冲突→导出可用 JSON**。不冒充完整 RDF 发布器/统计再分析，也不提交预制正式答案。

## 二、好作品：v1.3 如何工作

唯一入口 [`SKILL.md`](SKILL.md)。评测安装 `/skills/weekly-skill` 后，Agent 读实际 `/input/task.md`、`/input/case.json` 和材料，写 `/app/output/result.json` 与原题另需文件。原始契约字段/名称/语言优先，账本只作补充。

1. **先覆盖再写、没有固定小配额。** 扫描整个给定 scope：每个不同结果/方向/数值/比较/时间/限制/明确阴性发现、每个列表项（六物种/六药物/每个方法事实）、解读所需方法、作者明确解释、Abstract/Results/table冲突。多结果节选可自然产出20–50条；不能为凑“3–8条”提前停笔，也不拿外围背景灌水。若题目问的就是“提供的节选报告什么”，完整回答是 success；未提供全文/图记 scope_limit，不自动降级 partial。
2. **原子、忠实、归因清楚。** 一条 assertion 一个可独立判断的命题；即使同一句， “colonize X and survive in Y” 拆两条，“需要更多数据 and 旧稀释观念过时”拆两条；结果与作者解释分开。保留 `some/several/up to/trend/most susceptible/intermediate/no significant`、数字、分母、时间与否定；不把相关写因果、不把 Abstract resistant 与 Results intermediate resistance 静默合并，而是两条归属明确并列入 conflict。
3. **v1.3 新增 `claim_role`。** `reported_result / method / authors_interpretation / background / limitation / definition`。作者说 `findings highlight…` 是“明确引用作者解释”；`support: direct` 仅表示原句直接说出这句话，不代表解释已独立证明。由此降低解释/实测混淆。
4. **证据直连、定位真实。** 每条直接带 exact verbatim `evidence`（连续、可回查；共享句给同一列表多项可以）和 `evidence_note`。`locator` 有实际 section/subsection/paragraph/sentence（或范围），有则 page/table/figure；图未提供不猜数值。必须给出至少一个 direct，或写清推理桥和降分的 indirect；不把背景充实证。无证据的强说法放 `not_supported_claims` 并说明原因。
5. **lean JSON，易读易机检。** schema `nanopub-reading-lean/1.3`。assertion 字段含 id/text/subject/relation/relation_text/object/qualifiers/attribution/claim_role/evidence/evidence_note/locator/support/confidence/confidence_basis/limitations；根含 case_id/status/status_reason/main_result/sources/uncertainties/not_supported_claims/conflicts/scope/quality_checks/change_log。没有强制哈希/码点偏移或重型嵌套；可选 `nanopub_lite.py`（293行纯标准库）检查结构、枚举、ID与逐字 quote，可 `--strict`；不是语义裁判。
6. **方法措辞不乱改。** 原文压缩的 McFarland 表述不写成可能暗示“assay method was diluted”的反客为主句；改为“Kirby–Bauer disk diffusion with dilution to the 0.5 McFarland standard”或保留源文/归因，以免更顺却更不精确。
7. **边界清单更针对。** 除未报告数值/图缺失/相关≠因果/不显著≠无效应外，逐项考虑：单位/总体歧义（species vs isolates/tests）、分类框架不一致（例如 Pseudomonas 列入 Enterobacteriaceae 框架）、目的/容量 vs 已证明结果、无纵向或对照却称 emerging/trend、缺 control/field/clinical/transfer evidence；有则各列 structured uncertainty，不用一句空泛声明遮盖。
8. **主答案直接且最后反向核对。** `main_result.summary` 第一句直接回答，不先铺背景/泛方法；随后凝练要点覆盖重要正、负结果并留 hedge/归属，每句有 assertion。最终必须把摘要单独对原文逐词查方向、极性、最高级、数字、yes/no（尤其 most susceptible 与 resistant/intermediate 不可反）；再逐条查 quote 是否支持整条。发现错就改并记录 change_log/quality_checks。

公开仓库放独立新子目录，不改其它作品；全部 UTF-8 `.md/.json/.py/.txt`，无符号链接/二进制/凭证，低于资源上限。

## 三、好效果：真实官方趋势 + 诚实对照

### 3.1 官方已核实的真实进步（v1.3 待新分）

| 版本 | attempt | 官方最终 | outcome | 说明 |
|---|---:|---:|---|---|
| v1.0 | 183127 | **62/100** | partial | 重 schema、验证/示例很足，正式分低。 |
| v1.1 | 183241 | **65/100** | partial | 加 GitHub/轻交付/降级 warning；+3，仍低。 |
| v1.2 lean | 183608 | **70/100** | partial | 真正减重 schema、覆盖/审计更直接；+5，比 v1.0 +8（约+12.9%）。 |
| v1.3 | 新 attempt | **平台评定后为准** | — | 本文不预填。 |

三次都是真实 completed/harbor_errors0/replay1，但都 `partial`；平台只给同一句泛化总结，没有可读逐项扣分。70 比之前好但仍是中等偏下；不能把 +8 精确归因到某个改动或声称全面达标。

### 3.2 同一真实开放论文上的新 v1.3 独立对照

材料：Bhikhoo et al., *PLOS One* 2025，DOI `10.1371/journal.pone.0329599`，CC BY 4.0，553词/4043字符短节选，完整归属/范围见 [`evaluation/PILOT_SOURCE.md`](evaluation/PILOT_SOURCE.md)。本地诊断，不是官方隐藏案例/白板。

- **无 Skill 基线**（先前独立 fresh subagent，只读 task/case/原文，无 Skill/旧结果/互联网）：自建 JSON，43 原子断言、25 uncertainties、quotes/locators。
- **v1.3 臂**（另一 fresh subagent，只读 current lean SKILL，无基线/旧试点/互联网）：**50 断言/50 精确 quote 引用**；`claim_role` 28 reported_result/13 method/5 authors_interpretation/3 background/1 definition；confidence high36/moderate14；support direct46/indirect1/background3；11 uncertainties、11被拒过强候选、1未解 imipenem conflict；status success（限节选）。`nanopub_lite 1.3 --strict` **ok=true, 0 errors, 0 warnings**，并独立本地脚本728项检查0错误。
- **2位全新独立盲评**（预注册 rubric：直接性/覆盖、原子性、忠实范围、证据可追溯、边界结构；匿名A/B平衡映射；原始 verdicts在 [`evaluation/`](evaluation/PILOT_REPORT.md)）：
  - 评审1：v1.3 **9.4** vs 基线 9.2，偏 v1.3（medium）——更细原子性、显式 negative/conflict 结构。
  - 评审2：两者 **9.1 : 9.1 平手**（medium）——v1.3原子性更高，但9–27%“pooled”措辞略武断，基线边界分类稍丰富。
  - 均值 v1.3 **9.25** vs 基线 **9.15**，仅 **+0.10/10**；1胜1平0负。v1.2前次为1胜1负均值+0.125。即方向略正面、无评委再评基线胜出，但幅度太小、不是决定性、不是统计显著，更不是官方70的因果证明。

**残余缺陷如实保留：** v1.3物种断言从相邻句带入 WWTP-biofilm 上下文（合理adjacency推断但不是逐字同一句）；9–27%范围是否 pooled/per-drug原文明说不足，A18标了indirect/moderate但措辞仍可更弱；有的评审觉得边界不确定性数量少于基线25条；主摘要虽 bullet 但仍长。没有把它们藏掉或只报好结果。

### 3.3 本地软件与诚实验收

- 3/3 lean测试：实际50条 strict通过；篡改quote、重复ID、非法confidence、缺evidence、非法status五类变异被拒；占位模板被拒。轻量验证只证结构/绑定，不证语义忠实；主答案审计和盲评用于质量证据。
- v1.3的改进针对实际盲评发现的缺陷（原子性残余、claim_role、边界、措辞、直接回答），不在未知正式案例上声称已被验证；官方三案的实际效果/增益只有平台有资格给最终分。若官方仍低，说明这种小幅 prompt 精修不足，需要更根本的输入级诊断/更多真实任务样本，而非无限加规则。
