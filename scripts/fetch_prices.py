"""Yahoo!ショッピング商品検索API(v3)で各機種の最安値を取得し、価格履歴に追記する。

使い方:
  python scripts/fetch_prices.py                     … 全ジャンル・全機種
  python scripts/fetch_prices.py --genre reizouko    … 指定したジャンルだけ
  python scripts/fetch_prices.py --limit 5           … 各ジャンルの先頭5機種だけ（お試し）
  python scripts/fetch_prices.py --model NR-B16C3 GR-V41GK … 指定した型番だけ
  --dry-run を付けると価格履歴を保存せず、APIの応答の要点を表示する
  --popular を付けると、人気機種（popular.json）のうち今日の価格がないものだけ調べる
  --all を付けると、価格が取れていない機種も毎日調べる（ふだんは週1回。下の ROTATE_DAYS）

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
import zlib
from urllib.parse import unquote

import requests

from common import list_genres, listing_key, load_dotenv, load_history, load_models, load_popular, normalize, popular_slugs, save_history
from photos import choose_photo, is_official
from price_report import load_runs, write_report

API = "https://shopping.yahooapis.jp/ShoppingWebService/V3/itemSearch"
JST = dt.timezone(dt.timedelta(hours=9))
INTERVAL = 2.0  # 公式の上限は1秒1リクエストだが、1.2秒間隔では約30件ごとに429になり60秒待っていた（2026-12-14 のログ）
MAX_MINUTES = 300  # これを過ぎたら残りの機種をやめて終える（GitHub Actions は6時間で打ち切られ、取得済みの価格も保存されないため）
RECENT_DAYS = 14  # この日数以内に価格が取れた機種は毎日調べる
ROTATE_DAYS = 7  # それ以外（販売終了など）は、この日数に1回だけ調べる（機種ごとに曜日をずらす）
MAX_CHECKS = 3300  # 1回に調べる機種の目安（12-20 は1機種約4.7秒）。超えそうなら、最近価格が取れた機種を1日おき・2日おきにする（下の due_today の thin）
# 2026-12-18 は3,738機種で223分（429の待ちを含む）。当番が一巡すると約5,000〜6,400機種になり MAX_MINUTES を超える見込みのため
# 2026-12-19 は1機種約4.2秒（3,146機種で221分）。3,800機種で約266分。1日おきにしても超える日は、抜けた日の当番を次の回へ回す（main）
THIN_LATE = 3  # 間引き（thin）の日でも、最後の価格から「間引きの日数＋この日数」以上たった機種は調べる
CATCH_UP_DAYS = 2  # 定期取得が抜けた日の当番の機種を、次の回で一緒に調べるときの上限（当番の日数。多いと MAX_MINUTES に収まらない）
WAITS_429 = [60, 60, 120, 240, 240]  # 429 のときの待ち秒数（10〜40秒では解けず、約1分で解けることが多い）


LAST = {"response": float("-inf")}  # 直前に API の応答を受け取った時刻（time.monotonic）
# 429 … 実行中に429になった回数（docs/price-report.md に載せる）、retry・retry_ok … 人気順にない機種の再検索の数と、それで価格が取れた数（ログに出す）
COUNTS = {"429": 0, "retry": 0, "retry_ok": 0}
RETRY_MAX = 150  # 人気順にない機種の再検索は1回の取得でここまで（1機種2〜3秒なので長くて8分ほど）


def pause():
    """次の API まで待つ。直前の応答から INTERVAL 秒あける（写真選びなどにかかった時間は、待ち時間に含める）"""
    time.sleep(max(0, LAST["response"] + INTERVAL - time.monotonic()))


def search(params, retries=len(WAITS_429), api=API):
    for i in range(retries):
        try:
            r = requests.get(api, params=params, timeout=20)
        except requests.RequestException as e:  # 例外の文には Client ID 入りの URL が含まれるため、種類だけを伝える
            raise RuntimeError(f"通信エラー {type(e).__name__}") from None
        finally:  # 通信の失敗でも、次の API まで間をあける
            LAST["response"] = time.monotonic()
        if r.status_code == 429:  # 利用制限 → 待って再試行
            COUNTS["429"] += 1
            wait = WAITS_429[i]
            print(f"  [429] {wait}秒待って再試行")
            time.sleep(wait)
            continue
        if not r.ok:
            raise RuntimeError(f"HTTP {r.status_code}")  # raise_for_status の文にも URL が入るので使わない
        return r.json()
    raise RuntimeError("429が続いたため中断")


def model_pattern(model):
    """型番の文字の間に区切り（-・空白など）が入っていても一致し、
    前後に英数字が続く別型番（例: F41C と F41CX）や、数字の枝番が付く部品（例: R-VW57V-003）は除外する正規表現"""
    chars = normalize(model)
    sep = r"[\s\-‐－_/・()（）]?"
    # 後ろに「-003」のような数字の枝番が続くものは部品の品番なので除外（色コードは英字）
    # （ガステーブルの「-13A」「-12A13A」は都市ガス用の印なので枝番とみなさない）。
    # 「RTS-336-2FTS(SL)」のように括弧で終わる型番は、括弧の後ろに英数字が続く「…(SL)A」（後継機）を別型番とみなす
    tail = r"(?!\s*[)）][A-Z0-9])" if model.strip().endswith((")", "）")) else ""
    return re.compile(r"(?<![A-Z0-9])" + sep.join(re.escape(c) for c in chars) + r"(?![A-Z0-9])(?![\-‐－_](?!1[23]A)\d)" + tail)


# 型番の後ろに付く色コード（「-W」「(W)」「 W」「(W)/(C)」「/BN8」「#NW1」など）
_SUFFIX = r"\s*(?:[\-(/#]?\s*[A-Z]{1,3}[0-9]?\s*\)?)?(?:\s*/\s*\([A-Z]{1,3}[0-9]?\))*\s*"
# 「（旧型番）同等品」「（旧型番）の後継品」「後継品番:（新型番）」は、その型番ではない商品の説明。
# 「（型番） 後継品番:…」はその型番の商品なので、後ろに「番」や「:」が続くものは除く
_REF_AFTER = re.compile(_SUFFIX + r"(?:(?:の|と)?\s*(?:同等品|同等機種|相当品|兄弟機種|兄弟機|姉妹機種|姉妹機|後継品|後継機種|後継機|後継モデル)(?!番|種|\s*:)"
                        r"|の?\s*後継(?!品|機|モデル|型|\s*:)"
                        # 「（市販型番）ベースのオリジナルモデル」「（市販型番）をベースに仕様変更した」は量販店向けなどの別型番の説明
                        r"|を?\s*ベース(?:の|に|と)"
                        # 「OLS32WD20C …【OLS32WD20の流通違いモデル】」も別型番の説明
                        r"|の\s*流通違い"
                        # 「LGC31234 パナソニック シーリングライト … (LGC31134K 推奨)」は、旧型番の代わりにすすめる新型番の商品（2026-12-20）
                        r"|\s*推奨"
                        # 「NLEH1239E-LC-E4 … NLEH1239ELCE4(NLEH12002E-LC) に仕様変更・追加したオリジナルモデル」も、元になった型番の説明（2026-12-24）
                        r"|[)）]?\s*に\s*仕様\s*変更"
                        # 「【LDA7-G DCS5の追加電球】… LDA7-G DCT5」は、リモコン付きのセットに足す別型番の電球
                        r"|の\s*(?:追加|増設)(?:用|電球|ランプ)"
                        # 「※（新型番） の前機種」「（新型番）の旧型」は旧機種の商品の説明。「前モデル特価」はその機種自身のことなので「の」を必須にする
                        r"|の\s*(?:先代|前機種|前品番|前型番|旧機種|前モデル|旧モデル|旧型(?!番)))")
# 「【（新型番）】… (旧品番 （旧型番）)」は新機種の商品の説明。「（型番）… 相当品 （別の型番）」も、前に書かれた型番の商品の説明
_REF_BEFORE = re.compile(r"(?:後継(?:品番|品|機種|機|型番|モデル)?\s*:|旧(?:品番|型番|型式)\s*:?|相当品\s*:?)\s*$")

# 「便ふた 適応機種:（型番）、（型番）…」「（型番）用 リモコン」は交換部品の説明。「適応機種」より後ろの型番はすべて部品の対象とみなす。
# 「対応機種」は「Wi-Fi対応機種 （型番）」のように本体の説明にも使うため、前に言葉が続かないときだけ。
# 「【（型番）、（型番）】用リモコン」のように、型番が並んでから「用」が来るものも部品
_PART_BEFORE = re.compile(r"(?:適応|適合|適用)(?:機種|品番|型番)|(?<!\w)対応(?:機種|品番|型番)")
_PART_AFTER = re.compile(r"(?:-[A-Z0-9]{1,4})?" + _SUFFIX + r"(?:[、,・/]\s*[A-Z0-9\-]{5,}\s*)*[】≫》\])]?\s*(?:専用|用(?!途)|に?(?:適合|適応)|(?<=[A-Z0-9)])対応(?:\s|$))")


# だれでも新品として買えるとは限らない出品。個人は買えない「法人様限定販売」「事業者様限定」「個人宅不可」「支店引取限定」と、
# 届け先が一部の地域だけの「関東地域限定送付」（「地域限定送料無料」や、店の配送区分の「Aエリア限定配送」は除外しない）、
# 「京都市内限定販売」（2026-12-27。冷凍庫 JF254ML01WH。「市内限定送料無料」は除外しない）、
# アウトレットと同じ扱いにする開封品・箱の傷み・展示品・本体の「凹み品」「キズあり」、別の家電との「家電セット」。「個人宅配送可」「未開封」や、保証だけの「修理対応(法人限定)」は除外しない
_RESTRICTED = re.compile(r"(?<!対応\()法人様?(?:・店舗様?)?(?:(?:配送)?限定|のみ|専用|宛|届|直送|倉庫|または|又は"
                         # 「【法人様・西濃運輸支店引き取り】」も個人が受け取りにくい出品（2026-12-25。エアコン MSZ-KXV2225）
                         r"|[・/]\s*[^】\]\s]{0,8}(?:支店|営業所)\s*(?:引き?取り?|止め?))|(?:事業者|業者)様?(?:限定|のみ|専用|宛)"
                         r"|(?:支店|営業所|センター)(?:で(?:の)?)?(?:引き?取り?|止め?)(?:限定|のみ)"
                         r"|個人宅(?:様)?(?:へ|への|は)?\s*(?:の)?(?:配送|配達|お届け)?(?:は)?\s*(?:不可|NG|できません|出来ません)"
                         r"|家電\s*セット|(?<!未)開封(?:のみ|済|品)|外箱不良|箱難|箱悪|(?<!新品)未使用(?!品|時)|エリア\s*東京\s*23\s*区\s*限定|地域\s*限定\s*(?:送付|発送|出荷)|(?:関東|首都圏|1都3県)\s*限定(?!\s*(?:送料|設置|基本))|[都道府県]\s*(?:配送|発送|お届け|出荷)\s*限定|[都府県市区]内\s*限定(?!\s*(?:送料|設置|基本))|底板破損|破損(?:あり|有)|箱\s*(?:きず|キズ|傷|破損|破れ|やぶれ|潰れ|つぶれ|不良|痛み|傷み)|展示(?:モデル|機|処分)|(?:凹み|へこみ|ヘコミ|キズ|傷)(?:品|あり|有り?)"
                         # 「（在庫なし時後継品での出荷対応）」「ない場合は後継品にて対応」は、届くのが別の機種のことがある出品（2026-12-23。便座 CW-KA21）
                         r"|(?:在庫|品切れ?|欠品)\s*(?:なし|無し|切れ)?\s*(?:時|の場合|場合)は?\s*後継|(?:ない|無い)\s*場合は?\s*後継|後継(?:品|機種?|モデル)\s*(?:での|にて|で)\s*(?:出荷|発送|対応|お届け)"
                         # 「TCF4713R (現行品 TCF4714 でお届け)」は、届くのが別の型番（2026-12-25。便座 TCF4713R）
                         r"|(?:現行品|後継品|新品番|新型番|新型)\s*[:：]?\s*[A-Za-z0-9][A-Za-z0-9#\-/]*(?:\s*[(（][A-Za-z0-9]{1,3}[)）])?\s*(?:での|にて|で)\s*(?:お届け|出荷|発送)")


def is_restricted(name):
    """購入者が限られる出品や、開封品・外箱不良品などか（商品名は NFKC 済みのもの）"""
    return bool(_RESTRICTED.search(name))


def mentions_model(pattern, name):
    """商品名（NFKC・大文字）に、その商品自身の型番として一致する箇所があるか"""
    return any(not _REF_AFTER.match(name, m.end()) and not _REF_BEFORE.search(name[:m.start()])
               and not _PART_AFTER.match(name, m.end()) and not _PART_BEFORE.search(name[:m.start()])
               for m in pattern.finditer(name))


def is_part_listing(name, models):
    """「RZ-V100DM-002 RZ-V100DM 日立 炊飯器 クチクミ」のように、型番に3桁の枝番を付けた部品の品番を書いた商品か
    （name は NFKC・大文字）。型番だけも並べて書かれるので、型番の一致だけでは本体と区別できない"""
    return any(re.search(r"(?<![A-Z0-9])" + r"[\s\-]?".join(re.escape(c) for c in normalize(x)) + r"-\d{3}(?![A-Z0-9])", name)
               for x in models)


def lists_sibling(name, models):
    """「NW-VJ10 NW-VJ18」のように、大きさ違いの同じシリーズの型番をすぐ隣に並べた商品か（name は NFKC・大文字）。
    選択式の商品で、表示価格は安いほうの機種の値段のことが多いため、どちらの機種の価格にも使わない。
    「JRI-H100K JRI-H100TP JRI-H180K」のように3つ以上並ぶときも、並びの中に自分の型番と大きさ違いがあれば同じ扱い（2026-12-23）"""
    own = {normalize(x) for x in models}
    for x in models:
        prefix = re.match(r"[A-Z]{2,}(?:-[A-Z]+)?", unicodedata.normalize("NFKC", x).upper())
        if not prefix:
            continue
        tok = re.escape(prefix.group()) + r"-?\d[A-Z0-9\-]*"
        for run in re.finditer(rf"(?<![A-Z0-9]){tok}(?:[\s,、/・]+{tok})+", name):
            toks = [normalize(t) for t in re.findall(rf"(?<![A-Z0-9]){tok}", run.group())]
            if (len({re.search(r"\d+", t).group() for t in toks}) > 1
                    and any(t.startswith(o) for t in toks for o in own)):
                return True
    return False


def url_is_successor(url, models):
    """商品ページのURLが、型番の最後の数字を1つ進めた型番（翌年の後継機）になっているか。
    「MSZ-AXV3625(W) …[2026年モデル]」という商品名で URL が msz-axv3626-w.html の出品があり（2026-12-17）、
    どちらの機種の価格か分からないため使わない。URLに自分の型番もあれば対象外。短い型番は偶然の一致があるので見ない"""
    code = normalize(unquote(url or ""))
    own = [normalize(x) for x in models]
    if any(x in code for x in own):
        return False
    for x in own:
        num = re.search(r"\d+(?=\D*$)", x)
        if num and len(x) >= 7:
            nxt = str(int(num.group()) + 1).zfill(len(num.group()))
            if x[:num.start()] + nxt + x[num.end():] in code:
                return True
    return False


def lists_voltages(name):
    """「S365ATES 単100V S365ATEV 単200V」のように、電源の違う2機種を並べた選択式の商品か（name は NFKC・大文字）。
    どちらの機種の価格か分からないため使わない（2026-12-17）"""
    return all(re.search(rf"[A-Z0-9]{{6,}}\s*単相?\s*{v}V", name) for v in (100, 200))


# ソフマップの、商品番号が2000で始まる出品。商品名には「生産完了品」としか書かれないが、写真に「OUTLET アウトレット」と
# 入っている（2026-12-17 に保存済みの写真を目で確認：この番号の13件のうち12件に表示あり、ほかの番号の66件には表示なし）
_OUTLET_URL = re.compile(r"/y-sofmap/2000\d{9}\.html")


def mentions_maker(name, makers):
    """商品名にメーカー名があるか。英字のメーカー名は、ほかの単語の一部（SWISS の中の WIS など）を数えない"""
    up = name.upper()
    return any(re.search(r"(?<![A-Z])" + re.escape(x) + r"(?![A-Z])", up) if x.isascii() else x in up for x in makers)


# 商品名が「PANASONIC NP-TCR5-W」のように英字（またはカナ）のメーカー名だけのことがあるため、別の書き方も認める。
# ほかの物の名前にもなる語（TIGER・CORONA・アクア・MITSUBISHI など）は、無関係の商品に一致しやすいので入れない
MAKER_ALIASES = {
    "パナソニック": ("PANASONIC",), "東芝": ("TOSHIBA",), "日立": ("HITACHI",), "シャープ": ("SHARP",),
    "ダイキン工業": ("ダイキン", "DAIKIN"), "三菱電機": ("MITSUBISHI ELECTRIC",), "ハイセンス": ("HISENSE",),
    "HAIER": ("ハイアール",), "ハイアール": ("HAIER",), "アイリスオーヤマ": ("IRIS OHYAMA",), "ソニー": ("SONY",),
    "ZOJIRUSHI": ("象印",), "タイガー魔法瓶": ("タイガー",), "MAXZEN": ("マクスゼン",), "ツインバード": ("TWINBIRD",),
    "ドウシシャ": ("DOSHISHA",), "LIXIL": ("リクシル", "INAX"), "山善": ("YAMAZEN",),
}


def maker_names(m):
    """機種リストのメーカー名を照合用に分ける（「APEX、QUALL」→ APEX・QUALL）"""
    names = re.split(r"[、,/・]", unicodedata.normalize("NFKC", m.get("maker") or "").upper())
    names = [x.strip() for x in names if x.strip()]
    return names + [a for x in names for a in MAKER_ALIASES.get(x, ())]


def matching(hits, model, exclude_words, accessory_words=(), accessory_price_max=0, min_price=1,
                  exclude_shops=(), outlier_ratio=0, outlier_min_count=3, require_words=(), makers=(),
             body_pattern=None, known=None, recent_low=None):
    """型番が一致する新品・在庫ありの商品だけを返す。
    exclude_words … 含むと常に除外（中古など）
    accessory_words … 含み、かつ accessory_price_max 円未満なら付属品とみなして除外
                      （本体の商品名にも「ガラス棚」などが入るため、価格で区別する）
    min_price … これ未満は付属品・誤登録とみなして除外
    exclude_shops … 店名に含むと除外（リサイクルショップなど中古品の店）
    outlier_ratio … 候補が outlier_min_count 件以上あるとき、候補の価格の中央値×この比率
                    より安いものは除外（専門外の店の誤登録・相場から外れた最安対策。0で無効）。
                    ただし別の業者が近い価格で売っていれば残す（is_corroborated）
    require_words … 商品名に、このどれか（「冷蔵庫」など）か makers のどれかが必要
                    （「AF156」「60D」のような短い型番が、車の部品など無関係の商品に一致するため。空なら判定しない）
    body_pattern … 商品名がこの正規表現に当たれば本体とみなし、accessory_words では除外しない
                   （「電子レンジ 17L ターンテーブル」のように、本体の商品名にも付属品の言葉が入るジャンル用）
    known … これまで続けて最安値だった出品 {商品URL: 価格}（known_listings）。相場外れの判定で捨てない
    recent_low … 最近（RECENT_DAYS 日以内）に最安値として使ったいちばん安い価格（recent_low_price）。
                 これ以上の出品は、中央値×OUTLIER_FLOOR 以上なら相場外れとして捨てない"""
    models = [model] if isinstance(model, str) else list(model)  # 色違いの型番も並べて渡せる
    pats = [model_pattern(x) for x in models]
    ok = []
    for h in hits:
        name = unicodedata.normalize("NFKC", h.get("name", ""))
        if not any(mentions_model(p, name.upper()) for p in pats):
            continue  # 型番が商品名に含まれないものは除外（別機種対策）
        if any(w in name for w in exclude_words) or is_restricted(name):
            continue
        if (is_part_listing(name.upper(), models) or lists_sibling(name.upper(), models) or lists_voltages(name.upper())
                or url_is_successor(h.get("url"), models) or _OUTLET_URL.search(unquote(h.get("url") or ""))):
            continue
        if require_words and not (any(w.upper() in name.upper() for w in require_words) or mentions_maker(name, makers)):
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
        if (price < accessory_price_max and any(w in name for w in accessory_words)
                and not (body_pattern and re.search(body_pattern, name))):
            continue
        ok.append(h)
    # 同じ業者が複数の店に出している同じ商品（商品名も価格も同じ）は、相場の計算では1件と数える。
    # 重ねて数えると高いほうに偏り、正しい最安値を相場外れとして捨てるため。
    # 商品名が同じで価格だけ違う出品（同じ業者の2店で 614,612円と635,684円。CS-406DUX2、2026-12-19）も1件と数え、安いほうを使う
    by_name = {}
    for h in ok:
        by_name[h.get("name", "")] = min(h["price"], by_name.get(h.get("name", ""), h["price"]))
    prices = sorted(by_name.values())
    if outlier_ratio and len(prices) >= outlier_min_count:
        n = len(prices)
        median = prices[n // 2] if n % 2 else (prices[n // 2 - 1] + prices[n // 2]) / 2
        ok = [h for h in ok if h["price"] >= median * outlier_ratio
              or (h["price"] >= median * OUTLIER_FLOOR and (is_corroborated(h, ok) or is_known(h, known)
                                                             or (recent_low and h["price"] >= recent_low)))
              or (h["price"] >= median * OFFICIAL_FLOOR and is_maker_shop(h, makers))]
    return ok


# 相場より安くても、別の業者が近い価格で売っていれば誤登録ではないとみなす（DLBN821 の 20,950円・21,259円を
# 捨てて 29,980円を最安値にしていたため。2026-12-17）。中央値×OUTLIER_FLOOR 未満は、何件あっても認めない
OUTLIER_FLOOR = 0.5
OUTLIER_NEAR = 0.1
OFFICIAL_FLOOR = 1 / 3  # メーカー公式ショップの出品は、ここまで安くても認める（is_maker_shop）


def is_corroborated(h, hits):
    """h と近い価格（差が OUTLIER_NEAR 以内）の出品が、hits の中に別の店・別の商品名であるか。
    同じ業者が複数の店に出すと商品名が同じになるので、店と商品名の両方が違うものだけを数える"""
    def shop(x):
        return (x.get("seller") or {}).get("name") or ""
    return any(shop(o) and shop(h) and shop(o) != shop(h) and o.get("name") != h.get("name")
               and abs(o["price"] - h["price"]) <= OUTLIER_NEAR * max(o["price"], h["price"]) for o in hits)


def is_maker_shop(h, makers):
    """そのメーカーの公式ショップの出品か。在庫処分などでほかの店の半額以下のことがあるので、相場外れとして捨てない
    （アイリスプラザの RC-IF50 19,800円を捨てて、転売店の40,000円を最安値にしていたため。2026-12-21）"""
    shop = (h.get("seller") or {}).get("name") or ""
    return bool(shop) and any(is_official(shop, x) for x in makers)


def recent_low_price(history, today):
    """最近（RECENT_DAYS 日以内）に最安値として使ったいちばん安い価格。
    安い店が消えたあと、高い転売の出品が中央値を押し上げ、前より高いが妥当な出品を相場外れとして捨てていたため
    （JB-SS51A：17,279円の店が消え、29,220円を捨てて48,421円を最安値にしていた。2026-12-22）"""
    prices = [e["price"] for e in history if e.get("price")
              and 0 < (dt.date.fromisoformat(today) - dt.date.fromisoformat(e["date"])).days <= RECENT_DAYS]
    return min(prices) if prices else None


def known_listings(history, today):
    """最近（RECENT_DAYS 日以内）に2日以上、最安値として使った出品の {商品URL: いちばん安かった価格}"""
    seen = {}
    for e in history:
        age = (dt.date.fromisoformat(today) - dt.date.fromisoformat(e["date"])).days
        if e.get("url") and e.get("price") and 0 < age <= RECENT_DAYS:
            seen.setdefault(listing_key(e["url"]), []).append(e["price"])
    return {k: min(v) for k, v in seen.items() if len(v) >= 2}


def is_known(h, known):
    """これまで続けて最安値だった出品が、ほぼ同じ価格のまま残っているか。
    ほかの店の安い出品が消えて中央値が上がっただけで、同じ出品を相場外れとして捨てていたため
    （65Z770R の 179,060円→275,000円、AY-U28DG の 82,800円→116,750円。2026-12-21）"""
    prev = (known or {}).get(listing_key(h.get("url")))
    return bool(prev) and h["price"] >= prev * (1 - OUTLIER_NEAR)


def pick_cheapest(*args, **kw):
    """matching の条件に合う商品のうち、いちばん安いもの"""
    ok = matching(*args, **kw)
    return min(ok, key=lambda h: h["price"]) if ok else None


def search_for(m, genre):
    """その機種に使う検索設定。genre.json の search.small に当てはまる小型機は、下限価格などを差し替える
    （小型機は本体が安く、ジャンル共通の下限価格だと安い出品が検索から外れるため）"""
    s = genre["search"]
    small = s.get("small")
    size = m.get(small["field"]) if small else None
    return dict(s, **small["search"]) if size is not None and size <= small["max"] else s


def min_price_for(m, genre):
    """その機種で「これより安いのはおかしい」価格。min_price と、
    容量など1単位あたりの下限（冷蔵庫なら1Lあたり100円）×容量 の大きいほう"""
    s = search_for(m, genre)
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


def query_names(m, genre):
    """検索する型番。ふだんは基本型番だけ。genre.json の search.query_variants が true なら variants の型番も1つずつ検索する
    （ドラム式洗濯機の右開きのように、基本型番の検索では出てこない型番があるため。リクエスト数はその分増える）"""
    if genre["search"].get("query_variants"):
        return model_names(m)
    return [(genre["search"].get("query_overrides") or {}).get(m["model"]) or m.get("query") or m["model"]]


def retry_slugs(genre, models):
    """再検索する機種：人気の上位と、人気順（上位200商品）に出ている機種の全部"""
    listed = {x["slug"] for x in (load_popular(genre) or {}).get("items", [])}
    return popular_slugs(genre, models) | (listed & {m["slug"] for m in models})


def should_retry(m, retry, total_hits, n_hits):
    """型番だけの検索で一致がなかったとき「メーカー名 型番」でもう1回探すか（検索結果が50件に収まっていれば、探し直しても同じ）。
    人気順に出ている機種（retry）は必ず、ほかの機種は1回の取得で RETRY_MAX 機種まで（2026-12-27）"""
    if total_hits <= n_hits or not maker_query(m):
        return False
    return m["slug"] in retry or COUNTS["retry"] < RETRY_MAX


def maker_query(m):
    """型番だけの検索で別の商品（工具・車の部品・炊飯器の部品）が安い順の50件を埋めたときに、もう1回使う検索語「メーカー名 型番」。
    英字のメーカー名に日本語の別名があれば日本語にする（ZOJIRUSHI → 象印。出品名は日本語が多いため）"""
    names = re.split(r"[、,/・]", unicodedata.normalize("NFKC", m.get("maker") or ""))
    maker = names[0].strip() if names else ""
    if not maker:
        return None
    if maker.isascii():
        jp = [a for a in MAKER_ALIASES.get(maker.upper(), ()) if not a.isascii()]
        maker = jp[0] if jp else maker
    return f"{maker} {m.get('query') or m['model']}"


def merge_hits(hits):
    """複数の検索結果をつなげたとき、同じ商品（URL）の重なりを除く"""
    seen, out = set(), []
    for h in hits:
        key = h.get("url")
        if key and key in seen:
            continue
        seen.add(key)
        out.append(h)
    return out


def is_much_larger(name, liters, ratio):
    """商品名に、登録の容量の ratio 倍以上の「○L」が書かれているか。冷蔵庫・冷凍庫用。
    ニトリの371Lの機種（HM2G01）が、160Lの機種の型番（GZ2G01）で出品されていたため（2026-12-17）。
    「201〜599L」「〜150L」のような幅は売り場の区分なので除く。小さいほうの食い違いは is_much_smaller"""
    return any(x >= liters * ratio for x in listed_liters(name))


def is_much_smaller(name, liters, ratio):
    """商品名に書かれた容量が、どれも登録の容量の ratio 分の1以下か。46L・1ドアの機種が
    160Lの機種の型番（GZ2G01）で出品されていたため（2026-12-26）。「冷凍室97L」のような部屋ごとの容量は見ない"""
    whole = listed_liters(re.sub(r"(?:冷凍|冷蔵|野菜|製氷|チルド)[^\d\s]{0,4}\s*\d+(?:\.\d+)?\s*(?:L|リットル)", " ", unicodedata.normalize("NFKC", name).upper()))
    return bool(whole) and max(whole) * ratio <= liters


def listed_liters(name):
    """商品名に書かれた「○L」の数字（売り場の区分の幅は除く）"""
    n = re.sub(r"(?:\d+\s*L?\s*)?[〜~]\s*\d+\s*L|\d+\s*-\s*\d+\s*L", " ", unicodedata.normalize("NFKC", name).upper())
    sizes = re.findall(r"(?<![\dA-Z.\-])(\d+(?:\.\d+)?)\s*(?:L(?![A-Z0-9])|リットル)", n)
    return [float(x) for x in sizes]


def has_other_suffix(name, models):
    """型番の後ろに必ず「-BS」「-K」のような英字の枝番が付いているか（枝番のない型番が1つもないか）。
    エコキュートの枝番は色ではなく、耐塩害・寒冷地用など別の機種を表す（genre.json の search.strict_suffix）"""
    up = unicodedata.normalize("NFKC", name).upper()
    found = [m for x in models for m in model_pattern(x).finditer(up)]
    return bool(found) and all(re.match(r"[\-‐－][A-Z]", up[m.end():]) for m in found)


# 「2個セット」「10個入」「2P」「×10」など。「(1個)」や「2個以上で送料無料」「10個まで」は1個売りなので除かない
_MULTI_PACK = re.compile(r"(?<![\d.])(?:[2-9]|[1-9]\d+)\s*(?:個|コ(?!ー)|ヶ|ケ(?!ー)|球|本|点|P(?![A-Z0-9])|PCS|パック)(?!\s*(?:以上|まで|から|以内|購入))"
                         r"|[×X*]\s*(?:[2-9]|[1-9]\d+)(?![\d.A-Z])|(?:まとめ買い|ケース(?:販売|売り)|セット(?:品|販売))")


def is_multi_pack(name):
    """2個以上をまとめた出品か（genre.json の search.single_only）。電球のように1個の価格で比べるジャンル用"""
    return bool(_MULTI_PACK.search(unicodedata.normalize("NFKC", name).upper()))


def in_category(h, ids):
    """出品のカテゴリ（genreCategory の id）が ids のどれかなら True。炊飯器の「炊飯器部品、アクセサリー」（26269）の内釜は2万円台もあり、付属品の価格の上限では外せないため"""
    return str((h.get("genreCategory") or {}).get("id", "")) in {str(i) for i in ids}


def matching_for_genre(hits, m, genre, known=None, recent_low=None):
    """genre.json の search 設定で matching を呼ぶ"""
    s = search_for(m, genre)
    if s.get("strict_suffix"):
        hits = [h for h in hits if not has_other_suffix(h.get("name", ""), model_names(m))]
    if s.get("single_only"):
        hits = [h for h in hits if not is_multi_pack(h.get("name", ""))]
    if s.get("max_liters_ratio"):
        hits = [h for h in hits if not is_much_larger(h.get("name", ""), m["capacity_l"], s["max_liters_ratio"])]
        hits = [h for h in hits if not is_much_smaller(h.get("name", ""), m["capacity_l"], s["max_liters_ratio"])]
    if s.get("exclude_categories"):
        hits = [h for h in hits if not in_category(h, s["exclude_categories"])]
    return matching(hits, model_names(m), s.get("exclude_words", []), s.get("accessory_words", []),
                    s.get("accessory_price_max", 0), min_price_for(m, genre), s.get("exclude_shops", []),
                    s.get("outlier_ratio", 0), s.get("outlier_min_count", 3),
                    s.get("require_words", []), maker_names(m), s.get("body_pattern"), known, recent_low)


def pick_for_genre(hits, m, genre):
    ok = matching_for_genre(hits, m, genre)
    return min(ok, key=lambda h: h["price"]) if ok else None


def has_recent(history, today):
    """最近（RECENT_DAYS 日以内）に価格が取れた機種か"""
    return bool(history) and (dt.date.fromisoformat(today) - dt.date.fromisoformat(history[-1]["date"])).days <= RECENT_DAYS


def rotation_day(m, today):
    """型番から決まる、ROTATE_DAYS 日に1回の当番の日か"""
    return zlib.crc32(m["slug"].encode()) % ROTATE_DAYS == dt.date.fromisoformat(today).toordinal() % ROTATE_DAYS


def rotation_dates(covered, today):
    """今回調べる当番の日付。covered … 前回までに調べ終えた当番の日付（記録がなければ None）

    GitHub Actions の定期実行は何時間も遅れ、日付をまたいで丸1日抜けることがある。今日の当番だけを調べると、
    抜けた日の機種が2週間調べられないため、続きの日付から調べる。1回で追いつかない分は次の回に回す。
    """
    day = dt.date.fromisoformat(today)
    last = dt.date.fromisoformat(covered) if covered else day - dt.timedelta(days=1)
    behind = min(max((day - last).days, 1), ROTATE_DAYS)  # 1周分より古い抜けは、どの機種も当番が回ってくるので追わない
    return [(day - dt.timedelta(days=i)).isoformat() for i in range(behind - 1, -1, -1)][:CATCH_UP_DAYS]


def due_today(m, genre, today, rotation=None, thin=False):
    """最近価格が取れた機種は毎日、それ以外は ROTATE_DAYS 日に1回（型番から決まる日）だけ調べる

    thin … 調べる機種が MAX_CHECKS を超えるとき。最近価格が取れた機種も1日おき（型番から決まる偶数日か奇数日）にする。
    時間切れで後ろのジャンルだけ毎日調べられなくなるより、全機種の価格を2日に1回は新しくするほうがよいため。
    """
    if any(rotation_day(m, d) for d in rotation or [today]):
        return True
    history = load_history(m["slug"], genre.prices_dir)
    if not has_recent(history, today):
        return False
    n = thin_days(thin)
    day = dt.date.fromisoformat(today)
    if n == 1 or zlib.crc32(m["slug"].encode()) % n == day.toordinal() % n:
        return True
    # 順番の日の取得が失敗・保存できなかった機種は、次の順番を待たずに調べる（7日を過ぎるとランキングから外れるため。2026-12-23）
    return (day - dt.date.fromisoformat(history[-1]["date"])).days >= n + THIN_LATE


def thin_days(thin):
    """thin の値（False／True＝1日おき／3＝2日おき）から、価格が取れている機種を何日に1回調べるか"""
    return 1 if not thin else 2 if thin is True else int(thin)


def thin_text(thin):
    return {2: "1日おき", 3: "2日おき"}.get(thin_days(thin), "")


def count_due(genres, today, rotation, thin=False):
    """定期取得で今日調べる機種の数"""
    n = 0
    for g in genres:
        models = load_models(g)
        hot = popular_slugs(g, models)
        n += sum(m["slug"] in hot or due_today(m, g, today, rotation, thin) for m in models)
    return n


def fit_rotation(genres, today, rotation):
    """調べる機種が MAX_CHECKS に収まるよう、間引き（thin）と当番の日付を決める。返り値は（当番の日付, thin, 機種数）

    1日おきにしても超えるときは、抜けた日の当番を新しい日付から次の回へ回す（記録する rotated も戻るので、次の回で続きを調べる）。
    時間切れになると、後ろのジャンルの価格だけが古くなり、当番の記録も進んでしまうため。
    """
    due = count_due(genres, today, rotation)
    if due <= MAX_CHECKS:
        return rotation, False, due
    due = count_due(genres, today, rotation, thin=True)
    while len(rotation) > 1 and due > MAX_CHECKS:
        rotation = rotation[:-1]
        due = count_due(genres, today, rotation, thin=True)
    if due > MAX_CHECKS:  # 当番を今日の分だけにしても超えるときは2日おき（7日以内の価格があればサイトに載り続ける）
        return rotation, 3, count_due(genres, today, rotation, thin=3)
    return rotation, True, due


def fetch_genre(genre, appid, aff, args, today, deadline=float("inf"), rotation=None, thin=False):
    """1ジャンル分を調べて保存する。rotation … 今回調べる当番の日付（省略時は今日だけ）。thin … due_today を参照。
    返り値は（全機種, 調べた結果, 時間切れか）"""
    rotation = rotation or [today]
    models = all_models = load_models(genre)
    checks, timeout = {}, False
    if args.model:
        want = {normalize(x) for x in args.model}
        models = [m for m in models if normalize(m["model"]) in want]
    if args.limit:
        models = models[: args.limit]
    if args.popular:
        hot = popular_slugs(genre, models)
        models = [m for m in models if m["slug"] in hot
                  and (load_history(m["slug"], genre.prices_dir) or [{"date": ""}])[-1]["date"] != today]
        print(f"[{genre.id}] 人気機種のうち今日の価格がないもの: {len(models)}")
    elif not (args.model or args.all):
        total = len(models)
        hot = popular_slugs(genre, models)  # 人気機種の表に載る機種は、価格がまだなくても毎日調べる
        models = [m for m in models if m["slug"] in hot or due_today(m, genre, today, rotation, thin)]
        print(f"[{genre.id}] 今日調べる機種: {len(models)}/{total}（価格が取れていない機種は{ROTATE_DAYS}日に1回"
              + (f"、価格が取れている機種も{thin_text(thin)}" if thin else "") + "）")
    found = 0
    # 人気順に出ている機種（と --model で指定した機種）は、型番だけの検索が別の商品で埋まったとき「メーカー名 型番」でもう1回探す（2026-12-23）
    # 人気の上位だけにしていたら、人気順の57位の 32S5K などは当番の日にも再検索されず、価格が入らなかった（2026-12-25）
    retry = retry_slugs(genre, all_models) | ({m["slug"] for m in models} if args.model else set())
    for i_model, m in enumerate(models):
        if time.monotonic() > deadline:
            print(f"[時間切れ] {genre.id}: 残り{len(models) - i_model}機種は調べずに終える")
            timeout = True
            break
        params = {
            "appid": appid,
            "query": m["model"],
            "in_stock": "true",
            "condition": "new",
            "sort": "+price",
            "results": 50,
            # 安い順だと部品・付属品が上位を埋めて本体が圏外になるため、下限価格を付ける
            # 大型ほど下限を上げる（大型テレビの保護パネルなど、price_from より高い付属品があるため）
            "price_from": max(search_for(m, genre).get("price_from", 15000), min_price_for(m, genre)),
            "image_size": 300,
        }
        if aff:
            params.update({"affiliate_type": "vc", "affiliate_id": aff})
        try:
            hits, total_hits = [], 0
            for i, q in enumerate(query_names(m, genre)):
                if i:
                    pause()
                data = search(dict(params, query=q))
                hits += data.get("hits", [])
                total_hits += data.get("totalResultsAvailable") or 0
        except Exception as e:  # 1機種の失敗で全体を止めない
            print(f"[error] {m['model']}: {e}")
            checks[m["slug"]] = {"status": "error", "recent": has_recent(load_history(m["slug"], genre.prices_dir), today)}
            pause()
            continue

        hits = merge_hits(hits)
        if args.dry_run:
            print(f"--- {m['model']}: totalResultsAvailable={total_hits} 取得{len(hits)}件")
            for h in hits[:5]:
                print(f"    {h.get('price')}円 送料={(h.get('shipping') or {}).get('name')} {h.get('name', '')[:60]}")
                print(f"      url={h.get('url', '')[:120]}")
                print(f"      カテゴリ={(h.get('genreCategory') or {}).get('id')} {(h.get('genreCategory') or {}).get('name')}")
        history = [h for h in load_history(m["slug"], genre.prices_dir) if h["date"] != today]
        ok = matching_for_genre(hits, m, genre, known_listings(history, today), recent_low_price(history, today))
        if not ok and should_retry(m, retry, total_hits, len(hits)):
            extra = m["slug"] not in retry
            COUNTS["retry"] += extra
            try:
                pause()
                # genre.json の search.body_category があれば、再検索は本体のカテゴリだけにする
                # （炊飯器は「象印 NW-BA10」でも内ぶたなどの部品が安い順の50件を埋めたため。2026-12-23）
                rp = dict(params, query=maker_query(m))
                if genre["search"].get("body_category"):
                    rp["genre_category_id"] = genre["search"]["body_category"]
                more = search(rp).get("hits", [])
                if args.dry_run:
                    print(f"    再検索「{maker_query(m)}」: {len(more)}件")
                hits = merge_hits(hits + more)
                ok = matching_for_genre(hits, m, genre, known_listings(history, today), recent_low_price(history, today))
                if extra and ok:
                    COUNTS["retry_ok"] += 1
                    print(f"[再検索で一致] {m['model']}")
            except Exception as e:
                print(f"[error] {m['model']} の再検索: {e}")
        # 基本型番では0件でも、色コード付きの型番（JF161HM01WH など。ハイフンなしで続くと検索で別の語になる）なら出ることがある（2026-12-23）
        if not ok and m["slug"] in retry and total_hits == 0:
            for v in [v for v in model_names(m) if v != m["model"] and v not in query_names(m, genre)][:2]:
                try:
                    pause()
                    more = search(dict(params, query=v)).get("hits", [])
                    if args.dry_run:
                        print(f"    色違いの型番で再検索「{v}」: {len(more)}件")
                    hits = merge_hits(hits + more)
                except Exception as e:
                    print(f"[error] {m['model']} の再検索: {e}")
            ok = matching_for_genre(hits, m, genre, known_listings(history, today), recent_low_price(history, today))
        best = min(ok, key=lambda h: h["price"]) if ok else None
        checks[m["slug"]] = {"status": "ok" if best else "none", "recent": has_recent(history, today)}
        if best:
            found += 1
            # 写真は同じ検索結果の中から選ぶ（API は増えない）。選び直すのは、前の写真の出品が消えたときと週1回だけ
            image, image_shop = choose_photo(ok, best, m.get("maker"), history[-1] if history else None,
                                             recheck=args.dry_run or any(rotation_day(m, d) for d in rotation))
            history.append({
                "date": today,
                "price": best["price"],
                "name": best.get("name", "")[:120],  # 何を拾ったか後で確かめるため
                "url": best.get("url"),
                "shop": (best.get("seller") or {}).get("name"),
                "image": image,
                "image_shop": image_shop,  # 写真の出品の店（最安値の店と違うことがある）
                "review_rate": (best.get("review") or {}).get("rate"),
                "review_count": (best.get("review") or {}).get("count"),
            })
            if args.dry_run:
                print(f"    写真: {image_shop} {image}（最安値の店: {(best.get('seller') or {}).get('name')}、候補{len(ok)}件）")
            print(f"[ok] {m['model']}: {best['price']:,}円"
                  + (f" 送料={(best.get('shipping') or {}).get('name')} {best.get('name', '')[:60]}" if args.dry_run else ""))
        else:
            print(f"[none] {m['model']}: 該当なし")
        history = history[-genre.get("price_history_days", 365):]
        if not args.dry_run:
            save_history(m["slug"], history, genre.prices_dir)
        pause()
    print(f"完了[{genre.id}]: {found}/{len(models)} 機種の価格を取得")
    return all_models, checks, timeout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--genre", nargs="+", help="ジャンル（genres/ のフォルダ名）。省略で全ジャンル")
    ap.add_argument("--limit", type=int, help="各ジャンルの先頭からこの数の機種だけ取得")
    ap.add_argument("--model", nargs="+", help="指定した型番だけ取得")
    ap.add_argument("--dry-run", action="store_true", help="保存せず応答の要点を表示")
    ap.add_argument("--popular", action="store_true", help="人気機種のうち今日の価格がないものだけ調べる")
    ap.add_argument("--all", action="store_true", help="価格が取れていない機種も今日すべて調べる")
    ap.add_argument("--genres", help="ジャンルのフォルダの親（省略時 genres/）。下書きの確認用：--genres drafts --dry-run")
    args = ap.parse_args()

    sys.stdout.reconfigure(line_buffering=True)  # Actions のログに1行ずつ時刻が付くように
    load_dotenv()
    appid = os.environ.get("YAHOO_APPID")
    if not appid:
        sys.exit("YAHOO_APPID が未設定です")
    aff = os.environ.get("VC_AFFILIATE_ID")
    today = dt.datetime.now(JST).date().isoformat()
    genres = list_genres(args.genres, only=args.genre)
    if not genres:
        sys.exit("ジャンルが見つかりません")
    # 全ジャンルの定期取得か（一部の機種だけの取得では、要約も当番の記録も書き換えない）
    full = not (args.genre or args.limit or args.model or args.dry_run or args.popular or args.genres)
    rotation, thin = [today], False
    if full:
        runs = load_runs()
        wanted = rotation_dates((runs[0].get("rotated") or runs[0]["date"]) if runs else None, today)
        rotation, thin, due = fit_rotation(genres, today, wanted)
        print(f"当番の日付: {'・'.join(rotation)}"
              + (f"（{'・'.join(wanted[len(rotation):])} は次の回へ）" if len(rotation) < len(wanted) else ""))
        print(f"今日調べる機種: {due}（目安{MAX_CHECKS}）" + (f"。価格が取れている機種は{thin_text(thin)}" if thin else ""))
    start = time.monotonic()
    results, timeout = [], False
    for g in genres:
        models, checks, cut = fetch_genre(g, appid, aff, args, today, start + MAX_MINUTES * 60, rotation, thin)
        results.append((g, models, checks))
        timeout = timeout or cut
    if full:
        print(f"人気順にない機種の再検索: {COUNTS['retry']}機種（上限{RETRY_MAX}）、うち価格が取れた: {COUNTS['retry_ok']}機種")
        try:
            write_report(results, today, (time.monotonic() - start) / 60, COUNTS["429"], timeout, rotated=rotation[-1],
                         thin=thin)
        except Exception as e:  # 要約の失敗で、取得済みの価格のコミットを止めない
            print(f"[error] 要約を書けなかった: {e!r}")


if __name__ == "__main__":
    main()
