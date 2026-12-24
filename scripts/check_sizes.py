"""保存済みの価格の商品名に書かれた大きさ（kW・畳・L・V型・合・kg・W形と口金・L/日）や方式（便座の貯湯式・瞬間式、
ガステーブルのグリル、冷蔵庫・冷凍庫のドア数、エアコンの電源電圧、テレビの有機EL・液晶、電子レンジのオーブンの有無、
炊飯器のIH、洗濯機のドラム式・縦型、除湿機の除湿方式）が、登録データと合わない機種を一覧にする。
型番は合っていても中身が別の機種かもしれない出品を探すためのもの。APIは使わず、何も書き換えない。

  python scripts/check_sizes.py             … 直近の価格（機種ごとに最新の1件）
  python scripts/check_sizes.py --all       … 履歴の全件（同じ商品名は1回だけ）
  python scripts/check_sizes.py --popular   … 人気順（popular.json）の商品名（人気の機種の表に別の機種が入っていないか）

商品名の書きまちがいも多いので、出てきたものは1件ずつ確かめてから消す。
"""
import argparse
import re
import sys
import unicodedata

from common import list_genres, load_history, load_models, load_popular

NUM = r"(?<![\d.A-Za-z-])(\d+(?:\.\d+)?)"
# LED電球の「○W形相当」の下限（lm）。日本照明工業会 LED電球ガイド第2版 表2-1（E26）・2-2（E17）・2-3（ボール電球）
BULB_W = {"E26": [(100, 1520), (60, 810), (40, 485)], "E17": [(60, 760), (40, 440)],
          "ボール電球形": [(100, 1340), (60, 700), (40, 400)]}
KW_TATAMI = {2.2: 6, 2.5: 8, 2.8: 10, 3.6: 12, 4.0: 14, 5.6: 18, 6.3: 20, 7.1: 23, 8.0: 26, 9.0: 29}


def found(pattern, name):
    return [float(x) for x in re.findall(pattern, name, re.I)]


def near(values, target, tol):
    """1つも書かれていないか、どれか1つでも近ければ問題なし"""
    return not values or any(abs(v - target) <= tol for v in values)


def kind_mismatch(genre_id, m, n):
    """方式の食い違い（n は NFKC 済みの商品名）。ドア数は数え方が店で違うことがある"""
    if genre_id in ("reizouko", "freezer") and m.get("doors"):
        v = {int(x) for x in re.findall(r"(?<!\d)(\d)\s*(?:ドア|扉)", n)}
        if v and int(float(m["doors"])) not in v:
            return f"登録 {m['doors']}ドア／商品名 {sorted(v)}ドア"
    elif genre_id == "aircon":
        v = set(re.findall(r"(?<!\d)(100|200)\s*V", n, re.I))
        if v and str(m["voltage"]) not in v:
            return f"登録 {m['voltage']}V／商品名 {sorted(v)}V"
    elif genre_id == "tv":
        if m["oled"] == "有機EL" and "液晶" in n and "有機" not in n:
            return "登録 有機EL／商品名 液晶"
        if m["oled"] != "有機EL" and re.search(r"有機EL|OLED", n, re.I) and "液晶" not in n:
            return "登録 液晶／商品名 有機EL"
    elif genre_id == "microwave":
        oven = float(m["oven_kwh"] or 0) > 0
        if oven and "単機能" in n and "オーブン" not in n:
            return "登録 オーブンあり／商品名 単機能"
        # 「【電子レンジ・オーブンレンジ】」は店の売り場の名前
        if not oven and re.search(r"(?<!電子レンジ・)オーブンレンジ|スチームオーブン", n) and "単機能" not in n:
            return "登録 単機能／商品名 オーブンレンジ"
    elif genre_id == "rice":
        if m["heating"] == "IH式" and "マイコン" in n and "IH" not in n.upper():
            return "登録 IH式／商品名 マイコン"
        if m["heating"] != "IH式" and re.search(r"IH|圧力", n, re.I) and "マイコン" not in n:
            return "登録 マイコン式など／商品名 IH"
    elif genre_id == "washer":
        drum = m["type_size"] == "ドラム式"
        if drum and re.search(r"縦型|タテ型", n) and "ドラム" not in n:
            return "登録 ドラム式／商品名 縦型"
        if not drum and "ドラム" in n and not re.search(r"縦型|タテ型", n):
            return "登録 縦型／商品名 ドラム式"
    elif genre_id == "dehumidifier" and m.get("method"):
        hit = {k for k in ("コンプレッサー", "デシカント", "ハイブリッド") if k in n}
        if hit and m["method"] not in hit:
            return f"登録 {m['method']}／商品名 {sorted(hit)}"
    return None


def mismatch(genre_id, m, name):
    """食い違いの説明を返す（なければ None）"""
    n = unicodedata.normalize("NFKC", name).replace(",", "")
    why = kind_mismatch(genre_id, m, n)
    if why:
        return why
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
    elif genre_id == "bulb":
        bases = set(re.findall(r"E(26|17)(?!\d)", n, re.I))
        if bases and m["base"] not in {"E" + b for b in bases}:
            return f"登録 口金{m['base']}／商品名 {sorted('E' + b for b in bases)}"
        steps = BULB_W["ボール電球形" if m.get("shape") == "ボール電球形" else m["base"]]

        def step(lm=None, w=None):  # 区分の段（0＝40W形未満）
            return next((len(steps) - i for i, (sw, sl) in enumerate(steps)
                         if (w if w is not None else 0) >= sw or (lm is not None and lm >= sl)), 0)
        v = [x for x in found(NUM + r"\s*(?:W\s*)?(?:形|相当)", n) if x]
        if v and not any(step(w=x) == step(lm=m["lumen"]) for x in v):
            return f"登録 {m['lumen']}lm／商品名 {[int(x) for x in v]}W形"
    elif genre_id == "toilet":
        other = {"貯湯式": "瞬間", "瞬間式": "貯湯"}[m["seat_type"]]
        if other in n and m["seat_type"][:2] not in n:
            return f"登録 {m['seat_type']}／商品名 {other}"
    elif genre_id == "gasstove":
        g = m["grill"]
        if re.search(r"グリル(?:レス|無し|なし)", n) and g != "そのほか":
            return f"登録 {g}／商品名 グリルなし"
        if g == "水なし片面焼き" and "両面" in n and "片面" not in n:
            return f"登録 {g}／商品名 両面"
        if g == "水なし両面焼き" and "片面" in n and "両面" not in n:
            return f"登録 {g}／商品名 片面"
    elif genre_id == "dehumidifier":
        v = found(NUM + r"\s*(?:L|リットル)\s*/\s*日", n)
        if not near(v, m["capacity_l"], max(0.3, m["capacity_l"] * 0.15)):
            return f"登録 {m['capacity_l']}L/日／商品名 {v}L/日"
    return None


def check_popular():
    """人気順の商品名と、照合した機種の登録データの大きさ・方式を比べる。登録にない型番（まとめた機種の旧い型番など）も出す"""
    for g in list_genres():
        items = (load_popular(g) or {}).get("items", [])
        if not items:
            continue
        models = {m["slug"]: m for m in load_models(g)}
        bad = 0
        for it in items:
            m = models.get(it["slug"])
            why = "登録にない型番" if m is None else mismatch(g.id, m, it["name"])
            if why:
                bad += 1
                label = f"{m['maker']} {m['model']}" if m else it["slug"]
                print(f"  人気{it['rank']}位 {label}: {why}｜{it['name'][:110]}")
        print(f"[{g.id}] 人気順 {len(items)} 件中 {bad} 件で大きさか方式が合わない")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="最新の1件だけでなく履歴の全件を見る")
    ap.add_argument("--popular", action="store_true", help="価格ではなく人気順（popular.json）の商品名を見る")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if args.popular:
        return check_popular()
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
        print(f"[{g.id}] {seen} 件中 {bad} 件で大きさか方式が合わない")


if __name__ == "__main__":
    main()
