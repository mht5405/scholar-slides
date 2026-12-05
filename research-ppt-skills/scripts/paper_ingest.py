#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pure-local CN/EN scientific paper PDF ingestion & intelligent figure extraction engine.

Designed for the upgraded graduate-research PPT skill:
1. Detects language (zh/en), scanned PDFs (vision fallback), Supporting Information (SI),
   and multi-article journal issue offsets (to capture the real article first page).
2. Classifies the paper into 5 research archetypes and recommends a slide skeleton.
3. Extracts structured text, section headings, DOI/year/abstract, and Figure/Table captions.
4. Crops every figure cleanly using caption anchoring + image rects + row-wise ink-gap scanning,
   preserving vector drawings and panel letters while avoiding body-text bleed.
5. Automatically analyzes aspect ratio -> recommends slide layout (`info_big` / `info_hero` /
   `info_focus` / vertical split) and creates candidate horizontal band splits for tall
   multi-panel figures, plus a figure contact sheet for one-glance Vision QA.

Usage:
    python scripts/paper_ingest.py paper.pdf --outdir work/paper_ingest [--lang auto] [--dpi 260]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageChops, ImageDraw, ImageOps

CJK_RE = re.compile(r'[\u4e00-\u9fff]')
DOI_RE = re.compile(r'\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b')
YEAR_RE = re.compile(r'\b(199\d|20[0-3]\d)\b')

FIG_CAPTION_RE = re.compile(
    r'^(?:'
    r'(?:Extended\s+Data\s+|Supplementary\s+)?(?:Fig(?:ure)?\.?)\s*(S?\d+[A-Za-z]?(?:[.-]\d+)*)\s*[\.|:\|\-\u2014\s]'
    r'|图\s*(S?\d+(?:[.-]\d+)*)\s*[\.。:：\s]'
    r')',
    re.IGNORECASE,
)
TABLE_CAPTION_RE = re.compile(
    r'^(?:'
    r'(?:Extended\s+Data\s+|Supplementary\s+)?Table\.?\s*(S?\d+|[IVX]+(?:[.-]\d+)*)\s*[\.|:\|\-\u2014\s]'
    r'|表\s*(S?\d+(?:[.-]\d+)*)\s*[\.。:：\s]'
    r')',
    re.IGNORECASE,
)

SECTION_RE = re.compile(
    r'^(?:'
    r'(?:\d+(?:\.\d+)?\.?\s+)?(?:Abstract|Introduction|Background|Related\s+Work|'
    r'Materials?\s+and\s+Methods?|Methods?|Methodology|Study\s+Area|Data\s+and\s+Methods?|'
    r'Experimental|Results?(?:\s+and\s+Discussion)?|Discussion|Conclusions?|Limitations?|References)'
    r'|(?:第\s*[一二三四五六七八九十百\d]+\s*章)(?:\s+.+)?'
    r'|(?:[一二三四五六七八九十]+[、.]|\d+(?:\.\d+)?\s+)?(?:摘\s*要|引\s*言|绪\s*论|研究背景|研究区概况|'
    r'材料与方法|数据与方法|研究方法|模型构建|实验设计|结果与分析|结\s*果|讨\s*论|结\s*论|结论与展望|展望|致\s*谢|参考文献)'
    r')\b',
    re.IGNORECASE,
)

ARCHETYPE_RULES = {
    'empirical-geo-env': {
        'label': '实证 / 观测（地学·环境·生态·水文·社科计量）',
        'keywords': [
            'watershed', 'basin', 'climate', 'runoff', 'soil', 'carbon', 'ecosystem', 'species',
            'biodiversity', 'remote sensing', 'ndvi', 'spatial', 'hydrolog', 'precipitation',
            'evapotranspiration', 'drought', 'ecological', 'forest', 'wetland', 'panel data',
            '流域', '气候', '径流', '土壤', '碳储量', '生态', '物种', '生物多样性', '遥感',
            '空间分布', '水文', '降水', '蒸散发', '干旱', '森林', '湿地', '面板数据', '驱动因素',
        ],
        'skeleton': [
            '封面（论文 panel 首页 + 首页 3:2 裁片）',
            '论文信息卡 + 一句话核心结论（P15）',
            '研究背景与科学缺口（P02）',
            '整篇研究框架图（P04，原图或补绘）',
            '研究区、数据来源与变量口径（P10/info_split）',
            '核心方法与模型识别策略（P05/info_split）',
            '关键结果 1–N：原图 + 怎么读/看到什么/说明什么三段解读（P04/info_big/info_focus）',
            '稳健性检验 / 驱动机制拆解（P04/P09）',
            '主要结论（三条带核心数字，P12）',
            '创新点与局限边界（info_split 左右双栏）',
            '方法论借鉴与我方课题启发（P02）',
            '结束页（问题·方法·启发各一句）',
        ],
    },
    'experimental-bio-med': {
        'label': '实验 / 机制（生物·医学·农学·药理）',
        'keywords': [
            'gene', 'protein', 'knockout', 'mice', 'mouse', 'cell', 'assay', 'pathway',
            'western blot', 'rna-seq', 'clinical', 'cohort', 'patient', 'tumor', 'immune',
            'pcr', 'expression', 'in vivo', 'in vitro', 'mutation', 'phenotype',
            '基因', '蛋白', '敲除', '小鼠', '细胞', '通路', '表达', '临床', '队列', '患者',
            '肿瘤', '免疫', '表型', '突变', '体内', '体外', '机制',
        ],
        'skeleton': [
            '封面（论文 panel 首页）',
            '论文信息卡与核心假说（P15）',
            '背景与未解决的科学问题（P02）',
            '总体研究框架与因果链（P04）',
            '实验设计、样本分组与核心检测技术（P10 证据表）',
            '关键结果 1–N：按因果链排布原图 + 三段读图（P04）',
            '机制总结图与证据对应表（P04/P10）',
            '主要结论（P12）',
            '创新点与未闭合局限（info_split）',
            '方法论借鉴与课题启发（P02）',
            '结束页',
        ],
    },
    'algorithm-ml-or': {
        'label': '算法 / 模型（计算机·AI·运筹调度·统计计算）',
        'keywords': [
            'algorithm', 'neural', 'transformer', 'benchmark', 'ablation', 'complexity',
            'optimization', 'scheduling', 'heuristic', 'milp', 'reinforcement', 'accuracy',
            'latency', 'dataset', 'baseline', 'gradient', 'architecture', 'llm', 'agent',
            '算法', '神经网络', '基准测试', '消融实验', '复杂度', '优化', '调度', '启发式',
            '准确率', '数据集', '基线模型', '大模型', '智能体', '推理速度',
        ],
        'skeleton': [
            '封面（论文 panel 首页）',
            '论文信息卡 + 核心贡献（P15）',
            '问题背景与现有方法瓶颈（P02）',
            '形式化定义与问题复杂度（P01 + formula）',
            '整篇方法框架图（P04）',
            '核心算法 / 模型模块拆解（P05/P09）',
            '实验设置、数据集与对比基线（P10）',
            '主实验结果与消融分析（P04 + 三段读图）',
            '边界案例 / 效率与可扩展性（P04/info_table_fig）',
            '主要结论（三条带数字，P12）',
            '创新点与适用局限（info_split）',
            '可迁移方法论与课题启发（P02）',
            '结束页',
        ],
    },
    'engineering-materials-device': {
        'label': '工程 / 材料 / 器件（化学·材料·能源·机械）',
        'keywords': [
            'catalyst', 'electrode', 'battery', 'tensile', 'xrd', 'xps', 'sem', 'tem',
            'dft', 'faradaic', 'electrolyte', 'membrane', 'composite', 'modulus', 'stability',
            'device', 'sensor', 'thermal', 'corrosion', 'adsorption',
            '催化', '电极', '电池', '材料', '表征', '器件', '稳定性', '电解液', '拉伸',
            '吸附', '膜材料', '传感器', '循环寿命', '法拉第效率', '界面',
        ],
        'skeleton': [
            '封面（论文 panel 首页）',
            '论文信息卡与性能对标定位（P15）',
            '现实瓶颈与现有路线对比（P02/P10）',
            '整篇研究与设计框架图（P04）',
            '材料筛选 / 结构改性与制备流程（P05）',
            '物性表征与原位界面证据（P04 + 三段读图）',
            '机理分析（计算 DFT + 实验证据对应表）',
            '器件性能、稳定性与工况实测（P04/info_table_fig）',
            '主要结论（P12）',
            '创新点与工程化局限（info_split）',
            '设计思路借鉴与课题启发（P02）',
            '结束页',
        ],
    },
    'theory-review': {
        'label': '理论 / 博弈 / 综述（数学·经济理论·系统综述）',
        'keywords': [
            'theorem', 'proposition', 'lemma', 'equilibrium', 'proof', 'game theory',
            'systematic review', 'meta-analysis', 'prisma', 'survey', 'taxonomy', 'literature review',
            '定理', '命题', '引理', '均衡', '证明', '博弈', '系统综述', '元分析', '文献综述', '研究脉络',
        ],
        'skeleton': [
            '封面（论文 panel 首页）',
            '论文信息卡与核心命题（P15）',
            '问题背景与文献脉络（P02/P17）',
            '核心框架 / 参与者与行动时序（P04/P05）',
            '关键定理 / 命题与解析机制（P09/info_split）',
            '数值算例 / 比较静态或证据综合（P04 + 三段读图）',
            '扩展情形与参数边界（P10）',
            '主要结论（P12）',
            '理论贡献与假设局限（info_split）',
            '对本课题的理论启发（P02）',
            '结束页',
        ],
    },
}


def _parse_page_range(spec: str | None, total: int) -> list[int]:
    """Parse '1-12,15' into sorted 0-based page indices."""
    if not spec:
        return list(range(total))
    indices: set[int] = set()
    for part in spec.split(','):
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            a, b = part.split('-', 1)
            lo = max(1, int(a.strip()))
            hi = min(total, int(b.strip()))
            for p in range(lo, hi + 1):
                indices.add(p - 1)
        else:
            p = int(part)
            if 1 <= p <= total:
                indices.add(p - 1)
    return sorted(indices)


def _detect_language(text: str, forced: str) -> str:
    if forced in ('zh', 'en'):
        return forced
    sample = re.sub(r'\s+', '', text[:12000])
    if not sample:
        return 'en'
    cjk = len(CJK_RE.findall(sample))
    return 'zh' if (cjk / max(len(sample), 1)) >= 0.12 else 'en'


def _detect_article_start_page(doc: pymupdf.Document, page_texts: list[str]) -> int:
    """Detect if page 1-3 is a journal issue cover / TOC and find actual article start (0-based)."""
    toc_markers = ('目 次', '目次', 'CONTENTS', 'Table of Contents', '卷首语', '期刊封面')
    limit = min(len(page_texts), 6)
    for idx in range(limit):
        txt = page_texts[idx]
        low = txt.lower()
        has_abstract = ('abstract' in low) or ('摘 要' in txt) or ('摘要' in txt)
        has_doi = bool(DOI_RE.search(txt))
        is_toc = any(m.lower() in low for m in toc_markers) and not has_abstract
        if idx == 0 and not is_toc and (has_abstract or has_doi or len(txt.strip()) > 350):
            return 0
        if has_abstract or (has_doi and not is_toc):
            return idx
    return 0


def _detect_si(first_page_text: str) -> bool:
    head = first_page_text[:1500].lower()
    return ('supporting information' in head or 'supplementary information' in head) and (
        'abstract' not in head and 'introduction' not in head
    )


def _classify_archetype(text: str) -> tuple[str, dict[str, int]]:
    low = text[:35000].lower()
    scores: dict[str, int] = {}
    for key, cfg in ARCHETYPE_RULES.items():
        score = 0
        for kw in cfg['keywords']:
            hits = low.count(kw.lower())
            if hits:
                score += min(hits, 8)
        scores[key] = score
    best = max(scores, key=lambda k: scores[k])
    if scores[best] == 0:
        best = 'empirical-geo-env'
    return best, scores


def _trim_white(im: Image.Image, pad: int = 10, thresh: int = 12) -> Image.Image:
    rgb = im.convert('RGB')
    bg = Image.new('RGB', rgb.size, (255, 255, 255))
    diff = ImageChops.difference(rgb, bg).convert('L')
    mask = diff.point(lambda p: 255 if p > thresh else 0)
    bbox = mask.getbbox()
    if not bbox:
        return rgb
    x0, y0, x1, y1 = bbox
    x0 = max(0, x0 - pad)
    y0 = max(0, y0 - pad)
    x1 = min(rgb.width, x1 + pad)
    y1 = min(rgb.height, y1 + pad)
    return rgb.crop((x0, y0, x1, y1))


def _recommend_layout(w: int, h: int) -> tuple[str, str]:
    aspect = w / max(h, 1)
    if aspect >= 2.8:
        return 'info_focus', '超宽横向图（≥2.8:1），建议通栏放主图 + 底部三段解读条'
    if aspect >= 1.45:
        return 'info_big', '标准横图（1.45–2.8:1），建议 info_big 左图右文（删 lead 给足高度）'
    if aspect >= 0.95:
        return 'info_hero', '近方图（0.95–1.45:1），建议 info_hero 或自定义 12/12 分栏 + 关键面板另页放大'
    return 'vertical_or_split', '竖长多面板图（<0.95:1），建议竖槽（grid [0,10,0,12]）或按论证分带拆页，不压成邮票'


def _find_ink_gaps(gray_arr: np.ndarray, axis: int = 1, ink_val: int = 235,
                   max_ink_px: int = 4, min_gap_px: int = 14) -> list[tuple[int, int]]:
    """Find continuous near-white runs along rows (axis=1) or cols (axis=0)."""
    ink = (gray_arr < ink_val).sum(axis=axis)
    blank = ink <= max_ink_px
    gaps: list[tuple[int, int]] = []
    start = None
    for idx, is_blank in enumerate(blank):
        if is_blank and start is None:
            start = idx
        elif not is_blank and start is not None:
            if idx - start >= min_gap_px:
                gaps.append((start, idx))
            start = None
    if start is not None and len(blank) - start >= min_gap_px:
        gaps.append((start, len(blank)))
    return gaps


def _split_tall_figure_bands(im: Image.Image, out_dir: Path, stem: str) -> list[dict]:
    """Generate candidate horizontal band crops for tall multi-panel figures using ink-gap scanning."""
    w, h = im.size
    if (w / max(h, 1)) >= 0.98 or h < 950:
        return []
    gray = np.array(im.convert('L'))
    gaps = _find_ink_gaps(gray, axis=1, ink_val=235, max_ink_px=max(3, int(w * 0.004)), min_gap_px=16)
    # Filter interior gaps away from top/bottom edges
    inner = [(a, b) for a, b in gaps if a > h * 0.12 and b < h * 0.88]
    if not inner:
        return []
    # Pick widest gaps (up to 3 cuts -> max 4 bands) while maintaining min band height >= 18% of h
    cuts = []
    for a, b in sorted(inner, key=lambda g: g[1] - g[0], reverse=True):
        mid = (a + b) // 2
        if all(abs(mid - c) >= h * 0.18 for c in cuts):
            cuts.append(mid)
        if len(cuts) >= 3:
            break
    if not cuts:
        return []
    cuts = sorted(cuts)
    bounds = [0] + cuts + [h]
    bands: list[dict] = []
    for b_idx in range(len(bounds) - 1):
        y0 = max(0, bounds[b_idx] - 4)
        y1 = min(h, bounds[b_idx + 1] + 4)
        crop = _trim_white(im.crop((0, y0, w, y1)), pad=8)
        if crop.height < 140 or crop.width < 180:
            continue
        fname = f'{stem}_band{b_idx + 1}.png'
        fpath = out_dir / fname
        crop.save(fpath, optimize=True)
        rec_layout, rec_note = _recommend_layout(crop.width, crop.height)
        bands.append({
            'file': str(fpath.relative_to(out_dir.parent)),
            'width_px': crop.width,
            'height_px': crop.height,
            'aspect': round(crop.width / max(crop.height, 1), 2),
            'recommended_layout': rec_layout,
            'layout_note': rec_note,
        })
    return bands


def _extract_caption_figures(doc: pymupdf.Document, page_indices: list[int],
                             fig_dir: Path, dpi: int, split_panels: bool) -> tuple[list[dict], list[dict]]:
    """Extract figures anchored to Fig/Figure/图 captions and list all Table captions."""
    figures: list[dict] = []
    tables: list[dict] = []
    seen_fig_ids: Counter[str] = Counter()

    for p_idx in page_indices:
        page = doc[p_idx]
        pw, ph = page.rect.width, page.rect.height
        blocks = sorted(page.get_text('blocks'), key=lambda b: (round(b[1], 1), round(b[0], 1)))

        # Collect image rects and drawing bboxes on this page to anchor figure extents
        img_rects: list[pymupdf.Rect] = []
        for info in page.get_images(full=True):
            for r in page.get_image_rects(info[0]):
                if r.width >= 45 and r.height >= 45:
                    img_rects.append(r)

        fig_caps = []
        for b in blocks:
            text = ' '.join(b[4].strip().split())
            if not text:
                continue
            m_fig = FIG_CAPTION_RE.match(text)
            if m_fig:
                fig_num = m_fig.group(1) or m_fig.group(2)
                fig_caps.append({'num': fig_num, 'rect': pymupdf.Rect(b[:4]), 'text': text})
                continue
            m_tab = TABLE_CAPTION_RE.match(text)
            if m_tab:
                tab_num = m_tab.group(1) or m_tab.group(2)
                tables.append({
                    'table_id': f'Table {tab_num}',
                    'page': p_idx + 1,
                    'caption': text[:400],
                })

        if not fig_caps:
            continue

        # Render full page once at modest DPI to locate clean ink boundaries around captions
        probe_dpi = 150
        probe_scale = probe_dpi / 72.0
        probe_pix = page.get_pixmap(dpi=probe_dpi)
        probe_gray = np.array(Image.frombytes('RGB', [probe_pix.width, probe_pix.height], probe_pix.samples).convert('L'))

        for c_idx, cap in enumerate(fig_caps):
            cap_rect = cap['rect']
            prev_cap_y1 = fig_caps[c_idx - 1]['rect'].y1 + 3 if c_idx > 0 else 28.0

            # Decide if figure is ABOVE caption (most common) or BELOW caption (top-of-page caption)
            above_space = cap_rect.y0 - prev_cap_y1
            below_limit = fig_caps[c_idx + 1]['rect'].y0 - 4 if c_idx + 1 < len(fig_caps) else (ph - 28.0)
            below_space = below_limit - cap_rect.y1

            # Check if caption sits near top of page (Extended Data / next-page caption)
            if above_space < 75 and below_space > 140:
                y0_pt = cap_rect.y1 + 3.0
                y1_pt = below_limit
                placement = 'below_caption'
            else:
                y0_pt = prev_cap_y1
                y1_pt = max(y0_pt + 20.0, cap_rect.y0 - 2.0)
                placement = 'above_caption'

            # Refine vertical bounds using body paragraphs AND section headings above/below the figure
            body_blocks = [
                pymupdf.Rect(b[:4]) for b in blocks
                if b[4].strip()
                and not FIG_CAPTION_RE.match(' '.join(b[4].strip().split()))
                and (
                    (len(b[4].strip()) >= 90 and (b[2] - b[0]) >= pw * 0.32)
                    or SECTION_RE.match(' '.join(b[4].strip().split()))
                )
            ]
            if placement == 'above_caption':
                # Clip top below the lowest body/heading block strictly above the figure's images
                matching_imgs = [r for r in img_rects if r.y1 <= cap_rect.y0 + 10 and r.y0 >= y0_pt - 10]
                img_top = min((r.y0 for r in matching_imgs), default=None)
                for br in body_blocks:
                    if br.y1 < cap_rect.y0 - 30:
                        if img_top is None or br.y1 <= img_top + 4:
                            if br.y1 > y0_pt:
                                y0_pt = br.y1 + 3.0
            else:
                for br in body_blocks:
                    if br.y0 > cap_rect.y1 + 60 and br.y0 < y1_pt:
                        y1_pt = br.y0 - 3.0

            # Determine horizontal span (single column vs full width)
            cap_w = cap_rect.width
            matching_imgs = [r for r in img_rects if r.y1 >= y0_pt and r.y0 <= y1_pt]
            if matching_imgs:
                x0_pt = max(18.0, min(min(r.x0 for r in matching_imgs), cap_rect.x0) - 12.0)
                x1_pt = min(pw - 18.0, max(max(r.x1 for r in matching_imgs), cap_rect.x1) + 12.0)
            elif cap_w < pw * 0.48:
                # Likely single column in 2-col journal
                if cap_rect.x0 < pw * 0.45:
                    x0_pt, x1_pt = 18.0, pw * 0.51
                else:
                    x0_pt, x1_pt = pw * 0.49, pw - 18.0
            else:
                x0_pt, x1_pt = 18.0, pw - 18.0

            # Guard against degenerate height (caption at top of page whose figure is on previous page!)
            if (y1_pt - y0_pt) < 60:
                continue

            # Fine-tune top/bottom against probe ink density to drop residual header lines
            py0 = max(0, int(y0_pt * probe_scale))
            py1 = min(probe_gray.shape[0], int(y1_pt * probe_scale))
            px0 = max(0, int(x0_pt * probe_scale))
            px1 = min(probe_gray.shape[1], int(x1_pt * probe_scale))
            region_gray = probe_gray[py0:py1, px0:px1]
            if region_gray.size == 0 or (region_gray < 235).mean() < 0.003:
                continue

            clip_rect = pymupdf.Rect(x0_pt, y0_pt, x1_pt, y1_pt)
            pix = page.get_pixmap(clip=clip_rect, dpi=dpi)
            im = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
            im = _trim_white(im, pad=10)
            if im.width < 180 or im.height < 120:
                continue

            num_clean = re.sub(r'[^A-Za-z0-9_-]', '', cap['num'])
            seen_fig_ids[num_clean] += 1
            suffix = '' if seen_fig_ids[num_clean] == 1 else f'_{seen_fig_ids[num_clean]}'
            stem = f'fig{num_clean}{suffix}_p{p_idx + 1}'
            out_path = fig_dir / f'{stem}.png'
            im.save(out_path, optimize=True)

            rec_layout, rec_note = _recommend_layout(im.width, im.height)
            bands = _split_tall_figure_bands(im, fig_dir, stem) if split_panels else []
            v_gaps = _find_ink_gaps(np.array(im.convert('L')), axis=0, ink_val=238,
                                    max_ink_px=max(2, int(im.height * 0.004)), min_gap_px=12)
            inner_vgaps = [g for g in v_gaps if g[0] > im.width * 0.14 and g[1] < im.width * 0.86]
            horiz_candidate = len(inner_vgaps) >= 1 and (im.width / max(im.height, 1)) >= 1.70

            figures.append({
                'fig_id': f'Fig. {cap["num"]}',
                'page': p_idx + 1,
                'placement': placement,
                'caption': cap['text'][:500],
                'file': str(out_path.relative_to(fig_dir.parent)),
                'width_px': im.width,
                'height_px': im.height,
                'aspect': round(im.width / max(im.height, 1), 2),
                'recommended_layout': rec_layout,
                'layout_note': rec_note,
                'panel_bands': bands,
                'horizontal_panel_candidate': horiz_candidate,
            })

    return figures, tables


def _extract_embedded_fallback(doc: pymupdf.Document, page_indices: list[int],
                               fig_dir: Path, existing_pages: set[int]) -> list[dict]:
    """Extract embedded images on pages where caption anchoring found nothing (e.g., scanned PDFs)."""
    extracted: list[dict] = []
    seen_xrefs: set[int] = set()
    for p_idx in page_indices:
        if (p_idx + 1) in existing_pages:
            continue
        page = doc[p_idx]
        for idx, info in enumerate(page.get_images(full=True), 1):
            xref = info[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            try:
                pix = pymupdf.Pixmap(doc, xref)
                if pix.width < 220 or pix.height < 180:
                    continue
                if pix.n >= 5:  # CMYK
                    pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
                if pix.alpha:
                    rgba = Image.frombytes('RGBA', [pix.width, pix.height], pix.samples)
                    white = Image.new('RGBA', rgba.size, (255, 255, 255, 255))
                    im = Image.alpha_composite(white, rgba).convert('RGB')
                else:
                    im = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
                im = _trim_white(im, pad=8)
                fname = f'embedded_p{p_idx + 1}_{idx}.png'
                fpath = fig_dir / fname
                im.save(fpath, optimize=True)
                rec_layout, rec_note = _recommend_layout(im.width, im.height)
                extracted.append({
                    'fig_id': f'Page {p_idx + 1} Image {idx}',
                    'page': p_idx + 1,
                    'placement': 'embedded_bitmap',
                    'caption': '',
                    'file': str(fpath.relative_to(fig_dir.parent)),
                    'width_px': im.width,
                    'height_px': im.height,
                    'aspect': round(im.width / max(im.height, 1), 2),
                    'recommended_layout': rec_layout,
                    'layout_note': rec_note,
                    'panel_bands': [],
                })
            except Exception:
                continue
    return extracted


def _build_fig_contact_sheet(figures: list[dict], outdir: Path) -> str | None:
    if not figures:
        return None
    cols = 3 if len(figures) > 4 else 2
    tile_w, tile_h, pad, label_h = 460, 310, 14, 24
    rows = (len(figures) + cols - 1) // cols
    canvas = Image.new('RGB', (cols * (tile_w + pad) + pad, rows * (tile_h + label_h + pad) + pad), '#eef2f7')
    draw = ImageDraw.Draw(canvas)
    for idx, fig in enumerate(figures):
        fpath = outdir / fig['file']
        if not fpath.exists():
            continue
        x = pad + (idx % cols) * (tile_w + pad)
        y = pad + (idx // cols) * (tile_h + label_h + pad)
        label = f"{fig['fig_id']} (p{fig['page']}, {fig['aspect']}:1, {fig['recommended_layout']})"
        draw.text((x, y + 4), label[:58], fill='#073DA5')
        with Image.open(fpath) as im:
            thumb = ImageOps.contain(im.convert('RGB'), (tile_w, tile_h))
            box = Image.new('RGB', (tile_w, tile_h), '#ffffff')
            box.paste(thumb, ((tile_w - thumb.width) // 2, (tile_h - thumb.height) // 2))
            canvas.paste(box, (x, y + label_h))
    out_path = outdir / 'figures' / 'contact_sheet_figs.png'
    canvas.save(out_path, optimize=True)
    return str(out_path.relative_to(outdir))


def ingest_paper(pdf_path: Path, outdir: Path, lang: str = 'auto', dpi: int = 260,
                 split_panels: bool = True, page_range: str | None = None) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    fig_dir = outdir / 'figures'
    fig_dir.mkdir(exist_ok=True)
    cover_dir = outdir / 'cover'
    cover_dir.mkdir(exist_ok=True)

    doc = pymupdf.open(str(pdf_path))
    total_pages = len(doc)
    page_indices = _parse_page_range(page_range, total_pages)
    page_texts = [doc[i].get_text('text') or '' for i in range(total_pages)]
    selected_text = '\n\n'.join(f'=== Page {i + 1} ===\n{page_texts[i]}' for i in page_indices)
    (outdir / 'full_text.txt').write_text(selected_text, encoding='utf-8')

    avg_chars = sum(len(page_texts[i].strip()) for i in page_indices) / max(len(page_indices), 1)
    is_scanned = avg_chars < 60
    detected_lang = _detect_language(selected_text, lang)
    article_start_idx = _detect_article_start_page(doc, page_texts)
    is_si = _detect_si(page_texts[article_start_idx] if page_texts else '')

    # Export clean article first page PNG for paper_cover.py --image
    p1_png = cover_dir / 'paper_p1.png'
    doc[article_start_idx].get_pixmap(dpi=200).save(str(p1_png))

    # Scanned PDF fallback: render pages for vision reading
    scanned_pages: list[str] = []
    if is_scanned:
        pages_dir = outdir / 'pages_vision'
        pages_dir.mkdir(exist_ok=True)
        for i in page_indices:
            p_out = pages_dir / f'page-{i + 1:02d}.png'
            doc[i].get_pixmap(dpi=150).save(str(p_out))
            scanned_pages.append(str(p_out.relative_to(outdir)))

    # Metadata extraction
    meta_raw = doc.metadata or {}
    first_page_lines = [ln.strip() for ln in page_texts[article_start_idx].splitlines() if ln.strip()]
    title_guess = (meta_raw.get('title') or '').strip()
    if len(title_guess) < 6 and first_page_lines:
        title_guess = ' '.join(first_page_lines[:3])[:180]
    doi_m = DOI_RE.search(page_texts[article_start_idx]) or DOI_RE.search(selected_text[:10000])
    year_m = YEAR_RE.search(meta_raw.get('creationDate', '')) or YEAR_RE.search(page_texts[article_start_idx][:2500])

    # Section heading index
    sections: list[dict] = []
    for i in page_indices:
        for line in page_texts[i].splitlines():
            s = line.strip()
            if 2 <= len(s) <= 85 and SECTION_RE.match(s):
                sections.append({'page': i + 1, 'heading': s})

    # Archetype classification
    archetype, scores = _classify_archetype(selected_text)
    arch_cfg = ARCHETYPE_RULES[archetype]

    # Figure & Table extraction
    figures, tables = _extract_caption_figures(doc, page_indices, fig_dir, dpi=dpi, split_panels=split_panels)
    caption_pages = {f['page'] for f in figures}
    if is_scanned or not figures:
        figures.extend(_extract_embedded_fallback(doc, page_indices, fig_dir, caption_pages))

    contact_sheet = _build_fig_contact_sheet(figures, outdir)

    brief = {
        'source_pdf': str(pdf_path.resolve()),
        'total_pages': total_pages,
        'processed_pages': [i + 1 for i in page_indices],
        'article_start_page': article_start_idx + 1,
        'cover_image': str(p1_png.relative_to(outdir)),
        'language': detected_lang,
        'output_language_default': 'zh-CN (英文文献默认全中文提炼，关键术语首现附英文)',
        'is_scanned': is_scanned,
        'is_supporting_information': is_si,
        'metadata': {
            'title_guess': title_guess,
            'author_meta': (meta_raw.get('author') or '').strip(),
            'doi': doi_m.group(0) if doi_m else '',
            'year_guess': year_m.group(1) if year_m else '',
        },
        'discipline_archetype': {
            'key': archetype,
            'label': arch_cfg['label'],
            'scores': scores,
            'recommended_skeleton': arch_cfg['skeleton'],
        },
        'sections': sections[:40],
        'figures': figures,
        'figures_contact_sheet': contact_sheet,
        'tables': tables,
        'scanned_page_images': scanned_pages,
        'four_column_notes_template': {
            'problem': '待 Agent 读 full_text.txt 填写：核心科学/工程问题与既有缺口',
            'method': '待填写：核心方法/模型/实验设计与样本口径',
            'evidence': '待填写：关键图表号与复算核对后的核心数值',
            'boundary': '待填写：假设条件、适用边界、原文未闭合局限与对我方课题的启发',
        },
        'terminology_glossary': [],
    }

    brief_json = outdir / 'paper_brief.json'
    brief_json.write_text(json.dumps(brief, ensure_ascii=False, indent=2), encoding='utf-8')

    # Human-readable summary markdown for quick agent & user inspection
    md_lines = [
        f'# 文献摄取简报：{title_guess or pdf_path.name}',
        '',
        f'- **源文件**：`{pdf_path.name}`（共 {total_pages} 页，正文起始第 {article_start_idx + 1} 页）',
        f'- **语言 / 形态**：`{detected_lang}` ｜ 扫描版：`{is_scanned}` ｜ 附件 SI：`{is_si}`',
        f'- **DOI / 年份**：`{brief["metadata"]["doi"] or "未检出"}` ｜ `{brief["metadata"]["year_guess"] or "未检出"}`',
        f'- **自动判定学科路由**：`{archetype}` — {arch_cfg["label"]}',
        f'- **抽取图表**：原图 {len(figures)} 张，表题 {len(tables)} 个',
        f'- **封面裁片底图**：`{brief["cover_image"]}`',
        f'- **图库总览（Vision 自检入口）**：`{contact_sheet or "无"}`',
        '',
        '## 推荐组会汇报页序',
    ]
    for idx, step in enumerate(arch_cfg['skeleton'], 1):
        md_lines.append(f'{idx}. {step}')
    md_lines.append('')
    md_lines.append('## 抽取图库清单')
    for f in figures:
        bands_note = f'（含 {len(f["panel_bands"])} 个候选用带）' if f['panel_bands'] else ''
        md_lines.append(
            f'- **{f["fig_id"]}** (p{f["page"]}) -> `{f["file"]}` '
            f'[{f["width_px"]}×{f["height_px"]} px, {f["aspect"]}:1, 推荐 `{f["recommended_layout"]}`]{bands_note}'
        )
    if tables:
        md_lines.append('')
        md_lines.append('## 检出表题')
        for t in tables:
            md_lines.append(f'- **{t["table_id"]}** (p{t["page"]}): {t["caption"][:120]}')

    (outdir / 'paper_brief.md').write_text('\n'.join(md_lines) + '\n', encoding='utf-8')
    print(f'[paper_ingest] OK: {pdf_path.name} -> {outdir} (lang={detected_lang}, archetype={archetype}, figs={len(figures)}, tables={len(tables)})')
    return brief


def main() -> int:
    ap = argparse.ArgumentParser(description='Pure-local CN/EN paper PDF ingestion & figure extraction')
    ap.add_argument('pdf', type=Path, help='Path to input scientific paper PDF')
    ap.add_argument('--outdir', '-o', type=Path, required=True, help='Output directory for brief & figures')
    ap.add_argument('--lang', choices=['auto', 'zh', 'en'], default='auto')
    ap.add_argument('--dpi', type=int, default=260, help='DPI for caption-anchored figure rendering')
    ap.add_argument('--no-split-panels', action='store_true', help='Disable automatic ink-gap band splitting for tall figures')
    ap.add_argument('--pages', default=None, help='Optional page range, e.g. 1-12')
    args = ap.parse_args()

    ingest_paper(args.pdf, args.outdir, lang=args.lang, dpi=args.dpi,
                 split_panels=not args.no_split_panels, page_range=args.pages)
    return 0


if __name__ == '__main__':
    sys.exit(main())
