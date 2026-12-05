#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2D white-gutter subpanel splitter and grid repacker for dense multi-panel academic figures.

Solves two frequent thesis/paper defense problems without writing one-off crop scripts:
1. Horizontal 3+ panel PDF figures (e.g. (a)(b)(c) P-P curves) -> split into standalone PNGs
   for `info_three` / individual zoomed slides.
2. Dense 2x3 / 3x2 / 1x6 multi-panel scatter/matrix grids -> split panels and optionally
   repack into a wider 2x2 or 3x2 canvas so axes labels remain crisp on stage.

Usage:
    python scripts/split_fig.py fig3-2.png --outdir figs_split --cols 3
    python scripts/split_fig.py fig4-3.png --outdir figs_split --cols 2 --rows 3 --repack 2x2
    python scripts/split_fig.py wide_panel.png --outdir figs_split --auto --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops


def trim_white(im: Image.Image, thresh: int = 12, pad: int = 8) -> Image.Image:
    rgb = im.convert('RGB')
    bg = Image.new('RGB', rgb.size, (255, 255, 255))
    diff = ImageChops.difference(rgb, bg).convert('L')
    mask = diff.point(lambda v: 255 if v > thresh else 0)
    box = mask.getbbox()
    if box is None:
        return rgb
    l = max(0, box[0] - pad)
    t = max(0, box[1] - pad)
    r = min(rgb.width, box[2] + pad)
    b = min(rgb.height, box[3] + pad)
    return rgb.crop((l, t, r, b))


def _find_gutters(gray: np.ndarray, axis: int, ink_val: int = 238,
                  max_ink_ratio: float = 0.005, min_gap_px: int = 10) -> list[tuple[int, int]]:
    """Find contiguous blank stripes along rows (axis=1) or columns (axis=0)."""
    other = gray.shape[1] if axis == 1 else gray.shape[0]
    ink_counts = (gray < ink_val).sum(axis=axis)
    blank = ink_counts <= max(2, int(other * max_ink_ratio))
    gaps: list[tuple[int, int]] = []
    start = None
    for idx, flag in enumerate(blank):
        if flag and start is None:
            start = idx
        elif not flag and start is not None:
            if idx - start >= min_gap_px:
                gaps.append((start, idx))
            start = None
    if start is not None and len(blank) - start >= min_gap_px:
        gaps.append((start, len(blank)))
    return gaps


def _pick_cuts(length: int, gaps: list[tuple[int, int]], count: int | None,
               min_frac: float = 0.14) -> list[int]:
    inner = [(a, b) for a, b in gaps if a > length * 0.08 and b < length * 0.92]
    if count is not None:
        if count <= 1:
            return []
        cuts: list[int] = []
        for k in range(1, count):
            target = length * k / count
            win = length * 0.16
            cands = [(a, b) for a, b in inner if abs((a + b) / 2 - target) <= win]
            if cands:
                best = max(cands, key=lambda g: g[1] - g[0])
                cuts.append((best[0] + best[1]) // 2)
            else:
                cuts.append(int(round(target)))
        return sorted(set(cuts))

    cuts = []
    for a, b in sorted(inner, key=lambda g: g[1] - g[0], reverse=True):
        mid = (a + b) // 2
        if all(abs(mid - c) >= length * min_frac for c in cuts):
            cuts.append(mid)
        if len(cuts) >= 4:
            break
    return sorted(cuts)


def split_image_grid(image_path: Path, outdir: Path, *, cols: int | None = None,
                     rows: int | None = None, auto: bool = False,
                     thresh: int = 12, pad: int = 8) -> dict:
    im = trim_white(Image.open(image_path), thresh=thresh, pad=pad)
    gray = np.array(im.convert('L'))
    w, h = im.size

    if auto and cols is None and rows is None:
        v_gaps = _find_gutters(gray, axis=0, min_gap_px=max(12, int(w * 0.012)))
        h_gaps = _find_gutters(gray, axis=1, min_gap_px=max(12, int(h * 0.012)))
        x_cuts = _pick_cuts(w, v_gaps, None)
        y_cuts = _pick_cuts(h, h_gaps, None)
    else:
        x_cuts = _pick_cuts(w, _find_gutters(gray, axis=0), cols) if (cols and cols > 1) else []
        y_cuts = _pick_cuts(h, _find_gutters(gray, axis=1), rows) if (rows and rows > 1) else []

    xs = [0] + x_cuts + [w]
    ys = [0] + y_cuts + [h]
    outdir.mkdir(parents=True, exist_ok=True)
    stem = image_path.stem
    panels: list[dict] = []
    idx = 0
    for r_i in range(len(ys) - 1):
        for c_i in range(len(xs) - 1):
            idx += 1
            box = (max(0, xs[c_i] - 2), max(0, ys[r_i] - 2), min(w, xs[c_i + 1] + 2), min(h, ys[r_i + 1] + 2))
            crop = trim_white(im.crop(box), thresh=thresh, pad=pad)
            dst = outdir / f'{stem}_p{idx}.png'
            crop.save(dst, optimize=True)
            panels.append({
                'index': idx,
                'row': r_i + 1,
                'col': c_i + 1,
                'file': str(dst),
                'width_px': crop.width,
                'height_px': crop.height,
                'aspect': round(crop.width / max(crop.height, 1), 2),
            })
    return {
        'source': str(image_path),
        'source_px': [w, h],
        'grid': [len(ys) - 1, len(xs) - 1],
        'panels': panels,
    }


def repack_panels(panel_files: list[Path], out_file: Path, *, rows: int, cols: int, gap: int = 20) -> dict:
    imgs = [Image.open(p).convert('RGB') for p in panel_files[:rows * cols]]
    if not imgs:
        raise ValueError('没有可供重排的子图面板')
    cell_w = max(im.width for im in imgs)
    cell_h = max(im.height for im in imgs)
    canvas_w = cols * cell_w + (cols - 1) * gap
    canvas_h = rows * cell_h + (rows - 1) * gap
    canvas = Image.new('RGB', (canvas_w, canvas_h), (255, 255, 255))
    for i, im in enumerate(imgs):
        r, c = divmod(i, cols)
        x = c * (cell_w + gap) + (cell_w - im.width) // 2
        y = r * (cell_h + gap) + (cell_h - im.height) // 2
        canvas.paste(im, (x, y))
    out_file.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_file, optimize=True)
    return {
        'file': str(out_file),
        'grid': f'{rows}x{cols}',
        'width_px': canvas_w,
        'height_px': canvas_h,
        'aspect': round(canvas_w / max(canvas_h, 1), 2),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description='二维留白切分多面板科研图，并可选重排为 2x2 / 3x2 网格')
    ap.add_argument('image', type=Path)
    ap.add_argument('--outdir', '-o', type=Path, required=True)
    ap.add_argument('--cols', type=int, default=None, help='横向切分列数')
    ap.add_argument('--rows', type=int, default=None, help='纵向切分行数')
    ap.add_argument('--auto', action='store_true', help='按二维留白自动检测横纵子图边界')
    ap.add_argument('--repack', default=None, help='将切出面板重排为 RxC 网格，如 2x2 或 3x2')
    ap.add_argument('--gap', type=int, default=20)
    ap.add_argument('--thresh', type=int, default=12)
    ap.add_argument('--pad', type=int, default=8)
    ap.add_argument('--json', action='store_true', dest='as_json')
    args = ap.parse_args()

    res = split_image_grid(
        args.image, args.outdir, cols=args.cols, rows=args.rows,
        auto=args.auto or (args.cols is None and args.rows is None),
        thresh=args.thresh, pad=args.pad,
    )
    if args.repack:
        parts = args.repack.lower().split('x')
        if len(parts) != 2 or not all(p.isdigit() for p in parts):
            raise SystemExit(f'--repack 格式应为 RxC（如 2x2），当前：{args.repack}')
        r_n, c_n = int(parts[0]), int(parts[1])
        repack_dst = args.outdir / f'{args.image.stem}_repack_{r_n}x{c_n}.png'
        res['repack'] = repack_panels([Path(p['file']) for p in res['panels']], repack_dst, rows=r_n, cols=c_n, gap=args.gap)

    if args.as_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f'Split {args.image.name} -> {len(res["panels"])} panels ({res["grid"][0]}x{res["grid"][1]}) in {args.outdir}')
        if 'repack' in res:
            rp = res['repack']
            print(f'Repacked {rp["grid"]} -> {rp["file"]} ({rp["width_px"]}x{rp["height_px"]}, aspect={rp["aspect"]})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
