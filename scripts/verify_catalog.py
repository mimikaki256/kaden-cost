"""カタログから書き起こした数値を、一括CSV（省エネ型製品情報サイトの登録データ）と照合する。API・通信は使わない。

  python scripts/verify_catalog.py            # 結果を表示するだけ
  python scripts/verify_catalog.py --write    # 一致した機種の checked_on に確認日（CSVを取得した日）を書き足す

型番（色違い・左右の開きを含む variants）が CSV にあり、容量と年間消費電力量がすべて一致した機種だけを「確認」とする。
食い違いは自動では直さず表示する。
"""
import argparse
import csv
import time
from collections import defaultdict

from common import list_genres
from import_csv import CSV_DIR, SOURCE, color_key, read_rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--genre", default="reizouko")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    g = list_genres(only=[a.genre])[0]
    path = CSV_DIR / f"{g.id}.csv"
    got = time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime))
    g["catalog_csv"]["listed_since"] = ""  # 古い掲載分とも照合する
    keys = [g["class_field"], "annual_kwh"]
    exact, loose = defaultdict(list), defaultdict(list)
    for r in read_rows(g, path)[0]:
        exact[r["model"]].append(r)
        loose[color_key(r["model"])].append(r)

    with open(g.models_csv, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cols, rows = reader.fieldnames, list(reader)
    ok, diff, missing = 0, [], []
    for row in rows:
        if "確認" in row["checked_on"] or SOURCE in row["checked_on"]:
            continue
        names = [n.upper() for n in [row["model"]] + row["variants"].split()]
        hits = [r for n in dict.fromkeys(names) for r in exact.get(n, [])] \
            or [r for k in dict.fromkeys(color_key(n) for n in names) for r in loose.get(k, [])]
        if not hits:
            missing.append(row["model"])
            continue
        vals = {tuple(float(r[k]) for k in keys) for r in hits}
        if vals == {tuple(float(row[k]) for k in keys)}:
            ok += 1
            row["checked_on"] += f"／{got} {SOURCE}で確認"
        else:
            diff.append(f"{row['maker']} {row['model']}: 表 {[row[k] for k in keys]} ／ CSV {sorted(vals)}")
    print(f"[{g.id}] 一致 {ok}、食い違い {len(diff)}、CSVになし {len(missing)}")
    print("\n".join(diff))
    print("CSVになし:", " ".join(missing))
    if a.write:
        with open(g.models_csv, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
