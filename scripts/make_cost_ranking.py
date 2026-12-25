"""「電気代がかかる家電ランキング」のデータを作る（出力: data/cost_ranking.json、コミットする）。

省エネ型製品情報サイトの一括CSV（catalog_csv/、git 対象外）から、家電の種類ごとに
登録機種の年間消費電力量の分布（中央値・下位10%・上位10%など）を集計する。
CSV にない家電（食洗機・洗濯機・衣類乾燥除湿機）は genres/<ジャンル>/models.csv（メーカー公式の仕様表）から、
1回の消費電力量 × genre.json の年間使用回数で集計する（source: "models"）。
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

from common import GENRES, ROOT, Genre, in_class, in_where, load_models

CSV_DIR = ROOT / "catalog_csv"
OUT = ROOT / "data" / "cost_ranking.json"
SINCE = "2023-01-01"  # この日以降にサイトに掲載された機種だけ集計（今売られている機種に近づけるため）
ANNUAL = "省エネラベリング制度・年間消費電力量(kWh/年)"

# file: catalog_csv のファイル名（拡張子なし）、number: 一括ダウンロードの製品番号
# hours / where: 年間消費電力量の列がなく、消費電力(W)×時間で計算する家電（照明）と、列の値での絞り込み
# assumed: 使う時間・回数を決めて計算した家電（ページに明記し、解説ページの「同じ条件で測った値」の比較には使わない）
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
     "kwh_note": "年間消費電力量（節電機能を使用しない場合）", "size": "区分", "genre": "toilet"},
    {"id": "rice", "name": "炊飯器", "file": "rice", "number": 17, "kwh": ANNUAL,
     "kwh_note": "年間消費電力量（炊飯・保温・予約・待機の合計、省エネ法の算定条件）", "size": "最大炊飯容量(L)", "genre": "rice"},
    {"id": "microwave", "name": "電子レンジ", "file": "microwave", "number": 18, "kwh": ANNUAL,
     "kwh_note": "年間消費電力量（レンジ・オーブン・待機の合計、省エネ法の算定条件）", "size": "総庫内容量(L)", "genre": "microwave"},
    {"id": "light", "name": "シーリングライト", "file": "light", "number": 32, "kwh": "消費電力(W)", "hours": 2000,
     "where": {"特性・タイプ": "シーリング", "使用光源・種類": "LED"}, "assumed": "年2,000時間の点灯",
     "kwh_note": "消費電力（W、最も明るくしたとき）×年2,000時間（1日約5.5時間。省エネ型製品情報サイトの照明器具の目安電気料金と同じ条件）",
     "size": "特性・取り替えの目安", "genre": "light"},
    {"id": "ecocute", "name": "エコキュート", "file": "ecocute", "number": 35, "kwh": "給湯(保温)モード消費電力量(kWh)",
     "where": {"少人数仕様": "-", "寒冷地仕様": "-"},
     "kwh_note": "給湯保温モードの1年分の消費電力量（お湯を沸かす電気）。条件の違う寒冷地用と少人数仕様の機種は除いています",
     "size": "貯湯容量(L)", "genre": "ecocute"},
    {"id": "bulb", "name": "LED電球", "file": "bulb", "number": 33, "kwh": "消費電力(W)", "hours": 2000,
     "where": {"使用ランプ・種類": "LED"}, "assumed": "年2,000時間の点灯",
     "kwh_note": "消費電力（W）×年2,000時間（1日約5.5時間。シーリングライトと同じ条件）。口金がE26・E17の電球",
     "size": "全光束(lm)", "genre": "bulb"},
    {"id": "dishwasher", "name": "食洗機", "source": "models", "genre": "dishwasher",
     "kwh_note": "メーカー公式の仕様表にある1回の消費電力量×年{uses}回（1日1回）。水道代は含みません。コースなどの測定条件はメーカー・機種ごとに違うことがあります"},
    {"id": "washer", "name": "洗濯機", "source": "models", "genre": "washer",
     "kwh_note": "メーカー公式の仕様表にある1回の消費電力量（定格洗濯時）×年{uses}回（1日1回）。乾燥の電気代と水道代は含みません"},
    {"id": "dehumidifier", "name": "衣類乾燥除湿機", "source": "models", "genre": "dehumidifier",
     "kwh_note": "メーカー公式の、洗濯物2kgを乾かす1回の消費電力量（JEMA-HD090:2017、いちばん速く乾くモード）×年{uses}回（1日1回）"},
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


def numstr(s):
    """数字なら数値、そうでなければ文字列のまま（電球の口金 E26 など）"""
    v = num(s)
    return v if v is not None else (s or "").strip()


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
    keys = ("label", "id", "min", "max", "value", "where", "alt")  # alt はボール電球など別の列の値で範囲を変える条件、value は文字列で分ける区分（便座の貯湯式／瞬間式など）
    return [{k: c[k] for k in keys if k in c} for c in cfg["classes"]]


def class_fields(classes):
    """区分の where と alt に使う列"""
    return ({c["where"]["field"] for c in classes if "where" in c}
            | {a["field"] for c in classes for a in c.get("alt", [])})


DASHES = str.maketrans({c: "-" for c in "ー‐−–—"})  # import_csv.py と同じ型番の書き方で corrections を引く


def catalog_fix(cat):
    """ランキングの models.csv（import_csv.py）と同じく、genre.json の catalog_csv の corrections（登録データの明らかな誤記の訂正）を当て、
    exclude_models のうち数字のない型番（実在しない冷蔵庫「TEST」・照明「AAA」）を除く関数を返す（ほかの exclude_models は、
    検索に合わない・便座単体ではないなどランキングに載せない理由で、登録された機種の集計からは外さない）。
    fix(型番, 消費電力量, サイズの文字列) → (消費電力量, サイズの文字列)。除く型番は None"""
    p = GENRES / (cat.get("genre") or cat["id"]) / "genre.json"
    cc = json.loads(p.read_text(encoding="utf-8")).get("catalog_csv", {}) if p.exists() else {}
    corr, rev = cc.get("corrections", {}), {v: k for k, v in cc.get("fields", {}).items()}
    excl = {m for m in cc.get("exclude_models", ()) if not re.search(r"\d", m)}

    def fix(model, kwh, size):
        key = re.sub(r"\s+", "", unicodedata.normalize("NFKC", model).translate(DASHES)).upper()
        if key in excl:
            return None
        c = corr.get(key, {})
        if "hours" not in cat and c.get(rev.get(cat["kwh"])) is not None:
            kwh = c[rev[cat["kwh"]]]
        if c.get(rev.get(cat["size"])) is not None:
            size = str(c[rev[cat["size"]]])
        return kwh, size
    return fix


def collect(cat):
    path = CSV_DIR / f"{cat['file']}.csv"
    text = path.read_bytes().decode("cp932", errors="replace")
    # 区分の追加条件（where）に使う列（例：照明の明るさ）
    cc = Genre(GENRES / cat["genre"])["catalog_csv"] if cat.get("genre") and not cat.get("classes") else {}
    fields = {**cc.get("fields", {}), **cc.get("fill_fields", {})}
    wheres = class_fields(genre_classes(cat["genre"])) if fields else set()
    maps = cc.get("value_map", {}) if fields else {}  # 文字列の値で分ける条件（寒冷地用など）
    fix = catalog_fix(cat)
    seen = {}
    for row in csv.DictReader(io.StringIO(text)):
        if jdate(row.get("本サイト掲載日")) < SINCE:
            continue
        if any(row.get(col) != v for col, v in cat.get("where", {}).items()):
            continue
        model = re.sub(r"\s+", "", unicodedata.normalize("NFKC", row.get("機種名(型番)", ""))).upper()
        kwh = num(row.get(cat["kwh"]))
        if not model or kwh is None or kwh <= 0:
            continue
        if "hours" in cat:
            kwh = round(kwh * cat["hours"] / 1000, 1)
        size = row.get(cat["size"], "").strip()
        fixed = fix(row.get("機種名(型番)", ""), kwh, size)
        if fixed is None:
            continue
        kwh, size = fixed
        seen[(row.get("メーカーまたはブランド", ""), model)] = (kwh, size, {f: maps[f].get(row.get(fields[f])) if f in maps else numstr(row.get(fields[f]))
                                                                      for f in wheres})  # 同じ型番（色・販路違い）は1件に
    got = time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime))
    return list(seen.values()), got


def collect_models(cat):
    """メーカー公式の仕様表から作った models.csv（1回の消費電力量×年間の使用回数）"""
    g = Genre(GENRES / cat["genre"])
    uses = g["usage"]["default_uses"]
    cat["kwh_note"] = cat["kwh_note"].format(uses=uses)
    cat["assumed"] = f"年{uses}回の使用"
    return [(round(m["annual_kwh"], 1), str(m[g["class_field"]]), m) for m in load_models(g)], None


def main():
    out = {"since": SINCE, "categories": []}
    for cat in CATEGORIES:
        rows, got = (collect_models if cat.get("source") == "models" else collect)(cat)
        if not rows:
            print(f"[{cat['id']}] データなし")
            continue
        classes = cat.get("classes") or genre_classes(cat["genre"])
        breakdown = []
        for c in classes:
            if "value" in c:
                vals = [k for k, s, x in rows if s == c["value"] and in_where(c, x.get)]
            else:
                vals = [k for k, s, x in rows
                        if in_class(c, num(s), x.get) and in_where(c, x.get)]
            if vals:
                breakdown.append({"label": c["label"], "id": c.get("id"), **stats(vals)})
        entry = {k: cat[k] for k in ("id", "name", "number", "kwh_note", "source", "assumed") if k in cat}
        entry.update({"genre": cat.get("genre"), "downloaded": got, **stats([k for k, *_ in rows]),
                      "classes": breakdown})
        out["categories"].append(entry)
        print(f"[{cat['id']}] {len(rows)} 機種 中央値 {entry['median']} kWh/年")
    out["categories"].sort(key=lambda c: -c["median"])
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"→ {OUT}")


if __name__ == "__main__":
    main()
