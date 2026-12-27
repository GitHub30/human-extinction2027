# ノストラダムスの予言 vs 2027年AI人類滅亡論

Qiita記事「**ノストラダムスの予言 vs 2027年AI人類滅亡論**」の埋め込み用ビジュアルアセット（GitHub Pages配信）、本文中の全シミュレーション・グラフを再現するPythonスクリプト、および第5章で解説した **AI PR 報酬ハッキング（テスト改ざん）検知CIガード** を格納したリポジトリです。

- **GitHub Pages アセットギャラリー**: https://github30.github.io/human-extinction2027/

## ディレクトリ構成

```text
.
├── article.md                                  # Qiita記事 Markdown 本文
├── index.html                                  # GitHub Pages ギャラリーページ
├── images/                                     # Qiita記事埋め込み用画像（計12枚・最適化済）
│   ├── hero_nostradamus_vs_ai2027.jpg          # ヘッダー描き下ろし
│   ├── scene_1555_1999_prophecy.jpg            # 16世紀の予言詩〜1999年終末ブーム
│   ├── scene_ai2027_takeoff_loop.jpg           # 再帰的自己改善ループ
│   ├── scene_two_endings_fork.jpg              # 2027年10月の分岐（Race vs Slowdown）
│   ├── scene_semantic_collapse_wall.jpg        # セマンティック崩壊と物理の壁
│   ├── scene_y2k_preparedness_paradox.jpg      # 予防のパラドックス（Y2K vs 2027）
│   ├── chart_metr_time_horizon_2019_2026.png   # METR TH 1.1 WLS回帰 & p50/p80落差
│   ├── chart_ai2027_scorecard_2026.png         # AI 2027 時系列分離答え合わせマトリクス
│   ├── chart_pdoom_researcher_distribution.png # ESPAI 2023/2024 Pooled比較 & 対数P(doom)
│   ├── chart_texas_sharpshooter_sim.png        # Look-Elsewhere効果 & 純ベイズ較正比較
│   ├── chart_monte_carlo_takeoff_vs_damping.png# 観測条件付きモンテカルロ & 単一因子アブレーション
│   └── chart_falsifiability_radar.png          # 6軸監査（AI 2027前半KPI／後半絶滅論分離）
└── scripts/
    ├── prophecy_falsifiability_sim.py          # Look-Elsewhere効果・ベイズ較正(ECE)検証
    ├── takeoff_monte_carlo.py                  # 準内生成長モデル・Importance Sampling・アブレーション
    ├── generate_data_charts.py                 # 一次データ可視化チャート生成
    └── ci_eval_hacking_guard.py                # AI PR 報酬ハッキング検知CIガード（依存なし・標準ライブラリのみ）
```

## 再現・動作確認方法

```bash
# シミュレーション & チャート生成（numpy, matplotlib が必要）
pip install matplotlib numpy
python3 scripts/prophecy_falsifiability_sim.py
python3 scripts/takeoff_monte_carlo.py
python3 scripts/generate_data_charts.py

# AI PR 報酬ハッキング検知CIガードのセルフテスト（標準ライブラリのみ）
python3 scripts/ci_eval_hacking_guard.py --self-test
```
