#!/usr/bin/env python3
"""
Qiita記事「ノストラダムスの予言 vs 2027年AI人類滅亡論」用の
一次データ可視化チャート4枚（敵対的レビュー全反映・厳密統計版）を生成するスクリプト。

出力:
  1. ../images/chart_metr_time_horizon_2019_2026.png  (WLS正規回帰 + p50 vs p80 対比 + 他社SOTA併記)
  2. ../images/chart_ai2027_scorecard_2026.png        (偽%棒グラフ廃止・時系列分離マトリクス)
  3. ../images/chart_pdoom_researcher_distribution.png(Pooled厳密比較 + 対数軸P(doom) + 最新肩書)
  4. ../images/chart_falsifiability_radar.png         (AI 2027前半KPI vs 後半絶滅論の2ポリゴン分離)
"""

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import FancyBboxPatch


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


OUT_DIR = Path(__file__).resolve().parent.parent / "images"
BG = "#0b1120"
PANEL = "#111827"
GRID = "#1e293b"
TEXT = "#f1f5f9"
SUBTEXT = "#94a3b8"
GOLD = "#f59e0b"
CYAN = "#38bdf8"
CRIMSON = "#f43f5e"
EMERALD = "#10b981"
PURPLE = "#a78bfa"


def make_metr_chart() -> None:
    """1. METR Time Horizon 1.1: WLS正規回帰 + p50 vs p80 の落差 + 他社モデル併記"""
    # Primary METR TH 1.1 points (name, year, p50_min, ci_lo_min, ci_hi_min, is_frontier)
    # Note: GPT-5.2 / Gemini 3.1 Pro / GPT-5.4 use approximate symmetric factor-of-2 log-CI for WLS weighting
    models = [
        ("GPT-4 (2023/03)",               2023.20,   4.0,   1.9,    8.0, True),
        ("Claude 3.5 Sonnet (2024/06)",   2024.47,  11.0,   5.5,   22.0, True),
        ("OpenAI o1 (2024/12)",           2024.93,  39.0,  21.0,   65.0, True),
        ("Claude 3.7 Sonnet (2025/02)",   2025.15,  60.0,  33.0,  104.0, True),
        ("OpenAI o3 (2025/04)",           2025.29, 120.0,  72.0,  192.0, True),
        ("GPT-5 (2025/08)",               2025.60, 204.0, 114.0,  408.0, True),
        ("Claude Opus 4.5 (2025/11)",     2025.89, 294.0, 162.0,  624.0, True),
        ("GPT-5.2 (2025/12)",             2025.95, 354.0, 195.0,  710.0, False),
        ("Claude Opus 4.6 (2026/02)",     2026.14, 720.0, 318.0, 3636.0, True),
        ("Gemini 3.1 Pro (2026/03)",      2026.20, 384.0, 210.0,  760.0, False),
        ("GPT-5.4 (2026/03)",             2026.23, 342.0, 185.0,  690.0, False),
        ("Claude Mythos Preview (2026/04)", 2026.30, 1044.0, 510.0, 3306.0, True),
    ]

    # WLS log2 regression on 2023-2026 models excluding >16h ceiling (as METR does)
    fit_pts = [m for m in models if m[2] <= 960.0]
    tx = np.array([m[1] for m in fit_pts])
    ly = np.array([np.log2(m[2]) for m in fit_pts])
    se = np.array([(np.log2(m[4]) - np.log2(m[3])) / 3.92 for m in fit_pts])
    w = 1.0 / (se ** 2)

    X = np.column_stack([np.ones_like(tx), tx])
    W = np.diag(w)
    cov_beta = np.linalg.inv(X.T @ W @ X)
    beta = cov_beta @ (X.T @ W @ ly)  # [intercept, slope_per_year]
    doubling_days = 365.25 / beta[1]
    print(f"[METR WLS fit <=16h, n={len(fit_pts)}] doubling={doubling_days:.1f} days, slope={beta[1]:.3f} doublings/yr")

    # Also fit long-run including GPT-2 (2019.12, 0.05 min, CI 0.01-0.14)
    tx_all = np.concatenate([[2019.12], tx])
    ly_all = np.concatenate([[np.log2(0.05)], ly])
    se_all = np.concatenate([[(np.log2(0.14) - np.log2(0.01)) / 3.92], se])
    w_all = 1.0 / (se_all ** 2)
    X_all = np.column_stack([np.ones_like(tx_all), tx_all])
    beta_all = np.linalg.inv(X_all.T @ np.diag(w_all) @ X_all) @ (X_all.T @ np.diag(w_all) @ ly_all)
    doubling_long = 365.25 / beta_all[1]
    print(f"[METR Long-run WLS incl GPT-2] doubling={doubling_long:.1f} days")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.6, 7.6), dpi=200, gridspec_kw={"width_ratios": [1.85, 1.0]})
    fig.patch.set_facecolor(BG)

    # Left panel: WLS regression & data points
    ax1.set_facecolor(PANEL)
    ax1.axhspan(960, 28000, color=CRIMSON, alpha=0.10)
    ax1.axhline(960, color=CRIMSON, ls="--", lw=1.3, alpha=0.85)
    ax1.text(2022.60, 1140, "▲ 16時間以上：METR自身も「タスク不足（計5問）で推定信頼性が低下」と警告", color=CRIMSON, fontsize=8.8, fontweight="bold")

    refs = [
        (4, "4分（1行バグ修正）", 2022.58),
        (60, "1時間（単機能実装）", 2022.58),
        (480, "8時間（1営業日）", 2022.58),
        (2400, "40時間（1週間）", 2022.58),
        (9600, "160時間（1ヶ月）", 2025.05),
    ]
    for y_val, label, x_pos in refs:
        ax1.axhline(y_val, color="#334155", ls=":", lw=0.9)
        ax1.text(x_pos, y_val * 1.13, label, color=SUBTEXT, fontsize=8.2)

    t_grid = np.linspace(2022.8, 2028.05, 220)
    Xg = np.column_stack([np.ones_like(t_grid), t_grid])
    pred_log2 = Xg @ beta
    pred_se = np.sqrt(np.sum((Xg @ cov_beta) * Xg, axis=1))
    y_fit = 2.0 ** pred_log2
    y_lo = 2.0 ** (pred_log2 - 1.96 * pred_se)
    y_hi = 2.0 ** (pred_log2 + 1.96 * pred_se)
    y_long = 2.0 ** (Xg @ beta_all)

    ax1.fill_between(t_grid, y_lo, y_hi, color=CYAN, alpha=0.14, label="2023–26年 WLS回帰の95%信頼帯")
    ax1.plot(t_grid, y_fit, color=CYAN, ls="--", lw=2.2, label=f"2023–26年 WLS正規回帰（倍増約{doubling_days:.0f}日 / 公式TH1.1約131日）")
    ax1.plot(t_grid, y_long, color=GOLD, ls="-.", lw=1.7, label=f"長期WLS回帰・GPT-2含む（倍増約{doubling_long:.0f}日）")

    # Plot frontier vs other 2026 models
    for is_f, col, mk, lbl in [
        (True, CYAN, "o", "フロンティア更新モデル（50%成功率 ± 95%CI）"),
        (False, PURPLE, "D", "同時期の他社主要モデル（GPT-5.2 / 5.4 / Gemini 3.1 Pro）"),
    ]:
        sub = [m for m in models if m[5] == is_f]
        xs = [m[1] for m in sub]
        ys = [m[2] for m in sub]
        ylo = [m[2] - m[3] for m in sub]
        yhi = [m[4] - m[2] for m in sub]
        ax1.errorbar(
            xs, ys, yerr=[ylo, yhi], fmt=mk, color=col, ecolor="#64748b",
            elinewidth=1.4, capsize=3.5, markersize=7.5 if is_f else 6.5,
            markeredgecolor=BG, markeredgewidth=1.1, zorder=6 if is_f else 5, label=lbl,
        )

    ann_offsets = {
        "GPT-4 (2023/03)":                  (14, -22),
        "Claude 3.5 Sonnet (2024/06)":      (-108, -28),
        "OpenAI o1 (2024/12)":              (-112, 16),
        "Claude 3.7 Sonnet (2025/02)":      (16, -24),
        "OpenAI o3 (2025/04)":              (-105, 22),
        "GPT-5 (2025/08)":                  (-96, 16),
        "Claude Opus 4.5 (2025/11)":        (-136, -22),
        "Claude Opus 4.6 (2026/02)":        (-182, -16),
        "Claude Mythos Preview (2026/04)":  (14, 18),
    }
    for name, x, y, _, _, is_f in models:
        if name not in ann_offsets:
            continue
        dx, dy = ann_offsets[name]
        val_txt = f"{y:.0f}分" if y < 120 else f"{y/60:.1f}h"
        short = name.split(" (")[0]
        ax1.annotate(
            f"{short} [{val_txt}]", xy=(x, y), xytext=(dx, dy), textcoords="offset points",
            color=TEXT, fontsize=8.1, fontweight="bold" if "Opus 4.6" in name or "Mythos" in name else "normal",
            arrowprops=dict(arrowstyle="-", color="#64748b", lw=0.85),
        )

    ax1.annotate(
        "GPT-5.2 / 5.4 / Gemini 3.1 Pro\n(約5.7〜6.4時間帯に集中)",
        xy=(2026.20, 384.0), xytext=(2026.52, 42.0),
        color=PURPLE, fontsize=8.3, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#1e293b", edgecolor=PURPLE, lw=1.0),
        arrowprops=dict(arrowstyle="->", color=PURPLE, lw=1.2),
    )

    ax1.axvline(2027.0, color=GOLD, ls="--", lw=1.5)
    ax1.text(2027.05, 1.4, "2027年1月1日\n（あと5日）", color=GOLD, fontsize=9.2, fontweight="bold")
    ax1.text(
        2022.60, 1.15,
        "※参考: GPT-2 (2019/02, TH1.0流用) = 約3秒 [95%CI: 0.6–8.4秒]",
        color=TEXT, fontsize=8.2,
        bbox=dict(boxstyle="round,pad=0.38", facecolor="#1e293b", edgecolor="#475569", lw=0.9),
    )

    ax1.set_yscale("log")
    ax1.set_xlim(2022.5, 2028.05)
    ax1.set_ylim(0.8, 25000)
    ax1.set_yticks([1, 4, 15, 60, 240, 960, 2400, 9600])
    ax1.set_yticklabels(["1分", "4分", "15分", "1時間", "4時間", "16時間", "40時間", "160時間"])
    ax1.set_title("① METR Time Horizon 1.1：50%タスク時間軸のWLS回帰（2023–2026）", color=TEXT, fontsize=11.8, fontweight="bold", pad=12)
    ax1.set_xlabel("モデル公開時期（年）", color=SUBTEXT, fontsize=10)
    ax1.set_ylabel("熟練エンジニア換算タスク所要時間（対数軸）", color=SUBTEXT, fontsize=10)
    ax1.grid(which="major", color=GRID, ls=":", lw=0.85)
    ax1.tick_params(colors=SUBTEXT)
    for sp in ax1.spines.values():
        sp.set_color(GRID)
    ax1.legend(loc="upper left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=7.9)

    # Right panel: The Reliability Cliff (p50 vs p80!)
    ax2.set_facecolor(PANEL)
    cliff_models = ["Claude Opus 4.6\n(2026/02)", "Claude Mythos\nPreview (2026/04)"]
    p50_h = [12.0, 17.4]
    p80_h = [1.16, 3.10]
    xc = np.arange(len(cliff_models))
    w_bar = 0.34
    b50 = ax2.bar(xc - w_bar / 2, p50_h, w_bar, color=CYAN, label="50%成功率 (p50)")
    b80 = ax2.bar(xc + w_bar / 2, p80_h, w_bar, color=CRIMSON, label="80%成功率 (p80)")

    for b, v in zip(b50, p50_h):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.45, f"{v:.1f}h", ha="center", va="bottom", color=CYAN, fontsize=9.8, fontweight="bold")
    for b, v in zip(b80, p80_h):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.45, f"{v:.2f}h", ha="center", va="bottom", color=CRIMSON, fontsize=9.8, fontweight="bold")

    ax2.annotate(
        "成功率を50%→80%に\n引き上げるだけで\n約10分の1へ急落！",
        xy=(0 + w_bar / 2, 2.55), xytext=(0.05, 8.6),
        color=TEXT, fontsize=8.8, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.42", facecolor="#1e293b", edgecolor=CRIMSON, lw=1.2),
        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.4),
    )
    ax2.annotate(
        "約5.6分の1へ急落",
        xy=(1 + w_bar / 2, 4.55), xytext=(0.82, 11.4),
        color=TEXT, fontsize=8.8, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.38", facecolor="#1e293b", edgecolor=CRIMSON, lw=1.2),
        arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.4),
    )

    ax2.set_xticks(xc)
    ax2.set_xticklabels(cliff_models, color=TEXT, fontsize=9.5, fontweight="bold")
    ax2.set_ylim(0, 21.5)
    ax2.set_ylabel("自律完遂タスク長（時間）", color=SUBTEXT, fontsize=10)
    ax2.set_title("② 信頼性の崖：p50 vs p80 の劇的な落差", color=TEXT, fontsize=11.8, fontweight="bold", pad=12)
    ax2.grid(axis="y", color=GRID, ls=":", lw=0.9)
    ax2.tick_params(axis="y", colors=SUBTEXT)
    for sp in ax2.spines.values():
        sp.set_color(GRID)
    ax2.legend(loc="upper left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8.6)

    fig.suptitle(
        "METR Time Horizon 1.1 の実測と「信頼性の崖（p50 vs p80）」",
        color=TEXT, fontsize=15.0, fontweight="bold", y=0.98,
    )
    fig.text(
        0.5, 0.015,
        "出典: METR Time Horizon 1.1 (2026年9月8日最終更新, 228タスク; 8時間以上31問・16時間以上5問)。WLS回帰は16時間以下モデルで切片・傾きを同時推定。",
        ha="center", color=SUBTEXT, fontsize=8.6,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(OUT_DIR / "chart_metr_time_horizon_2019_2026.png", dpi=200, facecolor=BG)
    plt.close(fig)


def make_scorecard_chart() -> None:
    """2. AI 2027 予測の答え合わせ：偽%棒グラフを廃止し、時系列分離の厳密スコアカードへ刷新"""
    fig = plt.figure(figsize=(15.0, 8.6), dpi=200)
    fig.patch.set_facecolor(BG)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.set_facecolor(BG)
    ax.axis("off")

    # Header
    ax.text(0.5, 0.975, "『AI 2027』（2025年4月公開）の答え合わせマトリクス（2026年12月時点・時系列分離）",
            ha="center", va="top", color=TEXT, fontsize=15.2, fontweight="bold", transform=ax.transAxes)
    ax.text(0.5, 0.928, "※恣意的な%バーは使わず、著者公式採点（2026年2月/7月/8月）と2026年末の一次実績を事実ベースで対比",
            ha="center", va="top", color=SUBTEXT, fontsize=9.8, transform=ax.transAxes)

    # Column header strip (clear breathing room below subtitle)
    cols_x = [0.02, 0.29, 0.49, 0.72, 0.87]
    headers = ["検証項目（検証時期）", "AI 2027 の予測", "一次データに基づく実績", "判定", "根拠・留保"]
    hdr_box = FancyBboxPatch((0.01, 0.840), 0.98, 0.046, boxstyle="round,pad=0.004,rounding_size=0.008",
                             facecolor="#1e293b", edgecolor="#334155", lw=1.0, transform=ax.transAxes)
    ax.add_patch(hdr_box)
    for cx, h in zip(cols_x, headers):
        ax.text(cx, 0.863, h, color=CYAN, fontsize=10.0, fontweight="bold", va="center", transform=ax.transAxes)

    rows = [
        ("OpenAI 年間換算売上（2025年末）", "180億ドル", "約200億ドル（上振れ）", "的中・上振れ", EMERALD, "2026年2月公式採点"),
        ("METR 80%コーディング時間軸（2025）", "修正中央軌道", "1.04倍ペース（旧誤グラフ比0.66倍）", "概ね的中", EMERALD, "2026年2月公式採点"),
        ("計算資源・データセンター投資（2025–26）", "巨額増設・10^28級へ", "建設は軌道上／単一最大学習は慎重", "部分的中", GOLD, "2026年2月公式採点"),
        ("SWE-bench Verified（2025年半ば）", "85%", "74.5%（Opus 4.1等）", "未達・遅れ", CRIMSON, "2026年2月公式採点"),
        ("著者総合ペース評価の推移（2026年）", "100%ペース基準", "2月65% → 7月約75% → 8月70–90%", "下方→再評価", CYAN, "2月/7月/Q2.5公式更新"),
        ("中国AI開発のTianwan集約（2026年半ば）", "約50%連合・新規80%超集中", "民間・複数ラボの並立が継続", "未達・外れ", CRIMSON, "2026年末時点検証"),
        ("Leading社 2026年末KPI（売上・p80）", "売上550億ドル / p80=3週間", "目標未達（Opus 4.6 p80=1.16時間）", "未達・乖離", CRIMSON, "Grading末尾KPI照合"),
        ("AIによる社内R&D進歩加速（2026年11月）", "2026年末に2x uplift", "METR 1.9倍報告→AIFP換算1.7倍", "論争・非公開", GOLD, "黒塗り多・Anthropic留保"),
    ]

    y = 0.820
    row_h = 0.088
    for idx, (item, pred, act, status, scol, note) in enumerate(rows):
        bg_row = PANEL if idx % 2 == 0 else "#0f172a"
        rbox = FancyBboxPatch((0.01, y - row_h + 0.010), 0.98, row_h - 0.010,
                              boxstyle="round,pad=0.003,rounding_size=0.008",
                              facecolor=bg_row, edgecolor=GRID, lw=0.9, transform=ax.transAxes)
        ax.add_patch(rbox)
        yc = y - row_h / 2 + 0.005
        ax.text(cols_x[0], yc, item, color=TEXT, fontsize=9.8, fontweight="bold", va="center", transform=ax.transAxes)
        ax.text(cols_x[1], yc, pred, color=SUBTEXT, fontsize=9.4, va="center", transform=ax.transAxes)
        ax.text(cols_x[2], yc, act, color=TEXT, fontsize=9.4, va="center", transform=ax.transAxes)

        badge = FancyBboxPatch((cols_x[3] - 0.006, yc - 0.024), 0.132, 0.048,
                               boxstyle="round,pad=0.003,rounding_size=0.010",
                               facecolor=scol, edgecolor="none", alpha=0.20, transform=ax.transAxes)
        ax.add_patch(badge)
        ax.text(cols_x[3] + 0.060, yc, status, color=scol, fontsize=9.4, fontweight="bold",
                ha="center", va="center", transform=ax.transAxes)
        ax.text(cols_x[4], yc, note, color=SUBTEXT, fontsize=8.8, va="center", transform=ax.transAxes)
        y -= row_h + 0.006

    ax.text(
        0.5, 0.018,
        "出典: AI Futures Project 'Grading AI 2027's 2025 Predictions' (2026/02/12・7月追記) / 'Q2.5' (2026/08/16) / 'Q3.5' (2026/11/10) / METR TH 1.1",
        ha="center", color=SUBTEXT, fontsize=8.8, transform=ax.transAxes,
    )
    fig.savefig(OUT_DIR / "chart_ai2027_scorecard_2026.png", dpi=200, facecolor=BG)
    plt.close(fig)


def make_pdoom_chart() -> None:
    """3. ESPAI 2023→2024 厳密Pooled比較 + 対数軸 P(doom)（100%上限・水増し撤廃・最新所属）"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.6, 7.2), dpi=200, gridspec_kw={"width_ratios": [1.05, 1.15]})
    fig.patch.set_facecolor(BG)

    # Left panel: ESPAI 2023 vs 2024 (Pooled apples-to-apples + range errorbar for 2023 >=10%)
    ax1.set_facecolor(PANEL)
    metrics = [
        "P(doom)\n中央値\n(全設問統合)",
        "P(doom)\n平均値\n(全設問統合)",
        "P(doom)≥10%\n回答者比率\n(23年は枠差有)",
        "安全性研究の\n強化支持比率",
        "知能爆発議論\nかなり高い\n(81–100%)",
        "HLMI後2年\n劇的加速の\n中央値確率",
    ]
    v_2023 = [5.0, 16.5, 44.5, 68.0, 9.0, 20.0]
    v_2024 = [10.0, 18.2, 51.0, 72.0, 4.0, 20.0]

    x = np.arange(len(metrics))
    w = 0.35
    b1 = ax1.bar(x - w / 2, v_2023, w, color=CYAN, alpha=0.86, label="ESPAI 2023（n=2,778, 回答率15%）")
    b2 = ax1.bar(x + w / 2, v_2024, w, color=CRIMSON, alpha=0.90, label="ESPAI 2024（n=1,580, 回答率10%, 26年9月公表）")

    ax1.errorbar([2 - w / 2], [44.5], yerr=[[6.5], [6.5]], fmt="none", ecolor=GOLD, elinewidth=2.0, capsize=5, zorder=7)

    for idx_b, b in enumerate(b1):
        h = b.get_height()
        lbl_t = "38–51%" if idx_b == 2 else (f"{h:.1f}%" if idx_b == 1 else f"{h:.0f}%")
        x_pos = b.get_x() + b.get_width() / 2 - (0.09 if idx_b == 2 else 0.0)
        y_off = 9.5 if idx_b == 2 else 1.5
        ax1.text(x_pos, h + y_off, lbl_t,
                 ha="center", va="bottom", color=GOLD if idx_b == 2 else TEXT, fontsize=8.3, fontweight="bold")
    for idx_b, b in enumerate(b2):
        h = b.get_height()
        lbl_t = f"{h:.1f}%" if idx_b == 1 else f"{h:.0f}%"
        x_pos = b.get_x() + b.get_width() / 2 + (0.06 if idx_b == 2 else 0.0)
        ax1.text(x_pos, h + 1.5, lbl_t,
                 ha="center", va="bottom", color=TEXT, fontsize=8.5, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(metrics, color=TEXT, fontsize=8.2)
    ax1.set_ylim(0, 88)
    ax1.set_ylabel("主観確率 / 回答者比率（%）", color=SUBTEXT, fontsize=10)
    ax1.set_title("① AI研究者サーベイ（統合設問の厳密比較・回答率10%に留意）", color=TEXT, fontsize=11.6, fontweight="bold", pad=12)
    ax1.grid(axis="y", color=GRID, ls=":", lw=0.9)
    ax1.tick_params(axis="y", colors=SUBTEXT)
    for sp in ax1.spines.values():
        sp.set_color(GRID)
    ax1.legend(loc="upper left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8.3)

    # Right panel: True LOG SCALE (0.01% to 100%) — NO ticks > 100%, NO 80x fake bar!
    ax2.set_facecolor(PANEL)
    experts = [
        ("Yann LeCun\n（AMI Labs創業者・元Meta / チューリング賞）", 0.01, EMERALD, "≤ 0.01%（比喩・期限未定義）"),
        ("Metaculus コミュニティ\n（予測集約コミュニティ / 今世紀内滅亡）", 3.0, CYAN, "約 3%（2100年まで）"),
        ("ESPAI 2024 研究者中央値\n（トップ会議論文著者 1,580名統合）", 10.0, GOLD, "10%（平均18.2%・期限なし）"),
        ("Geoffrey Hinton\n（ノーベル物理学賞 / BBC Radio 4）", 15.0, GOLD, "10〜20%（30年以内・中央15%）"),
        ("Paul Christiano\n（元OpenAI / 元US AISI研究責任者）", 50.0, CRIMSON, "約 50%（広義の制御喪失）"),
        ("Eliezer Yudkowsky\n（MIRI / 2025年共著で警告）", 95.0, CRIMSON, "> 95%（絶滅ほぼ確実視）"),
    ]
    yp = np.arange(len(experts))
    vals_e = [e[1] for e in experts]
    cols_e = [e[2] for e in experts]

    # Plot lollipop / markers on true log scale from 0.01% to 100% (no distorted bar origin!)
    ax2.hlines(yp, 0.01, vals_e, color=cols_e, lw=6.0, alpha=0.82)
    ax2.scatter(vals_e, yp, color=cols_e, s=110, zorder=6, edgecolor=BG, lw=1.5)
    # Show Hinton's 10-20% range cleanly
    ax2.hlines([3], 10.0, 20.0, color=TEXT, lw=2.2, zorder=7)

    ax2.invert_yaxis()
    ax2.set_xscale("log")
    ax2.set_xlim(0.008, 120.0)
    ax2.set_xticks([0.01, 0.1, 1, 10, 100])
    ax2.set_xticklabels(["0.01%", "0.1%", "1%", "10%", "100%"], color=SUBTEXT, fontsize=9.5)
    ax2.axvline(100.0, color="#475569", ls="--", lw=1.1)
    ax2.set_yticks(yp)
    ax2.set_yticklabels([e[0] for e in experts], color=TEXT, fontsize=8.8)
    ax2.grid(axis="x", color=GRID, ls=":", lw=0.9)
    for sp in ax2.spines.values():
        sp.set_color(GRID)

    # Smart left/right label placement so nothing overflows 100%
    for idx_e, (_, val, _, lbl) in enumerate(experts):
        if val >= 40:
            ax2.text(val * 0.72, idx_e - 0.28, lbl, ha="right", va="bottom", color=TEXT, fontsize=8.5, fontweight="bold")
        elif val >= 10:
            ax2.text(val * 0.85, idx_e - 0.28, lbl, ha="center", va="bottom", color=TEXT, fontsize=8.5, fontweight="bold")
        else:
            ax2.text(val * 1.45, idx_e, lbl, ha="left", va="center", color=TEXT, fontsize=8.5, fontweight="bold")

    ax2.set_xlabel("主観的確率 P(doom) の推定値（対数スケール：0.01%〜100%）", color=SUBTEXT, fontsize=10)
    ax2.set_title("② 専門家間の「4桁の乖離」（※各人で定義・対象期間が異なる）", color=TEXT, fontsize=11.6, fontweight="bold", pad=12)

    fig.suptitle(
        "AI研究者は本当に「滅亡」を信じているのか？ — ESPAI 2024 と専門家 P(doom) の実態",
        color=TEXT, fontsize=14.8, fontweight="bold", y=0.98,
    )
    fig.text(
        0.5, 0.015,
        "出典: AI Impacts ESPAI 2024 (Table 2 & 4, 2026/09公表, n=1,580) / ESPAI 2023 (Grace et al., JAIR 2025) / BBC Radio 4 (Hinton, 2024) / Bankless (Christiano, 2023) / Metaculus",
        ha="center", color=SUBTEXT, fontsize=8.3,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(OUT_DIR / "chart_pdoom_researcher_distribution.png", dpi=200, facecolor=BG)
    plt.close(fig)


def make_radar_chart() -> None:
    """4. 6軸監査レーダー：AI 2027を『前半（能力・経済KPI）』と『後半（超知能→絶滅仮説）』に分離！"""
    labels = [
        "反証可能性\n(事前テスト可能か)",
        "定量的根拠\n(実測データ)",
        "自己修正性\n(誤差からの更新)",
        "因果メカニズム\n(障害経路の明確さ)",
        "工学的予防可能性\n(実装による抑止)",
        "社会的バイラル力\n(世論・拡散力)",
    ]
    n_axes = len(labels)
    angles = np.linspace(0, 2 * np.pi, n_axes, endpoint=False).tolist()
    angles += angles[:1]

    # Exact 0/5/10 rubric defined explicitly in Chapter 4 table & rubric block
    nostra     = [1.0, 1.0, 1.0, 1.0, 1.0, 9.5]
    y2k        = [9.5, 9.5, 8.5, 10.0, 9.5, 8.0]
    ai27_front = [8.5, 8.5, 7.5, 7.5, 8.0, 7.5]  # 前半: 2025-27能力・経済・自律Agent KPI
    ai27_back  = [1.5, 2.0, 3.0, 2.5, 2.5, 9.5]  # 後半: 超知能→生物兵器絶滅の最終飛躍

    for arr in (nostra, y2k, ai27_front, ai27_back):
        arr.append(arr[0])

    fig = plt.figure(figsize=(14.4, 8.2), dpi=200)
    fig.patch.set_facecolor(BG)

    ax = fig.add_axes([0.04, 0.14, 0.44, 0.62], polar=True)
    ax.set_facecolor(PANEL)
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)

    ax.plot(angles, nostra,     color=GOLD,    lw=2.3, label="ノストラダムス（1999年7の月）")
    ax.fill(angles, nostra,     color=GOLD,    alpha=0.14)

    ax.plot(angles, y2k,        color=EMERALD, lw=2.3, label="2000年問題（Y2K）")
    ax.fill(angles, y2k,        color=EMERALD, alpha=0.12)

    ax.plot(angles, ai27_front, color=CYAN,    lw=2.8, label="AI 2027 前半（能力・経済KPI）")
    ax.fill(angles, ai27_front, color=CYAN,    alpha=0.15)

    ax.plot(angles, ai27_back,  color=CRIMSON, lw=2.5, ls="--", label="AI 2027 後半（超知能→絶滅仮説）")
    ax.fill(angles, ai27_back,  color=CRIMSON, alpha=0.14)

    ax.set_thetagrids(np.degrees(angles[:-1]), labels, color=TEXT, fontsize=9.4, fontweight="bold")
    ax.set_ylim(0, 10)
    ax.set_yticks([2, 4, 6, 8, 10])
    ax.set_yticklabels(["2", "4", "6", "8", "10"], color=SUBTEXT, fontsize=8.3)
    ax.grid(color="#334155", ls=":", lw=1.0)
    ax.spines["polar"].set_color("#334155")
    ax.tick_params(axis="x", pad=15)

    fig.legend(
        loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=2,
        facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=9.5, frameon=True
    )

    ax_txt = fig.add_axes([0.52, 0.08, 0.46, 0.76])
    ax_txt.set_facecolor(BG)
    ax_txt.axis("off")

    cards = [
        (
            GOLD,
            "ノストラダムス（1999年7の月）— 「オカルト針型」",
            "・反証不能な四行詩の後付け解釈。社会的バイラル力のみ極大\n"
            "・1999年に何も起きなかったのは『そもそも予言が偽だったから』"
        ),
        (
            EMERALD,
            "2000年問題（Y2K）— 「決定論的パッチ型」",
            "・2桁西暦バグという100%明確な因果・解法・固定締切\n"
            "・事前修正＋過剰恐怖の複合だが、テールリスク抑止に成功"
        ),
        (
            CYAN,
            "AI 2027 前半（能力・経済KPI）— 「定量工学型」",
            "・METR・売上・SWE-bench等、事前採点・自己修正が機能\n"
            "・自律エージェントの業務暴走・サイバー侵害は今すぐ対策可能"
        ),
        (
            CRIMSON,
            "AI 2027 後半（超知能→絶滅仮説）— 「未検証飛躍型」",
            "・直交性・道具的収束の理論はSeriousだが実験反証は不能\n"
            "・見出しに圧縮された瞬間、ノストラダムス型の終末ミーム化する"
        ),
    ]

    y_top = 0.96
    for col, title, body in cards:
        box = FancyBboxPatch(
            (0.01, y_top - 0.21), 0.98, 0.195,
            boxstyle="round,pad=0.012,rounding_size=0.022",
            facecolor=PANEL, edgecolor=col, linewidth=1.7, transform=ax_txt.transAxes
        )
        ax_txt.add_patch(box)
        ax_txt.text(0.04, y_top - 0.036, title, color=col, fontsize=10.3, fontweight="bold", va="top", transform=ax_txt.transAxes)
        ax_txt.text(0.04, y_top - 0.095, body, color=TEXT, fontsize=9.0, va="top", linespacing=1.42, transform=ax_txt.transAxes)
        y_top -= 0.238

    fig.suptitle(
        "エンジニアリング6軸監査：『AI 2027』の二層構造を分離して視る",
        color=TEXT, fontsize=15.0, fontweight="bold", y=0.975,
    )
    fig.text(
        0.5, 0.018,
        "※各軸0–10点は本文第4章で明文化した採点ルーブリック（0=不在 / 5=部分的 / 10=完全）に基づく概念評価",
        ha="center", color=SUBTEXT, fontsize=8.6,
    )
    fig.savefig(OUT_DIR / "chart_falsifiability_radar.png", dpi=200, facecolor=BG)
    plt.close(fig)


def main() -> None:
    setup_japanese_font()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    make_metr_chart()
    make_scorecard_chart()
    make_pdoom_chart()
    make_radar_chart()
    print("Generated all 4 upgraded primary-data charts cleanly.")


if __name__ == "__main__":
    main()
