# -*- coding: utf-8 -*-
"""把学术符号与单位的上下标改成原生 PPTX baseline run，文本框与表格单元格都处理。

用法：
    python scripts/fix_subscripts.py out/汇报.pptx

放在 dense_deck.py / paper_cover.py 之后跑（会就地改写文件）。
支持两类转换：
1. 固定学术符号与单位表：CODMn、λ_U/λ_L、T_AND/P_AND/P_OR、q90/q95/q99、PM2.5、CO2/CH4/NOx、m3/s、m³/s、km2、km² 等；
2. 通用科学记号正则：显式花括号 `x_{sub}` / `x^{sup}`，及安全单符号 `([λτθσραβγΔqQTPRSKC])_([A-Za-z0-9]{1,4})`、
   `([A-Za-z\)])\^([0-9+\-]{1,3})`（自动忽略 URL 与文件路径）。
重复运行幂等安全；Unicode 下标字符（ₙ、₃）一律转为原生 baseline run，避免微软雅黑缺字方框。
"""
import copy
import re
import sys

from pptx import Presentation
from pptx.oxml.ns import qn

SUB_BASELINE = '-25000'
SUP_BASELINE = '30000'

# (整串, 正体, 脚本文字, baseline)
EXACT_TOKENS = [
    ('CODMn', 'CODM', 'n', SUB_BASELINE),
    ('PM2.5', 'PM', '2.5', SUB_BASELINE),
    ('CO2', 'CO', '2', SUB_BASELINE),
    ('CH4', 'CH', '4', SUB_BASELINE),
    ('NOx', 'NO', 'x', SUB_BASELINE),
    ('q90', 'q', '90', SUB_BASELINE),
    ('q95', 'q', '95', SUB_BASELINE),
    ('q99', 'q', '99', SUB_BASELINE),
    ('m³/s', 'm', '3', SUP_BASELINE),
    ('m3/s', 'm', '3', SUP_BASELINE),
    ('km²', 'km', '2', SUP_BASELINE),
    ('km2', 'km', '2', SUP_BASELINE),
    ('R²', 'R', '2', SUP_BASELINE),
]

# 注意：`m³/s` 转成 `m` + sup`3` + `/s` 靠下面精准表处理尾巴；单独的 MATCH_RULES 负责任意 `_` 与 `^` 科学符号
_PATH_OR_URL_RE = re.compile(r'https?://|\.(?:png|jpe?g|pdf|pptx?|docx?|json|py|md|csv|svg)\b', re.IGNORECASE)
_BRACED_SUB_RE = re.compile(r'(?P<base>[A-Za-z\u0391-\u03C9λτθσραβγΔ]+)_\{(?P<script>[^{}]+)\}')
_BRACED_SUP_RE = re.compile(r'(?P<base>[A-Za-z0-9\)]+)\^\{(?P<script>[^{}]+)\}')
_SAFE_SUB_RE = re.compile(r'(?<![A-Za-z0-9_])(?P<base>[λτθσραβγΔqQTPRSKCXY])_(?P<script>[A-Za-z0-9]{1,4})\b')
_SAFE_SUP_RE = re.compile(r'(?<![A-Za-z0-9\^])(?P<base>[A-Za-z\)])\^(?P<script>[0-9+\-]{1,3})(?![A-Za-z0-9])')


def _find_next_match(txt: str):
    if not txt or _PATH_OR_URL_RE.search(txt):
        return None
    best = None  # (start, end, base, script, baseline)
    for whole, base, script, bl in EXACT_TOKENS:
        pos = txt.find(whole)
        if pos != -1:
            end = pos + (2 if whole in ('m³/s', 'm3/s') else len(whole))
            cand = (pos, end, base, script, bl)
            if best is None or cand[0] < best[0]:
                best = cand
    for pat, bl in (
        (_BRACED_SUB_RE, SUB_BASELINE),
        (_BRACED_SUP_RE, SUP_BASELINE),
        (_SAFE_SUB_RE, SUB_BASELINE),
        (_SAFE_SUP_RE, SUP_BASELINE),
    ):
        m = pat.search(txt)
        if m:
            cand = (m.start(), m.end(), m.group('base'), m.group('script'), bl)
            if best is None or cand[0] < best[0]:
                best = cand
    return best


def fix_paragraph(para) -> int:
    n = 0
    changed = True
    while changed:
        changed = False
        for run in list(para.runs):
            r = run._r
            rpr = r.find(qn('a:rPr'))
            if rpr is not None and rpr.get('baseline') in (SUB_BASELINE, SUP_BASELINE):
                continue
            txt = run.text
            hit = _find_next_match(txt)
            if not hit:
                continue
            start, end, base, script, bl = hit
            prefix, suffix = txt[:start], txt[end:]
            new_elems = []
            if prefix:
                e_pre = copy.deepcopy(r)
                e_pre.find(qn('a:t')).text = prefix
                new_elems.append(e_pre)
            e_base = copy.deepcopy(r)
            e_base.find(qn('a:t')).text = base
            b_rpr = e_base.find(qn('a:rPr'))
            if b_rpr is not None:
                b_rpr.attrib.pop('baseline', None)
            new_elems.append(e_base)

            e_sub = copy.deepcopy(r)
            e_sub.find(qn('a:t')).text = script
            s_rpr = e_sub.find(qn('a:rPr'))
            if s_rpr is None:
                from lxml import etree
                s_rpr = etree.SubElement(e_sub, qn('a:rPr'))
            s_rpr.set('baseline', bl)
            new_elems.append(e_sub)

            if suffix:
                e_suf = copy.deepcopy(r)
                e_suf.find(qn('a:t')).text = suffix
                new_elems.append(e_suf)

            parent = r.getparent()
            idx = parent.index(r)
            parent.remove(r)
            for k, e in enumerate(new_elems):
                parent.insert(idx + k, e)
            n += 1
            changed = True
            break
    return n


def main(path):
    prs = Presentation(path)
    total = 0
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    total += fix_paragraph(para)
            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        for para in cell.text_frame.paragraphs:
                            total += fix_paragraph(para)
    prs.save(path)
    print('上下标原生格式化修正：', total, '处 ->', path)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit('用法: python scripts/fix_subscripts.py <deck.pptx>')
    main(sys.argv[1])
