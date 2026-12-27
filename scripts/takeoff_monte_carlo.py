#!/usr/bin/env python3
"""
2025-2030年 再帰的AI自己改善（知能爆発）モデルの10,000試行モンテカルロ・シミュレーション。
同じ2025-2026年の観測データから出発しても、フィードバック指数(β)・計算資源ボトルネック・
セマンティック崩壊(Kong et al., Nature Machine Intelligence, Dec 2026)の仮定次第で
2027年以降の軌道が劇的に分岐することを示す。

出力: ../images/chart_monte_carlo_takeoff_vs_damping.png
"""

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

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


def simulate_regime(
    rng: np.random.Generator,
    n_trials: int,
    years: np.ndarray,
    beta_mean: float,
    beta_std: float,
    compute_cap: float,
    collapse_rate: float,
    noise_sigma: float,
) -> np.ndarray:
    """
    AI R&D実効進歩倍率 M(t) の離散時間確率シミュレーション。
    初期値(2025.0): M = 1.0x（人間中心の研究ベースライン）
    2026.9(2026年11月): 観測範囲(約1.2x〜1.8x)を自然に通過する係数を設定。
    """
    dt = years[1] - years[0]
    steps = len(years)
    M = np.ones((n_trials, steps), dtype=np.float64)

    betas = np.clip(rng.normal(beta_mean, beta_std, size=n_trials), 0.15, 1.55)
    base_drift = rng.normal(0.24, 0.04, size=n_trials)
    # フィードバック強度（初期2025-2026の緩やかな上昇に整合）
    k_fb = rng.normal(0.18, 0.03, size=n_trials)

    for i in range(1, steps):
        t_elapsed = years[i] - years[0]
        prev = M[:, i - 1]
        # 計算資源・電力・実験スループットによる飽和係数 (Michaelis-Menten型)
        physical_damping = 1.0 / (1.0 + (prev / compute_cap) ** 1.2)
        # 閉ループにおけるセマンティック崩壊減衰 (Kong et al., 2026の知見を反映)
        semantic_damping = np.exp(-collapse_rate * np.maximum(0.0, t_elapsed - 1.5))

        # 対数進歩率: ベースライン + 再帰的自己改善項
        recursive_term = k_fb * (np.maximum(prev - 1.0, 0.0) ** betas) * physical_damping * semantic_damping
        drift = (base_drift * physical_damping + recursive_term) * dt
        shock = rng.normal(0.0, noise_sigma * np.sqrt(dt), size=n_trials)

        nxt = prev * np.exp(np.clip(drift + shock, -0.35, 0.85))
        M[:, i] = np.clip(nxt, 1.0, 120.0)

    return M


def main() -> None:
    rng = np.random.default_rng(20270101)
    n_trials = 10_000
    years = np.linspace(2025.0, 2030.0, 61)  # 月次ステップ

    # Regime A: AI 2027 競争シナリオ型（超指数フィードバック β > 1, 高い物理上限）
    reg_a = simulate_regime(
        rng, n_trials, years,
        beta_mean=1.22, beta_std=0.14, compute_cap=90.0, collapse_rate=0.0, noise_sigma=0.10
    )
    # Regime B: 計算資源・電力・実験ボトルネック型（収穫逓減 β < 1）
    reg_b = simulate_regime(
        rng, n_trials, years,
        beta_mean=0.65, beta_std=0.12, compute_cap=8.5, collapse_rate=0.08, noise_sigma=0.09
    )
    # Regime C: セマンティック崩壊＋実世界検証の壁型（閉ループ多様性喪失）
    reg_c = simulate_regime(
        rng, n_trials, years,
        beta_mean=0.45, beta_std=0.10, compute_cap=4.2, collapse_rate=0.45, noise_sigma=0.08
    )

    idx_2026_11 = np.argmin(np.abs(years - 2026.85))
    idx_2027_12 = np.argmin(np.abs(years - 2027.95))
    idx_2029_12 = np.argmin(np.abs(years - 2029.95))

    print("=== 10,000試行モンテカルロ結果 (AI R&D 実効進歩倍率 M(t)) ===")
    for name, arr in [("Regime A (超指数テイクオフ)", reg_a), ("Regime B (物理・収穫逓減)", reg_b), ("Regime C (セマンティック崩壊)", reg_c)]:
        m_26 = np.median(arr[:, idx_2026_11])
        m_27, p10_27, p90_27 = np.percentile(arr[:, idx_2027_12], [50, 10, 90])
        m_29 = np.median(arr[:, idx_2029_12])
        p_gt10_27 = np.mean(arr[:, idx_2027_12] >= 10.0) * 100
        p_gt10_29 = np.mean(arr[:, idx_2029_12] >= 10.0) * 100
        print(
            f"{name}: 2026.11中央値={m_26:.2f}x | "
            f"2027年末中央値={m_27:.2f}x (P10={p10_27:.2f}x, P90={p90_27:.2f}x) | "
            f"2027年末>=10x確率={p_gt10_27:.1f}% | 2029年末中央値={m_29:.2f}x (>=10x={p_gt10_29:.1f}%)"
        )

    # --- 描画 ---
    fig, ax = plt.subplots(figsize=(13.5, 7.2), dpi=200)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(PANEL)

    specs = [
        (reg_a, CRIMSON, "シナリオA：AI 2027 競争型（超指数フィードバック β≈1.22, 障壁小）"),
        (reg_b, CYAN, "シナリオB：物理・計算資源ボトルネック型（収穫逓減 β≈0.65）"),
        (reg_c, EMERALD, "シナリオC：セマンティック崩壊・検証の壁型（閉ループ多様性減衰）"),
    ]

    for arr, col, lbl in specs:
        p10, p50, p90 = np.percentile(arr, [10, 50, 90], axis=0)
        ax.fill_between(years, p10, p90, color=col, alpha=0.14)
        ax.plot(years, p50, color=col, lw=2.8, label=lbl)

    # 現在地 (2026年12月27日)
    now_x = 2026.98
    ax.axvline(now_x, color=GOLD, ls="--", lw=1.8, zorder=5)
    ax.axvspan(2025.0, now_x, color="#334155", alpha=0.18)

    # 観測点マーカー (2026年11月 METR Anthropic内部評価 1.7x)
    ax.scatter([2026.85], [1.7], color=GOLD, s=110, zorder=7, edgecolor=BG, linewidth=1.8)
    ax.annotate(
        "現在地：2026年12月末\nMETRのAnthropic評価は\n進歩率 1.7倍（非公開根拠あり）\n→ 3軌道はまだ判別困難な領域",
        xy=(2026.85, 1.7),
        xytext=(2025.12, 20.0),
        color=TEXT,
        fontsize=9.6,
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.55", facecolor="#1e293b", edgecolor=GOLD, lw=1.4),
        arrowprops=dict(arrowstyle="->", color=GOLD, lw=1.6, connectionstyle="arc3,rad=0.18"),
    )

    # 臨界ライン 10x
    ax.axhline(10.0, color=CRIMSON, ls=":", lw=1.4, alpha=0.8)
    ax.text(2025.10, 10.9, "10倍ライン：人間の監督速度を超過し始める警戒域（AI 2027のAgent-3〜4水準）", color=CRIMSON, fontsize=9.0, fontweight="bold")

    # 右端に2029年末の中央値ラベル
    for arr, col, short in [(reg_a, CRIMSON, "A"), (reg_b, CYAN, "B"), (reg_c, EMERALD, "C")]:
        end_val = np.median(arr[:, -1])
        lbl_end = f"{short}: ≥100x" if end_val >= 100.0 else f"{short}: {end_val:.1f}x"
        ax.text(2030.04, end_val, lbl_end, color=col, fontsize=10, fontweight="bold", va="center")

    ax.set_yscale("log")
    ax.set_ylim(0.95, 165)
    ax.set_xlim(2025.0, 2030.52)
    ax.set_yticks([1, 2, 5, 10, 25, 50, 100])
    ax.set_yticklabels(["1x", "2x", "5x", "10x", "25x", "50x", "100x"])

    ax.set_title(
        "再帰的AI自己改善（知能爆発）10,000試行モンテカルロ・シミュレーション（2025–2030年）",
        color=TEXT,
        fontsize=14.5,
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("年（太線＝中央値、薄帯＝10〜90パーセンタイル区間）", color=SUBTEXT, fontsize=10.5)
    ax.set_ylabel("AI研究開発の実効進歩倍率 M(t)（対数スケール, 2025年初=1x）", color=SUBTEXT, fontsize=10.5)
    ax.grid(which="major", color=GRID, ls=":", lw=1.0)
    ax.tick_params(colors=SUBTEXT)
    for sp in ax.spines.values():
        sp.set_color(GRID)

    ax.legend(loc="upper left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=9.8)
    fig.text(
        0.5,
        0.015,
        "再現コード: scripts/takeoff_monte_carlo.py (各シナリオ10,000試行, seed=20270101)  |  同じ2025–2026データでも前提パラメータで2027年以降が数桁分岐する",
        ha="center",
        color=SUBTEXT,
        fontsize=9,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.98])
    out = Path(__file__).resolve().parent.parent / "images" / "chart_monte_carlo_takeoff_vs_damping.png"
    fig.savefig(out, dpi=200, facecolor=BG)
    plt.close(fig)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
