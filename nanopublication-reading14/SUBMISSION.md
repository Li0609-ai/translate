# 阅读14｜微型出版物（Nanopublication）提交说明 · v1.1

**作品：** Evidence-Anchored Nanopublication（可核验断言—证据账本）  
**挑战：** `product-arena-09-0e8befd4`  
**当前版本：** Skill v1.1.0  
**公开作品：** <https://github.com/Li0609-ai/translate/tree/main/nanopublication-reading14>（根级 [`GITHUB_URL.txt`](GITHUB_URL.txt) 第一行同址，第二行 `SKILL.md`；匿名可访问，不覆盖同仓库原有的翻译作品。）

> v1.0 已实际提交并经平台完成评测：attempt `183127`，**最终 62/100，outcome `partial`，harbor_errors:0**。v1.1 是针对这个真实结果做的优化提交，**新的官方分数尚未产生，本文件不预填**。本包没有隐藏三案答案、白板或伪造的官方增益。

## 一、好任务：为什么值得做

论文的关键结论常以复合句、限定条件、推断语气和图表证据出现。普通摘要容易把多个命题揉成一段、删掉 `might/can/only`、把关联写成因果，或只指“见 Results”而无法回到最短支撑原句。下游系统即使拿到 JSON，也分不出哪句可直接判真假、哪句只是作者解释、哪句材料没有报告。

Nanopublication 的价值是把断言、证据/来源和发布信息分开且可追溯。本作品选择一个**明确子场景做深**：对真实科研阅读材料，把关键结论拆成原子断言，为每条绑定最小充分逐字原文和定位，记录来源元数据、归属、置信依据、限制与不确定性，并导出机器可读 JSON。它能让读者/审稿人逐条回原文核对，让知识系统复用可判断真假的单元，也让后续 Agent 知道哪里应拒答/降级。

## 二、好作品：做了什么，怎么真正执行

[`SKILL.md`](SKILL.md) 是唯一运行入口；评测把目录装入 `/skills/weekly-skill` 后，Agent 读实际 `/input/task.md`、`/input/case.json` 与真实材料，写 `/app/output/result.json` 及原题另需文件。v1.1 相比 v1.0 的核心变化：

1. **先完成实际任务，再增量加严。** 原 `output_contract` 的字段、回答、语言、文件名/位置优先放根级；若是翻译/问答/表格而非纯抽取，先满足它。主答案可用即先写出结果继续改，不把全部预算耗在完美 schema。典型聚焦问题 3–8 条、宽泛发现约 8–15 条；20 条富示例是压力样例，不是配额。
2. **原子但不过度拆碎。** 一个断言是一个可独立判真假的主语—谓词—客体；并列的独立发现/人群/比较者分开；保留比较方向、剂量、时间、人群、否定、模态、范围；分离事实与作者解释；不把相关写因果、不把可能性写证明。
3. **证据回放而非“看起来像引用”。** 每个来源记录 artifact 与规范化 snapshot SHA-256；每条证据给逐字 quote、quote SHA-256、section/paragraph/sentence、可得的 page、Unicode 码点半开偏移与行号。`scripts/nanopub.py locate` 自动定位；`validate` 实际检查切片等于 quote、哈希、行/页、引用与受控关系词表。来源只提供什么就写什么，缺失元数据 null + uncertainty，不补造 DOI/作者/实体 ID。
4. **工具是增强不是单点。** v1.1 validator 允许工具不可用/预算紧时保留逐字 quote 和真实人类可读定位，数值锚点与 hash 可置 null；但会明确 warning，不静默冒充 strict/verified。仍是同一稳定 schema 1.0；新增回归测试固定这一降级行为。
5. **把认识论边界做成一等字段。** `direct`/`indirect`/`background` 证据，`current_study`/`cited_background`/general/metadata 归因，claim-specific confidence basis（不是统计概率），limitations，`not_supported_claims`，结构化 `uncertainties`，来源真冲突 `conflicts`，以及 `status/status_reason`、quality_checks 与修订记录。没有证据的候选不升级为 assertion。
6. **文本资源可移植。** 纯 Python 标准库辅助器：`inventory`哈希清点、`snapshot`最小规范化（只 BOM/换行）、`locate`、`validate`；56 个受控关系及方向/hedge 规则（如 `may_explain`、`can_provide`、`does_not_guarantee`），不匹配用 `other` 并保留原关系词。字段字典、标注规则、模板、示例、测试、维护日志齐备。
7. **GitHub 附加项补齐。** v1.0 没有提交公开链接，该项为 0；v1.1 在用户提供仓库后把完整作品放入独立子目录，根 `GITHUB_URL.txt` 精确指向它，公开匿名可读，不改动既有翻译作品。

**适用条件与局限：** 面向需逐条核验的科研阅读/断言拆解/证据绑定，不替代原始数据再分析、系统综述查全、正式 RDF 发布或科学真理判断。PDF 需要真实可用的文字/OCR 工具；扫描/复杂图表不确定要明确降级，不猜。机械 validator 只证明结构/绑定可回放，不证明语义忠实；仍需语义审读。v1.1 的正文依然很长，工具仍可能分散 Agent 预算；以下试点给出了真实的边界。

## 三、好效果：真实得分、独立对照、失败和下一步

### 3.1 已核实的官方历史与当前状态

| 版本 | attempt | 官方最终结果 | 说明 |
|---|---:|---|---|
| v1.0 | 183127 | **62/100，`scored` / `outcome=partial`** | `harbor_errors:0`，`harbor_replay_executed:1`，`scoreIsFinal:true`。更早的 183121 因不受支持的 `.jsonl` 资源预检失败、不扣次数；已修为 `.json` 并成功重提 183127。 |
| v1.1 | 新 attempt | **等平台实际评测，不预填** | 本文件只报告本地可复核证据；最终分以平台为准。 |

平台只返回通用总结 *“Received and graded in full. Solid — refine for a more complete and rigorous solution.”*，`attempt logs` 对提交者返回无权限，viewer 401；没有可读的逐项扣分表。因此不能把 62 精确归因到某一评分项。已确认未交 GitHub 最多只值 5 分，不足以解释其余差距；更重要的信号是 `outcome=partial`，即主体交付未达到完整/严谨的高档。这是我的优化重点。

### 3.2 v1.1 真实论文小试点：有对照，但没有“赢”

v1.0 的自检主要来自自己的示例/测试，缺少独立真实论文对照。v1.1 在另一篇 CC BY 4.0 开放获取论文 553 词节选（Bhikhoo et al., PLOS One 2025，DOI `10.1371/journal.pone.0329599`）上做了**本地诊断试点**—不是官方三案、不是正式分数、不是随机试验：

- 无 Skill 基线：一个全新独立子 Agent，只读任务、case 和原文，被禁止读任何 Skill/旧结果，自建 JSON：43 条断言，每条的 quote 与 locator 可供回查。
- Skill 臂：另一个全新独立子 Agent，只按 v1.1 `SKILL.md` 执行并实际调用 helper：15 断言、16 证据单元（15 direct +1 background）、6 uncertainties、1 显式未解冲突、6 not-supported；`validate` **0 errors / 1 warning**（仅逻辑 `/input` 路径在 Windows 外不可重开；全部哈希/偏移/行号/引用通过，warning 如实保留）。
- 两臂同模型/同环境、相互隔离、无互联网。2 位独立盲评只读预注册 5 项 rubric 与匿名 A/B，顺序平衡；原始输出、映射、verdict 全部在 [`evaluation/`](evaluation/PILOT_REPORT.md)。

| 0–10 诊断均值 | 两评审总体 | 结论 |
|---|---:|---|
| 无 Skill 基线 | **9.2 / 9.4** | 两评审均略偏好基线 |
| v1.1 Skill | **8.9 / 9.2** | 证据回放、冲突显式化、confidence 校准较强；原子性/覆盖稍弱 |

**诚实结论：这次小样本没有证明 Skill 总体质量胜基线；反而略微落后。** 客观可确认的 Skill 局部价值：全部 quote/hash/offset 机械可回放；把 Abstract 说 imipenem “resistant” 与 Results 说 “intermediate resistance” 的差异写成明确 `conflict` 并保留双方范围；9 high /6 moderate 置信分级 vs 基线 43 条全 high。共同扣分是：把六个药物/六个物种或多步方法包在一条断言里；一次预发布的更强拆分修订虽增至 36 条、却引入两处主结果错误，第二轮新盲评更差（8.0/8.5 vs 基线9.0/9.3），已回退并在报告保留失败。该试点是诊断/负结果，不能包装成“提升 X%”或官方得分。

### 3.3 本地软件证据（能声称与不能声称）

- **20/20** unittest 通过；富示例 **20 断言、21 证据单元（20 direct + 1 background）、high 11/moderate 9、0 errors /0 warnings**；候选证据、快照/原文哈希、码点偏移、行号、ID、受控关系、契约字段均过严格检查。
- 缺陷注入拒绝：quote 篡改、字符偏移错、行号错、证据空、ID 重复、未知关系、snapshot 篡改、契约字段缺失（8 类）；另固定两个边界：无分页页号仅 warning；机械通过不能抓语义强化。v1.1 新测 null 数值定位/hash 只 warning，不伪装严格验证。
- 示例为新版仍保留的 **illustrative/example_only**，不是正式答案；试点论文也是本地诊断，不是隐藏案例。正式实际效果/使用增益/创新等由平台对三案运行和评审决定。

**下一步重点：** 从“多多拆”改为“拆分规则更精确但输出可回读”——尤其列举句、方法复合句、观察 vs 作者解释、代词/指代和最终答案逐词反向检查；上界不能靠牺牲完整性换。官方新分出来前，本文件只声称真实工程结果和这次混合/偏负的诊断对照，不声称已获更高官方分或已证明全面增益。
