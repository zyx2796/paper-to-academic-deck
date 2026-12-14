# paper-to-academic-deck

把论文（或既有演示稿）编译成一套**能讲、能核验、能改、并且真的套在指定模板里**的
学术汇报幻灯片：一页一个主张，每页挂着论文里的图/表/结论，页级溯源到行号或页码；
给了 `.pptx`/`.potx` 模板就沿用它自己的母版、版式与主题，输出 PPTX + 预览件 +
证据映射 + 版式审计。

```bash
python3 main.py                              # /input → /app/output（执行契约默认值，无 shell 依赖）
python3 main.py ./case ./out ./work          # 本地指定目录
sh run.sh                                    # 同一件事的 POSIX sh 版
python3 resources/selftest.py                # 离线自查：合成案例 + 25 项断言（含模板适配）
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
| `build.py` | 有模板走 `tplread`+`adapt`（套模板版式）；否则写内置 OOXML 母版；嵌位图、找渲染器出预览 | 无渲染器 → 几何证明预览并明说 |
| `validate.py` | **重开** pptx 做检查（20 项；有模板 27 项），含模板部件逐字节比对 | error 级不过 → `status=partial` |

## 交付物

| 文件 | 作用 | 可编辑 |
|---|---|---|
| `deck.pptx` | 主交付：模板占位符里的真文字、真表格、真位图 | 是 |
| `preview.pdf` / `preview_slideNN.png` | 渲染件，核对版面与溢出 | 否（预览） |
| `SLIDE_PLAN.json` | 页级计划：角色、主张、要点、字号、图号、备注 | 是 |
| `EVIDENCE_MAP.json` / `.md` | 每页主张/要点/图注的原句 + 定位 | 是 |
| `SPEAKER_NOTES.md` | 讲稿：过渡、强调点、被问到的补充（不重复页面文字） | 是 |
| `TEMPLATE_MAP.json` | 模板来源与 sha256、版式清单、每页版式绑定与占位符几何 | 是 |
| `PAGE_AUDIT.json` | 逐页审计：版式、占位符、字号、图框、偏差、备注字数 | 是 |
| `FIT_LOG.md` | 字号阶梯与每页取舍（要点放入/原文、图片适配、偏差） | 是 |
| `CHECKS.json` | 20 项自检（有模板 27 项），`error` / `warn` / `hint` | 是 |
| `CHANGE_LOG.md` | 版面取舍记录（删掉的内容仍在证据映射里） | 是 |
| `LIMITS.md` | 限制、图表状态、退回基线的部分 | 是 |
| `SOURCE_MAP.json` | 读了什么、用什么读的、多少字符 | 是 |
| `result.json` | 契约字段 + `status` + 不确定性 + 改动记录 | 是 |

## 模板就是模板

模板不是"一组配色"。如果拿不到模板本体，就只能写一个像它的版——这正是本题列出的
第一种失败（"母版与版式并没有真正继承"）。所以这里把模板当成**包**来读：

1. `pptlib/tplread.py` 解包，读 `presentation.xml`（画布）、`slideMasters/*`（母版及
   占位符几何）、`slideLayouts/*`（每个版式的 `type`、`name`、占位符 `(type, idx)`）、
   `theme1.xml`（major/minor 字体、scheme 配色）。layout 省略 `<a:xfrm>` 时，几何从
   母版的同名占位符继承——只读 layout 会得到"没有几何"的假结论。
2. `pptlib/adapt.py` 按页面需要挑版式（结构打分，不看文件名），写
   `<p:sldLayout r:id>` 指向模板自己的版式 part，文字进同 `(type, idx)` 的占位符，
   **不写字体名、不写 hex 色值**，让主题真正起作用；正文框取面积最大的那个（内容版式
   常带一个 0.86 in 的图注框，取错就会"一条要点都放不下"）。
3. 图片按占位符容器等比 contain 居中；版式没有图片框时才把正文框分栏，并记 deviation。
4. 母版、版式、主题、媒体等 part **按字节复制**，不做重新序列化——真实模板里的
   `mc:Ignorable` 一类命名空间声明会在树重写时被丢掉，那会让 PowerPoint 拒绝打开。

没有模板时用 `pptlib/tmpl.py` 的内置母版兜底（仍是真母版 + 四个版式，不是截图）。
两条路写出的包结构一致，校验器不需要知道走的是哪条。

证据不是自述，是四个能被独立复核的事实：模板部件逐字节相同、每页 layout 关系解析到
模板版式、每个占位符 `(type, idx)` 在版式里存在、图片宽高比与源图一致（±2%）。

## 排版度量

没有字体引擎也能判断"排不排得下"：`textfit.py` 用 em 近似宽度（CJK 全角按 1.0，
大写 0.68，数字 0.556…），行距 `1.20`，段间距 `0.42` 行，并留 8% 余量。

- 有模板时用**模板占位符的真实尺寸**量，起始字号取计划字号（正文 18pt）；
- 放不下时按 1pt 阶梯下调，**最低 16pt**（压到 8pt 的"能放下"等于不可读）；
- 到 16pt 仍放不下就把要点移出页面（记进 `CHANGE_LOG.md`/`PAGE_AUDIT.json`，
  原句留在 `EVIDENCE_MAP`）；
- 只能靠 8pt 才装下的页面，是内容错了，不是字号错了。

## 状态语义

| status | 何时 |
|---|---|
| `success` | deck 由引擎生成、重开校验通过、error 级全过（20/27 项）、每页有主张与定位 |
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
  `preview.notes` 与 `LIMITS.md` 都会明说；此时"导出字体是否被替换"不下结论（记 hint）。
- 有渲染器时会核对 PDF 页数与 `/BaseFont` 名，字体替换会被记录而不是被假设。
- 中文换行按字切分，英文按词；混排时以"不溢出"优先，可能比人工排版保守。
- 只认 `Figure N` / `Table N` 形式的图注；无编号的图注不进图注表。
- 表格只搬标签列 + 一个数值列（超过 8 行截断），完整表在源文件里。
- 不生成新结论、不做统计检验、不改写数值。

## 维护

- 换模板：把 `.pptx`/`.potx` 放进输入目录；只有完全没有模板时才改 `pptlib/tmpl.py`。
- 换线索词：`resources/claims.py`（中英线索词、`SPLIT`、`CASCADE`）。
- 回归：`python resources/selftest.py`（25 项，含 9 项模板适配）；端到端数字见 `TEST_RESULTS.md`。
- frontmatter：`python resources/frontmatter_check.py SKILL.md`。

版本 2.0.0 · Python 3.8+ · 零第三方依赖（PDF 抽取优先用 `pypdf`，缺失时降级；
渲染优先用 LibreOffice/soffice，缺失时降级为几何证明）
