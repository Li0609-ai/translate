# 标注规则手册

本手册解释如何把“读到的句子”变成可复核的知识单元。`SKILL.md` 是操作流程；这里给出判定细则，尤其是容易把断言写宽的边界。规则优先服务**忠实、可核验、可拆分**，不追求把每篇论文压成尽可能多的条目。

**v1.1 交付优先级：** 先回答实际任务并保存可用结果，再按预算提高覆盖/定位精度。聚焦问题抓住 3–8 条关键断言，宽泛总结约 8–15 条；当材料或时间只够一部分时，`partial` + 真实边界优于耗尽预算或虚构。完整哈希/字符偏移是最强证据；工具不可用时可保留逐字 quote + section/paragraph/sentence 人类定位并把数值置 null（validator 会 warning），如实记 `quality_checks: not_run`，不得把未机检说成已验证。

## 1. 从任务倒推抽取范围

先问“题目要求回答/导出什么”，再决定读哪节、抽哪些结论。摘要里的背景陈述、方法步骤和结果结论不是同一层级；如果题目问关键结果，不要用方法定义充数。反过来，如果任务问方法或概念定义，则方法/定义就是合法主结果。每一条 assertion 都应能映射到任务的一个要求，或作为解释主结果的必要限定。

范围记录写到 `scope`。不要声称读了实际未打开的章节、未取得的补充材料或隐藏测试。只读摘要就说只读摘要；若要推断全篇，回到正文/表图。

## 2. 单条断言的判定

### 2.1 原子性测试

对候选断言尝试找反例：

1. 能否分别给两个不同部分标“真/假”？若是，通常拆开。
2. 是否在说“X 对 A 有效，但对 B 无效”？这是两个结果，拆成两条（或保留为一个有明确对照的交互断言，若原文确为交互）。
3. 是否把“剂量 A 升高指标 M，剂量 B 降低 M”？拆成剂量条件不同的两条。
4. “A 与 B 相关，并且 C 导致 D”是否出现？拆。
5. “X 是 Y 的必要条件且足以导致 Z”是否只是一个联合因果机制？这可以是单条，但必须把必要/充分及条件写清，不可简化成普通“X 导致 Z”。
6. “治疗组比对照组高 2.5 分（95% CI ...，p=...）”：比较方向、估计、区间是一个 quantitative 断言的组成部分；不要拆掉 comparator 或 CI 只剩“高了 2.5”。
7. “这提示 X 可能通过 Y 起作用”：这是 hedged mechanistic 断言；“X 是 Y 的原因”不是。模态不可省。

拆分的对象是独立真值单元，不是字词。过度拆会把限定语切碎导致误读；“保留复合句”也不能把整段塞进一个 `text`。

### 2.2 改写而不是增强

允许：解代词（these changes → the reported gene-expression changes）；把被动转主动且方向不变；把 `1 - 10/100.000` 规范为 `1–10 per 100,000`（在 `measurement` 记原写法）；补全隐含的主语（原文方法设计允许时）。

禁止：把 `associated with` 写为 `causes`；把 `may/might/suggests` 删掉；把动物/细胞/亚组结果推广到“人类/所有患者”；把 `in this study` 删除成普适规律；把 `no evidence of` 写成 `evidence of no`；把 `does not guarantee` 写成 `cannot`；把会议摘要/引用结果写成本研究重复验证。

否定和限定词是断言的一部分。`negative` 断言仍需证据：原文明确报告无变化/无关联/未发现，或明确说明局限。没有报告 ≠ 没有效应；后者若无直接否定证据，应放 `uncertainties`/`not_supported_claims`。

### 2.3 归属

- `current_study`：作者本研究的方法、分析、结果或明确推论。
- `cited_background`：作者写 “Previous studies/Beck et al./guidelines suggested...”，即使句子在 Results 也要归属被引用来源，不能包装成当前实验发现。
- `general_background`：定义、常识性背景，非本研究实证结论。
- `metadata`：标题、日期、标识符、许可等。

一个句子里若同时有作者数据与引用背景，拆成/归属清楚，必要时只保留与任务相关的部分。置信度评价我们的文本把握，不是给论文质量打分。

## 3. 最小充分证据

### 3.1 “最小充分”的含义

充分：把 quote 单独与必要上下文放回原文，读者能核验 `subject`, `predicate`, `object`, 方向、限定条件。最小：删除任何关键部分就会缺主语/比较者/否定/限定；不是只挑几个关键词。

常见错误：只引 “we found a significant increase” 而丢掉 “in the high-dose group only”；只引 “not associated” 丢掉了 “for overall survival, but associated for progression-free survival”；只引表格里的数字不引表头/分组；只引摘要的 “nanopublications can provide an incentive” 却改写成强因果“increase publication”。

多个相邻结果合成一个过强结论时，降低为直接能支持的那一小句，或若确为作者明确下的综合结论且有原句，直接引该结论并作为该条的证据。不要把 indirect 写成 direct。

### 3.2 表格、图、补充材料

- 先记录实际 `table`/`figure` 编号、题注/轴标签、行名、列名、单位、时间点和脚注。表格的 “value” 离开行列标签未必有意义。
- `quote` 必须能从 snapshot 原样匹配。对表格，优先引包含表头+行+数值的连续文本（若文本抽取格式允许）；否则使用多条证据：表头/定义一条，行/单元一条，并在 `rationale` 说明对应行列。不要用自己重排的 markdown 表格冒充原文引文。
- 图：引图题/轴标签/图注中的实际文字；若只能从图形像素读值且无文本层，用 OCR/表格工具并记录方法，标 `extraction_limited`/较低 confidence；不要凭趋势编数值。
- `page`/`table`/`figure` 等 locator 未知时不要猜。给真实 section/paragraph/sentence 或 OCR 位置和限制。

### 3.3 引文重定位

用 `scripts/nanopub.py locate --snapshot ... --quote-file ...` 找字面量；结果 `occurrences` 多于一条时扩展上下文直到唯一。返回 `char_start`,`char_end`,`line_start`,`line_end`,`page` 和 `quote_sha256`；全部写入。不要手工改偏移“凑”验证。若原文有连字符换行、连字 ﬁ/ﬁ、奇怪空格导致 PDF 提取不精确，回到 actual PDF/可用工具重取，或改用能逐字匹配的片段；不要暗中把 quote 改成一个原文没有的字符串。对确属 OCR 不确定的读法，降级并注明。

## 4. 关系归一化

`predicate.text` 保存该断言的关系原话；`predicate.relation` 是粗粒度受控标签。先按方向规则确认主语与宾语：被动句 “ABL1 is targeted by Imatinib” 变成 subject Imatinib → targets → object ABL1；否则会颠倒。`associated_with` 是对称/未指明方向，保留原文叙述顺序并在 `rationale` 说不是因果。`may_explain` 只用于原文有 may/might/could 的机制解释；确定性 `explains` 要慎重，原文只是提出可能性就不可升级。

词表只有候选标签，不是科学本体。若一个更具体本体术语不在原文中，不要自己添加。无标签时 `other`，不把不匹配的关系硬塞进词表。受控关系校验由脚本检查，但语义方向仍需人工复核。

## 5. 置信度与统计证据

`confidence.rating` 是**证据对齐的提取置信度**，不是 p 值、AUC、模型概率或研究质量。`basis` 必须针对本条写一句：例如 “direct sentence; low-dose subgroup only; exact numeric and CI quoted” 或 “author uses ‘might’; direct clause but speculative mechanism → moderate”。研究自己的不确定性（CI、p、n、模型）保留为 `measurement` / `limitations` 等，不把它改写成我们的 confidence。

建议：

- `high`：直接、明确、精确位置可回放、无碍理解的范围歧义；不等于“这个结论一定真”。
- `moderate`：直接但 hedged/概括性/来自二手数据库/特定小范围；或一步明确推理。
- `low`：间接/模糊/抽取损坏/冲突。能拆出更直接子断言就用它；否则宁可不升级成 assertion。

如果来源是作者自己声称、尚无独立复现，仍可 `direct/high` 忠实抽取，但在 limitations 说“single author-reported ...”。不能因你喜欢/怀疑结论而改 confidence。

## 6. 不确定性、未支持、冲突

`uncertainties` 记录结果边界，而不是失败清单：

- `not_reported`：材料没有报告某个请求值/比较；不要写 0 或 false。
- `ambiguous`：原文主语/比较者/时间点含混，解释和采取的处理。
- `metadata_missing`：标题/年份/作者/DOI 等不能从实际材料得到；null，不给假值。
- `extraction_limited`：扫描、OCR 损坏、PDF 表抽取缺列；说明可人工接管。
- `conflicting`：来源互相矛盾；同时记 `conflicts[]`。
- `scope_limit`：结论只适用某人群/模型/剂量，超出即不可推。
- `insufficient_evidence`：证据不足以判定主问题；状态相应 `cannot_determine`/`partial`。

`not_supported_claims[]` 放候选而非最终 assertion：原文没提、只是常识外推、仅从图趋势目测、或要求把相关改因果。写 closest_evidence_ids 便于复核为什么被拒。

`conflicts[]` 要有实际矛盾：例如同一暴露/结局/条件下两篇结果方向相反，或同一论文正文与表格数值不一致。不同剂量/人群/物种/结局往往是范围不同，不是冲突；写 scope。对冲突保留各自 attribution 和 quotes，不靠多数投票。

## 7. 结果复核清单

机械校验 (`nanopub.py validate`) 通过后，人/Agent 仍需逐条：

1. **覆盖**：题目每个小问和原始 `output_contract` 字段都真实被 `main_result`/root 字段覆盖；没有拿相关背景充主答案。
2. **单条可判真假**：复合发现是否拆；联合条件/比较者是否保留。
3. **忠实**：否定、hedge、主体、方向、亚组、时间、单位、剂量与引文一致；没有引用强于原文的结论。
4. **证据**：quote 逐字可回放，删任何必要部分会不充分；表格有行列表头；多来源引用明确。
5. **归因**：current/cited/general 正确；未把 background/hypothesis 写成结果。
6. **可追溯**：assertion→evidence→source→artifact/snapshot 链闭合；哈希/偏移/行号/页正确；缺失元数据 null + uncertainty。
7. **边界**：未报告/无法判断/冲突/候补未支持与主断言分开；`status` 真实。
8. **导出**：最终 JSON 重新通过 validator；`quality_checks` 写的是实际结果；没有把示例/占位符/凭证留在正式输出。

## 8. 什么时候用不了本 Skill

本 Skill 是“可验证断言账本”，不是原始实验数据再分析器、不是正式 RDF Nanopublication 发布器、不是文献查全工具。若任务要求全领域系统检索、真实投稿到 nanopub 网、或无法取得原文/PDF 文本层且 OCR 不可用，明确说明边界和可交付部分，不假称完成。对于没有可抽取科学断言的纯格式/表格转换任务，按原契约给结构化转换，assertions 可以为空/只含数据性事实，并在 status/uncertainty 里说明不适用范围。
