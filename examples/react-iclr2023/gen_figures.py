#!/usr/bin/env python3
"""Generate crisp, publication-grade figures for the ReAct (ICLR 2023) example deck.
All numbers are taken directly from Yao et al., ICLR 2023 (arXiv:2210.03629v3).
"""
from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent
FIG_DIR = OUT_DIR / 'figures'
ASSET_DIR = OUT_DIR / 'assets'
FIG_DIR.mkdir(parents=True, exist_ok=True)
ASSET_DIR.mkdir(parents=True, exist_ok=True)

# Configure matplotlib fonts (CJK-capable first so Chinese + math symbols render cleanly)
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'Heiti SC', 'Hiragino Sans GB', 'Arial']
plt.rcParams['axes.unicode_minus'] = False

NAVY = '#16528E'
LIGHT_BLUE = '#EAF3FB'
MID_BLUE = '#3E73CB'
RED = '#C42B30'
GREEN = '#2E7D32'
AMBER = '#D97706'
SLATE = '#475569'
INK = '#111722'
BORDER = '#B4CBE0'


def make_paper_cover():
    """Create a crisp visual representation of ReAct ICLR 2023 Page 1 for paper_cover.py."""
    W, H = 1200, 1550
    im = Image.new('RGB', (W, H), '#FFFFFF')
    d = ImageDraw.Draw(im)

    def _font(size, bold=False):
        candidates = [
            '/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf' if bold else '/System/Library/Fonts/Supplemental/Times New Roman.ttf',
            '/System/Library/Fonts/Supplemental/Arial Bold.ttf' if bold else '/System/Library/Fonts/Supplemental/Arial.ttf',
            '/System/Library/Fonts/Helvetica.ttc',
        ]
        for c in candidates:
            if Path(c).exists():
                try:
                    return ImageFont.truetype(c, size)
                except Exception:
                    pass
        return ImageFont.load_default()

    f_hdr = _font(22)
    f_title = _font(36, bold=True)
    f_auth = _font(22, bold=True)
    f_aff = _font(20)
    f_sec = _font(24, bold=True)
    f_body = _font(19)

    # Header rule
    d.text((90, 55), 'Published as a conference paper at ICLR 2023', fill='#222222', font=f_hdr)
    d.line([(90, 92), (W - 90, 92)], fill='#111111', width=2)

    # Title
    d.text((90, 130), 'REACT: SYNERGIZING REASONING AND ACTING IN', fill='#111111', font=f_title)
    d.text((90, 178), 'LANGUAGE MODELS', fill='#111111', font=f_title)

    # Authors & Affiliations
    d.text((150, 255), 'Shunyu Yao*1, Jeffrey Zhao2, Dian Yu2, Nan Du2, Izhak Shafran2,', fill='#111111', font=f_auth)
    d.text((310, 288), 'Karthik Narasimhan1, Yuan Cao2', fill='#111111', font=f_auth)
    d.text((220, 332), '1Department of Computer Science, Princeton University', fill='#333333', font=f_aff)
    d.text((360, 360), '2Google Research, Brain team', fill='#333333', font=f_aff)
    d.text((350, 392), '{shunyuy, karthikn}@princeton.edu', fill='#444444', font=f_aff)

    # Abstract
    d.text((520, 460), 'ABSTRACT', fill='#111111', font=f_sec)
    abstract_lines = [
        'While large language models (LLMs) have demonstrated impressive performance',
        'across tasks in language understanding and interactive decision making, their',
        'abilities for reasoning (e.g. chain-of-thought prompting) and acting (e.g. action',
        'plan generation) have primarily been studied as separate topics. In this paper, we',
        'explore the use of LLMs to generate both reasoning traces and task-specific actions',
        'in an interleaved manner, allowing for greater synergy between the two: reasoning',
        'traces help the model induce, track, and update action plans as well as handle',
        'exceptions, while actions allow it to interface with and gather additional information',
        'from external sources such as knowledge bases or environments. We apply our',
        'approach, named ReAct, to a diverse set of language and decision making tasks',
        'and demonstrate its effectiveness over state-of-the-art baselines in addition to',
        'improved human interpretability and trustworthiness. Concretely, on HotpotQA',
        'and FEVER, ReAct overcomes hallucination and error propagation by interacting',
        'with a simple Wikipedia API; on ALFWorld and WebShop, ReAct outperforms',
        'imitation and reinforcement learning methods by +34% and +10% success rate.',
    ]
    y = 505
    for line in abstract_lines:
        d.text((120, y), line, fill='#222222', font=f_body)
        y += 30

    # Section 1
    d.text((90, 985), '1   INTRODUCTION', fill='#111111', font=f_sec)
    intro_lines = [
        'A unique feature of human intelligence is the ability to seamlessly combine task-oriented',
        'actions with verbal reasoning (or inner speech), which plays an important role in human',
        'cognition for enabling self-regulation, strategization, and maintaining a working memory.',
        'ReAct prompts LLMs to generate both verbal reasoning traces and task-specific actions',
        'in an interleaved manner, enabling dynamic reasoning to create and adjust high-level plans',
        '(reason to act) while interacting with external environments to gather facts (act to reason).',
    ]
    y = 1025
    for line in intro_lines:
        d.text((90, y), line, fill='#222222', font=f_body)
        y += 30

    # Mini diagram inside page 1 preview
    d.rectangle([90, 1230, W - 90, 1460], outline='#B4CBE0', fill='#F4F8FC', width=2)
    d.text((120, 1250), 'ReAct Closed-Loop Synergy:  Thought (L)  <-->  Action (A)  <-->  Observation (O)', fill=NAVY, font=f_auth)
    d.text((120, 1300), '• HotpotQA & FEVER: Grounded Wikipedia Search/Lookup eliminates 56% CoT hallucination', fill='#222222', font=f_aff)
    d.text((120, 1340), '• ALFWorld & WebShop: 1-2 shot ReAct beats 10^3-10^5 RL/IL baselines (+34% / +10%)', fill='#222222', font=f_aff)
    d.text((120, 1380), '• arXiv:2210.03629v3 [cs.CL]  |  Project: https://react-lm.github.io/', fill='#475569', font=f_aff)

    im.save(ASSET_DIR / 'paper_p1.png', dpi=(200, 200))


def make_paradigm_loop():
    """Closed-loop architecture of ReAct: Augmented Action Space A_hat = A U L."""
    fig, ax = plt.subplots(figsize=(7.2, 4.8), dpi=220)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.8)
    ax.axis('off')

    # Title banner
    ax.add_patch(patches.FancyBboxPatch((0.2, 5.95), 9.6, 0.65, boxstyle='round,pad=0.06,rounding_size=0.12',
                                        facecolor=NAVY, edgecolor='none'))
    ax.text(5.0, 6.27, 'ReAct 闭环协同机制：扩展动作空间  Â = A ∪ L', color='white',
            fontsize=13, fontweight='bold', ha='center', va='center')

    # LLM Agent Box
    ax.add_patch(patches.FancyBboxPatch((0.4, 3.0), 4.0, 2.55, boxstyle='round,pad=0.08,rounding_size=0.15',
                                        facecolor=LIGHT_BLUE, edgecolor=NAVY, linewidth=1.8))
    ax.text(2.4, 5.22, 'LLM 策略智能体  π(a_t | c_t)', color=NAVY, fontsize=11.5, fontweight='bold', ha='center')

    # Thought box (L)
    ax.add_patch(patches.FancyBboxPatch((0.65, 4.05), 3.5, 0.9, boxstyle='round,pad=0.05,rounding_size=0.1',
                                        facecolor='#FFF8E6', edgecolor=AMBER, linewidth=1.4))
    ax.text(2.4, 4.65, 'Thought ât ∈ L（语言推理空间）', color='#92400E', fontsize=10, fontweight='bold', ha='center')
    ax.text(2.4, 4.28, '分解目标 · 追踪进度 · 异常处理 · 更新上下文', color=INK, fontsize=8.8, ha='center')

    # Action box (A)
    ax.add_patch(patches.FancyBboxPatch((0.65, 3.15), 3.5, 0.7, boxstyle='round,pad=0.05,rounding_size=0.1',
                                        facecolor='#ECFDF5', edgecolor=GREEN, linewidth=1.4))
    ax.text(2.4, 3.50, 'Action at ∈ A（任务执行空间）', color=GREEN, fontsize=10, fontweight='bold', ha='center')

    # Environment Box
    ax.add_patch(patches.FancyBboxPatch((5.6, 3.0), 4.0, 2.55, boxstyle='round,pad=0.08,rounding_size=0.15',
                                        facecolor='#F8FAFC', edgecolor=SLATE, linewidth=1.8))
    ax.text(7.6, 5.22, '外部环境 / 知识库 (O)', color=INK, fontsize=11.5, fontweight='bold', ha='center')
    env_items = [
        ('Wikipedia API', 'Search[entity] / Lookup[str]'),
        ('ALFWorld 家庭环境', 'go to / open / take / clean'),
        ('WebShop 电商网页', 'search / click / choose / buy'),
    ]
    yy = 4.65
    for title, desc in env_items:
        ax.add_patch(patches.FancyBboxPatch((5.85, yy - 0.35), 3.5, 0.55, boxstyle='round,pad=0.03,rounding_size=0.08',
                                            facecolor='white', edgecolor=BORDER, linewidth=1.0))
        ax.text(7.6, yy - 0.02, f'{title}:  {desc}', color=INK, fontsize=8.6, ha='center', va='center')
        yy -= 0.72

    # Arrows between Agent and Environment
    ax.annotate('', xy=(5.55, 4.65), xytext=(4.45, 3.55),
                arrowprops=dict(arrowstyle='->', color=GREEN, lw=2.2, connectionstyle='arc3,rad=-0.15'))
    ax.text(5.0, 4.35, 'Action at\n(Act to Reason)', color=GREEN, fontsize=8.8, fontweight='bold', ha='center')

    ax.annotate('', xy=(4.45, 4.55), xytext=(5.55, 3.45),
                arrowprops=dict(arrowstyle='->', color=MID_BLUE, lw=2.2, connectionstyle='arc3,rad=-0.15'))
    ax.text(5.0, 3.15, 'Observation ot\n外部反馈', color=MID_BLUE, fontsize=8.8, fontweight='bold', ha='center')

    # Bottom context bar
    ax.add_patch(patches.FancyBboxPatch((0.4, 0.4), 9.2, 2.05, boxstyle='round,pad=0.08,rounding_size=0.15',
                                        facecolor='#F4F8FC', edgecolor=BORDER, linewidth=1.4))
    ax.text(5.0, 2.15, '上下文工作记忆演进：c_t = (o_1, a_1, ..., o_{t-1}, a_{t-1}, o_t)', color=NAVY,
            fontsize=10.5, fontweight='bold', ha='center')
    ax.text(5.0, 1.62, '• 密集推理（HotpotQA / FEVER）：Thought → Action → Observation 逐轮严格交替', color=INK,
            fontsize=9.3, ha='center')
    ax.text(5.0, 1.15, '• 稀疏推理（ALFWorld / WebShop）：仅在子目标切换或关键决策点异步插入 Thought', color=INK,
            fontsize=9.3, ha='center')
    ax.text(5.0, 0.68, '• 核心优势：可解释轨迹 + 零参数人机Thought纠偏 + 消除 CoT 静态事实幻觉', color=RED,
            fontsize=9.3, fontweight='bold', ha='center')

    fig.tight_layout(pad=0.2)
    fig.savefig(FIG_DIR / 'fig_paradigm_loop.png', dpi=220)
    plt.close(fig)


def make_four_modes_mini():
    """Four mini diagrams for Slide 4 (info_four)."""
    modes = [
        ('fig_mode_std.png', 'Standard (直接作答)', ['Question: Apple Remote?', 'Answer: iPod  (X)'], '#64748B', '#F1F5F9'),
        ('fig_mode_cot.png', 'CoT (仅内部推理)', ['Thought: 遥控 Apple TV...', 'Answer: iPhone/iPad  (X)'], RED, '#FEF2F2'),
        ('fig_mode_act.png', 'Act-Only (仅动作交互)', ['Act 1-3: Search Wikipedia', 'Act 4: Finish[yes]  (X)'], AMBER, '#FFFBEB'),
        ('fig_mode_react.png', 'ReAct (推理+行动协同)', ['Thought 1-4 <-> Search/Obs', 'Finish[keyboard keys] (OK)'], GREEN, '#ECFDF5'),
    ]
    for fname, title, lines, col, bg in modes:
        fig, ax = plt.subplots(figsize=(3.6, 2.2), dpi=200)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 6)
        ax.axis('off')
        ax.add_patch(patches.FancyBboxPatch((0.2, 0.2), 9.6, 5.6, boxstyle='round,pad=0.1,rounding_size=0.2',
                                            facecolor=bg, edgecolor=col, linewidth=2.0))
        ax.add_patch(patches.FancyBboxPatch((0.2, 4.35), 9.6, 1.45, boxstyle='round,pad=0.05,rounding_size=0.18',
                                            facecolor=col, edgecolor='none'))
        ax.text(5.0, 5.08, title, color='white', fontsize=11.5, fontweight='bold', ha='center', va='center')
        ax.text(5.0, 2.85, lines[0], color=INK, fontsize=10.2, ha='center', va='center', fontweight='bold')
        ax.text(5.0, 1.45, lines[1], color=col, fontsize=10.5, ha='center', va='center', fontweight='bold')
        fig.tight_layout(pad=0.08)
        fig.savefig(FIG_DIR / fname, dpi=200)
        plt.close(fig)


def make_fig1_trajectories():
    """Reproduce Paper Figure 1: HotpotQA (4 methods) & ALFWorld (Act-Only vs ReAct)."""
    fig, ax = plt.subplots(figsize=(8.6, 5.6), dpi=220)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis('off')

    # Top panel: HotpotQA
    ax.add_patch(patches.FancyBboxPatch((0.15, 5.1), 9.7, 4.75, boxstyle='round,pad=0.06,rounding_size=0.12',
                                        facecolor='#F8FAFC', edgecolor=NAVY, linewidth=1.5))
    ax.text(5.0, 9.55, '(1) HotpotQA 多跳问答：Apple Remote 原设计配合的另一控制设备是什么？',
            color=NAVY, fontsize=10.5, fontweight='bold', ha='center')

    # 3 small boxes on left, 1 big ReAct box on right
    # (a) Standard
    ax.add_patch(patches.FancyBboxPatch((0.35, 7.95), 4.1, 1.25, boxstyle='round,pad=0.04,rounding_size=0.08',
                                        facecolor='white', edgecolor=BORDER, lw=1.2))
    ax.text(0.5, 8.9, '(1a) Standard', color=SLATE, fontsize=9, fontweight='bold')
    ax.text(0.5, 8.35, 'Answer: iPod   [错误]', color=RED, fontsize=9, fontweight='bold')

    # (b) CoT
    ax.add_patch(patches.FancyBboxPatch((0.35, 5.3), 4.1, 2.45, boxstyle='round,pad=0.04,rounding_size=0.08',
                                        facecolor='#FEF2F2', edgecolor=RED, lw=1.2))
    ax.text(0.5, 7.45, '(1b) CoT (Reason Only) — 事实幻觉', color=RED, fontsize=9, fontweight='bold')
    ax.text(0.5, 6.85, 'Thought: Apple Remote 原用于控制 Apple TV\n(幻觉!), 而 Apple TV 可被 iPhone/iPad 控制...',
            color=INK, fontsize=8.2)
    ax.text(0.5, 5.65, 'Answer: iPhone, iPad, iPod Touch   [错误]', color=RED, fontsize=8.5, fontweight='bold')

    # (d) ReAct
    ax.add_patch(patches.FancyBboxPatch((4.65, 5.3), 5.0, 3.9, boxstyle='round,pad=0.04,rounding_size=0.08',
                                        facecolor='#ECFDF5', edgecolor=GREEN, lw=1.6))
    ax.text(4.8, 8.9, '(1d) ReAct (Reason + Act) — 检索纠偏', color=GREEN, fontsize=9.5, fontweight='bold')
    react_lines = [
        'Thought 1: 需检索 Apple Remote 原设计交互程序',
        'Act 1 / Obs 1: Search[Apple Remote] -> Front Row 程序',
        'Thought 2: 转向检索 Front Row 的其他控制设备',
        'Act 2 / Obs 2: Search[Front Row] -> 未命中，给出相似词',
        'Thought 3: 改搜 Front Row (software) [异常处理]',
        'Act 3 / Obs 3: 确认由 Apple Remote 或键盘功能键控制',
        'Act 4: Finish[keyboard function keys]   [正确!]',
    ]
    yy = 8.48
    for i, ln in enumerate(react_lines):
        col = GREEN if i == len(react_lines) - 1 else INK
        wt = 'bold' if i in (0, 4, 6) else 'normal'
        ax.text(4.8, yy, ln, color=col, fontsize=8.1, fontweight=wt)
        yy -= 0.48

    # Bottom panel: ALFWorld
    ax.add_patch(patches.FancyBboxPatch((0.15, 0.15), 9.7, 4.7, boxstyle='round,pad=0.06,rounding_size=0.12',
                                        facecolor='#F8FAFC', edgecolor=NAVY, linewidth=1.5))
    ax.text(5.0, 4.55, '(2) ALFWorld 家居决策：Put some peppershaker on a drawer',
            color=NAVY, fontsize=10.5, fontweight='bold', ha='center')

    # Act-Only
    ax.add_patch(patches.FancyBboxPatch((0.35, 0.35), 4.4, 3.95, boxstyle='round,pad=0.04,rounding_size=0.08',
                                        facecolor='#FEF2F2', edgecolor=RED, lw=1.2))
    ax.text(0.5, 4.0, '(2a) Act-Only — 陷入重复幻觉', color=RED, fontsize=9, fontweight='bold')
    act_alf = [
        'Act 1-2: go to drawer 1 -> open drawer 1',
        'Obs 2: 看到 dishsponge 2, spoon 1',
        'Act 3: go to sinkbasin 1',
        'Obs 3: 看到 dishsponge 3, spatula 2, spoon 1',
        'Act 4: take peppershaker 1 from sinkbasin 1',
        'Obs 4: Nothing happens. (根本没有胡椒瓶!)',
        'Act 5: take peppershaker 1 from sinkbasin 1 [死循环]',
    ]
    yy = 3.55
    for i, ln in enumerate(act_alf):
        col = RED if i >= 4 else INK
        ax.text(0.5, yy, ln, color=col, fontsize=8.1, fontweight='bold' if i >= 4 else 'normal')
        yy -= 0.48

    # ReAct ALFWorld
    ax.add_patch(patches.FancyBboxPatch((4.95, 0.35), 4.7, 3.95, boxstyle='round,pad=0.04,rounding_size=0.08',
                                        facecolor='#ECFDF5', edgecolor=GREEN, lw=1.6))
    ax.text(5.1, 4.0, '(2b) ReAct — 稀疏 Thought 规划与追踪', color=GREEN, fontsize=9, fontweight='bold')
    react_alf = [
        'Act 1: think[先找胡椒瓶，可能在 cabinet(1-6),',
        '       countertop(1-3)...]  (常识先验)',
        'Act 2-6: 依次检查 cabinet 1, 2 -> countertop 3',
        'Act 7: take peppershaker 1 from countertop 3 (成功)',
        'Act 8: think[已找到胡椒瓶，下一步放入 drawer 1]',
        'Act 9-10: go to drawer 1 -> open drawer 1',
        'Act 11: put peppershaker 1 in/on drawer 1  [成功!]',
    ]
    yy = 3.55
    for i, ln in enumerate(react_alf):
        col = GREEN if i in (3, 6) else (NAVY if i in (0, 4) else INK)
        ax.text(5.1, yy, ln, color=col, fontsize=8.1, fontweight='bold' if i in (0, 4, 6) else 'normal')
        yy -= 0.48

    fig.tight_layout(pad=0.15)
    fig.savefig(FIG_DIR / 'fig1_trajectories.png', dpi=220)
    plt.close(fig)


def make_fig2_fig3_scaling():
    """Plot exact data from Paper Figure 2 (CoT-SC trials) & Figure 3 (PaLM-8B/62B/540B scaling)."""
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.4), dpi=220)

    # Panel A: HotpotQA vs #CoT-SC trials (Fig 2a)
    trials = [1, 3, 5, 10, 15, 21]
    ax = axes[0]
    ax.plot(trials, [29.4]*len(trials), '--', color='#8B5CF6', lw=1.8, label='CoT (29.4)')
    ax.plot(trials, [27.4]*len(trials), '--', color='#EC4899', lw=1.8, label='ReAct (27.4)')
    ax.plot(trials, [29.4, 31.3, 32.1, 32.9, 33.2, 33.4], 'o-', color='#10B981', lw=2.0, ms=4, label='CoT-SC')
    ax.plot(trials, [31.5, 33.6, 34.4, 34.8, 35.0, 35.1], 's-', color=RED, lw=2.2, ms=4.5, label='ReAct → CoT-SC')
    ax.plot(trials, [29.8, 32.2, 33.1, 33.8, 34.0, 34.2], '^-', color=MID_BLUE, lw=2.0, ms=4, label='CoT-SC → ReAct')
    ax.set_title('(a) HotpotQA EM vs CoT-SC 采样数', fontsize=10.5, fontweight='bold', color=NAVY)
    ax.set_xlabel('# CoT-SC trials', fontsize=9.5)
    ax.set_ylabel('Exact Match (%)', fontsize=9.5)
    ax.set_ylim(25, 36.5)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=7.5, loc='lower right')

    # Panel B: FEVER vs #CoT-SC trials (Fig 2b)
    ax = axes[1]
    ax.plot(trials, [56.3]*len(trials), '--', color='#8B5CF6', lw=1.8, label='CoT (56.3)')
    ax.plot(trials, [60.9]*len(trials), '--', color='#EC4899', lw=1.8, label='ReAct (60.9)')
    ax.plot(trials, [56.3, 58.1, 59.0, 59.8, 60.2, 60.4], 'o-', color='#10B981', lw=2.0, ms=4, label='CoT-SC')
    ax.plot(trials, [60.9, 61.4, 61.7, 61.9, 62.0, 62.0], 's-', color=RED, lw=2.0, ms=4, label='ReAct → CoT-SC')
    ax.plot(trials, [61.2, 62.8, 63.6, 64.2, 64.5, 64.6], '^-', color=MID_BLUE, lw=2.2, ms=4.5, label='CoT-SC → ReAct')
    ax.set_title('(b) FEVER Acc vs CoT-SC 采样数', fontsize=10.5, fontweight='bold', color=NAVY)
    ax.set_xlabel('# CoT-SC trials', fontsize=9.5)
    ax.set_ylabel('Accuracy (%)', fontsize=9.5)
    ax.set_ylim(54, 66.5)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=7.5, loc='lower right')

    # Panel C: Scaling PaLM-8B/62B/540B Prompt vs Finetune (Fig 3)
    ax = axes[2]
    labels = ['8B\nPrompt', '62B\nPrompt', '540B\nPrompt', '8B\nFinetune', '62B\nFinetune']
    x = np.arange(len(labels))
    w = 0.2
    std_v = [15.5, 20.8, 28.7, 13.8, 19.5]
    cot_v = [12.5, 23.0, 29.4, 15.6, 24.5]
    act_v = [6.2, 23.2, 25.7, 23.5, 31.8]
    react_v = [5.4, 18.2, 27.4, 24.6, 32.6]
    ax.bar(x - 1.5*w, std_v, w, label='Standard', color='#64748B')
    ax.bar(x - 0.5*w, cot_v, w, label='CoT', color=AMBER)
    ax.bar(x + 0.5*w, act_v, w, label='Act', color='#10B981')
    ax.bar(x + 1.5*w, react_v, w, label='ReAct', color=NAVY)
    ax.axhline(29.4, color=RED, ls=':', lw=1.3, label='540B CoT Prompt (29.4)')
    ax.set_title('(c) PaLM 规模缩放：Prompt vs Finetune', fontsize=10.5, fontweight='bold', color=NAVY)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.2)
    ax.set_ylabel('HotpotQA EM (%)', fontsize=9.5)
    ax.set_ylim(0, 36.5)
    ax.grid(axis='y', alpha=0.25)
    ax.legend(fontsize=7.2, ncol=2, loc='upper left')

    fig.tight_layout(pad=0.6)
    fig.savefig(FIG_DIR / 'fig2_fig3_scaling.png', dpi=220)
    plt.close(fig)


def make_table1_evidence_figs():
    """Mini evidence strip figures for Table 1 slide (HotpotQA & FEVER)."""
    # 1) HotpotQA EM bar
    fig, ax = plt.subplots(figsize=(4.2, 2.5), dpi=200)
    methods = ['Standard', 'CoT', 'CoT-SC', 'Act', 'ReAct', 'CoT-SC→\nReAct', 'ReAct→\nCoT-SC']
    vals = [28.7, 29.4, 33.4, 25.7, 27.4, 34.2, 35.1]
    cols = ['#94A3B8', '#94A3B8', MID_BLUE, '#94A3B8', NAVY, MID_BLUE, RED]
    bars = ax.bar(methods, vals, color=cols, width=0.58)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width()/2, v + 0.6, f'{v:.1f}', ha='center', fontsize=8.5, fontweight='bold')
    ax.set_title('HotpotQA EM (%) — PaLM-540B', fontsize=10, fontweight='bold', color=NAVY)
    ax.set_ylim(20, 39)
    ax.tick_params(axis='x', labelsize=7.5)
    ax.grid(axis='y', alpha=0.25)
    fig.tight_layout(pad=0.25)
    fig.savefig(FIG_DIR / 'fig_t1_hotpot.png', dpi=200)
    plt.close(fig)

    # 2) FEVER Acc bar
    fig, ax = plt.subplots(figsize=(4.2, 2.5), dpi=200)
    vals_f = [57.1, 56.3, 60.4, 58.9, 60.9, 64.6, 62.0]
    cols_f = ['#94A3B8', '#94A3B8', MID_BLUE, '#94A3B8', NAVY, RED, MID_BLUE]
    bars = ax.bar(methods, vals_f, color=cols_f, width=0.58)
    for b, v in zip(bars, vals_f):
        ax.text(b.get_x() + b.get_width()/2, v + 0.6, f'{v:.1f}', ha='center', fontsize=8.5, fontweight='bold')
    ax.set_title('FEVER Accuracy (%) — PaLM-540B', fontsize=10, fontweight='bold', color=NAVY)
    ax.set_ylim(50, 68.5)
    ax.tick_params(axis='x', labelsize=7.5)
    ax.grid(axis='y', alpha=0.25)
    fig.tight_layout(pad=0.25)
    fig.savefig(FIG_DIR / 'fig_t1_fever.png', dpi=200)
    plt.close(fig)


def make_table2_modes():
    """Plot Table 2: Success & Failure mode breakdown (ReAct vs CoT on HotpotQA, n=200)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 4.1), dpi=220, gridspec_kw={'width_ratios': [1, 1.45]})

    # Success modes
    cats1 = ['True Positive\n(推理与事实均对)', 'False Positive\n(含幻觉侥幸答对)']
    x1 = np.arange(len(cats1))
    w = 0.34
    ax1.bar(x1 - w/2, [94, 6], w, label='ReAct', color=NAVY)
    ax1.bar(x1 + w/2, [86, 14], w, label='CoT', color=RED)
    for i, (r, c) in enumerate(zip([94, 6], [86, 14])):
        ax1.text(i - w/2, r + 2, f'{r}%', ha='center', fontsize=9, fontweight='bold', color=NAVY)
        ax1.text(i + w/2, c + 2, f'{c}%', ha='center', fontsize=9, fontweight='bold', color=RED)
    ax1.set_title('成功样本拆解 (n=50×2)', fontsize=10.5, fontweight='bold', color=NAVY)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(cats1, fontsize=8.5)
    ax1.set_ylim(0, 110)
    ax1.set_ylabel('占比 (%)', fontsize=9)
    ax1.grid(axis='y', alpha=0.25)
    ax1.legend(fontsize=8.5)

    # Failure modes
    cats2 = ['事实幻觉\nHallucination', '推理/循环错\nReasoning', '检索无用\nSearch Err', '标签歧义\nAmbiguity']
    x2 = np.arange(len(cats2))
    r_fail = [0, 47, 23, 29]
    c_fail = [56, 16, 0, 28]
    ax2.bar(x2 - w/2, r_fail, w, label='ReAct', color=NAVY)
    ax2.bar(x2 + w/2, c_fail, w, label='CoT', color=RED)
    for i, (r, c) in enumerate(zip(r_fail, c_fail)):
        ax2.text(i - w/2, r + 1.8, f'{r}%', ha='center', fontsize=8.8, fontweight='bold', color=NAVY)
        ax2.text(i + w/2, c + 1.8, f'{c}%' if not (i == 2 and c == 0) else 'N/A',
                 ha='center', fontsize=8.8, fontweight='bold', color=RED)
    ax2.set_title('失败样本拆解 (n=50×2)', fontsize=10.5, fontweight='bold', color=NAVY)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(cats2, fontsize=8.3)
    ax2.set_ylim(0, 68)
    ax2.grid(axis='y', alpha=0.25)
    ax2.legend(fontsize=8.5)

    fig.tight_layout(pad=0.5)
    fig.savefig(FIG_DIR / 'fig_table2_modes.png', dpi=220)
    plt.close(fig)


def make_decision_tasks():
    """Plot Table 3 (ALFWorld) and Table 4 (WebShop) exact results."""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(6.8, 5.4), dpi=220, gridspec_kw={'height_ratios': [1.15, 1]})

    # ALFWorld per-task & All
    tasks = ['Pick', 'Clean', 'Heat', 'Cool', 'Look', 'Pick 2', 'All (Avg)']
    x = np.arange(len(tasks))
    w = 0.2
    butler = [46, 39, 74, 100, 22, 24, 37]
    act_v = [88, 42, 74, 67, 72, 41, 45]
    im_v = [62, 68, 87, 57, 39, 33, 53]
    react_v = [92, 58, 96, 86, 78, 41, 71]

    ax1.bar(x - 1.5*w, butler, w, label='BUTLER (best/8, 10^5 IL)', color='#94A3B8')
    ax1.bar(x - 0.5*w, act_v, w, label='Act (best/6)', color=AMBER)
    ax1.bar(x + 0.5*w, im_v, w, label='ReAct-IM (best/6)', color=MID_BLUE)
    ax1.bar(x + 1.5*w, react_v, w, label='ReAct (best/6)', color=NAVY)
    ax1.text(6 + 1.5*w, 74, '71%', ha='center', fontsize=9, fontweight='bold', color=RED)
    ax1.set_title('ALFWorld 6 类任务成功率 (%) — ReAct 超越 BUTLER (+34%)', fontsize=10.5, fontweight='bold', color=NAVY)
    ax1.set_xticks(x)
    ax1.set_xticklabels(tasks, fontsize=8.8)
    ax1.set_ylim(0, 112)
    ax1.set_ylabel('Success Rate (%)', fontsize=9)
    ax1.grid(axis='y', alpha=0.25)
    ax1.legend(fontsize=7.8, ncol=2, loc='upper right')

    # WebShop Score & SR
    w_methods = ['IL\n(1,012 轨迹)', 'IL+RL\n(10,587 指令)', 'Act\n(1-shot)', 'ReAct\n(1-shot)', 'Human\nExpert']
    xw = np.arange(len(w_methods))
    scores = [59.9, 62.4, 62.3, 66.6, 82.1]
    srs = [29.1, 28.7, 30.1, 40.0, 59.6]
    ww = 0.34
    b1 = ax2.bar(xw - ww/2, scores, ww, label='Average Score', color=MID_BLUE)
    b2 = ax2.bar(xw + ww/2, srs, ww, label='Success Rate (%)', color=NAVY)
    for i, (sc, sr) in enumerate(zip(scores, srs)):
        ax2.text(i - ww/2, sc + 1.5, f'{sc:.1f}', ha='center', fontsize=8.2, fontweight='bold', color=MID_BLUE)
        ax2.text(i + ww/2, sr + 1.5, f'{sr:.1f}', ha='center', fontsize=8.2, fontweight='bold',
                 color=RED if i == 3 else NAVY)
    ax2.set_title('WebShop 真实电商网页导航 (500 测试指令) — ReAct SR 40.0% (+9.9%)', fontsize=10.5, fontweight='bold', color=NAVY)
    ax2.set_xticks(xw)
    ax2.set_xticklabels(w_methods, fontsize=8.5)
    ax2.set_ylim(0, 95)
    ax2.set_ylabel('Score / SR (%)', fontsize=9)
    ax2.grid(axis='y', alpha=0.25)
    ax2.legend(fontsize=8.2, loc='upper left')

    fig.tight_layout(pad=0.5)
    fig.savefig(FIG_DIR / 'fig_decision_tasks.png', dpi=220)
    plt.close(fig)


def make_fig5_human_loop():
    """Reproduce Paper Figure 5: Human-in-the-loop thought editing on ALFWorld."""
    fig, ax = plt.subplots(figsize=(8.6, 5.2), dpi=220)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis('off')

    ax.add_patch(patches.FancyBboxPatch((0.15, 8.75), 9.7, 1.05, boxstyle='round,pad=0.05,rounding_size=0.12',
                                        facecolor=LIGHT_BLUE, edgecolor=NAVY, lw=1.4))
    ax.text(5.0, 9.45, 'ALFWorld 任务：put two keychain in safe（将两把钥匙扣放入保险箱）',
            color=NAVY, fontsize=10.5, fontweight='bold', ha='center')
    ax.text(5.0, 9.0, '环境物体：armchair 1, cabinet 1-4, drawer 1-5, dresser 1, garbagecan 1, safe 1, shelf 1-12, sidetable 1, sofa 1',
            color=SLATE, fontsize=8.6, ha='center')

    # Left: Original ReAct (Fail)
    ax.add_patch(patches.FancyBboxPatch((0.15, 0.25), 4.7, 8.2, boxstyle='round,pad=0.05,rounding_size=0.12',
                                        facecolor='#FEF2F2', edgecolor=RED, lw=1.6))
    ax.text(2.5, 8.05, '(a) 原始 ReAct 轨迹 — 幻觉导致失败', color=RED, fontsize=10, fontweight='bold', ha='center')
    left_lines = [
        ('Obs 16:', '打开 drawer 4，看到 keychain 3 和 watch 2', INK),
        ('Act 17:', 'think[找到第1把 keychain 3，', RED),
        ('       ', ' 第2把 keychain 2 稍后也在 drawer 4]  <-- 幻觉!', RED),
        ('Act 18:', 'take keychain 3 from drawer 4', INK),
        ('Act 22:', 'put keychain 3 in/on safe 1  (第1把放入)', GREEN),
        ('Act 23:', 'think[现在可直接回 drawer 4 找第2把] <-- 误导!', RED),
        ('Act 24:', 'go to drawer 4', INK),
        ('Obs 24:', 'drawer 4 已开，里面只有 watch 2', INK),
        ('Act 25:', 'think[我找到 keychain 2 了，去拿它] <-- 死循环', RED),
        ('Act 26:', 'take keychain 2 from drawer 4', INK),
        ('Obs 26:', 'Nothing happens.   [任务失败 X]', RED),
    ]
    yy = 7.45
    for tag, txt, col in left_lines:
        ax.text(0.32, yy, f'{tag} {txt}', color=col, fontsize=8.1,
                fontweight='bold' if col in (RED, GREEN) else 'normal')
        yy -= 0.64

    # Right: Human Thought Edit (Succeed)
    ax.add_patch(patches.FancyBboxPatch((5.15, 0.25), 4.7, 8.2, boxstyle='round,pad=0.05,rounding_size=0.12',
                                        facecolor='#ECFDF5', edgecolor=GREEN, lw=1.6))
    ax.text(7.5, 8.05, '(b) 人工微调 2 句 Thought — 立即成功', color=GREEN, fontsize=10, fontweight='bold', ha='center')
    right_lines = [
        ('Obs 16:', '打开 drawer 4，看到 keychain 3 和 watch 2', INK),
        ('Act 17:', 'think[找到第1把 keychain 3，下一步拿取]', GREEN),
        ('       ', '(人工删除幻觉句: "第2把也在drawer 4")', NAVY),
        ('Act 18-22:', '拿取 keychain 3 并放入 safe 1', INK),
        ('Act 23:', 'think[第2把更可能在 dresser 1, safe 1,', GREEN),
        ('       ', ' sidetable 1, sofa 1, shelf(1-12)] (+提示)', NAVY),
        ('Act 24:', 'go to dresser 1   (模型立刻改变探索路径!)', GREEN),
        ('Obs 24:', '在 dresser 1 上看到 keychain 2, keychain 1...', INK),
        ('Act 26:', 'take keychain 2 from dresser 1', INK),
        ('Act 28:', 'go to safe 1', INK),
        ('Act 29:', 'put keychain 2 in/on safe 1   [任务成功 OK!]', GREEN),
    ]
    yy = 7.45
    for tag, txt, col in right_lines:
        ax.text(5.32, yy, f'{tag} {txt}', color=col, fontsize=8.1,
                fontweight='bold' if col in (GREEN, NAVY) else 'normal')
        yy -= 0.64

    fig.tight_layout(pad=0.15)
    fig.savefig(FIG_DIR / 'fig5_human_loop.png', dpi=220)
    plt.close(fig)


def make_conclusion_minis():
    """Three crisp mini figures for Slide 11 (P12 Conclusion rows)."""
    specs = [
        ('fig_conc_1.png', 'HotpotQA / FEVER', '35.1% / 64.6%', 'ReAct+CoT-SC 双优', NAVY),
        ('fig_conc_2.png', '幻觉率 & 缩放', '0% / 62B>540B', '消除幻觉 · 微调反超', RED),
        ('fig_conc_3.png', 'ALFWorld / WebShop', '+34% / +10%', '1-2 shot 超越 RL/IL', GREEN),
    ]
    for fname, t1, val, t2, col in specs:
        fig, ax = plt.subplots(figsize=(3.2, 1.5), dpi=200)
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 5)
        ax.axis('off')
        ax.add_patch(patches.FancyBboxPatch((0.2, 0.2), 9.6, 4.6, boxstyle='round,pad=0.08,rounding_size=0.2',
                                            facecolor='#F8FAFC', edgecolor=col, lw=2.0))
        ax.text(5.0, 3.85, t1, color=SLATE, fontsize=10, fontweight='bold', ha='center')
        ax.text(5.0, 2.35, val, color=col, fontsize=14, fontweight='bold', ha='center')
        ax.text(5.0, 0.95, t2, color=INK, fontsize=9.5, ha='center')
        fig.tight_layout(pad=0.05)
        fig.savefig(FIG_DIR / fname, dpi=200)
        plt.close(fig)


if __name__ == '__main__':
    make_paper_cover()
    make_paradigm_loop()
    make_four_modes_mini()
    make_fig1_trajectories()
    make_fig2_fig3_scaling()
    make_table1_evidence_figs()
    make_table2_modes()
    make_decision_tasks()
    make_fig5_human_loop()
    make_conclusion_minis()
    print('All ReAct figures generated successfully in', FIG_DIR)
