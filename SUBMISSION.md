# SUBMISSION

作品：`paper-to-academic-deck`（论文转学术 PPT 的 Skill）
提交目录：本目录根（`SKILL.md` / `README.md` / `run.sh` / `resources/` / `environment/` / `examples/`）

---

## 一、好任务：这道题解决什么真实问题

**问题**：论文是连续叙述，学术 PPT 是页级离散表达。把论文变成汇报 slides 这件事，
现在的工具（通用 PPT 生成、手工排版）失败的方式高度一致，而且失败得**看不出来**：

- 把摘要和正文按顺序贴进页面，主线丢了；
- 图表编号与正文引用错位，讲到第三页时引用的图根本不存在；
- 示意图被当成实验数据展示，数值与单位在搬运中被改写；
- 长句塞进窄文本框溢出页面，或被自动缩成看不清的字号；
- 模板的标题、页脚、配色被覆盖，交付时套不上单位或会议的版式；
- 讲解备注要么缺失，要么把页面文字重复一遍；
- 导出或换机打开后字体被替换，版面整体崩坏。

**为什么值得做**：这条链路是每个课题组每周都在做的事——组会、journal club、开题、
答辩、项目汇报。它耗时且不可复用，出错代价却很实在（汇报时被问到"这张图哪来的"答不上，
或者数字念错）。而且它是**可机械核验**的：一页有没有主张、主张有没有原句、数字能不能
逐字回溯、备注有没有重复页面文字、文本框会不会溢出——都能写成断言。

**这道题真正的难点**不是"生成 PPT"，而是让产物**进得了真实科研流程**：可编辑、可追溯、
可在指定模板里重排、换台机器不崩。所以本作品把重心放在"证据链"和"版面度量"上，
而不是页数和模板华丽度。

---

## 二、好作品：怎么用，关键流程，输入输出，适用条件

### 怎么用（一条命令）

```bash
bash run.sh /input /app/output /app/work      # 参数可省，缺省即执行契约的路径
```

退出码 0 表示 `/app/output/result.json` 已写出。容器里没有第三方包也能跑完——
PPTX 写入器是纯标准库实现的 OOXML，不依赖 python-pptx / lxml / Pillow。

自查（不需要任何案例数据）：

```bash
python resources/selftest.py                  # 合成案例 + 16 项断言
python resources/selftest.py --input ./case    # 对着自己的材料查
```

### 三层结构（每层都能独立失败）

| 层 | 文件 | 职责 | 失败时的表现 |
|---|---|---|---|
| 基线 | `resources/floor.py` | 先落一份契约完整、能打开、文字是原文的 deck | `status=partial`，`LIMITS.md` 写明"页序=材料顺序，无主张提炼" |
| 引擎 | `resources/compile.py` | 读材料 → 对齐图注 → 抽页级主张 → 排版 → 重开校验 → 写证据映射与讲稿 | 只写 `work/stage`，不碰已交付的基线 |
| 合并 | `resources/merge.py` | 逐件过机械门槛（deck 要能当 zip 重开、页数与自己 `presentation.xml` 一致、每 XML 可解析…） | 过不了就退回基线，理由写进 `LIMITS.md` 与 `status` |

硬规则：**deck 没过门槛时，计划/证据/讲稿也一律不采纳**——否则交付的是"关于另一份
文件的文档"。

### 关键流程（五步，每步留痕）

1. **读材料**（`scan.py`）：PDF（pypdf → PyPDF2 → pdftotext → 内置流解析）/ Markdown /
   CSV / 位图；块级定位（`L12-14`、`p.3`、`¶7`）。跳过输出目录与生成物，避免把上一轮的
   `EVIDENCE_MAP.md` 当材料读回来。
2. **建图注表**（`figs.py`）：`Figure N.` / `Table N.` 与位图、正文 `(Fig. N)` 三方对齐；
   对不上的图进 `orphan_images`，**不硬塞给某页**。
3. **抽页级主张**（`claims.py` + `plan.py`）：句级角色用**级联**判定（"我们没检验 X 是否…"
   同时含问题与限制，它是限制），页序固定为 标题 → 问题 → 方法 → 证据 → 数据 → 限制 →
   结论；标题由断言部分生成，删引导语、**不删数字**，截断必带 `…`。
4. **排版出图**（`pptlib/`）：模板即数据（画布/字号阶/4 个 layout 的占位符几何都在
   `tmpl.py`）；`textfit.py` 用 em 近似量文字，18pt 起排，放不下降到 14pt，再放不下就把
   要点移出页面并记进 `CHANGE_LOG.md`；`ooxml.py` 写出真正的 master/layout/slide/notes。
5. **校验留痕**（`validate.py` + `docs.py`）：**重开写好的 pptx** 做 17 项检查，然后把
   页级证据、讲稿、改动记录、限制写成独立文件。

### 输出

`deck.pptx`（可编辑主交付）、`preview.pdf` / `preview_slideNN.png`、`result.json`、
`SLIDE_PLAN.json`、`EVIDENCE_MAP.json` / `.md`（每页主张与要点的**原句 + 定位**）、
`SPEAKER_NOTES.md`、`CHECKS.json`、`CHANGE_LOG.md`、`LIMITS.md`、`SOURCE_MAP.json`。
字段语义见 `README.md` 的"交付物"表。

### 适用条件

适用：有文字层的论文 PDF、Markdown/LaTeX 稿件、带图表与数值表的研究材料；目标是
10–20 分钟的组会/答辩/journal club 汇报；单位/会议模板可通过改 `tmpl.py` 四张表适配。

不适用：把论文读出新结论（只搬运材料里的结论）、科研绘图美化、写作润色、非论文材料。

### 异常处置（都是真实分支，不是文档摆设）

| 情况 | 处置 |
|---|---|
| PDF 加密 / 无文字层 | 逐个降级抽取器；全失败记 `unreadable`，不猜内容 |
| 图注缺失 / 位图解码失败 | 页面只带图号徽标或占位，不伪造图；`LIMITS.md` 写明 |
| 文字放不下 | 降字号到 14pt 下限 → 移出要点（原文留在证据表）→ 记 `CHANGE_LOG.md` |
| 页数超上限 | 保留开头与结尾页，中间证据页合并，逐页记录 |
| 容器无渲染器 | 用同一套度量画几何证明预览，并在 `preview.notes` 与 `LIMITS.md` **明说** |
| 引擎整体失败 | 基线层已写出可打开的 deck，`status=partial`，原因进 `status_reason` |

---

## 三、好效果：与"原始做法"的同输入对照

> 说明：本题 `challenge.json` 的 `datasets` 为空，题目页没有提供可下载材料，因此**无法**
> 在这里跑组织方的 3 个固定案例，也**没有**平台基础 Agent 的对照结果。下面这组对照是
> 同一台机器、同一份输入、同一套模板与字号阶下，"把材料按原顺序贴进页面"（即本作品的
> 基线层 `floor.py`，等价于最朴素的做法）与"引擎层"的实际差异。它是**可复跑**的：
> `python resources/floor.py --input <case> --out <base>` 与 `bash run.sh <case> <out>`。

案例 `ppt_t2`（Markdown 论文 + 3 张 PNG 图）：

| 指标 | 原始做法（基线层） | 引擎层 |
|---|---|---|
| 页数 | 9（材料顺序） | 7（主张顺序） |
| 页级证据条目 | 0 | **7/7 页**，每条带 `L起-止` 定位与原句 |
| 图注配对页 | 0 | **3 页**（Figure 1/2/3 各归其页） |
| 嵌入位图 | 0 | 3（900×620 PNG 等比居中） |
| 讲稿 | 每页同一句"按材料顺序摘录" | 7 段，各带依据/截去的限定/过渡，与页面相似度 ≤0.62 |
| 自检 | 未跑（`total=0`） | 17/17 通过，`errors=0` |
| `status` | `partial`（自己声明没有主线） | `success` |

五个自建案例的端到端结果（6–8 页、17/17、`errors=0`）与逐条修掉的缺陷见
`TEST_RESULTS.md`；`python resources/selftest.py` 在本机是 16/16 通过。

### 这些结果不能说明什么

- 不能说明在组织方固定案例上也会 `success`：材料写法未知，边界情况（扫描版 PDF、
  公式为图片、超宽表格）本机没有素材可测。
- 不能说明 PowerPoint 里的呈现与这里一致：本机无 PowerPoint/LibreOffice，预览是
  **几何证明**（真实文字 + 度量 + 解码位图），不是字体渲染。结构层面（页数、关系、
  占位符、内容类型）已逐项校验，并用第二个独立实现（`python-pptx`）复开通过。
- 不能说明版面美学达标：字号阶与版心是工程选择，不是设计评审结论。

---

## 四、可核验性：一个外部复核者能怎么查

1. `bash run.sh <case> <out> <work>`，看 `result.json.status` 与 `status_reason`；
2. 打开 `CHECKS.json`，17 项逐条 `ok`/`detail`；
3. 抽任意一页，在 `EVIDENCE_MAP.json` 找到该页 `claim_source.locator`，回材料对应行号看原句；
4. 把页面上的数字在材料里搜一遍（`numbers_traceable` 做的就是这件事）；
5. 用 PowerPoint / LibreOffice 打开 `deck.pptx`，逐页改字（文字都在占位符里，是文本框不是图片）；
6. 重跑一次，比较 `CHECKS.json` 与 `SLIDE_PLAN.json`（同一输入应得到同一页序）。

---

## 五、题目要求的其他项

- **GitHub 公开链接**：本机到 `github.com` 的连接不稳定（能 `ls-remote` 但 push 无凭证），
  仓库需要由提交者本人创建并授权后推送。准备工作已就绪：本目录是一个可直接 `git push`
  的仓库（一个提交，工作区干净），另有 `../ppt-skill-github.zip` 可直接网页上传。
  拿到仓库地址后第一行写入 `GITHUB_URL.txt` 即可，无需改动作品本身。
- **不提交二进制**：本目录只有文本文件（`.md` / `.py` / `.sh` / `.yaml` / `.json` 小样本），
  `deck.pptx` 由 Skill 在运行时生成，不随包提交。
- **无凭证**：本目录任何文件都不含账号、token 或 API Key。
