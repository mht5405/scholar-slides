#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Research PPT Skills 跨平台一键安装与打包工具（零第三方依赖，Windows / macOS / Linux 通用）。

用法示例：
    # 1. 一键创建 .venv、安装依赖、自动探测并同步到本机 Agent 技能目录，并跑通 doctor 自检
    python install.py

    # 2. 指定任意 Agent 软件的技能目录（适用于 Workbuddy / DeepSeekHarness / Trae / 自定义客户端）
    python install.py --target /path/to/agent/skills

    # 3. 打包标准可拖拽上传的 .zip 技能包（用于桌面端/网页端直接上传导入）
    python install.py --pack-zip
"""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
SKILL_SRC = REPO_ROOT / 'research-ppt-skills'
REQ_FILE = REPO_ROOT / 'requirements.txt'
IGNORE_NAMES = {'__pycache__', '.DS_Store', '.pytest_cache'}
IGNORE_SUFFIXES = {'.pyc', '.pyo'}


def _venv_python(venv_dir: Path) -> Path:
    if platform.system() == 'Windows':
        return venv_dir / 'Scripts' / 'python.exe'
    return venv_dir / 'bin' / 'python'


def _ensure_venv_and_deps(venv_dir: Path, *, use_venv: bool, with_jieba: bool, skip_deps: bool) -> Path:
    py = Path(sys.executable)
    if use_venv:
        vpy = _venv_python(venv_dir)
        if not vpy.exists():
            print(f'[install] 创建虚拟环境: {venv_dir}')
            subprocess.check_call([sys.executable, '-m', 'venv', str(venv_dir)])
        py = vpy

    if not skip_deps and REQ_FILE.exists():
        print(f'[install] 安装依赖 ({REQ_FILE.name})...')
        subprocess.check_call([str(py), '-m', 'pip', 'install', '-r', str(REQ_FILE)])
        if with_jieba:
            subprocess.check_call([str(py), '-m', 'pip', 'install', 'jieba'])
    return py


def _detect_agent_skill_roots() -> list[Path]:
    home = Path.home()
    candidates = [
        home / '.claude' / 'skills',
        home / '.codex' / 'skills',
        home / '.gemini' / 'config' / 'skills',
        home / '.agents' / 'skills',
        home / '.workbuddy' / 'skills',
        home / '.hermes' / 'skills',
    ]
    found = [c for c in candidates if c.exists()]
    if not found:
        return [home / '.claude' / 'skills']
    return found


def _copy_skill(dst_parent: Path) -> Path:
    dst = dst_parent / 'research-ppt-skills'
    dst_parent.mkdir(parents=True, exist_ok=True)
    for root, dirs, files in os.walk(SKILL_SRC):
        dirs[:] = [d for d in dirs if d not in IGNORE_NAMES]
        rel = Path(root).relative_to(SKILL_SRC)
        out_dir = dst / rel
        out_dir.mkdir(parents=True, exist_ok=True)
        for fname in files:
            if fname in IGNORE_NAMES or Path(fname).suffix in IGNORE_SUFFIXES:
                continue
            shutil.copy2(Path(root) / fname, out_dir / fname)
    print(f'[install] 已安装技能包 -> {dst}')
    return dst


def pack_zip(out_zip: Path) -> Path:
    out_zip = out_zip.resolve()
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(out_zip, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(SKILL_SRC):
            dirs[:] = sorted(d for d in dirs if d not in IGNORE_NAMES)
            for fname in sorted(files):
                if fname in IGNORE_NAMES or Path(fname).suffix in IGNORE_SUFFIXES:
                    continue
                fpath = Path(root) / fname
                arc = Path('research-ppt-skills') / fpath.relative_to(SKILL_SRC)
                zf.write(fpath, arc.as_posix())
                count += 1
    print(f'[pack-zip] 已打包 {count} 个文件 -> {out_zip} ({out_zip.stat().st_size / 1024:.0f} KB)')
    return out_zip


def main() -> int:
    ap = argparse.ArgumentParser(description='Research PPT Skills 跨平台一键安装与打包脚本')
    ap.add_argument('--target', action='append', type=Path, default=None,
                    help='自定义安装目标技能根目录（可多次传入，如 ~/.codex/skills）')
    ap.add_argument('--venv', type=Path, default=REPO_ROOT / '.venv', help='虚拟环境目录（默认 .venv）')
    ap.add_argument('--no-venv', action='store_true', help='直接安装到当前 Python 环境而不创建 .venv')
    ap.add_argument('--skip-deps', action='store_true', help='仅拷贝技能文件，跳过 pip 依赖安装')
    ap.add_argument('--with-jieba', action='store_true', help='额外安装可选依赖 jieba 提升断词审计精度')
    ap.add_argument('--pack-zip', nargs='?', const=str(REPO_ROOT / 'dist' / 'research-ppt-skills.zip'),
                    default=None, help='打包可直接上传至桌面端/网页端 Agent 的便携 .zip 技能包')
    args = ap.parse_args()

    if not SKILL_SRC.is_dir():
        raise SystemExit(f'未找到技能源目录：{SKILL_SRC}')

    if args.pack_zip:
        pack_zip(Path(args.pack_zip))
        if not args.target and args.skip_deps:
            return 0

    py = _ensure_venv_and_deps(
        args.venv, use_venv=not args.no_venv, with_jieba=args.with_jieba, skip_deps=args.skip_deps
    )

    targets = [t.expanduser().resolve() for t in args.target] if args.target else _detect_agent_skill_roots()
    installed_dirs = [_copy_skill(t) for t in targets]

    print('\n[install] 运行环境自检 (ppt.py doctor)...')
    doctor_script = (installed_dirs[0] if installed_dirs else SKILL_SRC) / 'scripts' / 'ppt.py'
    rc = subprocess.call([str(py), str(doctor_script), 'doctor'])
    print(f'\n安装完成！Python 解释器路径：$PY = {py}')
    return rc


if __name__ == '__main__':
    sys.exit(main())
