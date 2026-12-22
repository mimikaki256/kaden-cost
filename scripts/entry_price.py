"""機種を足す価格帯の目安：区分ごとに「この本体価格より安ければ、総額の上位10位に入りうる」上限を出す。
上限 ＝（7日以内の価格がある機種の総額の10位）−（その区分で電気代が最も安い機種の電気代）。
初期値の単価・年数で計算（水道代は含めない）。API 不使用・書き換えなし。
popular_missing.py --cheap の続きを見る前に、--from の価格がこの上限を超えていないか確かめる。

python scripts/entry_price.py [--genre ID ...]
"""
import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import class_of, energy_of, list_genres, load_history, load_models  # noqa: E402

TOP = 10
FRESH_DAYS = 7


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--genre", nargs="*")
    a = ap.parse_args()
    since = (dt.date.today() - dt.timedelta(days=FRESH_DAYS)).isoformat()
    for g in list_genres(only=a.genre):
        rate, years = energy_of(g)["price"], g["default_years"]
        by = {}
        for m in load_models(g):
            c = class_of(g, m)
            if not c:
                continue
            run = m["annual_kwh"] * rate * years
            d = by.setdefault(c["id"], {"label": c.get("label", c["id"]), "tot": [], "minrun": run})
            d["minrun"] = min(d["minrun"], run)
            h = load_history(m["slug"], g.prices_dir)
            if h and h[-1].get("date", "") >= since:
                d["tot"].append(h[-1]["price"] + run)
        print(f"== {g.id}")
        for d in by.values():
            t = sorted(d["tot"])
            if len(t) < TOP:
                print(f"  {d['label']}: 価格のある機種が{len(t)}機種（{TOP}未満なので、価格が付けばどれも上位{TOP}位に入る）")
            else:
                print(f"  {d['label']}: 本体 {round(t[TOP - 1] - d['minrun']):,}円 未満なら入りうる（{TOP}位の総額 {round(t[TOP - 1]):,}円）")


if __name__ == "__main__":
    main()
