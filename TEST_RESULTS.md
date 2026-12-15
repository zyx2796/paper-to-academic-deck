# 回归结果（本机实测，2026-12-14；v2.1 增补见下）

## 〇、v2.1（2026-12-15）针对评分合同的三处改良

1. **逐页 PNG + 全册拼图**：真渲染路径从"只出第 1 页"改为**每一页**一张
   `preview_slideNN.png`（pdftoppm → pdftocairo → mutool → PyMuPDF 依次降级），
   外加 `contact_sheet.png` 全册拼图（Pillow 可用时；缺了写 notes，不算失败）。
   几何证明路径本来就逐页，现也补拼图。
2. **导出一致性检查升为硬项**（渲染器存在时）：`preview_png_pages`
   （逐页 PNG 数 = PDF 页数 = deck 页数）、`export_images_present`
   （PDF 里的图像对象 ≥ deck 预期位图数——"导出时图片悄悄丢了"从此有断言）。
   渲染器缺失时维持 hint，不下结论。
3. **预算与产物**：`main.py` 三阶段超时收紧为 150/600/150 秒（评测预算 900 秒）；
   `result.json` 的 `artifacts` 收录全部逐页 PNG 与 6 份审计 JSON；
   `preview` 字段新增 `pngs` / `pdf_pages` / `pdf_fonts` / `pdf_images`。

回归（同机，无渲染器 → 仍走几何证明路径）：`exm`（论文+模板）6 页、
`tpaper`（论文+PNG+模板）7 页、`tcase`（起始 deck+模板）7 页，
全部 `success`、**27/27 error 0**；逐页 PNG 6/7/7 张、`pdf_images` 0/1/0 与预期一致。
自检 25/25 不变。

---



> **先说清楚这些案例是什么**：本题的 `challenge.json` 中 `datasets` 为空，题目页没有提供
> 可下载的论文材料，所以下面的案例是**我自建的等价案例**（覆盖 Markdown / PDF / 位图 /
> 数值表 / 中文 / 模板+起始 deck 六种输入形态），不是平台固定案例。平台固定案例由组织方
> 在评测时运行，这里不做任何"预测分数"的说法。
>
> 环境：Windows 11 (win32)、Python 3.13.12、**无 LibreOffice / pdftoppm / pypdf /
> python-pptx**。因此预览一律是 `mode=geometry_proof`（同一套版面度量绘制的几何证明），
> 不是字体渲染。在有 LibreOffice 的容器里会自动走 `soffice → pdf → pdftoppm` 真渲染路径。

## 一、五例端到端（`python ppt-skill/main.py <case> <out> <work>`）

| 案例 | 材料形态 | 页数 | 自检 | 状态 | 嵌入位图 |
|---|---|---|---|---|---|
| `ppt_t1` | Markdown + `Figure/Table` 图注 | 7 | 20/20，error 0 | `success` | 0（仅图号+图注） |
| `ppt_t2` | 同上 + 3 张 PNG | 7 | 20/20，error 0 | `success` | 3 |
| `ppt_t3` | PDF（未压缩内容流，base-14） | 7 | 20/20，error 0 | `success` | 0 |
| `ppt_t4` | Markdown + 图注 + `release.csv` | 8 | 20/20，error 0 | `success` | 0（1 处图表引用） |
| `ppt_t5` | 中文 Markdown | 7 | 20/20，error 0 | `success` | 0（2 处图注引用） |

五例共同满足（逐例核对，不是抽样）：

- `presentation.xml` 声明页数 = 包内 `slides/slideN.xml` 数量（7/7/7/8/7）；
- 每个 `*.xml` / `*.rels` 可被 XML 解析器读回，关系目标全部存在；
- `[Content_Types].xml` 里 presentation 部件是
  `application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml`；
- 页面数字逐个回材料里找到原句（`numbers_traceable`），例如 `2.4 倍`、`18.6%`、
  `3.1 fold`、`28%`、`78.5%`、`41%`；
- 备注与页面文字相似度 ≤ 0.62（`notes_not_repeating_slide`）；
- 文本框按与渲染相同的度量重算，均未溢出（`no_text_overflow`）；
- 预览 PDF 页数 = deck 页数（`preview_matches_deck`）。

## 二、模板适配两例（本次新增的主路径）

### 例 A：起始 deck → 指定模板（无论文正文）

输入：`venue-template.pptx`（4 个版式，主题字体 Georgia / Source Han Serif SC，
由 `ooxml` 生成后改写主题，作为"别人的模板"）+ `starting-deck.pptx`（7 页）。

```
{"status": "success", "slides": 7, "case_id": "tpl-01"}
[3/3] merge → adopted: deck, plan, evidence, notes, template, audit, fit, checks, preview…
```

| 断言 | 实测 |
|---|---|
| `template_parts_intact` | 22 个母版/版式/主题部件中 **0 个被改写**（逐字节比对模板原件） |
| `layouts_inherited` | 7/7 页指向模板自己的版式 part；用到 3/4 个版式（title / content / statement） |
| `placeholders_bound` | 每页 `(type, idx)` 都能在所用版式里找到（标题 `ctrTitle`、正文 `body idx=3`） |
| `theme_fonts_inherited` | 交付包 `theme1.xml` 与模板一致；45 个文字 run 中 **0 个写死字体** |
| `page_numbers_present` | 封面之后 6/6 页带 `slidenum` 域 |
| `page_audit_complete` | `PAGE_AUDIT.json` 覆盖 7/7 页 |
| 检查计数 | **27/27**（20 基础 + 8 模板专项，另 1 条字体 hint 在无渲染器时不下结论） |
| 产物 | `deck.pptx` 26,935 B；`preview.pdf` 7 页；`TEMPLATE_MAP.json` 记录 11 个复制部件与 sha256 |

### 例 B：论文 + PNG + 指定模板

输入：`paper.md`（TNF 无关的固定床材料）+ `figure1.png`（1200×760）+ 同一模板。

| 断言 | 实测 |
|---|---|
| 图表页落位 | 第 3 页用 `content` 版式的 `pic` 占位符（6.847, 1.904, 5.767, 3.652 in） |
| 图片等比 | 源图宽高比 1.579；实际框 5.767/3.652 = **1.579**（`aspect_ratio=1.0`，偏差 0） |
| 图注 | 进副正文框（`body idx=3`），正文留在主正文框（18pt、4 条要点） |
| 字号 | 标题 30/29/30/25/26/25/25pt；正文 18pt；全册最小 16pt（不压字号） |
| 页脚页码 | `ftr idx=4`、`sldNum idx=5`，位置来自版式而非页面 |
| 检查计数 | 27/27，error 0 |
| 导出 | `preview.pdf` 7 页 = deck 7 页 |

### 模板相关缺陷（这两例跑出来的）

| 现象 | 原因 | 修法 |
|---|---|---|
| 内容页报"一条要点都放不下" | 取占位符时 `{type: ph}` 覆盖，拿到了 0.86 in 的图注框（`body idx=3`） | 按**面积最大**取正文框；多出来的正文框用来放图注 |
| 打开时 PowerPoint 可能拒绝 | 用 ElementTree 重写 `presentation.xml`，丢掉 `mc:Ignorable="p14"` 等命名空间声明 | 改为**字符串手术**，只替换 `<p:sldIdLst>`，其余字节原样 |
| 模板里没有 notesMaster 时备注丢失 | 只复用已有 notesMaster | 缺了就补一个 + 关系 + content-type 覆盖项 |
| 页码/页脚文字被当成"无法溯源的数值" | 校验按形状名排除，而新写的名字是 `Slide Number Placeholder` | 名字固定为 `Slide Number` / `Footer`，并按前缀排除 |
| 标题页被判"缺标题" | 校验找 `Title` 这个名字，新写的是 `Title 1` | 名字固定为 `Title`，校验同时接受前缀匹配 |
| 图片在图里不出现（几何证明） | `_paint` 读 `geo["pic"]`，而审计给的键是 `figure` | 画图前把 `figure → pic`、`table → body` 映射一次 |
| `PAGE_AUDIT` 被检查时还不存在 | 校验在文档之前跑 | 文档先写一遍（供检查），最终校验后再写一遍（带最终结论） |

## 三、自检（`python resources/selftest.py`）

合成案例：一段短论文（问题/方法/结果/表/限制齐全）+ 一张真实 PNG + 一张 CSV，
临时目录现生成，**不依赖任何外部数据**；随后把同一份产物当起始 deck，填进一个
刻意换了主题字体的模板，再断言一遍。

```
16 项内容自检：result_written / status_success / deck_is_zip(55 部件) /
  slide_count_matches(8/8) / no_softlink_parts / figure_embedded /
  every_slide_has_claim(8/8) / claims_are_distinct / every_slide_has_locator /
  quotes_are_verbatim(8/8) / validator_errors_zero(18/18) / no_text_overflow /
  numbers_traceable / notes_differ_from_slide / notes_cover_pages(8) / preview_rendered

9 项模板自检：tpl_result_written / tpl_status_success / tpl_parts_byte_identical(0 改写) /
  tpl_layouts_resolve(3 个版式全属模板) / tpl_theme_inherited(Georgia) /
  tpl_runs_do_not_pin_fonts(45 run / 0 写死) / tpl_no_blocking_checks(27/27) /
  tpl_page_audit_covers_all(8 页) / tpl_result_names_template(mode=supplied)

25/25 PASS
```

## 四、坏输入（一条真实失败路径）

输入只有一个 8 字节的假 PDF 头 + 一个 `case.json`：

```
[1/3] baseline → 1 页可打开 deck
[2/3] engine   → 1 页（无材料只能出骨架），自检 1 个 error
[3/3] merge    → deck 未过 ≥3 页门槛 → 整套退回基线，status=partial
                reason: 引擎 deck 未过硬门槛（只有 1 页），保留基线版本
                uncertainty: [{kind: no_material, ...}, {kind: baseline_deck, ...}]
```

关键点：**最终产物是"关于同一次交付"的一致文件集**——deck、计划、证据、讲稿、审计
全部来自同一层，不会出现"计划说 7 页、deck 只有 1 页"的自相矛盾。

## 五、本轮修掉的具体缺陷（都来自上面这些跑）

| 现象 | 原因 | 修法 |
|---|---|---|
| 小型未压缩 PDF 读成"材料为空" | 只对 Flate 流解压，解压失败就跳过整个流 | 解压失败时按原样读取（未压缩内容流是合法的） |
| Type0/CJK 字体的 PDF 读不出字 | 只匹配 `(...)` 字面串，不认 `<hex>` 串 | 增加 UTF-16BE 十六进制串解析，并按位置合并 |
| 模板套用后"看着像、其实没继承" | 之前模板是 `tmpl.py` 里的四张表，输入模板被忽略 | 新增 `tplread.py` + `adapt.py`：读真模板、写进它的版式、主题继承 |
| 见上节模板 7 条 | — | — |
| 交付的 `result.json` 里 `preview` 指向 `work/stage` | 引擎按 stage 路径写，合并后没有重定位 | `merge.py` 重定位到输出目录，文件不在则置空 |
| 基线 1 页时 `slide_count` 报 0 | 计数函数与"合格门槛"共用了同一个 ≥3 页判断 | 计数与门槛分开：输出侧 `minimum=1` |
| `preview_slide01.png` 判为"13 px 宽" | 读的是 PNG chunk 长度而不是 IHDR 宽高 | 改读 offset 16 起的两个 `>I` |
| 中文案例的改动记录被退回基线 | 门槛用字节数（208 B < 300 B），而"本轮无取舍"本就该短 | 改为看形状（以 `#` 开头且 >120 B） |
| 数据页表头引用写成 `a | b | c` | 与 CSV 原文不同，逐字回溯会失败 | 保留首行原文 `electrode,onset_potential_V,...` |
| 自检把上一轮的 `EVIDENCE_MAP.md` 当材料读 | 输出目录放在了输入目录里 | 自检输出改到输入目录外；`scan.py` 跳过输出目录与生成物 |
| `The open question is...` 判不出问题句 | 级联表缺 `open question` | 补 `open question` / `unanswered` |
| `We prepared... by electrodeposition` 不成方法页 | 级联表缺 `we prepared`，且方法节先验只降级不升级 | 补 `we prepared/synthesized/...`；方法节里带量或带动作的句子升级 |
| `remains untested` 不算限制 | 限制线索词缺 `untested` / `remains to be` / `limited to` | 补进级联表首条（限制优先级最高） |
| 标题截在动词上（"…and cured"） | 按字数截断后没有标注 | 截断即加 `…`，并去掉截断处的悬空动词 |
| 问题页标题与要点是同一句 | 标题即问题，要点又复述一遍 | 问题页丢弃与标题同句的要点 |
| 结论页与结果页同句 | 没有独立结论句时回落到"最佳结果句" | 先找未用过的结论句 → 贡献句 → 未用过的结果句 → 都没有就不立页并记 `no_distinct_conclusion` |
| 备注"依据"指向最后一条要点 | `_note_locator` 取的是幸存下来的第一条 bullet | 改用页面的 `claim_locator` |
| 提交被预检打回（首次提交 154155） | 包里带了 `.gitignore`，平台资源白名单不接受该类型 | 删掉 `.gitignore`，忽略规则改放 `.git/info/exclude` |
| 执行镜像没有 bash | `run.sh` 用 `BASH_SOURCE` + `set -u`，`sh` 下直接退出 | 改 POSIX sh；新增 `main.py` 纯 Python 入口 |
| 容器里 soffice 可能起不来 | `HOME` 不可写时 LibreOffice 在 User installation 处失败 | `-env:UserInstallation=` + 自建 `HOME/TMPDIR`，路径 URL 转义 |

## 六、这些结果**不能**说明什么

- 不能说明在组织方的 3 个固定案例上也会 `success`：材料的写法、图表形态、模板规范度未知；
  边界情况（加密 PDF、扫描版无文字层、公式为图片、极不规范版式）本机没有素材可测。
- 不能说明"PPT 在 PowerPoint 里打开与这里一致"：本机没有 PowerPoint / LibreOffice，
  预览是几何证明而非字体渲染；本机也没有 python-pptx 可供第二实现复开（`pip` 下载超时）。
  结构层面（包完整性、页数一致性、关系解析、占位符绑定、模板部件字节、内容类型）已逐项校验。
- 不能说明版面美学达标：字号阶与版心是工程选择，不是设计评审结论。
- 中文正文按"按字断行 + 全角度量"，比人工排版保守；极端混排可能比人工少排一行。
