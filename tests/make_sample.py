"""動作確認用の【架空】データを作ってビルドする（本番データには一切触れない）

  python tests/make_sample.py   → tests/out/ にプレビュー用サイトができる

冷蔵庫（本番の genre.json を使用）と、複数ジャンル対応の確認用に架空のエアコンの2ジャンルを作る。
"""
import csv
import datetime as dt
import json
import random
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "scripts"))
from common import save_history, slugify  # noqa: E402
import build_site  # noqa: E402

GENRES = HERE / "sample_genres"

# すべて架空のメーカー・型番（メーカー, 型番, 容量, kWh, 評価点, ドア数, 価格）
FRIDGE = [
    ("サンプル電機", "SMP-F15A", 154, 330, 2.1, 2, 32000),
    ("サンプル電機", "SMP-F27B", 272, 335, 2.6, 3, 54000),
    ("テスト工業",   "TST-270X", 270, 290, 3.4, 3, 69000),
    ("サンプル電機", "SMP-F41C", 411, 300, 3.5, 5, 98000),
    ("テスト工業",   "TST-400E", 401, 250, 4.2, 5, 118000),
    ("ダミー製作所", "DMY-4400", 440, 380, 2.4, 4, 79800),
    ("テスト工業",   "TST-500E", 502, 265, 4.5, 6, 168000),
    ("ダミー製作所", "DMY-5100", 510, 420, 2.3, 5, 112000),
    ("サンプル電機", "SMP-F60P", 600, 278, 4.8, 6, 238000),
    ("ダミー製作所", "DMY-3000", 300, 310, 3.0, 3, None),  # 価格なし（noindex の確認用）
]

# 架空のエアコン（メーカー, 型番, 畳数, 期間消費電力量kWh, 価格）
AIRCON = [
    ("サンプル電機", "SMP-A22", 6, 700, 52000),
    ("テスト工業",   "TST-AC22", 6, 620, 68000),
    ("ダミー製作所", "DMY-22R", 6, 760, 45000),
    ("サンプル電機", "SMP-A40", 14, 1500, 120000),
    ("テスト工業",   "TST-AC40", 14, 1300, 158000),
]

AIRCON_GENRE = {
    "order": 2,
    "name": "エアコン（架空）",
    "title": "エアコントータルコスト比較",
    "tagline": "本体価格＋電気代で、本当に安いエアコンがわかる",
    "lead": "【動作確認用の架空データです】",
    "kwh_label": "期間消費電力量",
    "energy_source": "（架空データ）",
    "default_unit_price_yen_per_kwh": 31,
    "default_years": 10,
    "price_history_days": 365,
    "index_top_n": 10,
    "class_name": "畳数",
    "class_field": "tatami",
    "class_unit": "畳",
    "class_column_label": "畳数",
    "classes": [
        {"id": "t6", "label": "6畳程度", "min": 0, "max": 8},
        {"id": "t14", "label": "14畳程度", "min": 9, "max": 99},
    ],
    "specs": [
        {"key": "tatami", "label": "冷房の目安", "unit": "畳", "type": "int"},
        {"key": "annual_kwh", "label": "期間消費電力量", "unit": "kWh", "type": "float"},
    ],
    "search": {"price_from": 20000, "exclude_words": ["中古"]},
}


def history(base, rng, today):
    hist, p = [], base * 1.12
    for i in range(60, -1, -1):
        p = max(base * 0.9, p * rng.uniform(0.985, 1.01))
        hist.append({"date": (today - dt.timedelta(days=i)).isoformat(), "price": int(p // 10 * 10),
                     "url": "https://example.com/", "shop": "架空ストア", "image": None})
    return hist


def main():
    if GENRES.exists():
        shutil.rmtree(GENRES)
    rng = random.Random(1)
    today = dt.date.today()

    g = GENRES / "reizouko"
    g.mkdir(parents=True)
    shutil.copy(ROOT / "genres" / "reizouko" / "genre.json", g / "genre.json")
    with open(g / "models.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["maker", "model", "capacity_l", "annual_kwh", "stars", "doors", "checked_on", "variants"])
        for mk, md, cap, kwh, st, dr, price in FRIDGE:
            w.writerow([mk, md, cap, kwh, st, dr, "架空データ", ""])
            if price:
                save_history(slugify(md), history(price, rng, today), g / "prices")

    g = GENRES / "aircon"
    g.mkdir(parents=True)
    (g / "genre.json").write_text(json.dumps(AIRCON_GENRE, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(g / "models.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["maker", "model", "tatami", "annual_kwh", "checked_on"])
        for mk, md, tt, kwh, price in AIRCON:
            w.writerow([mk, md, tt, kwh, "架空データ"])
            save_history(slugify(md), history(price, rng, today), g / "prices")

    build_site.build(GENRES, HERE / "out")


if __name__ == "__main__":
    main()
