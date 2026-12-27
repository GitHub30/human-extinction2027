#!/usr/bin/env python3
"""
ノストラダムスの予言(942篇)と反証可能な定量予測(AI 2027等)を、
(1) Look-Elsewhere Effect（独立 vs 相関ありベータ二項モデル）
(2) 真のベイズ較正モデル（ECE検証付き） vs 過信モデル vs ベースレート vs 反証不能予言(NaN)
で比較する再現スクリプト。

出力: ../images/chart_texas_sharpshooter_sim.png
"""

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm


def setup_japanese_font() -> None:
    """Linux / macOS / Windows で日本語フォントを自動検出して設定する。"""
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
        "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "C:/Windows/Fonts/meiryo.ttc",
        "C:/Windows/Fonts/YuGothR.ttc",
    ]
    for fp in candidates:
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


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def logit(p: np.ndarray) -> np.ndarray:
    p_c = np.clip(p, 1e-9, 1.0 - 1e-9)
    return np.log(p_c / (1.0 - p_c))


def bayesian_posterior_prob(
    z: np.ndarray, mu_0: float, sigma_theta: float, sigma_eps: float
) -> np.ndarray:
    """
    潜在ロジット θ ~ N(mu_0, sigma_theta^2), 観測シグナル Z = θ + ε (ε ~ N(0, sigma_eps^2))
    の下での厳密なベイズ事後発生確率 P(Y=1 | Z) = E[sigmoid(θ) | Z] を
    ガウス・エルミート求積で計算する（オラクル未使用・理論上完全較正）。
    """
    var_theta = sigma_theta ** 2
    var_eps = sigma_eps ** 2
    post_var = 1.0 / (1.0 / var_theta + 1.0 / var_eps)
    post_std = np.sqrt(post_var)
    post_mean = post_var * (mu_0 / var_theta + z / var_eps)

    # 32点ガウス・エルミート求積で E[sigmoid(post_mean + post_std * u)] を高精度積分
    nodes, weights = np.polynomial.hermite.hermgauss(32)
    weights = weights / np.sqrt(np.pi)
    u = np.sqrt(2.0) * nodes  # N(0, 1) 変換
    probs = sigmoid(post_mean[:, None] + post_std * u[None, :]) @ weights
    return probs


def expected_calibration_error(y: np.ndarray, p: np.ndarray, n_bins: int = 10) -> float:
    """10ビン Expected Calibration Error (ECE) を算出する。"""
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y)
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (p >= lo) & (p < hi if hi < 1.0 else p <= hi)
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(float(np.mean(p[mask]) - np.mean(y[mask])))
    return float(ece)


def brier_score(y: np.ndarray, p: np.ndarray) -> float:
    return float(np.mean((p - y) ** 2))


def log_info_gain_bits(y: np.ndarray, p: np.ndarray, p_base: np.ndarray) -> float:
    eps = 1e-9
    p_c = np.clip(p, eps, 1.0 - eps)
    pb_c = np.clip(p_base, eps, 1.0 - eps)
    ll = y * np.log2(p_c) + (1.0 - y) * np.log2(1.0 - p_c)
    ll_b = y * np.log2(pb_c) + (1.0 - y) * np.log2(1.0 - pb_c)
    return float(np.mean(ll - ll_b))


def main() -> None:
    setup_japanese_font()
    rng = np.random.default_rng(20261227)

    # ================================================================
    # 1. 多重検定（Look-Elsewhere Effect）: 独立 vs 相関ありベータ二項モデル
    # ================================================================
    n_grid = np.arange(1, 1001)
    n_nostra = 942  # 1568年ブノワ・リゴー版『百詩篇』の標準四行詩数
    p_base_match = 0.005  # 1篇あたり後付け偶然一致率 0.5%

    # 独立モデル: P(>=1 hit) = 1 - (1 - p)^N
    p_ind_001 = 1.0 - (1.0 - 0.001) ** n_grid
    p_ind_005 = 1.0 - (1.0 - p_base_match) ** n_grid
    p_ind_010 = 1.0 - (1.0 - 0.010) ** n_grid

    # 相関モデル（同一著者の定型語彙による正の相関 ρ=0.02 をベータ二項分布で表現）
    # E[q] = p = 0.005, Var(q) = ρ * p(1-p) => alpha + beta = (1 - ρ) / ρ = 49
    rho = 0.02
    s_conc = (1.0 - rho) / rho
    a_bb = p_base_match * s_conc
    b_bb = (1.0 - p_base_match) * s_conc
    # P(>=1 hit | N) = 1 - E[(1 - q)^N] を 50,000 サンプルで数値積分
    q_samples = rng.beta(a_bb, b_bb, size=50_000)
    p_corr_005 = 1.0 - np.mean((1.0 - q_samples[:, None]) ** n_grid[None, :], axis=0)

    print("=== 1. 多重検定（Look-Elsewhere Effect, N=942） ===")
    print(f"独立モデル (p=0.001): P(>=1 hit) = {p_ind_001[n_nostra-1]*100:.2f}%")
    print(f"独立モデル (p=0.005): P(>=1 hit) = {p_ind_005[n_nostra-1]*100:.2f}% (期待ヒット数={n_nostra*0.005:.2f}篇)")
    print(f"相関モデル (p=0.005, rho={rho}): P(>=1 hit) = {p_corr_005[n_nostra-1]*100:.2f}% (語彙相関による下振れ込み)")
    print(f"独立モデル (p=0.010): P(>=1 hit) = {p_ind_010[n_nostra-1]*100:.2f}%")

    # ================================================================
    # 2. Proper Scoring Rule 比較（オラクル未使用・真のベイズ較正モデル）
    # ================================================================
    n_events = 20_000
    mu_0 = -0.85        # 事前ベースレート約33%相当
    sigma_theta = 1.35  # イベント間の真の難易度のばらつき
    sigma_eps = 1.05    # 予測者が観測するシグナルのノイズ

    theta = rng.normal(mu_0, sigma_theta, size=n_events)
    true_p = sigmoid(theta)
    y = rng.binomial(1, true_p)

    # 予測者は真の theta ではなくノイズ混入シグナル Z のみを観測する
    z_obs = theta + rng.normal(0.0, sigma_eps, size=n_events)

    p_base = np.full(n_events, float(np.mean(y)))
    p_bayes = bayesian_posterior_prob(z_obs, mu_0, sigma_theta, sigma_eps)
    # 過信モデル: 同じ観測シグナルを使いながらロジットを τ=2.4倍に極端化
    p_overconf = sigmoid(2.4 * logit(p_bayes))

    b_base = brier_score(y, p_base)
    b_over = brier_score(y, p_overconf)
    b_bayes = brier_score(y, p_bayes)

    ig_over = log_info_gain_bits(y, p_overconf, p_base)
    ig_bayes = log_info_gain_bits(y, p_bayes, p_base)

    ece_over = expected_calibration_error(y, p_overconf)
    ece_bayes = expected_calibration_error(y, p_bayes)

    print("\n=== 2. 事前宣言モデルのProper Scoring Rule検証 (n=20,000, オラクル未使用) ===")
    print(f"反証不能な曖昧予言    : Brier=NaN (事前確率q・判定条件yが未定義のため採点不可)")
    print(f"過信終末モデル(τ=2.4) : Brier={b_over:.4f}, InfoGain={ig_over:+.3f} bits, ECE={ece_over:.4f}")
    print(f"ベースレート基準      : Brier={b_base:.4f}, InfoGain=+0.000 bits, ECE=0.0000")
    print(f"ベイズ較正定量モデル  : Brier={b_bayes:.4f}, InfoGain={ig_bayes:+.3f} bits, ECE={ece_bayes:.4f}")

    # ================================================================
    # 3. グラフ描画
    # ================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.4, 6.9), dpi=200)
    fig.patch.set_facecolor(BG)

    # Left: Look-Elsewhere Effect
    ax1.set_facecolor(PANEL)
    ax1.plot(n_grid, p_ind_010 * 100, color=CRIMSON, lw=2.0, label="独立モデル（偶然一致率 p=1.0% / 篇）")
    ax1.plot(n_grid, p_ind_005 * 100, color=GOLD, lw=2.8, label="独立モデル（p=0.5% / 篇）")
    ax1.plot(n_grid, p_corr_005 * 100, color=CYAN, lw=2.4, ls="--", label="相関ベータ二項モデル（p=0.5%, 語彙相関 ρ=0.02）")
    ax1.plot(n_grid, p_ind_001 * 100, color=SUBTEXT, lw=1.8, label="独立モデル（p=0.1% / 篇）")

    ax1.axvline(n_nostra, color=GOLD, ls=":", lw=1.5, alpha=0.9)
    y_ind_942 = p_ind_005[n_nostra - 1] * 100
    y_cor_942 = p_corr_005[n_nostra - 1] * 100
    ax1.scatter([n_nostra, n_nostra], [y_ind_942, y_cor_942], color=[GOLD, CYAN], s=85, zorder=6, edgecolor=BG, lw=1.6)
    ax1.annotate(
        f"『百詩篇』全942篇 (p=0.5%)\n・独立仮定: {y_ind_942:.1f}% が後付け的中\n・語彙相関ありでも: {y_cor_942:.1f}%",
        xy=(n_nostra, y_cor_942),
        xytext=(430, 38),
        color=TEXT,
        fontsize=9.8,
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.55", facecolor="#1e293b", edgecolor=GOLD, lw=1.4),
        arrowprops=dict(arrowstyle="->", color=CYAN, lw=1.5, connectionstyle="arc3,rad=-0.16"),
    )

    ax1.set_title("① 多重検定（Look-Elsewhere効果）：詩数 N と後付け的中確率", color=TEXT, fontsize=12.4, fontweight="bold", pad=12)
    ax1.set_xlabel("予言書に含まれる曖昧な詩の数 N（篇）", color=SUBTEXT, fontsize=10.2)
    ax1.set_ylabel("少なくとも1篇が事後解釈で一致する確率（%）", color=SUBTEXT, fontsize=10.2)
    ax1.set_xlim(0, 1020)
    ax1.set_ylim(0, 105)
    ax1.grid(color=GRID, ls=":", lw=1.0)
    ax1.tick_params(colors=SUBTEXT)
    for sp in ax1.spines.values():
        sp.set_color(GRID)
    ax1.legend(loc="lower right", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8.8)

    # Right: Proper Scoring Rule comparison (with explicit NaN category!)
    ax2.set_facecolor(PANEL)
    categories = [
        "反証不能な曖昧予言\n（事前確率q・判定y未定義）",
        "過信型の終末モデル\n（同じ観測をロジット2.4倍過信）",
        "ベースレート基準\n（常に平均発生率を予測）",
        "ベイズ較正済み定量モデル\n（観測Zから厳密事後確率を算出）",
    ]
    y_pos = np.arange(len(categories))

    # Row 0: Hatched "Undefined / NaN" visual block (NOT a numeric score!)
    ax2.barh(
        [0], [0.28], color="#1e293b", height=0.55, edgecolor=GOLD, linewidth=1.6, hatch="////"
    )
    ax2.text(
        0.015, 0,
        "採点不能（Brier = NaN / 情報利得 = 定義不可）\n事前テスト不能なため検証ベンチマークに載せられない",
        va="center", ha="left", color=GOLD, fontsize=9.1, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BG, edgecolor="none", alpha=0.88),
    )

    # Rows 1-3: Actual Brier scores
    vals = [b_over, b_base, b_bayes]
    cols = [CRIMSON, SUBTEXT, EMERALD]
    bars = ax2.barh([1, 2, 3], vals, color=cols, height=0.55, edgecolor=BG, linewidth=1.2)
    notes = [
        f"Brier: {b_over:.3f} | 情報利得: {ig_over:+.3f} bit\nECE(較正誤差): {ece_over:.3f}（極端予測の罰則大）",
        f"Brier: {b_base:.3f} | 基準線 (0.000 bit)\nECE: 0.000",
        f"Brier: {b_bayes:.3f} | 情報利得: {ig_bayes:+.3f} bit\nECE: {ece_bayes:.3f}（誤差観測→ベイズ更新可）",
    ]
    for bar, note in zip(bars, notes):
        ax2.text(
            bar.get_width() + 0.008,
            bar.get_y() + bar.get_height() / 2,
            note, va="center", ha="left", color=TEXT, fontsize=8.8,
        )

    ax2.invert_yaxis()
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(categories, color=TEXT, fontsize=9.3, fontweight="bold")
    ax2.set_xlim(0, 0.45)
    ax2.grid(axis="x", color=GRID, ls=":", lw=1.0)
    ax2.tick_params(axis="x", colors=SUBTEXT)
    for sp in ax2.spines.values():
        sp.set_color(GRID)
    ax2.set_title("② Proper Scoring Rule比較（Brierスコアは低いほど優秀）", color=TEXT, fontsize=12.4, fontweight="bold", pad=12)
    ax2.set_xlabel("Brier Score（平均二乗誤差：0.00が完全予測）", color=SUBTEXT, fontsize=10.2)

    fig.suptitle(
        "情報理論で解剖する「予言の錯覚」vs「反証可能なベイズ定量予測」",
        color=TEXT, fontsize=15.5, fontweight="bold", y=0.98,
    )
    fig.text(
        0.5, 0.015,
        "再現コード: scripts/prophecy_falsifiability_sim.py (n=20,000, seed=20261227, オラクル未使用)  |  『百詩篇』標準詩数 N=942（1568年リゴー版）",
        ha="center", color=SUBTEXT, fontsize=8.8,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    out = Path(__file__).resolve().parent.parent / "images" / "chart_texas_sharpshooter_sim.png"
    fig.savefig(out, dpi=200, facecolor=BG)
    plt.close(fig)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
