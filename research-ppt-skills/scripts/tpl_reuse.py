#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""已有 .pptx 模板增量编辑工具：按形状名定位、保留原字体属性改字、安全替换图片、重排/删除幻灯片。

适用场景：用户提供了单位/学校/比赛成品 `.pptx` 母版，要求保留原封面与母版视觉，只替换内容与插入自绘页
（参考 pitfalls 见 references/template-reuse.md）。不耦合任何特定项目或硬编码文案。
"""
from __future__ import annotations

import copy
import os
from pathlib import Path

from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from pptx.util import Pt


def iter_shapes(shapes):
    """递归展开组合（GROUP）里的子形状。"""
    for s in shapes:
        yield s
        if s.shape_type == 6:  # MSO_SHAPE_TYPE.GROUP
            yield from iter_shapes(s.shapes)


def named(slide, name: str):
    return [s for s in iter_shapes(slide.shapes) if s.name == name]


def by_name(slide, name: str, required: bool = False):
    got = named(slide, name)
    if got:
        return got[0]
    if required:
        avail = [(i, s.name) for i, s in enumerate(slide.shapes)]
        raise KeyError(f'模板页面未找到名为 {name!r} 的形状，现有形状：{avail}')
    return None


def set_text(shape, text: str, size: float | None = None, color: str | None = None,
             bold: bool | None = None, align=None):
    """改写文本框内容，默认沿用模板首个 run 的字体/字号/颜色；`\\n` 拆为多个段落。"""
    if shape is None or not getattr(shape, 'has_text_frame', False):
        return None
    tf = shape.text_frame
    tf.word_wrap = True

    proto = None
    for p in tf.paragraphs:
        if p.runs:
            proto = copy.deepcopy(p.runs[0]._r)
            break

    for p in list(tf.paragraphs)[1:]:
        p._p.getparent().remove(p._p)
    p0 = tf.paragraphs[0]
    for r in list(p0.runs):
        r._r.getparent().remove(r._r)
    if align is not None:
        p0.alignment = align

    for i, line in enumerate(text.split('\n')):
        p = p0 if i == 0 else tf.add_paragraph()
        run = p.add_run()
        run.text = line
        if proto is not None:
            r = run._r
            old = r.find(qn('a:rPr'))
            if old is not None:
                r.remove(old)
            pr = proto.find(qn('a:rPr'))
            if pr is not None:
                r.insert(0, copy.deepcopy(pr))
        if size is not None:
            run.font.size = Pt(size)
        if color is not None:
            run.font.color.rgb = RGBColor.from_string(color)
        if bold is not None:
            run.font.bold = bold
    return shape


def set_pic(slide, shape, image_path: str | Path) -> bool:
    """原位替换图片（修改 r:embed），完整保留原框位置、尺寸与裁切参数。"""
    if shape is None or shape.shape_type != 13:
        return False
    _, r_id = slide.part.get_or_add_image_part(str(image_path))
    shape._element.blipFill.blip.rEmbed = r_id
    return True


def replace_all(slide, mapping: dict[str, str]) -> None:
    """按 {形状名: 新文字} 批量替换文本。"""
    for name, txt in mapping.items():
        set_text(by_name(slide, name), txt)


def fill_toc(slide, items, num_style: str = '一二三四五六七八九十') -> None:
    """按模板里 toc-n / toc-title 的先后顺序改写目录条目。"""
    nums = named(slide, 'toc-n')
    titles = named(slide, 'toc-title')
    for i, item in enumerate(items):
        num, title = item if isinstance(item, (tuple, list)) else (None, item)
        if num is None:
            num = num_style[i] if i < len(num_style) else str(i + 1)
        if i < len(nums):
            set_text(nums[i], str(num))
        if i < len(titles):
            set_text(titles[i], str(title))


def keep_slides(prs, indices: list[int] | set[int]) -> None:
    """仅保留指定 0 基下标的幻灯片，同时清理孤立关系。"""
    keep = set(indices)
    lst = prs.slides._sldIdLst
    for i, ent in enumerate(list(lst)):
        if i not in keep:
            prs.part.drop_rel(ent.get(qn('r:id')))
            lst.remove(ent)


def reorder(prs, order: list[int]) -> None:
    """按 0 基索引列表重排当前演示文稿的页面顺序。"""
    lst = prs.slides._sldIdLst
    entries = list(lst)
    assert len(order) == len(entries), f'order 长度 ({len(order)}) 与当前页数 ({len(entries)}) 不一致'
    for e in entries:
        lst.remove(e)
    for i in order:
        lst.append(entries[i])


def renumber_partnames(prs) -> None:
    """删页与增页混用后，先重命名为 tmp 再顺序重编号，避免 PowerPoint 打开提示 XML 重名冲突。"""
    from pptx.opc.packuri import PackURI

    parts = [s.part for s in prs.slides]
    for i, p in enumerate(parts):
        p.partname = PackURI(f'/ppt/slides/tmp{i}.xml')
    for i, p in enumerate(parts, 1):
        p.partname = PackURI(f'/ppt/slides/slide{i}.xml')


def report(prs, path: str | Path) -> None:
    print(f'saved {path}  slides={len(prs.slides)}  size={os.path.getsize(path) / 1024:.0f} KB')
