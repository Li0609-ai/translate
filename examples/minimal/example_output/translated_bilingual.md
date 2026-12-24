# 科研文献双语对照译文 / Evidence-anchored bilingual translation

- case_id: `SYNTHETIC-EXAMPLE-ONLY`
- status: `success`
- source: `examples/minimal/input_en.md`
- target language: `zh-CN`
- units: 7; QA: `pass` (errors 0, warnings 0)

> 每段按稳定编号对齐。英文原文来自实际输入抽取；中文为翻译工作结果。原文证据定位见段首锚点及 `result.json`/`source_map.json`。

## 全篇术语表（锁定项）

| ID | 原术语 | 译名 | 依据定位 |
|---|---|---|---|
| T001 | light-driven ion gate | 光驱动离子门 | U0001 p.1；U0003 p.1；U0005 p.1；U0006 p.1 |
| T002 | open probability | 开放概率 | U0003 p.1；U0005 p.1 |
| T003 | cofactor | 辅因子 | U0003 p.1；U0005 p.1 |
| T004 | blue light | 蓝光 | U0003 p.1 |

## 逐段双语对照

### U0001 · title · 页 1 · 段 1 · 小节 —

**原文 / Source**

```text
Illustrative micro-paper: a fictional light-driven ion gate (SYNTHETIC TEACHING EXAMPLE — NOT A REAL STUDY)
```

**译文 / Translation**（status: `translated`）

```text
说明性微型论文：一个虚构的光驱动离子门（合成教学示例——并非真实研究）
```

### U0002 · heading · 页 1 · 段 2 · 小节 Abstract

**原文 / Source**

```text
Abstract
```

**译文 / Translation**（status: `translated`）

```text
摘要
```

### U0003 · body · 页 1 · 段 3 · 小节 Abstract

**原文 / Source**

```text
We describe a fictional light-driven ion gate to illustrate paragraph-level translation. The synthetic gate nominally opens under blue light and is described as “closed” in the dark. In our illustrative dataset (n = 24; fabricated for this example), the mean open probability was 0.72 ± 0.04 under blue light and 0.08 ± 0.02 in the dark. We did not observe opening in the absence of the cofactor. These numbers are invented for the example and must not be cited as evidence.
```

**译文 / Translation**（status: `translated`）

```text
我们描述一个虚构的光驱动离子门，用以说明段落级翻译。该合成离子门名义上在蓝光下开放，在黑暗中被描述为“关闭”。在我们用于说明的数据集（n = 24；为本次示例虚构）中，蓝光下的平均开放概率为 0.72 ± 0.04，在黑暗中为 0.08 ± 0.02。在辅因子不存在时，我们未观察到开放。这些数字是为本示例虚构的，不得被引用为证据。
```

### U0004 · heading · 页 1 · 段 4 · 小节 Model and predictions

**原文 / Source**

```text
Model and predictions
```

**译文 / Translation**（status: `translated`）

```text
模型与预测
```

### U0005 · body · 页 1 · 段 5 · 小节 Model and predictions

**原文 / Source**

```text
In this toy model, the gate current is defined by $I = g_0 p_{\mathrm{open}} (V - E_{\mathrm{rev}})$, where $p_{\mathrm{open}}$ is the open probability and $E_{\mathrm{rev}}$ is the reversal potential. The light-driven ion gate may respond to repeated pulses, but this toy dataset does not establish causality. Increasing the cofactor concentration from 1 mM to 2 mM is predicted to raise the open probability; we did not test a concentration above 2 mM.
```

**译文 / Translation**（status: `translated`）

```text
在这个玩具模型中，门电流由 $I = g_0 p_{\mathrm{open}} (V - E_{\mathrm{rev}})$ 定义，其中 $p_{\mathrm{open}}$ 是开放概率，$E_{\mathrm{rev}}$ 是反转电位。光驱动离子门可能对重复脉冲作出响应，但这个玩具数据集并不能确立因果关系。据预测，将辅因子浓度从 1 mM 提高到 2 mM 会提高开放概率；我们没有测试高于 2 mM 的浓度。
```

### U0006 · body · 页 1 · 段 6 · 小节 Model and predictions

**原文 / Source**

```text
**Table 1. Invented parameter values.** The illustrative light-driven ion gate uses a nominal capacitance of 5 pF and a pulse duration of 10 ms [1]. Figure 1 is only a placeholder reference in this synthetic text.
```

**译文 / Translation**（status: `translated`）

```text
**表 1. 虚构的参数值。** 该说明性光驱动离子门采用 5 pF 的标称电容和 10 ms 的脉冲持续时间 [1]。图 1 只是本合成文本中的一个占位引用。
```

### U0007 · body · 页 1 · 段 7 · 小节 Model and predictions

**原文 / Source**

```text
Note: Every name, value, citation, and result in this file is invented for a minimal software example, not a report of a real experiment. [1] is a fictional reference marker, not a real paper.
```

**译文 / Translation**（status: `translated`）

```text
说明：本文件中的每个名称、数值、引用和结果都是为一个最小软件示例而虚构的，并非真实实验的报告。[1] 只是一个虚构的文献引用标记，并非真实论文。
```
