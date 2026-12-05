# 安装与跨平台指南（通用任何支持 SKILL.md 的 Agent 客户端）

本技能严格遵循开放 **`SKILL.md`** 规范，不依赖任何特定客户端的私有接口，可在 **Windows / macOS / Linux** 及各类桌面或 CLI Agent（如 Claude Code、Codex、Antigravity、Workbuddy、DeepSeekHarness、Trae、OpenCode 等）下运行。

## 方式一：一键脚本安装（推荐）

在仓库根目录执行（纯标准库脚本，零前置包依赖）：

```bash
# Windows (PowerPoint/终端) 与 macOS / Linux 通用：
python install.py
```

脚本会自动完成：① 创建 `.venv` 并安装 `requirements.txt` 依赖；② 探测本机常见 Agent 技能目录并将 `research-ppt-skills/` 拷贝进去；③ 运行 `ppt.py doctor` 输出自检报告。

如果您的 Agent 使用自定义技能目录（例如 Workbuddy、DeepSeekHarness 等），显式传入 `--target`：

```bash
python install.py --target /你的客户端/skills目录
```

如果您的客户端只支持**上传压缩包 `.zip` 导入技能**，先执行打包命令生成 `dist/research-ppt-skills.zip`，再拖入客户端上传即可：

```bash
python install.py --pack-zip
```

## 方式二：手工拷贝与命令行配置

1. 将 `research-ppt-skills/` 整个目录放入您所用软件的技能目录（或将项目根目录拷至本地直接运行）。
2. 创建 Python 3.10+ 虚拟环境并安装核心依赖：

```bash
python -m venv .venv
# macOS / Linux:
.venv/bin/pip install -r requirements.txt
# Windows PowerPointShell / CMD:
.venv\Scripts\pip.exe install -r requirements.txt
```

3. 运行自检确认环境就绪：

```bash
# macOS / Linux: .venv/bin/python   |   Windows: .venv\Scripts\python.exe
$PY research-ppt-skills/scripts/ppt.py doctor
```

## 渲染器与降级运行机制

- **完整预览模式**：Windows 上优先自动调用本机已安装的 Microsoft PowerPoint COM 导出 PDF/PNG；macOS / Linux（以及未安装 Office 的 Windows）自动调用 **LibreOffice**（`soffice` 在 PATH 内或默认安装目录 `/Applications/LibreOffice.app`、`C:\Program Files\LibreOffice\program\soffice.exe`）。
- **无渲染器降级模式（零阻塞）**：如果普通用户电脑上暂时没有安装 LibreOffice 或 PowerPoint，`ppt.py deliver`（或显式传入 `--skip-render`）会自动跳过 PDF 与 PNG 预览图导出，**继续完成结构校验、原生 `.pptx` 编译、上下标转换、`--strict` 质检和 Word 讲稿生成**，并提醒用户在本地 PowerPoint / WPS 中打开复核一次断行即可。
- **字体**：版式按「微软雅黑 + Arial」设定；Linux/macOS LibreOffice 渲染时会回退至思源黑体 / 苹方，最终版面以 PowerPoint 打开为准。
