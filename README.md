# paper-to-academic-deck

把一篇论文编译成一套**能讲、能核验、能改**的学术汇报幻灯片：一页一个主张，每页挂着
论文里的图/表/结论，页级溯源到行号或页码，交付 PPTX + 预览件 + 证据映射表。

```bash
python3 main.py                              # /input → /app/output（执行契约默认值，无 shell 依赖）
python3 main.py ./case ./out ./work          # 本地指定目录
sh run.sh                                    # 同一件事的 POSIX sh 版
python3 resources/selftest.py                # 离线自查：合成案例 + 16 项断言
```

入口退出码 0 表示 `/app/output/result.json` 已写出。**两个入口做的是同一件事**：
执行镜像通常只有 `sh` 没有 `bash`，所以 shell 版写成 POSIX，另外提供纯 Python 版兜底。

- 示例输入与调用方式：`examples/minimal_example.md`
- 回归结果（五例 + 自检 + 一条坏输入）：`TEST_RESULTS.md`
- 运行时依赖与预算：`environment/resources.yaml`
- 题目要求的作品说明：`SUBMISSION.md`

## 它解决的问题

论文是连续叙述，PPT 是页级离散表达。把段落切成行贴进页面，产物会**看起来像 PPT 却进
不了真实科研流程**：主线丢了、图号与引用错位、示意图被当实验数据、长句溢出页面或被
自动缩成看不清的小字、模板被覆盖、备注重复页面文字、换台机器字体一换就崩。

这个 skill 把"能交付"和"讲对了"拆成可检查的东西：每页有主张、主张有原句、原句有定位、
数字能逐字回溯、备注不重复页面、版面用同一把尺量过。

## 三道分层，以及为什么

一页 deck 最容易出的问题不是写不出来，而是**写错了还看不出来**。所以这里不是一条直线
流水线，而是三层，每层都能独立失败：

1. **基线层**（`resources/floor.py`，纯标准库）先把契约要求的文件落盘：一份能打开、
   占位符合法、文字是原文的 deck。它刻意做得糙——页面按材料顺序排，不做主张提炼——
   但它只做一件事：保证后面任何一步崩掉时，案例仍然有交付物，而 `LIMITS.md` 会写明
   "这是基线，没有主线"。`status` 一律 `partial`。
2. **引擎层**（`resources/compile.py`）做真正的工作：读材料 → 对齐图注 → 抽页级主张 →
   排版出 deck → 重开校验 → 写证据映射与讲稿。它只写 `work/stage`，绝不半覆盖基线。
3. **合并层**（`resources/merge.py`）逐件过机械门槛：deck 要能当 zip 重开、页数与自己
   的 `presentation.xml` 一致、每个 XML 可解析；计划要每页有主张和备注；证据要每页有定位。
   过不了就退回基线，并把理由写进 `LIMITS.md` 与 `status`。

这样做是因为一次真实失败：能跑的引擎如果直接写 `/app/output`，一次异常就会留下半个目录，
外部看到的是"没有交付"，而不是"交付了一份有缺点的 deck"。

**整套退回**是一条硬规则：deck 没过门槛时，计划、证据、讲稿也一律不采纳——否则交付的
就是"关于另一份文件的文档"。

## 一次运行发生了什么

```
main.py / run.sh
 ├─ floor.py      → output/deck.pptx + 契约字段 + LIMITS.md（基线，status=partial）
 ├─ compile.py    → work/stage/*（引擎，scan → figs → plan → build → validate → docs）
 └─ merge.py      → 逐件过门槛，改写 status，把退回项追加进 LIMITS.md
```

| 阶段 | 关键动作 | 失败时 |
|---|---|---|
| `scan.py` | PDF/MD/CSV 取文字，块级定位（`L12-14`、`p.3`、`¶7`）；跳过输出目录与生成物，避免把上次的 `EVIDENCE_MAP.md` 当材料 | 记 `unreadable`，不猜内容 |
| `figs.py` | `Figure 1.` / `Table 1.` 与位图、正文 `(Fig. 1)` 三方对齐 | 对不上的图进 `orphan_images`，不硬塞给某页 |
| `claims.py` | 句级角色级联判定 + 标题生成 + 数值抽取 | 无角色句不进页面 |
| `plan.py` | 页序、分栏、字号回退、要点移出、备注生成 | 放不下就记 `CHANGE_LOG.md` |
| `build.py` | 写 OOXML 包、嵌位图、找渲染器出预览 | 无渲染器 → 几何证明预览并明说 |
| `validate.py` | **重开** pptx 做 17 项检查 | error 级不过 → `status=partial` |

## 交付物

| 文件 | 作用 | 可编辑 |
|---|---|---|
| `deck.pptx` | 主交付：模板占位符里的真文字、真表格、真位图 | 是 |
| `preview.pdf` / `preview_slideNN.png` | 渲染件，核对版面与溢出 | 否（预览） |
| `SLIDE_PLAN.json` | 页级计划：角色、主张、要点、字号、图号、备注 | 是 |
| `EVIDENCE_MAP.json` / `.md` | 每页主张/要点/图注的原句 + 定位 | 是 |
| `SPEAKER_NOTES.md` | 讲稿：过渡、强调点、被问到的补充（不重复页面文字） | 是 |
| `CHECKS.json` | 17 项自检，`error` / `warn` 两级 | 是 |
| `CHANGE_LOG.md` | 版面取舍记录（删掉的内容仍在证据映射里） | 是 |
| `LIMITS.md` | 限制、图表状态、退回基线的部分 | 是 |
| `SOURCE_MAP.json` | 读了什么、用什么读的、多少字符 | 是 |
| `result.json` | 契约字段 + `status` + 不确定性 + 改动记录 | 是 |

## 模板即数据

模板不是随包附带的二进制 .pptx（提交包只收文本），而是 `resources/pptlib/tmpl.py` 里的
四张表：画布尺寸、字号阶、版心几何、四个 layout（title / section / content / statement）
的占位符框。`ooxml.py` 把它们物化成真正的 slideMaster + slideLayout，所以 deck 打开时是
"有模板的"，标题在 title 占位符里、图在 picture 占位符里、页脚页码各就各位，全部可改。

换成本单位的模板：改这四张表，校验器和预览会跟着用新数字——它们读的是同一份几何，
不存在"渲染按 A 算、校验按 B 算"的假通过。

## 排版度量

没有字体引擎也能判断"排不排得下"：`textfit.py` 用 em 近似宽度（CJK 全角按 1.0，
大写 0.68，数字 0.556…），行距 `1.20`，段间距 `0.42` 行，并留 8% 余量。

- 先按 `body 18pt` 排；放不下逐级缩到 `body_min 14pt`；
- 还放不下就把要点移出页面（记进 `CHANGE_LOG.md`，原句留在 `EVIDENCE_MAP`）；
- `fit_size()` 宁可返回 `None` 也不缩到 8pt——只能靠 8pt 才装下的页面，是内容错了，
  不是字号错了。

## 状态语义

| status | 何时 |
|---|---|
| `success` | deck 由引擎生成、重开校验通过、17 项 error 级全过、每页有主张与定位 |
| `partial` | 材料有缺口（空输入、读不出的 PDF、无图注），或有核心件退回基线 |
| `failed` | 核心产物缺失（连基线都没写出来） |

`status_reason` 写人话，`LIMITS.md` 写细节，`uncertainty[]` 写结构化原因。**不假通过**：
一条读不出的 PDF 不会变成"材料里没有这一段"。

## 适用的与不适用的

适用：有文字层的论文 PDF、Markdown/LaTeX 稿件、带图表与数值表的研究材料；目标是
10–20 分钟的组会/答辩/journal club 汇报。

不适用：把论文读出新结论（这里只搬运材料里的结论）、科研绘图美化、写作润色、
非论文材料（营销稿、代码仓库、纯数据表）。

## 限制

- 无渲染器时预览是**几何证明**（真实文字 + 度量条 + 解码位图），不是字体渲染；
  `preview.notes` 与 `LIMITS.md` 都会明说。
- 中文换行按字切分，英文按词；混排时以"不溢出"优先，可能比人工排版保守。
- 只认 `Figure N` / `Table N` 形式的图注；无编号的图注不进图注表。
- 表格只搬标签列 + 一个数值列（超过 8 行截断），完整表在源文件里。
- 不生成新结论、不做统计检验、不改写数值。

## 维护

- 换模板：`resources/pptlib/tmpl.py` 四张表。
- 换线索词：`resources/claims.py`（中英线索词、`SPLIT`、`CASCADE`）。
- 回归：`python resources/selftest.py`（16 项）；五例端到端数字见 `TEST_RESULTS.md`。
- frontmatter：`python resources/frontmatter_check.py SKILL.md`。

版本 1.0.0 · Python 3.8+ · 零第三方依赖（PDF 抽取优先用 `pypdf`，缺失时降级）
