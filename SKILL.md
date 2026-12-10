---
name: paper-to-academic-deck
description: >-
  把一篇论文或一份研究材料编译成一套可编辑的学术汇报幻灯片：页级主张、图表引用、
  讲解备注、页级证据映射，并在给定模板里排得下。输出 PPTX + 预览 PDF/PNG + 逐页溯源表。
  用于论文转 PPT、学术汇报、组会/答辩/journal club 的 slides、把 PDF 论文做成能讲的
  演示、按模板重排一份已有讲稿。触发词：论文转PPT、论文转幻灯片、做学术PPT、学术汇报、
  组会 slides、答辩 PPT、journal club、paper to slides、make slides from a paper、
  论文汇报、把论文做成PPT。
---

# 论文转学术 PPT

一篇论文是连续的叙述，一份学术 PPT 是页级的离散表达：**一页一个主张，主张背后挂着
论文里的某张图、某张表或某段结论**，还要在模板里排得下、讲得通、打开就能放映。

这个 skill 只做这一件事：把材料重写成页序可讲、每页可核验的 deck。它不做论文精读结论、
不做科研绘图美化、不做写作润色——那些是相邻课题的事，这里只负责"内容如何变成可讲、
可核验、可编辑的幻灯片"。

## 第一条命令（照这个跑，不要先读完全文）

```bash
python3 /skills/weekly-skill/main.py /input /app/output /app/work
```

这是最稳的入口：只要求有 Python，不要求有 bash（执行镜像是 slim 版，
通常只有 `sh`）。等价的两条路：

```bash
sh /skills/weekly-skill/run.sh /input /app/output /app/work   # 只要 sh
bash /skills/weekly-skill/run.sh                              # 有 bash 也行
```

三个位置参数都可省略，缺省就是 `/input`、`/app/output`、`/app/work`。
退出码 0 表示 `/app/output/result.json` 已写出；只要它写出，本次就有交付物，
即使引擎中途失败（那时是基线版本，限制写在 `LIMITS.md` 里，`status` 是 `partial`）。

## 输入

执行契约给的输入是 `/input/case.json` 与 `/input/task.md`，其余材料按题目提供：

| 输入 | 期望内容 | 缺了会怎样 |
|---|---|---|
| `case.json` | `case_id`、`output_contract`（字段名→类型），可选 `audience`/`minutes`/`max_slides`/`language` | 契约回落到内置字段，`case_id` 取输入目录名 |
| `task.md` | 任务书；正文也会被当作材料读（材料常常就在任务书里） | 只用其它材料 |
| PDF 论文 | 有文字层；`pypdf` → `PyPDF2` → `pdftotext` → 内置流解析，逐个降级 | 读不出就记 `unreadable`，不猜内容 |
| Markdown / 文本 | 摘要、方法、结果、图注（`Figure 1.` / `Table 1.`） | 无材料时只出骨架页，`status=partial` |
| CSV / TSV | 一行表头 + 数据行，含标签列与数值列 | 不生成数据页，`LIMITS.md` 写明 |
| PNG / JPG / GIF | 位图，按文件名/邻近图注与 `Figure N` 关联 | 只保留图号与图注徽标，不假装有图 |

**先读文件，不要靠标签猜内容。** 领域词（"小鼠""电极""样本"）不是事实来源，
一句结论必须能在材料里找到原句。

## 输出（`/app/output`）

| 文件 | 内容 | 能否编辑 |
|---|---|---|
| `deck.pptx` | 主交付：模板占位符里的真文字、真表格、真位图，逐页可改 | 是 |
| `preview.pdf` / `preview_slideNN.png` | 渲染件，用于核对版面（有 LibreOffice 时走真渲染，否则是几何证明） | 否（预览用） |
| `result.json` | 契约字段 + `status` + 不确定性 + 改动记录 | 是 |
| `SLIDE_PLAN.json` | 页级计划：角色、主张、要点、字号、图号、备注 | 是 |
| `EVIDENCE_MAP.json` / `.md` | 每页主张/要点/图注的**原句 + 定位**（`L12-14`、`p.3`、`¶7`、`table1.csv`） | 是 |
| `SPEAKER_NOTES.md` | 讲稿：过渡、强调点、被问到时的补充；**不重复页面文字** | 是 |
| `CHECKS.json` | 17 项自检，分 `error` / `warn` | 是 |
| `LIMITS.md` | 本轮限制、图表状态、退回基线的部分 | 是 |
| `CHANGE_LOG.md` | 版面放不下时的每次取舍（删掉的内容仍在证据映射里） | 是 |
| `SOURCE_MAP.json` | 读了哪些文件、用什么读的、多少字符 | 是 |

`result.json` 的 `status` 只有三种：`success`（核心件齐备、error 级自检全过）、
`partial`（有缺口或退回基线，原因写在 `status_reason`）、`failed`（核心件缺失）。

## 方法：五步，每步都留痕

1. **读材料**（`scan.py`）——按 PDF / Markdown / CSV 分别取文字，保留块级结构与定位
   （行号、页码、段落号）。标题、图注、章节名单独成块，正文按章节聚合。
2. **建图注表**（`figs.py`）——`Figure 1.` / `Table 1.` 与位图、与正文里的 `(Fig. 1)` 引用
   对齐，得到 `{id, kind, caption, locator, images}`。对不上的图片进 `orphan_images`，
   **不会被硬塞给某一页**。
3. **抽页级主张**（`claims.py` + `plan.py`）——把句子分成问题 / 方法 / 证据 / 限制 / 结论五类
   （级联判据而非 argmax："我们没检验 X 是否…"同时含问题与限制，它是限制），
   再按固定页序组装：标题 → 问题 → 方法 → 结果 → 数据 → 限制 → 结论。
   标题由句子的断言部分生成（删掉"We found that"这类引导语，**数字不删**）。
4. **排版与出图**（`pptlib/` + `build.py`）——模板即数据：画布、字号阶、四个 layout 的
   占位符几何都写在 `tmpl.py` 里，`textfit.py` 用 em 近似量文字、宁可缩到 `body_min`
   也不缩到看不清，`ooxml.py` 纯标准库写出幻灯片包（标题进 title 占位符、图进 picture
   占位符、页脚页码各就各位），`raster.py` 负责 PNG 解码与预览。
5. **校验与留痕**（`validate.py` + `docs.py`）——**重开写好的 pptx** 逐项检查，不信任写入方
   的意图；然后把页级证据、讲稿、改动记录、限制写成独立文件。

## 页序规则（不是把段落按顺序切开）

| 页 | 角色 | 内容来自 | 常见错误（本 skill 挡掉） |
|---|---|---|---|
| 1 | 标题 | 论文标题 / 首块标题 + 库信息 | 把摘要第一句当标题 |
| 2 | 问题 | 缺口句（open question / 尚未…） | 没有问题句就跳过这页，不编 |
| 3 | 方法 | 方法节里的准备/测量句 | 把方法句放到"结果"页 |
| 4–5 | 证据 | 带比较或数值的结果句 | 把带数字的限制句当结果 |
| 6 | 数据 | 数值表 + 表图注作标题 | 用 `cumulative_release_percent` 当标题 |
| 7 | 限制 | 作者自己写的 caveat | 只有"本研究存在局限"这类路标句时直接丢弃 |
| 8 | 结论 | 结论/总结句 | 结论页重复结果页的同一句 |

一页放不下的要点会**移出页面**并记进 `CHANGE_LOG.md`，同时在 `EVIDENCE_MAP` 里保留原句，
不是删掉就没了。

## 数值、单位与图注

- 页面上的每个数字都必须是材料里**逐字出现**的（`numbers_traceable` 会重算一遍）。
  搬表格时不经过浮点，"62.0" 不会变成 "62"。
- 单位跟着数值走：`2.4 fold`、`18.6%`、`1.35 V versus RHE` 原样保留。
- 图号只在有对应图注时出现；图注里的编号、条件（浓度、温度、n 数）跟着图走。
- 示意图不会被当成实验数据：有位图就嵌位图，没有就只放图号 + 图注徽标，并在
  `LIMITS.md` 里写明"材料未提供位图"。

## 状态与自检

```bash
python resources/selftest.py                 # 合成案例，16 项断言，不需要任何数据
python resources/selftest.py --input ./case   # 对着一份真实材料自查
```

`CHECKS.json` 的 17 项（前 8 项决定能不能交付，后 9 项防止"看起来像 PPT"）：

```
deck_written  zip_readable  xml_well_formed  content_type_presentation
relationships_resolve  slide_count  every_slide_has_claim_title  no_text_overflow
speaker_notes_present  notes_not_repeating_slide  numbers_traceable
figure_citations_exist  evidence_map_covers_each_slide  fonts_declared
preview_available  preview_pdf_valid  text_is_editable
```

`no_text_overflow` 用**和渲染同一把尺**重算每个文本框的高度；`notes_not_repeating_slide`
比较备注与页面文字的相似度（阈值 0.62）；`numbers_traceable` 把页面数字逐个回材料里找。

## 失败与异常处置

| 情况 | 处置 | 写在哪 |
|---|---|---|
| PDF 加密 / 无文字层 | 换下一个抽取器；全失败则记 `unreadable`，不猜内容 | `LIMITS.md`、`uncertainty` |
| 图注缺失 | 页面不带图号徽标，只讲文字 | `LIMITS.md` 的"图表"节 |
| 图片无法解码 | 保留占位与图注，不嵌坏图 | `LIMITS.md` |
| 模板占位符不够 / 文字放不下 | 先降字号到 `body_min`，再移出要点，记进 `CHANGE_LOG.md` | `CHANGE_LOG.md` |
| 页数超上限 | 按页序优先级砍（限制页先合入结论页），记录取舍 | `CHANGE_LOG.md` |
| 容器没有渲染器 | 用同一套度量画几何证明预览，并**明说**这不是字体渲染 | `preview.notes`、`LIMITS.md` |
| 引擎整体失败 | 基线层已写出可打开的 deck，`status=partial` | `LIMITS.md`、`status_reason` |

## 什么时候不要用它

- 材料不是论文/研究报告（营销稿、纯数据表、代码仓库）——它需要的是别的工具。
- 需要"帮我读这篇论文并给结论"——这里只搬运材料里的结论，不生成新结论。
- 需要投稿级图表美化——图从材料来，这里只负责摆放与引用。

## 文件地图

```
main.py                   入口（无 shell 依赖）：基线 → 引擎 → 合并（三道）
run.sh                    同一件事的 POSIX sh 版：基线 → 引擎 → 合并（三道）
resources/floor.py        基线层：契约完整的可打开 deck（引擎崩了也有交付）
resources/compile.py      引擎：scan → figs → plan → build → validate → docs
resources/merge.py        合并层：逐件过机械门槛，过不了退回基线并降级 status
resources/scan.py         材料读取与分块（PDF/MD/CSV/图片）
resources/figs.py         图注-位图-正文引用三方对齐
resources/claims.py       句级角色判定、标题生成、数值抽取
resources/plan.py         页序、分栏、装不下的取舍、备注生成
resources/validate.py     重开 pptx 的 17 项自检
resources/build.py        出 deck、找渲染器、画预览、写 result.json
resources/docs.py         页级证据映射、讲稿、改动记录、限制
resources/selftest.py     合成案例 + 16 项断言
resources/pptlib/tmpl.py  模板即数据：画布/字号阶/四个 layout
resources/pptlib/textfit.py  em 宽度的文字度量与换行
resources/pptlib/ooxml.py 纯标准库写 PPTX（master/layout/slide/notes）
resources/pptlib/raster.py PNG 解码、几何预览、PDF 写出
```

## 维护

- 换模板：改 `pptlib/tmpl.py` 的 `CANVAS_IN`、`TYPE`、`GEOMETRY`、`LAYOUTS` 四个表即可，
  校验器与预览会跟着用新数字（它们读的是同一份）。
- 换语言：`claims.py` 的线索词表与 `SPLIT` 已含中英，标题规则对 CJK 不分词。
- 回归：`python resources/selftest.py`；改动前后各跑一次五例回归，数字见 `TEST_RESULTS.md`。
- frontmatter 合法性：`python resources/frontmatter_check.py SKILL.md`
  （`description` 必须写成折叠标量 `>-`；plain scalar 里出现"冒号+空格"会让 PyYAML 直接报错，
  skill 就装不上）。
