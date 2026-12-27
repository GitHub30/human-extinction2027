#!/usr/bin/env python3
"""
ノストラダムスの予言(942篇)と定量的予測(AI 2027)を
多重検定(テキサスの狙撃兵の誤謬)およびBrierスコア/情報利得で比較する再現スクリプト。

出力: ../images/chart_texas_sharpshooter_sim.png
"""

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# --- フォント設定 (Noto Sans CJK JP) ---
FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
]
for fp in FONT_CANDIDATES:
    if Path(fp).exists():
        fm.fontManager.addfont(fp)
        prop = fm.FontProperties(fname=fp)
        plt.rcParams["font.family"] = prop.get_name()
        break
plt.rcParams["axes.unicode_minus"] = False

BG = "#0b1120"
PANEL = "#111827"
GRID = "#1e293b"
TEXT = "#f1f5f9"
SUBTEXT = "#94a3b8"
GOLD = "#f59e0b"
CYAN = "#38bdf8"
CRIMSON = "#f43f5e"
EMERALD = "#10b981"


def main() -> None:
    rng = np.random.default_rng(20261227)

    # 1. 多重検定シミュレーション: N篇の曖昧な詩のうち最低1篇が後付け的中する確率
    n_grid = np.arange(1, 1001)
    p_values = [0.001, 0.003, 0.005, 0.010]
    n_nostradamus = 942  # 1568年ブノワ・リゴー版『百詩篇』の標準四行詩数

    print("=== 多重検定（テキサスの狙撃兵の誤謬）N=942 ===")
    for p in p_values:
        prob_hit = 1.0 - (1.0 - p) ** n_nostradamus
        expected_hits = n_nostradamus * p
        print(f"p={p:.3f}: P(>=1 hit in 942) = {prob_hit*100:.2f}%, E[hits] = {expected_hits:.2f}")

    # 2. Brier Score & 予測情報利得のモンテカルロ比較
    # 5000回のイベント検証に対して3種の予測モデルを比較:
    #   (A) 曖昧予言型: 事前確率を固定せず「事後に最大一致を選べる」自由度 (事前予測としては無情報p=0.5相当)
    #   (B) 過信終末論型: 常に極端な確率(0.90)を賭ける
    #   (C) 較正済み定量予測型 (理想的なAI予測モデル): 真の確率にノイズσ=0.12で追従
    n_events = 10_000
    true_probs = rng.beta(1.5, 3.0, size=n_events)
    outcomes = rng.binomial(1, true_probs)

    # 事前宣言モデルの予測確率
    pred_uninformative = np.full(n_events, 0.50)  # 曖昧すぎて事前には五分五分しか情報を持たない
    pred_overconfident = np.clip(0.85 * (true_probs > 0.35) + 0.15 * (true_probs <= 0.35), 0.05, 0.95)
    pred_calibrated = np.clip(true_probs + rng.normal(0, 0.12, size=n_events), 0.01, 0.99)
    # ベースレート予測（常に母集団平均を返す）
    base_rate = np.full(n_events, true_probs.mean())

    def brier(y: np.ndarray, p: np.ndarray) -> float:
        return float(np.mean((p - y) ** 2))

    def log_skill_bits(y: np.ndarray, p: np.ndarray, p_base: np.ndarray) -> float:
        eps = 1e-9
        p_c = np.clip(p, eps, 1 - eps)
        pb_c = np.clip(p_base, eps, 1 - eps)
        ll = y * np.log2(p_c) + (1 - y) * np.log2(1 - p_c)
        ll_base = y * np.log2(pb_c) + (1 - y) * np.log2(1 - pb_c)
        return float(np.mean(ll - ll_base))

    # 後付け解釈（事後cherry-picking）の「見かけの的中率」
    # 1イベントに対して942篇からランダムスコアが閾値を超える最大値を選ぶとほぼ100%に見える
    posthoc_apparent_hit = 1.0 - (1.0 - 0.005) ** n_nostradamus

    b_uninfo = brier(outcomes, pred_uninformative)
    b_over = brier(outcomes, pred_overconfident)
    b_cal = brier(outcomes, pred_calibrated)
    b_base = brier(outcomes, base_rate)

    ig_uninfo = log_skill_bits(outcomes, pred_uninformative, base_rate)
    ig_over = log_skill_bits(outcomes, pred_overconfident, base_rate)
    ig_cal = log_skill_bits(outcomes, pred_calibrated, base_rate)

    print("\n=== Brier Score (低いほど優秀) & 対ベースレート情報利得 (bits, 高いほど優秀) ===")
    print(f"ベースレート基準      : Brier={b_base:.4f}, InfoGain= 0.000 bits")
    print(f"曖昧予言(事前無情報)  : Brier={b_uninfo:.4f}, InfoGain={ig_uninfo:+.3f} bits (後付け見かけ的中={posthoc_apparent_hit*100:.1f}%)")
    print(f"過信終末モデル        : Brier={b_over:.4f}, InfoGain={ig_over:+.3f} bits")
    print(f"較正済み定量予測      : Brier={b_cal:.4f}, InfoGain={ig_cal:+.3f} bits")

    # --- グラフ描画 ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6.6), dpi=200)
    fig.patch.set_facecolor(BG)

    # Left panel: Multiple Testing curve
    ax1.set_facecolor(PANEL)
    colors = [SUBTEXT, CYAN, GOLD, CRIMSON]
    labels = [
        "偶然一致率 p = 0.1% / 篇",
        "偶然一致率 p = 0.3% / 篇",
        "偶然一致率 p = 0.5% / 篇",
        "偶然一致率 p = 1.0% / 篇",
    ]
    for p, c, lbl in zip(p_values, colors, labels):
        y = (1.0 - (1.0 - p) ** n_grid) * 100
        lw = 2.8 if p == 0.005 else 2.0
        ax1.plot(n_grid, y, color=c, lw=lw, label=lbl)

    ax1.axvline(n_nostradamus, color=GOLD, ls="--", lw=1.6, alpha=0.85)
    y_942 = (1.0 - (1.0 - 0.005) ** n_nostradamus) * 100
    ax1.scatter([n_nostradamus], [y_942], color=GOLD, s=90, zorder=6, edgecolor=BG, linewidth=1.8)
    ax1.annotate(
        f"『百詩篇』全942篇\np=0.5%でも最低1篇が\n「奇跡的に的中」する確率:\n{y_942:.1f}%",
        xy=(n_nostradamus, y_942),
        xytext=(515, 52),
        color=TEXT,
        fontsize=10.5,
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.55", facecolor="#1e293b", edgecolor=GOLD, lw=1.4),
        arrowprops=dict(arrowstyle="->", color=GOLD, lw=1.6, connectionstyle="arc3,rad=-0.18"),
    )

    ax1.set_title("① 多重検定の罠：四行詩の数 N と「見かけの的中率」", color=TEXT, fontsize=13, fontweight="bold", pad=12)
    ax1.set_xlabel("予言書に含まれる曖昧な詩の数 N（篇）", color=SUBTEXT, fontsize=10.5)
    ax1.set_ylabel("少なくとも1篇が後付け解釈で的中する確率（%）", color=SUBTEXT, fontsize=10.5)
    ax1.set_xlim(0, 1020)
    ax1.set_ylim(0, 105)
    ax1.grid(color=GRID, ls=":", lw=1.0)
    ax1.tick_params(colors=SUBTEXT)
    for sp in ax1.spines.values():
        sp.set_color(GRID)
    ax1.legend(loc="lower right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=9.5)

    # Right panel: Brier Score & Information Gain comparison
    ax2.set_facecolor(PANEL)
    categories = [
        "曖昧予言\n（事前情報ゼロ）",
        "過信型の\n終末シナリオ",
        "ベースレート\n（平均値予測）",
        "較正済みの\n反証可能な定量予測",
    ]
    briers = [b_uninfo, b_over, b_base, b_cal]
    bar_colors = [GOLD, CRIMSON, SUBTEXT, EMERALD]
    y_pos = np.arange(len(categories))

    bars = ax2.barh(y_pos, briers, color=bar_colors, height=0.55, edgecolor=BG, linewidth=1.2)
    ax2.invert_yaxis()
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(categories, color=TEXT, fontsize=9.8, fontweight="bold")
    ax2.set_xlim(0, 0.44)
    ax2.grid(axis="x", color=GRID, ls=":", lw=1.0)
    ax2.tick_params(axis="x", colors=SUBTEXT)
    for sp in ax2.spines.values():
        sp.set_color(GRID)

    notes = [
        f"Brier: {b_uninfo:.3f}  |  事前情報利得: {ig_uninfo:+.2f} bit\n（※後付け解釈なら見かけ99.1%的中）",
        f"Brier: {b_over:.3f}  |  事前情報利得: {ig_over:+.2f} bit\n（※外した時のペナルティが極大）",
        f"Brier: {b_base:.3f}  |  基準線 (0.00 bit)",
        f"Brier: {b_cal:.3f}  |  事前情報利得: {ig_cal:+.2f} bit\n（※誤差を観測しベイズ更新可能）",
    ]
    for bar, note in zip(bars, notes):
        w = bar.get_width()
        ax2.text(
            w + 0.007,
            bar.get_y() + bar.get_height() / 2,
            note,
            va="center",
            ha="left",
            color=TEXT,
            fontsize=8.8,
        )

    ax2.set_title("② 事前宣言モデルのBrierスコア比較（低いほど優秀）", color=TEXT, fontsize=13, fontweight="bold", pad=12)
    ax2.set_xlabel("Brier Score（平均二乗誤差：0.00が完全予測、0.25が無情報コイン投げ）", color=SUBTEXT, fontsize=10)

    fig.suptitle(
        "情報理論で解剖する「予言の錯覚」vs「反証可能な予測モデル」",
        color=TEXT,
        fontsize=16,
        fontweight="bold",
        y=0.98,
    )
    fig.text(
        0.5,
        0.015,
        "再現コード: scripts/prophecy_falsifiability_sim.py (n=10,000試行, seed=20261227)  |  『百詩篇』標準詩数 N=942（1568年リゴー版基準）",
        ha="center",
        color=SUBTEXT,
        fontsize=9,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    out = Path(__file__).resolve().parent.parent / "images" / "chart_texas_sharpshooter_sim.png"
    fig.savefig(out, dpi=200, facecolor=BG)
    plt.close(fig)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
