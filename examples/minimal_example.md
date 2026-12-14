# 最小调用示例（示例，不是正式案例结果）

下面这份输入是我为演示接口手写的一份短材料，**不是题目固定案例**，输出里的页数与标题
来自一次真实运行（本机 Python 3.13.12，无 LibreOffice，预览为几何证明），仅用于说明
接口和完整使用流程。示例里额外放了一个 `.pptx` 模板，用来说明"套版"这条主路径；
把模板删掉也能跑，那时用内置母版。

## 1. 输入

目录结构（`/input` 下放这些文件；`task.md` 可有可无，材料在任务书正文里也能读）：

```
example_case/
├── case.json
├── paper.md
└── lab-template.pptx      # 可选：单位/实验室模板（.pptx 或 .potx）
```

`case.json`

```json
{"case_id": "example-01",
 "output_contract": {"deck": "file", "template_map": "file", "page_audit": "file",
                     "evidence_map": "file", "speaker_notes": "file",
                     "preview": "file", "status": "string"},
 "audience": "lab meeting", "minutes": 8}
```

`paper.md`

```markdown
# A low-cost paper sensor for nitrate in irrigation water

## Abstract
Nitrate runoff from fertilised fields is hard to monitor because bench analysers are slow and expensive.
We describe a paper microfluidic sensor that reads nitrate colorimetrically with a phone camera.

## Introduction
It remains unclear whether paper sensors can hold their calibration after weeks of field storage.

## Methods
We printed the reagent zone with 2 uL of Griess reagent and cured it at 40 C for 30 min.
Samples were read with a 8 megapixel phone camera under a fixed LED ring.

## Results
The sensor responded linearly from 0.5 to 20 mg/L with a detection limit of 0.3 mg/L.
Recovery in spiked irrigation water was 96 percent across 24 samples.

Figure 1. Calibration curve of the paper sensor in the 0.5-20 mg/L range.

## Discussion
Cards stored at 4 C kept 94 percent of their initial slope after 6 weeks.

## Limitation
We did not test turbid water, so the optical readout may fail where suspended solids scatter light.
```

## 2. 调用

```bash
python3 main.py ./example_case ./example_out ./example_work
# 等价于容器里的： python3 /skills/weekly-skill/main.py /input /app/output /app/work
```

## 3. 输出（一次真实运行的节选）

```
{"status": "success", "slides": 6, "case_id": "example-01"}
```

`SLIDE_PLAN.json` 的页序与主张：

| 页 | 角色 | 主张（`claim`） | 要点 |
|---|---|---|---|
| 1 | title | A low-cost paper sensor for nitrate in irrigation water | — |
| 2 | question | It remains unclear whether paper sensors can hold their calibration after weeks… | —（标题即问题，不重复要点） |
| 3 | approach | We printed the reagent zone with 2 uL of Griess reagent… | 2 条（制备与成像条件） |
| 4 | result | Recovery in spiked irrigation water was 96 percent across 24 samples | 1 条（4 °C 存放 6 周保留 94%） |
| 5 | limitation | We did not test turbid water… | 1 条（完整原句，含"悬浮颗粒散射"条件） |
| 6 | conclusion | We describe a paper microfluidic sensor that reads nitrate colorimetrically with a phone camera | — |

`EVIDENCE_MAP.json` 的对应片段（每页一条，均带定位与原句）：

```json
{"slide": 4, "role": "result",
 "claim": "Recovery in spiked irrigation water was 96 percent across 24 samples",
 "claim_source": {"locator": "L15-16",
                  "quote": "Recovery in spiked irrigation water was 96 percent across 24 samples"},
 "bullets": [{"locator": "L21",
              "quote": "Cards stored at 4 C kept 94 percent of their initial slope after 6 weeks"}]}
```

`SPEAKER_NOTES.md` 第 3 页（备注不复述页面文字，只给依据与过渡）：

```
3. We printed the reagent zone with **2 uL** of Griess reagent…
依据：L11-12
过渡：下一页说「Recovery in spiked irrigation water was 9…」。
```

`CHECKS.json`：`27/27` 通过、`errors: 0`；`status` = `success`（deck 由引擎生成、
重开校验通过）。预览 `preview.pdf` 的绘制方式记在 `result.json.preview.mode`
（本机是 `geometry_proof`；有 LibreOffice 时是真渲染）。

`TEMPLATE_MAP.json`（示例里的模板真被用上了，不是"像模板"）：

```json
{"mode": "supplied",
 "template": {"path": "…/lab-template.pptx",
              "sha256": "…",
              "slide_size_in": [13.333, 7.5],
              "theme": {"major": "Arial", "major_ea": "Microsoft YaHei"}},
 "layouts_used": ["ppt/slideLayouts/slideLayout1.xml",
                  "ppt/slideLayouts/slideLayout3.xml",
                  "ppt/slideLayouts/slideLayout4.xml"],
 "copied_parts": ["ppt/slideLayouts/slideLayout1.xml", "…", "ppt/theme/theme1.xml"],
 "per_slide": [{"slide": 1, "layout": "title", "layout_part": "ppt/slideLayouts/slideLayout1.xml",
                "placeholders": [{"type": "ctrTitle", "idx": null, "role": "title", "size_pt": 30}]},
               {"slide": 4, "layout": "content", "placeholders": [
                  {"type": "title", "idx": null, "role": "title", "size_pt": 24},
                  {"type": "body", "idx": "3", "role": "body", "size_pt": 18,
                   "bullets_in": 3, "bullets_out": 1}]}],
 "deviations": []}
```

`PAGE_AUDIT.json` 的同一页（逐页可核对）：

```json
{"slide": 4, "layout": "content", "claim": "Recovery in spiked irrigation water was 96 percent…",
 "placeholders": [{"type": "title", "role": "title", "size_pt": 24},
                  {"type": "body", "role": "body", "size_pt": 18,
                   "bullets_in": 3, "bullets_out": 1}],
 "deviations": ["正文框在 18pt 下只能放下 1 条要点，2 条移出页面并保留在证据映射"]}
```

## 4. 读这份示例时要注意

- 页数由材料的信息量决定，不固定：同一套规则在五个回归案例上得到 7–8 页。
- 标题末尾的 `…` 是**真的截断**，不是省略号装饰；完整原句在 `EVIDENCE_MAP` 里。
- 第 5 页标题截短后要点仍保留整句，所以"条件是浊水"这件事不会被截掉。
- 这份材料没有位图，所以图注只以图号徽标形式出现在第 4 页；有 PNG 时会嵌进图位
  （见 `TEST_RESULTS.md` 的 `ppt_t2`，3 张位图；模板用例里图片按占位符等比 contain）。
- 这里 `pages` 都是示例值：真实运行会把 `null`、`18pt`、`1/3` 这些数字按模板与材料算出来。
