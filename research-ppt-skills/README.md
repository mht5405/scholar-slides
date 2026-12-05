# Research PPT Skills · 科研与答辩原生 PPT 编译技能包 (v3.4)

给 AI Agent 与开发者使用的原生科研 PPT 生成流水线。你把论文 PDF、开题/答辩材料和可选的参考模板截图交给它，它通过统一命令行 `scripts/ppt.py` 交付四件成果：**原生可编辑 `.pptx`、同源排版 `.pdf`、口播计时的 Word 讲稿 `.docx`、以及全稿缩略与逐页预览图**。

所有文本框、表格、矢量柱状/折线图、连接箭头均由 `python-pptx` 原生构建，`PPTX` 内**默认正文 ≥18 pt、1.5 倍行距、图注 ≥14 pt、中英分字体（微软雅黑 + Arial）**，并通过 `--strict` 质检门禁兜底。

`MIT` · `python-pptx` · `22 种科研信息图版式` · `参考图自定义主题` · `二维多子图自动拆拼` · `原生上下标与严格质检`

---

## 为什么写这个

我一年要做七八次汇报：开题、中期、组会、文献分享、技术交流。每次内容不同，排版却要从头再来一遍，光对齐全和调字号就要两三天，做出来的几份稿子长相还都不一样。

后来我把学院那份蓝白答辩模板的色号和字号一个个量下来（深蓝 `#073DA5`，页标题 32 pt，要点 14.4 pt），写成脚本，再把常见的页面结构拆成 16 个页型。现在换主题只换内容，版式不用重新想。

---

## 先看产出

### 一份 14 页的文献精读成品（ReAct, ICLR 2023）

公开论文《ReAct: Synergizing Reasoning and Acting in Language Models》精读汇报：论文首页裁片封面、胶囊目录、11 个信息图内容页、总结结束页。整份稿子从 `examples/react-iclr2023/content.json` 一键编译交付，没有手工排版。

![全稿缩略图](docs/preview-deck.png)

### 四页细节，点开看原尺寸

**① 大图解读页。** 论文 Figure 1 轨迹对比图占左侧主版面，右侧用“怎么读 / 看到什么 / 说明什么”三段式标签卡提炼核心机制。

![大图解读页](docs/preview-page-big.png)

**② 信息密度页。** 行为模式审计柱状图与真阳性、零幻觉、循环/检索归因卡片组合在一页，留白靠结构化内容填充。

![信息密度页](docs/preview-page-dense.png)

**③ 四栏并列页。** Standard、CoT、Act-Only、ReAct 四种提示范式各配胶囊、典型失败说明与两条核心要点，顶部标题带点明全局判断。

![四栏并列页](docs/preview-page-four.png)

**④ 对比表页。** Table 1 定量数据表居中对齐、关键最优行高亮，右侧配合 HotpotQA 与 FEVER 柱状图证据，图表相互印证。

![对比表页](docs/preview-page-table.png)

### 16 个页型长什么样

![16 个推荐页型](docs/preview-page-types.jpg)

---

## 六种场合，各有各的走法

| 场合 | 一般页数 | 常用页序 | 重点 |
|---|---|---|---|
| 开题 / 答辩 | 20–28 | P01 背景 → P02 瓶颈 → P05 流程或 P06 技术路线 → P07 架构 / P08 闭环 → P04 核心结果 → P11 计划 → P12 结论 | 一页一个判断，创新点单独给页，不留"待补" |
| 中期检查 | 15–20 | P14 进展总表 → P09 三项任务 → P04 关键图 → P13 卡点 → P11 后续计划 | 已完成写产物，没做完写原因，不写"正在推进"四个字 |
| 组会进展 | 10–15 | P14 进展总表 → P09 实验对照 → P13 当前卡点 → 三栏计划 → 结束页 | 用产物说话，卡点拆成可验证的假设，末尾留一个要讨论的决定 |
| 文献汇报 | 12–18 | P15 论文信息卡 → P02 背景数据 → P04 论文框架 → P16 三条结论 → P04 重点图解读 → P02 我的评价 | 每张图说清"看哪里、看到什么、对我们有什么用" |
| 技术分享 / 入门讲 | 18–24 | P01 为什么需要 → P02 两种状态 → P04 一张总图 → P07 分层 → P03 方案对比 → P09 三环节 → P12 结论 | 用一个例子从头贯穿，别堆名词 |
| 竞选 / 活动策划与复盘 | 8–15 | 策划：信息条 → 任务表 → 备用方案；复盘：目标与实际 → 差异原因 → 改进动作 | 承诺要能核实，复盘只讲动作和检查点 |

页型不是必须照搬。塞不下就换版式，`references/info-style.md` 里有 22 种，还附了"要讲的事 → 选哪个版式"的对照表。

---

## 装之前要知道的三件事

**一、这是给 agent 用的技能包，不是独立软件。** 它靠 `SKILL.md` 指导 agent 干活，脚本负责排版。你自己不用读代码，但要有一个能加载技能的 agent。

**二、默认搭档是"网页端 ChatGPT 协作"那套。** 就是 `chatgpt-web-planning` 这个前置技能，仓库在 [hermes-chatgpt-web](https://github.com/d2dmh/hermes-chatgpt-web)，我平时叫它 Hermes with GPT。流水线里有两步交给它：出逐页大纲、画概念插画。

没装这套前置也能用，只是这两步要自己补：

| 有前置 | 没有前置 |
|---|---|
| 大纲交给网页端 GPT，用 `references/outline.md` 里的提示词 | 自己按 16 个页型写大纲，`assets/page-types.json` 里有现成骨架 |
| 概念插画让网页端画，取回后核对再贴 | 用本机 matplotlib 画示意，或者用手头的设备照片、论文原图 |

**三、实测范围。** 我只在 Hermes Agent 加网页端 ChatGPT 这条链上完整跑过，答辩稿、组会稿、技术分享稿各一份。Claude Code、Codex 这些能读 `SKILL.md` 的 agent 理论上都能用，但我没有实测记录，遇到问题开 issue。

另外，渲染预览要 LibreOffice（`soffice` 在 PATH 里）。Windows 上也能跑，但预览字体和 PowerPoint 有差别，终稿建议在 PowerPoint 里过一遍。

到底要装哪些东西，按你的环境看这张表：

| 你的环境 | 要做的 |
|---|---|
| Hermes Agent | 放到 `~/.hermes/skills/productivity/`；建议同时装 `chatgpt-web-planning`，大纲和插画交给网页端 |
| Claude Code | 放到 `~/.claude/skills/research-ppt-skills/`（或项目的 `.claude/skills/`）；网页端协作那两步看它能不能操作浏览器，不能就把提示词交给你 |
| Claude 应用 / Codex / 其他支持 SKILL.md 的 agent | 放进 `~/.codex/skills/research-ppt-skills/`、技能目录或上传技能 zip（见 `INSTALL.md`） |
| 不想用 agent | 也能跑：自己写 `content.json`，直接调 `scripts/dense_deck.py`，只是大纲、配图和看图修改都得自己来 |

Python 3.10 以上就够，我这台是 3.12 + python-pptx 1.0.2 实测的。

---

## 一分钟上手

```bash
cp -R research-ppt-skills <你的 agent 技能目录>/research-ppt-skills
# 例：~/.claude/skills/research-ppt-skills 或 ~/.codex/skills/research-ppt-skills
```

然后跟 agent 说人话就行，比如：

> 帮我做下周三组会汇报的 PPT，微电网这个方向，材料在 `~/docs/组会材料.docx`，讲 15 分钟。

> 用 research PPT skills 把这篇论文做成文献汇报，12 页左右，重点讲它的方法和那张 Fig.3。

> 做个开题答辩稿，20 分钟，先把大纲给我看一眼。

它会先问场合、听众、时长、署名和素材，然后出逐页大纲（每页标页型和大中小图位），再生成、自检、逐页看图，最后交 PPTX、讲稿和预览。改内容只动 `content.json`，不手改 PPTX。

---

## 一页是怎么搭的

每页从上到下五层，所以二十几页读下来是同一个节奏。

| 层 | 长什么样 | 干什么用 |
|---|---|---|
| 页标题 | `2.3 ｜ 孤岛能不能撑住看三条` | 告诉听众这页讲什么 |
| 引导句 | 前面一个 ✓，一句话交代背景 | 把人带进这页的语境 |
| 蓝底标题带 | 白字，19.5 pt，一句判断 | 这页只讲这一件事 |
| 图文区 | 图、浅蓝小标题条、■ 要点、矩阵、流程、表格 | 摆证据 |
| 结论条 | 前面一个 ■，红字点睛 | 听众带走的那一句 |

红字一页最多四处，只给判断、关键数字、核心提法。组织性词语不标红。

字号默认 18 档（已写进代码）：页标题 32、标题带 19.5、小标题条 20、正文要点 18、说明块 16、图注与表格 14。放不下就压条目或拆页，往下最多自动收到 12，不靠放大字号填空。要大一号设 `PPT_FONT_TIER=20`，复刻旧稿用 `PPT_FONT_TIER=legacy`（旧模板实测值：要点 14.4、小标题 15.6）。

只有三处例外，都是被实际投影效果逼出来的：少行宽列的表格（参数表、数值对比表）可以给到 17–20 pt，表头跟正文一起调；只有三项的“汇报安排”页，编号标题用 28 pt，否则三行目录在大屏上太空；并列的两三行说明用蓝色 ✓ 17 pt 起行，比每个字前放方块更轻。

---

## 16 个页型

大纲阶段先定页型，再拿骨架起步，不要每页现编。骨架在 `assets/page-types.json`，按编号取 `skeleton`，换掉文字和图。

| 页型 | 用在哪 | 图位 |
|---|---|---|
| P01 背景需求页 | 研究背景、现实需求、研究对象 | 中图 1 + 中图 1 + 小图 1 |
| P02 双栏对比页 | 两个瓶颈、两种现状、前后对比 | 中图 2 |
| P03 方案优缺点页 | 两种方法选一个 | 小图 2 |
| P04 大图解读页 | 论文框架、技术总图、核心结果 | 大图 1（`role: big`） |
| P05 流程步骤页 | 研究流程、方法步骤、实施过程 | 小图 4 |
| P06 技术路线矩阵页 | 数据层、方法层、验证层 | 小图 9 |
| P07 分层架构页 | 系统架构、平台架构、模块关系 | 无图 |
| P08 四环闭环页 | 四个环节的循环、迭代机制 | 小图 4 |
| P09 三栏并列页 | 三个方向、三项任务、三条结论 | 中图 3 |
| P10 对比表页 | 多维对比、方案选择、效益汇总 | 小图 4（表下图带） |
| P11 时间轴计划页 | 研究计划、阶段安排 | 无图 |
| P12 结论行页 | 主要结论、创新点、预期成果 | 小图 3 |
| P13 问题拆解页 | 当前卡点、讨论重点 | 无图 |
| P14 进展总表页 | 组会进展、任务完成情况 | 无图 |
| P15 论文信息卡页 | 文献汇报的出发点 | 小图 1 |
| P16 分点结论页 | 文献或结果的三条结论 | 中图 3 |

`references/outline.md` 里有一段可以直接复制的提示词。连同 `assets/page-types.jpg` 一起发给网页端 GPT，它就会按页型编号和大中小图位给你排大纲。

---

## 风格

现在只有一种：科研风，蓝白信息图。是从学院那份答辩模板反推出来的，适合答辩、开题、中期、组会、文献汇报这类场合。

后面想加的：

| 风格 | 状态 | 打算长什么样 | 给谁用 |
|---|---|---|---|
| 科研风 · 蓝白信息图 | 已发布 | 深蓝标题带、✓ 引导句、浅蓝小标题条、■ 结论条 | 答辩、开题、组会、文献汇报 |
| 商务极简风 | 规划中 | 还没定 | 给甲方讲方案、项目评审 |
| 深色技术风 | 规划中 | 还没定 | 技术分享、产品发布、大屏 |

每种风格是一套独立的配色、字号和版式实现，内容 JSON 和流程不动，只换皮。当前这套写在 `scripts/info_style.py`。

想加某一种，开个 issue 说清楚场景和听众（"给甲方讲方案，30 页，要稳"），比凭空设计有用。自己动手也行：照 `info_style.py` 新写一个 style 脚本，在 `SKILL.md` 里加一节，页面骨架和组件接口可以直接复用。

---

## 图从哪来

| 图的用途 | 谁画 | 为什么 |
|---|---|---|
| 概念、流程、角色、状态（检测、隔离、切换、重联、边界、三层、数据流、充放电这些） | 网页端 ChatGPT，蓝白扁平风，一次要八九张，每张独立 | 比脚本画的示意图好看，而且不承载具体数值 |
| 定量对比（成本高低、SOC 轨迹、误差分布、日负荷曲线） | 本机 matplotlib，图注写"示意数据" | GPT 画不准定量关系，硬画就是编数据 |
| 系统架构、单线接线、分层控制 | 网页端 ChatGPT，一页一张大图 | 关系复杂，交给它自己判断构图 |

贴图有三个坑，都踩过：插画里要读的标签超过三个，格子宽度得给到 3.5 in 以上，放不下就换三栏四栏，别缩图；网页端给的插画常自带标题条，会和页里的标题带重复，得先裁掉；交付前把插画降到 1200 px 宽并量化 200 色，16 MB 的稿子能压到 11 MB。

---

## 交给你哪些文件

| 文件 | 内容 |
|---|---|
| `.pptx` | 主件，所有元素可编辑 |
| 逐字稿 `.docx` | 每页一段口语讲稿，带预计时长 |
| `.pdf` 加联系表 | 手机上翻着看，一眼扫全稿 |
| 检查报告 | lint 输出的问题清单 |
| 交付说明 | 图文来源、哪些是示意数据、后续怎么改（md 和 docx 各一份） |

---

## 检查在查什么

生成时脚本会打印问题：分区溢出（`over-full`）、内容下方空了一块、小图被塞进太小的格子、一页放了两张大图、高亮词在正文里找不到。这些问题先清零，再往下走。

然后跑 `lint.py`，它查溢出、孤行、拆词、红字数量、编号跳号、AI 免责声明、残留的图片占位框。目标 0 错误 0 警告。

最后逐页看渲染图。脚本查不出"分区里空了一块""图在格子里太小"，这两类只能靠眼睛，所以交付前每一页我都看过。

---

## 安装与依赖

安装至 Agent 技能目录并安装 Python 依赖（推荐 `.venv`）后，直接通过统一 CLI 调用全链路：

```bash
# 1. 从 2-3 张参考截图提取主题色板（自动忽略红笔标注）
python scripts/ppt.py style ref1.png ref2.png --outdir work/style --name 定制风格

# 2. 纯本地解析中/英文论文 PDF、抽取全文骨架与高精度插图
python scripts/ppt.py ingest paper.pdf --outdir work/ingest

# 3. 遇到横排 3+ 子图或 2x3 密集散点图 -> 按二维留白切分并可选重排为 2x2
python scripts/ppt.py split-fig work/ingest/figures/fig4.png --outdir work/figs --cols 2 --rows 3 --repack 2x2

# 4. 编排 content.json 后一键完成 校验 -> 编译 -> 上下标 -> 严格审计 -> 渲染 -> 三件套交付
python scripts/ppt.py deliver work/content.json --outdir out/ --name 汇报稿名 --strict
```

核心新增与升级特性（v3.1–v3.4）：
- **默认科研钢蓝双层体系**：主色 `#16528E`、浅冰蓝 `#EAF3FB`、云灰底 `#F4F8FC`、细边框 `#B4CBE0`、砖红强调 `#C42B30`；内置 `num_steps`、`tri_pillars`、`label_cards`、`step_flow`、`dashed_anchor` 等高密度学术组件。
- **学位答辩专属结构**：支持 `cover.style: "banner"`（跨界居中圆章校徽 + 全宽主色横幅 + 三图标信息栏）、`agenda.style: "capsules"`、`meta.nav_chapters`（全章节顶部进度导航条 + 左上校徽）以及复刻封面的 `end.style: "banner"` 致谢尾页。
- **多图可读性与去 AI 味**：支持 25–30 页弹性篇幅与跨章因果衔接规则；[spec_audit.py](scripts/spec_audit.py) 全页扫描非学术黑话（如“底座/抓手/打通/破局/坍缩”）及图片有效渲染 DPI；[fix_subscripts.py](scripts/fix_subscripts.py) 自动将 `CODMn / λ_U / q90 / PM2.5 / m³/s / R² / x_{sub} / x^{sup}` 转为原生 XML 上下标 run。

详细安装与排坑见 [`INSTALL.md`](INSTALL.md)。

---

## 目录结构

```
SKILL.md                 # Agent 操作手册：硬规则、场景路由与统一 CLI 索引
INSTALL.md               # 安装与依赖说明
references/              # 按场景与主题分类的细则文档（写作、视觉、多图拆分、避坑清单）
scripts/
  ppt.py                 # 统一 CLI 入口：style / ingest / split-fig / validate / build / check / render / deliver
  paper_ingest.py        # 纯本地 PDF 文本/章节/图表抽取与竖长多面板带切分
  split_fig.py           # 二维留白多子图切分与 2x2 / 3x2 重排工具
  extract_style.py       # 参考截图聚类配色提取（自动过滤红笔标注）
  validate_content.py    # 编译前 Schema、槽位、禁区及品牌资源存在性预检
  dense_deck.py          # JSON -> 原生 PPTX 主编译器
  info_style.py          # 科研信息图骨架、22 种版式与定制封面/目录/导航/尾页渲染
  fix_subscripts.py      # 学术符号与单位原生 XML 上下标转换
  tpl_reuse.py           # 已有 .pptx 模板按形状名原位改字、换图与页序重排
  lint.py / spec_audit.py# 溢出/孤行/字体/高亮/禁用词/有效 DPI 审计
  render.py              # PowerPoint / LibreOffice 导出 PDF 与 1600px 渲染图
  notes_docx.py          # 备注同步导出计时 Word 讲稿
  verify_delivery.py     # PPTX / PDF / DOCX 一致性与统一口播时长验收
assets/                  # 16 个页型骨架 (page-types.json)、示例 JSON 与组件图标
docs/                    # README 预览图
```

---

## 已知问题

- 生成完还得逐页看。脚本保证规范和字号，版面饱不饱满、图够不够大，只能看。
- 配图要另外准备。要么你给论文原图和数据，要么让网页端 GPT 画。缺图的时候会先生成占位框和提示词，但占位框不能交出去。
- 定量图里的数字是示意。图注会写"示意数据"，正式汇报前换成你的实测值，不然结论站不住。
- `assets/branding/xmu-*.png` 是我的学院标识，用之前换成你自己的。
- Windows 上渲染预览字体和 PowerPoint 有差别，终稿在 PowerPoint 里过一遍最稳。

---

## 如果它省了你两天排版

右上角点个 star，别人搜"答辩 PPT""组会 PPT 模板"时才可能翻到这儿。同门还在手搓对齐的，也可以直接转给他。

有需求开 issue，说清场合、听众、页数，我按场景加页型或风格。做出来的稿子想分享，也欢迎贴在 issue 里。

---

## English

A skill package for AI agents that produces native, editable Chinese academic decks: defense, proposal, mid-term review, group meeting, paper reading, technical talk.

Give it a topic and your material. It returns a `.pptx` where every text box, table and shape is still editable, a Word speaker-note script with per-page timing, a PDF plus contact sheet, and a lint report (overflow, orphan lines, red-emphasis count, leftover placeholders).

A 21-page generated deck lives in `docs/`: a contact sheet plus four representative pages.

What's inside: `SKILL.md` (the agent manual), 16 reusable page types with an outline prompt for web GPT (`assets/page-types.jpg` / `.json`, `references/outline.md`), a component and layout library (`references/info-style.md`, 22 layouts), and scripts for generation, linting, rendering and speaker notes. Two example decks ship with it: a 28-page defense and a 19-page group meeting.

Requirements: Python with `python-pptx`, `python-docx`, `lxml`, `Pillow`; LibreOffice for preview rendering. The full pipeline was tested on Hermes Agent together with the `chatgpt-web-planning` companion skill, which hands the outline and the illustrations to web ChatGPT. Without that companion you plan the outline yourself and bring your own figures.

The blue-and-white academic style is the only one released so far. A business-minimal and a dark technical variant are planned. Open an issue describing your scenario if you want one sooner.

MIT licensed. Files under `assets/branding/` belong to their owner and should be replaced. If this saves you a couple of days of layout work, a star helps other people find it.
