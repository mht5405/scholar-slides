#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""End-to-end smoke & regression test suite for research-ppt-skills v3.4.

Verifies:
1. Pure-local paper_ingest.py on a synthetic multi-page scientific PDF with real plots,
   captions, DOI, and a tall 2-panel figure requiring ink-gap band splitting.
2. Pre-build JSON Schema validator (both pass & intentional error detection).
3. Prompt filename collision protection in dense_deck.py.
4. Full `ppt.py deliver --strict` pipeline (validate -> prep_figs -> dense_deck -> paper_cover
   -> lint -> spec_audit --strict -> LibreOffice render on macOS -> notes_docx -> verify_delivery).
5. Verification that exported PDF actually embeds CJK fonts on macOS (no tofu squares).

Run with:
    .venv/bin/python tests/smoke_test.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / 'research-ppt-skills' / 'scripts'
PPT_CLI = SCRIPTS_DIR / 'ppt.py'


def _make_sample_paper_pdf(pdf_path: Path, work_dir: Path) -> None:
    """Create a realistic 2-page English ecology/watershed paper PDF with embedded figures."""
    fig1_png = work_dir / 'src_fig1.png'
    fig2_png = work_dir / 'src_fig2.png'

    # Wide single-panel figure (1.8:1)
    fig, ax = plt.subplots(figsize=(6.4, 3.5), dpi=160)
    x = [2015, 2017, 2019, 2021, 2023, 2025]
    ax.plot(x, [120, 132, 128, 145, 162, 178], marker='o', color='#073DA5', lw=2.2, label='Basin Runoff')
    ax.plot(x, [110, 114, 119, 121, 130, 136], marker='s', color='#DE1515', lw=2.0, label='Baseline')
    ax.set_title('Watershed Carbon & Runoff Response (2015-2025)')
    ax.set_xlabel('Year')
    ax.set_ylabel('Index')
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(fig1_png, dpi=160)
    plt.close(fig)

    # Tall 2-band multi-panel figure (aspect < 0.85) with clear horizontal white gap
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(4.5, 6.2), dpi=160, gridspec_kw={'hspace': 0.55})
    ax1.bar(['Forest', 'Wetland', 'Grass', 'Crop'], [82, 95, 61, 44], color='#183A6A')
    ax1.set_title('(a) Ecosystem Carbon Storage by Land Cover')
    ax1.set_ylabel('tC / ha')
    ax2.bar(['Forest', 'Wetland', 'Grass', 'Crop'], [14, 21, 9, 6], color='#3E73CB')
    ax2.set_title('(b) Drought Resilience Gain (%)')
    ax2.set_ylabel('Gain (%)')
    fig.savefig(fig2_png, dpi=160, bbox_inches='tight')
    plt.close(fig)

    doc = pymupdf.open()
    # Page 1: Title, DOI, Abstract, Methods, Fig 1
    p1 = doc.new_page(width=595, height=842)
    p1.insert_text((50, 56), 'Watershed Ecological Resilience under Climate Extremes', fontsize=16)
    p1.insert_text((50, 78), 'Zhang et al. | Water Resources & Ecosystem Journal | DOI: 10.1038/s41558-026-0001-x', fontsize=9)
    p1.insert_text((50, 108), 'Abstract', fontsize=12)
    p1.insert_textbox(
        pymupdf.Rect(50, 116, 545, 220),
        'Climate variability alters watershed runoff, soil moisture, and ecosystem biodiversity across '
        'semi-arid basins. Using remote sensing NDVI series and basin-scale hydrological observations '
        'from 2015 to 2025, we quantify carbon storage and drought resilience across four land covers.',
        fontsize=10,
    )
    p1.insert_text((50, 232), '1. Introduction & Methods', fontsize=12)
    p1.insert_textbox(
        pymupdf.Rect(50, 240, 545, 310),
        'We compiled 11 years of watershed runoff, precipitation, evapotranspiration, and remote sensing '
        'indicators to evaluate coupled hydrological and ecological stability across sub-basins.',
        fontsize=10,
    )
    p1.insert_image(pymupdf.Rect(70, 330, 525, 575), filename=str(fig1_png))
    p1.insert_text((70, 595), 'Fig. 1. Temporal dynamics of basin runoff index compared against historical baseline.', fontsize=9.5)
    p1.insert_text((70, 625), 'Table 1. Summary of watershed hydrological and ecological variables across sub-basins.', fontsize=9.5)

    # Page 2: Tall multi-panel Fig 2 + Discussion
    p2 = doc.new_page(width=595, height=842)
    p2.insert_text((50, 52), '2. Results & Discussion', fontsize=12)
    p2.insert_image(pymupdf.Rect(110, 75, 485, 595), filename=str(fig2_png))
    p2.insert_text((70, 615), 'Fig. 2. Multi-panel comparison of (a) carbon storage and (b) drought resilience gain.', fontsize=9.5)
    p2.insert_textbox(
        pymupdf.Rect(50, 645, 545, 760),
        'Wetlands achieved the highest carbon storage (95 tC/ha) and drought resilience gain (21%). '
        'Future research should incorporate high-resolution groundwater coupling and socio-economic demand.',
        fontsize=10,
    )
    doc.save(str(pdf_path))
    doc.close()


def _run(cmd: list[str], expect_ok: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if expect_ok and proc.returncode != 0:
        print('FAILED CMD:', ' '.join(str(c) for c in cmd))
        print('STDOUT:\n', proc.stdout)
        print('STDERR:\n', proc.stderr)
        raise AssertionError(f'Command failed with rc={proc.returncode}')
    return proc


def test_validator_errors(work_dir: Path) -> None:
    bad_json = work_dir / 'bad.json'
    bad_json.write_text(json.dumps({
        'title': 'Bad Deck',
        'meta': {'theme': 'nonexistent_theme'},
        'slides': [{
            'title': '1.1 违规页',
            'layout': 'no_such_layout',
            'regions': {
                'main': {
                    'grid': [0, 30, 0, 12],
                    'items': [
                        {'type': 'stat', 'value': '99%'},
                        {'type': 'note', 'tone': 'red', 'text': '禁止红框'},
                    ],
                }
            },
        }],
    }, ensure_ascii=False), encoding='utf-8')
    proc = _run([sys.executable, PPT_CLI, 'validate', bad_json, '--json'], expect_ok=False)
    assert proc.returncode == 1, 'Expected validator to fail on invalid JSON'
    rep = json.loads(proc.stdout)
    codes = {d['code'] for d in rep['diagnostics']}
    for expected in ('UNKNOWN_THEME', 'UNKNOWN_LAYOUT', 'GRID_OUT_OF_RANGE', 'DISABLED_COMPONENT', 'FORBIDDEN_RED_BOX'):
        assert expected in codes, f'Missing expected error code {expected}, got {codes}'
    print('[PASS] test_validator_errors:', sorted(codes))


def test_screenshot_style_extraction(work_dir: Path) -> Path:
    """Create a synthetic forest-green reference slide screenshot with a red user markup circle,
    verify extract_style.py ignores the red markup pen and extracts forest green as primary."""
    from PIL import Image, ImageDraw
    ref_img = work_dir / 'ref_green_annotated.png'
    im = Image.new('RGB', (1280, 720), '#FFFFFF')
    d = ImageDraw.Draw(im)
    # Forest green header banner & card bands (#165B43)
    d.rectangle([0, 0, 1280, 96], fill='#165B43')
    d.rectangle([48, 130, 610, 178], fill='#165B43')
    d.rectangle([660, 130, 1232, 178], fill='#165B43')
    d.rectangle([48, 178, 610, 620], fill='#EEF6F2', outline='#8AB8A6', width=2)
    d.rectangle([660, 178, 1232, 620], fill='#FFFFFF', outline='#8AB8A6', width=2)
    # Bright red hand-drawn circle annotation by user ("I like this header!")
    d.ellipse([20, 8, 420, 104], outline='#FF0000', width=8)
    im.save(ref_img)

    style_dir = work_dir / 'custom_style'
    _run([sys.executable, PPT_CLI, 'style', ref_img, '--outdir', style_dir, '--name', '森林绿科研定制'])
    theme_json = style_dir / 'custom_theme.json'
    probe_png = style_dir / 'style_probe.png'
    assert theme_json.exists() and probe_png.exists()
    theme = json.loads(theme_json.read_text(encoding='utf-8'))
    # Primary hex must be greenish (G > R and G > B), proving red markup pen was ignored!
    r, g, b = int(theme['navy'][0:2], 16), int(theme['navy'][2:4], 16), int(theme['navy'][4:6], 16)
    assert g > r and g >= b, f'Expected greenish primary color, got #{theme["navy"]}'
    print(f'[PASS] test_screenshot_style_extraction: primary=#{theme["navy"]}, light=#{theme["light"]}')
    return theme_json


def test_typography_in_pptx(pptx_path: Path) -> None:
    """Assert every body shape has size >= 18pt, line_spacing == 1.5, Arial latin + 微软雅黑 ea,
    and every caption has size >= 14pt."""
    from pptx import Presentation
    from pptx.oxml.ns import qn

    prs = Presentation(str(pptx_path))
    checked_body = 0
    checked_caption = 0
    for idx, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if not getattr(sh, 'has_text_frame', False):
                continue
            if sh.name in ('方块要点', '说明文字', '说明框', '小节说明'):
                for p in sh.text_frame.paragraphs:
                    runs = [r for r in p.runs if r.text.strip() and r.text.strip() not in ('■', '●', '✓')]
                    if not runs:
                        continue
                    checked_body += 1
                    assert p.line_spacing == 1.5, f'Slide {idx} {sh.name} spacing={p.line_spacing} != 1.5'
                    for r in runs:
                        if r.font.size:
                            assert r.font.size.pt >= 18.0 - 0.01, f'Slide {idx} {sh.name} size={r.font.size.pt} < 18'
                        assert r.font.name == 'Arial', f'Slide {idx} {sh.name} latin font={r.font.name} != Arial'
                        rpr = r._r.find(qn('a:rPr'))
                        ea = rpr.find(qn('a:ea')) if rpr is not None else None
                        assert ea is not None and ea.get('typeface') == '微软雅黑', f'Slide {idx} {sh.name} missing 微软雅黑 a:ea'
            elif '图注' in sh.name or 'caption' in sh.name.lower():
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if r.text.strip() and r.font.size:
                            checked_caption += 1
                            assert r.font.size.pt >= 14.0 - 0.01, f'Slide {idx} {sh.name} caption={r.font.size.pt} < 14'
    assert checked_body >= 6, f'Expected >=6 body paragraphs checked, got {checked_body}'
    print(f'[PASS] test_typography_in_pptx: verified {checked_body} body paras (18pt/1.5x/Arial+微软雅黑) & {checked_caption} caption runs (>=14pt)')


def test_prompt_collision_and_full_pipeline(work_dir: Path, custom_theme_file: Path) -> Path:
    pdf_path = work_dir / 'sample_watershed_paper.pdf'
    _make_sample_paper_pdf(pdf_path, work_dir)

    # 1. Test paper_ingest
    ingest_dir = work_dir / 'ingest'
    _run([sys.executable, PPT_CLI, 'ingest', pdf_path, '--outdir', ingest_dir])
    brief = json.loads((ingest_dir / 'paper_brief.json').read_text(encoding='utf-8'))
    assert brief['language'] == 'en', f'Expected en, got {brief["language"]}'
    assert brief['discipline_archetype']['key'] == 'empirical-geo-env', f'Unexpected archetype: {brief["discipline_archetype"]}'
    assert brief['metadata']['doi'].startswith('10.1038/'), f'DOI missed: {brief["metadata"]}'
    assert len(brief['figures']) >= 2, f'Expected >=2 figures, got {len(brief["figures"])}'
    assert (ingest_dir / brief['cover_image']).exists()
    assert (ingest_dir / brief['figures_contact_sheet']).exists()
    fig2 = next((f for f in brief['figures'] if '2' in f['fig_id']), None)
    assert fig2 is not None and len(fig2['panel_bands']) >= 2, f'Expected Fig. 2 band split, got {fig2}'
    print(f'[PASS] test_paper_ingest: lang={brief["language"]}, archetype={brief["discipline_archetype"]["key"]}, '
          f'figs={len(brief["figures"])}, fig2_bands={len(fig2["panel_bands"])}')

    # 2. Build a strict spec-compliant 6-slide paper-reading deck + duplicate placeholder labels to test anti-collision
    fig1_rel = str((ingest_dir / brief['figures'][0]['file']).resolve())
    fig2_band1 = str((ingest_dir / fig2['panel_bands'][0]['file']).resolve())
    fig2_band2 = str((ingest_dir / fig2['panel_bands'][1]['file']).resolve())
    cover_img = str((ingest_dir / brief['cover_image']).resolve())

    content = {
        'title': '流域生态韧性文献精读汇报',
        'meta': {
            'scenario': 'paper-reading',
            'custom_theme_file': str(custom_theme_file.resolve()),
            'paper_cover': {
                'pdf': str(pdf_path.resolve()),
                'image': cover_img,
                'title': '极端气候下的流域生态韧性',
                'subtitle': '碳储量与干旱恢复力实证分析',
                'meta': 'Zhang et al. · Water Resources & Ecosystem Journal, 2026',
                'tagline': '流域水文响应\n多地类碳储对比\n干旱韧性机制',
                'date': '2026 年 12 月',
            },
        },
        'slides': [
            {
                'type': 'cover',
                'title': '极端气候下的流域生态韧性',
                'notes': '各位老师同学好，今天汇报一篇关于极端气候条件下流域水文响应与生态韧性的英文实证文献，重点拆解其观测口径与干旱恢复力结果。',
            },
            {
                'title': '1.1 论文概况与研究缺口',
                'layout': 'info_split',
                'lead': {'text': '既有流域研究常将水文径流与生态碳汇割裂评估，缺乏长序列耦合证据。', 'highlights': ['长序列耦合证据']},
                'regions': {
                    'left': {
                        'band': '论文核心信息与科学问题',
                        'items': [
                            {'type': 'markers', 'items': [
                                {'label': '研究对象', 'text': '半干旱流域 2015–2025 年径流与归一化植被指数（NDVI）序列'},
                                {'label': '核心缺口', 'text': '极端干旱冲击下不同地类碳储与恢复力的定量权衡尚不清晰'},
                                {'label': '研究框架', 'text': '基于遥感反演与水文站实测构建四地类对比框架'},
                            ]},
                        ],
                    },
                    'right': {
                        'band': '整篇研究框架示意',
                        'items': [
                            {'type': 'figure', 'label': 'framework_box', 'aspect': '16:10',
                             'prompt': '绘制流域水文观测与遥感碳储耦合框架图，标注输入数据、四地类分组与韧性评价。'},
                        ],
                    },
                },
                'summary': {'text': '本文通过十一年实测序列统一刻画径流波动与地类韧性差异。', 'highlights': ['十一年实测序列']},
                'notes': '这一页先给出论文的定位与缺口。文章基于 2015 至 2025 年半干旱流域的水文实测与 NDVI 遥感序列，回答极端干旱条件下不同土地覆盖类型在固碳与恢复力上的权衡问题。',
            },
            {
                'title': '2.1 流域径流十年变化趋势',
                'layout': 'info_big',
                'regions': {
                    'main': {
                        'items': [
                            {'type': 'figure', 'file': fig1_rel, 'role': 'big', 'caption': '原文 Fig. 1：2015–2025 年流域径流指数与历史基线对比'},
                        ],
                    },
                    'side': {
                        'items': [
                            {'type': 'section', 'head': '看到什么', 'items': [
                                '径流指数由 120 增至 178',
                                '较历史基线高出约 31%',
                            ]},
                            {'type': 'section', 'head': '说明什么', 'items': [
                                '流域水文波动呈现阶段放大',
                                '需进一步拆解下垫面调节作用',
                            ]},
                        ],
                    },
                },
                'summary': {'text': '流域径流指数十年间持续高于基线，呈现明显气候放大效应。', 'highlights': ['气候放大效应']},
                'notes': '图 1 展示了 2015 到 2025 年流域径流指数与历史基线的对比。可以看到径流指数从 120 攀升至 178，较基线高出约百分之三十一，说明气候变化显著放大了流域水文波动。',
            },
            {
                'title': '2.2 湿地与林地韧性表现最优',
                'layout': 'info_split_strip',
                'regions': {
                    'left': {
                        'band': '碳储量对比（原文 Fig. 2a）',
                        'items': [
                            {'type': 'figure', 'file': fig2_band1, 'caption': '原文 Fig. 2a：四地类碳储量（tC/ha）'},
                        ],
                    },
                    'right': {
                        'band': '干旱恢复力增益（原文 Fig. 2b）',
                        'items': [
                            {'type': 'figure', 'file': fig2_band2, 'caption': '原文 Fig. 2b：四地类干旱韧性增益（%）'},
                        ],
                    },
                    'bottom': {
                        'items': [
                            {'type': 'kv', 'items': [
                                ('最高碳储量', '湿地 95 tC/ha'),
                                ('最高干旱增益', '湿地 +21%'),
                                ('次优地类', '林地 82 tC/ha · +14%'),
                            ]},
                        ],
                    },
                },
                'summary': {'text': '湿地碳储达 95 tC/ha 且干旱韧性增益 21%，两项均列四地类之首。', 'highlights': ['95 tC/ha', '21%']},
                'notes': '将竖长原图 Fig. 2 按墨迹缝拆为左右对照后，可以直观看到湿地在碳储量达到每公顷 95 吨碳，干旱恢复力增益达到百分之二十一，显著优于草地与农田。',
            },
            {
                'title': '3.1 创新点与课题借鉴方向',
                'layout': 'info_compare',
                'regions': {
                    'left': {
                        'band': '论文创新与未闭合局限',
                        'items': [
                            {'type': 'markers', 'items': [
                                {'label': '主要创新', 'text': '把水文径流序列与地类碳汇韧性纳入统一评价尺度'},
                                {'label': '数据局限', 'text': '未耦合深层地下水补给过程，且缺乏社会经济取水变量'},
                            ]},
                        ],
                    },
                    'right': {
                        'band': '方法论借鉴与我方课题启发',
                        'items': [
                            {'type': 'markers', 'items': [
                                {'label': '指标迁移', 'text': '我方流域评估可引入“基准差值 + 干旱增益”双指标口径'},
                                {'label': '拟补验证', 'text': '后续结合本地水资源公报补充人类取用水情景对照'},
                            ]},
                            {'type': 'figure', 'label': 'framework_box', 'aspect': '16:9',
                             'prompt': '绘制我方课题迁移路线示意（同名 label 测试防撞命名）。'},
                        ],
                    },
                },
                'summary': {'text': '双指标耦合思路可直接迁移至本课题，同时需补足地下水与取水情景。', 'highlights': ['双指标耦合思路']},
                'notes': '最后总结创新、局限与课题启发。这篇文章的双指标耦合口径值得我们直接借鉴，但原文没有考虑地下水耦合和人类取水，这正是我们本地流域课题可以切入补强的方向。',
            },
            {
                'type': 'end',
                'title': '请各位老师同学批评指正',
                'subtitle': '问题：水文碳汇耦合 · 方法：十年观测对比 · 启发：双指标迁移',
                'notes': '以上是本次文献精读汇报的全部内容，欢迎各位老师和同学批评指正，我们也可以就本地流域的取水情景耦合展开讨论。',
            },
        ],
    }

    content_path = work_dir / 'content.json'
    content_path.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding='utf-8')
    out_dir = work_dir / 'out'

    # 3. Full strict deliver
    _run([sys.executable, PPT_CLI, 'deliver', content_path, '--outdir', out_dir, '--name', 'group_meeting_demo', '--strict'])

    # 4. Assert prompt collision protection: 2 pending figures with IDENTICAL label 'framework_box' must produce 2 distinct files!
    prompts = sorted((out_dir / 'images').glob('*.prompt.md'))
    assert len(prompts) == 2, f'Expected 2 distinct prompt files, got {prompts}'
    print('[PASS] test_prompt_collision:', [p.name for p in prompts])

    # 5. Assert PDF actually embeds a CJK font on macOS
    pdf_out = out_dir / 'group_meeting_demo.pdf'
    assert pdf_out.exists()
    doc = pymupdf.open(str(pdf_out))
    all_fonts = set()
    for pg in doc:
        for f in pg.get_fonts(full=True):
            all_fonts.add(f[3])
    doc.close()
    cjk_fonts = [f for f in all_fonts if any(k in f for k in ('PingFang', 'Hiragino', 'Heiti', 'NotoSansCJK', 'SourceHan', 'YaHei', 'Song', 'WenQuanYi'))]
    assert cjk_fonts, f'No CJK font embedded in exported PDF! Fonts found: {all_fonts}'
    print('[PASS] test_macos_cjk_pdf_fonts:', cjk_fonts)

    assert (out_dir / 'group_meeting_demo.pptx').exists()
    test_typography_in_pptx(out_dir / 'group_meeting_demo.pptx')
    assert (out_dir / '讲稿-group_meeting_demo.docx').exists()
    assert (out_dir / 'render' / 'contact-sheet.png').exists()
    print('[PASS] test_full_deliver_strict: PPTX + PDF + DOCX + render contact-sheet all verified!')
    return out_dir / 'render' / 'contact-sheet.png'


def test_v33_award_components(work_dir: Path) -> None:
    """Validate and render v3.3 centered academic cover + new award-defense components cleanly."""
    v33_dir = work_dir / 'v33'
    v33_dir.mkdir(parents=True, exist_ok=True)
    content = {
        'title': '省科技奖/毕业答辩模板 v3.3 验证',
        'meta': {'scenario': 'thesis-defense', 'theme': 'blue', 'font_tier': '18',
                 'institution': '植物基因组研究重点实验室'},
        'slides': [
            {
                'type': 'cover',
                'title': '智能体计算机接口关键技术与应用',
                'subtitle': '面向自主软件工程的交互原语与反馈机制研究',
                'presenter': '汇报人：张研',
                'info': ['牵头单位：信息科学与技术学院', '2026 年 12 月'],
                'notes': '开场介绍研究题目、汇报人与依托实验室。',
            },
            {
                'title': '1.1 关键科学问题与研究路径',
                'layout': 'info_split',
                'lead': {'text': '围绕“原语封装 → 反馈降噪 → 自动护栏”逻辑链，系统解决终端交互痛点。', 'highlights': ['原语封装', '自动护栏']},
                'regions': {
                    'left': {
                        'band': {'tag': '关键突破', 'sub': '以红蓝语义对照揭示瓶颈', 'tone': 'red'},
                        'right_side': '机制筛选',
                        'grow': True,
                        'items': [
                            {'type': 'tri_pillars', 'items': [
                                {'title': '原语简洁性', 'text': '单步合并高频操作'},
                                {'title': '窗口百行化', 'text': '兼顾上下文与噪声'},
                                {'title': '护栏前置化', 'text': '拦截语法错改写入'},
                            ]},
                            {'type': 'step_flow', 'group': {'title': '核心流程管线', 'start': 1}, 'items': [
                                '范围收敛', '检索定位', '静态校验', '提交验证'
                            ]},
                            {'type': 'detail_box', 'items': [
                                {'label': '量化增益', 'text': '完整 ACI 将 Lite 解决率提至 18.00%，较纯终端提升 64%'},
                            ]},
                        ],
                        'foot': {'style': 'tag_bar', 'tag': '工作机制', 'text': '基于 ACI 约束实现零权重微调提效。', 'highlights': ['零权重微调']},
                    },
                    'right': {
                        'band': '□ 协同方案 | 多层次组件组合',
                        'grow': True,
                        'items': [
                            {'type': 'num_steps', 'items': [
                                {'text': '驱动百行代码窗向高精准定位跃迁'},
                                {'text': '五轮滑窗压缩历史观测消除过期误导'},
                            ]},
                            {'type': 'label_cards', 'items': [
                                {'label': '核心\n靶点', 'text': '定位最易引发级联报错的多行编辑与缩进场景', 'highlights': ['级联报错']},
                                {'label': '调控\n技术', 'text': '集成 flake8 拦截与同屏前后对照提示', 'tone': 'red'},
                            ]},
                        ],
                        'foot': {'style': 'light_pill', 'text': '形成可量化、可复现的交互工程规范'},
                    },
                },
                'summary': {'tag': '核心结论', 'text': '新组件全面覆盖横纵分栏、序号步骤与语义对照需求。'},
                'notes': '展示 v3.3 模板新增的高密度科研组件与居中答辩封面。',
            },
            {
                'type': 'end',
                'title': '请各位专家批评指正',
                'subtitle': '谢谢聆听',
                'notes': '汇报结束，请各位专家批评指正。',
            },
        ],
    }
    cpath = v33_dir / 'content.json'
    cpath.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding='utf-8')
    out_dir = v33_dir / 'out'
    _run([sys.executable, PPT_CLI, 'deliver', cpath, '--outdir', out_dir, '--name', 'v33_award_demo', '--strict'])
    assert (out_dir / 'v33_award_demo.pptx').exists()
    assert (out_dir / 'render' / 'slide-01.png').exists()
    assert (out_dir / 'render' / 'slide-02.png').exists()
    print('[PASS] test_v33_award_components: academic cover + num_steps + tri_pillars + label_cards + step_flow + semantic band + foot bars verified!')


def test_v34_defense_banner_nav_subscripts(work_dir: Path) -> None:
    """Verify banner cover/end mirror, capsule agenda, top nav_chapters, and automatic subscript XML runs."""
    from PIL import Image
    from pptx import Presentation
    from pptx.oxml.ns import qn

    v34_dir = work_dir / 'v34'
    v34_dir.mkdir(parents=True, exist_ok=True)
    seal = v34_dir / 'seal.png'
    Image.new('RGBA', (160, 160), (22, 82, 142, 255)).save(seal)
    fig_sample = v34_dir / 'fig_sample.png'
    Image.new('RGB', (1200, 620), (234, 243, 251)).save(fig_sample)

    content = {
        'title': '流域水文相依性答辩验证',
        'meta': {
            'scenario': 'thesis-defense',
            'theme': 'blue',
            'font_tier': '18',
            'author': '刘华汇',
            'advisor': '朱悦璐副教授',
            'institution': '江西水利电力大学',
            'seal_logo': 'seal.png',
            'header_logo': 'seal.png',
            'nav_chapters': ['选题背景', '研究方法', '结论展望'],
        },
        'slides': [
            {
                'type': 'cover',
                'style': 'banner',
                'title': '基于 Copula 函数的流域水文相依性研究',
                'subtitle': 'Spatiotemporal Dependence Analysis',
                'presenter': '刘华汇',
                'advisor': '朱悦璐副教授',
                'date': '',
                'notes': '各位评审专家好，今天我汇报的题目是基于 Copula 函数的流域水文相依性研究。',
            },
            {
                'type': 'agenda',
                'style': 'capsules',
                'items': [
                    {'zh': '选题背景', 'en': 'Background'},
                    {'zh': '研究方法', 'en': 'Methodology'},
                    {'zh': '结论展望', 'en': 'Conclusions'},
                ],
                'notes': '本次汇报共分为三个部分，下面逐一展开说明。',
            },
            {
                'title': '1.1 研究区与关键科学问题',
                'layout': 'info_big',
                'lead': {'text': '厘清 q90 分位下 λ_U 与 T_AND 的联合机制及 CODMn 指标表现。', 'highlights': ['q90', 'λ_U']},
                'regions': {
                    'main': {'items': [{'type': 'figure', 'file': 'fig_sample.png', 'caption': '图 1-1 研究区与技术路线示意', 'role': 'big'}]},
                    'side': {'items': [
                        {'type': 'section', 'head': '核心科学指标', 'items': ['上尾系数 λ_U、流量 m³/s 与 R^2 及 q90']},
                        {'type': 'table', 'columns': ['指标', '值'], 'rows': [['q90 (PM_{2.5})', '15.20 年'], ['CODMn', '合格']]},
                    ]},
                },
                'summary': {'text': '由科学问题引出第二章站点配对方法。'},
                'notes': '首先介绍研究区背景、站点配对体系以及各关键评价指标的定义与结果。',
            },
            {
                'type': 'end',
                'style': 'banner',
                'title': '感谢聆听，请各位专家批评指正',
                'subtitle': 'Thank You for Your Attention & Guidance',
                'notes': '感谢各位专家老师的聆听与审阅，请各位专家批评指正。',
            },
        ],
    }
    cpath = v34_dir / 'content.json'
    cpath.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding='utf-8')
    out_dir = v34_dir / 'out'
    _run([sys.executable, PPT_CLI, 'deliver', cpath, '--outdir', out_dir, '--name', 'v34_defense_demo', '--strict'])

    prs = Presentation(out_dir / 'v34_defense_demo.pptx')
    assert len(prs.slides) == 4
    cover_names = {sh.name for sh in prs.slides[0].shapes}
    end_names = {sh.name for sh in prs.slides[3].shapes}
    nav_names = {sh.name for sh in prs.slides[2].shapes}
    assert '封面主蓝带' in cover_names and '校徽白衬底' in cover_names
    assert '尾页主蓝带' in end_names and '校徽白衬底' in end_names
    assert '导航当前章底' in nav_names and '机构标识' in nav_names

    sub_runs = []
    sup_runs = []
    for sh in prs.slides[2].shapes:
        if sh.has_text_frame:
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    rpr = r._r.find(qn('a:rPr'))
                    if rpr is not None:
                        if rpr.get('baseline') == '-25000':
                            sub_runs.append(r.text)
                        elif rpr.get('baseline') == '30000':
                            sup_runs.append(r.text)
        if sh.has_table:
            for row in sh.table.rows:
                for cell in row.cells:
                    for p in cell.text_frame.paragraphs:
                        for r in p.runs:
                            rpr = r._r.find(qn('a:rPr'))
                            if rpr is not None:
                                if rpr.get('baseline') == '-25000':
                                    sub_runs.append(r.text)
                                elif rpr.get('baseline') == '30000':
                                    sup_runs.append(r.text)
    for expected in ('90', 'U', '2.5', 'n'):
        assert expected in sub_runs, f'Expected subscript run {expected!r} in {sub_runs}'
    for expected_sup in ('3', '2'):
        assert expected_sup in sup_runs, f'Expected superscript run {expected_sup!r} in {sup_runs}'
    print('[PASS] test_v34_defense_banner_nav_subscripts: banner cover/end + capsules + nav + sub/superscripts verified!')


def test_split_fig_and_spec_audit(work_dir: Path) -> None:
    """Verify ppt.py split-fig (2x3 -> 6 panels + 2x2 repack) and spec_audit non-content + DPI checks."""
    from PIL import Image, ImageDraw

    split_dir = work_dir / 'split_test'
    split_dir.mkdir(parents=True, exist_ok=True)
    # Draw synthetic 2 cols x 3 rows grid separated by clean 60px white gutters
    src = split_dir / 'multi_2x3.png'
    cw, ch, gap = 360, 260, 60
    canvas = Image.new('RGB', (2 * cw + gap, 3 * ch + 2 * gap), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    for r in range(3):
        for c in range(2):
            x0, y0 = c * (cw + gap), r * (ch + gap)
            draw.rectangle([x0 + 12, y0 + 12, x0 + cw - 12, y0 + ch - 12], outline=(22, 82, 142), fill=(234, 243, 251), width=4)
    canvas.save(src)

    proc = _run([
        sys.executable, PPT_CLI, 'split-fig', src,
        '--outdir', split_dir / 'panels', '--cols', '2', '--rows', '3', '--repack', '2x2', '--json',
    ])
    meta = json.loads(proc.stdout)
    assert len(meta['panels']) == 6, f'Expected 6 panels, got {len(meta["panels"])}'
    assert Path(meta['repack']['file']).exists()
    assert meta['repack']['grid'] == '2x2'
    print('[PASS] test_split_fig: 2x3 -> 6 panels + 2x2 repack verified!')

    # Verify spec_audit inspects cover/end buzzwords & low-DPI large figure warnings
    sa_dir = work_dir / 'audit_test'
    sa_dir.mkdir(parents=True, exist_ok=True)
    low_res = sa_dir / 'tiny_fig.png'
    Image.new('RGB', (320, 200), (200, 220, 240)).save(low_res)
    c_bad = {
        'title': 'Audit Check',
        'meta': {'scenario': 'thesis-defense'},
        'slides': [
            {'type': 'cover', 'title': '构建数据底座研究', 'notes': '这是研究封面背景说明信息。'},
            {'title': '1.1 低分图检查', 'layout': 'info_full',
             'regions': {'main': {'items': [{'type': 'figure', 'file': 'tiny_fig.png', 'caption': '低分示例图'}]}},
             'notes': '这里放置一张低分辨率大图用来验证有效 DPI 审计警告。'},
        ],
    }
    cpath = sa_dir / 'content.json'
    cpath.write_text(json.dumps(c_bad, ensure_ascii=False, indent=2), encoding='utf-8')
    pptx_path = sa_dir / 'audit.pptx'
    _run([sys.executable, PPT_CLI, 'build', cpath, '-o', pptx_path])
    chk = _run([sys.executable, SCRIPTS_DIR / 'spec_audit.py', cpath, pptx_path, 'audit', '--json'], expect_ok=False)
    rep = json.loads(chk.stdout)
    warnings_text = '\n'.join(rep.get('warnings', []))
    assert '底座' in warnings_text, f'Expected buzzword warning on cover in {warnings_text}'
    assert '有效分辨率偏低' in warnings_text, f'Expected low-DPI warning in {warnings_text}'
    print('[PASS] test_spec_audit_dpi_and_cover_buzzwords: non-content buzzword & effective DPI checks verified!')

    # Verify tpl_reuse.py in-place slide keep/reorder/partname renumber
    sys.path.insert(0, str(SCRIPTS_DIR))
    import tpl_reuse
    from pptx import Presentation

    prs = Presentation(str(pptx_path))
    assert len(prs.slides) == 2
    tpl_reuse.set_text(tpl_reuse.by_name(prs.slides[0], '封面题目'), '更新后的模板标题')
    tpl_reuse.reorder(prs, [1, 0])
    tpl_reuse.renumber_partnames(prs)
    reordered = sa_dir / 'reordered.pptx'
    prs.save(str(reordered))
    prs2 = Presentation(str(reordered))
    assert len(prs2.slides) == 2
    assert tpl_reuse.by_name(prs2.slides[1], '封面题目').text_frame.text == '更新后的模板标题'
    print('[PASS] test_tpl_reuse: by_name + set_text + reorder + renumber_partnames verified!')


def test_doctor_fallback_and_installer(work_dir: Path) -> None:
    """Verify ppt.py doctor --json, deliver --skip-render --strict, and install.py --pack-zip."""
    import zipfile

    doc_proc = _run([sys.executable, PPT_CLI, 'doctor', '--json'])
    doc_rep = json.loads(doc_proc.stdout)
    assert doc_rep['ok'] is True, f'doctor reported not ok: {doc_rep}'
    assert doc_rep['missing_required'] == []

    # Verify headless --skip-render deliver succeeds strictly without PDF rendering
    fb_dir = work_dir / 'skip_render'
    fb_dir.mkdir(parents=True, exist_ok=True)
    fig_p = fb_dir / 'fig.png'
    from PIL import Image
    Image.new('RGB', (960, 540), (234, 243, 251)).save(fig_p)
    c_min = {
        'title': '无渲染降级验证',
        'meta': {'scenario': 'thesis-defense'},
        'slides': [
            {'type': 'cover', 'title': '自动化无渲染交付测试', 'notes': '第一页封面讲稿内容足够十个字以上。'},
            {'title': '1.1 降级交付页', 'layout': 'info_big',
             'regions': {
                 'main': {'items': [{'type': 'figure', 'file': 'fig.png', 'caption': '图 1 降级模式高清原图'}]},
                 'side': {'items': [{'type': 'section', 'head': '核心指标', 'items': ['降级后仍导出可编辑 PPTX 与讲稿']}]},
             },
             'notes': '第二页正文说明在缺少 LibreOffice 时仍可交付可编辑文件与计时讲稿。'},
            {'type': 'end', 'title': '感谢聆听，请各位专家批评指正', 'notes': '第三页致谢结束语满足最短备注要求。'},
        ],
    }
    cpath = fb_dir / 'content.json'
    cpath.write_text(json.dumps(c_min, ensure_ascii=False, indent=2), encoding='utf-8')
    out_fb = fb_dir / 'out'
    _run([sys.executable, PPT_CLI, 'deliver', cpath, '--outdir', out_fb, '--name', 'headless', '--skip-render', '--strict'])
    assert (out_fb / 'headless.pptx').exists()
    assert (out_fb / '讲稿-headless.docx').exists()
    assert not (out_fb / 'headless.pdf').exists()

    # Verify install.py --pack-zip produces a clean portable skill archive
    zip_out = work_dir / 'dist' / 'research-ppt-skills.zip'
    _run([sys.executable, REPO_ROOT / 'install.py', '--pack-zip', zip_out, '--skip-deps', '--no-venv'])
    assert zip_out.exists()
    with zipfile.ZipFile(zip_out) as zf:
        names = set(zf.namelist())
        assert 'research-ppt-skills/SKILL.md' in names
        assert 'research-ppt-skills/scripts/ppt.py' in names
        assert not any('__pycache__' in n or n.endswith('.DS_Store') for n in names)
    print('[PASS] test_doctor_fallback_and_installer: doctor --json + deliver --skip-render + install.py --pack-zip verified!')


def main() -> int:
    with tempfile.TemporaryDirectory(prefix='bw_ppt_smoke_') as td:
        work = Path(td)
        test_validator_errors(work)
        custom_theme = test_screenshot_style_extraction(work)
        contact = test_prompt_collision_and_full_pipeline(work, custom_theme)
        test_v33_award_components(work)
        test_v34_defense_banner_nav_subscripts(work)
        test_split_fig_and_spec_audit(work)
        test_doctor_fallback_and_installer(work)
        # Copy contact sheet to repo scratch if requested via arg
        if len(sys.argv) > 1:
            dst = Path(sys.argv[1])
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(contact.read_bytes())
    print('\nALL SMOKE TESTS PASSED!')
    return 0


if __name__ == '__main__':
    sys.exit(main())
