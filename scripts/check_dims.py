"""models.csv の size 列（メーカー公式で確かめて手で書いた本体の寸法）の書きまちがいを探す。APIは使わず、何も書き換えない。

  python scripts/check_dims.py

見るもの：
- 置き場所の絞り込み・幅で選ぶページと同じ読み方（build_site.py の size_mm）で、幅・奥行・高さが読めるか
- ジャンルごとのふつうの範囲（RANGES。エアコンは室内機と室外機）から外れていないか
- 冷蔵庫・冷凍庫は、定格内容積と外形の体積の比（ふつうは0.28〜0.75。小型の冷凍庫は断熱材の分だけ小さい）
- テレビは、幅が奥行・高さより大きいか（縦横の取り違え）
- 同じメーカーで同じ寸法なのに、区分の数値が12%を超えて違う機種（別の機種の行を写した疑い）。
  洗濯機・エアコン・除湿機は、容量違いで同じ外形の機種が多いので出さない

メーカーは「高さ×幅×奥行」の順で書くことが多い。出てきたものは公式の仕様表で1件ずつ確かめる
（2026-12-24 に全件を見て、範囲外の機種はどれも公式どおり＝小型の食洗機・横長の除湿機など）。
"""
import collections
import csv
import json
import re
import sys

from common import ROOT
from build_site import size_mm

# (幅, 奥行, 高さ) の mm の下限・上限。外れても誤りとは限らない（目で確かめる目安）
RANGES = {
    "aircon": ((600, 1100), (180, 420), (240, 380)),
    "dehumidifier": ((150, 450), (120, 350), (300, 750)),
    "dishwasher": ((250, 650), (250, 550), (300, 700)),
    "ecocute": ((400, 1300), (300, 850), (1200, 2300)),  # 貯湯ユニット
    "gasstove": ((500, 700), (300, 500), (60, 250)),
    "microwave": ((380, 560), (280, 500), (230, 420)),
    "rice": ((200, 340), (240, 420), (180, 300)),  # タイガー JPV の1升は奥行406mm（公式の仕様表）
    "washer": ((450, 750), (450, 800), (800, 1200)),
}
OUTDOOR = ((600, 1000), (220, 420), (420, 1400))  # エアコンの室外機
HEATPUMP = ((600, 1000), (250, 420), (500, 900))  # エコキュートのヒートポンプユニット
SAME_SIZE_OK = {"washer", "aircon", "dehumidifier"}
# 公式の仕様表で確かめて、範囲の外でも正しかった機種（2026-12-24）。同じ外形の色違い・販路違いも
CHECKED = {"F-YEX90D", "F-YHVX90", "F-YZVX60", "F-YZX60B", "CD-S6326", "CD-S6325", "NP-TML1", "NP-TMLK1",
           "ADW-GM3", "ADW-GM2", "JW-T45SA"}


def out_of(dims, rng):
    return [f"{n}{v:g}" for n, v, (lo, hi) in zip(("幅", "奥行", "高さ"), dims, rng) if v is not None and not lo <= v <= hi]


def main():
    found = 0
    for gdir in sorted((ROOT / "genres").iterdir()):
        path = gdir / "models.csv"
        if not path.exists():
            continue
        g = json.loads((gdir / "genre.json").read_text(encoding="utf-8"))
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
        if not rows or "size" not in rows[0]:
            continue
        gid, cf = gdir.name, g.get("class_field")
        same = collections.defaultdict(list)
        for r in rows:
            s = r.get("size", "")
            if not s:
                continue
            msg = []
            d = size_mm(s)
            if not d:
                if gid != "tv":  # テレビ（LG の一部）はスタンド込みの奥行がなく読めないことがある。置き場所の絞り込みのないジャンル
                    msg.append("幅・奥行が読めない")
            else:
                w, dp, h = d
                if gid in RANGES:
                    msg += out_of(d, RANGES[gid])
                if gid == "aircon":
                    m = re.search(r"室外機は(幅.*)", s)
                    od = size_mm(m[1]) if m else None
                    msg += ["室外機の寸法が読めない"] if not od else ["室外機" + x for x in out_of(od, OUTDOOR)]
                if gid == "ecocute":
                    m = re.search(r"ヒートポンプユニットは(幅.*)", s)
                    od = size_mm(m[1]) if m else None
                    msg += ["ヒートポンプの寸法が読めない"] if not od else ["ヒートポンプ" + x for x in out_of(od, HEATPUMP)]
                if gid in ("reizouko", "freezer") and h:
                    try:
                        cap = float(r.get("capacity_l") or r.get(cf) or 0)
                    except ValueError:
                        cap = 0
                    if cap and not 0.28 <= cap / (w * dp * h / 1e6) <= 0.75:
                        msg.append(f"容積の比{cap / (w * dp * h / 1e6):.2f}")
                if gid == "tv" and (dp > w or (h and h > w)):
                    msg.append("幅より奥行・高さが大きい")
                same[(r["maker"], s.split("（")[0])].append(r)
            if msg and r["model"] not in CHECKED:
                found += 1
                print(f"{gid}\t{r['model']}\t{r.get(cf, '')}\t{s}\t{'・'.join(msg)}")
        if gid in SAME_SIZE_OK:
            continue
        for (maker, s), v in same.items():
            if all(r["model"] in CHECKED for r in v):
                continue
            try:
                vals = sorted({float(r[cf]) for r in v if r.get(cf)})
            except ValueError:
                vals = sorted({r[cf] for r in v})
                if len(vals) > 1:
                    found += 1
                    print(f"{gid}\t同じ寸法で区分が違う\t{maker} {s}\t{[(r['model'], r[cf]) for r in v][:6]}")
                continue
            if len(vals) > 1 and vals[0] and vals[-1] / vals[0] > 1.12:
                found += 1
                print(f"{gid}\t同じ寸法で大きさが違う\t{maker} {s}\t{[(r['model'], r[cf]) for r in v][:6]}")
    print(f"確かめる行：{found}", file=sys.stderr)


if __name__ == "__main__":
    main()
