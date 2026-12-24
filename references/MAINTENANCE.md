# 维护、复用与来源说明

## 1. 版本与依赖

- Skill 名称：`evidence-grounded-paper-translation`；主脚本 `scripts/rt.py` 版本 `1.2.0`。
- 文本流程依赖：Python 3.10+ 标准库（本机以 Python 3.12 测试；使用了 `Path.write_text(..., newline=...)`）。不需要联网、模型 API、语言包、pip 包、环境变量或作者个人文件。
- PDF 是可选的便利入口：`prepare --input x.pdf` 只在当前 Python 已有 `PyMuPDF (fitz)` 或 `pypdf` 时用它读取实际文字层；本提交**没有捆绑**这两个包或它们的二进制。没有库/版式质量不足时，按 `SKILL.md` 使用评测运行环境实际提供的 PDF 文本/渲染/OCR 工具，输出带 `\f` 分页符或 Markdown 的实际文本再 `prepare`。
- 本机验证组合：Playground CLI 0.1.61；Windows；Python 3.12；可选 PDF 路径用 `pypdf` 实际解析自造三页 PDF（第 3 页空白无文字层，正确提示 OCR）。官方评测运行的是其自己的 DSH/Python 镜像；本机没有获得隐藏的 3 个正式案例或其结果。

## 2. 文件地图与提交约束

- `SKILL.md`：唯一入口；有效 YAML frontmatter 含 `name`/`description`；方向、不变量、合同优先、五阶段流程与失败处置。
- `scripts/rt.py`：实际工作脚本：`prepare → terms → batches → record → check → publish`。不调用模型、不联网、不安装依赖。
- `references/OUTPUT_AND_QA.md`：字段、状态、问题码、自动 QA 边界、人工复核表。
- `examples/minimal/`：自造合成微型论文、示例任务/合同、输入、锁定术语与已实际运行得到的示意输出；**都是 EXAMPLE ONLY**。
- `examples/minimal/checks/defect_demo.*`：只用于演示故意缺陷被 QA 捕获；不是待纠正的正式答案。
- `examples/minimal/extra_results.example.json`：示例合同要求的额外顶层字段（从实际术语表得到，仅示例）。
- `tests/test_rt.py`：标准库 unittest，15 个回归测试。

交付文本资源须满足题目运行时约束：不超过 50 个 UTF-8 文本文件、每个 ≤500 KB、合计 ≤2 MB、无符号链接。发布前可运行：

```bash
python3 - <<'PY'
from pathlib import Path
root=Path('submission')  # 以实际提交目录为准
files=[p for p in root.rglob('*') if p.is_file()]
print('files',len(files),'bytes',sum(p.stat().st_size for p in files),'max',max(p.stat().st_size for p in files))
assert len(files)<=50 and sum(p.stat().st_size for p in files)<=2_000_000 and max(p.stat().st_size for p in files)<=500_000
assert not any(p.is_symlink() for p in root.rglob('*'))
for p in files:
    p.read_text(encoding='utf-8')  # 必须都是 UTF-8 文本
print('OK')
PY
```

不要把 `__pycache__`、`.pyc`、临时目录、打包 zip 或本地绝对路径缓存放进 Skill 目录。示例输出中的本机绝对路径可改成相对 `examples/minimal/input_en.md` 以便分享；不要改其中的译文、数字、时间或 `case_id=SYNTHETIC-EXAMPLE-ONLY`。

## 3. 术语表格式与匹配规则

最小术语条目：

```json
{
  "term_id": "T001",
  "source_term": "open probability",
  "source_variants": ["open probabilities"],
  "target_term": "开放概率",
  "allowed_targets": [],
  "forbidden_targets": ["开启概率"],
  "match_case": false,
  "status": "locked",
  "evidence": [{"unit_id": "U0003", "anchor": {"page": 1, "paragraph": 3}}],
  "note": "为什么这样译"
}
```

- 必填：`term_id`（唯一）、`source_term`；强制条目还须 `status:"locked"` 且 `target_term` 非空。`proposed`/`draft` 等不强制，可在结果 uncertainty 中提示未确认。
- `source_variants`：列表；实际大小写/拼写/复数/缩写变体。匹配用 Unicode 不区分大小写（`match_case=true` 则区分）。支持空白灵活；拉丁字母结尾自动宽容普通复数 `s/es`。含正则元字符的术语被转义，不能写正则。
- 源术语按 ASCII 字母数字边界匹配；中文/符号术语也能用但边界为近似，维护后须在真实文本上抽查 `check` 的 `terminology.terms[].source_occurrences`。
- `target_term` 是唯一首选全篇目标；`allowed_targets` 只在真正规范等价时用；`forbidden_targets` 出现即 error。命中原文某单元后，译文应显式含首选/允许形式，整单元完全没用即 error。显式出现总次数（按最长形式不重叠计数）少于源命中次数默认只给 warning，因为自然中文可能用代词/省略合并；若该术语必须逐次重复，设置 `"occurrence_enforcement":"strict"` 可将该项升级为 error。不要通过大量 `allowed_targets`、改成 proposed 或删术语掩盖真实不一致。
- `status: locked` 但无 target、同一源/变体组映射多个冲突 target，会直接成 QA error。不要通过大量 `allowed_targets`、改成 proposed 或删术语掩盖真实不一致。
- 自动候选 `terms` 只按重复 fragment/缩写与标题加权打分，目的仅是召回；会混入泛词/子串。它不是领域知识库，不能自动锁定。语义正确性仍由翻译者查原文与规范译名确认。

## 4. QA 规则与阈值（1.2.0）

- 覆盖：原文每个 `unit_id` 必须有一条记录；未知/重复 unit_id 或重复 marker 报错。非空 target 计入已译；空只能配 `not_translated` + note 作为诚实局部失败。
- 数字：正则抓可见阿拉伯及全角数字、千分位/小数/科学计数法、紧邻 `%`/`‰`；比较用 Decimal 值规范化（`1,000`=`1000`、`50％`=`50%`、`10⁴`=`10^4` 的上下标指数转 `^`），保留负号（`−5%`≠`+5%`）；Counter 对照源/目标。少/改 error，多 warning。非数字中文数词不推断；复杂公式整体等价仍未自动求值。
- 单位符号：从归一化文本中数字后相邻的常见单位列表抽取并规范化 `µ→μ`、`℃→°C`，包括 g/L/s/M/m 等单字母（`1990s` 年份后缀不当秒）；缺/前缀改变 error，多出 warning。**英文拼写单位（days 等）与量纲语义不自动判**，仍须人工。
- 公式：抓取 `$...$`、`$$...$$`、`\(...\)`、`\[...\]` 及部分 LaTeX 控制序列；逐 token Counter 比。常见希腊字母宏与等价 Unicode 字母（`\alpha`↔α）规范化后等价，其余缺/变 error、多 warning。只做形式保护，不求值、不判断公式语义。
- 引用：抓 `[1]`, `[1–3,5]` 及简单含年份括号式；比较前规范化全半角括号/逗号/分号与短横线，方括号数字按规范化后的标记多重集，作者年按**首作者姓氏+年份集合**（允许 et al.→等）。方括号引用缺/变为 error；作者年缺/变或普通年份旁注仅为 warning（防误阻断）。上标引用、多作者顺序与复杂格式不保证。
- 缩写：`[A-Z]{2,}...` literal 未在译文中出现则 warning（标题/heading 跳过；常见标题/结构词忽略）；v1.2 对 `WWTPs` 这类复数缩略词与单数 `WWTP` 归一比较；混合大小写缩写不保证，不替代术语表与人工。术语出现次数也把保留的拉丁缩写与中文首选相邻出现视为显式实现（仍需整单元至少出现首选/允许译名）。
- 否定/模糊/关系（全部 warning，不阻断 `success`）：英文否定线索而中文无否定标记或数量少于源只提示核对（自然中文可合并 `neither…nor` 为一个“均未”）；v1.2 保留“不同意/不同意见”等真/假语境边界，只屏蔽 `不同抗生素` 这类非否定“不同”，同时保留 `不断/不少/不过/未来/是否/非常` 等非否定词形。`may/suggest/potentially` 等弱化线索缺项给 warning。direction（升降方向）、association/causation、only 词表守卫均只 warning：`increased survival`→“降低死亡风险”、`improved symptoms`→“减轻症状”、`relationship`→“关系”、`伴/伴有` 等等价改写不得误阻断；v1.2 因果词表补入“促成/助长/加剧”等自然表达。词表按单元、覆盖有限、不证明语义，不能为清 warning 改坏自然译文。
- 长度：正文类、源词≥8且汉字>0时 `汉字数/英文词数` 小于0.55或大于3.4给 warning；非硬拦截。不同目标语言或特殊文本公式可能不适用，需人工解释。
- 术语统计：`source_unit_term_hits` 是“单元×锁定术语命中”对数；`hits_using_canonical_or_allowed` 是其中含至少一次正确形式的对数。每单元重复次数默认额外 warning，可 strict；不能只看覆盖率而不看具体问题。
- 保留率：`preservation` 汇总 numeric_tokens/unit_symbols/formula_tokens/citation_markers 的源总数、缺失改动、保留数与保留率；仅统计非空已译单元，不覆盖语义，也不替代 coverage。
- 发布安全闸：`success` 必须有 QA 无 error + 全部单元非空且状态 translated/preserved + 识别到的 `output_contract` 字段/文件非缺；否则 exit 2。缺段/空占位/术语完全漏用或禁用/受保护记号缺失是 error；语言表层启发式仅 warning，避免误杀造成 partial。`contract_audit` 与 `record` 的 revision/change_log 自动记录见 `OUTPUT_AND_QA.md`。

## 5. 扩展/修改流程

1. 先读本文件与 `SKILL.md`；保持“不调用模型、不编造、不自动翻译”的边界。任何新规则先写清它防哪种真实失败、误报边界与人工复核办法。
2. 修改 `scripts/rt.py` 时更新顶部 `VERSION`（破坏 JSON 结构则同步 schema 字符串），保持 CLI 兼容或写迁移说明。新增 warning/error 时更新本文与 `OUTPUT_AND_QA.md`。
3. 重跑 `python3 -m unittest discover -s tests -v`；当前 **15/15** 应通过，覆盖干净示例 pass、缺陷稿实际 **7 error/9 warning**、success 安全闸（QA fail、uncertain 状态、合同缺字段均拒发）、partial 允许、启发式不误阻断等价改写、全角/千分位/正负号/单字母单位/科学记数格式、希腊公式宏与不规则术语复数、真实论文试点促成的“不同/不同意”语境、复数缩写识别、促成等因果表达、全角/作者年引用规范化、合同字段补齐后成功、formfeed 页锚、公式与文献、record 合并/修订元数据/重复 marker、缺失单元。测试临时目录用 `tests/_scratch/` 普通继承权限目录，结束自清；运行后清掉 `__pycache__`。
4. 用真实命令重新生成示例（不要手填结果代替运行）：准备合成输入→审阅/写最终术语→分批翻译/写答案→record→check→publish。更新 `examples/minimal/example_output` 与 defect demo 报告，保留 `EXAMPLE ONLY` 标识，检查无正式案例内容或凭证。
5. 再验证文件数/UTF-8/大小/无 symlink、JSON 可解析、相对链接/路径准确；用任务页或 CLI 的可用验证方式检查。发布新版本时在 `SUBMISSION.md` 更新实测数字（只写实际运行得到的）与未验证事项，不写虚构的官方得分/增益。

## 6. 来源、许可与维护边界

- 本 Skill、`rt.py`、文档、合成示例与测试为本题作答原创；算法用到 Python 标准库，未复制第三方源码/论文全文/私有数据。示例里的“研究”、器件、统计量、引用全是教学虚构，禁止作为真实科学知识引用。
- `pypdf/PyMuPDF` 仅在用户环境已安装时通过已有许可调用，不随包分发；其可用性与抽取版式由运行镜像决定。
- 维护优先关注：真实论文 PDF 的分栏/公式/表格抽取可靠性、启发式否定/术语匹配的误报漏报、超长文在平台请求/时间预算下的批次生产率。修改这些部分必须有新的真实/合成验证；本版本没有获得或声称任何隐藏案例的官方得分。
