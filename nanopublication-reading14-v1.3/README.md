# Evidence-Anchored Nanopublication — lean v1.3.0

科研阅读的**可核验断言—证据账本**。Agent 唯一运行入口是 [`SKILL.md`](SKILL.md)：先直接回答真实任务，再把重要发现拆成可独立判断的原子断言，逐条绑定原文原句、真实定位、归属、把握与限制，返回扁平易读的 JSON。

> **v1.3 是根据真实官方分与独立盲评缺陷做的小步精修，不是恢复重框架。**
> 官方历史：v1.0 **62/100**，v1.1 **65/100**，v1.2 **70/100**，三次均 `outcome: partial`、`harbor_errors:0`。v1.3 已另行提交，新官方分以平台最新 attempt 为准，本文不预填。
>
> 公开作品（v1.3 独立子目录）：<https://github.com/Li0609-ai/translate/tree/main/nanopublication-reading14-v1.3>。根 [`GITHUB_URL.txt`](GITHUB_URL.txt) 首行同址、第二行 `SKILL.md`。v1.1/v1.2 保留在旧子目录，仓库原翻译作品未改。

## v1.3 的针对性改动

v1.0 是完整重 schema，官方 62；v1.1 加 GitHub/轻交付 65；v1.2 改成 lean schema、覆盖密集结果列表、强化最终主答案反向核对，官方升到 **70**（+8 相对 v1.0）。两次独立小试点仍只是和强基线接近或微幅领先，未到“稳赢”。v1.3 只修正 v1.2 两名盲评审给出的具体残余问题：

- **拆掉残余复合结论：** 即使同一句， “colonize surfaces **and** survive in biofilms” 是两条；“需要更多数据 **and** 旧稀释观念过时”是两条；列表/方法包继续逐项拆。
- **新增 `claim_role`：** `reported_result` / `method` / `authors_interpretation` / `background` / `limitation` / `definition`。作者说“findings highlight…”是明确引用的作者解释，不再与测量结果混淆；`support: direct` 只表示原句明说这个解释，不表示解释已被证明。
- **技术措辞更忠实：** 源文的 McFarland 压缩表达不硬改写成“assay method was diluted”这种会改变施事对象的措辞，写 Kirby–Bauer 方法“with dilution to the 0.5 McFarland standard”或保留源文措辞。
- **边界清单更具体：** 单位/总体歧义（species vs isolates）、列入实体与框架不一致、目的/能力 vs 已证结果、缺纵向/对照却称 emerging/trend、缺图/对照/定量、相关≠因果与缺现场/临床/转移证据、不显著≠无效应。
- **主答案更直接：** `main_result.summary` 第一句直接回答问题，不先铺背景；随后少量凝练要点覆盖正/负关键结果，保持 hedge/归属，并逐句对应 assertion。
- 其余仍是轻量：可选 293 行 `nanopub_lite.py`，无强制哈希/码点/嵌套工具链；公开真实论文试点全部保留。

## 包内容（19 个文本文件）

| 路径 | 作用 |
|---|---|
| [`SKILL.md`](SKILL.md) | v1.3 唯一阅读判准；约 15.9 KB，含 claim_role、扩展边界、直接回答要求。 |
| [`scripts/nanopub_lite.py`](scripts/nanopub_lite.py) | 纯标准库 v1.3.0 轻量结构/枚举/可选逐字校验；含非法 claim_role 拒绝；可选非语义裁判。 |
| [`assets/result.template.json`](assets/result.template.json) | 更新到 schema `nanopub-reading-lean/1.3` 的占位模板（不是成品）。 |
| [`tests/test_lite.py`](tests/test_lite.py) | 3 项回归：50 条真实试点 strict 通过；5 类结构/quote 变异拒绝；模板不能冒充结果。 |
| [`evaluation/`](evaluation/PILOT_REPORT.md) | 相同真实开放论文节选的独立基线 vs v1.3 两位新盲评、原始输出/映射/verdict/来源许可/负结果。 |
| [`GITHUB_URL.txt`](GITHUB_URL.txt)、[`SUBMISSION.md`](SUBMISSION.md)、[`CHANGELOG.md`](CHANGELOG.md) | 公开链接、任务书说明、实际迭代历史。 |

全部 UTF-8 `.md/.json/.py/.txt`，无二进制/符号链接/凭证，大小数量远低限制。

## 使用

评测把目录装入 `/skills/weekly-skill` 后，Agent 读实际 `/input/task.md`、`/input/case.json` 和真实材料，按 `SKILL.md` 写 `/app/output/result.json` 及原题另需文件。原始 `output_contract` 字段优先；本账本补充。

```bash
python3 scripts/nanopub_lite.py validate --result /app/output/result.json --strict   # 可选
```

本地自检：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v
python3 scripts/nanopub_lite.py validate --result evaluation/skill_run/result.json --strict
```

本机实际：3/3 tests OK；v1.3 试点 **50 assertions / 50 exact quote references / roles 28 result+13 method+5 interpretation+3 background+1 definition / confidence high36 moderate14 / support direct46 indirect1 background3 / 11 uncertainties / 11 rejected over-claims / 1 unresolved conflict / 0 errors / 0 warnings**。`support: indirect` 是 9%–27% 联合范围被谨慎列为推断，另有质疑其措辞偏强；原盲评公开保留，不隐藏弱点。

## 真实论文独立盲评（本地诊断，非官方）

同一 CC BY 4.0 开放论文 553 词节选（Bhikhoo et al., PLOS One 2025，DOI `10.1371/journal.pone.0329599`），基线 43 断言 vs v1.3 50 断言；新两位独立预注册 rubric 盲评：

| 0–10 均值 | 无 Skill 基线 | v1.3 |
|---|---:|---:|
| 直接性/覆盖 | 8.75 | **9.0** |
| 原子性 | 8.75 | **9.5** |
| 忠实性/范围 | **9.25** | 9.0 |
| 证据可追溯 | 9.5 | 9.5 |
| 边界/结构 | **9.5** | 9.25 |
| **总体** | **9.15** | **9.25** |
| 偏好 | 0 胜 1 平 1 负 | 1 胜 1 平 0 负 |

- 评审1：v1.3 **9.4** vs 基线 9.2，偏 v1.3（中等把握）。
- 评审2：两者 **9.1 平手**（中等把握）。
- 均值差仅 **+0.10/10**；比 v1.2 的“1:1 分歧”略好（现在没有评委把基线排在前面），但仍是**微小/非决定性**收益，不能称统计显著或官方必然提分。
- 残余缺陷被公开保留：物种断言把上一句 biofilm 上下文带入带 adjacency 推断（已标 reason）；9–27% 写成 “pooled” 比原文更武断；部分边界计数少于基线；主摘要仍偏长。具体在 raw verdicts 和 [`PILOT_REPORT.md`](evaluation/PILOT_REPORT.md)。

任何官方实际效果/使用增益仍只看平台对固定三案的最终结果。我们只声称已实测的分数历史、结构/逐字自检与这次有限的独立盲评，不用自述替代证据。
