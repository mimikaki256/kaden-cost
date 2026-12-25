"""「買い替えると電気代はいくら変わるか」のデータを作る（出力: data/kaikae.json、コミットする）。

省エネ型製品情報サイトの一括CSV（catalog_csv/、git 対象外）から、同じサイズ区分の年間消費電力量を
「古い時期に掲載された機種」と「最近掲載された機種」で集計する。円への換算はビルド時に行う。

  python scripts/make_kaikae.py

比べる条件（満たさない区分は excluded に理由を残し、ページの表に出さない）：
- 目標年度が同じ（＝同じ省エネ基準の測定方法の値）行だけを使う
- どちらの時期も MIN_N 機種以上ある
- サイズの中央値のずれが MAX_SIZE_SHIFT 以内（大きさの違いを省エネの進歩と取り違えないため）
"""
import csv
import io
import json
import re
import statistics
import time
import unicodedata

from common import ROOT, Genre, in_class
from make_cost_ranking import CATEGORIES, CSV_DIR, GENRES, catalog_fix, class_fields, genre_classes, jdate, num, numstr, stats

OUT = ROOT / "data" / "kaikae.json"
NEW = (2025, 2026)
MIN_N = 20
MAX_SIZE_SHIFT = 0.05
TARGET = "省エネラベリング制度・目標年度"
# 古い時期：各家電で、今と同じ基準の値がまとまって登録されている最も古い2年間
OLD = {"reizouko": (2016, 2017), "aircon": (2019, 2020), "tv": (2021, 2022), "toilet": (2016, 2017),
       "rice": (2016, 2017), "microwave": (2016, 2017), "freezer": (2016, 2017),
       # 目標年度は全行で同じ。2018〜20年の掲載は少ないので、まとまって登録された最初の2年間（2026-12-18）
       "ecocute": (2021, 2022), "bulb": (2020, 2021)}
# 比べる行の条件（列: 値）。お湯の使い方の条件が違う少人数仕様のエコキュートは除く
ROW_WHERE = {"ecocute": {"少人数仕様": "-"}, "bulb": {"使用ランプ・種類": "LED"}}


def load_rows(cat):
    """(消費電力量, サイズの文字列, 区分の where の値) のリスト。同じ型番は時期ごとに1件"""
    path = CSV_DIR / f"{cat['file']}.csv"
    rows = list(csv.DictReader(io.StringIO(path.read_bytes().decode("cp932", errors="replace"))))
    targets = {r[TARGET] for r in rows}
    if len(targets) != 1:
        raise SystemExit(f"[{cat['id']}] 目標年度が混ざっている（測定方法が違う可能性）: {targets}")
    # 区分の where（エコキュートの寒冷地用、電球の口金など）に使う列と、値の読み替え
    ws = class_fields(genre_classes(cat["genre"]))
    cc = Genre(GENRES / cat["genre"])["catalog_csv"] if ws else {}
    cols = {**cc.get("fields", {}), **cc.get("fill_fields", {})}
    out = {"old": {}, "new": {}}
    fix = catalog_fix(cat)
    for r in rows:
        d, kwh = jdate(r["本サイト掲載日"]), num(r[cat["kwh"]])
        if not d or not kwh or kwh <= 0:
            continue
        if any(r.get(col) != v for col, v in ROW_WHERE.get(cat["id"], {}).items()):
            continue
        if "hours" in cat:  # 消費電力(W) × 年間の点灯時間
            kwh = round(kwh * cat["hours"] / 1000, 1)
        fixed = fix(r["機種名(型番)"], kwh, r[cat["size"]].strip())
        if fixed is None:
            continue
        kwh, size = fixed
        wv = {f: (cc.get("value_map", {}).get(f, {}).get(r.get(cols[f])) if f in cc.get("value_map", {})
                  else numstr(r.get(cols[f]))) for f in ws}
        y = int(d[:4])
        key = (r["メーカーまたはブランド"], re.sub(r"\s+", "", unicodedata.normalize("NFKC", r["機種名(型番)"])).upper())
        for name, (a, b) in (("old", OLD[cat["id"]]), ("new", NEW)):
            if a <= y <= b:
                out[name][key] = (kwh, size, wv)
    got = time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime))
    return {k: list(v.values()) for k, v in out.items()}, targets.pop(), got


def main():
    out = {"new": NEW, "min_n": MIN_N, "max_size_shift": MAX_SIZE_SHIFT, "categories": []}
    for cat in CATEGORIES:
        if cat["id"] not in OLD:  # 照明・食洗機など、比べる古い時期を決めていない家電は対象外
            continue
        rows, target, got = load_rows(cat)
        entry = {"id": cat["id"], "name": cat["name"], "genre": cat["genre"], "old": OLD[cat["id"]],
                 "target": target, "downloaded": got, "classes": [], "excluded": []}
        for c in genre_classes(cat["genre"]):
            sel = {}
            for name, rs in rows.items():
                sel[name] = [(k, s) for k, s, wv in rs
                             if (s == c["value"] if "value" in c else in_class(c, num(s), wv.get))
                             and ("where" not in c or wv.get(c["where"]["field"]) == c["where"]["value"])]
            o, n = sel["old"], sel["new"]
            if min(len(o), len(n)) < MIN_N:
                entry["excluded"].append({"label": c["label"], "why": "n", "old_n": len(o), "new_n": len(n)})
                continue
            if "value" not in c:
                so, sn = (statistics.median(num(s) for _, s in x) for x in (o, n))
                if abs(sn / so - 1) > MAX_SIZE_SHIFT:
                    entry["excluded"].append({"label": c["label"], "why": "size", "old_size": so, "new_size": sn})
                    continue
            entry["classes"].append({"label": c["label"], "id": c["id"], "old": stats([k for k, _ in o]),
                                     "new": stats([k for k, _ in n])})
        out["categories"].append(entry)
        print(f"[{cat['id']}] 目標年度{target}")
        for x in entry["classes"]:
            print(f"   {x['label']}: {x['old']['median']}({x['old']['n']}) → {x['new']['median']}({x['new']['n']}) kWh/年")
        for x in entry["excluded"]:
            print("   除外", x)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"→ {OUT}")


if __name__ == "__main__":
    main()
