"""保存済みの価格の商品名に書かれた大きさ（kW・畳・L・V型・kg）が、登録データと合わない機種を一覧にする。
型番は合っていても中身が別の機種かもしれない出品を探すためのもの。APIは使わず、何も書き換えない。

  python scripts/check_sizes.py             … 直近の価格（機種ごとに最新の1件）
  python scripts/check_sizes.py --all       … 履歴の全件（同じ商品名は1回だけ）

商品名の書きまちがいも多いので、出てきたものは1件ずつ確かめてから消す。
"""
import argparse
import re
import sys
import unicodedata

from common import list_genres, load_history, load_models

NUM = r"(?<![\d.A-Za-z-])(\d+(?:\.\d+)?)"
KW_TATAMI = {2.2: 6, 2.5: 8, 2.8: 10, 3.6: 12, 4.0: 14, 5.6: 18, 6.3: 20, 7.1: 23, 8.0: 26, 9.0: 29}


def found(pattern, name):
    return [float(x) for x in re.findall(pattern, name, re.I)]


def near(values, target, tol):
    """1つも書かれていないか、どれか1つでも近ければ問題なし"""
    return not values or any(abs(v - target) <= tol for v in values)


def mismatch(genre_id, m, name):
    """食い違いの説明を返す（なければ None）"""
    n = unicodedata.normalize("NFKC", name).replace(",", "")
    # 「201〜300L」「〜2.8kw」「5.7kw〜」「5.0kw以上」は売り場の区分なので見ない（畳の「6〜9畳」は残す）
    unit = r"(?:kw|kg|L)"
    n = re.sub(rf"(?:[\d.]+\s*)?[〜~]\s*[\d.]+\s*{unit}|[\d.]+\s*{unit}\s*(?:[〜~]|以上)", " ", n, flags=re.I)
    if genre_id == "aircon":
        kw = m["cool_kw"]
        v = found(NUM + r"\s*kw", n)
        if not near(v, kw, 0.11) and not near(v, m.get("heat_kw") or kw, 0.11):
            return f"登録 {kw}kW／商品名 {v}kW"
        tatami = KW_TATAMI[min(KW_TATAMI, key=lambda k: abs(k - kw))]
        v = found(NUM + r"\s*(?:畳|帖)", n)
        # 「6〜9畳」のような幅の書き方があるので、目安より大きい側は広めに認める
        if v and not any(tatami - 1 <= x <= tatami * 1.6 for x in v):
            return f"登録 {kw}kW（約{tatami}畳）／商品名 {v}畳"
    elif genre_id in ("reizouko", "freezer", "microwave"):
        v = [x for x in found(NUM + r"\s*(?:L(?![A-Za-z0-9])|リットル)", n) if x >= 8]
        if not near(v, m["capacity_l"], max(2, m["capacity_l"] * 0.03)):
            return f"登録 {m['capacity_l']}L／商品名 {v}L"
    elif genre_id == "ecocute":
        v = [x for x in found(NUM + r"\s*(?:L(?![A-Za-z0-9])|リットル)", n) if x >= 150]
        if not near(v, m["tank_l"], 5):
            return f"登録 {m['tank_l']}L／商品名 {v}L"
        if m["cold_region"] == "一般地用" and "寒冷地" in n and "一般地" not in n:
            return "登録 一般地用／商品名 寒冷地"
    elif genre_id == "tv":
        v = found(NUM + r"\s*(?:V型|V(?![A-Za-z0-9])|インチ|型(?!番|式|名|落))", n)
        if not near(v, m["size_v"], 1):
            return f"登録 {m['size_v']}V型／商品名 {v}型"
    elif genre_id == "rice":
        v = [x * 0.18 for x in found(NUM + r"\s*合", n)] + [x * 1.8 for x in found(NUM + r"\s*升", n)]
        if not near(v, m["capacity_l"], 0.12):
            return f"登録 {m['capacity_l']}L／商品名 {[round(x / 0.18, 1) for x in v]}合"
    elif genre_id == "light":
        t = re.search(r"\d+", str(m["tatami"]))
        v = found(NUM + r"\s*(?:畳|帖)", n)
        if t and "以上" not in m["tatami"] and not near(v, float(t.group()), 2):
            return f"登録 {m['tatami']}／商品名 {v}畳"
    elif genre_id == "washer":
        v = found(NUM + r"\s*kg", n)
        if not near(v, m["capacity_kg"], 0.1):
            return f"登録 {m['capacity_kg']}kg／商品名 {v}kg"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="最新の1件だけでなく履歴の全件を見る")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    for g in list_genres():
        seen = bad = 0
        for m in load_models(g):
            hist = load_history(m["slug"], g.prices_dir)
            rows = {e["name"]: e for e in (hist if args.all else hist[-1:]) if e.get("name")}
            seen += len(rows)
            for e in rows.values():
                why = mismatch(g.id, m, e["name"])
                if why:
                    bad += 1
                    print(f"  {m['maker']} {m['model']}: {why}｜{e['date']} {e['price']:,}円 {e['name'][:110]}")
        print(f"[{g.id}] {seen} 件中 {bad} 件で大きさが合わない")


if __name__ == "__main__":
    main()
