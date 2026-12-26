# 最小调用示例（仅为示例，不是正式答案）

本目录演示 `evidence-anchored-nanopublication` 的完整 I/O，是 v1.0 起保留的**富格式压力示例**。**它不是平台三个固定案例之一，也不是隐藏题集或白板。** `result.json` 顶层明确写了 `"example_only": true`。v1.1 默认只要求回答任务所需的 3–8 条（更宽总结约 8–15 条）高质量断言；不要把这里的 20 条当配额，也不要为达到它而延长预算。

## 真实来源与许可

示例材料来自一篇开放获取的真实论文（CC BY 4.0，PMC 页面载明）：

Mina E, Thompson M, Kaliyaperumal R, Zhao J, van Eelke der Horst, Tatum Z, Hettne KM, Schultes EA, Mons B, Roos M. **Nanopublications for exposing experimental data in the life-sciences: a Huntington’s Disease case study.** *Journal of Biomedical Semantics* 6:5 (2015). DOI `10.1186/2041-1480-6-5`; PMCID `PMC4603842`; PMID `26464783`.

- `input/paper_excerpt.md` 是从 [PMC 开放获取全文](https://pmc.ncbi.nlm.nih.gov/articles/PMC4603842/) 选出的若干完整段落，保留原文词句和顺序、规范化空白，并加引用与许可说明；省略的段落不用省略号伪造。它不是全文。
- `evidence_snapshots/SRC-001.txt` 是该示例文本逐字节一致的规范化 snapshot。
- `result.json` 中 20 条断言均为**本示例的演示标注**。它们从上述真实原文取证并保留归属、hedge 与范围；不是论文作者提供的金标，也不是对正式平台题的预写答案。
- `validation_report.json` 的 `result_path` 是作者机器上的绝对路径，只作真实运行记录；在别的机器复验请用下方命令重跑（会覆盖报告路径为你的实际路径）。

## 输入与调用

`input/task.md` 是明确标注的示例任务。`input/case.json` 给出示例 `case_id` 和示例 `output_contract`。在 Skill 根目录（本目录的两级父目录）运行：

```bash
python3 scripts/nanopub.py validate \
  --result examples/minimal_worked_example/result.json \
  --input-dir examples/minimal_worked_example/input \
  --strict --json-out examples/minimal_worked_example/validation_report.json
```

只想定位一个原文片段，可把逐字引文写入 UTF-8 文件 `quote.txt`（末尾换行会去掉），然后：

```bash
python3 scripts/nanopub.py locate \
  --snapshot examples/minimal_worked_example/evidence_snapshots/SRC-001.txt \
  --quote-file quote.txt
```

输出包含 `char_start`,`char_end`,`line_start`,`line_end`,`page`（本纯文本例子无分页 → `null`）与 `quote_sha256`；若匹配多处会如实报 `count > 1`，应扩上下文至唯一，不要猜偏移。

## 示意输出与实际自检

`result.json` 有：示例来源的题名/作者/年份/venue/版本/CC BY 4.0 许可、DOI/PMID/PMCID/URL、artifact 与 snapshot 的两个 SHA-256；20 条 `assertions`；21 个证据单元；4 条结构化不确定性；4 个被拒绝的过强候选；0 个实际冲突；可机读状态与变更记录。

最终 `nanopub.py validate --strict`（见同目录报告）的实际结果：

| 指标 | 实际值 |
|---|---|
| 断言 | 20 |
| 证据单元 | 21（`direct` 20，`background` 1 为 NP-010 的指代上下文） |
| 提取把握 | high 11，moderate 9，low 0 |
| 来源 | 1（真实开放论文摘录） |
| 结构/哈希/逐字偏移错误 | 0 |
| 警告 | 0 |
| 明确拒绝的过强候选 | 4 |
| 实际论文冲突 | 0 |

`validation_report.json` 是上面命令保存的机器报告，`tests/test_nanopub.py` 的 20 项回归测试还应全部通过（见 Skill 根目录 `README.md` 的命令）。这些数字是**本地示例的工程检查**，不是平台评测得分，也不是 Agent 质量增益的受控实验估计。v1.1 新增的“工具不可用时可保留逐字 quote/人类定位并把数值锚点置 null”的宽松路径有单独测试，且会产生 warning，不混称 `--strict` 全验证。

`../assertion_examples_20.json` 把 20 条完整 assertion 记录（含证据、定位、confidence、limitations）保存为标准 JSON 数组，便于复用/差异检查；每条也带 `example_only: true`。`../illustrative_checks.json` 是 13 个针对该示例的理解/边界自检问题及对应 assertion/evidence ID，不是正式测试集。

## 读这个示例时该看什么

- NP-010（染色质构象可能解释变化）：`might explain` 不可写成“已证实导致”；一条 direct + 一条 background 只用于补足 “these changes” 的指代。
- NP-015（不保证完整可复现）：保留 `does not guarantee`，不能加强成“不可能复现”。
- NP-018/019（Imatinib–ABL1、ABL1–autophagy）：只是关联/靶点示例，不能推出 Imatinib 治疗 HD；此候选被放入 `not_supported_claims`。
- NP-020（15 秒）：只限作者报告的单次查询，不是典型机器性能；超出范围的候选也被明确拒绝。
- 所有 quote 均来自 snapshot；变更 `text` 却不更新证据的“强化断言”可能语法仍合法，因此**必须**另做语义审读。验证器不会代替它，示例和文档都明确这样写。
