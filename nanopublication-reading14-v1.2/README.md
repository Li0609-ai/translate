# Evidence-Anchored Nanopublication — lean v1.2.0

科研阅读的可核验断言—证据账本。给 Agent 的唯一运行入口是 [`SKILL.md`](SKILL.md)：先回答真实任务，再把重要发现拆成可独立判断的原子断言，逐条绑定原文原句、定位、归属、把握与限制，最后返回扁平、易读的 JSON。

> **这是 v1.2 精简重写，不是继续堆叠规则。** 官方历史：v1.0 attempt 183127 **62/100 `partial`**；v1.1 attempt 183241 **65/100 `partial`**，二者 `harbor_errors:0` 且完整跑完。v1.2 已另行提交，**新官方分由平台最新 attempt 决定，本文不预填**。
>
> 公开作品（v1.2 独立子目录）：<https://github.com/Li0609-ai/translate/tree/main/nanopublication-reading14-v1.2>。根级 [`GITHUB_URL.txt`](GITHUB_URL.txt) 第一行同址、第二行 `SKILL.md`。此前 v1.1 留在 `nanopublication-reading14/`，原翻译作品仍在仓库根目录，均不改动。

## 为什么再次重写

v1.0 的严格 schema/长 validator/20 条富示例自检很好，但官方只给 62；v1.1 加了 GitHub、公开对照与更轻的交付策略，只升到 65，仍然 `partial`。同时 v1.1 的独立真实论文盲评中两位评审都略偏好强基线，说明“更多强制字段/更多规则”本身没有证明阅读质量更高；一次更激进的拆分规则修订还引入主结果错误，已回退。

所以 v1.2 做减法：

- **单一直接的 v1.2 判准**：`SKILL.md` 13.7 KB / 202 行（旧版 15.2 KB）；长度接近但规则重心从旧版 Schema/哈希/工具分层改为直接阅读、原子拆分与最终反向核对。不再默认要求 SHA-256、码点偏移、嵌套 evidence 数组、旧 v1.0 schema 或重型验证器。
- **全新扁平 lean schema**：每条断言直接带 `text / subject / relation / object / evidence / locator / attribution / support / confidence / confidence_basis / limitations`。48 条试点结果是约 108 KB 的纯文本 lean JSON，字段更少、每条更直接（文件体积并非更小；是因为覆盖了更多原子条目）。
- **覆盖与原子性同时要：** 不给“3–8 条”上限；结果密集的原文可自然产生 20–40 条。六个物种/六个药物/多个方法事实各自成断言；观察结果与作者解释分开；不把作者结论升级成证明。
- **最强收益步骤固定为最终审计：** 单独回读 `main_result.summary`，对原文逐词检查方向/极性/最高级/数字（如 most susceptible 不能写成相反），并核对摘要每句都有对应 assertion。
- **可选 `nanopub_lite.py`** 只做结构/枚举/ID/逐字 quote 检查；不是语义裁判，不强制使用。模板、公开真实论文试点均保留，全部明确标为本地诊断而非官方答案。

**没证明什么：** v1.2 只是更简、更有针对性的候选；小试点仍不能证明官方得分提升。真实对照结果见下。

## 包内容

| 路径 | 作用 |
|---|---|
| [`SKILL.md`](SKILL.md) | v1.2 唯一运行规范：读契约→覆盖扫描→原子/忠实断言→逐字证据→lean JSON→最终反向审计→失败处理。 |
| [`scripts/nanopub_lite.py`](scripts/nanopub_lite.py) | 纯标准库 v1.2 轻量结构校验，281 行 / 11.9 KB；可查 `--strict`。 |
| [`assets/result.template.json`](assets/result.template.json) | 可复制 lean JSON 骨架（占位符；validator 会拒绝直接使用模板）。 |
| [`tests/test_lite.py`](tests/test_lite.py) | 3 项测试：48 条试点结果 strict 通过；5 类结构/quote 变异被拒；模板未被误当完成品。 |
| [`evaluation/`](evaluation/PILOT_REPORT.md) | 同一真实开放论文节选的独立基线 vs lean v1.2 盲评：原始两臂结果、预注册 rubric、匿名映射、两位 blind verdicts、来源/许可/负结果。 |
| [`GITHUB_URL.txt`](GITHUB_URL.txt)、[`SUBMISSION.md`](SUBMISSION.md)、[`CHANGELOG.md`](CHANGELOG.md) | 公开链接、任务书三块说明、历史与维护。 |

仅 UTF-8 `.md/.json/.py/.txt`，无符号链接/二进制/凭证，低于 50 个/500KB 每文件/2MB 总限制。

## 使用

评测把 Skill 安装为 `/skills/weekly-skill` 后，Agent 读实际 `/input/task.md`、`/input/case.json` 与源文件，按 `SKILL.md` 写 `/app/output/result.json`（原 `output_contract` 字段仍必须放根级并优先回答）。可选校验：

```bash
python3 scripts/nanopub_lite.py validate --result /app/output/result.json --strict
```

本地测试：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v
python3 scripts/nanopub_lite.py validate --result evaluation/skill_run/result.json --strict
```

本机实测：**3/3 tests OK；lean 试点 result 48 assertions / 48 verbatim evidence / high 44 + moderate 4 / support direct 47 + background 1 / 0 errors / 0 warnings**。这是结构/逐字验证的实际结果，不是阅读质量或官方分数。

## 真实论文诊断对照（不是官方分数）

同一篇 CC BY 4.0 开放获取论文 553 词节选（Bhikhoo et al., PLOS One 2025，DOI `10.1371/journal.pone.0329599`），基线 43 断言 vs v1.2 48 断言，2 位预注册 rubric 盲评：

- 一位评审判 v1.2 更好（9.5 vs 9.0），一位判基线略好（v1.2 9.0 vs 基线 9.25）。
- 两人总体均值：v1.2 **9.25/10**，基线 **9.125/10**——差仅 +0.125，1:1 分歧，**不能称决定性胜利**。
- v1.2 的 traceability 两人都给高分（均值 9.75 同基线），atomicity 均值更高（9.25 vs 8.75）；两人都指出 v1.2 仍有少数合并/措辞问题（如 colonization+survival、McFarland 表述、解释句 support 分类）。如实保留在原始 verdicts 与报告里。

此前 v1.1 的两位盲评都略偏基线；v1.2 至少在此次诊断中变得有竞争力。但单篇、一次、同一模型评审不构成统计证据；只有平台官方三案评分才是正式信号。若官方仍低，下一步不应再盲改 prompt，而需要拿到真实案例/逐项反馈。
