---
name: paper-to-academic-deck
description: >-
  把论文或既有演示稿编译成一套可编辑的学术汇报幻灯片，并**真正套进指定模板**：
  读取模板的母版、版式与占位符几何，把页级主张写进对应占位符，字体与主题色随主题继承，
  图表按容器等比缩放，输出 PPTX + 预览 PDF/PNG + 逐页证据与版式审计。
  用于论文转 PPT、按单位/会议模板套版、把旧 deck 迁到新版式、组会/答辩汇报。
  触发词：论文转PPT、论文转幻灯片、做学术PPT、学术汇报、模板适配、套模板、套版、
  母版模板、版式迁移、按模板重排、PPT 模板、组会 slides、答辩 PPT、journal club、
  paper to slides、make slides from a paper、reformat slides to template。
---

# 论文转学术 PPT

一篇论文是连续的叙述，一份学术 PPT 是页级的离散表达：**一页一个主张，主张背后挂着
论文里的某张图、某张表或某段结论**，还要在模板里排得下、讲得通、打开就能放映。

这个 skill 只做这一件事：把材料重写成页序可讲、每页可核验的 deck；如果输入给了
`.pptx` / `.potx` 模板，就把每一页**填进那个模板自己的版式**，而不是另画一个像它的版。

它不做论文精读结论、不做科研绘图美化、不做写作润色——那些是相邻课题的事，
这里只负责"内容如何变成可讲、可核验、可编辑、且确实套在指定模板里的幻灯片"。

## 第一条命令（照这个跑，不要先读完全文）

```bash
python3 /skills/weekly-skill/main.py /input /app/output /app/work
```

输入目录里若有 `.pptx` / `.potx`，会被当成模板（文件名含 template/模板/master/theme/layout，
或本身没有内容页）；若还有一份有内容页的 deck，它会被当成起始材料——内容包括它的图。
两者都没有时，用内置母版（同样是真母版 + 四个版式，不是截图）。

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
| `.pptx` / `.potx` 模板 | 母版、版式、占位符（type+idx）、从母版继承的几何、主题字体与配色 | 无模板则用内置母版，`TEMPLATE_MAP.json` 记 `mode=builtin` |
| 起始 deck `.pptx` | 页标题、要点、备注、内嵌图片（按页抽出并随页迁移） | 只当材料用；读不出记 `unreadable` |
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
| `preview.pdf` / `preview_slideNN.png` / `contact_sheet.png` | 渲染件：**每一页**一张 PNG（`preview_slideNN.png`），外加全册拼图（`contact_sheet.png`，需 Pillow，缺了会写进 notes）。有 LibreOffice 时走真渲染（导出字体、页数、图像对象都从 PDF 里数出来），否则是几何证明 | 否（预览用） |
| `result.json` | 契约字段 + `status` + 不确定性 + 改动记录 | 是 |
| `SLIDE_PLAN.json` | 页级计划：角色、主张、要点、字号、图号、备注 | 是 |
| `EVIDENCE_MAP.json` / `.md` | 每页主张/要点/图注的**原句 + 定位**（`L12-14`、`p.3`、`¶7`、`table1.csv`） | 是 |
| `SPEAKER_NOTES.md` | 讲稿：过渡、强调点、被问到时的补充；**不重复页面文字** | 是 |
| `TEMPLATE_MAP.json` | 模板 sha256、母版/版式清单、**每页用了哪个版式、哪些占位符、几何与字号** | 是 |
| `PAGE_AUDIT.json` | 逐页审计：版式、占位符、字号、图框、偏差、备注字数 | 是 |
| `FIT_LOG.md` | 字号阶梯与每页取舍（放入/原文要点数、图片适配） | 是 |
| `CHECKS.json` | 20 项自检（有模板时 27 项），分 `error` / `warn` / `hint` | 是 |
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
4. **排版与出图**（`pptlib/` + `build.py`）——有模板时走 `tplread.py` + `adapt.py`：
   读模板的母版/版式/占位符几何与主题，**逐页选版式**（封面→title、内容→obj/twoObj、
   结论→statement），把文字写进同 `type`+`idx` 的占位符且**不写字体名与色值**（随主题继承），
   图片按占位符容器等比 contain 并居中；无模板时才用 `ooxml.py` 的内置母版。
   `textfit.py` 用 em 近似量文字，字号只在 `[16pt, 计划字号]` 内下调，放不下就移出要点，
   不把字压到看不清。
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

## 模板适配：套版不是换配色

给了模板却只改字号和配色，是这道题最典型的失败：deck 看着像，但母版不是模板的母版，
版式不是模板的版式，导出后字体也不一样。这里的做法是让"套用了"变成可以被复核的事实：

1. **读模板**（`pptlib/tplread.py`）——解包读 `presentation.xml`、`slideMasters/*`、
   `slideLayouts/*`、`theme1.xml`：画布尺寸、每个版式的 `type` 与 `name`、每个占位符的
   `(type, idx)`、以及 layout 省略 `<a:xfrm>` 时从母版继承来的几何、主题的 major/minor
   字体与 scheme 配色。
2. **按需选版式**（`adapt.choose_layout`）——按"这一页需要什么"打分：封面要 `ctrTitle`，
   内容页要标题+正文，带图页优先带 `pic` 占位符或双内容框，结论页用 `statement/tx`。
   选择依据是占位符结构，不是版式文件名（真实模板的中文名/英文名/无名混着来）。
3. **写进占位符**——每页写 `<p:sldLayout r:id>` 指向**模板自己的版式 part**，文字放在
   同 `(type, idx)` 的占位符里；正文占位符取**面积最大**的那个（内容版式常带一个 0.86 in
   的图注框，取错就会报"一条要点都放不下"）。多出来的正文框用来放图注。
4. **主题继承**——文字 run 只写 `lang` 与 `sz`，**不写 `<a:latin>`/`<a:ea>`、不写 hex 色值**；
   字体来自主题 major/minor，颜色来自 `schemeClr`。这样校验器能统计"多少 run 没有写死字体"
   （要求 ≥90%），换机/换字体时版面不会因为硬编码字体而错乱。
5. **图与表**——图片按占位符容器做 contain（等比缩放并居中），宽高比与源图的偏差 >1% 就记
   一条 deviation；版式没有图片框时把正文框按 55/45 分栏并写进 `PAGE_AUDIT` 的偏差里，
   而不是把图片拉变形塞进正文框。表格用真表格（`a:tbl`），不是表格的截图。
6. **可复核的产物**——`TEMPLATE_MAP.json` 记模板 sha256、版式清单、每页版式绑定；
   `PAGE_AUDIT.json` 记每页占位符、字号、图框、偏差；`FIT_LOG.md` 记字号阶梯与移出的要点。
   校验器另外做四件独立的事：母版/版式/主题 part 与模板**逐字节比对**、每页 layout 关系
   都能解析到模板版式、每个占位符 `(type, idx)` 在所用版式里存在、图片宽高比保持。

模板缺某个版式、缺占位符、或一个正文框都没有时：先按结构降级（`titleOnly`→`obj`→
`statement`），再把标题并入正文首行、图片改分栏，并把这次降级写进
`result.json.template_application.deviations` —— **降级要留痕，不能悄悄换一张牌**。

## 数值、单位与图注

- 页面上的每个数字都必须是材料里**逐字出现**的（`numbers_traceable` 会重算一遍）。
  搬表格时不经过浮点，"62.0" 不会变成 "62"。
- 单位跟着数值走：`2.4 fold`、`18.6%`、`1.35 V versus RHE` 原样保留。
- 图号只在有对应图注时出现；图注里的编号、条件（浓度、温度、n 数）跟着图走。
- 示意图不会被当成实验数据：有位图就嵌位图，没有就只放图号 + 图注徽标，并在
  `LIMITS.md` 里写明"材料未提供位图"。

## 状态与自检

```bash
python resources/selftest.py                 # 合成案例，25 项断言，不需要任何数据
python resources/selftest.py --input ./case   # 对着一份真实材料自查
```

自检会跑两遍：一遍是"论文 → deck"，另一遍是**同一份材料填进一个刻意换了主题字体的
模板**（Georgia / Source Han Serif），断言模板部件逐字节未变、每页版式属于该模板、
run 里没有写死字体、主题字体出现在交付包里、逐页审计覆盖全部页面。

`CHECKS.json` 的 20 项（前 8 项决定能不能交付，后 12 项防止"看起来像 PPT"）：

```
deck_written  zip_readable  xml_well_formed  content_type_presentation
relationships_resolve  slide_count  every_slide_has_claim_title  no_text_overflow
speaker_notes_present  notes_not_repeating_slide  numbers_traceable
figure_citations_exist  evidence_map_covers_each_slide  fonts_declared
preview_available  preview_pdf_valid  preview_matches_deck  export_fonts_recorded
template_applied  text_is_editable
```

有模板时再加 8 项（共 27 项），全部针对"模板是否被真实套用"：

```
template_parts_intact      母版/版式/主题 part 与模板逐字节相同
layouts_inherited          每页 layout 关系解析到模板自己的版式
placeholders_bound         每页占位符 (type, idx) 在所用版式里存在
theme_fonts_inherited      ≥90% 的文字 run 不写字体名（随主题继承）
picture_aspect_preserved   图片宽高比与源图一致（±2%）
page_numbers_present       封面之后每页都有页码域
page_audit_complete        PAGE_AUDIT.json 覆盖全部页面
batch_consistency          标题框全部继承版式；全册最小字号 ≥12pt
```

`no_text_overflow` 用**和渲染同一把尺**重算每个文本框的高度；`notes_not_repeating_slide`
比较备注与页面文字的相似度（阈值 0.62）；`numbers_traceable` 把页面数字逐个回材料里找。

## 失败与异常处置

| 情况 | 处置 | 写在哪 |
|---|---|---|
| PDF 加密 / 无文字层 | 换下一个抽取器；全失败则记 `unreadable`，不猜内容 | `LIMITS.md`、`uncertainty` |
| 图注缺失 | 页面不带图号徽标，只讲文字 | `LIMITS.md` 的"图表"节 |
| 图片无法解码 | 保留占位与图注，不嵌坏图 | `LIMITS.md` |
| 模板占位符不够 / 文字放不下 | 字号只在 `[16pt, 计划字号]` 内下调；仍放不下就移出要点（不压到 8pt），记进 `CHANGE_LOG.md` 与 `PAGE_AUDIT.json` | `CHANGE_LOG.md`、`PAGE_AUDIT.json` |
| 模板缺某个版式类型 | 按占位符结构降级（ctrTitle→title、obj→tx→titleOnly），选择过程写进 `TEMPLATE_MAP.json` | `TEMPLATE_MAP.json` |
| 版式无图片占位符 | 正文框按 55/45 分栏，图片等比 contain；记录 deviation，不拉伸 | `PAGE_AUDIT.json` |
| 模板主题字体在本机缺失 | 保留主题声明（不改为 Arial），在 `result.json.font_plan` 与 `LIMITS.md` 写明期望字体；有渲染器时用 PDF 里的 `/BaseFont` 名核对替换情况 | `LIMITS.md`、`CHECKS.json` |
| 图片是 SVG | 不嵌坏图；保留图号与图注，`media` 里记 `not_embedded` | `LIMITS.md` |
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
resources/validate.py     重开 pptx 的自检（20 项；有模板 27 项）
resources/build.py        出 deck、找渲染器、画预览、写 result.json
resources/docs.py         页级证据映射、讲稿、改动记录、限制
resources/selftest.py     合成案例 + 25 项断言（含模板适配 9 项）
resources/pptlib/tplread.py 读真实模板：母版/版式/占位符几何/主题/起始 deck 大纲
resources/pptlib/adapt.py   把页面填进模板版式：选版式、继承主题、等比放图、逐页审计
resources/pptlib/tmpl.py  无模板时的内置模板：画布/字号阶/四个 layout
resources/pptlib/textfit.py  em 宽度的文字度量与换行
resources/pptlib/ooxml.py 纯标准库写 PPTX（master/layout/slide/notes）
resources/pptlib/raster.py PNG 解码、几何预览、PDF 写出
```

## 维护

- 换模板：把 `.pptx` / `.potx` 放进输入目录即可，`tplread.py` 会读它的母版/版式/主题，
  代码里不需要写任何数字。只有完全没有模板时，才回落到 `pptlib/tmpl.py` 的内置母版。
- 换语言：`claims.py` 的线索词表与 `SPLIT` 已含中英，标题规则对 CJK 不分词。
- 回归：`python resources/selftest.py`；改动前后各跑一次五例回归，数字见 `TEST_RESULTS.md`。
- frontmatter 合法性：`python resources/frontmatter_check.py SKILL.md`
  （`description` 必须写成折叠标量 `>-`；plain scalar 里出现"冒号+空格"会让 PyYAML 直接报错，
  skill 就装不上）。
