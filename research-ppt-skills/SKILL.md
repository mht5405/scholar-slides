---
name: research-ppt-skills
description: Research PPT Skills（v3.4）——研究生科研与答辩全场景原生可编辑 16:9 PPT 编译流水线，覆盖开题/中期/毕业答辩、中英文文献精读汇报、组会进展、学术会议报告与竞赛项目路演。强约束中文微软雅黑+英文Arial、正文≥18pt、图注≥14pt、正文1.5倍行距；支持上传 2-3 张参考截图自动提取配色并仿排、既有 .pptx 母版增量套改（tpl_reuse.py）、纯本地 PDF 文献摄取、二维多子图拆拼（split-fig）、原生上下标转换与 --strict 审计，一次交付 PPTX、PDF 与同源 Word 讲稿。触发词：research PPT skills、开题PPT、中期答辩、毕业答辩、组会汇报、文献汇报、读论文做PPT、科研汇报、学术报告、项目路演PPT、模仿模板做PPT。
license: MIT
metadata:
  version: 3.3.0
  default_body_pt: 18
  default_caption_pt: 14
  default_body_line_spacing: 1.5
---

# Research PPT Skills · 研究生全场景科研答辩 PPT 编译技能包（v3.4）

目标：帮助研究生高质量完成**组会进展、中英文文献精读汇报、开题/中期/毕业答辩、学术会议报告与竞赛项目答辩**，产出 PowerPoint 原生可编辑的 16:9 PPTX、PDF 与同源 Word 讲稿。**版式、字体底线与质检由脚本硬保障，事实与数据永远来自用户材料。**

## 〇、排版铁律与运行约定（最高优先级，全场景强制）

- **字体硬规范**：**中文统一用 `微软雅黑`，英文与数字统一用 `Arial`**（引擎已在底层为每个 run 同时写入 `a:latin="Arial"` 与 `a:ea="微软雅黑"`）。
- **字号与行距双层底线**：**主判断、引导句与常规正文要点严格守住 `≥18 pt` + `1.5` 倍行距，图注 `≥14 pt`**；三层复合信息卡片内的辅助阐述块与微图节点（`dashed_anchor` / `detail_box` / `pair_compare` / `stack_pills`）允许弹性至 `15.5–16.5 pt / 1.3×`，兼顾像素答辩级详实精美与后排可读性。
- **反留白与防溢出双原则**：常规正文放不下时删字、移入备注或拆页（绝不暗缩正文）；反之，若单卡底部出现大面积死白（>25%），必须改用**复合卡片结构**（斜切/语义双层标题带 `"主标 | 副题"` + 顶部虚线锚点 `dashed_anchor` / 三柱 `tri_pillars` + 序号胶囊 `num_steps` / 左标右卡 `label_cards` / 云灰详述块 `detail_box` / 节点流 `step_flow` / 双向微图 `pair_compare` / 指标胶囊栈 `stack_pills` + 分区底部胶囊标签 `region.foot`），逐页打磨到满而不乱。
- **运行路径与统一 CLI**：`$S` = 本技能目录；`$PY` = 装好依赖的 Python（Windows 为 `.venv\Scripts\python.exe`，macOS/Linux 为 `.venv/bin/python` 或当前已装 `requirements.txt` 依赖的 `python3/python`）。首次在陌生机器或新 Agent 客户端运行时，先执行 `$PY $S/scripts/ppt.py doctor` 检查依赖与渲染器；统一通过 `$PY $S/scripts/ppt.py` 调用 `doctor / style / ingest / split-fig / validate / build / check / render / deliver`。若环境未装 LibreOffice 或 PowerPoint COM，`deliver` 会自动降级跳过渲染并仍交付 `.pptx` 与 Word 讲稿；若当前 Agent 客户端无视觉读图能力，则以 `validate` + `lint` + `spec_audit --strict` + `verify_delivery` 全过为准，并在结尾提示用户在 PowerPoint/WPS 中复核断行。
- **两段式默认交互**：先问清是否需要自定义风格截图，并自动完成材料摄取，给出「逐页大纲 + 图位方案 + 拟用时长」请用户一键确认/微调；确认后全自动完成编译、质检、渲染看图自修与交付（用户明说**“直接出稿”**则跳过停顿）。
- **可插拔配图策略**：论文原图 / 真实数据图 > 本机 `matplotlib` 定量图 > 框架/流程图优先用 Agent 内置生图或原生矢量组件（无生图工具或 `meta.confidential: true` 涉密未发表稿件时，自动降级为占位框 + 脱敏 `images/pXX-XX-*.prompt.md` 交用户手工补图）。

## 一、开工必问：默认风格还是“截图自定义模板”？

在起草大纲前，先一次性确认两件事：
1. **视觉风格选择**：沿用默认蓝白科研信息图风格，还是提供 **2–3 张喜欢的参考 PPT 页面截图**（强烈建议用户在截图上直接圈出/标注喜欢的页眉、配色、卡片或排版区域）或 `.pptx` 模板文件？
   - **若用户上传 2–3 张参考截图**：先跑 `$PY $S/scripts/ppt.py style ref1.png ref2.png --outdir work/style --name 定制风格` 提取 `custom_theme.json`（自动过滤手绘红笔圈注），再用视觉逐张读取截图与用户标注，在 `content.json` 的 `meta.custom_theme_file` 中启用该主题并仿排用户喜欢的版式结构，同时**死守 18 pt / 14 pt / 1.5 倍行距 / 微软雅黑+Arial 底线**。细则见 [custom-style-from-screenshots.md](references/custom-style-from-screenshots.md)。
   - **若用户提供 `.pptx` 成品模板**：先确认用途（仅取校徽 / 取 VI 配色 / 整份母版增量套用，细则见 [custom-template-deck.md](references/custom-template-deck.md) 与 [template-reuse.md](references/template-reuse.md)）。
2. **场景与缺失材料**：场合与听众、目标时长或页数、署名信息（缺则明确留空不编造）。

## 二、五类科研场景路由（单一入口，按场景自动适配）

| 场景 Preset（`meta.scenario`） | 适用场合 | 默认配色 / 字号 | 关键流程与专属能力 | 细则文档 |
|---|---|---|---|---|
| `paper-reading` | **中/英文文献精读组会汇报** | `academic` / 18pt | 先跑 `ppt.py ingest` 抽全文与多面板图；五学科自动路由；英文默认全中文提炼+核心术语首现附英文+三段中文读图（怎么读/看到什么/说明什么）+ 末尾「方法论借鉴与课题启发」页 | [paper-to-group-meeting.md](references/paper-to-group-meeting.md)、[paper-close-reading.md](references/paper-close-reading.md) |
| `lab-meeting` | **组会科研进展汇报** | `blue` / 18pt | 紧凑结构：P14 进展总表 → P09 实验对照 → P13 当前卡点 → P11 下阶段计划 → 结束页 | [scenarios.md](references/scenarios.md) |
| `thesis-defense` | **开题 / 中期 / 毕业答辩** | `blue`（或定制主题） / 18pt | 完整学术骨架（P01→P02→P05/P06→P07/P08→P04→P09/P10→P11→P12）；短时 5–15 分钟走 11 页精简骨架；支持校徽与模板套用 | [scenarios.md](references/scenarios.md)、[custom-template-deck.md](references/custom-template-deck.md) |
| `competition-pitch` | **竞赛 / 项目申报路演** | `bank`（或定制主题） / 18pt | 评分表逐页映射、申报书唯一事实源、匿名规范核查；强模板场景结合 [template-reuse.md](references/template-reuse.md) 与 `tpl_reuse.py` 增量改写 | [competition-pitch.md](references/competition-pitch.md) |
| `academic-talk` | **学术会议口头报告** | `academic` / 20pt | 更大投影字号、压缩单页字数、突出核心结果大图与可复述结论 | [visual-rules.md](references/visual-rules.md) |

**规则冲突取舍顺序**：用户本次明确要求 > 排版可读性硬底线（18pt/14pt/1.5x/微软雅黑+Arial）> 内容真实（不编数据/不篡改口径）> 自定义截图风格或默认蓝白规则 > 装饰美观。

## 三、五条内容与版面原则（每页必过）

1. **一页只讲清一件事**：页顶一句话判断（标题带），引导句交代背景，总结条交代落脚点；出现第二个判断立刻拆页。
2. **清爽高密度，不靠缩字硬塞**：在 18 pt 与 1.5 倍行距下，每条要点控制在 1–2 行内说完；放不下就删字、移进备注或拆页。
3. **一句话说不清就分点**：并列、先后、条件一律拆成 `■` 要点（`markers` / `section`），每点一行。
4. **图分大、中、小三级，大纲即定**：先定净图位宽×高与比例，再按图位取图/切图/生图，不大幅裁切硬塞。
5. **图要具体**：论文原图 / 真实数据图 > 平台截图 > 设备实拍 > AI 具体示意图 > 抽象概念图；每页至少一张图或一个图形组件。

## 四、推荐页型速查（骨架见 `assets/page-types.json`，样张见 `assets/page-types.jpg`）

| 页型 | 用途 | 典型图位 | 页型 | 用途 | 典型图位 |
|---|---|---|---|---|---|
| P01 背景需求 | 研究背景、现实需求 | 中图 2 + 小图 1 | P10 对比表 | 多维对比、指标汇总 | 小图 4 |
| P02 双栏对比 | 瓶颈、前后对比、课题启发 | 中图 2 | P11 时间轴计划 | 研究计划、进度安排 | 无 |
| P03 方案优缺点 | 两种方法权衡 | 小图 2 | P12 结论行 | 主要结论（带数字）、创新 | 小图 3 |
| P04 大图解读 | 论文框架、关键 Fig 精读 | 大图 1（`role: big`） | P13 问题拆解 | 组会卡点、讨论焦点 | 无 |
| P05 流程步骤 | 研究流程、方法步骤 | 小图 4 | P14 进展总表 | 组会任务推进总览 | 无 |
| P06 技术路线矩阵 | 数据/方法/验证三层路线 | 小图 9 | P15 论文信息卡 | 文献汇报出发点 | 小图 1 |
| P07 分层架构 | 系统 / 平台架构 | 无 | P16 分点结论 | 三条核心结论配证据图 | 中图 3 |
| P08 四环闭环 | 迭代、反馈机制 | 小图 4 | P17 年代流向图 | 领域演进脉络（`timeline_cards.py`） | 小图 8 |
| P09 三栏并列 | 三方向、三任务、实验对照 | 中图 3 | — | 创新与局限固定用 `info_split` 双栏 | — |

## 五、标准工作流与统一 CLI 命令

```bash
# 0. 可选：首次运行或跨客户端迁移时先体检依赖与渲染环境
$PY $S/scripts/ppt.py doctor

# 1. 可选：用户上传 2-3 张参考截图 -> 提取自定义主题色卡
$PY $S/scripts/ppt.py style ref1.png ref2.png --outdir work/style --name 我的风格

# 2. 若投喂中/英文论文 PDF -> 纯本地一键摄取全文、学科路由与高清多面板原图
$PY $S/scripts/ppt.py ingest paper.pdf --outdir work/ingest

# 2.5 可选：遇到横排 3+ 子图或 2×3 密集矩阵 -> 一键按二维留白拆分/重排为 2×2 大图
$PY $S/scripts/ppt.py split-fig fig_multi.png --outdir work/figs_split --cols 2 --rows 3 --repack 2x2

# 3. 确认大纲并编写 content.json 后 -> 单命令完成校验、编译、审计、渲染与三件套交付
$PY $S/scripts/ppt.py deliver work/content.json --outdir out/ --name 汇报稿名 --strict

# 常用分步调试命令
$PY $S/scripts/ppt.py validate work/content.json
$PY $S/scripts/ppt.py build    work/content.json -o out/slides.pptx --theme-file work/style/custom_theme.json
$PY $S/scripts/ppt.py check    work/content.json out/slides.pptx --name 汇报稿名 --strict
$PY $S/scripts/ppt.py render   out/slides.pptx -o out/render [--slides 3 5]
```

- **看图自检闭环**：打开 `out/render/contact-sheet.png` 及关键大图页 PNG，重点检查在 18 pt / 1.5 倍行距下是否发生文本溢出、裁图残边或留白失衡；发现溢出必须**删字、移入备注或拆页**后再重渲验证。
- **用户手改过交付件**：禁止整份重建覆盖，用 `revision_audit.py` 比对后只改点名页。
- **默认同源交付三件套**：**PPTX + PDF + Word 讲稿**（由 `verify_delivery.py` 校验页数、16:9 比例与备注同源）。

## 六、视觉与学术语体硬规则（速查）

- **高级视觉组件（v3.3 默认内置）**：默认配色为冷雅科研钢蓝（`#16528E` 主蓝 / `#EAF3FB` 浅冰蓝 / `#F4F8FC` 云灰底 / `#B4CBE0` 柔细边 / `#C42B30` 沉稳砖红），居中答辩封面内置冷蓝氛围白卡、汇报人钢蓝胶囊与双层底色带；内容页采用阶梯双段页眉线、右下折角 `lead` 框与带徽标圆角 `summary` 条；分区 `band` 支持 `"主标 | 副题"`、`{"tag", "sub", "style": "pill", "tone": "red"|"navy"}`（红蓝语义对比标题带）与 `band_tone: "red"`；高密度复合组件包括 `dashed_anchor`、`detail_box`、`pair_compare`、`stack_pills`、`num_steps`（圆标双箭头胶囊）、`tri_pillars`（并列三柱）、`label_cards`（左深标右详述卡）、`step_flow`（带分组容器的横向节点流）；分区边缘支持 `region.right_side` 竖条与 `region.foot` 胶囊标签条（`style: "tag_bar" | "light_pill" | "pill"`），并列页设 `"flow_arrows": true` 自动加推进箭头。
- **强调与禁区**：强调仅用砖红（或自定义主题对比色）加粗文字且每页 ≤4 处；**禁用红框块、浅红底块、左侧竖条与大数字 KPI 卡（`stat` 已禁用）**；三/四栏栏首用 `section(head, head_align:"center", items:[])` 或双层 `band`，不得与 `region.head` 重复。
- **篇幅与叙事结构**：页标题 ≤14 字、引导句与总结条 ≤40 字、标题带 ≤26 字；表格全部居中且单位写进表头。**宁可多拆 2–4 页（答辩可取 25–30 页），也不硬把多张图或密文字压在同一页**：遇到地图（如研究区地形水系）或 3+ 子图拼版，必须拆页单独放大或用 2×2 网格平铺，同时保留**“发现问题→方法选型→逐章实证→承上启下发问→结论一一回应”**的连续推理故事线。若采用横幅/校徽定制封面，尾页默认呼应同款版式（`"type": "end", "style": "banner"`）直接致谢，学位答辩不堆主旨回顾列表。
- **学术语体与去 AI 味**：采用规范学科术语（如“研究区与数据”“站网配对”“显著减弱”“时滞校正”），禁用口播句（“说白了 / 要立的是 / 这就是”）、排比口号、空泛套话与互联网黑话（“数据底座 / 抓手 / 赋能 / 闭环 / 打通 / 破局 / 坍缩 / 证据链边界”）以及跨页指路（“见第 N 页”）；成品页面禁止出现“AI 生成示意 / 待补 / 此处插入”。页面与讲稿同步去 AI 味且保持逻辑连贯。

## 七、核心脚本与参考文档索引

- **v3.4 核心脚本**：`scripts/ppt.py`（统一 CLI）、`scripts/extract_style.py`（参考截图主题提取）、`scripts/paper_ingest.py`（中英文献 PDF 解析与切图）、`scripts/split_fig.py`（二维多面板切分与 2×2 重排）、`scripts/validate_content.py`（Schema 预检）、`scripts/fix_subscripts.py`（通用原生上下标 run 转换）、`scripts/tpl_reuse.py`（已有 `.pptx` 母版增量套改）；核心渲染与质检：`dense_deck.py` / `info_style.py` / `layouts.py` / `theme.py` / `lint.py` / `spec_audit.py` / `render.py` / `paper_cover.py` / `notes_docx.py` / `verify_delivery.py` / `revision_audit.py`。
- **领域知识库（`references/`）**：
  - 自定义截图与既有模板：[custom-style-from-screenshots.md](references/custom-style-from-screenshots.md)、[custom-template-deck.md](references/custom-template-deck.md)、[template-reuse.md](references/template-reuse.md)
  - 文献与组会：[paper-to-group-meeting.md](references/paper-to-group-meeting.md)、[paper-close-reading.md](references/paper-close-reading.md)、[scenarios.md](references/scenarios.md)
  - 问询、大纲与视觉：[intake-outline.md](references/intake-outline.md)、[outline.md](references/outline.md)、[visual-rules.md](references/visual-rules.md)、[info-style.md](references/info-style.md)、[page-writing.md](references/page-writing.md)
  - 竞赛、交付与排坑：[competition-pitch.md](references/competition-pitch.md)、[build-verify-deliver.md](references/build-verify-deliver.md)、[speaker-notes.md](references/speaker-notes.md)、[qa-checklist.md](references/qa-checklist.md)、[pitfalls.md](references/pitfalls.md)
