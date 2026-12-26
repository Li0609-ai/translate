# Evidence-Anchored Nanopublication · Skill v1.1.0

面向科研阅读的**可核验断言账本**：把论文结论拆成可独立判真假的断言，绑定最小充分逐字原文与可回查定位，并导出机器可读结果。

> 本题「阅读14｜微型出版物（Nanopublication）」的 v1.1 优化版。Agent 运行入口是 [`SKILL.md`](SKILL.md)。v1.0 官方最终分 **62/100（outcome partial，attempt 183127）**；v1.1 是据该结果与真实论文小试点做出的迭代，**新官方分数以平台最新 attempt 为准，本文不预填**。

**GitHub 公开作品（本作品子目录）：** <https://github.com/Li0609-ai/translate/tree/main/nanopublication-reading14>。根级 [`GITHUB_URL.txt`](GITHUB_URL.txt) 第一行同一地址、第二行 `SKILL.md`；同仓库根目录另有用户既有的翻译作品，本提交不改动它。

## v1.1 改了什么（以及没证明什么）

v1.0 的正式运行被平台判为 `partial`，且没有多臂实测效果、没有 GitHub 链接；本地前版虽然严格校验/测试漂亮，正式得分只有 62。v1.1 据此做减法：

1. **先完整交付，再增量求完美。** 默认在获得主答案与主要证据时即写出 `/app/output/result.json`；不过度追求字段/示例/穷尽覆盖。典型聚焦问题 3–8 条、宽泛总结约 8–15 条，**20 条示例是压力样例，不是配额**。预算快尽时保存诚实 `partial` 并说明接管处。
2. **原始契约绝对优先。** 原题指定的每个回答字段、文件名、语言与输出位置先满足；断言账本是支撑而不是替代。若原题并非 claim-extraction（翻译/问答/表格），先完成它，账本只附关键证据。
3. **工具是增强，不是阻断。** `locate` 可用时保留 SHA-256 + Unicode 码点偏移 + 行/页完整回放。工具不可用/预算紧时允许保留逐字 quote 与真实 section/paragraph/sentence 人类定位，把不可算字段与 hash 置 `null`；validator 给明显 warning，不虚称 `--strict` 已通过。
4. **诚实记录真实对照，不包装成胜利。** 新增另一篇 CC BY 4.0 论文节选的独立基线 vs Skill 两臂试点和 2 位盲评。结果混合/偏负：两评审整体都略偏基线，Skill 的强项是证据可机检回放、冲突显式化与 confidence 校准；弱点是列举/方法的原子性不足。完整见 [`evaluation/PILOT_REPORT.md`](evaluation/PILOT_REPORT.md)。
5. **补上公开链接：** [`GITHUB_URL.txt`](GITHUB_URL.txt) 指向同仓库的本作品子目录；匿名即可打开。没有虚构 URL，也不覆盖该仓库原有翻译作品。

**未证明：** 该单篇小试点没有证明 v1.1 整体质量胜基线；没有测量延迟/tokens 或统计显著性。一次更激进拆分的预发布修订反而引入主结果错误，已回退并把失败写进报告。v1.1 官方得分仍须由平台给出。

## 包里有什么

| 路径 | 作用 |
|---|---|
| [`SKILL.md`](SKILL.md) | Agent 运行入口：v1.1 轻量优先流程、契约优先、证据回放、异常处理。 |
| [`scripts/nanopub.py`](scripts/nanopub.py) | 纯标准库 v1.1.0：`inventory` / `snapshot` / `locate` / `validate`；允许可选的 null 数值锚点并 warnings。 |
| [`assets/relation_vocabulary.json`](assets/relation_vocabulary.json) | 56 个受控关系标签、方向/hedge 规则、`other` 兜底。 |
| [`assets/result.template.json`](assets/result.template.json) | 可复制结果骨架（含占位符，不是结果）。 |
| [`references/field_dictionary.md`](references/field_dictionary.md)、[`references/annotation_rules.md`](references/annotation_rules.md) | 字段/状态语义；原子性、证据最小充分、图表数字、归因、冲突、失败边界。 |
| [`examples/minimal_worked_example/`](examples/minimal_worked_example/README.md) | v1.0 起保留的公开论文 CC BY 4.0 **富格式压力示例**：输入、case、20 断言结果、snapshot、实际严格校验报告。全部 `example_only`。 |
| [`examples/assertion_examples_20.json`](examples/assertion_examples_20.json)、[`examples/illustrative_checks.json`](examples/illustrative_checks.json) | 20 条可复用证据绑定样例（JSON 数组，非 JSONL）；13 个示例理解/边界自检题。不是正式题。 |
| [`evaluation/`](evaluation/PILOT_REPORT.md) | v1.1 新增的真实开放论文基线 vs Skill 诊断试点、原始两臂输出、预注册 rubric、盲评、局限、失败修订说明。 |
| [`tests/test_nanopub.py`](tests/test_nanopub.py) | **20 项**回归/变异测试。 |
| [`GITHUB_URL.txt`](GITHUB_URL.txt)、[`SUBMISSION.md`](SUBMISSION.md)、[`CHANGELOG.md`](CHANGELOG.md) | 公开链接、任务书说明、版本维护。 |

全部随包是 UTF-8 文本（`.md/.json/.py/.txt`），数量/大小远低于 50 个/500KB 每文件/2MB 总；无符号链接、二进制或凭证。v1.0 被平台预检拒绝的 `.jsonl` 资源已改为标准 `.json` 数组。

## 使用与自检

运行只需 Python 3.9+ 标准库。评测时 Skill 在 `/skills/weekly-skill`，实际读 `/input/task.md`、`/input/case.json` 及原始材料，写 `/app/output/result.json` 和原题额外要求的文件。

```bash
python3 scripts/nanopub.py version
python3 scripts/nanopub.py inventory --input-dir /input --out /app/work/inventory.json
python3 scripts/nanopub.py snapshot --input /input/paper.pdf --out /app/output/evidence_snapshots/SRC-001.txt
python3 scripts/nanopub.py locate --snapshot /app/output/evidence_snapshots/SRC-001.txt --quote-file /app/work/quote.txt
python3 scripts/nanopub.py validate --result /app/output/result.json --input-dir /input --json-out /app/work/validation_report.json
```

`snapshot` 对 PDF 优先用环境已有 `pdftotext -layout`；无则用实际 PDF/OCR 工具抽文本后 `--text-file`。偏移是规范化 UTF-8 文本的 Unicode 码点半开区间；行号 1 起。

在本包根运行：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v
python3 scripts/nanopub.py validate --result examples/minimal_worked_example/result.json \
  --input-dir examples/minimal_worked_example/input --strict \
  --json-out examples/minimal_worked_example/validation_report.json
```

最终本地实测：**20/20 测试通过**；富示例 **20 断言 / 21 证据（20 direct + 1 background）/ high 11、moderate 9 / 0 errors / 0 warnings**。新增测试确认：无定位工具时数值字段一起置 null 仅给警告、不会假称严格验证。机械验证只证明结构与绑定可回放，不证明断言原子性/科学忠实性；后者仍需语义审读。真实论文试点的诚实验证/盲评见 [`evaluation/PILOT_REPORT.md`](evaluation/PILOT_REPORT.md)。

## 适用条件与限度

适用于有真实可读材料的科研断言拆解、证据定位、来源元数据、不确定性/冲突与 JSON 导出。不是原始数据再分析器、系统综述查全、正式 RDF 发布/推理机，也不证明论文结论为真；扫描件/复杂图表若提取不确定须标记/降级，不得猜数值。正式三个固定案例/白板只在平台，本包无隐藏答案、无官方新分虚报。
