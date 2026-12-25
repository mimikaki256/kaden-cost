"""「今の家電の電気代を型番で調べる」のデータを作る（出力: data/kata.json、コミットする）。

省エネ型製品情報サイトの一括CSV（catalog_csv/、git 対象外）に載っている全機種（古い掲載分も含む）の
型番・年間消費電力量・大きさ・掲載年を、買い替えの計算欄（static/swap.js）と同じ家電について集める。
区分への振り分けと円への換算はビルド時に行う（build_site.py の kata_data）。CSV を取り直したら実行し直す。

  python scripts/make_kata.py

一括CSVは、どのファイルも目標年度が1つだけ（＝今の機種と同じ測り方の値だけ）なので、そのまま今の機種と比べられる。
ランキングの models.csv（import_csv.py）と同じく、genre.json の catalog_csv の corrections（明らかな誤記の訂正）を当て、
同じ型番で年間消費電力量か大きさが食い違う登録は載せない。exclude_models は、数字のない型番（実在しない「TEST」）だけを使う
（ほかの型番は、ランキングに載せない理由＝便器の部品・検索に合わない周波数違いの型番などが、今の機種を調べる用途には当たらないため）。
"""
import csv
import io
import json
import re
import time
import unicodedata

from common import ROOT, list_genres
from make_cost_ranking import CATEGORIES, CSV_DIR, jdate, num, numstr

OUT = ROOT / "data" / "kata.json"
# 買い替えの計算欄（swap_data）と同じ、年間消費電力量で比べる家電
IDS = ("reizouko", "aircon", "tv", "freezer", "rice", "microwave", "toilet")
TARGET = "省エネラベリング制度・目標年度"
COLOR = re.compile(r"(-[A-Z]{1,2}|\([A-Z]{1,2}\))$")
DASHES = str.maketrans({c: "-" for c in "ー‐−–—"})  # import_csv.py と同じ型番の書き方で corrections・exclude_models を引く


def main():
    out = {"genres": {}}
    genres = {g.id: g for g in list_genres()}
    for cat in CATEGORIES:
        if cat["id"] not in IDS:
            continue
        cc = genres[cat["id"]].get("catalog_csv", {}) if cat["id"] in genres else {}
        fields = {v: k for k, v in cc.get("fields", {}).items()}  # CSV の列名 → models.csv の列名
        corr = cc.get("corrections", {})
        fake = {m for m in cc.get("exclude_models", ()) if not re.search(r"\d", m)}
        path = CSV_DIR / f"{cat['file']}.csv"
        rows = list(csv.DictReader(io.StringIO(path.read_bytes().decode("cp932", errors="replace"))))
        targets = {r[TARGET] for r in rows}
        if len(targets) != 1:
            raise SystemExit(f"[{cat['id']}] 目標年度が混ざっている（測定方法が違う可能性）: {targets}")
        seen, vals = {}, {}
        for r in rows:
            kwh = num(r[cat["kwh"]])
            model = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", r["機種名(型番)"])).strip()
            maker = r["メーカーまたはブランド"].strip()
            size = numstr(r[cat["size"]])
            ikey = re.sub(r"\s+", "", model.translate(DASHES)).upper()
            if ikey in fake:
                continue  # 登録データにある実在しない型番（冷蔵庫「TEST」）
            fix = corr.get(ikey, {})
            if "model" in fix:
                model = fix["model"]
            if fields.get(cat["kwh"]) in fix:
                kwh = fix[fields[cat["kwh"]]]
            if fields.get(cat["size"]) in fix and fix[fields[cat["size"]]] is not None:
                size = float(fix[fields[cat["size"]]])
            if not kwh or kwh <= 0 or not model or not maker:
                continue
            d = jdate(r["本サイト掲載日"])
            key = (maker, re.sub(r"[\s\-‐_/・()]", "", model).upper())
            vals.setdefault(key, set()).add((kwh, size))
            if key in seen and (seen[key][4] or "") >= (d[:4] or ""):
                continue  # 同じ型番は新しい掲載の値を使う
            i = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v  # noqa: E731
            seen[key] = [maker, model, i(kwh), i(size), d[:4]]
        bad = [k for k, v in vals.items() if len(v) > 1]
        for k in bad:
            del seen[k]
        if bad:
            print(f"[{cat['id']}] 値が食い違う型番を除外: {', '.join(seen_k[1] for seen_k in bad)}")
        # 色違い（型番の後ろの「-W」「(N)」など英字1〜2文字だけ違い、値も同じ機種）は1行にまとめ、末尾の記号を6番目に残す
        groups = {}
        for x in seen.values():
            m = COLOR.search(x[1])
            base = x[1][:m.start()] if m else x[1]
            groups.setdefault((x[0], base, x[2], x[3]), []).append((x, x[1][len(base):]))
        ms = []
        for (mk, base, _, _), xs in groups.items():
            if len(xs) == 1:
                ms.append(xs[0][0])
            else:
                ms.append([mk, base, *xs[0][0][2:4], max(x[4] for x, _ in xs), " ".join(sorted(sf for _, sf in xs))])
        ms.sort(key=lambda x: (x[0], x[1]))
        mks = sorted({x[0] for x in ms})
        out["genres"][cat["id"]] = {
            "target": targets.pop(),
            "downloaded": time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime)),
            "makers": mks,
            "models": [[mks.index(x[0]), *x[1:]] for x in ms]}
        print(f"[{cat['id']}] {len(ms)}機種")
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"→ {OUT}（{OUT.stat().st_size // 1024}KB）")


if __name__ == "__main__":
    main()
