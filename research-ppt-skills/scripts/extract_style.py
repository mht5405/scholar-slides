#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract a custom PPT theme & layout style profile from 1-N reference slide screenshots.

Workflow for user-supplied reference slides:
1. User uploads 2-3 favorite PPT slide screenshots (optionally circled/annotated with what they like).
2. `extract_style.py` analyzes header geometry, background tone, and dominant non-markup chromatic
   colors across all screenshots, automatically ignoring typical pure-red hand-drawn markup pens
   when estimating the primary brand color.
3. Outputs:
   - `custom_theme.json`: directly loadable by `theme.py` (`PPT_THEME_FILE=...` or `meta.custom_theme_file`)
   - `style_profile.json`: spatial/header/palette measurements + checklist for Agent Vision review
   - `style_probe.png`: visual swatch & mini-slide mockup card to confirm palette before drafting.

Usage:
    python scripts/extract_style.py ref1.png ref2.png --outdir work/custom_style [--name 我的模板]
"""
from __future__ import annotations

import argparse
import colorsys
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return f'{int(rgb[0]):02X}{int(rgb[1]):02X}{int(rgb[2]):02X}'


def _mix_with_white(rgb: tuple[int, int, int], white_ratio: float) -> tuple[int, int, int]:
    return tuple(int(round(c * (1.0 - white_ratio) + 255.0 * white_ratio)) for c in rgb)


def _darken(rgb: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return tuple(max(0, int(round(c * factor))) for c in rgb)


def _luminance(rgb: tuple[int, int, int]) -> float:
    return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]


def _is_markup_red(r: int, g: int, b: int) -> bool:
    """Filter out bright pure-red annotation pen strokes users draw on screenshots."""
    return r >= 220 and g <= 55 and b <= 55


def _quantize_chromatic_colors(arr: np.ndarray, ignore_markup_red: bool = True) -> list[tuple[tuple[int, int, int], int]]:
    """Return dominant chromatic RGB clusters sorted by pixel count."""
    flat = arr.reshape(-1, 3)
    # Sample at most 60k pixels for speed
    if len(flat) > 60000:
        step = max(1, len(flat) // 60000)
        flat = flat[::step]

    r = flat[:, 0].astype(np.int32)
    g = flat[:, 1].astype(np.int32)
    b = flat[:, 2].astype(np.int32)
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = (mx - mn) / np.maximum(mx, 1)
    # Chromatic pixels: non-white, non-black, noticeable saturation
    mask = (sat >= 0.22) & (mx >= 38) & (mn <= 228)
    if ignore_markup_red:
        mask = mask & ~((r >= 175) & (g <= 75) & (b <= 75))

    chroma = flat[mask]
    if len(chroma) == 0:
        return []

    # Quantize to 16-level buckets per channel and compute mean RGB per bucket
    buckets = (chroma // 16) * 16 + 8
    counts = Counter(map(tuple, buckets.tolist()))
    return counts.most_common(12)


def _hue_dist(rgb1: tuple[int, int, int], rgb2: tuple[int, int, int]) -> float:
    h1 = colorsys.rgb_to_hsv(rgb1[0] / 255, rgb1[1] / 255, rgb1[2] / 255)[0]
    h2 = colorsys.rgb_to_hsv(rgb2[0] / 255, rgb2[1] / 255, rgb2[2] / 255)[0]
    d = abs(h1 - h2)
    return min(d, 1.0 - d)


def _ensure_white_text_contrast(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    """Ensure primary accent color is dark enough for legible white band text."""
    cur = rgb
    while _luminance(cur) > 135:
        cur = _darken(cur, 0.86)
    return cur


def _analyze_screenshot(img_path: Path, ignore_markup_red: bool = True) -> dict:
    with Image.open(img_path) as raw:
        im = raw.convert('RGB')
        im.thumbnail((960, 540))
        arr = np.array(im)

    h, w, _ = arr.shape
    header_arr = arr[: max(1, int(h * 0.14)), :, :]
    body_arr = arr[int(h * 0.14): int(h * 0.88), :, :]
    footer_arr = arr[int(h * 0.88):, :, :]

    # Background tone estimation from median luminance of body
    body_lum = 0.299 * body_arr[:, :, 0] + 0.587 * body_arr[:, :, 1] + 0.114 * body_arr[:, :, 2]
    median_lum = float(np.median(body_lum))
    canvas_tone = 'light' if median_lum >= 195 else ('tinted' if median_lum >= 120 else 'dark')

    # Header style estimation: check fraction of non-white chromatic pixels in header band
    hr = header_arr[:, :, 0].astype(np.int32)
    hg = header_arr[:, :, 1].astype(np.int32)
    hb = header_arr[:, :, 2].astype(np.int32)
    h_mx = np.maximum(np.maximum(hr, hg), hb)
    h_mn = np.minimum(np.minimum(hr, hg), hb)
    h_sat = (h_mx - h_mn) / np.maximum(h_mx, 1)
    h_chroma_ratio = float((h_sat > 0.22).mean())
    if h_chroma_ratio > 0.45:
        header_style = 'solid_banner'
    elif h_chroma_ratio > 0.08:
        header_style = 'accent_block_or_band'
    else:
        header_style = 'clean_minimal_rule'

    header_colors = _quantize_chromatic_colors(header_arr, ignore_markup_red=ignore_markup_red)
    all_colors = _quantize_chromatic_colors(arr, ignore_markup_red=ignore_markup_red)
    footer_colors = _quantize_chromatic_colors(footer_arr, ignore_markup_red=ignore_markup_red)

    return {
        'file': str(img_path.name),
        'size': [w, h],
        'canvas_tone': canvas_tone,
        'median_body_luminance': round(median_lum, 1),
        'header_style': header_style,
        'header_chroma_ratio': round(h_chroma_ratio, 3),
        'header_top_colors': [[_rgb_to_hex(c), n] for c, n in header_colors[:4]],
        'overall_top_colors': [[_rgb_to_hex(c), n] for c, n in all_colors[:6]],
        'footer_top_colors': [[_rgb_to_hex(c), n] for c, n in footer_colors[:3]],
        '_raw_header': header_colors,
        '_raw_all': all_colors,
    }


def _build_theme_from_primary(primary: tuple[int, int, int], accent_secondary: tuple[int, int, int] | None,
                              name: str) -> dict:
    navy_rgb = _ensure_white_text_contrast(primary)
    # Build 5-step tonal layer from deep primary -> soft mid-tint
    layer = [
        _rgb_to_hex(navy_rgb),
        _rgb_to_hex(_mix_with_white(navy_rgb, 0.16)),
        _rgb_to_hex(_mix_with_white(navy_rgb, 0.34)),
        _rgb_to_hex(_mix_with_white(navy_rgb, 0.54)),
        _rgb_to_hex(_mix_with_white(navy_rgb, 0.72)),
    ]
    light_rgb = _mix_with_white(navy_rgb, 0.90)
    pale_rgb = _mix_with_white(navy_rgb, 0.96)
    arrow_rgb = _mix_with_white(navy_rgb, 0.76)
    rule_rgb = _mix_with_white(navy_rgb, 0.84)
    line_rgb = _mix_with_white(navy_rgb, 0.62)

    if accent_secondary is not None:
        red_rgb = _ensure_white_text_contrast(accent_secondary)
    else:
        red_rgb = (200, 22, 29)  # crisp academic emphasis crimson

    return {
        'name': name,
        'navy': _rgb_to_hex(navy_rgb),
        'layer': layer,
        'light': _rgb_to_hex(light_rgb),
        'pale': _rgb_to_hex(pale_rgb),
        'arrow': _rgb_to_hex(arrow_rgb),
        'rule': _rgb_to_hex(rule_rgb),
        'line': _rgb_to_hex(line_rgb),
        'ink': '111722',
        'red': _rgb_to_hex(red_rgb),
        'grey': '6F7D90',
        'head': _rgb_to_hex(navy_rgb),
    }


def _render_style_probe(theme: dict, out_png: Path) -> None:
    W, H = 960, 420
    im = Image.new('RGB', (W, H), '#FFFFFF')
    d = ImageDraw.Draw(im)

    navy = '#' + theme['navy']
    light = '#' + theme['light']
    pale = '#' + theme['pale']
    line = '#' + theme['line']
    red = '#' + theme['red']
    ink = '#' + theme['ink']

    # Mini slide preview on left
    d.rectangle([24, 24, 580, 340], fill='#FFFFFF', outline=line, width=2)
    d.rectangle([24, 24, 580, 74], fill=navy)
    d.text((40, 42), f'Custom Theme Preview: {theme["name"]}', fill='#FFFFFF')
    d.rectangle([40, 90, 564, 122], fill=light, outline=line)
    d.text((52, 100), 'Lead statement / Academic 18pt body + 1.5x spacing', fill=ink)
    d.rectangle([40, 136, 296, 286], fill=pale, outline=line)
    d.rectangle([40, 136, 296, 166], fill=navy)
    d.text((52, 145), 'Region A (Primary)', fill='#FFFFFF')
    d.text((52, 184), 'Body text >= 18pt (YaHei / Arial)', fill=ink)
    d.text((52, 214), 'Emphasis keyword highlight', fill=red)
    d.rectangle([308, 136, 564, 286], fill='#FFFFFF', outline=line)
    d.rectangle([308, 136, 564, 166], fill=light)
    d.text((320, 145), 'Region B (Figure / Table)', fill=navy)
    d.text((320, 250), 'Caption >= 14pt', fill=navy)
    d.rectangle([40, 298, 564, 328], fill=light)
    d.text((52, 307), 'Summary takeaway bar', fill=navy)

    # Swatch column on right
    swatches = [
        ('Primary (navy)', theme['navy']),
        ('Emphasis (red)', theme['red']),
        ('Card tint (light)', theme['light']),
        ('Border (line)', theme['line']),
        ('Layer 2', theme['layer'][1]),
        ('Layer 3', theme['layer'][2]),
        ('Layer 4', theme['layer'][3]),
        ('Figure bg (pale)', theme['pale']),
    ]
    for idx, (label, hx) in enumerate(swatches):
        y = 26 + idx * 46
        d.rectangle([610, y, 690, y + 34], fill='#' + hx, outline='#CCCCCC')
        d.text((704, y + 9), f'{label}: #{hx}', fill='#111722')

    d.text((24, 368), 'Typography Floor Enforced: ZH=Microsoft YaHei | EN=Arial | Body>=18pt | Caption>=14pt | Spacing=1.5x', fill='#4A5568')
    im.save(out_png, optimize=True)


def extract_style(images: list[Path], outdir: Path, name: str = '自定义模板风格',
                  ignore_markup_red: bool = True) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    analyses = [_analyze_screenshot(p, ignore_markup_red=ignore_markup_red) for p in images]

    # Aggregate header colors (weighted 2x) + overall colors
    weighted: Counter[tuple[int, int, int]] = Counter()
    for a in analyses:
        for rgb, cnt in a['_raw_header']:
            weighted[rgb] += cnt * 2
        for rgb, cnt in a['_raw_all']:
            weighted[rgb] += cnt

    if weighted:
        primary, primary_cnt = weighted.most_common(1)[0]
        # Find a secondary contrast color distinct in hue from primary and non-trivial in area (>=5% of primary)
        secondary = None
        for rgb, cnt in weighted.most_common(12)[1:]:
            if cnt >= max(30, primary_cnt * 0.05) and _hue_dist(primary, rgb) >= 0.22 and _luminance(rgb) < 175:
                secondary = rgb
                break
    else:
        primary = (7, 61, 165)  # fallback to classic academic blue
        secondary = None

    theme = _build_theme_from_primary(primary, secondary, name=name)
    theme_path = outdir / 'custom_theme.json'
    theme_path.write_text(json.dumps(theme, ensure_ascii=False, indent=2), encoding='utf-8')

    probe_path = outdir / 'style_probe.png'
    _render_style_probe(theme, probe_path)

    clean_analyses = [{k: v for k, v in a.items() if not k.startswith('_')} for a in analyses]
    dominant_header = Counter(a['header_style'] for a in clean_analyses).most_common(1)[0][0]
    dominant_canvas = Counter(a['canvas_tone'] for a in clean_analyses).most_common(1)[0][0]

    profile = {
        'name': name,
        'reference_images': [str(p.resolve()) for p in images],
        'custom_theme_file': str(theme_path.resolve()),
        'style_probe_image': str(probe_path.resolve()),
        'detected_canvas_tone': dominant_canvas,
        'detected_header_style': dominant_header,
        'theme': theme,
        'per_image_analysis': clean_analyses,
        'enforced_readability_floor': {
            'zh_font': '微软雅黑',
            'en_font': 'Arial',
            'body_min_pt': 18,
            'caption_min_pt': 14,
            'body_line_spacing': 1.5,
            'overflow_policy': '删字、移入备注或拆页，禁止缩小正文字号',
        },
        'vision_annotation_checklist': [
            '用视觉读图逐张查看参考截图，优先识别用户手绘圈注/文字批注指明喜欢的模块（页眉/卡片/配色/图注/分栏比例）。',
            '将用户喜欢的版式结构映射为最接近的 INFO_LAYOUTS 或自定义 24x12 grid，并在 content.json meta.custom_theme_file 中引用 custom_theme.json。',
            '无论参考图字号多小，生成稿严格守住正文>=18pt、图注>=14pt、1.5倍行距、中文微软雅黑+英文Arial底线。',
        ],
    }
    profile_path = outdir / 'style_profile.json'
    profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'[extract_style] OK: {len(images)} ref image(s) -> {theme_path.name} (primary=#{theme["navy"]}, emphasis=#{theme["red"]}, header={dominant_header})')
    return profile


def main() -> int:
    ap = argparse.ArgumentParser(description='Extract custom PPT theme & layout profile from reference slide screenshots')
    ap.add_argument('images', type=Path, nargs='+', help='1-N reference PPT slide screenshots (.png/.jpg)')
    ap.add_argument('--outdir', '-o', type=Path, required=True, help='Output directory for custom_theme.json & style_probe.png')
    ap.add_argument('--name', default='自定义模板风格', help='Custom theme name')
    ap.add_argument('--keep-red-markup', action='store_true', help='Do not filter out bright pure-red annotation pen strokes')
    args = ap.parse_args()

    extract_style(args.images, args.outdir, name=args.name, ignore_markup_red=not args.keep_red_markup)
    return 0


if __name__ == '__main__':
    sys.exit(main())
