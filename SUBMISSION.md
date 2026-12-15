# SUBMISSION

作品：`paper-to-academic-deck` v2.1.0（v2.0.0 起真套模板；v2.1.0 增强导出核验，见下） —— 论文/既有 deck → **真套模板**的可编辑学术 PPT
提交目录：本目录根（`SKILL.md` / `README.md` / `run.sh` / `main.py` / `resources/` / `environment/` / `examples/`）

**v2.1.0 增补（对照执行合同）**：渲染从"可选项"升为**验收门**——有 LibreOffice 时
逐页出 PNG（`preview_slideNN.png`）+ 全册拼图（`contact_sheet.png`），并新增两条
导出断言：`preview_png_pages`（逐页 PNG = PDF 页 = deck 页）、`export_images_present`
（PDF 图像对象 ≥ deck 位图数，"导出丢图"从此可判）；`main.py` 三阶段预算收紧到
150/600/150 秒（评测预算 900 秒）；`result.json` 的 `artifacts` 收录全部逐页 PNG
与审计 JSON，`preview` 字段带 `pngs/pdf_pages/pdf_fonts/pdf_images`。

---

## 一、好任务：这道题解决什么真实问题

论文是连续叙述，学术 PPT 是页级离散表达；而单位、会议、答辩委员会给的是**模板**。
这三者之间的转换，现在失败得很一致，而且失败得**看不出来**：

- 母版和版式没有真正继承——deck 长得像模板，但每页的 `<p:sldLayout>` 指向别处，
  母版不是模板的母版，改模板时整册不会跟着变；
- 文字被塞进默认框，宽了就压字号，压到 8pt 也算"放得下"；
- 图片被拉进固定框，宽高比变了，坐标轴与图例被压扁；
- 只把封面和前三页修好，后面仍是旧版式；
- 导出 PDF 后字体被替换，版面回流，交付件与源文件不是同一份东西；
- 页脚、页码、标题位置逐页不一致，因为没有一处统一来源。

**为什么值得做**：这条链路每个课题组每周都在走（组会、journal club、开题、答辩、
项目汇报），耗时且不可复用；出错代价很实在——讲的时候被问"这张图哪来的"答不上，
或者数字念错。更关键的是，它**可机械核验**：模板部件是不是原件的字节、每页版式
能否解析、占位符 `(type, idx)` 在不在版式里、字体有没有写死、图片宽高比变没变、
PDF 页数与 deck 是否一致——每一条都能写成断言。

所以本作品的重心不是"生成多少页"，而是让套版这件事**留下可复核的证据**。

---

## 二、好作品：怎么用，关键流程，输入输出，适用条件

### 怎么用（一条命令）

```bash
python3 main.py /input /app/output /app/work     # 参数可省，缺省即契约路径；无 shell 依赖
sh run.sh /input /app/output /app/work           # 同一件事的 POSIX sh 版
python3 resources/selftest.py                    # 离线自查：25 项断言，不需要任何案例数据
```

退出码 0 表示 `/app/output/result.json` 已写出。容器里没有第三方包也能跑完：
PPTX 写入器是纯标准库 OOXML，不依赖 python-pptx / lxml / Pillow。

### 三层结构（每层都能独立失败）

| 层 | 文件 | 职责 | 失败时的表现 |
|---|---|---|---|
| 基线 | `resources/floor.py` | 先落一份契约完整、能打开、文字是原文的 deck | `status=partial`，`LIMITS.md` 写明"页序=材料顺序，无主张提炼" |
| 引擎 | `resources/compile.py` | 读材料 → 对齐图注 → 抽页级主张 → **套模板排版** → 重开校验 → 写证据与审计 | 只写 `work/stage`，不碰已交付的基线 |
| 合并 | `resources/merge.py` | 逐件过机械门槛（deck 能当 zip 重开、页数与自己 `presentation.xml` 一致、每 XML 可解析、审计覆盖全页…） | 过不了就退回基线，理由写进 `LIMITS.md` 与 `status` |

硬规则：**deck 没过门槛时，计划/证据/讲稿/审计也一律不采纳**——否则交付的是
"关于另一份文件的文档"。

### 输入

| 输入 | 怎么用 |
|---|---|
| `case.json` | `case_id`、`output_contract`，可选 `audience`/`duration_min`/`max_slides` |
| `task.md` + 论文 PDF / Markdown / LaTeX | 正文按块读入，保留行号/页码/段落号 |
| `template.pptx` / `*.potx` | **真模板**：母版、版式、占位符几何（含从母版继承的部分）、主题字体与配色 |
| `starting-deck.pptx` | 起始材料：逐页取标题/要点/备注，并把内嵌图片按页抽出随页迁移 |
| CSV/TSV、PNG/JPG | 数值表与位图；图注按 `Figure N` / `Table N` 对齐 |

材料缺失、读不出、无法判断，分别记 `unreadable` / `uncertainty` / `LIMITS.md`，**不猜内容**。

### 关键流程（五步，每步留痕）

1. **读材料**（`scan.py`）：PDF（pypdf → PyPDF2 → pdftotext → 内置流解析）/ Markdown /
   CSV / 位图；块级定位（`L12-14`、`p.3`、`¶7`）。跳过输出目录与生成物，避免把上一轮的
   `EVIDENCE_MAP.md` 当材料读回来。
2. **建图注表**（`figs.py`）：`Figure N.` / `Table N.` 与位图、正文 `(Fig. N)` 三方对齐；
   对不上的图进 `orphan_images`，**不硬塞给某页**。
3. **抽页级主张**（`claims.py` + `plan.py`）：句级角色用**级联**判定（"我们没检验 X 是否…"
   同时含问题与限制，它是限制），页序固定为 标题 → 问题 → 方法 → 证据 → 数据 → 限制 →
   结论；标题由断言部分生成，删引导语、**不删数字**，截断必带 `…`。只有起始 deck 没有
   论文正文时走 `plan.from_outline`，每页带 `deck#slideN` 定位。
4. **套模板排版**（`tplread.py` + `adapt.py`）：读模板的母版/版式/占位符/主题；按占位符
   结构选版式；写 `<p:sldLayout>` 指向模板自己的版式 part；文字进同 `(type, idx)` 的
   占位符且**不写字体名与色值**（随主题继承）；字号在 `[16pt, 计划字号]` 内按 1pt 阶梯
   下调，仍放不下就移出要点；图片在占位符容器内等比 contain；母版/版式/主题按字节复制。
   只有输入完全没有模板时，才回落到内置母版（同样是真母版 + 四个版式，不是截图）。
5. **校验留痕**（`validate.py` + `docs.py`）：**重开写好的 pptx** 逐项检查——20 项基础，
   有模板时 27 项（另含模板部件逐字节比对、版式绑定、占位符绑定、主题继承比例、图片
   宽高比、页码、逐页审计覆盖、批量一致性），然后写证据映射、讲稿、逐页审计与字号日志。

### 输出

| 文件 | 内容 |
|---|---|
| `deck.pptx` | 主交付：模板占位符里的真文字、真表格、真位图，逐页可改 |
| `preview.pdf` / `preview_slide*.png` | 渲染件（有 LibreOffice 走真渲染，否则几何证明并明说） |
| `TEMPLATE_MAP.json` | 模板 sha256、母版/版式清单、**每页版式绑定与占位符几何** |
| `PAGE_AUDIT.json` | 逐页：版式、占位符、字号、图框、偏差、备注 |
| `FIT_LOG.md` | 字号阶梯与每页取舍 |
| `EVIDENCE_MAP.json` / `.md` | 每页主张/要点/图注的**原句 + 定位** |
| `SPEAKER_NOTES.md` | 讲稿：依据、被裁掉的限定、被问到的补充（不重复页面文字） |
| `CHECKS.json` | 20 / 27 项自检，`error` / `warn` / `hint` 三级 |
| `CHANGE_LOG.md`、`LIMITS.md`、`SOURCE_MAP.json`、`SLIDE_PLAN.json`、`result.json` | 取舍、限制、来源、计划、契约 |

`result.json` 的 `status` 只有 `success` / `partial` / `failed`；`partial` 必须写明
`status_reason` 与 `uncertainty`。模板适配的降级（版式缺类型、无图片框、移出要点）
写在 `template_application.deviations` 与 `PAGE_AUDIT.json` 里，**不悄悄换牌**。

### 异常处置（都是真实分支，不是文档摆设）

| 情况 | 处置 |
|---|---|
| PDF 加密 / 无文字层 | 逐个降级抽取器；全失败记 `unreadable`，不猜内容 |
| 图注缺失 / 位图解码失败 | 页面只带图号徽标或占位，不伪造图；`LIMITS.md` 写明 |
| 模板缺某个版式类型 | 按占位符结构降级（ctrTitle→title、obj→tx→titleOnly），选择过程写入 `TEMPLATE_MAP.json` |
| 版式无图片占位符 | 正文框 55/45 分栏，图片等比 contain；偏差写入 `PAGE_AUDIT.json`，不拉伸 |
| 文字放不下 | 16pt 下限 → 移出要点（原文留在证据表）→ 记 `CHANGE_LOG.md` / `PAGE_AUDIT.json` |
| 页数超上限 | 保留开头与结尾页，中间证据页合并，逐页记录 |
| 模板主题字体在本机缺失 | 保留主题声明（不改 Arial），写明期望字体；有渲染器时用 PDF `/BaseFont` 核对替换 |
| 容器无渲染器 | 用同一套度量画几何证明预览，并在 `preview.notes` 与 `LIMITS.md` **明说** |
| 引擎整体失败 | 基线层已写出可打开的 deck，`status=partial`，原因进 `status_reason` |

### 适用条件

适用：有文字层的论文 PDF、Markdown/LaTeX 稿件、带图表与数值表的研究材料；单位或会议
给的 `.pptx`/`.potx` 模板；需要把旧 deck 迁到新版式；10–20 分钟的组会/答辩/journal club。

不适用：把论文读出新结论（只搬运材料里的结论）、科研绘图美化、写作润色、非论文材料。

---

## 三、好效果：与"原始做法"的同输入对照

> 说明：本题 `challenge.json` 的 `datasets` 为空，题目页没有提供可下载材料，因此**无法**
> 在这里跑组织方的 3 个固定案例，也**没有**平台基础 Agent 的对照结果。下面这组对照是
> 同一台机器、同一份输入下，"把材料按原顺序贴进页面"（本作品的基线层 `floor.py`，
> 等价于最朴素的做法）与"引擎层"的实际差异。它是**可复跑**的：
> `python resources/floor.py --input <case> --out <base>` 与 `sh run.sh <case> <out>`。

案例 `ppt_t2`（Markdown 论文 + 3 张 PNG 图）：

| 指标 | 原始做法（基线层） | 引擎层 |
|---|---|---|
| 页数 | 9（材料顺序） | 7（主张顺序） |
| 页级证据条目 | 0 | **7/7 页**，每条带 `L起-止` 定位与原句 |
| 图注配对页 | 0 | **3 页**（Figure 1/2/3 各归其页） |
| 嵌入位图 | 0 | 3（900×620 PNG 等比居中） |
| 讲稿 | 每页同一句"按材料顺序摘录" | 7 段，各带依据/截去的限定/过渡，与页面相似度 ≤0.62 |
| 自检 | 未跑（`total=0`） | 20/20 通过，`errors=0` |
| `status` | `partial`（自己声明没有主线） | `success` |

### 模板适配的实测（本机，Python 3.13，无 LibreOffice）

用例：一份 7 页的起始 deck + 一个刻意换了主题字体的模板（Georgia / Source Han Serif SC）。

| 断言 | 实测 |
|---|---|
| 模板部件逐字节相同 | 22 个母版/版式/主题部件中 **0 个被改写** |
| 每页版式属于模板 | 用到 4 个版式中的 3 个（title / content / statement），全部解析到模板 part |
| 主题字体继承 | 交付包 `theme1.xml` 与模板一致；**45 个文字 run 中 0 个写死字体** |
| 占位符绑定 | 每页 `(type, idx)` 都能在所用版式里找到 |
| 图片等比 | 1200×760 的图放进 5.77×4.12 in 图片框，实际 5.767×3.652 in，**宽高比 1.000** |
| 逐页审计 | `PAGE_AUDIT.json` 覆盖 7/7 页，每页有版式、占位符、字号 |
| 导出对照 | `preview.pdf` 7 页 = deck 7 页 |
| 检查计数 | 27/27 通过（含 8 项模板专项） |

论文 + 图 + 模板的用例同样跑通：图表页自动落到带 `pic` 占位符的版式，图注进副正文框，
正文仍在主正文框（18pt、4 条要点），全册最小字号 16pt，无阻断项。
`python resources/selftest.py` 在本机是 **25/25 通过**（16 项内容 + 9 项模板适配）。

### 这些结果不能说明什么

- 不能说明在组织方固定案例上也会 `success`：材料写法未知，边界情况（扫描版 PDF、
  公式为图片、超宽表格、版式极不规范的模板）本机没有素材可测。
- 不能说明 PowerPoint 里的呈现与这里一致：本机无 PowerPoint/LibreOffice，预览是
  **几何证明**（真实文字 run + 度量 + 解码位图），不是字体渲染。结构层面（页数、关系、
  占位符、内容类型、模板部件字节）已逐项校验。
- 不能说明版面美学达标：字号阶与版心是工程选择，不是设计评审结论。

---

## 四、可核验性：一个外部复核者能怎么查

1. `sh run.sh <case> <out> <work>`，看 `result.json.status` 与 `status_reason`；
2. 打开 `TEMPLATE_MAP.json`，核对模板 sha256、每页版式 part 与占位符 `(type, idx)`；
3. 把交付 `deck.pptx` 里任一页 `ppt/slides/_rels/slideN.xml.rels` 的 layout 目标，
   与 `ppt/slideLayouts/*`、`ppt/slideMasters/*`、`ppt/theme/*` 的字节哈希对照模板原件；
4. 打开 `CHECKS.json`，20 / 27 项逐条 `ok` / `detail`；
5. 抽任意一页，在 `EVIDENCE_MAP.json` 找到该页 `claim_source.locator`，回材料对应行号看原句；
6. 把页面上的数字在材料里搜一遍（`numbers_traceable` 做的就是这件事）；
7. 用 PowerPoint / LibreOffice 打开 `deck.pptx`，逐页改字（文字都在占位符里，是文本框不是图片）；
8. 重跑一次，比较 `CHECKS.json`、`SLIDE_PLAN.json` 与 `PAGE_AUDIT.json`（同一输入应得到同一页序与同一版式绑定）。

---

## 五、题目要求的其他项

- **GitHub 公开链接**：<https://github.com/zyx2796/paper-to-academic-deck>
  （仓库根即本作品目录；`GITHUB_URL.txt` 第一行是同一链接。已用未登录的浏览器窗口打开过，
  仓库公开可见，`SKILL.md` / `README.md` / `SUBMISSION.md` 都在根目录。）
- **不提交二进制**：本目录只有文本文件（`.md` / `.py` / `.sh` / `.yaml`），
  `deck.pptx` 由 Skill 在运行时生成，不随包提交。
- **无凭证**：本目录任何文件都不含账号、token 或 API Key。
