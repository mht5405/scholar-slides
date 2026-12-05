#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unified CLI orchestrator for the upgraded graduate-research PPT skill.

Replaces manual multi-step shell sequences with deterministic subcommands:
    ppt.py doctor    [--json]
    ppt.py style     <ref1.png> [ref2.png ...] --outdir <dir> [--name ...]
    ppt.py split-fig <fig.png> --outdir <dir> [--cols 3 | --auto] [--repack 2x2]
    ppt.py validate  <content.json> [--json] [--strict]
    ppt.py build    <content.json> --output <out.pptx> [options]
    ppt.py check    <content.json> <deck.pptx> [--name ...] [--baseline ...] [--strict]
    ppt.py render   <deck.pptx> --outdir <dir> [--slides ...] [--width 1600]
    ppt.py deliver  <content.json> --outdir <dir> [options]
    ppt.py ingest   <paper.pdf> --outdir <dir> [options]

Scenario presets automatically supply sane defaults (theme, font tier, speaking rate)
while keeping explicit CLI flags highest priority.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent

SCENARIO_PRESETS = {
    'lab-meeting':       {'theme': 'blue',     'font_tier': '18', 'rate': 250, 'label': '组会进展汇报'},
    'paper-reading':     {'theme': 'academic', 'font_tier': '18', 'rate': 245, 'label': '文献精读汇报'},
    'thesis-defense':    {'theme': 'blue',     'font_tier': '18', 'rate': 235, 'label': '开题/中期/毕业答辩'},
    'competition-pitch': {'theme': 'bank',     'font_tier': '18', 'rate': 255, 'label': '竞赛/项目路演'},
    'academic-talk':     {'theme': 'academic', 'font_tier': '20', 'rate': 230, 'label': '学术会议报告'},
}


def _detect_renderer() -> tuple[str | None, str | None]:
    """Return (kind, path_or_note) for available slide renderer without raising."""
    import platform

    sys_name = platform.system()
    if sys_name == 'Windows':
        try:
            import win32com.client  # noqa: F401
            return 'powerpoint', 'win32com PowerPoint.Application'
        except Exception:
            pass
    office = shutil.which('soffice') or shutil.which('libreoffice')
    if not office:
        for cand in ('/Applications/LibreOffice.app/Contents/MacOS/soffice',
                     r'C:\Program Files\LibreOffice\program\soffice.exe',
                     r'C:\Program Files (x86)\LibreOffice\program\soffice.exe'):
            if Path(cand).exists():
                office = cand
                break
    if office:
        return 'libreoffice', office
    return None, None


def cmd_doctor(args: argparse.Namespace) -> int:
    """Inspect Python environment, dependencies, renderer, and CJK font readiness."""
    import importlib
    import platform

    req_pkgs = [
        ('python-pptx', 'pptx'),
        ('python-docx', 'docx'),
        ('lxml', 'lxml'),
        ('Pillow', 'PIL'),
        ('PyMuPDF', 'pymupdf'),
        ('numpy', 'numpy'),
        ('matplotlib', 'matplotlib'),
    ]
    opt_pkgs = [('jieba', 'jieba')]
    missing_req, installed = [], {}
    for disp, mod in req_pkgs:
        try:
            importlib.import_module(mod)
            installed[disp] = True
        except Exception:
            installed[disp] = False
            missing_req.append(disp)
    opt_status = {}
    for disp, mod in opt_pkgs:
        try:
            importlib.import_module(mod)
            opt_status[disp] = True
        except Exception:
            opt_status[disp] = False

    r_kind, r_path = _detect_renderer()
    py_ok = sys.version_info >= (3, 10)
    fonts_note = '微软雅黑 + Arial（Windows 原生）' if platform.system() == 'Windows' else 'system fontconfig / LibreOffice fallback'
    fc = shutil.which('fc-list')
    if fc and platform.system() != 'Windows':
        probe = subprocess.run([fc, ':lang=zh', 'family'], capture_output=True, text=True, timeout=10)
        fams = [x.strip() for x in probe.stdout.splitlines() if x.strip()][:5]
        fonts_note = ', '.join(fams) if fams else '未检测到中文字体（建议安装 Noto Sans CJK / 苹方）'

    ok = py_ok and not missing_req
    rep = {
        'ok': ok,
        'platform': platform.system(),
        'python': f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}',
        'executable': sys.executable,
        'packages': installed,
        'optional': opt_status,
        'missing_required': missing_req,
        'renderer': {'kind': r_kind, 'path': r_path},
        'cjk_fonts': fonts_note,
        'fallback_ready': ok and r_kind is None,
    }
    if getattr(args, 'as_json', False):
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    print('=== Research PPT Skills 环境自检 (doctor) ===')
    print(f'  系统 / Python: {rep["platform"]} | Python {rep["python"]} ({sys.executable})')
    print(f'  核心依赖 ({len(req_pkgs) - len(missing_req)}/{len(req_pkgs)}): ' +
          (', '.join(f'{k}:OK' if v else f'{k}:MISSING' for k, v in installed.items())))
    print(f'  可选依赖: ' + ', '.join(f'{k}:{"OK" if v else "未装"}' for k, v in opt_status.items()))
    if r_kind:
        print(f'  渲染器: {r_kind} ({r_path})')
    else:
        print('  [WARN] 未检测到 LibreOffice 或 PowerPoint COM（deliver 将自动降级跳过 PDF/PNG 预览，仍可生成可编辑 PPTX 与 Word 讲稿）')
    print(f'  中文字体探测: {fonts_note}')
    if missing_req:
        print(f'\n[FAIL] 缺少核心依赖: {", ".join(missing_req)}')
        print(f'修复命令: "{sys.executable}" -m pip install ' + ' '.join(missing_req))
        return 1
    if not py_ok:
        print(f'\n[FAIL] Python 版本过低（需 >= 3.10，当前 {rep["python"]}）')
        return 1
    print('\n全部核心依赖就绪！')
    return 0


def _run(cmd: list[str], env: dict[str, str] | None = None, check: bool = True,
         cwd: Path | None = None, quiet: bool = False) -> int:
    if not quiet:
        print(f'$ {" ".join(str(c) for c in cmd)}', file=sys.stderr)
    proc = subprocess.run([str(c) for c in cmd], env=env, cwd=str(cwd) if cwd else None)
    if check and proc.returncode != 0:
        raise SystemExit(proc.returncode)
    return proc.returncode


def _resolve_runtime_env(content_path: Path, theme: str | None, font_tier: str | None,
                         scenario: str | None, theme_file: Path | None = None) -> tuple[dict[str, str], dict]:
    data = json.loads(content_path.read_text(encoding='utf-8-sig'))
    meta = data.get('meta') or {}
    sc = scenario or meta.get('scenario')
    preset = SCENARIO_PRESETS.get(sc, {})
    final_theme = theme or meta.get('theme') or preset.get('theme') or os.environ.get('PPT_THEME') or 'blue'
    final_tier = str(font_tier or meta.get('font_tier') or preset.get('font_tier') or os.environ.get('PPT_FONT_TIER') or '18')
    env = dict(os.environ)
    env['PPT_THEME'] = str(final_theme)
    env['PPT_FONT_TIER'] = final_tier
    tf = theme_file or (Path(meta['custom_theme_file']) if meta.get('custom_theme_file') else None)
    if tf:
        resolved_tf = tf if tf.is_absolute() else (content_path.parent / tf).resolve()
        env['PPT_THEME_FILE'] = str(resolved_tf)
    else:
        resolved_tf = None
    return env, {'scenario': sc, 'theme': final_theme, 'theme_file': str(resolved_tf) if resolved_tf else None,
                 'font_tier': final_tier, 'meta': meta, 'data': data}


def _apply_markdown_notes(pptx_path: Path, notes_md: Path) -> None:
    """Apply notes from a markdown file structured with `## 第 N 页` / `## Slide N` headings."""
    import re
    from pptx import Presentation

    text = notes_md.read_text(encoding='utf-8')
    chunks = re.split(r'(?m)^##\s+.*$', text)
    bodies = [c.strip() for c in chunks[1:]]
    prs = Presentation(str(pptx_path))
    if len(bodies) != len(prs.slides):
        raise SystemExit(f'Markdown 讲稿分段数 ({len(bodies)}) 与幻灯片页数 ({len(prs.slides)}) 不一致，请检查二级标题数量。')
    for slide, body in zip(prs.slides, bodies):
        tf = slide.notes_slide.notes_text_frame
        tf.clear()
        tf.text = body
    prs.save(str(pptx_path))
    total = sum(len(re.sub(r'\s+', '', b)) for b in bodies)
    print(f'notes applied from {notes_md.name}: {len(bodies)} pages, {total} 字')


def cmd_validate(args: argparse.Namespace) -> int:
    cmd = [sys.executable, SCRIPT_DIR / 'validate_content.py', args.content]
    if args.as_json:
        cmd.append('--json')
    if args.strict:
        cmd.append('--strict')
    return _run(cmd, check=False)


def cmd_build(args: argparse.Namespace) -> int:
    content = args.content.resolve()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    env, info = _resolve_runtime_env(content, args.theme, args.font_tier, args.scenario, getattr(args, 'theme_file', None))
    theme_tag = info['theme_file'] or info['theme']
    print(f'[ppt build] scenario={info["scenario"] or "default"} theme={theme_tag} font_tier={info["font_tier"]}')

    # 1. Schema validation
    if not args.skip_validate:
        _run([sys.executable, SCRIPT_DIR / 'validate_content.py', content], env=env)

    # 2. Prep figures (missing files -> placeholder slots)
    ready_json = output.parent / f'{content.stem}.ready.json'
    _run([sys.executable, SCRIPT_DIR / 'prep_figs.py', content, ready_json], env=env)

    # 3. Compile native PPTX
    _run([sys.executable, SCRIPT_DIR / 'dense_deck.py', '--content', ready_json, '--output', output], env=env)
    _run([sys.executable, SCRIPT_DIR / 'fix_subscripts.py', output], env=env)

    # 4. Optional paper cover (CLI flags override meta.paper_cover)
    pc = dict(info['meta'].get('paper_cover') or {})
    if args.paper_cover_pdf:
        pc['pdf'] = str(args.paper_cover_pdf)
    if args.paper_cover_image:
        pc['image'] = str(args.paper_cover_image)
    if pc.get('pdf') or pc.get('image'):
        pdf_arg = pc.get('pdf') or pc.get('image')
        p_pdf = Path(pdf_arg)
        if not p_pdf.is_absolute():
            p_pdf = (content.parent / p_pdf).resolve()
        cover_cmd = [sys.executable, SCRIPT_DIR / 'paper_cover.py', p_pdf, output]
        if pc.get('image'):
            p_img = Path(pc['image'])
            if not p_img.is_absolute():
                p_img = (content.parent / p_img).resolve()
            cover_cmd += ['--image', p_img]
        for flag, key in (('--title', 'title'), ('--subtitle', 'subtitle'), ('--meta', 'meta'),
                          ('--tagline', 'tagline'), ('--date', 'date'), ('--panel-title', 'panel_title')):
            val = getattr(args, f'cover_{key}', None) or pc.get(key)
            if val:
                cover_cmd += [flag, str(val)]
        _run(cover_cmd, env=env)

    # 5. Optional logo / footer post-processing
    if args.logo:
        _run([sys.executable, SCRIPT_DIR / 'add_cover_logo.py', output, args.logo.resolve()], env=env)
    footer_text = args.footer or info['meta'].get('footer_text')
    if footer_text:
        _run([sys.executable, SCRIPT_DIR / 'add_footer.py', output, footer_text], env=env)

    # 6. Optional external notes source (script_content.py or markdown)
    if args.notes:
        notes_path = args.notes.resolve()
        if notes_path.suffix.lower() == '.md':
            _apply_markdown_notes(output, notes_path)
        else:
            _run([sys.executable, SCRIPT_DIR / 'apply_notes.py', output], env=env, cwd=notes_path.parent)

    print(f'[ppt build] OK -> {output}')
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    rc_lint = _run([sys.executable, SCRIPT_DIR / 'lint.py', '--input', args.pptx.resolve()], check=False)
    audit_cmd = [sys.executable, SCRIPT_DIR / 'spec_audit.py', args.content.resolve(), args.pptx.resolve(), args.name]
    if args.baseline:
        audit_cmd += ['--baseline', args.baseline.resolve()]
    if args.as_json:
        audit_cmd.append('--json')
    if args.strict:
        audit_cmd.append('--strict')
    rc_audit = _run(audit_cmd, check=False)
    if args.strict and (rc_lint != 0 or rc_audit != 0):
        return 1
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    cmd = [sys.executable, SCRIPT_DIR / 'render.py', '--input', args.pptx.resolve(),
           '--directory', args.outdir.resolve(), '--width', str(args.width), '--engine', args.engine]
    if args.slides:
        cmd += ['--slides', *[str(s) for s in args.slides]]
    return _run(cmd, check=False)


def cmd_deliver(args: argparse.Namespace) -> int:
    content = args.content.resolve()
    outdir = args.outdir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    stem = args.name or content.stem
    pptx_out = outdir / f'{stem}.pptx'

    # 1. Build
    build_ns = argparse.Namespace(
        content=content,
        output=pptx_out,
        theme=args.theme,
        theme_file=getattr(args, 'theme_file', None),
        font_tier=args.font_tier,
        scenario=args.scenario,
        paper_cover_pdf=args.paper_cover_pdf,
        paper_cover_image=args.paper_cover_image,
        cover_title=None, cover_subtitle=None, cover_meta=None,
        cover_tagline=None, cover_date=None, cover_panel_title=None,
        logo=args.logo,
        footer=args.footer,
        notes=args.notes,
        skip_validate=args.skip_validate,
    )
    cmd_build(build_ns)

    # 2. Check (lint + spec_audit)
    check_ns = argparse.Namespace(
        content=content, pptx=pptx_out, name=stem,
        baseline=args.baseline, as_json=False, strict=args.strict,
    )
    rc_check = cmd_check(check_ns)
    if args.strict and rc_check != 0:
        return rc_check

    # 3. Render -> PNGs + PDF (or graceful fallback when renderer absent / --skip-render)
    render_dir = outdir / 'render'
    pdf_out = outdir / f'{stem}.pdf'
    r_kind, _ = _detect_renderer()
    rendered = False
    if getattr(args, 'skip_render', False) or r_kind is None:
        why = '指定了 --skip-render' if getattr(args, 'skip_render', False) else '未检测到 LibreOffice / PowerPoint'
        print(f'[ppt deliver] {why}，自动降级跳过 PDF 与预览图渲染，继续执行质检与 Word 讲稿交付')
    else:
        rc_render = _run([sys.executable, SCRIPT_DIR / 'render.py', '--input', pptx_out,
                          '--directory', render_dir, '--width', str(args.width)], check=False)
        if rc_render != 0:
            return rc_render
        pdf_src = render_dir / f'{stem}.pdf'
        if pdf_src.exists():
            shutil.copy2(pdf_src, pdf_out)
            rendered = True

    # 4. Export Word speaker notes if slides have notes
    from pptx import Presentation
    prs = Presentation(str(pptx_out))
    has_notes = any(s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip() for s in prs.slides)
    docx_out = outdir / f'讲稿-{stem}.docx'
    if has_notes:
        _run([sys.executable, SCRIPT_DIR / 'notes_docx.py', '--input', pptx_out,
              '--output', docx_out, '--rate', str(args.rate)])
    else:
        docx_out = None
        print('[ppt deliver] 备注为空，跳过 Word 讲稿导出（补齐 notes 或传入 --notes 后重跑）')

    # 5. Delivery verification (supports headless PPTX+DOCX check when PDF rendering is skipped)
    ver_cmd = [sys.executable, SCRIPT_DIR / 'verify_delivery.py', '--pptx', pptx_out,
               '--rate', str(args.rate)]
    if rendered and pdf_out.exists():
        ver_cmd += ['--pdf', pdf_out]
    if docx_out and docx_out.exists():
        ver_cmd += ['--docx', docx_out]
    else:
        ver_cmd += ['--min-note-chars', '0']
    rc_ver = _run(ver_cmd, check=False)
    if args.strict and rc_ver != 0:
        return rc_ver

    print('\n=== 交付产物汇总 ===')
    for f in (pptx_out, pdf_out if rendered else None, docx_out):
        if f and f.exists():
            print(f'  - {f}')
    if rendered and (render_dir / 'contact-sheet.png').exists():
        print(f'  - 逐页渲染预览：{render_dir / "contact-sheet.png"}')
    else:
        print('  - 提示：本次跳过渲染预览，请用 PowerPoint 或 WPS 打开 .pptx 终审排版与断行。')
    return 0


def cmd_style(args: argparse.Namespace) -> int:
    cmd = [sys.executable, SCRIPT_DIR / 'extract_style.py', *[p.resolve() for p in args.images],
           '--outdir', args.outdir.resolve(), '--name', args.name]
    if args.keep_red_markup:
        cmd.append('--keep-red-markup')
    return _run(cmd, check=False)


def cmd_split_fig(args: argparse.Namespace) -> int:
    cmd = [sys.executable, SCRIPT_DIR / 'split_fig.py', args.image.resolve(),
           '--outdir', args.outdir.resolve(), '--gap', str(args.gap)]
    if args.cols:
        cmd += ['--cols', str(args.cols)]
    if args.rows:
        cmd += ['--rows', str(args.rows)]
    if args.auto:
        cmd.append('--auto')
    if args.repack:
        cmd += ['--repack', args.repack]
    if args.as_json:
        cmd.append('--json')
    return _run(cmd, check=False)


def cmd_ingest(args: argparse.Namespace) -> int:
    cmd = [sys.executable, SCRIPT_DIR / 'paper_ingest.py', args.pdf.resolve(),
           '--outdir', args.outdir.resolve(), '--lang', args.lang, '--dpi', str(args.dpi)]
    if args.no_split_panels:
        cmd.append('--no-split-panels')
    if args.pages:
        cmd += ['--pages', args.pages]
    return _run(cmd, check=False)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog='ppt.py', description='研究生科研全场景 PPT 统一编排 CLI')
    sub = ap.add_subparsers(dest='command', required=True)

    p_val = sub.add_parser('validate', help='编译前校验 content.json 结构与组件合法性')
    p_val.add_argument('content', type=Path)
    p_val.add_argument('--json', action='store_true', dest='as_json')
    p_val.add_argument('--strict', action='store_true')
    p_val.set_defaults(func=cmd_validate)

    p_bld = sub.add_parser('build', help='按标准构建顺序生成原生 PPTX')
    p_bld.add_argument('content', type=Path)
    p_bld.add_argument('--output', '-o', type=Path, required=True)
    p_bld.add_argument('--theme', default=None)
    p_bld.add_argument('--theme-file', type=Path, default=None, help='自定义主题 JSON（由 ppt.py style 生成）')
    p_bld.add_argument('--font-tier', default=None)
    p_bld.add_argument('--scenario', choices=sorted(SCENARIO_PRESETS), default=None)
    p_bld.add_argument('--paper-cover-pdf', type=Path, default=None)
    p_bld.add_argument('--paper-cover-image', type=Path, default=None)
    p_bld.add_argument('--cover-title', default=None)
    p_bld.add_argument('--cover-subtitle', default=None)
    p_bld.add_argument('--cover-meta', default=None)
    p_bld.add_argument('--cover-tagline', default=None)
    p_bld.add_argument('--cover-date', default=None)
    p_bld.add_argument('--cover-panel-title', default=None)
    p_bld.add_argument('--logo', type=Path, default=None)
    p_bld.add_argument('--footer', default=None)
    p_bld.add_argument('--notes', type=Path, default=None, help='script_content.py 或 Markdown 讲稿路径')
    p_bld.add_argument('--skip-validate', action='store_true')
    p_bld.set_defaults(func=cmd_build)

    p_chk = sub.add_parser('check', help='联合运行 lint.py 与 spec_audit.py')
    p_chk.add_argument('content', type=Path)
    p_chk.add_argument('pptx', type=Path)
    p_chk.add_argument('--name', default='稿件')
    p_chk.add_argument('--baseline', type=Path, default=None)
    p_chk.add_argument('--json', action='store_true', dest='as_json')
    p_chk.add_argument('--strict', action='store_true')
    p_chk.set_defaults(func=cmd_check)

    p_ren = sub.add_parser('render', help='导出 PDF、逐页 PNG 与 contact-sheet 预览')
    p_ren.add_argument('pptx', type=Path)
    p_ren.add_argument('--outdir', '-o', type=Path, required=True)
    p_ren.add_argument('--slides', type=int, nargs='+')
    p_ren.add_argument('--width', type=int, default=1600)
    p_ren.add_argument('--engine', choices=['auto', 'powerpoint', 'libreoffice'], default='auto')
    p_ren.set_defaults(func=cmd_render)

    p_del = sub.add_parser('deliver', help='一键完成 build -> check -> render -> notes_docx -> verify_delivery')
    p_del.add_argument('content', type=Path)
    p_del.add_argument('--outdir', '-o', type=Path, required=True)
    p_del.add_argument('--name', default=None)
    p_del.add_argument('--theme', default=None)
    p_del.add_argument('--theme-file', type=Path, default=None, help='自定义主题 JSON（由 ppt.py style 生成）')
    p_del.add_argument('--font-tier', default=None)
    p_del.add_argument('--scenario', choices=sorted(SCENARIO_PRESETS), default=None)
    p_del.add_argument('--paper-cover-pdf', type=Path, default=None)
    p_del.add_argument('--paper-cover-image', type=Path, default=None)
    p_del.add_argument('--logo', type=Path, default=None)
    p_del.add_argument('--footer', default=None)
    p_del.add_argument('--notes', type=Path, default=None)
    p_del.add_argument('--baseline', type=Path, default=None)
    p_del.add_argument('--rate', type=int, default=240)
    p_del.add_argument('--width', type=int, default=1600)
    p_del.add_argument('--skip-validate', action='store_true')
    p_del.add_argument('--skip-render', action='store_true', help='跳过 PDF/PNG 渲染，仅交付 PPTX 与 Word 讲稿')
    p_del.add_argument('--strict', action='store_true')
    p_del.set_defaults(func=cmd_deliver)

    p_doc = sub.add_parser('doctor', help='检查 Python 版本、核心依赖包、渲染器与中文字体就绪状态')
    p_doc.add_argument('--json', action='store_true', dest='as_json')
    p_doc.set_defaults(func=cmd_doctor)

    p_ing = sub.add_parser('ingest', help='自动解析中/英文论文 PDF、抽取高清原图与多面板切图、生成 paper_brief.json')
    p_ing.add_argument('pdf', type=Path)
    p_ing.add_argument('--outdir', '-o', type=Path, required=True)
    p_ing.add_argument('--lang', choices=['auto', 'zh', 'en'], default='auto')
    p_ing.add_argument('--dpi', type=int, default=260)
    p_ing.add_argument('--no-split-panels', action='store_true')
    p_ing.add_argument('--pages', default=None, help='限制处理页码范围，如 1-12')
    p_ing.set_defaults(func=cmd_ingest)

    p_sty = sub.add_parser('style', help='从用户上传的 2-3 张参考 PPT 截图提取自定义主题与风格档案')
    p_sty.add_argument('images', type=Path, nargs='+')
    p_sty.add_argument('--outdir', '-o', type=Path, required=True)
    p_sty.add_argument('--name', default='自定义模板风格')
    p_sty.add_argument('--keep-red-markup', action='store_true')
    p_sty.set_defaults(func=cmd_style)

    p_sf = sub.add_parser('split-fig', help='按二维留白自动拆分多面板大图，并可选重排为 2x2 / 3x2 网格')
    p_sf.add_argument('image', type=Path)
    p_sf.add_argument('--outdir', '-o', type=Path, required=True)
    p_sf.add_argument('--cols', type=int, default=None)
    p_sf.add_argument('--rows', type=int, default=None)
    p_sf.add_argument('--auto', action='store_true')
    p_sf.add_argument('--repack', default=None, help='重排格式，如 2x2 或 3x2')
    p_sf.add_argument('--gap', type=int, default=20)
    p_sf.add_argument('--json', action='store_true', dest='as_json')
    p_sf.set_defaults(func=cmd_split_fig)

    return ap


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
