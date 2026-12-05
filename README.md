<div align="center">

# Scholar Slides · 科研与答辩原生 PPT 技能包

**面向研究生与科研人员的全流程 PPT Agent 技能：丢入论文 PDF、开题/中期报告、项目申报书或参考模板，一次交付原生可编辑 `PPTX` + 同源排版 `PDF` + 逐页计时 `Word 讲稿`。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
**开放 `SKILL.md` 标准** · **Windows / macOS / Linux 全平台** · **≥18 pt 硬底线** · **参考图定制风格** · **既有母版增量套改** · **二维子图自动拆拼**

</div>

---

## 一、支持哪些 AI 客户端？（开放 `SKILL.md` 规范）

本项目严格遵循开放的 **`SKILL.md` Agent Skills 规范**，核心执行完全由独立跨平台 Python 脚本 [ppt.py](research-ppt-skills/scripts/ppt.py) 驱动，**不绑定任何单一软件私有接口**。只要您使用的 AI 软件支持**加载/调用 Skills** 且具备本地命令或 Python 执行能力，即可直接接入：

- **通用命令行与编程 Agent**：Claude Code、OpenAI Codex（CLI / App）、Antigravity、OpenCode、Trae 等
- **支持 Skills 的国产与桌面端 Agent / Harness**：Workbuddy、DeepSeekHarness、各类支持 `SKILL.md` 目录扫描或 `.zip` 技能导入的桌面客户端与工作流助手

> 注：如果客户端未内置视觉看图能力，引擎仍会自动通过 `validate` + `lint` + `spec_audit --strict` + `verify_delivery` 完成版式、字号、有效分辨率与禁用词量化门禁；若用户电脑未安装 LibreOffice，流程会自动降级跳过 PDF/PNG 预览图导出并照常交付可编辑 `.pptx` 与计时 Word 讲稿。

---

## 二、零基础小白极简安装（三种方式任选）

### 方式 1：最省事——直接把安装提示词丢给你的 AI Agent 自己装（强烈推荐）

不会敲命令行、不想看环境配置步骤的用户，只需打开任意支持 Skills 的 AI Agent 客户端，根据你当前的网络环境**二选一**复制下面这段话发给它即可：

**国内直连版（Gitee 码云镜像，无需翻墙，自动走清华 PyPI 源）：**

> 请帮我下载并安装这个码云仓库里的科研 PPT 技能包：`https://gitee.com/mht5405/scholar-slides`。请执行其中的 `install.py --cn` 完成环境配置（使用国内镜像安装依赖）、将 `research-ppt-skills` 安装到当前客户端的技能目录，并运行 `ppt.py doctor` 验证是否全部就绪。

**海外 / 代理环境版（GitHub 主仓库）：**

> 请帮我下载并安装这个 GitHub 仓库里的科研 PPT 技能包：`https://github.com/mht5405/scholar-slides`。请执行其中的 `install.py` 完成环境配置、将 `research-ppt-skills` 安装到当前客户端的技能目录，并运行 `ppt.py doctor` 验证是否全部就绪。

### 方式 2：一键安装脚本 / 导出 `.zip` 压缩包上传

在电脑上安装 Python 3.10+ 后，下载或克隆本仓库并在根目录运行 [install.py](install.py)（零前置依赖）：

```bash
# 1) 自动建 .venv、装依赖、自动探测安装到本机常用 Agent 技能目录，并跑通 doctor 自检：
python install.py            # 海外/代理环境
python install.py --cn       # 国内直连环境（使用清华 PyPI 镜像）

# 2) 如果你用的是 Workbuddy / DeepSeekHarness 或自定义技能目录，手动指定目标路径：
python install.py --target "/你的/Agent客户端/skills目录"

# 3) 如果你的桌面/网页端客户端只支持拖拽上传 .zip 技能包：
python install.py --pack-zip
# 运行后会在 dist/research-ppt-skills.zip 生成干净的便携技能压缩包，直接上传导入即可
```

### 方式 3：纯手动拷贝（适合开发者）

```bash
cp -R research-ppt-skills ~/.claude/skills/           # 或 ~/.codex/skills/、~/.gemini/config/skills/ 等
python -m venv .venv
.venv/bin/pip install -r requirements.txt             # Windows 用 .venv\Scripts\pip.exe
.venv/bin/python research-ppt-skills/scripts/ppt.py doctor
```

---

## 三、核心能力全景

| 能力模块 | 解决什么痛点 | 核心机制 |
|---|---|---|
| **环境自检与无渲染降级** (`ppt.py doctor` / `--skip-render`) | 普通用户环境缺库、缺 LibreOffice 直接报错中断 | 自动检查 Python/依赖/字体/渲染器；无 LibreOffice 时自动跳过图渲染并照常输出 `.pptx` + Word 讲稿 |
| **科研答辩与学术汇报** | 开题/中期/硕博毕业答辩、组会文献精读、学术会议报告 | `paper_ingest` 纯本地中英文 PDF 抽图切带；**问题驱动—承上启下发问—结论闭环**跨章叙事；22 种信息图版式自由组合 |
| **既有 `.pptx` 母版套改** (`tpl_reuse.py`) | 学校或比赛规定必须使用特定现成 `.pptx` 母版 | 按形状名原位改字、改 `r:embed` 换图、混插自绘页与页序重排，不破坏原母版风格 |
| **参考截图定制风格** (`ppt.py style`) | 不止默认蓝白风——支持模仿用户收藏的参考 PPT 配色 | 自动过滤手绘红圈批注，聚类提取主题色板 `custom_theme.json`，死守 ≥18 pt 正文字号底线 |
| **毕业答辩专版组件** | 校徽与章节进度条缺失、结束页堆叠冗余总结 | 内置钢蓝 `#16528E` 体系、横幅封面/封底（`banner`）、胶囊目录（`capsules`）、顶部全章节导航栏（`nav_chapters`）与高密度复合卡片 |
| **二维多子图拆拼** (`ppt.py split-fig`) | 论文横排 3+ 联图与 2×3 密集散点图投影字太小 | 基于像素留白投影自动切分子图并可选重排为 `2×2` / `3×2` 大图 |
| **原生上下标与严格审计** | 化学式/统计符号方框乱码、AI 黑话与模糊虚图 | 自动将 `λ_U`、`q90`、`CODMn`、`PM2.5`、`m³/s`、`R²`、`x_{sub}`、`x^{sup}` 转为原生 XML 上下标；`--strict` 检查字号、版式数、有效 DPI 与禁用词 |

---

## 四、怎么用（对话示范与 CLI 命令）

装好技能后，在你的 AI Agent 客户端里直接把论文 PDF / 申报书 / 校徽 / 参考截图拖进对话框，用自然语言下达需求即可：

> **毕业/开题答辩**：请用 `research PPT skills` 根据附件论文制作 25 分钟硕士毕业答辩 PPT（约 25–30 页），使用钢蓝横幅封面并复刻同款致谢尾页，顶部加全章节导航栏，关键地图与多面板图拆页放大并生成逐字 Word 讲稿。

> **仿参考截图风格**：这是我用红笔圈出喜欢样式的 3 张参考 PPT 截图，请提取配色并结合我上传的论文 PDF 生成汇报 PPT，正文保持 ≥18 pt。

> **既有母版套改**：请保留附件学校 `.pptx` 模板的封面与母版视觉，按形状名替换内容并补充实验对比页。

也可以在命令行直接运行 `ppt.py` 全流水线：

```bash
PY=.venv/bin/python        # Windows 为 .venv\Scripts\python.exe
S=research-ppt-skills

$PY $S/scripts/ppt.py doctor
$PY $S/scripts/ppt.py style ref1.png ref2.png --outdir work/style --name 定制风格
$PY $S/scripts/ppt.py ingest paper.pdf --outdir work/ingest
$PY $S/scripts/ppt.py split-fig work/ingest/figures/fig4_p10.png --outdir work/figs --cols 2 --rows 3 --repack 2x2
$PY $S/scripts/ppt.py deliver examples/react-iclr2023/content.json --outdir out/react-iclr2023 --name content --strict
```

---

## 五、项目结构与示范案例

```text
scholar-slides/
├── install.py                       # 跨平台一键安装、依赖配置、doctor 自检与 .zip 打包工具
├── research-ppt-skills/             # 遵守 SKILL.md 规范的独立技能包（可直接整体拷入各 Agent）
│   ├── SKILL.md                     # Agent 操作规范、场景路由与跨平台/降级规则
│   ├── INSTALL.md / README.md       # 跨平台安装说明与详细架构索引
│   ├── agents/openai.yaml           # Agent 描述元数据
│   ├── references/                  # 写作、视觉、多图拆分、母版套改与排坑细则
│   ├── scripts/                     # ppt.py CLI + 抽图/拆图/取色/编译/上下标/套模板/审计/导词
│   └── assets/                      # 16 种页型骨架、示例 JSON 与图标素材
├── examples/
│   ├── react-iclr2023/              # 公开论文 (ReAct, ICLR 2023) 文献精读示范案例与交付成品
│   └── nanchang-urbanization-flood/ # 公开学位论文 (南昌市城市化与暴雨洪涝风险) 答辩示范全稿
├── tests/smoke_test.py              # 端到端回归测试套件
├── docs/images/                     # 概览效果图与两类完整示范全稿缩略图
├── requirements.txt                 # 核心 Python 依赖清单
└── CHANGELOG.md                     # 更新日志
```

### 示范案例与渲染效果全景

#### 1. 核心单页精粹拼图（论文封面 · 学位答辩封面 · 大图解读 · 定量对比表）

![Scholar Slides 场景概览](docs/images/research-scenes-overview.jpg)

#### 2. 文献精读组会汇报全稿（《ReAct》ICLR 2023 · 14 页 · 含浙江大学校徽）

![ReAct 文献精读全稿缩略图](docs/images/demo-react-deck.png)

#### 3. 硕士学位论文答辩全稿（《南昌市城市化进程及其对暴雨洪涝风险的影响研究》· 16 页 · 含厦门大学校徽）

![南昌市城市化与暴雨洪涝风险学位答辩全稿缩略图](docs/images/demo-nanchang-defense.png)

---

## 六、自动化测试与开发提示

```bash
.venv/bin/python tests/smoke_test.py    # 期望输出：ALL SMOKE TESTS PASSED!
```

- 完整示范案例与 JSON 编排示例请参考 [examples/react-iclr2023/](examples/react-iclr2023/)（基于《ReAct》ICLR 2023 公开论文生成的 14 页完整文献精读汇报与三件套交付物）。
- 预渲染预览在 macOS / Linux 下由 LibreOffice 完成（系统缺少微软雅黑时会回退为苹方或 Noto Sans CJK），正式答辩上台前建议用 Microsoft PowerPoint 或 WPS 打开终稿核对一遍断行。
- 详细安装排查见 [research-ppt-skills/INSTALL.md](research-ppt-skills/INSTALL.md)，版本演进见 [CHANGELOG.md](CHANGELOG.md)。基于 [MIT License](LICENSE) 开源。
