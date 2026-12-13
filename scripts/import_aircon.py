"""【エアコン用】省エネ型製品情報サイト（seihinjyoho.go.jp）の検索結果の表から models.csv を作る。

入力：検索結果の表をタブ区切りで保存したテキスト（1行1機種、先頭のチェック欄は除く23列）
  メーカー / 製品愛称 / 型番 / 多段階評価点（「22231 3.6」＝ラベル番号と評価点）/ 省エネ性マーク /
  省エネ基準達成率 / APF / 年間目安電気代 / 寒冷地仕様 / 電源電圧 / 冷房能力kW / 冷房消費電力W /
  冷房期間消費電力量 / 暖房標準能力kW / 暖房消費電力W / 暖房期間消費電力量 / 暖房低温能力kW /
  期間消費電力量（冷房＋暖房） / 備考 / 掲載日 / 更新日 / JANコード / 管理番号
  検索URL：https://seihinjyoho.go.jp/search.html?cat=エアコン&ty=2027&q=メーカー名
  （ブラウザで開くとJSで表が出る。1回40件まで）

型番の末尾の色コード（-W など）は外して基本型番にし、元の型番は variants 列に残す。
同じ基本型番で数値が食い違う行は採用しない（警告を出す）。

  python scripts/import_aircon.py drafts/aircon/catalog/*.tsv --out drafts/aircon/models.csv
"""
import argparse
import csv
import re
import sys
import unicodedata
from pathlib import Path

FIELDS = ["maker", "model", "cool_kw", "heat_kw", "voltage", "annual_kwh", "cool_kwh", "heat_kwh",
          "apf", "stars", "cold_region", "nickname", "listed_on", "checked_on", "variants"]
MAKER_ALIAS = {"ダイキン工業": "ダイキン", "ＡＱＵＡ": "AQUA"}
# 末尾の色コード：-W、-T、-WH、(W) など（英字1〜2文字）
COLOR_RE = re.compile(r"(?:-[A-Z]{1,2}|\([A-Z]{1,2}\))$")


def num(s):
    s = (s or "").replace(",", "").strip()
    return float(s) if s else None


def fmt(v):
    if v is None:
        return ""
    return str(int(v)) if float(v).is_integer() else f"{v:g}"


def parse_date(s):
    m = re.match(r"(\d{4})年(\d{1,2})月(\d{1,2})日", s or "")
    return f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}" if m else ""


def base_model(model):
    return COLOR_RE.sub("", model)


def parse_row(cols, checked):
    cols = [unicodedata.normalize("NFKC", c).strip() for c in cols]
    if len(cols) == 24 and cols[0] == "":  # 先頭のチェック欄が残っている
        cols = cols[1:]
    if len(cols) < 18:
        raise ValueError(f"列が足りない（{len(cols)}列）")
    stars = cols[3].split()[-1] if cols[3] else ""
    row = {
        "maker": MAKER_ALIAS.get(cols[0], cols[0]),
        "nickname": cols[1],
        "model": cols[2].replace(" ", ""),
        "stars": fmt(num(stars)),
        "apf": fmt(num(cols[6])),
        "cold_region": "寒冷地仕様" if cols[8] else "",
        "voltage": fmt(num(cols[9])),
        "cool_kw": fmt(num(cols[10])),
        "cool_kwh": fmt(num(cols[12])),
        "heat_kw": fmt(num(cols[13])),
        "heat_kwh": fmt(num(cols[15])),
        "annual_kwh": fmt(num(cols[17])),
        "listed_on": parse_date(cols[19]) if len(cols) > 19 else "",
    }
    if not row["model"] or not row["annual_kwh"] or not row["cool_kw"]:
        raise ValueError("型番・期間消費電力量・冷房能力のどれかが空")
    c, h, t = num(row["cool_kwh"]), num(row["heat_kwh"]), num(row["annual_kwh"])
    if c is not None and h is not None and abs(c + h - t) > 1:
        raise ValueError(f"冷房{c}+暖房{h}≠合計{t}")
    row["checked_on"] = checked
    return row


VALUE_KEYS = ["cool_kw", "heat_kw", "voltage", "annual_kwh", "cool_kwh", "heat_kwh", "apf", "cold_region"]


def merge(rows):
    """色コード違いを基本型番にまとめる。数値が食い違う型番は除外"""
    groups = {}
    for r in rows:
        groups.setdefault((r["maker"], base_model(r["model"])), []).append(r)
    out, bad = [], []
    for (maker, base), rs in groups.items():
        vals = {tuple(r[k] for k in VALUE_KEYS) for r in rs}
        if len(vals) > 1:
            bad.append(base)
            continue
        r = dict(rs[0])
        r["model"] = base
        names = sorted({x["model"] for x in rs if x["model"] != base})
        r["variants"] = " ".join(names)
        out.append(r)
    return out, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default="drafts/aircon/models.csv")
    ap.add_argument("--checked", default="", help="checked_on に書く出典（省略時は「<今日> 省エネ型製品情報サイトで確認」）")
    args = ap.parse_args()
    import datetime as dt
    checked = args.checked or f"{dt.date.today().isoformat()} 省エネ型製品情報サイトで確認"
    rows, errors = [], 0
    for f in args.files:
        for i, line in enumerate(Path(f).read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            try:
                rows.append(parse_row(line.split("\t"), checked))
            except ValueError as e:
                errors += 1
                print(f"[skip] {f}:{i} {e}", file=sys.stderr)
    models, bad = merge(rows)
    for b in bad:
        print(f"[skip] {b}: 色違いで数値が食い違うため除外", file=sys.stderr)
    models.sort(key=lambda r: (float(r["cool_kw"]), r["maker"], r["model"]))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(models)
    print(f"{len(rows)}行 → {len(models)}機種を {out} に書き出し（読めない行 {errors}、食い違い {len(bad)}）")


if __name__ == "__main__":
    main()
