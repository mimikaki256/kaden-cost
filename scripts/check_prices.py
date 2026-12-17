"""保存済みの価格履歴の商品名・店名を、今の照合ルール（genre.json の search）で調べ直す。
除外語などを足したあとに、過去に拾った誤りを探して消すためのもの。APIは使わない。

  python scripts/check_prices.py          … 今のルールなら採用しない記録を一覧表示
  python scripts/check_prices.py --fix    … その記録を履歴から削除

相場外れの判定（outlier_ratio）は、保存していないほかの候補が要るため対象外。商品名のない古い記録も対象外。
"""
import argparse
import sys

from common import list_genres, load_history, load_models, save_history
from fetch_prices import pick_for_genre

NAME_MAX = 120  # fetch_prices.py が保存する商品名の長さ


def accepted(entry, m, genre):
    name = entry.get("name")
    if not name:
        return True
    if len(name) >= NAME_MAX:  # 途中で切れて型番が消えていることがある
        name += " " + m["model"]
    hit = {"name": name, "price": entry["price"], "url": entry.get("url"), "seller": {"name": entry.get("shop")}}
    return pick_for_genre([hit], m, genre) is not None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix", action="store_true", help="採用しない記録を履歴から削除する")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    for g in list_genres():
        total = bad = 0
        for m in load_models(g):
            hist = load_history(m["slug"], g.prices_dir)
            keep = [e for e in hist if accepted(e, m, g)]
            total += len(hist)
            bad += len(hist) - len(keep)
            for e in hist:
                if e not in keep:
                    print(f"  {m['model']}: {e['date']} {e['price']:,}円 {e['name'][:100]}")
            if args.fix and len(keep) < len(hist):
                save_history(m["slug"], keep, g.prices_dir)
        print(f"[{g.id}] {total} 件中 {bad} 件が今のルールに合わない" + ("（削除した）" if args.fix and bad else ""))


if __name__ == "__main__":
    main()
