"""【冷蔵庫用】省エネ性能カタログの表から書き起こしたテキストを genres/reizouko/models.csv に変換する。
（他のジャンルはカタログの列が違うので、ジャンルごとに別の取り込みスクリプトを作る）

入力形式（1行1機種、| 区切り）:
  メーカー | 型番（愛称が前に付いていてもよい。最後の語を型番として使う） | 定格内容積L | 年間消費電力量kWh | 多段階評価点
  または「メーカー 型番 | 容量 | kWh | 評価点」（メーカーと型番が空白区切り）
  6列目に出典を書くと、その行の checked_on になる（カタログ未収録の新機種を added.txt に足すとき用）。
  評価点が分からないときは「-」と書く（サイトの計算には使っていない）

  python scripts/import_catalog.py genres/reizouko/catalog/*.txt --checked "省エネ性能カタログ2025年版"
"""
import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

from common import GENRES

MAKER_ALIAS = {"INTAC": "インタックSPS"}


def parse_line(line):
    parts = [p.strip() for p in line.split("|")]
    source = ""
    if len(parts) == 6:
        source = parts.pop()
    if len(parts) == 5:
        maker, name, cap, kwh, stars = parts
    elif len(parts) == 4:
        head, cap, kwh, stars = parts
        maker, _, name = head.partition(" ")
    else:
        raise ValueError("列数が合わない")
    model = name.split()[-1]
    return {
        "maker": MAKER_ALIAS.get(maker, maker),
        "model": model,
        "capacity_l": int(cap),
        "annual_kwh": int(kwh),
        "stars": None if stars in ("", "-") else float(stars),
        "source": source,
    }


COLOR = re.compile(r"(\([A-Z0-9]{1,3}\)|-[A-Z]{1,2})$")


def base_model(model):
    """色コード（末尾の「(XK)」や「-W」）を除いた型番"""
    return COLOR.sub("", model)


# ハイフンなしで色コードが付く型番（例: maxzen JR121HM01GR / JR121HM01WH、ハイセンス HR-D140KB / KW、ニトリ NF350LJ1BE / DGY）
NOHYPHEN_COLOR = re.compile(r"^(.*\d)([A-Z]{2,3})$")


def merge_nohyphen_colors(out):
    """末尾の英字2文字だけが違い、メーカー・容量・消費電力量が同じ型番が2つ以上あれば1機種にまとめる。
    1つしかないものは色コードか型番の一部か区別できないのでそのまま残す"""
    groups = defaultdict(list)
    rest = []
    for r in out:
        m = NOHYPHEN_COLOR.match(r["model"])
        if m and r["variants"] == r["model"]:
            groups[(r["maker"], m.group(1), r["capacity_l"], r["annual_kwh"])].append(r)
        else:
            rest.append(r)
    for (maker, base, _, _), rs in groups.items():
        if len(rs) >= 2:
            rest.append(dict(rs[0], model=base, variants=" ".join(sorted(x["model"] for x in rs))))
        else:
            rest.extend(rs)
    return rest


def validate(r):
    errs = []
    if not 30 <= r["capacity_l"] <= 900:
        errs.append("容量が範囲外")
    if not 50 <= r["annual_kwh"] <= 700:
        errs.append("消費電力量が範囲外")
    if r["stars"] is not None and not 1.0 <= r["stars"] <= 5.0:
        errs.append("評価点が範囲外")
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--checked", default="")
    ap.add_argument("--out", default=str(GENRES / "reizouko" / "models.csv"))
    a = ap.parse_args()

    rows, problems = defaultdict(list), []
    for f in a.files:
        for n, line in enumerate(Path(f).read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip() or line.startswith("#"):
                continue
            try:
                r = parse_line(line)
            except Exception as e:
                problems.append(f"{f}:{n} 読めない行（{e}）: {line}")
                continue
            errs = validate(r)
            if errs:
                problems.append(f"{f}:{n} {'・'.join(errs)}: {line}")
                continue
            rows[r["model"]].append(r)

    clean = []
    for model, rs in rows.items():
        uniq = {(r["capacity_l"], r["annual_kwh"], r["stars"]) for r in rs}
        if len(uniq) > 1:
            problems.append(f"{model}: 同じ型番で値が食い違うため除外 {sorted(uniq)}")
            continue
        clean.append(rs[0])

    # 色違い（基本型番が同じで性能も同じ）は1機種にまとめる
    groups = defaultdict(list)
    for r in clean:
        groups[base_model(r["model"])].append(r)
    out = []
    for base, rs in groups.items():
        if len({(r["capacity_l"], r["annual_kwh"]) for r in rs}) == 1:
            r = dict(rs[0], model=base, variants=" ".join(sorted(x["model"] for x in rs)))
            out.append(r)
        else:  # 色で性能が違う場合は色コード付きのまま別機種として残す
            out.extend(dict(x, variants=x["model"]) for x in rs)
    out = merge_nohyphen_colors(out)
    out.sort(key=lambda r: (r["capacity_l"], r["maker"], r["model"]))

    # 手で確認した出典（checked_on）は、再取り込みで消さずに引き継ぐ
    kept = {}
    if Path(a.out).exists():
        with open(a.out, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("checked_on") and row["checked_on"] != a.checked:
                    kept[row["model"]] = row["checked_on"]

    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["maker", "model", "capacity_l", "annual_kwh", "stars", "doors", "checked_on", "variants"])
        for r in out:
            w.writerow([r["maker"], r["model"], r["capacity_l"], r["annual_kwh"], "" if r["stars"] is None else r["stars"], "",
                        kept.get(r["model"]) or r["source"] or a.checked, r["variants"]])

    print(f"{len(out)} 機種を書き出し → {a.out}")
    if problems:
        print(f"要確認 {len(problems)} 件:", file=sys.stderr)
        for p in problems:
            print("  " + p, file=sys.stderr)


if __name__ == "__main__":
    main()
