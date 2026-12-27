#!/usr/bin/env python3
"""
再帰的AI研究開発（知能爆発）の概念的トイモデルによる
観測条件付きモンテカルロ感度分析（Bayesian Importance Sampling）および単一因子アブレーション。

【数理モデル】
Charles Jones (1995) / Davidson 型の準内生成長方程式に、
Hill 阻害型の物理・計算資源ボトルネック関数と閉ループ減衰項を導入：
  d(ln M) / dt = [r_0 + k * M^(alpha - 1) * D_sem(t)] * Phi_Hill(M)
  Phi_Hill(M)  = 1 / (1 + (M / C_cap)^1.2)
  - alpha > 1 : 真の超指数（有限時間発散領域）
  - alpha = 1 : 一定率の指数成長
  - alpha < 1 : 真の収穫逓減（成長率が減速）

※本スクリプトは実証予測ではなく、同じ 2025.0(=1.0x) -> 2026.85(=1.7x ± 0.35x) の
  観測データで事後条件付けしても、未確定パラメータ（alpha, C_cap, lambda）次第で
  2027年以降の軌道が数桁分岐することを示す構造的感度分析である。

出力: ../images/chart_monte_carlo_takeoff_vs_damping.png
"""

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm


def setup_japanese_font() -> None:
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

CAP_PLOT = 100.0  # 表示・発散判定の打ち切り上限（100x超は発散域扱い）


def weighted_quantiles(values: np.ndarray, weights: np.ndarray, qs: list[float]) -> np.ndarray:
    """重み付き分位点（Importance Sampling 事後分位点）を算出する。"""
    order = np.argsort(values)
    v_sorted = values[order]
    w_sorted = weights[order]
    cdf = np.cumsum(w_sorted)
    cdf /= cdf[-1]
    return np.interp(qs, cdf, v_sorted)


def simulate_conditioned_regime(
    rng: np.random.Generator,
    n_trials: int,
    years: np.ndarray,
    alpha_mean: float,
    alpha_std: float,
    c_cap: float,
    collapse_rate: float,
    obs_year: float = 2026.8333,  # 2026年11月
    obs_val: float = 1.70,
    obs_sigma_log: float = 0.20,
) -> tuple[np.ndarray, np.ndarray]:
    """
    事前分布から軌道群を生成し、2026年11月観測値 (1.70x, 対数標準誤差 0.20) に対する
    ガウス尤度で Importance Sampling 事後重み付けを行う。
    """
    dt = years[1] - years[0]
    steps = len(years)
    M = np.ones((n_trials, steps), dtype=np.float64)

    alphas = rng.normal(alpha_mean, alpha_std, size=n_trials)
    # r_0, k は全レジームで同一の緩やかな事前分布からサンプルし、尤度で条件付ける
    r0 = np.clip(rng.normal(0.14, 0.06, size=n_trials), 0.02, 0.35)
    k_fb = np.clip(rng.normal(0.16, 0.06, size=n_trials), 0.02, 0.45)
    noise_sigma = 0.09

    for i in range(1, steps):
        t_elapsed = years[i] - years[0]
        prev = M[:, i - 1]
        # Hill 阻害型ボトルネック関数 (Hill 係数 n=1.2)
        phi_hill = 1.0 / (1.0 + (prev / c_cap) ** 1.2)
        # 閉ループ多様性減衰（2026年以降に顕在化する概念項）
        d_sem = np.exp(-collapse_rate * np.maximum(0.0, t_elapsed - 1.0))

        # 準内生成長方程式: d(ln M)/dt = [r0 + k * M^(alpha - 1) * d_sem] * phi_hill
        log_rate = (r0 + k_fb * (prev ** (alphas - 1.0)) * d_sem) * phi_hill
        shock = rng.normal(0.0, noise_sigma * np.sqrt(dt), size=n_trials)
        # 数値オーバーフロー防止のため1ステップ増分のみ上限を置く（100x超は発散域として記録）
        step_inc = np.clip(log_rate * dt + shock, -0.40, 2.50)
        M[:, i] = np.clip(prev * np.exp(step_inc), 0.8, 1e4)

    # 観測点 (2026年11月 = 1.70x) に対する事後重み（Importance Sampling）
    idx_obs = int(np.argmin(np.abs(years - obs_year)))
    log_ll = -0.5 * ((np.log(M[:, idx_obs]) - np.log(obs_val)) / obs_sigma_log) ** 2
    log_ll -= np.max(log_ll)
    weights = np.exp(log_ll)
    weights /= np.sum(weights)
    return M, weights


def main() -> None:
    setup_japanese_font()
    rng = np.random.default_rng(20270101)
    n_trials = 10_000
    years = np.linspace(2025.0, 2030.0, 61)  # 月次 (dt = 1/12 年), 2028.0=2027年末, 2030.0=2029年末

    idx_26_11 = int(np.argmin(np.abs(years - (2025.0 + 22 / 12))))  # 2026年11月
    idx_27_end = int(np.argmin(np.abs(years - 2028.0)))             # 2027年末 (=2028.0)
    idx_29_end = int(np.argmin(np.abs(years - 2030.0)))             # 2029年末 (=2030.0)

    # 3つの比較レジーム（すべて同一の事前r0/k分布＋同一の2026年11月観測1.7xでベイズ条件付け）
    reg_a, w_a = simulate_conditioned_regime(rng, n_trials, years, alpha_mean=1.75, alpha_std=0.15, c_cap=200.0, collapse_rate=0.00)
    reg_b, w_b = simulate_conditioned_regime(rng, n_trials, years, alpha_mean=0.75, alpha_std=0.12, c_cap=12.0,  collapse_rate=0.05)
    reg_c, w_c = simulate_conditioned_regime(rng, n_trials, years, alpha_mean=0.55, alpha_std=0.10, c_cap=6.0,   collapse_rate=0.35)

    # 単一因子アブレーション（ベースライン alpha=1.75, C_cap=200, lambda=0.0 から1因子ずつ変更）
    abl_specs = [
        ("基準（超指数 α=1.75, 障壁小）",              1.75, 200.0, 0.00, CRIMSON),
        ("αのみ変更（指数成長 α=1.00）",               1.00, 200.0, 0.00, GOLD),
        ("αのみ変更（収穫逓減 α=0.55）",               0.55, 200.0, 0.00, CYAN),
        ("物理上限のみ変更（C_cap=12x, α=1.75維持）",  1.75,  12.0, 0.00, "#a78bfa"),
        ("減衰項のみ変更（λ=0.35, α=1.75維持）",       1.75, 200.0, 0.35, EMERALD),
    ]
    abl_results = []
    for label, a_m, cap_v, col_v, col_hex in abl_specs:
        m_ab, w_ab = simulate_conditioned_regime(rng, n_trials, years, a_m, 0.15, cap_v, col_v)
        med_27 = float(weighted_quantiles(m_ab[:, idx_27_end], w_ab, [0.5])[0])
        med_29 = float(weighted_quantiles(m_ab[:, idx_29_end], w_ab, [0.5])[0])
        p10x_27 = float(np.sum(w_ab[m_ab[:, idx_27_end] >= 10.0]) * 100.0)
        p10x_29 = float(np.sum(w_ab[m_ab[:, idx_29_end] >= 10.0]) * 100.0)
        abl_results.append((label, med_27, med_29, p10x_27, p10x_29, col_hex))

    print("=== 1. 観測条件付きモンテカルロ結果 (n=10,000, 2026年11月=1.70xでベイズ重み付け) ===")
    for name, arr, w in [
        ("シナリオA (超指数 α=1.75)",    reg_a, w_a),
        ("シナリオB (収穫逓減+物理上限)", reg_b, w_b),
        ("シナリオC (逓減+物理+閉ループ減衰)", reg_c, w_c),
    ]:
        m26 = weighted_quantiles(arr[:, idx_26_11], w, [0.5])[0]
        p10_27, m27, p90_27 = weighted_quantiles(arr[:, idx_27_end], w, [0.1, 0.5, 0.9])
        m29 = weighted_quantiles(arr[:, idx_29_end], w, [0.5])[0]
        p10x_27 = np.sum(w[arr[:, idx_27_end] >= 10.0]) * 100.0
        p10x_29 = np.sum(w[arr[:, idx_29_end] >= 10.0]) * 100.0
        ess = 1.0 / np.sum(w ** 2)
        m29_str = ">100x(発散域)" if m29 > CAP_PLOT else f"{m29:.2f}x"
        print(
            f"{name:24s}: ESS={ess:5.0f} | 2026.11={m26:.2f}x | "
            f"2027年末={m27:.2f}x [P10={p10_27:.2f}x, P90={p90_27:.2f}x, >=10x:{p10x_27:.1f}%] | "
            f"2029年末={m29_str} (>=10x:{p10x_29:.1f}%)"
        )

    print("\n=== 2. 単一因子アブレーション（どのパラメータが2029年末中央値を最も動かすか） ===")
    for label, med_27, med_29, p10x_27, p10x_29, _ in abl_results:
        m29_s = ">100x" if med_29 > CAP_PLOT else f"{med_29:.2f}x"
        print(f"{label:34s}: 2027年末={med_27:5.2f}x (>=10x:{p10x_27:4.1f}%) | 2029年末={m29_s:>6s} (>=10x:{p10x_29:5.1f}%)")

    # ================================================================
    # グラフ描画（左：事後軌道ファン / 右：単一因子アブレーション）
    # ================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.8, 7.2), dpi=200, gridspec_kw={"width_ratios": [1.35, 1.0]})
    fig.patch.set_facecolor(BG)

    # Left panel: Conditioned posterior trajectories
    ax1.set_facecolor(PANEL)
    specs = [
        (reg_a, w_a, CRIMSON, "シナリオA：超指数テイクオフ（α=1.75, 障壁小）"),
        (reg_b, w_b, CYAN,    "シナリオB：収穫逓減＋物理上限（α=0.75, C_cap=12x）"),
        (reg_c, w_c, EMERALD, "シナリオC：逓減＋物理＋閉ループ減衰（α=0.55, λ=0.35）"),
    ]
    for arr, w, col, lbl in specs:
        p10 = np.array([weighted_quantiles(arr[:, i], w, [0.1])[0] for i in range(len(years))])
        p50 = np.array([weighted_quantiles(arr[:, i], w, [0.5])[0] for i in range(len(years))])
        p90 = np.array([weighted_quantiles(arr[:, i], w, [0.9])[0] for i in range(len(years))])
        ax1.fill_between(years, np.minimum(p10, CAP_PLOT), np.minimum(p90, CAP_PLOT), color=col, alpha=0.14)
        ax1.plot(years, np.minimum(p50, CAP_PLOT), color=col, lw=2.8, label=lbl)

    now_x = 2026.986  # 2026年12月27日
    ax1.axvline(now_x, color=GOLD, ls="--", lw=1.6, zorder=5)
    ax1.axvspan(2025.0, now_x, color="#334155", alpha=0.16)

    ax1.scatter([2026.8333], [1.70], color=GOLD, s=110, zorder=7, edgecolor=BG, lw=1.8)
    ax1.annotate(
        "観測条件付け点（2026年11月）\nM ≈ 1.7x（AIFP換算値）\n→ 同一データでベイズ更新しても\n  3軌道はここで重なり判別不能",
        xy=(2026.8333, 1.70),
        xytext=(2025.10, 19.0),
        color=TEXT, fontsize=9.2, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.50", facecolor="#1e293b", edgecolor=GOLD, lw=1.3),
        arrowprops=dict(arrowstyle="->", color=GOLD, lw=1.5, connectionstyle="arc3,rad=0.16"),
    )

    ax1.axhline(10.0, color=CRIMSON, ls=":", lw=1.3, alpha=0.8)
    ax1.text(2025.08, 10.9, "10x警戒域：人間の監督速度を超過し始める水準", color=CRIMSON, fontsize=8.8, fontweight="bold")

    # Right-end labels at 2030.0 (2029年末) matching stdout verbatim
    for arr, w, col, short in [(reg_a, w_a, CRIMSON, "A"), (reg_b, w_b, CYAN, "B"), (reg_c, w_c, EMERALD, "C")]:
        end_val = float(weighted_quantiles(arr[:, idx_29_end], w, [0.5])[0])
        if end_val > CAP_PLOT:
            ax1.text(2030.06, 92.0, f"{short}: >100x▲", color=col, fontsize=9.8, fontweight="bold", va="center")
        else:
            ax1.text(2030.06, end_val, f"{short}: {end_val:.2f}x", color=col, fontsize=9.8, fontweight="bold", va="center")

    ax1.set_yscale("log")
    ax1.set_ylim(0.95, 115)
    ax1.set_xlim(2025.0, 2030.72)
    ax1.set_yticks([1, 2, 5, 10, 25, 50, 100])
    ax1.set_yticklabels(["1x", "2x", "5x", "10x", "25x", "50x", "100x(上限)"])
    ax1.set_title("① 観測条件付き事後軌道（太線＝中央値、薄帯＝P10–P90）", color=TEXT, fontsize=12.0, fontweight="bold", pad=12)
    ax1.set_xlabel("年（2028.0＝2027年末、2030.0＝2029年末）", color=SUBTEXT, fontsize=10.0)
    ax1.set_ylabel("AI研究開発 実効進歩倍率 M(t)（対数軸）", color=SUBTEXT, fontsize=10.0)
    ax1.grid(which="major", color=GRID, ls=":", lw=0.9)
    ax1.tick_params(colors=SUBTEXT)
    for sp in ax1.spines.values():
        sp.set_color(GRID)
    ax1.legend(loc="upper left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8.4)

    # Right panel: Single-factor sensitivity ablation (2029年末 >=10x probability & median)
    ax2.set_facecolor(PANEL)
    y_pos = np.arange(len(abl_results))
    probs = [r[4] for r in abl_results]
    cols_ab = [r[5] for r in abl_results]
    bars = ax2.barh(y_pos, probs, color=cols_ab, height=0.55, edgecolor=BG, lw=1.2)
    ax2.invert_yaxis()
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([r[0] for r in abl_results], color=TEXT, fontsize=9.0, fontweight="bold")
    ax2.set_xlim(0, 138)
    ax2.set_xticks([0, 25, 50, 75, 100])
    ax2.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], color=SUBTEXT, fontsize=9.2)
    ax2.grid(axis="x", color=GRID, ls=":", lw=0.9)
    for sp in ax2.spines.values():
        sp.set_color(GRID)

    for bar, (_, med_27, med_29, p10x_27, p10x_29, _) in zip(bars, abl_results):
        m29_s = ">100x" if med_29 > CAP_PLOT else f"{med_29:.1f}x"
        ax2.text(
            bar.get_width() + 2.5,
            bar.get_y() + bar.get_height() / 2,
            f"{p10x_29:.1f}%\n(29年末中央値: {m29_s})",
            va="center", ha="left", color=TEXT, fontsize=8.6, fontweight="bold",
        )

    ax2.set_title("② 単一因子アブレーション（2029年末に10x超となる事後確率）", color=TEXT, fontsize=12.0, fontweight="bold", pad=12)
    ax2.set_xlabel("2029年末時点で M(t) ≥ 10x となる事後確率（%）", color=SUBTEXT, fontsize=10.0)

    fig.suptitle(
        "準内生成長トイモデルによる観測条件付きモンテカルロ感度分析（各10,000試行）",
        color=TEXT, fontsize=15.0, fontweight="bold", y=0.98,
    )
    fig.text(
        0.5, 0.015,
        "再現コード: scripts/takeoff_monte_carlo.py (seed=20270101)  |  ※実証予測ではなく、同じ観測データでも α・物理上限・減衰の仮定1つで結論が激変することを示す感度分析",
        ha="center", color=SUBTEXT, fontsize=8.6,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    out = Path(__file__).resolve().parent.parent / "images" / "chart_monte_carlo_takeoff_vs_damping.png"
    fig.savefig(out, dpi=200, facecolor=BG)
    plt.close(fig)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
