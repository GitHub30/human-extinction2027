#!/usr/bin/env python3
"""
Qiita記事「ノストラダムスの予言 vs 2027年AI人類滅亡論」用の
一次データ可視化チャート4枚を生成するスクリプト。

出力:
  1. ../images/chart_metr_time_horizon_2019_2026.png
  2. ../images/chart_ai2027_scorecard_2026.png
  3. ../images/chart_pdoom_researcher_distribution.png
  4. ../images/chart_falsifiability_radar.png
"""

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import FancyBboxPatch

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


def make_metr_chart() -> None:
    """1. METR Time Horizon 1.1 (2019-2026) 実測値と2027年外挿チャート"""
    models = [
        ("GPT-2\n(2019/02)", 2019.12, 0.05, 0.02, 0.12),
        ("GPT-4\n(2023/03)", 2023.20, 4.0, 1.9, 8.0),
        ("Claude 3.5 Sonnet\n(2024/06)", 2024.47, 11.0, 5.5, 22.0),
        ("OpenAI o1\n(2024/12)", 2024.93, 39.0, 21.0, 65.0),
        ("Claude 3.7 Sonnet\n(2025/02)", 2025.15, 60.0, 33.0, 104.0),
        ("OpenAI o3\n(2025/04)", 2025.29, 120.0, 72.0, 192.0),
        ("GPT-5\n(2025/08)", 2025.60, 204.0, 114.0, 408.0),
        ("Claude Opus 4.5\n(2025/11)", 2025.89, 294.0, 162.0, 624.0),
        ("Claude Opus 4.6\n(2026/02)", 2026.14, 720.0, 318.0, 3636.0),
        ("Claude Mythos\nPreview (2026/04)", 2026.30, 1044.0, 510.0, 3306.0),
    ]

    fig, ax = plt.subplots(figsize=(14.2, 7.6), dpi=200)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(PANEL)

    # Unreliable zone > 16h (960 min)
    ax.axhspan(960, 25000, color=CRIMSON, alpha=0.10)
    ax.axhline(960, color=CRIMSON, ls="--", lw=1.3, alpha=0.85)
    ax.text(2022.62, 1140, "▲ 16時間超：METR自身も「タスク不足で推定信頼性が低下」と警告する領域", color=CRIMSON, fontsize=9.2, fontweight="bold")

    # Human task reference lines (placed cleanly away from legend)
    refs = [
        (4, "4分（1行バグ修正）", 2022.58),
        (60, "1時間（単機能実装）", 2022.58),
        (480, "8時間（1営業日の業務）", 2022.58),
        (2400, "40時間（1週間のスプリント）", 2022.58),
        (9600, "160時間（1ヶ月のプロジェクト）", 2024.45),
    ]
    for y_val, label, x_pos in refs:
        ax.axhline(y_val, color="#334155", ls=":", lw=0.95)
        ax.text(x_pos, y_val * 1.13, label, color=SUBTEXT, fontsize=8.5)

    t_ext = np.linspace(2023.2, 2027.95, 200)
    y_fast = 4.0 * (2.0 ** ((t_ext - 2023.2) / (131.0 / 365.25)))
    y_slow = 4.0 * (2.0 ** ((t_ext - 2023.2) / (196.0 / 365.25)))

    ax.fill_between(t_ext, y_slow, y_fast, where=(t_ext >= 2026.3), color=CYAN, alpha=0.13, label="2026–2027年 外挿帯（倍増周期 131日〜196日）")
    ax.plot(t_ext, y_fast, color=CYAN, ls="--", lw=2.0, label="2023年以降トレンド（倍増周期 約131日 / 約4.3ヶ月）")
    ax.plot(t_ext, y_slow, color=GOLD, ls="-.", lw=1.8, label="長期トレンド（倍増周期 約196日 / 約6.4ヶ月）")

    xs = [m[1] for m in models[1:]]
    ys = [m[2] for m in models[1:]]
    yerr_lo = [m[2] - m[3] for m in models[1:]]
    yerr_hi = [m[4] - m[2] for m in models[1:]]

    ax.errorbar(
        xs, ys, yerr=[yerr_lo, yerr_hi],
        fmt="o", color=CYAN, ecolor="#64748b", elinewidth=1.6, capsize=4, markersize=8.5,
        markeredgecolor=BG, markeredgewidth=1.2, zorder=6, label="METR TH 1.1 実測値（点＝50%成功率, 縦棒＝95%信頼区間）"
    )

    offsets = {
        "GPT-4\n(2023/03)": (16, -24),
        "Claude 3.5 Sonnet\n(2024/06)": (-120, -28),
        "OpenAI o1\n(2024/12)": (-130, 18),
        "Claude 3.7 Sonnet\n(2025/02)": (18, -26),
        "OpenAI o3\n(2025/04)": (-145, 22),
        "GPT-5\n(2025/08)": (16, -24),
        "Claude Opus 4.5\n(2025/11)": (18, -14),
        "Claude Opus 4.6\n(2026/02)": (-192, -6),
        "Claude Mythos\nPreview (2026/04)": (18, 22),
    }
    for name, x, y, _, _ in models[1:]:
        dx, dy = offsets[name]
        val_txt = f"{y:.0f}分" if y < 120 else f"{y/60:.1f}時間"
        ax.annotate(
            f"{name.replace(chr(10), ' ')} [{val_txt}]",
            xy=(x, y),
            xytext=(dx, dy),
            textcoords="offset points",
            color=TEXT,
            fontsize=8.3,
            fontweight="bold" if "Opus 4.6" in name or "Mythos" in name else "normal",
            arrowprops=dict(arrowstyle="-", color="#64748b", lw=0.9),
        )

    ax.axvline(2027.0, color=GOLD, ls="--", lw=1.6, alpha=0.9)
    ax.text(2027.05, 1.45, "2027年1月1日\n（あと4日）", color=GOLD, fontsize=9.8, fontweight="bold")

    ax.text(
        2022.62, 1.25,
        "※参考: GPT-2 (2019年2月) は約3秒 (0.05分)\n  2026年春の17.4時間は約2万倍超の伸長",
        color=TEXT, fontsize=8.8,
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#1e293b", edgecolor="#475569", lw=1.0),
    )

    ax.set_yscale("log")
    ax.set_xlim(2022.5, 2028.05)
    ax.set_ylim(0.8, 24000)
    ax.set_yticks([1, 4, 15, 60, 240, 960, 2400, 9600])
    ax.set_yticklabels(["1分", "4分", "15分", "1時間", "4時間", "16時間", "40時間", "160時間"])
    ax.set_title(
        "METR Time Horizon 1.1：フロンティアAIが自律完遂できるタスク長（50%成功率）の推移と2027年外挿",
        color=TEXT, fontsize=13.5, fontweight="bold", pad=14,
    )
    ax.set_xlabel("モデル公開時期（年）", color=SUBTEXT, fontsize=10.5)
    ax.set_ylabel("熟練エンジニア換算のタスク所要時間（対数スケール）", color=SUBTEXT, fontsize=10.5)
    ax.grid(which="major", color=GRID, ls=":", lw=0.9)
    ax.tick_params(colors=SUBTEXT)
    for sp in ax.spines.values():
        sp.set_color(GRID)
    ax.legend(loc="upper left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8.8)

    fig.text(
        0.5, 0.015,
        "出典: METR Time Horizon 1.1 (最終更新 2026年9月8日, 228タスク)。注意: 50%ベンチマーク完遂率≠実務の完全代替（METR公式FAQより）",
        ha="center", color=SUBTEXT, fontsize=8.8,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.98])
    fig.savefig(OUT_DIR / "chart_metr_time_horizon_2019_2026.png", dpi=200, facecolor=BG)
    plt.close(fig)


def make_scorecard_chart() -> None:
    """2. AI 2027 予測の2026年12月時点スコアカード"""
    rows = [
        ("OpenAI 年間換算売上（2025年末）", "予測: 180億ドル", "実績: 約200億ドル（上振れ）", 1.00, EMERALD, "的中・上振れ"),
        ("METR コーディング時間軸の伸び", "予測: 中央軌道", "実績: 1.04倍ペースで追従", 0.95, EMERALD, "概ね的中"),
        ("米国防総省・政府とのAI契約拡大", "予測: 2025–26進展", "実績: 複数ラボで契約拡大", 0.90, EMERALD, "的中"),
        ("データセンター・計算資源の建設投資", "予測: 巨額増設", "実績: 増設継続も最大学習Runは慎重", 0.70, GOLD, "部分的中"),
        ("AIによるAI研究開発の社内加速", "予測: 2026年に1.5〜2x", "実績: 25年末遅れ→26年11月METR 1.7x報告(※)", 0.60, GOLD, "論争中・未監査"),
        ("SWE-bench Verified（2025年半ば）", "予測: 85%", "実績: 74.5%（Opus 4.1等）", 0.25, CRIMSON, "未達・遅れ"),
        ("中国AI開発の国家単一拠点への集約", "予測: 2026年半ば集約", "実績: 複数企業・モデルが並立継続", 0.15, CRIMSON, "未達・外れ"),
        ("2026年2月 著者自己採点（定量的進捗）", "基準: 100%ペース", "自己評価: 予測ペースの約65%", 0.65, CYAN, "著者公式採点"),
    ]

    fig, ax = plt.subplots(figsize=(14.6, 8.0), dpi=200)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(PANEL)

    y_pos = np.arange(len(rows))
    vals = [r[3] * 100 for r in rows]
    cols = [r[4] for r in rows]

    bars = ax.barh(y_pos, vals, color=cols, height=0.58, alpha=0.88, edgecolor=BG, linewidth=1.2)
    ax.invert_yaxis()
    ax.set_xlim(0, 185)
    ax.set_yticks(y_pos)
    ax.set_yticklabels([r[0] for r in rows], color=TEXT, fontsize=10.5, fontweight="bold")
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%（予測通り）"], color=SUBTEXT, fontsize=9.5)
    ax.axvline(100, color="#475569", ls="--", lw=1.2)
    ax.grid(axis="x", color=GRID, ls=":", lw=0.9)
    for sp in ax.spines.values():
        sp.set_color(GRID)

    for bar, (_, pred, act, _, _, badge) in zip(bars, rows):
        y_mid = bar.get_y() + bar.get_height() / 2
        ax.text(
            max(bar.get_width() + 2.5, 4),
            y_mid,
            f"[{badge}]  {pred}  →  {act}",
            va="center", ha="left", color=TEXT, fontsize=9.2,
        )

    ax.set_title(
        "『AI 2027』（2025年4月公開）の2025–2026年予測 答え合わせスコアカード（2026年12月時点）",
        color=TEXT, fontsize=13.5, fontweight="bold", pad=14,
    )
    ax.set_xlabel("予測達成度（概念指標：バー長＝一致度、右欄＝一次ソースに基づく予測と実績の対比）", color=SUBTEXT, fontsize=10)
    fig.text(
        0.5, 0.015,
        "出典: AI Futures Project 'Grading AI 2027's 2025 Predictions' (2026/02/12) および 'Q3.5 Timelines Update' (2026/11/10)  |  ※1.7x報告は非公開社内評価を含み外部検証途上",
        ha="center", color=SUBTEXT, fontsize=8.7,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.98])
    fig.savefig(OUT_DIR / "chart_ai2027_scorecard_2026.png", dpi=200, facecolor=BG)
    plt.close(fig)


def make_pdoom_chart() -> None:
    """3. AI研究者アンケート(ESPAI 2023 vs 2024)と著名専門家のP(doom)比較"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.4, 7.0), dpi=200)
    fig.patch.set_facecolor(BG)

    ax1.set_facecolor(PANEL)
    metrics = [
        "P(doom)\n中央値\n(滅亡/無力化)",
        "P(doom)\n平均値",
        "P(doom)≥10%\nを付与した\n研究者比率",
        "安全性研究\n強化を支持\nする比率",
        "高速知能爆発\nがかなり高い\n(81–100%)",
    ]
    v_2023 = [5.0, 14.4, 44.5, 68.0, 9.0]
    v_2024 = [10.0, 18.0, 51.0, 72.0, 4.0]

    x = np.arange(len(metrics))
    w = 0.35
    b1 = ax1.bar(x - w / 2, v_2023, w, color=CYAN, alpha=0.85, label="ESPAI 2023（n=2,778, 2024年公表）")
    b2 = ax1.bar(x + w / 2, v_2024, w, color=CRIMSON, alpha=0.90, label="ESPAI 2024（n=1,580, 2026年9月公表）")

    for bars in (b1, b2):
        for b in bars:
            h = b.get_height()
            lbl_num = f"{h:.1f}%" if abs(h - round(h)) > 0.05 else f"{h:.0f}%"
            ax1.text(b.get_x() + b.get_width() / 2, h + 1.5, lbl_num,
                     ha="center", va="bottom", color=TEXT, fontsize=9, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(metrics, color=TEXT, fontsize=8.8)
    ax1.set_ylim(0, 86)
    ax1.set_ylabel("割合 / 確率（%）", color=SUBTEXT, fontsize=10)
    ax1.set_title("① AI研究者サーベイの推移（警戒上昇と懐疑の同居）", color=TEXT, fontsize=12.5, fontweight="bold", pad=12)
    ax1.grid(axis="y", color=GRID, ls=":", lw=0.9)
    ax1.tick_params(axis="y", colors=SUBTEXT)
    for sp in ax1.spines.values():
        sp.set_color(GRID)
    ax1.legend(loc="upper left", facecolor=BG, edgecolor=GRID, labelcolor=TEXT, fontsize=8.8)

    ax2.set_facecolor(PANEL)
    experts = [
        ("Yann LeCun\n（Meta / チューリング賞）", 0.01, EMERALD, "< 0.01%（ほぼゼロ）"),
        ("Metaculus コミュニティ\n（AI起因の今世紀内滅亡）", 3.0, CYAN, "約 3%"),
        ("ESPAI 2024 研究者中央値\n（トップ会議論文著者 1,580名）", 10.0, GOLD, "約 10%（平均18%）"),
        ("Geoffrey Hinton\n（ノーベル物理学賞 / 30年以内）", 15.0, GOLD, "10〜20%（中央15%表記）"),
        ("Paul Christiano\n（元OpenAIアライメント責任者）", 50.0, CRIMSON, "約 50%"),
        ("Eliezer Yudkowsky\n（MIRI / 2025年共著で警告）", 95.0, CRIMSON, "> 95%（ほぼ確実視）"),
    ]
    yp = np.arange(len(experts))
    vals_e = [e[1] for e in experts]
    cols_e = [e[2] for e in experts]

    disp_vals = [max(v, 0.8) for v in vals_e]
    bars_e = ax2.barh(yp, disp_vals, color=cols_e, height=0.55, edgecolor=BG, linewidth=1.2)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 145)
    ax2.set_yticks(yp)
    ax2.set_yticklabels([e[0] for e in experts], color=TEXT, fontsize=9.2)
    ax2.set_xlabel("主観的滅亡確率 P(doom) の推定値（%）", color=SUBTEXT, fontsize=10)
    ax2.set_title("② 専門家の間でも「4桁の乖離」が存在する", color=TEXT, fontsize=12.5, fontweight="bold", pad=12)
    ax2.grid(axis="x", color=GRID, ls=":", lw=0.9)
    ax2.tick_params(axis="x", colors=SUBTEXT)
    for sp in ax2.spines.values():
        sp.set_color(GRID)

    for bar, (_, _, _, lbl) in zip(bars_e, experts):
        ax2.text(
            bar.get_width() + 2.2,
            bar.get_y() + bar.get_height() / 2,
            lbl, va="center", ha="left", color=TEXT, fontsize=9.2, fontweight="bold"
        )

    fig.suptitle(
        "AI研究者は本当に「滅亡」を信じているのか？ — P(doom) の最新サーベイと分裂",
        color=TEXT, fontsize=15, fontweight="bold", y=0.98,
    )
    fig.text(
        0.5, 0.015,
        "出典: AI Impacts ESPAI 2023 (Grace et al., JAIR 2025; ≥10%帯は設問枠により38–51%, 中間44.5%表記) / ESPAI 2024 (2026年9月公表, n=1,580) / BBC Radio 4 (Hinton, 2024) / Metaculus",
        ha="center", color=SUBTEXT, fontsize=8.4,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(OUT_DIR / "chart_pdoom_researcher_distribution.png", dpi=200, facecolor=BG)
    plt.close(fig)


def make_radar_chart() -> None:
    """4. ノストラダムス vs Y2K vs AI 2027 の6軸エンジニアリング監査レーダーチャート"""
    labels = [
        "反証可能性\n(テスト可能か)",
        "定量的根拠\n(実測データ)",
        "自己修正性\n(ベイズ更新)",
        "因果メカニズム\n(障害経路の明確さ)",
        "予防可能性\n(工学的な対策)",
        "社会的バイラル力\n(世論・拡散力)",
    ]
    n_axes = len(labels)
    angles = np.linspace(0, 2 * np.pi, n_axes, endpoint=False).tolist()
    angles += angles[:1]

    nostra = [1.0, 1.0, 1.0, 1.0, 1.0, 9.5]
    y2k    = [9.5, 9.5, 8.5, 10.0, 9.5, 8.0]
    ai2027 = [7.5, 7.5, 8.5, 5.5, 7.0, 8.5]

    for arr in (nostra, y2k, ai2027):
        arr.append(arr[0])

    fig = plt.figure(figsize=(14.0, 7.8), dpi=200)
    fig.patch.set_facecolor(BG)

    ax = fig.add_axes([0.04, 0.10, 0.44, 0.64], polar=True)
    ax.set_facecolor(PANEL)
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)

    ax.plot(angles, nostra, color=GOLD, lw=2.5, label="ノストラダムス（1999年7の月）")
    ax.fill(angles, nostra, color=GOLD, alpha=0.18)

    ax.plot(angles, y2k, color=EMERALD, lw=2.5, label="2000年問題（Y2K）")
    ax.fill(angles, y2k, color=EMERALD, alpha=0.16)

    ax.plot(angles, ai2027, color=CYAN, lw=2.8, label="AI 2027（2025–2026年改訂版）")
    ax.fill(angles, ai2027, color=CYAN, alpha=0.18)

    ax.set_thetagrids(np.degrees(angles[:-1]), labels, color=TEXT, fontsize=9.6, fontweight="bold")
    ax.set_ylim(0, 10)
    ax.set_yticks([2, 4, 6, 8, 10])
    ax.set_yticklabels(["2", "4", "6", "8", "10"], color=SUBTEXT, fontsize=8.5)
    ax.grid(color="#334155", ls=":", lw=1.0)
    ax.spines["polar"].set_color("#334155")
    ax.tick_params(axis="x", pad=14)

    # Clean horizontal legend bar right below title
    fig.legend(
        loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=3,
        facecolor=PANEL, edgecolor=GRID, labelcolor=TEXT, fontsize=9.8, frameon=True
    )

    ax_txt = fig.add_axes([0.52, 0.08, 0.45, 0.78])
    ax_txt.set_facecolor(BG)
    ax_txt.axis("off")

    cards = [
        (
            GOLD,
            "ノストラダムス（1999年7の月）— 「オカルト型」",
            "・反証不能な4行詩を後付け解釈する構造（バイラル力のみ極大）\n"
            "・1999年に何も起きなかったのは『そもそも予言が偽だったから』\n"
            "・エンジニアが取るべき対策も検証可能なKPIも存在しない"
        ),
        (
            EMERALD,
            "2000年問題（Y2K）— 「予防のパラドックス型」",
            "・2桁西暦オーバーフローという100%明確な因果と再現テスト\n"
            "・2000年に破局が起きなかったのは『世界中の技術者が直したから』\n"
            "・対策が成功するほど事後に『騒ぎすぎだった』と誤解される罠"
        ),
        (
            CYAN,
            "AI 2027 — 「ハイブリッド（定量予測＋未検証の飛躍）型」",
            "・中間指標（METR/売上/SWE-bench）は反証可能で自己採点・改訂あり\n"
            "・一方で『超知能→生物兵器による人類絶滅』の最終飛躍は検証不能\n"
            "・オカルトと一蹴せず、Y2K的に現実のAgent暴走リスクへ備えるべき対象"
        ),
    ]

    y_top = 0.95
    for col, title, body in cards:
        box = FancyBboxPatch(
            (0.01, y_top - 0.27), 0.98, 0.255,
            boxstyle="round,pad=0.015,rounding_size=0.025",
            facecolor=PANEL, edgecolor=col, linewidth=1.8, transform=ax_txt.transAxes
        )
        ax_txt.add_patch(box)
        ax_txt.text(0.04, y_top - 0.045, title, color=col, fontsize=10.8, fontweight="bold", va="top", transform=ax_txt.transAxes)
        ax_txt.text(0.04, y_top - 0.105, body, color=TEXT, fontsize=9.2, va="top", linespacing=1.48, transform=ax_txt.transAxes)
        y_top -= 0.315

    fig.suptitle(
        "エンジニアリング監査：ノストラダムス vs Y2K vs AI 2027（6軸ルーブリック評価）",
        color=TEXT, fontsize=15, fontweight="bold", y=0.975,
    )
    fig.text(
        0.5, 0.02,
        "※各軸の0–10スコアは本文第4章で定義した構造比較ルーブリックに基づく概念評価（物理測定値ではない）",
        ha="center", color=SUBTEXT, fontsize=8.8,
    )
    fig.savefig(OUT_DIR / "chart_falsifiability_radar.png", dpi=200, facecolor=BG)
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    make_metr_chart()
    make_scorecard_chart()
    make_pdoom_chart()
    make_radar_chart()
    print("Regenerated all 4 empirical/comparative charts cleanly.")


if __name__ == "__main__":
    main()
