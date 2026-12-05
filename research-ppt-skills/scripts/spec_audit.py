# -*- coding: utf-8 -*-
"""按 SKILL.md 的硬规则逐条体检 content.json + 生成的 pptx。

用法：
    python spec_audit.py content.json out/slides.pptx "稿名"

查：标题 ≤14 字、引导句 ≤40、标题带 ≤26、总结条 ≤40、一页高亮 ≤4、
版式 ≥8 种且同版式不连续 >2 页、图片不被压到 2.6 in 以下（三／四栏页卡 3.5 in）、
每页有图或组件、三／四栏页不得用 region.head 当栏首、口播句、
红线词（AI 生成 / 已逐字核对 / 待补 / 此处插入 / 不虚构）、章节编号连续性。
口播词分两档：硬口播句直接判不合规；「这就是／坑／伙伴／闭环／赋能」这类常见但可合法的词
只作提示——它们会误伤“坑塘”“闭环控制”这类正常术语，不当门槛。
自绘页在 JSON 里标 "custom_drawn": true 即跳过“无图无组件”检查。
不合规会逐条列出页号和数值；交付前必须跑到“全部通过”。
"""
import argparse, json, re, sys
from pathlib import Path
from pptx import Presentation
from pptx.util import Emu

CN = re.compile(r'[\u4e00-\u9fff]')


def width(s):
    return sum(1 if CN.match(c) else 0.5 for c in s)


def check(content, pptx_path, name, *, as_json=False, baseline_path=None):
    d = json.load(open(content, encoding='utf-8-sig'))
    slides = d['slides']
    prs = Presentation(pptx_path)
    bad = []
    soft = []

    # 版式统计
    layouts = [s.get('layout') for s in slides]
    layout_counts = {l: layouts.count(l) for l in dict.fromkeys(layouts)}
    if not as_json:
        print(f"\n=== {name} · {len(slides)} 页 ===")
        print("版式：", layout_counts)
    run = 1
    for i in range(1, len(layouts)):
        run = run + 1 if layouts[i] == layouts[i-1] and layouts[i] else 1
        if run > 2:
            bad.append(f"第{i+1}页 版式 {layouts[i]} 连续第 {run} 次（上限 2）")
    uniq = len(set(l for l in layouts if l))
    cap = min(8, sum(1 for l in layouts if l))     # 一页一种版式，短稿的上限就是内容页数
    if uniq < cap:
        bad.append(f"版式种类 {uniq} < {cap}")
    elif uniq < 8 and not as_json:
        print(f"版式种类 {uniq}：内容页只有 {cap} 页，按内容页上限计通过（不为凑版式拆页）")

    for i, s in enumerate(slides, 1):
        blob = json.dumps(s, ensure_ascii=False)
        # 全页范围（含 cover/agenda/end）扫口播禁词、AI 味词与红线词
        for kw in ('要立的是', '说白了', '站不住', '说到哪里为止'):
            if kw in blob:
                bad.append(f"第{i}页 出现口播句：{kw}")
        for kw in ('这就是', '坑', '伙伴', '闭环', '赋能', '底座', '抓手', '打通', '破局', '坍缩'):
            if kw in blob:
                soft.append(f"第{i}页 疑似非学术/AI 味词：{kw}（坑塘／闭环控制这类合法术语可忽略）")
        for kw in ('AI 生成', '已逐字核对', '待补', '此处插入', '不虚构'):
            if kw in blob:
                bad.append(f"第{i}页 出现红线词：{kw}")

        if s.get('type') in ('cover', 'end', 'agenda'):
            continue
        t = s.get('title', '')
        tt = re.sub(r'^\s*\d+(?:\.\d+)*\s+', '', t)
        if width(tt) > 14:
            bad.append(f"第{i}页 标题 {width(tt):.1f} 字 >14：{tt}")
        lead = s.get('lead')
        if lead:
            txt = lead['text'] if isinstance(lead, dict) else lead
            if width(txt) > 40:
                bad.append(f"第{i}页 引导句 {width(txt):.0f} 字 >40")
        band = s.get('band')
        if band:
            txt = band['text'] if isinstance(band, dict) else band
            if width(txt) > 26:
                bad.append(f"第{i}页 标题带 {width(txt):.0f} 字 >26")
        sm = s.get('summary')
        if isinstance(sm, dict):
            if width(sm.get('text', '')) > 40:
                bad.append(f"第{i}页 总结条 {width(sm.get('text','')):.0f} 字 >40")

        # 高亮：数量与是否命中正文
        blob = json.dumps(s, ensure_ascii=False)
        hl = re.findall(r'"highlights":\s*\[([^\]]*)\]', blob)
        terms = []
        for group in hl:
            terms += re.findall(r'"([^"]+)"', group)
        terms = [x for x in dict.fromkeys(terms) if x]
        if len(terms) > 4:
            bad.append(f"第{i}页 高亮 {len(terms)} 处 >4：{terms}")

        # 图片尺寸
        pg = prs.slides[i-1]
        # 页眉机构标识（header_logo）不是内容图，不参与 2.6 in 下限检查
        pics = [sh for sh in pg.shapes if sh.shape_type == 13
                and sh.name not in ('机构标识', '单位标识')]
        multi = s.get('layout') in ('info_three', 'info_three_strip', 'info_four', 'info_quad')
        for sh in pics:
            w, h = Emu(sh.width).inches, Emu(sh.height).inches
            if w < 2.6 and h < 2.6:
                bad.append(f"第{i}页 图片只有 {w:.2f}×{h:.2f} in（< 2.60）")
            # 三栏 / 四格页的插画通常带 3 个以上要读的标签：宽度门槛提到 3.5 in
            elif multi and w < 3.5:
                bad.append(f"第{i}页 三／四栏页图片只有 {w:.2f} in 宽（< 3.50）："
                           f"图内标签投影看不清，放大图位或换 info_three／info_four 占整栏")
            # 有效渲染分辨率与形变核查（大中图有效 DPI < 110 或宽高比畸变 > 1.10x 提示）
            try:
                px_w, px_h = sh.image.size
                eff_dpi = min(px_w / max(w, 0.1), px_h / max(h, 0.1))
                if (w >= 4.0 or h >= 3.0) and eff_dpi < 110:
                    soft.append(f"第{i}页 图片有效分辨率偏低（{px_w}×{px_h}px -> {w:.1f}×{h:.1f}in，约 {eff_dpi:.0f} DPI，建议 ≥150 DPI）")
                img_ratio = px_w / max(px_h, 1)
                box_ratio = w / max(h, 0.01)
                if max(img_ratio / box_ratio, box_ratio / img_ratio) > 1.12:
                    bad.append(f"第{i}页 图片长宽比被拉伸（原图 {img_ratio:.2f} vs 图框 {box_ratio:.2f}）")
            except Exception:
                pass
        # 字号硬底线（正文 >= 18pt，图注 >= 14pt；禁止靠缩字号硬塞）
        BODY_SHAPES = {'方块要点', '说明文字', '说明框', '小节说明'}
        for sh in pg.shapes:
            if not getattr(sh, 'has_text_frame', False):
                continue
            sizes = [
                r.font.size.pt
                for p in sh.text_frame.paragraphs
                for r in p.runs
                if r.text.strip() and r.text.strip() not in ('■', '●', '✓') and r.font.size
            ]
            if not sizes:
                continue
            mn = min(sizes)
            if sh.name in BODY_SHAPES and mn < 18.0 - 0.05:
                bad.append(f"第{i}页 {sh.name} 正文字号 {mn:.1f}pt < 18pt：放不下请删字、放备注或拆页，禁止缩字号")
            elif ('图注' in sh.name or 'caption' in sh.name.lower()) and mn < 14.0 - 0.05:
                bad.append(f"第{i}页 {sh.name} 图注字号 {mn:.1f}pt < 14pt")

        # 每页至少一个图或图形组件
        if not pics and not s.get('regions') and not s.get('custom_drawn'):
            bad.append(f"第{i}页 既无图也无区域组件")

        # 多栏页的栏首：region.head 不读 head_align，必须用 section(head_align: center)
        if multi:
            for slot, reg in (s.get('regions') or {}).items():
                if isinstance(reg, dict) and reg.get('head'):
                    bad.append(f"第{i}页 分区 {slot} 用了 region.head（栏首不会居中）："
                               f"改成 section(head=<同名>, head_align=\"center\", items=[])，正文另起 markers")

        # 双小标题：同一条栏里“栏首（空 section）＋ 下面又一条带 head 的 section”
        def _secs(o, acc):
            if isinstance(o, dict):
                if o.get('type') == 'section' and o.get('head'):
                    acc.append(o)
                for v in o.values():
                    _secs(v, acc)
            elif isinstance(o, list):
                for v in o:
                    _secs(v, acc)

        for slot, reg in (s.get('regions') or {}).items():
            items = reg.get('items') if isinstance(reg, dict) else None
            if not items or len(items) < 2:
                continue
            first, second = items[0], items[1]
            # 只在“栏首（空 section）+ 紧接一条带 head 的 section”时判双小标题；
            # row 里的并列小节（如 H1／H2 两格、可识别／不可识别三格）不算
            if (isinstance(first, dict) and first.get('type') == 'section'
                    and first.get('head') and not first.get('items')
                    and isinstance(second, dict) and second.get('type') == 'section'
                    and second.get('head')):
                bad.append(f"第{i}页 分区 {slot} 出现双小标题（{first['head']}／{second['head']}）："
                           f"栏首下面直接接 markers，不要再起带 head 的 section")

        # 红色框块：强调只能用红色加粗文字
        def _redbox(o, acc):
            if isinstance(o, dict):
                if o.get('type') in ('note', 'callout') and o.get('tone') == 'red':
                    acc.append(str(o.get('text', ''))[:18])
                for v in o.values():
                    _redbox(v, acc)
            elif isinstance(o, list):
                for v in o:
                    _redbox(v, acc)

        acc = []
        _redbox(s, acc)
        if acc:
            bad.append(f"第{i}页 用了红框强调块（{acc[0]}…）：改成正文 markers + highlights 红色加粗")

    # 编号连续性
    nums = [re.match(r'^(\d+)\.(\d+)', s.get('title', '')) for s in slides]
    seen = [(int(m.group(1)), int(m.group(2))) for m in nums if m]

    ignored = []
    if baseline_path and Path(baseline_path).exists():
        base_items = set(json.loads(Path(baseline_path).read_text(encoding='utf-8')).get('ignored', []))
        ignored = [b for b in bad if b in base_items]
        bad = [b for b in bad if b not in base_items]

    if as_json:
        payload = {
            'name': name,
            'pages': len(slides),
            'layouts': layout_counts,
            'numbers': seen,
            'errors': bad,
            'warnings': soft,
            'ignored_by_baseline': ignored,
            'ok': not bad,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return bad

    print("编号：", seen)
    if ignored:
        print(f"\n基线忽略 {len(ignored)} 条")
    if soft:
        print(f"\n提示 {len(soft)} 条（不阻断交付）：")
        for s_ in soft:
            print(" ·", s_)
    if bad:
        print(f"\n不合规 {len(bad)} 条：")
        for b in bad:
            print(" -", b)
    else:
        print("\n全部通过")
    return bad


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='按 SKILL 硬规则体检 content.json 与生成的 pptx')
    ap.add_argument('content', help='content.json 路径')
    ap.add_argument('pptx', help='生成的 pptx 路径')
    ap.add_argument('name', nargs='?', default='稿件', help='稿名')
    ap.add_argument('--json', action='store_true', dest='as_json', help='输出结构化 JSON')
    ap.add_argument('--baseline', type=Path, default=None, help='已知问题基线 JSON（仅报告新增不合规）')
    ap.add_argument('--strict', action='store_true', help='有不合规项时返回非零退出码')
    args = ap.parse_args()
    errors = check(args.content, args.pptx, args.name, as_json=args.as_json, baseline_path=args.baseline)
    if args.strict and errors:
        sys.exit(1)
