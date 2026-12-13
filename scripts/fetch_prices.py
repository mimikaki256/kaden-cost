"""Yahoo!ショッピング商品検索API(v3)で各機種の最安値を取得し、価格履歴に追記する。

使い方:
  python scripts/fetch_prices.py                     … 全ジャンル・全機種
  python scripts/fetch_prices.py --genre reizouko    … 指定したジャンルだけ
  python scripts/fetch_prices.py --limit 5           … 各ジャンルの先頭5機種だけ（お試し）
  python scripts/fetch_prices.py --model NR-B16C3 GR-V41GK … 指定した型番だけ
  --dry-run を付けると価格履歴を保存せず、APIの応答の要点を表示する

環境変数（ローカルでは .env に書いてもよい）:
  YAHOO_APPID      … Yahoo!デベロッパーネットワークのClient ID（必須）
  VC_AFFILIATE_ID  … バリューコマースのアフィリエイトID（任意。入れると商品URLがアフィリエイトリンクになる）
"""
import argparse
import datetime as dt
import os
import re
import sys
import time
import unicodedata

import requests

from common import list_genres, load_dotenv, load_history, load_models, normalize, save_history

API = "https://shopping.yahooapis.jp/ShoppingWebService/V3/itemSearch"
JST = dt.timezone(dt.timedelta(hours=9))
INTERVAL = 1.2  # APIの上限は1秒1リクエスト


def search(params, retries=5):
    for i in range(retries):
        r = requests.get(API, params=params, timeout=20)
        if r.status_code == 429:  # 利用制限 → 10, 20, 40, 80秒と待って再試行
            wait = 10 * 2 ** i
            print(f"  [429] {wait}秒待って再試行")
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("429が続いたため中断")


def model_pattern(model):
    """型番の文字の間に区切り（-・空白など）が入っていても一致し、
    前後に英数字が続く別型番（例: F41C と F41CX）や、数字の枝番が付く部品（例: R-VW57V-003）は除外する正規表現"""
    chars = normalize(model)
    sep = r"[\s\-‐－_/・()（）]?"
    # 後ろに「-003」のような数字の枝番が続くものは部品の品番なので除外（色コードは英字）
    return re.compile(r"(?<![A-Z0-9])" + sep.join(re.escape(c) for c in chars) + r"(?![A-Z0-9])(?![\-‐－_]\d)")


def pick_cheapest(hits, model, exclude_words, accessory_words=(), accessory_price_max=0, min_price=1,
                  exclude_shops=(), outlier_ratio=0, outlier_min_count=3):
    """型番が一致する新品・在庫ありの商品から最安を選ぶ。
    exclude_words … 含むと常に除外（中古など）
    accessory_words … 含み、かつ accessory_price_max 円未満なら付属品とみなして除外
                      （本体の商品名にも「ガラス棚」などが入るため、価格で区別する）
    min_price … これ未満は付属品・誤登録とみなして除外
    exclude_shops … 店名に含むと除外（リサイクルショップなど中古品の店）
    outlier_ratio … 候補が outlier_min_count 件以上あるとき、候補の価格の中央値×この比率
                    より安いものは除外（専門外の店の誤登録・相場から外れた最安対策。0で無効）"""
    models = [model] if isinstance(model, str) else list(model)  # 色違いの型番も並べて渡せる
    pats = [model_pattern(x) for x in models]
    ok = []
    for h in hits:
        name = unicodedata.normalize("NFKC", h.get("name", ""))
        if not any(p.search(name.upper()) for p in pats):
            continue  # 型番が商品名に含まれないものは除外（別機種対策）
        if any(w in name for w in exclude_words):
            continue
        if not h.get("inStock", True):
            continue
        if h.get("condition") == "used":
            continue
        shop = (h.get("seller") or {}).get("name") or ""
        if any(w in shop for w in exclude_shops):
            continue
        price = h.get("price")
        if not isinstance(price, int) or price < min_price:
            continue
        if price < accessory_price_max and any(w in name for w in accessory_words):
            continue
        ok.append(h)
    if outlier_ratio and len(ok) >= outlier_min_count:
        prices = sorted(h["price"] for h in ok)
        n = len(prices)
        median = prices[n // 2] if n % 2 else (prices[n // 2 - 1] + prices[n // 2]) / 2
        ok = [h for h in ok if h["price"] >= median * outlier_ratio]
    return min(ok, key=lambda h: h["price"]) if ok else None


def min_price_for(m, genre):
    """その機種で「これより安いのはおかしい」価格。min_price と、
    容量など1単位あたりの下限（冷蔵庫なら1Lあたり100円）×容量 の大きいほう"""
    s = genre["search"]
    floor = s.get("min_price", 1)
    per = s.get("min_price_per_class_unit")
    size = m.get(genre["class_field"])
    if per and size:
        floor = max(floor, int(per * size))
    return floor


def model_names(m):
    """照合に使う型番：基本型番と、variants 列の色違いの型番
    （ハイフンなしで色コードが付く型番は基本型番だけでは一致しないため）"""
    names = [m["model"]]
    for v in (m.get("variants") or "").split():
        if v not in names:
            names.append(v)
    return names


def pick_for_genre(hits, m, genre):
    """genre.json の search 設定で pick_cheapest を呼ぶ"""
    s = genre["search"]
    return pick_cheapest(hits, model_names(m), s.get("exclude_words", []), s.get("accessory_words", []),
                         s.get("accessory_price_max", 0), min_price_for(m, genre), s.get("exclude_shops", []),
                         s.get("outlier_ratio", 0), s.get("outlier_min_count", 3))


def fetch_genre(genre, appid, aff, args, today):
    s = genre["search"]
    models = load_models(genre)
    if args.model:
        want = {normalize(x) for x in args.model}
        models = [m for m in models if normalize(m["model"]) in want]
    if args.limit:
        models = models[: args.limit]
    found = 0
    for m in models:
        params = {
            "appid": appid,
            "query": m["model"],
            "in_stock": "true",
            "condition": "new",
            "sort": "+price",
            "results": 50,
            # 安い順だと部品・付属品が上位を埋めて本体が圏外になるため、下限価格を付ける
            "price_from": s.get("price_from", 15000),
            "image_size": 300,
        }
        if aff:
            params.update({"affiliate_type": "vc", "affiliate_id": aff})
        try:
            data = search(params)
        except Exception as e:  # 1機種の失敗で全体を止めない
            print(f"[error] {m['model']}: {e}")
            time.sleep(INTERVAL)
            continue

        hits = data.get("hits", [])
        if args.dry_run:
            print(f"--- {m['model']}: totalResultsAvailable={data.get('totalResultsAvailable')} 取得{len(hits)}件")
            for h in hits[:5]:
                print(f"    {h.get('price')}円 {h.get('name', '')[:60]}")
                print(f"      url={h.get('url', '')[:120]}")
        best = pick_for_genre(hits, m, genre)
        history = [h for h in load_history(m["slug"], genre.prices_dir) if h["date"] != today]
        if best:
            found += 1
            history.append({
                "date": today,
                "price": best["price"],
                "name": best.get("name", "")[:120],  # 何を拾ったか後で確かめるため
                "url": best.get("url"),
                "shop": (best.get("seller") or {}).get("name"),
                "image": (best.get("exImage") or {}).get("url") or (best.get("image") or {}).get("medium"),
                "review_rate": (best.get("review") or {}).get("rate"),
                "review_count": (best.get("review") or {}).get("count"),
            })
            print(f"[ok] {m['model']}: {best['price']:,}円")
        else:
            print(f"[none] {m['model']}: 該当なし")
        history = history[-genre.get("price_history_days", 365):]
        if not args.dry_run:
            save_history(m["slug"], history, genre.prices_dir)
        time.sleep(INTERVAL)
    print(f"完了[{genre.id}]: {found}/{len(models)} 機種の価格を取得")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--genre", nargs="+", help="ジャンル（genres/ のフォルダ名）。省略で全ジャンル")
    ap.add_argument("--limit", type=int, help="各ジャンルの先頭からこの数の機種だけ取得")
    ap.add_argument("--model", nargs="+", help="指定した型番だけ取得")
    ap.add_argument("--dry-run", action="store_true", help="保存せず応答の要点を表示")
    ap.add_argument("--genres", help="ジャンルのフォルダの親（省略時 genres/）。下書きの確認用：--genres drafts --dry-run")
    args = ap.parse_args()

    load_dotenv()
    appid = os.environ.get("YAHOO_APPID")
    if not appid:
        sys.exit("YAHOO_APPID が未設定です")
    aff = os.environ.get("VC_AFFILIATE_ID")
    today = dt.datetime.now(JST).date().isoformat()
    genres = list_genres(args.genres, only=args.genre)
    if not genres:
        sys.exit("ジャンルが見つかりません")
    for g in genres:
        fetch_genre(g, appid, aff, args, today)


if __name__ == "__main__":
    main()
