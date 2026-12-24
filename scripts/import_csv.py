"""省エネ型製品情報サイトの「登録データ一括ダウンロード」CSV から genres/<ジャンル>/models.csv を作る（全ジャンル共通）。

どの列を使うかは genre.json の "catalog_csv" に書く:
  "catalog_csv": {
    "number": 38,                      … ダウンロード画面の製品番号（csvdl.html のラジオボタンの値）
    "listed_since": "2024-07-01",      … この日以降にサイトに掲載された機種だけ（古い機種は売られていないため）
    "older_models": ["NR-FZ120D", ...], … 任意。掲載日が listed_since より前でも載せる機種（今も売れているもの。popular_missing.py が調べて足す）
    "corrections": {"型番": {"capacity_l": 670}},  … 任意。登録データの明らかな誤記を直す値（null は空欄。型番は色コード付きの登録どおりに書く。根拠は CLAUDE.md に書く）
  "exclude_models": ["TEST"],  … 任意。登録データにあるが載せない型番（実在しないもの、便座単体ではない便器の部品など）
    "where": {"列名": ["値", ...]},     … 任意。列の値で絞る
    "exclude_pattern": "2個|\\dP\\b",   … 任意。「型番 愛称」がこの正規表現に当たる行は載せない（電球の2個セットの型番など）
    "fields": {"annual_kwh": "期間消費電力量(kWh)", "cool_kw": "冷房・能力(kW)", ...},
    "annual_kwh_from_watts": {"watts": "watt", "hours": 2000}   … 任意。年間消費電力量の列がないとき W×時間 で作る
    "value_map": {"cold_region": {"-": "一般地用", "○": "寒冷地用"}}   … 任意。文字列の列の値を読みやすい言葉に置き換える（null は空欄）
    "query_column": true               … 任意。型番の途中の空白を残した検索用の列 query を作る（OHM の電球「LDA4L-G AG58」など）
    "include_pattern": "^(RT|PA-)"     … 任意。型番がこの正規表現に当たる行だけ載せる（ガステーブル：卓上の型番の頭文字だけ。ビルトインを除く）
    "combine": {"grill": {"columns": ["列A", "列B"], "map": {"○|○": "値"}, "default": "そのほか"}}
                                       … 任意。複数の列の値を「|」でつないだ文字列から1つの値を作る（ガステーブルのグリルの区分）
    "csv_name": "gasstove_cook"        … 任意。catalog_csv/ のファイル名（省略時はジャンルの id）
    "color_groups": {"JPV-X100": ["JPV-X100KO", "JPV-X100WO"]}  … 任意。末尾の色コードが決まった形でない色違い・左右の開き違い
                                       （タイガーの KO・WO、COMFEE の RCU105BL1JP・WH1JP など）を、メーカー公式か登録データの愛称で
                                       確かめた組だけ1機種（型番はキーの名前）にまとめる。値が1つでも違えばまとめない
    "merge_colors": false              … 任意。型番の末尾の「-W」などを色違いとみなしてまとめるのをやめる（エコキュートの -BS は耐塩害、-K は寒冷地用）
    "add_new_only": true               … 任意。今の models.csv は書き換えず、未収録の機種だけ末尾に足す（冷蔵庫：カタログ書き起こしを残すため）
  }
メーカー・型番・愛称・多段階評価点・掲載日は共通の列から取る。

  python scripts/import_csv.py --genre aircon --download   … CSVを取り直して取り込む
  python scripts/import_csv.py --genre aircon              … catalog_csv/aircon.csv から取り込む

CSV は catalog_csv/（git 対象外）に保存する。同じ型番で値が食い違う行は除外し、色違い（-W、(W)、末尾の英字2〜3文字）は
性能が同じなら1機種にまとめる（variants 列に元の型番）。手で確認した checked_on は再取り込みでも引き継ぐ。
"""
import argparse
import csv
import io
import re
import sys
import time
import unicodedata
from collections import defaultdict
from pathlib import Path

import requests

from common import ROOT, list_genres

CSV_DIR = ROOT / "catalog_csv"
URL = "https://seihinjyoho.go.jp/neo-catalog/data?t=publist&number={}"
SOURCE = "省エネ型製品情報サイト 登録データ"

COMMON = {"maker": "メーカーまたはブランド", "model": "機種名(型番)", "nickname": "製品愛称",
          "stars": "多段階評価点", "listed_on": "本サイト掲載日", "flag": "代表機種識別フラグ"}

COLOR = re.compile(r"(\([A-Z0-9]{1,3}\)|-[A-Z]{1,2})$")
NOHYPHEN_COLOR = re.compile(r"^(.*\d)([A-Z]{2,3})$")
# ハイフンなしでまとめてよい色コード（エアコンの AAS/ARS のような販路・シリーズ記号はまとめない）
COLOR_CODES = {"WH", "WT", "BK", "KB", "KW", "GR", "GY", "DGY", "LGY", "BE", "BR", "SV", "RD", "BL", "NV", "PK",
               "PW", "GD", "CR", "TW", "BW", "DG", "LG", "GM"}  # GM＝maxzen のガンメタリック（商品名で確認。2026-12-24）


DASHES = str.maketrans({c: "-" for c in "ー‐−–—"})  # 型番の中の長音記号などをハイフンに


def download(genre):
    cfg = genre["catalog_csv"]
    CSV_DIR.mkdir(exist_ok=True)
    r = requests.get(URL.format(cfg["number"]), timeout=120)
    r.raise_for_status()
    if "csv" not in r.headers.get("Content-Type", ""):
        sys.exit(f"CSV ではない応答です: {r.headers.get('Content-Type')}")
    path = CSV_DIR / f"{cfg.get('csv_name', genre.id)}.csv"
    path.write_bytes(r.content)
    print(f"ダウンロード → {path}（{len(r.content):,} バイト）")
    time.sleep(1)
    return path


def jdate(s):
    """「2026年12月14日」→「2026-12-14」"""
    m = re.match(r"(\d{4})年(\d{1,2})月(\d{1,2})日", s or "")
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else ""


def to_num(s, typ):
    s = (s or "").replace(",", "").strip()
    if s in ("", "-", "－"):
        return None
    try:
        v = float(s)
    except ValueError:
        return s if typ == "str" else None
    return int(v) if typ == "int" else round(v, 2)


def field_keys(cfg):
    """models.csv に書く機種ごとの値の列（fields と combine）"""
    return list(cfg["fields"]) + list(cfg.get("combine", {}))


def read_rows(genre, path, all_dates=False):
    cfg = genre["catalog_csv"]
    types = {s["key"]: s.get("type", "float") for s in genre["specs"]}
    text = Path(path).read_bytes().decode("cp932", errors="replace")
    since = "" if all_dates else cfg.get("listed_since", "")
    where = cfg.get("where", {})
    conv = cfg.get("annual_kwh_from_watts")
    out, skipped = [], 0
    for row in csv.DictReader(io.StringIO(text)):
        if any(row.get(col, "") not in vals for col, vals in where.items()):
            continue
        if cfg.get("exclude_pattern") and re.search(cfg["exclude_pattern"], unicodedata.normalize(
                "NFKC", f"{row[COMMON['model']].strip()} {row.get(COMMON['nickname'], '')}")):
            continue
        if cfg.get("include_pattern") and not re.search(cfg["include_pattern"], row[COMMON["model"]].strip()):
            continue
        listed = jdate(row.get(COMMON["listed_on"]))
        r = {"maker": row[COMMON["maker"]].strip(), "model": re.sub(r"\s+", "", unicodedata.normalize("NFKC", row[COMMON["model"]]).translate(DASHES)).upper(),
             "nickname": row.get(COMMON["nickname"], "").replace("　", " ").strip(),
             "stars": to_num(row.get(COMMON["stars"]), "float"), "listed_on": listed}
        if cfg.get("query_column"):  # 空白を詰めた「LDA4L-GAG58」では検索に出ないので、空白入りの型番も残す
            r["query"] = " ".join(unicodedata.normalize("NFKC", row[COMMON["model"]]).translate(DASHES).upper().split())
        for key, col in cfg["fields"].items():
            r[key] = to_num(row.get(col), types.get(key, "float"))
            names = cfg.get("value_map", {}).get(key)
            if names:  # 「-」も意味のある値（一般地用など）なので、もとの文字列で置き換える
                r[key] = names.get((row.get(col) or "").strip(), r[key])
        for key, cb in cfg.get("combine", {}).items():
            raw = "|".join((row.get(col) or "").strip() for col in cb["columns"])
            r[key] = cb["map"].get(raw, cb.get("default"))
        if conv:  # 年間消費電力量の列がないジャンル（照明）：消費電力(W)×年間の使用時間
            w = r.get(conv["watts"])
            r["annual_kwh"] = round(w * conv["hours"] / 1000, 1) if isinstance(w, (int, float)) else None
        r.update(cfg.get("corrections", {}).get(r["model"], {}))
        if r["model"] in cfg.get("exclude_models", ()):  # 登録データにある、実在しない型番（「TEST」など）
            continue
        if not r["model"] or r["annual_kwh"] is None or r[genre["class_field"]] is None:
            continue
        out.append(r)
    # 派生機種（左開き・色違いなど）は掲載日が空のことがある（冷蔵庫 GR-A41GXHL）。同じメーカーで値がすべて同じ
    # 掲載日のある行（代表機種）の掲載日を使う。見つからなければ、これまでどおり掲載日なしとして扱う
    vals = lambda r: (r["maker"],) + tuple(r.get(k) for k in field_keys(cfg))
    dated = {}
    for r in out:
        if r["listed_on"]:
            dated[vals(r)] = max(dated.get(vals(r), ""), r["listed_on"])
    for r in out:
        if not r["listed_on"]:
            r["listed_on"] = dated.get(vals(r))
    kept = [r for r in out if not since or (r["listed_on"] and r["listed_on"] >= since)]
    return kept, skipped + len(out) - len(kept)


def drop_old_conflicts(genre, path, rows):
    """listed_since より前の掲載分に、同じ型番で大きさ・年間消費電力量が違う登録がある機種を除く。
    （例：IRSN-23A-S は2020年掲載が326kWh、2024年掲載が295kWh で、どちらの商品が売られているか区別できない）"""
    cfg = genre["catalog_csv"]
    if not cfg.get("listed_since"):
        return rows, []
    everything, _ = read_rows(genre, path, all_dates=True)
    values = defaultdict(set)
    for r in everything:
        values[r["model"]].add((r[genre["class_field"]], r["annual_kwh"]))
    kept = [r for r in rows if len(values[r["model"]]) == 1]
    dropped = sorted({r["model"] for r in rows if len(values[r["model"]]) > 1})
    return kept, [f"{m}: 同じ型番で値が食い違うため除外（古い掲載分を含む）" for m in dropped]


def build_models(genre, rows):
    keys = field_keys(genre["catalog_csv"])
    problems = []
    by_model = defaultdict(list)
    for r in rows:
        by_model[r["model"]].append(r)
    clean = []
    for model, rs in by_model.items():
        uniq = {tuple(r[k] for k in keys) for r in rs}
        if len(uniq) > 1:
            problems.append(f"{model}: 同じ型番で値が食い違うため除外")
            continue
        clean.append(dict(max(rs, key=lambda r: r["listed_on"]), variants=model))

    if not genre["catalog_csv"].get("merge_colors", True):
        clean = color_groups(genre, clean, keys)
        return sorted(clean, key=lambda r: (r[genre["class_field"]], r["maker"], r["model"])), problems

    def merge(groups):
        out = []
        for _, rs in groups.items():
            if len(rs) >= 2 and len({tuple(r[k] for k in keys) for r in rs}) == 1:
                out.append(dict(rs[0], model=rs[0]["_base"],
                                variants=" ".join(sorted(v for r in rs for v in r["variants"].split()))))
            else:
                out.extend(rs)
        return out

    # 「-W」「(W)」の色コード：1つだけでもまとめる（冷蔵庫の取り込みと同じ扱い）
    groups = defaultdict(list)
    for r in clean:
        base = COLOR.sub("", r["model"])
        r["_base"] = base
        groups[(r["maker"], base)].append(r)
    step1 = []
    for _, rs in groups.items():
        if len({tuple(r[k] for k in keys) for r in rs}) == 1:
            step1.append(dict(rs[0], model=rs[0]["_base"],
                              variants=" ".join(sorted(v for r in rs for v in r["variants"].split()))))
        else:
            step1.extend(rs)
    # ハイフンなしの色コード：2つ以上あって性能が同じときだけまとめる
    groups, rest = defaultdict(list), []
    for r in step1:
        m = NOHYPHEN_COLOR.match(r["model"])
        # 「JM17MD01BK-F」のように「-F」などを除いてまとめた行も、ハイフンなしの色違いとまとめる（2026-12-25）。
        # 枝番が別の機種を表すジャンル（search.strict_suffix。照明の LE-Y13DG-W と LG-W は光の色が違う）では前のまま
        loose = not (genre.get("search") or {}).get("strict_suffix")
        if m and (r["variants"] == r["model"] or loose and all(COLOR.sub("", v) == r["model"] for v in r["variants"].split())) \
                and m.group(2) in COLOR_CODES:
            r["_base"] = m.group(1)
            groups[(r["maker"], m.group(1))].append(r)
        else:
            rest.append(r)
    out = color_groups(genre, rest + merge(groups), keys)
    out.sort(key=lambda r: (r[genre["class_field"]], r["maker"], r["model"]))
    return out, problems


def color_groups(genre, rows, keys):
    """genre.json の catalog_csv.color_groups に書いた組（確かめた色違い・左右の開き違い）を1機種にまとめる。
    組の型番を含む行が2つ以上あり、値がすべて同じときだけ（2026-12-25）"""
    out = list(rows)
    for base, names in (genre["catalog_csv"].get("color_groups") or {}).items():
        names = set(names)
        rs = [r for r in out if names & {r["model"], *r["variants"].split()}]
        if len(rs) < 2 or len({tuple(r[k] for k in keys) for r in rs}) != 1:
            continue
        merged = dict(min(rs, key=lambda r: r["model"]), model=base,
                      variants=" ".join(sorted({v for r in rs for v in r["variants"].split()})),
                      nickname="／".join(dict.fromkeys(r.get("nickname") for r in sorted(rs, key=lambda r: r["model"]) if r.get("nickname"))))
        out = [r for r in out if all(r is not x for x in rs)] + [merged]
    return out


def older_models(genre, path, models, only=None):
    """掲載日が listed_since より前の機種のうち、models に入っていないもの。
    only（型番の集まり）を渡すとその機種だけ返す。値が食い違う型番は build_models が除く"""
    rows, _ = read_rows(genre, path, all_dates=True)
    every, _ = build_models(genre, rows)
    known = {v for m in models for v in [m["model"]] + m["variants"].split()}
    out = [m for m in every if not known & {m["model"], *m["variants"].split()}]
    # 色違いをまとめた行（型番が変わる）は、色違いの型番のどれかが only にあれば返す
    return out if only is None else [m for m in out if set(only) & {m["model"], *m["variants"].split()}]


def color_key(model):
    """色コード（-W、(W)、_GY、ハイフンなしの WH など）を除いた型番（大文字・小文字の違いは無視。ICNh5123＝ICNH5123）"""
    m = COLOR.sub("", model.upper())
    m = re.sub(r"_[A-Z]{1,3}$", "", m)
    nh = NOHYPHEN_COLOR.match(m)
    return nh.group(1) if nh and nh.group(2) in COLOR_CODES else m


def add_new(genre, models, checked):
    """今の models.csv を残し、未収録の機種だけ末尾に足す。
    型番・色違いの型番の色コードを除いたものが一致すれば収録済み。末尾に L が付くだけ（左開き）で性能が同じなら
    元の機種の variants に足す。メーカー名は全角・大文字小文字の違いを今の表記にそろえる"""
    with open(genre.models_csv, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames
        rows = list(reader)
    n_old = len(rows)
    makers = {r["maker"].lower(): r["maker"] for r in rows}
    perf = [k for k in field_keys(genre["catalog_csv"]) if k != "doors"]

    def same(r, o):
        try:
            return all(float(r[k]) == float(o[k]) for k in perf)
        except (TypeError, ValueError, KeyError):
            return False

    known = {}

    def register(row):
        for m in [row["model"]] + (row.get("variants") or "").split():
            known.setdefault(color_key(m), row)

    for row in rows:
        register(row)
    added, lefts, colors = 0, 0, 0
    for r in models:
        names = [r["model"]] + r["variants"].split()
        if r["model"].count("(") != r["model"].count(")"):  # 「AQR-46N2LW)」のような登録の誤記
            print(f"   {r['model']}: 型番の括弧が対応しないため除外")
            continue
        keys = {color_key(n) for n in names}
        keys |= {n.upper()[:-len(c)] for n in names for c in COLOR_CODES if n.upper().endswith(c)}  # NR-179DRBK → NR-179DR
        if keys & known.keys():
            # 色違いの型番（maxzen JR415ML01GM と WH など）で性能が同じなら、収録済みの機種の variants に足す（別の機種として並ばないように）
            base = next(known[k] for k in keys if k in known)
            have = {base["model"], *(base.get("variants") or "").split()}
            nohyphen = lambda n: (m := NOHYPHEN_COLOR.match(n)) and m.group(2) in COLOR_CODES  # 「-W」「(W)」は照合が拾うので足さない
            new = [n for n in names if n not in have and nohyphen(n) and color_key(n) == color_key(base["model"])]
            if new and same(r, base):
                base["variants"] = " ".join(dict.fromkeys((base.get("variants") or base["model"]).split() + new))
                colors += 1
            continue
        base = known.get(color_key(r["model"][:-1])) if r["model"].endswith("L") else None
        if base is not None and same(r, base):
            base["variants"] = " ".join(dict.fromkeys((base.get("variants") or base["model"]).split() + r["variants"].split()))
            register(base)
            lefts += 1
            continue
        mk = unicodedata.normalize("NFKC", r["maker"])
        fmt = lambda v: "" if v is None else str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)
        row = {c: fmt(r.get(c)) for c in cols}
        row.update(maker=makers.get(mk.lower(), mk), checked_on=checked)
        rows.append(row)
        register(row)
        added += 1
    with open(genre.models_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"[{genre.id}] 未収録の {added} 機種を追加、左開きなど {lefts}・色違い {colors} 機種を既存の variants に追加"
          f"（既存 {n_old} 機種、CSV から {len(models)} 機種）→ {genre.models_csv}")


def same_value(a, b):
    """数値なら数値として、文字列の区分（便座の「瞬間式」、照明の「～8畳」）なら文字列として比べる"""
    try:
        return float(a) == float(b)
    except (TypeError, ValueError):
        return str(a or "") == str(b or "")


MANUAL_COLUMNS = ["size", "door_type", "pressure", "dimmer", "cavity", "bath"]  # 一括CSVにない、メーカー公式で確かめて手で書く列（取り込み直しても消さない）


def keep_order(cols, old_cols):
    """列が前と同じなら前の並びのまま書く（取り込み直しただけで、値は同じでもファイル全体が差分にならないように）"""
    return list(old_cols) if old_cols and set(old_cols) == set(cols) and len(old_cols) == len(cols) else cols


def fill_specs(genre, path, old_cols=None):
    """genre.json の catalog_csv の fill_fields（列名→CSV の列）を、今の models.csv の全機種に書く（冷蔵庫の自動製氷など）。
    型番か色違いの型番が CSV にあり、大きさと年間消費電力量が同じ登録だけを使う。登録どうしで値が違う項目は空欄にする。
    old_cols：取り込み直す前の列の並び（同じ列なら、その並びで書く）"""
    cfg = genre["catalog_csv"]
    fill = cfg["fill_fields"]
    full = {**genre.cfg, "catalog_csv": {**cfg, "fields": {**cfg["fields"], **fill}}}
    exact, loose = defaultdict(list), defaultdict(list)
    for r in read_rows(full, path, all_dates=True)[0]:
        exact[r["model"]].append(r)
        loose[color_key(r["model"])].append(r)
    with open(genre.models_csv, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cols, rows = list(reader.fieldnames), list(reader)
    at = cols.index("checked_on")
    cols[at:at] = [k for k in list(fill) + (["nickname"] if cfg.get("fill_nickname") else []) if k not in cols]
    cols = keep_order(cols, old_cols or reader.fieldnames)
    fmt = lambda v: "" if v is None else str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)
    missing, split, changed = [], [], []
    for row in rows:
        names = list(dict.fromkeys(n.upper() for n in [row["model"]] + (row.get("variants") or "").split()))
        same = lambda rs: [r for r in rs if all(same_value(r[k], row[k]) for k in (genre["class_field"], "annual_kwh"))]
        hits = same([r for n in names for r in exact.get(n, [])]) \
            or same([r for k in dict.fromkeys(map(color_key, names)) for r in loose.get(k, [])])
        if not hits:
            missing.append(row["model"])
        for k in fill:
            vals = {fmt(r[k]) for r in hits} - {""}
            if len(vals) > 1:
                split.append(f"{row['model']} {k} {sorted(vals)}")
            v = vals.pop() if len(vals) == 1 else "" if vals or hits else row.get(k) or ""  # CSV にない機種だけ、手で書いた値を残す
            if row.get(k) and row[k] != v:
                changed.append(f"{row['model']} {k} {row[k]}→{v}")
            row[k] = v
        if cfg.get("fill_nickname") and hits:  # 愛称（シリーズ別のページの判定に使う）。登録どうしで違えば「／」でつなぐ
            row["nickname"] = "／".join(dict.fromkeys(r["nickname"] for r in hits if r["nickname"]))
        if row.get("doors") == "1" and row.get("french") == "あり":  # ドア1枚の観音開きは登録の誤記（COMFEE の小型機）
            row["french"] = ""
    with open(genre.models_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"[{genre.id}] 仕様 {'・'.join(fill)} を {len(rows) - len(missing)}/{len(rows)} 機種に記入")
    for label, xs in (("CSV になし", missing), ("登録どうしで違うため空欄", split), ("前の値から変更", changed)):
        if xs:
            print(f"   {label} {len(xs)}件: " + "、".join(xs[:40]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--genre", nargs="+", required=True)
    ap.add_argument("--download", action="store_true", help="CSV を省エネ型製品情報サイトから取り直す")
    ap.add_argument("--genres", help="ジャンルのフォルダの親（省略時 genres/）")
    a = ap.parse_args()
    for g in list_genres(a.genres, only=a.genre):
        if "catalog_csv" not in g.cfg:
            print(f"[{g.id}] genre.json に catalog_csv がないため飛ばします")
            continue
        path = download(g) if a.download else CSV_DIR / f"{g['catalog_csv'].get('csv_name', g.id)}.csv"
        if not path.exists():
            sys.exit(f"{path} がありません。--download を付けて実行してください")
        rows, skipped = read_rows(g, path)
        rows, old_problems = drop_old_conflicts(g, path, rows)
        models, problems = build_models(g, rows)
        problems = old_problems + problems
        wanted = set(g["catalog_csv"].get("older_models", []))
        if wanted:
            older = older_models(g, path, models, wanted)
            models = sorted(models + older, key=lambda r: (r[g["class_field"]], r["maker"], r["model"]))
            print(f"[{g.id}] 掲載日が古いが今も売れている {len(older)} 機種を追加（指定 {len(wanted)}）")
        got = time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime))
        if g["catalog_csv"].get("add_new_only") and g.models_csv.exists():
            add_new(g, models, f"{got} {SOURCE}")
            if g["catalog_csv"].get("fill_fields"):
                fill_specs(g, path)
            for p in problems[:20]:
                print("  ", p)
            continue
        kept, manual, old_cols = {}, {}, []
        if g.models_csv.exists():
            with open(g.models_csv, encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                old_cols = list(reader.fieldnames or [])
                for row in reader:
                    if "確認" in (row.get("checked_on") or "") and (SOURCE not in row["checked_on"]
                                                                    or any(row.get(c) for c in MANUAL_COLUMNS)):
                        kept[row["model"]] = row["checked_on"]  # 手で書いた列の出典も残す
                    for v in [row["model"]] + (row.get("variants") or "").split():  # 色違いをまとめて型番が変わっても残す
                        manual.setdefault(v, []).append(row)
        cols = ["maker", "model"] + field_keys(g["catalog_csv"]) + ["annual_kwh", "stars", "nickname", "listed_on",
                                                                                "checked_on", "variants"]
        if g["catalog_csv"].get("query_column"):
            cols.append("query")
        cols = list(dict.fromkeys(cols))
        # CSV にない、手で書いた列（メーカー公式で確かめた本体の大きさ size など）は、型番ごとに残す
        extra = [c for c in MANUAL_COLUMNS if c in old_cols and c not in cols]
        cols[cols.index("checked_on"):cols.index("checked_on")] = extra
        for r in models:
            # 取り込み直す前の行（型番か色違いの型番が同じもの）
            olds = list({id(x): x for v in [r["model"]] + r["variants"].split() for x in manual.get(v, [])}.values())
            for c in extra:
                r[c] = next((x.get(c) for x in olds if x.get(c)), "")
            if r["model"] not in kept:  # 確認の記録も、まとめる前の型番のものを使う（いちばん長いもの）
                notes = [kept[x["model"]] for x in olds if x["model"] in kept]
                if notes:
                    kept[r["model"]] = max(notes, key=len)
        cols = keep_order(cols, old_cols)
        with open(g.models_csv, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            for r in models:
                r["checked_on"] = kept.get(r["model"]) or f"{got} {SOURCE}"
                w.writerow(["" if r.get(c) is None else r.get(c) for c in cols])
        print(f"[{g.id}] {len(models)} 機種を書き出し（CSV {len(rows)} 行、掲載日が古く除外 {skipped} 行）→ {g.models_csv}")
        if g["catalog_csv"].get("fill_fields"):  # 色違いのまとめ方に影響させずに、仕様の列を足す
            fill_specs(g, path, old_cols)
        for p in problems[:20]:
            print("  ", p)
        if len(problems) > 20:
            print(f"   …ほか {len(problems) - 20} 件")


if __name__ == "__main__":
    main()
