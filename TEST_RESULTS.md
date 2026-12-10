# 回归结果（本机实测）

> **先说清楚这些案例是什么**：本题的 `challenge.json` 中 `datasets` 为空，题目页没有提供
> 可下载的论文材料，所以下面的五例是**我自建的等价案例**（覆盖 Markdown / PDF / 位图 /
> 数值表 / 中文五种输入形态），不是平台固定案例。平台固定案例由组织方在评测时运行，
> 这里不做任何"预测分数"的说法。
>
> 环境：Windows 11 (win32)、Python 3.13.14、**无 LibreOffice / pdftoppm**。
> 因此预览一律是 `mode=geometry_proof`（同一套版面度量绘制的几何证明），不是字体渲染。
> 在有 LibreOffice 的容器里会自动走 `libreoffice → pdf → pdftoppm` 的真渲染路径。

## 一、五例端到端（`bash run.sh <case> <out> <work>`）

| 案例 | 材料形态 | 页数 | 页序（角色） | 自检 | 状态 | 嵌入位图 |
|---|---|---|---|---|---|---|
| `ppt_t1` | Markdown + `Figure/Table` 图注 | 7 | title, question, approach, result, result, limitation, conclusion | 17/17，error 0 | `success` | 0（仅图号+图注） |
| `ppt_t2` | 同上 + 3 张 PNG | 7 | 同上 | 17/17，error 0 | `success` | 3 |
| `ppt_t3` | PDF（base-14 生成，2 张图注） | 6 | title, question, approach, result, limitation, conclusion | 17/17，error 0 | `success` | 0 |
| `ppt_t4` | Markdown + 图注 + `release.csv` | 8 | title, question, approach, result, result, **data**, limitation, conclusion | 17/17，error 0 | `success` | 0（1 处图表引用） |
| `ppt_t5` | 中文 Markdown（7 段） | 7 | title, question, approach, result, result, limitation, conclusion | 17/17，error 0 | `success` | 0（2 处图注引用） |

五例共同满足（逐例核对，不是抽样）：

- `presentation.xml` 声明页数 = 包内 `slides/slideN.xml` 数量（7/7/6/8/7）；
- 每个 `*.xml` / `*.rels` 可被 XML 解析器读回，关系目标全部存在；
- `[Content_Types].xml` 里 presentation 部件是
  `application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml`；
- 用 `python-pptx` 另开一遍：5 份全部可读，`slides` 数一致、`slide_layouts` 4 个、
  每页都有 notes slide（`has_notes_slide=True`）；
- 页面数字逐个回材料里找到原句（`numbers_traceable`），例如 `2.4 倍`、`18.6%`、
  `3.1 fold`、`28%`、`78.5%`、`41%`；
- 备注与页面文字相似度 ≤ 0.62（`notes_not_repeating_slide`）；
- 文本框按与渲染相同的度量重算，均未溢出（`no_text_overflow`）。

## 二、自检（`python resources/selftest.py`）

合成案例：一段短论文（问题/方法/结果/表/限制齐全）+ 一张真实 PNG + 一张 CSV，
临时目录现生成，**不依赖任何外部数据**。

```
result_written PASS   status_success PASS   deck_is_zip PASS (55 部件)
slide_count_matches PASS (presentation 8 / 包内 8)
no_softlink_parts PASS   figure_embedded PASS (1 个媒体件)
every_slide_has_claim PASS (8/8)   claims_are_distinct PASS (8 个不同主张)
every_slide_has_locator PASS (8 条定位)   quotes_are_verbatim PASS (8/8 原句逐字命中)
validator_errors_zero PASS (17/17)   no_text_overflow PASS
numbers_traceable PASS   notes_differ_from_slide PASS
notes_cover_pages PASS (8 段)   preview_rendered PASS (pdf)
16/16 PASS
```

## 三、坏输入（一条真实失败路径）

输入只有一个 8 字节的假 PDF 头 + 一个 `case.json`：

```
[1/3] baseline → 1 页可打开 deck
[2/3] engine   → 1 页（无材料只能出骨架），自检 1 个 error
[3/3] merge    → deck 未过 ≥3 页门槛 → 整套退回基线，status=partial
                reason: 引擎 deck 未过硬门槛（只有 1 页），保留基线版本
                uncertainty: [{kind: no_material, ...}, {kind: baseline_deck, ...}]
```

关键点：**最终产物是"关于同一次交付"的一致文件集**——deck、计划、证据、讲稿、预览
全部来自同一层，不会出现"计划说 7 页、deck 只有 1 页"的自相矛盾。

## 四、本轮修掉的具体缺陷（都来自上面这些跑）

| 现象 | 原因 | 修法 |
|---|---|---|
| 交付的 `result.json` 里 `preview` 指向 `work/stage` | 引擎按 stage 路径写，合并后没有重定位 | `merge.py` 重定位到输出目录，文件不在则置空 |
| 基线 1 页时 `slide_count` 报 0 | 计数函数与"合格门槛"共用了同一个 ≥3 页判断 | 计数与门槛分开：输出侧 `minimum=1` |
| `preview_slide01.png` 判为"13 px 宽" | 读的是 PNG chunk 长度而不是 IHDR 宽高 | 改读 offset 16 起的两个 `>I` |
| 中文案例的改动记录被退回基线 | 门槛用字节数（208 B < 300 B），而"本轮无取舍"本就该短 | 改为看形状（以 `#` 开头且 >120 B） |
| 数据页表头引用写成 `a | b | c` | 与 CSV 原文不同，逐字回溯会失败 | 保留首行原文 `electrode,onset_potential_V,...` |
| 自检把上一轮的 `EVIDENCE_MAP.md` 当材料读 | 输出目录放在了输入目录里 | 自检输出改到输入目录外；`scan.py` 跳过输出目录与生成物 |
| `The open question is...` 判不出问题句 | 级联表缺 `open question` | 补 `open question` / `unanswered` |
| `We prepared... by electrodeposition` 不成方法页 | 级联表缺 `we prepared`，且方法节先验只降级不升级 | 补 `we prepared/synthesized/...`；方法节里带量或带动作的句子升级为 approach |
| `remains untested` 不算限制 | 限制线索词缺 `untested` / `remains to be` / `limited to` | 补进级联表首条（限制优先级最高） |
| 标题截在动词上（"…and cured"） | 按字数截断后没有标注 | 截断即加 `…`，并去掉截断处的悬空动词 |
| 问题页标题与要点是同一句 | 标题即问题，要点又复述一遍 | 问题页丢弃与标题同句的要点；内容页保留（要点是带数字的完整句） |
| 结论页与结果页同句 | 没有独立结论句时回落到"最佳结果句" | 先找未被用作标题的结论句 → 再找论文自己的贡献句（"We describe a …"）→ 再找未用过的结果句 → 都没有就不立结论页并记 `no_distinct_conclusion` |
| 备注"依据"指向最后一条要点 | `_note_locator` 取的是幸存下来的第一条 bullet | 改用页面的 `claim_locator`，与"强调"里的定位一致 |
| 提交被预检打回（首次提交 154155） | 包里带了 `.gitignore`，平台的 Skill 资源白名单不接受该类型，整个包没进沙箱 | 删掉 `.gitignore`，忽略规则改放 `.git/info/exclude`（只影响本地）。重提前先查 `execLog` 的预检结论 |
| 执行镜像没有 bash | `run.sh` 用 `BASH_SOURCE` + `set -u`，用 `sh` 跑会因未绑定变量直接退出 | 改成 POSIX sh（`$0` 定位、去掉 `set -u`）；新增 `main.py` 纯 Python 入口，`SKILL.md` 的第一条命令改为 `python3 main.py` |
| 容器里 soffice 可能起不来（未在本机复现，属预防） | `HOME` 不可写时 LibreOffice 常在 `User installation could not be completed` 处失败，直接掉到几何证明 | 用 `-env:UserInstallation=` 指向自建 profile，并把 `HOME/TMPDIR/TMP/TEMP` 改到同一临时目录；路径按 URL 规则转义。命令组装有单测，五例照旧 17/17 |

## 五、这些结果**不能**说明什么

- 不能说明在组织方的 3 个固定案例上也会 `success`：那些材料的写法、图表形态未知；
  边界情况（加密 PDF、扫描版无文字层、公式为图片、表格式复杂的宽表）本机没有素材可测。
- 不能说明"PPT 在 PowerPoint 里打开与这里一致"：本机没有 PowerPoint / LibreOffice，
  预览是几何证明而非字体渲染。结构层面（页数、关系、占位符、内容类型）已逐项校验，
  并用第二个独立实现（`python-pptx`）复开通过。
- 不能说明版面美学达标：字号阶与版心是固定的工程选择，不是设计评审结论。
- 中文正文用的是"按字断行 + 全角度量"，比人工排版保守；极端混排（长英文词 + 中文）
  可能比人工少排一行。
