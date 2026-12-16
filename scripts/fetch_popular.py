"""Yahoo!ショッピングの「高評価トレンドランキング」API から、収録機種のうち人気のものを調べて genres/<ジャンル>/popular.json に保存する。

使い方:
  python scripts/fetch_popular.py                  … 全ジャンル（1ジャンル2リクエスト）
  python scripts/fetch_popular.py --genre aircon   … 指定したジャンルだけ
  --dry-run を付けると保存せず、上位を表示する

- このAPIの順位は「注文した人の数や、ユーザーからのレビュー評価などの複数の指数を組み合わせ」たもの（公式ドキュメント）
- Amazon の売れ筋は自動で読み取らない（アソシエイトの規約）、価格.com の売れ筋は使わない（利用規約が営利目的の利用と転載を禁止。2026-12-16 確認）
- カテゴリは genre.json の popular_category（Yahoo!ショッピングのカテゴリID）。ないジャンルは何もしない
- 商品名と型番の照合・除外は価格取得と同じルール（fetch_prices.pick_for_genre）
- 取得に失敗したジャンルは前回の popular.json を残す（古くなったら build_site.py が表示しない）
環境変数 YAHOO_APPID は fetch_prices.py と同じ。
"""
import argparse
import datetime as dt
import json
import os
import sys
import time

from common import list_genres, load_dotenv, load_models, normalize
from fetch_prices import INTERVAL, JST, model_names, pick_for_genre, search

API = "https://shopping.yahooapis.jp/ShoppingWebService/V1/highRatingTrendRanking"
PAGES = 2  # 100件ずつ何ページ見るか
PER_PAGE = 100


def match_item(item, keyed, genre):
    """ランキングの1商品が、収録機種のどれかを返す（なければ None）。
    複数の型番に一致するときは、いちばん長く一致した型番の機種にする（HR-D16F と HR-D16FB など）"""
    info = item["item_information"]
    name = normalize(info.get("name", ""))
    hit = {"name": info.get("name", ""), "price": info.get("bargain_price") or info.get("regular_price"),
           "inStock": True, "condition": "new", "seller": item.get("seller")}
    best = None
    for m, keys in keyed:
        n = max((len(k) for k in keys if k in name), default=0)
        if n and (best is None or n > best[0]) and pick_for_genre([hit], m, genre):
            best = (n, m)
    return best[1] if best else None


def popular_items(rows, models, genre):
    """ランキングの商品の並びから、収録機種を人気順に（同じ機種は最初の順位だけ）取り出す"""
    keyed = [(m, [normalize(x) for x in model_names(m)]) for m in models]
    out, seen = [], set()
    for row in rows:
        m = match_item(row, keyed, genre)
        if m and m["slug"] not in seen:
            seen.add(m["slug"])
            out.append({"slug": m["slug"], "rank": row["rank"], "name": row["item_information"]["name"][:120]})
    return out


def fetch_rows(appid, genre):
    rows, date = [], None
    for page in range(PAGES):
        data = search({"appid": appid, "genre_category_id": genre["popular_category"], "limit": PER_PAGE,
                       "offset": page * PER_PAGE + 1,
                       # 部品・付属品が上位に入るため、価格取得と同じ下限で絞る
                       "price_from": genre["search"].get("price_from", 5000)}, api=API)["high_rating_trend_ranking"]
        rows += data.get("ranking_data") or []
        date = (data.get("meta") or {}).get("last_modified") or date
        time.sleep(INTERVAL)
    return rows, date


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--genre", nargs="+")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(line_buffering=True)
    load_dotenv()
    appid = os.environ.get("YAHOO_APPID")
    if not appid:
        sys.exit("YAHOO_APPID が未設定です")
    today = dt.datetime.now(JST).date().isoformat()
    for g in list_genres(only=args.genre):
        if not g.get("popular_category"):
            continue
        try:
            rows, date = fetch_rows(appid, g)
        except Exception as e:  # 人気順が取れなくても、価格の取得とビルドは続ける
            print(f"[error] 人気順 {g.id}: {type(e).__name__}")
            time.sleep(INTERVAL)
            continue
        models = {m["slug"]: m for m in load_models(g)}
        items = popular_items(rows, list(models.values()), g)
        print(f"[popular] {g.id}: {len(rows)}商品のうち収録機種 {len(items)}")
        if args.dry_run:
            for x in items[:8]:
                m = models[x["slug"]]
                print(f"    {x['rank']}位 {m['maker']} {m['model']} | {x['name'][:60]}")
        elif items:
            g.popular_json.write_text(json.dumps({"fetched": today, "ranking_date": date or today, "items": items},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
