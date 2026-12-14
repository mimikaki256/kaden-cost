"""「電気代がかかる家電ランキング」のデータを作る（出力: data/cost_ranking.json、コミットする）。

省エネ型製品情報サイトの一括CSV（catalog_csv/、git 対象外）から、家電の種類ごとに
登録機種の年間消費電力量の分布（中央値・下位10%・上位10%など）を集計する。
電気代（円）への換算はビルド時に site.json の単価で行う。

  python scripts/import_csv.py --genre … --download などで catalog_csv/ を最新にしてから
  python scripts/make_cost_ranking.py

注意：登録されている機種の分布であり、売れている台数の重み付けはしていない（ページにも明記する）。
"""
import csv
import io
import json
import re
import statistics
import time
import unicodedata
from pathlib import Path

from common import GENRES, ROOT

CSV_DIR = ROOT / "catalog_csv"
OUT = ROOT / "data" / "cost_ranking.json"
SINCE = "2023-01-01"  # この日以降にサイトに掲載された機種だけ集計（今売られている機種に近づけるため）
ANNUAL = "省エネラベリング制度・年間消費電力量(kWh/年)"

# file: catalog_csv のファイル名（拡張子なし）、number: 一括ダウンロードの製品番号
# classes: 種類の中の内訳（サイズ別など）。genre があればそのジャンルの genre.json の区分を使う
CATEGORIES = [
    {"id": "aircon", "name": "エアコン", "file": "aircon", "number": 38, "kwh": "期間消費電力量(kWh)",
     "kwh_note": "冷房と暖房の期間消費電力量の合計（JISの条件）", "size": "冷房・能力(kW)", "genre": "aircon"},
    {"id": "reizouko", "name": "冷蔵庫", "file": "reizouko", "number": 28, "kwh": ANNUAL,
     "kwh_note": "年間消費電力量（JISの条件）", "size": "定格内容積(L)・合計", "genre": "reizouko"},
    {"id": "freezer", "name": "冷凍庫", "file": "freezer", "number": 29, "kwh": ANNUAL,
     "kwh_note": "年間消費電力量（JISの条件）", "size": "定格内容積(L)", "genre": "freezer"},
    {"id": "tv", "name": "テレビ", "file": "tv", "number": 34, "kwh": ANNUAL,
     "kwh_note": "年間消費電力量（JISの条件）", "size": "テレビサイズ(V型)", "genre": "tv"},
    {"id": "toilet", "name": "温水洗浄便座", "file": "toilet", "number": 20,
     "kwh": "省エネラベリング制度・年間消費電力量節電機能を使用しない場合(kWh/年)",
     "kwh_note": "年間消費電力量（節電機能を使用しない場合）", "size": "区分",
     "classes": [{"label": "貯湯式", "value": "貯湯式"}, {"label": "瞬間式", "value": "瞬間式"}]},
    {"id": "rice", "name": "炊飯器", "file": "rice", "number": 17, "kwh": ANNUAL,
     "kwh_note": "年間消費電力量（炊飯・保温・予約・待機の合計、省エネ法の算定条件）", "size": "最大炊飯容量(L)",
     "classes": [{"label": "3合炊き前後（〜0.72L）", "min": 0, "max": 0.72},
                 {"label": "5.5合炊き前後（0.8〜1.0L）", "min": 0.73, "max": 1.0},
                 {"label": "1升炊き前後（1.3L〜）", "min": 1.01, "max": 99}]},
    {"id": "microwave", "name": "電子レンジ", "file": "microwave", "number": 18, "kwh": ANNUAL,
     "kwh_note": "年間消費電力量（レンジ・オーブン・待機の合計、省エネ法の算定条件）", "size": "総庫内容量(L)",
     "classes": [{"label": "〜20L", "min": 0, "max": 20}, {"label": "21〜29L", "min": 21, "max": 29},
                 {"label": "30L〜", "min": 30, "max": 999}]},
]


def jdate(s):
    m = re.match(r"(\d{4})年(\d{1,2})月(\d{1,2})日", s or "")
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else ""


def num(s):
    s = (s or "").replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def pct(xs, p):
    """xs は昇順。線形補間のパーセンタイル"""
    if len(xs) == 1:
        return xs[0]
    k = (len(xs) - 1) * p
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def stats(vals):
    xs = sorted(vals)
    return {"n": len(xs), "min": xs[0], "p10": round(pct(xs, 0.1), 1), "median": round(statistics.median(xs), 1),
            "p90": round(pct(xs, 0.9), 1), "max": xs[-1]}


def genre_classes(gid):
    p = GENRES / gid / "genre.json"
    if not p.exists():
        return None
    cfg = json.loads(p.read_text(encoding="utf-8"))
    return [{"label": c["label"], "min": c["min"], "max": c["max"], "id": c["id"]} for c in cfg["classes"]]


def collect(cat):
    path = CSV_DIR / f"{cat['file']}.csv"
    text = path.read_bytes().decode("cp932", errors="replace")
    seen = {}
    for row in csv.DictReader(io.StringIO(text)):
        if jdate(row.get("本サイト掲載日")) < SINCE:
            continue
        model = re.sub(r"\s+", "", unicodedata.normalize("NFKC", row.get("機種名(型番)", ""))).upper()
        kwh = num(row.get(cat["kwh"]))
        if not model or kwh is None or kwh <= 0:
            continue
        size = row.get(cat["size"], "").strip()
        seen[(row.get("メーカーまたはブランド", ""), model)] = (kwh, size)  # 同じ型番（色・販路違い）は1件に
    got = time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime))
    return list(seen.values()), got


def main():
    out = {"since": SINCE, "categories": []}
    for cat in CATEGORIES:
        rows, got = collect(cat)
        if not rows:
            print(f"[{cat['id']}] データなし")
            continue
        classes = cat.get("classes") or genre_classes(cat["genre"])
        breakdown = []
        for c in classes:
            if "value" in c:
                vals = [k for k, s in rows if s == c["value"]]
            else:
                vals = [k for k, s in rows if num(s) is not None and c["min"] <= num(s) <= c["max"]]
            if vals:
                breakdown.append({"label": c["label"], "id": c.get("id"), **stats(vals)})
        entry = {k: cat[k] for k in ("id", "name", "number", "kwh_note")}
        entry.update({"genre": cat.get("genre"), "downloaded": got, **stats([k for k, _ in rows]),
                      "classes": breakdown})
        out["categories"].append(entry)
        print(f"[{cat['id']}] {len(rows)} 機種 中央値 {entry['median']} kWh/年")
    out["categories"].sort(key=lambda c: -c["median"])
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"→ {OUT}")


if __name__ == "__main__":
    main()
