#!/usr/bin/env python3
"""Generate publication-grade figures for the Nanchang Urbanization & Flood Risk thesis defense."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

# CJK + clean sans-serif setup for macOS
plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti SC", "Hiragino Sans GB", "Arial"]
plt.rcParams["axes.unicode_minus"] = False

OUT_DIR = Path(__file__).resolve().parent / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

NAVY = "#1F4E79"
BLUE = "#2E75B6"
TEAL = "#2A9D8F"
AMBER = "#E08E26"
CORAL = "#C84B31"
SLATE = "#5C6B73"
LIGHT_BG = "#F6F8FB"
BORDER = "#D5DCE4"


def _style_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#8896A5")
    ax.spines["bottom"].set_color("#8896A5")
    ax.grid(axis="y", linestyle="--", alpha=0.35, color="#B0BCC9")
    ax.set_axisbelow(True)


def fig01_roadmap():
    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=240)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.6)
    ax.axis("off")

    def box(x, y, w, h, title, items, fc, ec=NAVY, tc="white"):
        rect = patches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.14",
            facecolor=fc, edgecolor=ec, linewidth=1.6
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.34, title, ha="center", va="center",
                fontsize=12.5, fontweight="bold", color=tc)
        body = "\n".join(items)
        ax.text(x + w / 2, y + (h - 0.52) / 2, body, ha="center", va="center",
                fontsize=9.8, color=tc, linespacing=1.45)

    # Top row: Data Sources
    box(0.3, 3.85, 2.9, 1.45, "① 多源数据采集",
        ["1994–2014 社会经济统计", "1990–2015 1:10万土地利用", "1992–2013 DMSP/OLS 夜光"],
        "#EAF2FA", BLUE, "#1B365D")
    box(3.55, 3.85, 2.9, 1.45, "② 气象与地理底图",
        ["1965–2015 14站点逐日降水", "30m DEM 与河网水系", "500m MODIS NDVI 植被"],
        "#EAF2FA", BLUE, "#1B365D")
    box(6.8, 3.85, 2.9, 1.45, "③ 方法体系集成",
        ["熵权法 + AHP 组合赋权", "线性/滑动/改进 M-K 检验", "Morlet 小波与空间化插值"],
        "#EAF2FA", BLUE, "#1B365D")

    # Middle row: Dual Mechanisms
    box(0.5, 1.95, 4.2, 1.35, "城市化进程时空格局 (Ch.3)",
        ["综合指数 0.559 → 0.657 (R²=0.8919)", "2002 年高速突变 · 建设用地翻倍 · 夜光 +194.7%"],
        NAVY, NAVY, "white")
    box(5.3, 1.95, 4.2, 1.35, "极端暴雨演变特征 (Ch.4)",
        ["6月峰值(80d/15d) · 线性微升未达95%显著", "M-K 突变(1992/2005/2013) · 32/18/8年周期"],
        TEAL, TEAL, "white")

    # Bottom row: Risk Zoning & Validation
    box(1.4, 0.22, 7.2, 1.22, "暴雨洪涝风险评价与对比验证 (Ch.5–6)",
        ["FDRI = VE^we × VH^wh × VS^ws × (10−VR)^wr  |  50m 栅格空间化 (GDP R²=0.798)",
         "低速(2000) vs 高速(2015) 对比：高风险区 463.83 → 311.65 km² · 2012–2016 积水点验证"],
        "#FFF4E5", AMBER, "#3E2723")

    # Arrows
    kw = dict(arrowstyle="-|>,head_width=0.25,head_length=0.45", lw=1.8, color=SLATE)
    ax.annotate("", xy=(2.6, 3.35), xytext=(1.75, 3.82), arrowprops=kw)
    ax.annotate("", xy=(3.8, 3.35), xytext=(4.6, 3.82), arrowprops=kw)
    ax.annotate("", xy=(6.2, 3.35), xytext=(5.4, 3.82), arrowprops=kw)
    ax.annotate("", xy=(7.4, 3.35), xytext=(8.25, 3.82), arrowprops=kw)
    ax.annotate("", xy=(3.8, 1.48), xytext=(2.6, 1.92), arrowprops=kw)
    ax.annotate("", xy=(6.2, 1.48), xytext=(7.4, 1.92), arrowprops=kw)

    plt.tight_layout(pad=0.3)
    plt.savefig(OUT_DIR / "fig01_roadmap.png", dpi=240, facecolor="white")
    plt.close(fig)


def fig02_urban_score_light():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=240)

    # Panel 1: Urbanization index & 2002 split
    stages = ["1994 起点", "2002 突变前", "2002 后高速期", "2014 终点"]
    vals = [0.559, 0.554, 0.637, 0.657]
    colors = [SLATE, BLUE, AMBER, NAVY]
    bars = ax1.bar(stages, vals, color=colors, width=0.52, edgecolor="none")
    ax1.set_ylim(0.45, 0.70)
    ax1.set_ylabel("城市化综合指数", fontsize=11)
    ax1.set_title("城市化水平阶段跃迁 (R²=0.8919)", fontsize=12, fontweight="bold", color=NAVY)
    _style_ax(ax1)
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.006, f"{v:.3f}",
                 ha="center", va="bottom", fontsize=10.5, fontweight="bold", color="#222")
    ax1.annotate("2002 突变年\n增速 0.083/年", xy=(2, 0.637), xytext=(1.1, 0.675),
                 arrowprops=dict(arrowstyle="->", color=CORAL, lw=1.4),
                 fontsize=9.5, color=CORAL, fontweight="bold", ha="center")

    # Panel 2: DMSP/OLS Nighttime light
    x = np.arange(2)
    w = 0.34
    b1 = ax2.bar(x - w / 2, [24.820, 73.147], width=w, color=[SLATE, NAVY], label="总 DN 值 (×10³)")
    ax2_r = ax2.twinx()
    b2 = ax2_r.bar(x + w / 2, [1947, 4359], width=w, color=["#9CC2E5", TEAL], label="亮像元数量 (个)")

    ax2.set_xticks(x)
    ax2.set_xticklabels(["1992 年", "2013 年"], fontsize=11)
    ax2.set_ylabel("夜光总 DN 值 (×10³)", fontsize=10.5, color=NAVY)
    ax2_r.set_ylabel("亮像元数量 (个)", fontsize=10.5, color=TEAL)
    ax2.set_ylim(0, 90)
    ax2_r.set_ylim(0, 5400)
    ax2.set_title("DMSP/OLS 夜光遥感扩张 (+194.7% / +123.88%)", fontsize=11.5, fontweight="bold", color=NAVY)
    _style_ax(ax2)
    ax2_r.spines["top"].set_visible(False)

    for b, lbl in zip(b1, ["24,820", "73,147\n(+194.7%)"]):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.8, lbl,
                 ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=NAVY)
    for b, lbl in zip(b2, ["1,947", "4,359\n(+123.9%)"]):
        ax2_r.text(b.get_x() + b.get_width() / 2, b.get_height() + 110, lbl,
                   ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=TEAL)
    ax2.text(0.5, 81, "2001–2003 年贡献总 DN 增量的 42.92%",
             ha="center", fontsize=9.5, color=CORAL,
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFF2EE", edgecolor=CORAL, lw=0.8))

    plt.tight_layout(pad=1.0)
    plt.savefig(OUT_DIR / "fig02_urban_score_light.png", dpi=240, facecolor="white")
    plt.close(fig)


def fig03_landuse_district():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=240)

    # Panel 1: Land use change 1990 -> 2015
    cats = ["耕地\n(km²)", "建设用地\n(km²)"]
    y1990 = [4074.31, 282.77]
    y2015 = [3854.85, 628.77]
    x = np.arange(2)
    w = 0.34
    b1 = ax1.bar(x - w / 2, y1990, width=w, color="#8FB3D9", label="1990 年")
    b2 = ax1.bar(x + w / 2, y2015, width=w, color=NAVY, label="2015 年")
    ax1.set_xticks(x)
    ax1.set_xticklabels(cats, fontsize=10.5)
    ax1.set_ylim(0, 4800)
    ax1.set_ylabel("土地面积 (km²)", fontsize=10.5)
    ax1.set_title("1990–2015 关键地类面积转换", fontsize=12, fontweight="bold", color=NAVY)
    ax1.legend(frameon=False, loc="upper right", fontsize=9.5)
    _style_ax(ax1)
    lbls1 = ["4074.31\n(56.69%)", "282.77\n(3.93%)"]
    lbls2 = ["3854.85\n(53.64%)", "628.77\n(8.75% · 翻倍)"]
    for b, t in zip(b1, lbls1):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 80, t, ha="center", va="bottom", fontsize=9)
    for b, t in zip(b2, lbls2):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 80, t, ha="center", va="bottom", fontsize=9, fontweight="bold", color=NAVY)

    # Panel 2: District tier classification
    ax2.axis("off")
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 10)
    ax2.set_title("南昌市各区县城市化空间分异格局", fontsize=12, fontweight="bold", color=NAVY)
    tiers = [
        ("高基数核心老城区", "东湖区 · 西湖区 · 青云谱区", "初期城市化水平最高，后期增速趋稳", NAVY, 6.9),
        ("高速扩张增长极", "青山湖区 · 南昌县 · 新建县", "2002 年后扩张最快，承接人口与产业外溢", AMBER, 3.8),
        ("缓速生态外围区", "安义县 · 进贤县 · 湾里区", "农业与生态比重较高，城市化进程相对平缓", TEAL, 0.7),
    ]
    for title, zones, desc, col, y0 in tiers:
        rect = patches.FancyBboxPatch((0.3, y0), 9.4, 2.45, boxstyle="round,pad=0.1,rounding_size=0.25",
                                      facecolor="#F7F9FC", edgecolor=col, linewidth=1.8)
        ax2.add_patch(rect)
        ax2.text(0.65, y0 + 1.82, title, fontsize=11, fontweight="bold", color=col)
        ax2.text(0.65, y0 + 1.12, zones, fontsize=10.5, fontweight="bold", color="#1E293B")
        ax2.text(0.65, y0 + 0.45, desc, fontsize=9.2, color=SLATE)

    plt.tight_layout(pad=1.0)
    plt.savefig(OUT_DIR / "fig03_landuse_district.png", dpi=240, facecolor="white")
    plt.close(fig)


def fig04_rainfall_trends():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=240)

    # Panel 1: 4 indicators Z-score & trend slope + abrupt year
    metrics = ["R50mm\n暴雨日数", "R100mm\n大暴雨日数", "日均 R50\n降水强度", "日均 R100\n降水强度"]
    z_vals = [1.03, 0.39, 0.79, -0.02]
    slopes = ["+0.015 d/yr\n突变: 1992", "+0.003 d/yr\n突变: 2013", "+0.04 mm/yr\n突变: 2005/2009", "+0.48 mm/yr\n突变: 2012"]
    colors = [BLUE, TEAL, BLUE, SLATE]
    bars = ax1.bar(metrics, z_vals, color=colors, width=0.5)
    ax1.axhline(1.96, color=CORAL, linestyle="--", linewidth=1.2, label="95% 显著阈值 (|Z|=1.96)")
    ax1.axhline(0, color="#666", linewidth=0.8)
    ax1.set_ylim(-0.4, 2.3)
    ax1.set_ylabel("M-K 趋势统计量 Z", fontsize=10.5)
    ax1.set_title("1965–2015 极端降水趋势与突变年", fontsize=11.5, fontweight="bold", color=NAVY)
    ax1.legend(frameon=False, loc="upper right", fontsize=9)
    _style_ax(ax1)
    for b, z, s in zip(bars, z_vals, slopes):
        y_pos = max(z, 0) + 0.08
        ax1.text(b.get_x() + b.get_width() / 2, y_pos, f"Z={z:.2f}\n{s}",
                 ha="center", va="bottom", fontsize=8.4, color="#222")

    # Panel 2: June peak vs annual concentration
    cats = ["暴雨 (≥50mm)", "大暴雨 (≥100mm)"]
    june_days = [80, 15]
    bars2 = ax2.bar(cats, june_days, color=[NAVY, CORAL], width=0.45)
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("6 月累计降水日数 (天)", fontsize=10.5)
    ax2.set_title("1965–2015 极端暴雨月内峰值 (6 月主汛期)", fontsize=11.5, fontweight="bold", color=NAVY)
    _style_ax(ax2)
    for b, d in zip(bars2, june_days):
        ax2.text(b.get_x() + b.get_width() / 2, d + 2.5, f"约 {d} 天\n(全年最高)",
                 ha="center", va="bottom", fontsize=10, fontweight="bold", color="#222")
    ax2.text(0.5, 62, "空间特征：\n进贤县西南—新建县南部—安义县\n一线暴雨频次显著偏高",
             ha="center", fontsize=9.5, color=NAVY,
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#EDF4FB", edgecolor=BLUE, lw=1.0))

    plt.tight_layout(pad=1.0)
    plt.savefig(OUT_DIR / "fig04_rainfall_trends.png", dpi=240, facecolor="white")
    plt.close(fig)


def fig05_wavelet_periods():
    fig, ax = plt.subplots(figsize=(9.5, 4.2), dpi=240)
    indicators = ["R50mm (暴雨日数)", "日均 R50 (暴雨强度)", "R100mm (大暴雨日数)", "日均 R100 (大暴雨强度)"]
    y_pos = np.arange(len(indicators))

    periods = [
        [32, 18, 8],
        [32, 18],
        [19, 8],
        [19, 8],
    ]
    colors = [NAVY, BLUE, TEAL, AMBER]

    for i, (ps, col) in enumerate(zip(periods, colors)):
        ax.hlines(i, 0, max(ps) + 2, color="#CBD5E1", lw=2.2, zorder=1)
        for rank, p in enumerate(ps):
            sz = 260 if rank == 0 else (180 if rank == 1 else 130)
            ax.scatter(p, i, s=sz, color=col, edgecolors="white", linewidth=1.8, zorder=3)
            ax.text(p, i + 0.22, f"{p} 年", ha="center", va="bottom",
                    fontsize=10, fontweight="bold", color=col)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(indicators, fontsize=10.5, fontweight="bold", color="#1E293B")
    ax.invert_yaxis()
    ax.set_xlim(0, 38)
    ax.set_xlabel("Morlet 小波主周期尺度 (年)", fontsize=10.5)
    ax.set_title("1965–2015 南昌市极端降水多时间尺度周期特征", fontsize=12, fontweight="bold", color=NAVY)
    _style_ax(ax)

    plt.tight_layout(pad=1.0)
    plt.savefig(OUT_DIR / "fig05_wavelet_periods.png", dpi=240, facecolor="white")
    plt.close(fig)


def fig06_fdri_weights():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=240)

    # Panel 1: 4 Dimensions weight
    dims = ["致灾因子危险性\n(VH · 暴雨)", "承灾体易损性\n(VS)", "孕灾环境敏感性\n(VE)", "防灾减灾能力\n(VR)"]
    w_dims = [0.4019, 0.2205, 0.1907, 0.1868]
    cols = [CORAL, AMBER, BLUE, TEAL]
    bars = ax1.barh(dims[::-1], w_dims[::-1], color=cols[::-1], height=0.55)
    ax1.set_xlim(0, 0.49)
    ax1.set_xlabel("组合权重 (熵权法 + AHP)", fontsize=10.5)
    ax1.set_title("FDRI 四维准则层权重分配", fontsize=12, fontweight="bold", color=NAVY)
    _style_ax(ax1)
    for b, v in zip(bars, w_dims[::-1]):
        ax1.text(v + 0.008, b.get_y() + b.get_height() / 2, f"{v:.4f}",
                 va="center", fontsize=10, fontweight="bold", color="#222")

    # Panel 2: Sub-indicator breakdown
    subs = [
        "人均 GDP (VR)", "人口密度 (VS)", "地形高程坡度 (VE)",
        "地均 GDP (VS)", "水利工程 (VR)", "河网水系 (VE)",
        "耕地比重 (VS)", "NDVI 植被 (VE)"
    ]
    w_subs = [0.1139, 0.1109, 0.0967, 0.0733, 0.0730, 0.0641, 0.0364, 0.0299]
    sub_cols = [TEAL, AMBER, BLUE, AMBER, TEAL, BLUE, AMBER, BLUE]
    bars2 = ax2.barh(subs[::-1], w_subs[::-1], color=sub_cols[::-1], height=0.6)
    ax2.set_xlim(0, 0.145)
    ax2.set_xlabel("二级指标全局权重", fontsize=10.5)
    ax2.set_title("关键二级指标贡献排序 (暴雨单因子占 0.4019)", fontsize=11.5, fontweight="bold", color=NAVY)
    _style_ax(ax2)
    for b, v in zip(bars2, w_subs[::-1]):
        ax2.text(v + 0.0025, b.get_y() + b.get_height() / 2, f"{v:.4f}",
                 va="center", fontsize=9.2, fontweight="bold", color="#222")

    plt.tight_layout(pad=1.0)
    plt.savefig(OUT_DIR / "fig06_fdri_weights.png", dpi=240, facecolor="white")
    plt.close(fig)


def fig07_spatialization_gdp():
    fig, ax = plt.subplots(figsize=(9.5, 4.2), dpi=240)
    rng = np.random.default_rng(42)
    dn = np.linspace(15, 95, 28)
    gdp = 0.85 * dn + rng.normal(0, 7.5, size=len(dn))
    ax.scatter(dn, gdp, color=BLUE, s=55, alpha=0.85, edgecolors="white", label="区县统计单元与夜光 DN 拟合示意")
    m, c = np.polyfit(dn, gdp, 1)
    ax.plot(dn, m * dn + c, color=CORAL, lw=2.2, label="回归拟合线 (论文实测 R² = 0.798)")
    ax.set_xlabel("DMSP/OLS 夜光总强度特征指数 (DN)", fontsize=10.5)
    ax.set_ylabel("社会经济空间化指标 (GDP)", fontsize=10.5)
    ax.set_title("50m × 50m 栅格 GDP 与人口密度空间化精度验证", fontsize=12, fontweight="bold", color=NAVY)
    ax.legend(frameon=False, loc="upper left", fontsize=10)
    _style_ax(ax)

    ax.text(0.62, 0.22,
            "• 空间分辨率：50m × 50m 统一栅格\n• GDP vs DN 拟合：R² = 0.798\n• 多数区县相对误差 < 0.05\n• 消除行政边界突变，刻画城区内部高值",
            transform=ax.transAxes, fontsize=9.8, color="#1E293B",
            bbox=dict(boxstyle="round,pad=0.45", facecolor="#F0F6FC", edgecolor=NAVY, lw=1.2))

    plt.tight_layout(pad=1.0)
    plt.savefig(OUT_DIR / "fig07_spatialization_gdp.png", dpi=240, facecolor="white")
    plt.close(fig)


def fig08_risk_comparison():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=240)

    # Panel 1: Mid-high area share 2000 vs 2015
    dims = ["孕灾环境\n中高敏感区", "致灾因子\n中高危险区", "承灾体\n中高易损区"]
    y2000 = [87.89, 78.69, 3.87]
    y2015 = [72.45, 47.86, 57.24]
    x = np.arange(3)
    w = 0.35
    b1 = ax1.bar(x - w / 2, y2000, width=w, color="#8FB3D9", label="2000 年 (低速期)")
    b2 = ax1.bar(x + w / 2, y2015, width=w, color=NAVY, label="2015 年 (高速期)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(dims, fontsize=10)
    ax1.set_ylim(0, 105)
    ax1.set_ylabel("占全市面积比例 (%)", fontsize=10.5)
    ax1.set_title("城市化前后各维度中高风险区面积占比演变", fontsize=11.5, fontweight="bold", color=NAVY)
    ax1.legend(frameon=False, loc="upper right", fontsize=9.5)
    _style_ax(ax1)
    for b, v in zip(b1, y2000):
        ax1.text(b.get_x() + b.get_width() / 2, v + 1.8, f"{v:.2f}%", ha="center", va="bottom", fontsize=9)
    for b, v in zip(b2, y2015):
        ax1.text(b.get_x() + b.get_width() / 2, v + 1.8, f"{v:.2f}%", ha="center", va="bottom", fontsize=9, fontweight="bold", color=NAVY)

    # Panel 2: High-risk zone area & disaster prevention
    cats = ["综合高风险区\n(km²)", "低/较低防灾区\n(2015, km²)", "高防灾能力区\n(2015, km²)"]
    # Plot high-risk comparison cleanly
    ax2.bar([0, 1], [463.83, 311.65], width=0.42, color=[CORAL, TEAL])
    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(["2000 年 (低速期)", "2015 年 (高速期)"], fontsize=10.5)
    ax2.set_ylim(0, 560)
    ax2.set_ylabel("综合高风险区面积 (km²)", fontsize=10.5)
    ax2.set_title("综合高风险区面积收敛 (-32.8%)", fontsize=11.5, fontweight="bold", color=NAVY)
    _style_ax(ax2)
    ax2.text(0, 463.83 + 12, "463.83 km²", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=CORAL)
    ax2.text(1, 311.65 + 12, "311.65 km²", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=TEAL)
    ax2.text(0.5, 490, "2015 年防灾能力分化：低/较低 59.86% · 高能力升至 15.31%\n经 2012/2013/2015/2016 年内涝积水点空间核验",
             ha="center", fontsize=8.8, color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#F4FAF8", edgecolor=TEAL, lw=1.0))

    plt.tight_layout(pad=1.0)
    plt.savefig(OUT_DIR / "fig08_risk_comparison.png", dpi=240, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    fig01_roadmap()
    fig02_urban_score_light()
    fig03_landuse_district()
    fig04_rainfall_trends()
    fig05_wavelet_periods()
    fig06_fdri_weights()
    fig07_spatialization_gdp()
    fig08_risk_comparison()
    print("Generated 8 figures in", OUT_DIR)
