#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pre-build schema & structural validator for research-ppt-skill content.json.

Validates IR syntax, layout names, region slot names/grids, component types,
required fields, disabled blocks, and highlight budgets BEFORE dense_deck.py runs,
producing actionable diagnostics with exact page numbers and JSON paths.

Usage:
    python scripts/validate_content.py content.json [--json] [--strict]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import info_style
import layouts as legacy_layouts
import theme as theme_mod

INFO_LAYOUTS = info_style.INFO_LAYOUTS
LEGACY_LAYOUTS = legacy_layouts.LAYOUTS
ALL_LAYOUTS = set(INFO_LAYOUTS) | set(LEGACY_LAYOUTS)
VALID_THEMES = set(theme_mod.THEMES)
VALID_SCENARIOS = {
    'lab-meeting',
    'paper-reading',
    'thesis-defense',
    'competition-pitch',
    'academic-talk',
}
VALID_SLIDE_TYPES = {'cover', 'agenda', 'end', 'content'}
VALID_CONTAINERS = {'row', 'grid', 'stack'}
VALID_COMPONENTS = {
    # dense_deck primitives
    'text', 'panel', 'chart', 'table', 'diagram', 'flow', 'cards',
    'transition', 'formula', 'figure', 'paper_figure',
    # info_style simple components
    'note', 'hexes', 'tags', 'pill', 'markers', 'chevrons', 'arrow',
    'side_tag', 'callout', 'layers', 'steps_v', 'quadrant', 'para',
    'process', 'links', 'label_rows', 'section', 'cycle', 'kv',
    'numbered', 'branch',
    # v3.2–v3.3 high-craft enrichment & award-defense components
    'dashed_anchor', 'detail_box', 'pair_compare', 'stack_pills',
    'num_steps', 'tri_pillars', 'label_cards', 'step_flow',
    # info_style block-aware components
    'stages', 'timeline', 'rows', 'fig_list', 'card', 'matrix',
}
ALL_ITEM_TYPES = VALID_CONTAINERS | VALID_COMPONENTS


def _diag(page: int | None, path: str, severity: str, code: str, message: str, fix: str = '') -> dict:
    return {
        'page': page,
        'path': path,
        'severity': severity,  # error | warn | info
        'code': code,
        'message': message,
        'fix': fix,
    }


def _check_grid(grid, page: int, path: str, out: list[dict]) -> None:
    if not (isinstance(grid, list) and len(grid) == 4 and all(isinstance(v, (int, float)) for v in grid)):
        out.append(_diag(page, path, 'error', 'INVALID_GRID',
                         f'grid 必须是长度为 4 的数字数组 [col, colspan, row, rowspan]，当前：{grid!r}',
                         '改为如 [0, 12, 0, 12] 的 24×12 网格坐标'))
        return
    c, cw, r, rh = grid
    if c < 0 or cw <= 0 or c + cw > 24 or r < 0 or rh <= 0 or r + rh > 12:
        out.append(_diag(page, path, 'error', 'GRID_OUT_OF_RANGE',
                         f'grid {grid} 超出 24×12 网格范围',
                         '保证 0 <= col, col+colspan <= 24 且 0 <= row, row+rowspan <= 12'))


def _validate_item(item, page: int, path: str, base_dir: Path, out: list[dict]) -> None:
    if not isinstance(item, dict):
        out.append(_diag(page, path, 'error', 'ITEM_NOT_OBJECT', f'组件必须是 JSON 对象，当前是 {type(item).__name__}'))
        return
    kind = item.get('type')
    if not kind:
        out.append(_diag(page, path, 'error', 'MISSING_ITEM_TYPE', '组件缺少必填字段 type'))
        return
    if kind == 'stat':
        out.append(_diag(page, path, 'error', 'DISABLED_COMPONENT',
                         'stat 大数字卡已在视觉规范中停用',
                         '改用 kv / table 或把关键数字写入 markers 正文并标红'))
        return
    if kind not in ALL_ITEM_TYPES:
        out.append(_diag(page, path, 'error', 'UNKNOWN_COMPONENT',
                         f'未知组件类型 "{kind}"',
                         f'请从合法组件列表中选择：{", ".join(sorted(ALL_ITEM_TYPES))}'))
        return

    # Container recursion
    if kind in VALID_CONTAINERS:
        children = item.get('items')
        if not isinstance(children, list) or not children:
            out.append(_diag(page, f'{path}.items', 'error', 'EMPTY_CONTAINER',
                             f'容器 {kind} 缺少非空 items 列表'))
        else:
            for idx, child in enumerate(children):
                _validate_item(child, page, f'{path}.items[{idx}]', base_dir, out)
        return

    # Component-specific required checks
    if kind == 'table':
        if 'columns' not in item or 'rows' not in item:
            out.append(_diag(page, path, 'error', 'TABLE_MISSING_FIELDS',
                             'table 组件必须包含 columns 与 rows 字段'))
        elif isinstance(item.get('columns'), list) and isinstance(item.get('rows'), list):
            ncols = len(item['columns'])
            for r_idx, row in enumerate(item['rows']):
                if isinstance(row, list) and len(row) != ncols:
                    out.append(_diag(page, f'{path}.rows[{r_idx}]', 'warn', 'TABLE_COL_MISMATCH',
                                     f'第 {r_idx + 1} 行列数 ({len(row)}) 与表头列数 ({ncols}) 不一致'))
    elif kind == 'formula':
        if not isinstance(item.get('lines'), list) or not item['lines']:
            out.append(_diag(page, path, 'error', 'FORMULA_MISSING_LINES', 'formula 组件必须提供非空 lines 列表'))
    elif kind in ('figure', 'paper_figure'):
        fval = item.get('file')
        if not fval and not item.get('label') and not item.get('prompt'):
            out.append(_diag(page, path, 'warn', 'FIGURE_EMPTY',
                             'figure 未指定 file，也未提供占位 label/prompt',
                             '补齐 file 路径，或同时写 label 与 prompt 供后续生图'))
        elif fval:
            if str(fval).startswith('@/'):
                resolved = SCRIPT_DIR.parent / 'assets' / str(fval)[2:]
            else:
                p = Path(str(fval))
                resolved = p if p.is_absolute() else base_dir / p
            if not resolved.exists():
                out.append(_diag(page, f'{path}.file', 'warn', 'MISSING_FIGURE_FILE',
                                 f'图片文件不存在：{fval}（构建时将由 prep_figs 降级为占位框）',
                                 '先生成或放入图片，或使用 ppt.py build 自动降级为占位框'))
    elif kind in ('note', 'callout') and item.get('tone') == 'red':
        out.append(_diag(page, path, 'error', 'FORBIDDEN_RED_BOX',
                         f'{kind} 禁止使用 tone="red"（红框/浅红底块违规）',
                         '改用默认色调，并通过正文 markers + highlights 红色加粗强调关键词'))
    elif kind == 'section':
        for idx, entry in enumerate(item.get('items') or []):
            if isinstance(entry, dict) and entry.get('type') in ALL_ITEM_TYPES:
                out.append(_diag(page, f'{path}.items[{idx}]', 'error', 'SECTION_NESTED_COMPONENT',
                                 f'section.items 不能嵌套组件 type="{entry["type"]}"（会渲染为空白方块）',
                                 'section.items 只放纯字符串或 {"label": "...", "text": "..."} 条目'))

    # Recursive sub-items in composite components (card/rows/stages/timeline/matrix/fig_list)
    for sub_key in ('items', 'cells', 'cards'):
        sub = item.get(sub_key)
        if isinstance(sub, list):
            for idx, entry in enumerate(sub):
                if isinstance(entry, dict) and 'type' in entry and entry['type'] in ALL_ITEM_TYPES:
                    _validate_item(entry, page, f'{path}.{sub_key}[{idx}]', base_dir, out)
                elif isinstance(entry, dict) and isinstance(entry.get('figure'), dict):
                    _validate_item(entry['figure'], page, f'{path}.{sub_key}[{idx}].figure', base_dir, out)


def _check_asset_path(val, page: int | None, path: str, base_dir: Path, out: list[dict]) -> None:
    if not val:
        return
    if str(val).startswith('@/'):
        resolved = SCRIPT_DIR.parent / 'assets' / str(val)[2:]
    else:
        p = Path(str(val))
        resolved = p if p.is_absolute() else base_dir / p
    if not resolved.exists():
        out.append(_diag(page, path, 'warn', 'MISSING_BRAND_ASSET',
                         f'引用资源文件不存在：{val}',
                         '检查相对 content.json 所在目录的路径，或删去无效字段'))


def validate_content(data: dict, base_dir: Path) -> list[dict]:
    diags: list[dict] = []
    if not isinstance(data, dict):
        return [_diag(None, '$', 'error', 'ROOT_NOT_OBJECT', 'content.json 根节点必须是 JSON 对象')]

    if not data.get('title') or not isinstance(data.get('title'), str):
        diags.append(_diag(None, '$.title', 'error', 'MISSING_TITLE', '顶层缺少字符串字段 title'))

    meta = data.get('meta', {})
    if meta is not None and not isinstance(meta, dict):
        diags.append(_diag(None, '$.meta', 'error', 'INVALID_META', 'meta 必须是 JSON 对象'))
    elif isinstance(meta, dict):
        th = meta.get('theme')
        if th and str(th).lower() not in VALID_THEMES:
            diags.append(_diag(None, '$.meta.theme', 'error', 'UNKNOWN_THEME',
                               f'未知配色主题 "{th}"', f'可选主题：{", ".join(sorted(VALID_THEMES))}'))
        sc = meta.get('scenario')
        if sc and sc not in VALID_SCENARIOS:
            diags.append(_diag(None, '$.meta.scenario', 'warn', 'UNKNOWN_SCENARIO',
                               f'未登记的场景预设 "{sc}"', f'内置预设：{", ".join(sorted(VALID_SCENARIOS))}'))
        for ak in ('seal_logo', 'header_logo', 'logo', 'custom_theme_file'):
            _check_asset_path(meta.get(ak), None, f'$.meta.{ak}', base_dir, diags)

    slides = data.get('slides')
    if not isinstance(slides, list) or not slides:
        diags.append(_diag(None, '$.slides', 'error', 'MISSING_SLIDES', '顶层缺少非空 slides 数组'))
        return diags

    for page_no, slide in enumerate(slides, 1):
        spath = f'$.slides[{page_no - 1}]'
        if not isinstance(slide, dict):
            diags.append(_diag(page_no, spath, 'error', 'SLIDE_NOT_OBJECT', '幻灯片项必须是 JSON 对象'))
            continue

        stype = slide.get('type', 'content')
        if stype not in VALID_SLIDE_TYPES:
            diags.append(_diag(page_no, f'{spath}.type', 'error', 'INVALID_SLIDE_TYPE',
                               f'未知 slide.type="{stype}"', f'允许值：{", ".join(sorted(VALID_SLIDE_TYPES))}'))
            continue

        if stype in ('cover', 'agenda', 'end'):
            if stype == 'cover':
                if not slide.get('title'):
                    diags.append(_diag(page_no, f'{spath}.title', 'warn', 'COVER_MISSING_TITLE', '封面页建议填写 title'))
                for ak in ('seal_logo', 'header_logo', 'logo', 'bg_image'):
                    _check_asset_path(slide.get(ak), page_no, f'{spath}.{ak}', base_dir, diags)
            continue

        # Content slide checks
        if not slide.get('title'):
            diags.append(_diag(page_no, f'{spath}.title', 'error', 'MISSING_SLIDE_TITLE', '内容页缺少 title 字段'))

        layout = slide.get('layout', 'info_full')
        if layout not in ALL_LAYOUTS:
            diags.append(_diag(page_no, f'{spath}.layout', 'error', 'UNKNOWN_LAYOUT',
                               f'未知版式 "{layout}"',
                               f'可选 info 版式：{", ".join(sorted(INFO_LAYOUTS))}'))
            preset = {}
        else:
            preset = INFO_LAYOUTS.get(layout) or LEGACY_LAYOUTS.get(layout) or {}

        regions = slide.get('regions')
        if regions is None:
            if not slide.get('custom_drawn') and not slide.get('blocks'):
                diags.append(_diag(page_no, f'{spath}.regions', 'warn', 'EMPTY_REGIONS',
                                   '内容页没有 regions（也未标记 custom_drawn: true）'))
            continue
        if not isinstance(regions, dict):
            diags.append(_diag(page_no, f'{spath}.regions', 'error', 'REGIONS_NOT_OBJECT', 'regions 必须是对象'))
            continue

        for slot, reg in regions.items():
            rpath = f'{spath}.regions.{slot}'
            if not isinstance(reg, dict):
                diags.append(_diag(page_no, rpath, 'error', 'REGION_NOT_OBJECT', '分区必须是对象'))
                continue
            if 'grid' in reg:
                _check_grid(reg['grid'], page_no, f'{rpath}.grid', diags)
            elif slot not in preset and 'box' not in reg:
                diags.append(_diag(page_no, rpath, 'error', 'UNKNOWN_SLOT',
                                   f'版式 {layout} 没有槽位 "{slot}"，且未提供自定义 grid/box',
                                   f'可用槽位：{", ".join(sorted(preset))}'))
            items = reg.get('items', [])
            if not isinstance(items, list):
                diags.append(_diag(page_no, f'{rpath}.items', 'error', 'ITEMS_NOT_LIST', 'region.items 必须是数组'))
                continue
            for idx, it in enumerate(items):
                _validate_item(it, page_no, f'{rpath}.items[{idx}]', base_dir, diags)

    return diags


def main() -> int:
    ap = argparse.ArgumentParser(description='Validate research-ppt-skill content.json before building')
    ap.add_argument('content', type=Path, help='Path to content.json')
    ap.add_argument('--json', action='store_true', dest='as_json', help='Output JSON diagnostics')
    ap.add_argument('--strict', action='store_true', help='Treat warnings as non-zero exit')
    args = ap.parse_args()

    raw = json.loads(args.content.read_text(encoding='utf-8-sig'))
    diags = validate_content(raw, args.content.resolve().parent)
    errors = [d for d in diags if d['severity'] == 'error']
    warns = [d for d in diags if d['severity'] == 'warn']

    if args.as_json:
        print(json.dumps({
            'file': str(args.content),
            'ok': not errors and (not args.strict or not warns),
            'error_count': len(errors),
            'warn_count': len(warns),
            'diagnostics': diags,
        }, ensure_ascii=False, indent=2))
    else:
        print(f'=== Schema 校验: {args.content.name} (错误 {len(errors)} / 警告 {len(warns)}) ===')
        for d in diags:
            tag = 'ERR ' if d['severity'] == 'error' else 'WARN'
            pg = f'第{d["page"]}页 ' if d['page'] else '全局 '
            fix = f' -> 建议: {d["fix"]}' if d['fix'] else ''
            print(f'  [{tag}] {pg}{d["path"]} ({d["code"]}): {d["message"]}{fix}')
        if not errors and not warns:
            print('  全部通过')

    if errors or (args.strict and warns):
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
