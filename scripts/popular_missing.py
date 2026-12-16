"""Yahoo!ショッピングの人気順に出ているのに収録していない機種を、一括CSV（catalog_csv/）の古い掲載分から探す。

  python scripts/popular_missing.py                 … 一括CSVのあるジャンルを全部（1ジャンル2リクエスト）
  python scripts/popular_missing.py --genre freezer … 指定したジャンルだけ
  python scripts/popular_missing.py --write         … 見つけた機種を genre.json の catalog_csv.older_models に足す

listed_since（掲載日の足切り）は販売終了の機種を省くためのものだが、掲載が古くても売れ続けている機種がある。
--write のあと `python scripts/import_csv.py --genre <id>` で models.csv に入る。型番の照合・除外は価格取得と同じルール。
"""
import argparse
import json
import os
import re
import sys

from common import ROOT, list_genres, load_dotenv, load_models, slugify
from fetch_popular import fetch_rows, match_item, normalize
from fetch_prices import model_names
from import_csv import CSV_DIR, older_models


def keyed(models):
    return [(m, [normalize(x) for x in model_names(m)]) for m in models]


def find_missing(genre, rows, path):
    """[(人気順位, 機種, 商品名)]。同じ機種は最初の順位だけ"""
    models = load_models(genre)
    have = keyed(models)
    older = older_models(genre, path, [dict(m, variants=m.get("variants") or "") for m in models])
    cand = keyed([dict(m, slug=slugify(m["model"])) for m in older])
    found = {}
    for row in rows:
        if match_item(row, have, genre):
            continue
        m = match_item(row, cand, genre)
        if m:
            found.setdefault(m["model"], (row["rank"], m, row["item_information"]["name"]))
    return list(found.values())


def write_older(genre, names):
    """genre.json の older_models の行だけを書き換える（ほかの行の見た目は変えない）"""
    path = genre.dir / "genre.json"
    text = path.read_text(encoding="utf-8")
    merged = sorted({*genre["catalog_csv"].get("older_models", []), *names})
    line = f'"older_models": {json.dumps(merged, ensure_ascii=False)}'
    if '"older_models"' in text:
        text = re.sub(r'"older_models": \[[^\]]*\]', lambda _: line, text, count=1)
    else:
        text = re.sub(r'^(\s*)("listed_since": "[^"]*",)', lambda m: f"{m[1]}{m[2]}\n{m[1].lstrip(chr(10))}{line},", text, count=1, flags=re.M)
    assert json.loads(text)["catalog_csv"]["older_models"] == merged
    path.write_text(text, encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--genre", nargs="+")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    load_dotenv()
    appid = os.environ.get("YAHOO_APPID") or sys.exit("YAHOO_APPID が未設定です")
    for g in list_genres(only=a.genre):
        path = CSV_DIR / f"{g.id}.csv"
        if not g.get("popular_category") or "catalog_csv" not in g.cfg or not path.exists():
            continue
        found = find_missing(g, fetch_rows(appid, g)[0], path)
        print(f"[{g.id}] 人気なのに未収録 {len(found)} 機種")
        for rank, m, name in found:
            print(f"  {rank}位 {m['maker']} {m['model']} {m['listed_on']} {m[g['class_field']]} {m['annual_kwh']}kWh | {name[:60]}")
        if a.write and found:
            write_older(g, [m["model"] for _, m, _ in found])


if __name__ == "__main__":
    main()
