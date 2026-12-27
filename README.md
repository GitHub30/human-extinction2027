# ノストラダムスの予言 vs 2027年AI人類滅亡論

Qiita記事「**ノストラダムスの予言 vs 2027年AI人類滅亡論**」の埋め込み用ビジュアルアセット（GitHub Pages配信）と、本文中のシミュレーション・グラフを完全再現するPythonスクリプトを格納したリポジトリです。

- **GitHub Pages アセットギャラリー**: https://github30.github.io/human-extinction2027/

## ディレクトリ構成

```text
.
├── index.html                                  # GitHub Pages ギャラリーページ
├── images/                                     # Qiita記事埋め込み用画像（計12枚）
│   ├── hero_nostradamus_vs_ai2027.jpg          # ヘッダー描き下ろし
│   ├── scene_1555_1999_prophecy.jpg            # 1555年〜1999年 予言の構造
│   ├── scene_ai2027_takeoff_loop.jpg           # 再帰的自己改善ループ
│   ├── scene_two_endings_fork.jpg              # 2027年10月の分岐（Race vs Slowdown）
│   ├── scene_semantic_collapse_wall.jpg        # セマンティック崩壊と物理の壁
│   ├── scene_y2k_preparedness_paradox.jpg      # 予防のパラドックス（Y2K vs 2027）
│   ├── chart_metr_time_horizon_2019_2026.png   # METR Time Horizon 1.1 実測推移
│   ├── chart_ai2027_scorecard_2026.png         # AI 2027 2025-2026答え合わせ
│   ├── chart_pdoom_researcher_distribution.png # ESPAI 2023/2024 & P(doom)分布
│   ├── chart_texas_sharpshooter_sim.png        # 多重検定・Brierスコア再現結果
│   ├── chart_monte_carlo_takeoff_vs_damping.png# 10,000試行モンテカルロ結果
│   └── chart_falsifiability_radar.png          # 6軸エンジニアリング監査レーダー
└── scripts/
    ├── prophecy_falsifiability_sim.py          # 多重検定・情報利得シミュレーション
    ├── takeoff_monte_carlo.py                  # 再帰的AI自己改善モンテカルロ
    └── generate_data_charts.py                 # 一次データ可視化チャート生成
```

## 再現方法

```bash
pip install matplotlib numpy pillow
python3 scripts/prophecy_falsifiability_sim.py
python3 scripts/takeoff_monte_carlo.py
python3 scripts/generate_data_charts.py
```
