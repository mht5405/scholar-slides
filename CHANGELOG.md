# 更新记录

## 3.4（2026-12-05）

**全链路升级与工程瘦身**
- **跨平台一键安装与小白降级支持 (`install.py` + `ppt.py doctor` + `--skip-render`)**：新增零依赖跨平台安装与打包脚本 `install.py`（支持自动建 `.venv`、装 `requirements.txt`、`--target <任意客户端技能目录>` 安装与 `--pack-zip` 生成便携 `.zip` 上传包）；`ppt.py doctor` 支持一键核查 Python/依赖/渲染器/中文字体；未安装 LibreOffice 或 PowerPoint COM 时，`deliver` 自动降级跳过 PDF/PNG 渲染，仍照常交付原生 `.pptx` 与计时 Word 讲稿。
- **二维多子图拆拼工具 (`scripts/split_fig.py` + `ppt.py split-fig`)**：支持按像素留白自动切分横排 3+ 联图与多面板图，并支持 `--repack 2x2` / `3x2` 一键重排，彻底解决密集 6 面板散点图在半栏内文字模糊的问题；`paper_ingest.py` 同步标注横向多子图候选标识并兼容中/英学位论文 `第 X 章` / `图 X-X` 标题识别。
- **统一上下标引擎 (`scripts/fix_subscripts.py`)**：从单一 `CODMn` 升级为涵盖水文/环境/统计通用记号及 `_{...}` / `^{...}` 显式语法的原生 XML 上下标转换，自动忽略文件路径与 URL 并支持文本与表格双覆盖。
- **答辩专版视觉骨架 (`scripts/info_style.py`)**：默认采用科研钢蓝 `#16528E` 双层配色，新增 `cover.style: "banner"`（跨界校徽+三图标信息栏）、`agenda.style: "capsules"`、`meta.nav_chapters`（全章节顶部进度导航栏）以及复刻封面的 `end.style: "banner"` 致谢尾页。
- **结构整合与命名统一**：正式更名为统一技能 `research-ppt-skills`，并将原独立竞赛包中有价值的“既有 `.pptx` 模板原位改字/换图/重排”通用能力抽象为 `scripts/tpl_reuse.py` 与 `references/template-reuse.md` 纳入统一体系；私有答辩示例目录已在 `.gitignore` 中隔离保护，开源示例改用公开学术论文生成展示。
- **更严密的质检与统计一致性**：[spec_audit.py](research-ppt-skills/scripts/spec_audit.py) 新增全页禁用非学术/AI 味词扫描与大中图有效渲染 DPI / 拉伸形变核查；[validate_content.py](research-ppt-skills/scripts/validate_content.py) 新增校徽/底图资源预检；统一 `notes_docx.py` 与 `verify_delivery.py` 的口播去标点时长统计口径；`tests/smoke_test.py` 全覆盖端到端自动验证。
- **仓库结构整理**：完善 `.gitignore`（自动屏蔽各目录运行产物与预览输出），重构根目录 `README.md` 与 `research-ppt-skills/README.md` 与中文硕博答辩实战规范。

## 2.0（2026-11-10）

**通用**
- 去掉 Hermes 专属写法：`~/.venvs/ppt`、`~/.hermes/skills/...`、`~/Documents/Hermes成果`、`clarify` / `write_file` / `web_extract` / `MEDIA:` 等全部改成 `$PY` / `$S` / 通用描述；两份 SKILL.md 开头新增「运行约定」，说明提问、看图、生图通道、交付文件在不同 agent 下怎么做，以及配套技能缺失时的手工做法。
- frontmatter 规范成 `name / description / license / metadata`，description 写清触发场景与分流。
- 两个技能各补一份 `INSTALL.md`（原 README 引用但缺失）。
- **正文默认 18 pt**，已写进代码，不需要额外设置。

**research-ppt-skill**
- SKILL.md 从 605 行 / 159 KB 压到 188 行 / 19 KB；原正文**无删减**迁入 9 份新 references（scenarios、intake-outline、visuals-rules、build-verify-deliver、page-writing、visual-rules、pitfalls、qa-checklist、templates-video-styles），主文件只留骨架、硬规则和“什么时候读哪份”的索引。
- `info_style.py` 新增 `FONT_TIERS`：默认 18 档（正文 18 / 小标题 20 / 说明 16 / 图注 14），`PPT_FONT_TIER=20|21|22|legacy` 换档。时间轴阶段框高度随字号自适应。
- `note(tone="red")` 与 `callout` 不再画红框浅红底（规则早已否掉，代码没跟上），改为浅蓝底细边框 + 红色关键词。
- 补上缺失的 `scripts/add_footer.py`、README 预览图 `docs/`；示例里引用了却从未发布的 4 张流程示意图（`p21–p24.jpg`）改成留空图位，不本机自绘。
- 配图规则改为：GPT 图没拿到就留空图位并在交付回复里列出，流程 / 结构 / 机理示意图本机一律不画。
- 两份示例按 18 档调整措辞与组件：生成日志与 lint 都是 0 错误 0 警告；去掉已停用的 `head_style: "bar"` 与红框强调。
- 修正文档矛盾：自定义模板文档里的“左端竖条”、代码注释推荐红框、踩坑表两行粘连。

**dachuang-ppt**
- `lib.py` 新增字号阶梯 `FS`（12 / 14 / 18 / 19 / 20 / 21 / 26 / 72）；`bullets()` 默认按规则出 ➤ 蓝箭头、1.40 行距、0.30 in 悬挂缩进，支持 `{"label", "text"}` 标签自动大一号。
- `deck-starter` 拷到任意目录都能跑（`DACHUANG_SKILL_DIR` 或常见技能目录自动找模板）；结束页按规则整块重绘，封面单位行删掉重画；页面按 18 pt 重排。
- 默认模板里残留的原项目人名、项目名、单位年份清成占位。
- 写死原项目文字、无法运行的 `build2.py` / `tpluse.py` / `shrink.py` 移到 `examples/project-reference/`，与通用脚本分开。

### 已知限制
- `research-ppt-skill` 的两份示例早于 `spec_audit`，仍有图片尺寸下限、栏首写法等不合规项（原版即如此，本次未整体返工）。它们只当写法参考，新稿以 `page-types.json` 和 `spec_audit` 为准。
- 渲染以 LibreOffice 为准，字体回退时断行与 PowerPoint 略有差别。
