"""ジャンルごとの機種リストと価格履歴から静的サイトを生成する（出力先: public/）

出力:
  public/index.html                … サイトのトップ（ジャンル一覧）
  public/about.html                … 計算方法・出典
  public/privacy.html              … プライバシーポリシー
  public/<ジャンル>/index.html      … ジャンルのトップ（容量帯ごとの上位）
  public/<ジャンル>/class/*.html    … 容量帯ごとの全機種ランキング
  public/<ジャンル>/models/*.html   … 機種ページ
  public/404.html                  … 見つからないページ（GitHub Pages が使う）
  public/sitemap.xml（種類ごとの sitemap-*.xml の一覧）, robots.txt, static/

  python scripts/build_site.py                          … 本番データでビルド
  python scripts/build_site.py --genres DIR --out DIR   … 別データでビルド（動作確認用）
"""
import argparse
import datetime as dt
import collections
import hashlib
from html import escape as html_escape
import json
import math
import os
import re
import shutil
import subprocess
import zlib
import unicodedata
import statistics
import urllib.parse
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from common import ROOT, class_of, energy_of, list_genres, listing_key, load_history, load_models, load_popular, load_site, normalize

JST = dt.timezone(dt.timedelta(hours=9))
PAGES_SINCE = "2026-12-28"  # 全部の機種・区分ページの中身（title など）を最後に大きく変えた日。サイトマップの lastmod はこれより前にしない
SITEMAP_TOP = 10  # 機種ページは、人気順に出ている機種・区分の総額がこの順位まで・検索に出たことのある機種だけをサイトマップに載せる（sitemap_models）
STALE_DAYS = 7  # これより古い価格は「価格情報なし」扱い
OLD_DAYS = 3  # ランキングの本体価格の下に「12/20の価格」と出す古さ（毎日すべての機種は調べないため。_rows.html の pdn）
DROP_DAYS = 7  # 値下がり：最新価格を、その前の何日間の最高値と比べるか
DROP_MIN_RATE = 0.03  # 値下がり：この割合以上下がったものだけ載せる
DROP_MIN_YEN = 1000  # 値下がり：この金額以上下がったものだけ載せる
DROP_REPRICE_RATE = 0.4  # 値下がり：前の価格が区分の相場（本体価格の中央値）より高く、この割合以上下がったものは価格の付け直しとみなして載せない
POPULAR_DAYS = 7  # 人気順がこれより古ければ表示しない
POPULAR_N = 5  # 人気の機種：区分ごとに出す数
DUP_N = 5  # 人気の機種のうち、総額の安い順でもこの順位以内なら行に色と「人気も安さも上位」を付ける（recalc.js にも同じ値）
HOME_DROPS = 6  # トップページの「値下がりした機種」の数
HOME_DROPS_PER_GENRE = 2  # そのうち1ジャンルから載せる数の上限
NEAR_N = 5  # 機種ページ：総額の順位が近い機種の表に、この機種も含めて何機種を出すか
PLACE_MIN = 5  # ランキングの「置き場所の幅・奥行」の絞り込みは、大きさの分かる機種がこの数以上のページだけに出す
COST_RANKING = "denkidai-ranking.html"  # 電気代がかかる家電ランキングのページ
HEATING = "danbou-nenryouhi.html"  # 暖房の燃料代くらべのページ
REVERSAL = "gyakuten.html"  # 本体が安いのにトータルで高くつく理由（解説）のページ
KAIKAE = "kaikae.html"  # 買い替えると電気代はいくら変わるか（解説）のページ
HITORI = "hitorigurashi.html"  # 一人暮らしの家電4点の総額のページ
# 一人暮らしの家電4点（ジャンル, 初めに選んでおく区分）。区分は各ジャンルの選び方の表（genre.json の guide_table。
# メーカー公式の目安）の1人の行に合うもの：冷蔵庫 1人・作り置き多め 200〜330L（計算式なら290〜340L）、洗濯機 1〜2人 5〜6kg（余裕をみて7kg）、電子レンジ 1人 20L未満、炊飯器 1〜2人 〜3合
HITORI_SET = [("reizouko", "s350"), ("washer", "v7"), ("microwave", "l20"), ("rice", "go3")]
# 人数別の家電4点のページ（templates/hitori.html を共通で使う）。区分は同じく選び方の表の、その人数の行に合うもの：
# 2人＝冷蔵庫 360～410L・洗濯機 1～2人 5～6kg（余裕をみて7kg）・電子レンジ 20～25L・炊飯器 1～2人 ～3合
# 4人＝冷蔵庫 500～550L・洗濯機 4人・毎日 8kg以上・電子レンジ 3～4人 25～30L・炊飯器 3～5人 5.5合
SET_BUDGET_STEP = 10000  # 家電4点のページの「本体の予算」の刻み（static/kaden_set.js では入力欄の step）
SET_PAGES = [
    {"key": "hitori", "file": HITORI, "name": "一人暮らし", "who": "1人", "pairs": HITORI_SET},
    {"key": "futari", "file": "futarigurashi.html", "name": "二人暮らし", "who": "2人",
     "pairs": [("reizouko", "m450"), ("washer", "v7"), ("microwave", "l29"), ("rice", "go3")]},
    {"key": "kazoku", "file": "kazoku-kaden.html", "name": "4人家族", "who": "4人",
     "pairs": [("reizouko", "l550"), ("washer", "v9"), ("microwave", "l29"), ("rice", "go55")]},
]
UCHI = "uchi-denkidai.html"  # 家じゅうの電気代のページ
# 家じゅうの電気代のページで、初めに1台にしておく家電（ほかは0台。利用者が選び直す）
HOME_ENERGY_ON = {"reizouko", "aircon", "tv", "washer", "microwave", "rice", "toilet", "light"}
SCATTER = "kakaku-denkidai.html"  # 本体価格と年間の電気代の図（区分ごとの散布図）のページ
SCATTER_MIN = 3  # 価格のある機種がこれ未満の区分は、図の選択肢に出さない
NENSU = "nensu-denkidai.html"  # 家電の使用年数の目安と、その間の電気代（本体価格の何倍か）のページ
ECO = "denkidai-yasui.html"  # 区分ごとの「電気代が最も安い機種」と総額1位の差（元が取れる年数）のページ
ECO_TOP = 10  # 総額の上位この数の機種の中から、電気代などが最も安い機種を選ぶ（本体が飛び抜けて高い機種を外すため。ジャンルのトップの上位10機種と同じ）
ECO_FAR = 30  # 差額を取り戻すのにこの年数以上かかるときは、年数を出さない（recalc.js の FAR と同じ値）
YOSAN = "yosan-betsu.html"  # 本体の予算ごとの総額1位（予算を上げるごとに総額が下がる機種だけを並べる）のページ
ECO_G = ECO  # ジャンル別の電気代が安い機種のページ（<ジャンル>/denkidai-yasui.html）
YOSAN_G = "yosan.html"  # ジャンル別の予算のページ（<ジャンル>/yosan.html。区切りのよい予算ごとの総額1位）
# 型落ちと新しい機種の総額くらべ（省エネ型製品情報サイトへの掲載年で、最新の年・1年前・2年以上前に分ける）のページ。
# models.csv に listed_on（本サイト掲載日）があるジャンルだけ（冷蔵庫・洗濯機・食洗機・除湿機は列がないので出ない）
KATAOCHI = "kataochi.html"
KAIKAE_G = KAIKAE  # ジャンル別の買い替えの電気代（<ジャンル>/kaikae.html。「冷蔵庫 買い替え 電気代」で来る人向け。data/kaikae.json に区分のあるジャンルだけ）
MED_MIN = 5  # 機種ページの「同じ○○の中央値より年○円安い」：区分の価格のある機種がこの数以上のときだけ出す（recalc.js も M.cls の数で同じ判定）
TAG_MAX = 0.34  # ランキングの行の「仕様の札」（観音開き・有機EL・電球色など）：区分の価格のある機種のこの割合以下に当たる値だけ出す（多数派の値は出さない）
TAG_N = 3  # 1機種に出す仕様の札の数の上限（genre.json の filters の順）
SAME_MAX = 0.8  # 機種ページの「同じ条件で総額が安い機種」：区分の価格のある機種のこの割合より多くに当たる条件は使わない
GEN_N = 4  # 機種ページの「型番が近い機種」の数（この機種を除く）
# 省エネの星（省エネ型製品情報サイトの多段階評価点。models.csv の stars）で機種を分け、区分ごとに総額をくらべるページ。
# stars の列があるジャンルだけ（冷蔵庫・エアコン・テレビ・冷凍庫・便座・照明・エコキュート）
HOSHI = "hoshi-sougaku.html"
HOSHI_G = "hoshi.html"  # ジャンル別の省エネの星と総額（<ジャンル>/hoshi.html。「エアコン 省エネ 星」で来る人向け）
HOSHI_GROUPS = ((1.0, "★1"), (2.0, "★2"), (3.0, "★3"), (4.0, "★4〜5"))  # 下限と名前（★1＝1.0〜1.9）
# 全ジャンルの値下がりした機種（price_drop）を1ページに。ジャンルごとに下落率の大きい順、区分の総額の順位つき
NESAGARI = "nesagari.html"
NESAGARI_TOP = 10  # 区分の総額の順位がこれ以内の機種の行に色を付ける（ジャンルのトップの上位10機種と同じ）
# 人気の機種（区分ページの「人気の機種」と同じ c["popular"]）が、同じ区分の総額で何位かを全ジャンル1ページに
NINKI = "ninki-sougaku.html"
NINKI_N = 3  # 区分ごとに載せる人気の上位の数（区分ページの表は POPULAR_N）
GEKKAN = "denkidai.html"  # ジャンル別の1ヶ月の電気代（<ジャンル>/denkidai.html。「冷蔵庫 電気代 1ヶ月」で来る人向け）
# 同じ問い（「冷蔵庫 電気代 1ヶ月」）に答える全体の解説ページ（中身も多く、被リンクも多い）が先にあるジャンル。<ジャンル>/denkidai.html は
# canonical をそちらに向けてサイトマップから外し、サイト内のリンクもそちらへ向ける（ほぼ同じ title の2ページが検索で食い合わないように。2026-12-24）。
# ジャンル id → base_ctx のキー（そのページのファイル名。ページがなければ今までどおり）
GEKKAN_SAME = {"reizouko": "reizo_month", "toilet": "benza", "gasstove": "gasu"}
GEKKAN_MIN = 5  # 1ヶ月の電気代のページに載せる区分の最少の機種数（価格のない機種も数える）
JUMYOU = "nensu.html"  # ジャンル別の使用年数の目安とその間の電気代（<ジャンル>/nensu.html。「冷蔵庫 何年使う」「冷蔵庫 寿命 電気代」で来る人向け）
JUMYOU_MIN = 5  # 使用年数のページに載せる区分の、価格のある機種の最少の数（中央値が意味を持つように）
NINKI_G = "ninki.html"  # ジャンル別の人気のページ（<ジャンル>/ninki.html。区分ごとに人気の上位 POPULAR_N 機種）
# 大きさの順に並ぶ区分ごとの総額1位と、ひとつ小さい区分の1位との総額の差（大きめを買うといくら増えるか）のページ
SAIZU = "saizu-sougaku.html"
SPEC = "shiyou.html"  # 仕様で選ぶ（<ジャンル>/shiyou.html と spec/<id>.html。genre.json の spec_pages。「有機ELテレビ 電気代」で来る人向け）
CHIGAI_MAX = 2  # 型番の違いのページ（<ジャンル>/chigai/<A>-<B>.html）：1機種が載る組の数の上限（総額の順位の高い相手から）
CHIGAI_TOP = 30  # 型番の違いのページ：どちらかが区分の総額の上位これ以内か、人気の上位の組だけ作る（ページを増やしすぎない）
# 型番の違いのページ：上位に入ったかは、直近これだけの日数のどの日かで見る（その日の価格で区分の総額の順位を出し直す）。今日の順位だけで
# 選ぶと、価格の上下で毎日約5％の組が入れ替わり、検索に載ったページが消えていた（12-21 と 12-25 の価格で比べて、約830組のうち167組）
CHIGAI_STICKY = 14
CHIGAI_CLASS_N = 8  # 区分ページの「型番の違い」の並びに出す組の数（メーカー別のページは区分ごとに CHIGAI_MAKER_N）
CHIGAI_MAKER_N = 4
LINE_CLASS_N = 10  # 区分ページの「型番のシリーズ」の並びに出すシリーズの数（この区分の機種の総額の順位の高いシリーズから）
WIDTH = "haba.html"  # 幅で選ぶ（<ジャンル>/haba.html と haba/<id>.html。genre.json の width_pages。「冷蔵庫 幅60cm」で来る人向け）
DEPTH = "okuyuki.html"  # 奥行きで選ぶ（<ジャンル>/okuyuki.html と okuyuki/<id>.html。genre.json の depth_pages。「冷蔵庫 奥行き 60cm」で来る人向け）
# 幅・奥行き・高さで選ぶページの違い（templates/width.html・width_list.html の dim）。idx は size_mm の (幅, 奥行, 高さ) の位置
DIM_W = {"key": "width_pages", "idx": 0, "name": "幅", "dir": "haba", "list": WIDTH, "note": "width_note"}
DIM_D = {"key": "depth_pages", "idx": 1, "name": "奥行き", "dir": "okuyuki", "list": DEPTH, "note": "depth_note"}
TAKASA = "takasa.html"  # 高さで選ぶ（<ジャンル>/takasa.html と takasa/<id>.html。genre.json の height_pages。「冷蔵庫 高さ150cm以下」で来る人向け）
DIM_H = {"key": "height_pages", "idx": 2, "name": "高さ", "dir": "takasa", "list": TAKASA, "note": "height_note"}
SAIZU_G = "saizu.html"  # ジャンル別のサイズと総額（<ジャンル>/saizu.html。「冷蔵庫 サイズ 電気代」で来る人向け）
# 数値の範囲（min）がない区分のジャンルで、大きさの順に並べる区分の id（照明の「小型」は〜8畳のうち暗いもの＝6畳用の下限未満）
SAIZU_ORDER = {"washer": ("v7", "v9", "v10"), "light": ("small", "j8", "j10", "j12", "j14", "j16")}
# 区分ごとの本体価格の相場（価格のある機種の本体最安値の 1/4・中央値・3/4）と、総額1位の本体が安いほうから何位かのページ
SOUBA = "kakaku-souba.html"
SOUBA_G = "souba.html"  # ジャンル別の本体価格の相場（<ジャンル>/souba.html。「冷蔵庫 値段 相場」で来る人向け）
SOUBA_MIN = 5  # 価格のある機種がこれ未満の区分は載せない（四分位が意味を持たないため）
# 使う年数（1〜NENBETSU_MAX 年）ごとの区分の総額1位のページ。年数で1位が入れ替わる区分だけを、年数の範囲ごとに並べる
NENBETSU = "nensu-betsu.html"
NENBETSU_MAX = 20
# 電気代の計算のページ（消費電力 W×時間、年間消費電力量 kWh から。static/denkidai_calc.js）。
# 年間消費電力量は、同じ区分の載っている機種（価格のない機種も）の中で少ないほうから何%かも出す
KEISAN = "denkidai-keisan.html"
# エアコンの冷房と暖房の電気代のページ（期間消費電力量の内訳 cool_kwh・heat_kwh から）。区分ごとの中央値と、
# 冷房だけに使うとき（本体最安値＋冷房の電気代×使用年数）の総額1位
REIBOU = "reibou-danbou.html"
# エアコンの1時間・1か月の電気代のページ：区分ごとの冷房・暖房の期間消費電力量の中央値を、JIS C 9612 の期間（東京、冷房135日・暖房160日、
# 6時〜24時の18時間）で割った期間の平均。日数・時間はパナソニック公式「エアコン1時間ごとの電気代はいくら？」の計算式で確認（2026-12-23。
# 例 CS-X407D2 の冷房297kWh・暖房769kWh は登録データと一致）
EAKON = "eakon-1jikan.html"
EAKON_COOL_DAYS = 135
EAKON_HEAT_DAYS = 160
EAKON_HOURS = 18
EAKON_SRC = "https://panasonic.jp/aircon/contents/cost_cooling.html"
REIZOUKO_MONTH = "reizouko-1kagetsu.html"  # 冷蔵庫の1か月の電気代（容量別）
TERE = "terebi-denkidai.html"  # テレビの1時間・1か月の電気代（画面サイズ別）
TERE_HOURS = 1861.5  # 2026年度基準の年間の視聴時間（5.1h/日×365日。テレビ告示の改正の説明資料）
TERE_SRC = "https://www.cao.go.jp/consumer/iinkai/2021/349/doc/20210805_shiryou1_8.pdf"
# ほかの家電の1か月の電気代のページ：冷蔵庫・テレビ・エアコン（専用のページあり）、回数で決まるジャンル（1回の電気代のページ）、
# ガスのジャンルを除いた電気のジャンル。照明・電球は登録の W×点灯時間（catalog_csv.annual_kwh_from_watts）なので1時間の電気代も出す
SUIHAN = "suihanki-denkidai.html"  # 炊飯器の炊飯1回・保温1時間の電気代（炊飯容量別）
# 炊飯器の年間の炊飯回数・保温時間（最大炊飯容量 L の下限・上限ごと）。消費者庁「電気機械器具品質表示規程（五 ジャー炊飯器）」別表第二。
# 炊飯器の電気代のページの1か月の「基準」に使う（区分で最も多い容量の行。タイマー予約・待機の分は含めない）
RICE_USE = ((0, 0.99, 290, 920), (0.99, 1.44, 340, 1540), (1.44, 1.80, 390, 2180), (1.80, 99, 350, 2420))
RICE_USE_SRC = "https://www.caa.go.jp/policies/policy/representation/household_goods/law/law_06/item_005.html"
KADEN_MONTH = "kaden-1kagetsu.html"
# 電子レンジの1回の電気代のページ。省エネ法の測定方法（省エネ型製品情報サイトの「省エネ家電の上手な使い方・選び方 電子レンジ」2025年版の Q&A）：
# レンジ部の年間消費電力量は、冷蔵食品363・冷凍食品99・解凍55・飲み物205・ごはんなど125gの3メニュー314・115・13回＝年1,164回の加熱から、
# オーブン部は年31回の加熱から算出。1回の電気代は、年間の値をこの回数で割った平均（加熱係数・食品の重さの違いをならした値）
RENJI = "denshirenji-denkidai.html"
RENJI_USES = 1164
RENJI_OVEN = 31
RENJI_SRC = "https://seihinjyoho.go.jp/frontguide/pdf/guide_microwave_2025.pdf"
# ごはんの保温と電子レンジのあたため直しの電気代くらべ（static/hoon.js）：炊飯器の区分ごとの保温時（Wh/h）・炊飯時（Wh/回）の中央値と、
# 電子レンジの区分ごとのあたため1回（レンジ部の年間消費電力量÷RENJI_USES）の中央値から。保温の時間・あたためる回数は利用者が変えられる
HOON = "hoon-renji.html"
HOON_H = 8  # 初めに入れておく保温の時間
HOON_N = 2  # 初めに入れておくあたためる回数
# 食洗機と手洗いの水道代・電気代くらべ（static/tearai.js）：食洗機の標準食器点数ごとに、手洗い（日本電機工業会の自主基準の条件。
# パナソニック公式「手洗いVS食洗機 節約シミュレーション」の表。水温20℃、10Lのお湯（約40℃）でつけ置き、流し湯で毎分6Lのすすぎ）と、
# メーカー公表の1回の消費電力量・水量の機種を比べる。手洗いのお湯を沸かすガスの量は、同じ試算の手洗い1回の経費から
# 水道代（上下水道 TEARAI_PW 円/m³）と洗剤代（1本315mL・160円）を引き、ガス単価 TEARAI_PG 円/m³ で割った量。洗剤代はどちらにも含めない
TEARAI = "shokusenki-tearai.html"
# (点数, 手洗いの食器と小物, 手洗いの水量 L, 試算の手洗い1回の経費 円, 洗剤 mL)
TEARAI_HAND = ((6, "食器6点・小物4点", 20, 16.2, 1.4), (18, "食器18点・小物12点", 40, 33.4, 4.3),
               (24, "食器24点・小物16点", 51, 42.1, 5.7), (40, "食器40点・小物20点", 75, 62.2, 9.6))
TEARAI_PW, TEARAI_PG, TEARAI_DET = 137 + 125, 222, 160 / 315  # 試算の水道料金＋下水道使用料・都市ガス（円/m³）・洗剤（円/mL）
TEARAI_SRC = "https://panasonic.jp/dish/simulation.html"
TEARAI_FAR = 30  # 本体を取り戻す年数がこれ以上なら「30年以上」（model.html・recalc.js の FAR と同じ）
# 節電の工夫で下がる電気代のページ：東京都環境局「家庭の省エネハンドブック」（2025年版・2026年版で同じ数値。数値の出典は
# 「省エネ性能カタログ2015年夏版」（資源エネルギー庁）と「家庭の省エネ大事典2012年版」（省エネルギーセンター））の年間の省エネ効果（kWh・水道 m³）を、
# このサイトの単価で金額にする（冊子の金額は冊子の単価なので使わない）。ジャンルの節には、同じ大きさの総額1位の機種に替えたときの差も
# （区分の価格のある機種の年間の費用の中央値と総額1位の機種）。(ジャンル id か None, 節の名前, 区分 id, ((工夫, 条件, kWh, 水道 m³), ...))
SETSUDEN = "setsuden-kouka.html"
SETSUDEN_SRC = "https://www.kankyo.metro.tokyo.lg.jp/documents/d/kankyo/2025_handbook_web"
SETSUDEN_TIPS = (
    ("aircon", "エアコン", "k22", (
        ("フィルターをこまめに掃除する（月2回程度）", "目詰まりした2.2kWのエアコンと、掃除したものの比較", 32.0, 0),
        ("冷房の設定温度を27℃から28℃に", "外気温31℃、2.2kW、1日9時間", 30.2, 0),
        ("冷房の時間を1日1時間減らす", "設定温度28℃", 18.8, 0),
        ("暖房の設定温度を21℃から20℃に", "外気温6℃、2.2kW、1日9時間", 53.1, 0),
        ("暖房の時間を1日1時間減らす", "設定温度20℃", 40.7, 0))),
    ("reizouko", "冷蔵庫", "m450", (
        ("設定温度を「強」から「中」に", "周囲の温度22℃（食品の傷みに注意）", 61.7, 0),
        ("壁から間隔をあけて置く", "上と両側が壁に接している場合と、片側だけの場合の比較", 45.1, 0),
        ("ものを詰め込みすぎない", "詰め込んだ場合と、半分にした場合の比較", 43.8, 0),
        ("無駄に開け閉めしない", "旧JISの開閉試験の回数と、その2倍の比較", 10.4, 0),
        ("開けている時間を短くする", "20秒と10秒の比較", 6.1, 0))),
    ("tv", "テレビ", "v50", (
        ("見る時間を1日1時間減らす", "液晶50V型", 28.9, 0),
        ("画面を明るくしすぎない", "液晶50V型の輝度を1割下げた場合", 18.7, 0))),
    ("light", "シーリングライト", "j8", (
        ("蛍光灯の器具をLEDの器具に替える", "68W→34W、年2,000時間", 68.0, 0),
        ("点ける時間を1日1時間減らす", "34WのLEDの器具", 12.4, 0))),
    ("bulb", "LED電球", "e26-60", (
        ("白熱電球をLED電球に替える", "54W→7.5W、年2,000時間", 93.0, 0),)),
    ("rice", "炊飯器", "go55", (
        ("長い時間保温しない", "残った1.5合を4時間保温する場合と、電子レンジで温める場合の比較", 31.0, 0),)),
    ("washer", "洗濯機", "v7", (
        ("まとめて洗う", "定格6kgの洗濯機で、4割ずつ洗う場合と8割で回数を半分にする場合の比較", 5.9, 16.8),)),
    ("toilet", "温水洗浄便座", "storage", (
        ("使わないときはふたを閉める", "貯湯式、冷房の期間は便座の暖房を切る", 34.9, 0),
        ("便座の温度を「中」から「弱」に", "貯湯式、冷房の期間は切る", 26.4, 0),
        ("洗浄水の温度を「中」から「弱」に", "貯湯式", 13.8, 0))),
    (None, "そのほかの家電", None, (
        ("電気カーペットの設定を「強」から「中」に", "3畳用、1日5時間", 186.0, 0),
        ("電気ポットで長い時間保温しない", "2.2L沸かして1.2L使い、6時間保温する場合と、使うときに沸かし直す場合の比較", 107.5, 0),
        ("電気カーペットを部屋に合う大きさに", "3畳用と2畳用の比較（設定「中」、1日5時間）", 89.9, 0),
        ("こたつの設定を「強」から「中」に", "1日5時間", 49.0, 0),
        ("こたつ布団に上掛けと敷き布団を使う", "こたつ布団だけの場合との比較（1日5時間）", 32.5, 0),
        ("デスクトップのパソコンを使う時間を1日1時間減らす", "ノートパソコンでは5.5kWh", 31.6, 0),
        ("ドライヤーを使う時間を1日1分減らす", "1,200W", 7.3, 0),
        ("掃除機をかける時間を1日1分減らす", "", 5.5, 0))),
)
# 温水洗浄便座の電気代のページ（貯湯式・瞬間式、節電機能を使わない・使う場合。登録データの年間消費電力量の2つの値）
BENZA = "benza-denkidai.html"
# 白熱電球からLED電球に替えたときの電気代のページ。白熱電球の消費電力はパナソニックの LED電球カタログ（2026年版）の
# 年間電気代比較の値：E26 は JIS規格 一般照明用電球 40形36W・60形54W・100形90W、E17 は同社ミニクリプトン電球60形54W
# （どれも年2,000時間・31円/kWh で、同じ計算＝54W は約3,348円・90W は約5,580円）。確かめられない区分（E17 40形・40W形未満）は載せない
LED = "led-denkidai.html"
# 方式で変わる電気代のページ：genre.json の filters のうち方式を表すもの（ジャンル id, filters の key）。
# 区分ごとに、方式ごとの機種が HOUSHIKI_MIN 以上あり、2方式以上そろう区分だけ載せる
HOUSHIKI = "houshiki-denkidai.html"
HOUSHIKI_FIELDS = (("freezer", "cooling"), ("reizouko", "cooling"), ("dehumidifier", "method"), ("tv", "oled"),
                   ("aircon", "voltage"), ("rice", "heating"), ("microwave", "oven_kwh"))
HOUSHIKI_MIN = 3
# filters に全部の方式の選択肢がない列は、models.csv の列から直接（ジャンル id, 列, 方式の名前, 登録データの値→表示名）
HOUSHIKI_COLS = (("ecocute", "tank_type", "タンクの形", {"一缶式": "一缶式", "多缶式": "薄型（多缶式）"}),
                 ("bulb", "color", "光の色", {"電球色": "電球色", "温白色": "温白色", "白色": "白色", "昼白色": "昼白色", "昼光色": "昼光色"}))
# 機能で変わる電気代のページ：（ジャンル id, models.csv の列, 名前, 登録データの値→表示名）。「あり・なし」が両方書かれている列だけ
KINOU = "kinou-denkidai.html"
KINOU_FIELDS = (("reizouko", "ice", "自動製氷", {"あり": "自動製氷つき", "なし": "自動製氷なし"}),
                ("reizouko", "french", "観音開き", {"あり": "観音開き", "なし": "観音開きでない"}),
                ("reizouko", "inverter", "インバーター", {"あり": "インバーターつき", "なし": "インバーターなし"}),
                ("freezer", "inverter", "インバーター", {"あり": "インバーターつき", "なし": "インバーターなし"}),
                ("tv", "resolution", "解像度", {"2K未満": "2K未満", "2K": "2K", "4K": "4K", "8K": "8K"}),
                ("tv", "speed", "倍速", {"倍速": "倍速", "ノーマル": "ノーマル"}),
                ("tv", "tuner2", "ダブルチューナー", {"あり": "ダブルチューナー", "なし": "ダブルなし"}),
                ("rice", "pressure", "圧力（IH式）", {"あり": "圧力IH", "なし": "圧力なしのIH"}),
                ("microwave", "inverter", "インバーター", {"あり": "インバーターつき", "なし": "インバーターなし"}),
                ("toilet", "dryer", "温風乾燥", {"あり": "温風乾燥つき", "なし": "温風乾燥なし"}),
                ("toilet", "lid", "ふたの自動開閉", {"あり": "ふた自動開閉", "なし": "ふた自動開閉なし"}),
                ("toilet", "deodor", "脱臭", {"あり": "脱臭つき", "なし": "脱臭なし"}),
                # お湯はりの種類（models.csv の bath＝メーカー公式で確かめて手で書く列。genre.json の filters の bath と同じまとめ方。空欄は数えない）
                ("ecocute", "bath", "お湯はりの種類", {"フルオート": "フルオート", "オート": "オート", "セミオート": "オート",
                                                    "エコオート": "オート", "給湯専用": "給湯専用"}))
LED_INC = {"e26-40": (36, "JIS規格 一般照明用電球 40形"), "e26-60": (54, "JIS規格 一般照明用電球 60形"),
           "e26-100": (90, "JIS規格 一般照明用電球 100形"), "e17-60": (54, "ミニクリプトン電球 60形")}
LED_SRC = "https://panasonic.jp/content/dam/panasonic/jp/ja/catalog/pdf/ledlamp.pdf"
# LED電球の寿命と費用のページ：区分ごとに、登録データの定格寿命（時間）を JUMYOU_BANDS の帯（この時間以上を次の帯に）に分け、
# 帯ごとの機種が JUMYOU_MIN 以上で2帯以上そろう区分だけ。寿命の年数＝定格寿命÷年間の点灯時間（genre.json の annual_kwh_from_watts）
LED_JUMYOU = "led-jumyou.html"
JUMYOU_BANDS = (40000, 45000)
JUMYOU_MIN = 3
KADEN_MONTH_SKIP = ("reizouko", "tv", "aircon")
# ガスコンロのガス代（都市ガスとLPガス）のページ。登録の年間ガス消費量は都市ガス13A（45MJ/m³）の値なので、
# LPガスは data/heating.json の発熱量（暖房の燃料代くらべと同じ）で同じ熱量のm³に直し、同じページの LPガスの単価を掛ける
GASU = "gasconro-gasudai.html"
GASU_MIN = 3
# 1回あたりの電気代・水道代のページ（回数で決まるジャンル＝genre.json の usage。洗濯機・食洗機・衣類乾燥除湿機）。
# 載っている機種（価格のない機種も）が IKKAI_MIN 以上の区分ごとに、1回の電気代・水道代の最小・中央値・最大と、総額1位の1回の費用
IKKAI = "ikkai-denkidai.html"
IKKAI_MIN = 3
# 機種ページの下部から1つだけリンクする、そのジャンルだけの「電気代は1時間・1か月・1回いくら？」のページ（GENRE_EXPLAIN にあるもの）
MODEL_Q_PAGES = (EAKON, REIZOUKO_MONTH, TERE, SUIHAN, RENJI, BENZA, LED, GASU)
# 機種ページの下部から1つだけリンクする、大きさの選び方のページ（GENRE_EXPLAIN のキー。「冷蔵庫 何リットル 何人」「エアコン 何畳」で来る人向け）。
# 検索の多い問いに答えるページなのに、ジャンルのトップ・区分ページ・選び方からしかたどれず被リンクが6〜11だった（2026-12-24）
MODEL_SIZE_KEYS = ("ninzu", "ninzu_w", "ninzu_e", "ninzu_r", "ninzu_rice", "heya", "heya_j", "heya_l", "tv_size")
# 機種ページの下部から1つだけリンクする、そのジャンルの「どっちが安い？」の解説ページ（GENRE_EXPLAIN のキー）。候補が複数あるジャンルは
# 型番から決まる1つ（機種ごとに散らす）。「冷房 暖房 電気代 どっち」「ドラム式 縦型 電気代」などで来る人向けなのに被リンクが9〜16だった（2026-12-24）
MODEL_TOPIC_KEYS = {"aircon": ("reibou", "heating", "teion"), "reizouko": ("reitou", "kaitashi"), "freezer": ("kaitashi",),
                    "rice": ("hoon",), "microwave": ("hoon",), "dishwasher": ("tearai",), "washer": ("doramu",), "bulb": ("jumyou_led",)}
# ドラム式と縦型の洗濯機のページ：縦型の区分と同じ容量の幅（定格洗濯容量 kg。縦型の区分 id）で、ドラム式の機種も分けて比べる。
# 方式ごとに HOUSHIKI_MIN 機種以上ある幅だけ。乾燥は genre.json の filters の dry_method の表示名（ヒートポンプ・ヒートポンプなし）で
DORAMU = "doramu-tategata.html"
# 効率（APF）で変わる電気代のページ：（ジャンル id, models.csv の列, 名前, 帯の区切り（小数1桁の値で、この値以上を次の帯に））。
# 区分ごとに、帯ごとの機種が HOUSHIKI_MIN 以上で2帯以上そろう区分だけ（method_groups）
APF = "apf-denkidai.html"
# (ジャンル, 列, 名前, 区切り[, 単位])。単位のある効率（照明の lm/W）は整数で区切り、帯の名前は「100〜120未満」の形
APF_FIELDS = (("aircon", "apf", "APF（通年エネルギー消費効率）", (5.0, 5.5, 6.0, 6.5, 7.0)),
              ("ecocute", "efficiency", "年間給湯保温効率", (3.0, 3.3, 3.6, 3.9)),
              ("light", "efficiency", "エネルギー消費効率", (100, 120, 140, 160), "lm/W"),
              ("bulb", "efficiency", "エネルギー消費効率", (100, 115, 130, 145), "lm/W"))
# 寒い日の暖房能力のページ：エアコンの区分ごとに、低温暖房能力（外気2℃。登録データ）を1kWごとの幅に分け、
# 載っている機種（価格のない機種も）が TEION_MIN 以上の幅が2つ以上ある区分だけ。上限のない区分（6.3kW以上）は大きさが混ざるので除く
TEION = "danbou-nouryoku.html"
TEION_MIN = 3
# 大きいほど電気代は安い？のページ：（ジャンル id, 容量の幅 L）。載っている機種（価格のない機種も）が OOKISA_MIN 以上の幅だけ
OOKISA = "ookisa-denkidai.html"
OOKISA_GENRES = (("reizouko", 50), ("freezer", 50))
OOKISA_MIN = 5
# 省エネ基準を満たす機種と満たさない機種のページ：一括CSVの「省エネ基準達成率」（fill_fields の achieve）が100%以上か未満かで、
# 区分ごとに分ける。目標年度は一括CSVの「省エネラベリング制度・目標年度」（ジャンルの全行で同じ。2026-12 の CSV で確認）
KIJUN = "kijun-tassei.html"
KIJUN_YEAR = {"aircon": 2027, "tv": 2026, "reizouko": 2021, "freezer": 2021, "ecocute": 2025, "light": 2020,
              "bulb": 2027, "rice": 2008, "microwave": 2008, "toilet": 2012}
KIJUN_MIN = 3  # 満たす・満たさないの両方に、載っている機種がこれ以上ある区分だけ
# 冷凍室の大きさと電気代のページ：冷蔵庫の容量の区分ごとに、冷凍室の容量（一括CSVの fill_fields）を REITOU_STEP L ごとの幅に分け、
# 載っている機種（価格のない機種も）が REITOU_MIN 以上の幅が2つ以上ある区分だけ
REITOU = "reitoushitsu.html"
REITOU_STEP = 20
REITOU_MIN = 5
# 冷蔵庫＋冷凍庫の2台と、大きい冷蔵庫1台のページ：冷蔵庫・冷凍庫の上限のある区分ごとの総額1位を組み合わせ、
# 合わせた容量以上・KAITASHI_SLACK L 以内の価格のある冷蔵庫の総額1位と比べる。年数はどちらも冷蔵庫の使用年数
KAITASHI = "reitouko-kaitashi.html"
KAITASHI_SLACK = 50
SHIN = "shin-kishu.html"  # 新しく掲載された機種の総額の順位
# 家電のCO2排出量のページ：電気のジャンルの区分ごとに、年間消費電力量（使用回数のジャンルは初期値の回数）× 全国平均係数。
# 係数は環境省・経済産業省「電気事業者別排出係数（特定排出者の温室効果ガス排出量算定用）－R6年度実績－」（R8.1.9公表、R8.7.23一部追加・更新）の
# 全国平均係数 0.000423 t-CO2/kWh（policies.env.go.jp/earth/ghg-santeikohyo/files/calc/r08_denki_coefficient_rev3.pdf で確認）。載っている機種が CO2_MIN 以上の区分だけ
CO2 = "kaden-co2.html"
CO2_KG = 0.423  # kg-CO2/kWh
CO2_SRC = "環境省・経済産業省「電気事業者別排出係数」R6年度実績の全国平均係数（0.000423t-CO2/kWh、令和8年1月公表）"
CO2_SRC_URL = "https://policies.env.go.jp/earth/ghg-santeikohyo/calc.html"
CO2_MIN = 5
# 電気料金単価の計算のページ（static/tanka.js）：明細の請求額・基本料金・使用量から単価を出し、ほかのページと同じキーに保存する。
# 表は、ジャンルごとに価格のある機種が最も多い区分（上限のない区分は使わない）の総額1位の年間電気代（ガス代）を、初期値とこの単価で
TANKA = "denki-tanka.html"
# 総額1位の入れ替わりのページ：区分ごとに、ビルドの日までの IREKAWARI_DAYS 日の各日の総額1位（その日までの最後の価格。STALE_DAYS より古い価格は使わない。
# 電気代などは初期値）。最後の日はランキングと同じ1位になる
IREKAWARI = "ichii-irekawari.html"
IREKAWARI_DAYS = 14
# 機種を選んで比べるページ（static/kurabe.js）：同じ区分から3機種まで選び、本体・年間の費用・総額・順位と仕様を1つの表で並べる。
# 機種の値は <ジャンル>/class/<区分>.json（機種ページの「ほかの機種と比べる」と共通）。価格のある機種が2つ以上の区分だけ
KURABE = "kishu-hikaku.html"
# 店で見つけた価格で総額の順位を調べるページ（static/mise.js）：型番（models.json）と本体価格を入れると、同じ区分の価格のある機種の中での総額の順位と、
# 総額1位・3位以内・10位以内に入る本体価格の上限。区分の機種は <ジャンル>/class/<区分>.json、家電ごとの単価・年数は機種を選んで比べるページと同じ（kurabe_data の js）
MISE = "mise-kakaku.html"
MISE_TOPS = (1, 3, 10)
# 置き場所の寸法で探すページ（static/sunpou.js）：genre.json の place_filter のジャンルで、幅・奥行・高さ（cm）を入れると、
# メーカー公式の本体の寸法（models.csv の size）がその中に収まる価格のある機種を総額の安い順に並べる。大きさの分かる価格のある機種が SUNPOU_MIN 以上のジャンルだけ。
# place_filter のないジャンルも genre.json に sunpou_size（どの部分の寸法かの説明。エコキュートの貯湯ユニットなど）があれば載せる
SUNPOU = "sunpou-sagasu.html"
SUNPOU_MIN = 5
# 視聴距離からテレビのサイズを選ぶページ（static/tv_size.js）：見る距離（m）と画質を入れると、近づいて見られる距離（画面の高さ×倍率。
# 倍率は genre.json の tv の guide_table と同じパナソニック公式の説明）に収まる画面サイズを大きい順に、サイズごとの総額1位と並べる
TV_SIZE = "terebi-size.html"
TV_SIZE_K = (1.5, 3.0)  # 画面の高さの何倍まで近づけるか（4K、ハイビジョン・フルHD）。static/tv_size.js の K と同じ
TV_SIZE_RES = (("4K", "8K"), ("2K", "2K未満"))  # 登録データの解像度の、4K・ハイビジョンの側
TV_SIZE_H = 2.54 * 9 / (16 ** 2 + 9 ** 2) ** 0.5  # 16:9 の画面の、1V型あたりの高さ（cm）
TV_SIZE_D = 1.5  # 初めに入れておく距離（m）
TV_SIZE_ROWS = 8  # 表に出すサイズの数（収まるサイズの大きい順）
# 部屋の広さからエアコンを選ぶページ（static/heya.js）：畳数を入れると、genre.json の aircon の guide_table（冷房能力と畳数のめやす）で
# その広さに足りる冷房能力の帯を小さい順に HEYA_ROWS まで、帯ごとの総額1位と並べる。帯＝表の行（「～3.6kW」は前の行より大きく3.6kW以下）
HEYA = "heya-eakon.html"
HEYA_T = 8  # 初めに入れておく畳数
HEYA_ROWS = 5  # 表に出す帯の数。static/heya.js の ROWS と同じ
# 人数から冷蔵庫の容量を選ぶページ（static/ninzu.js）：人数を入れると、genre.json の reizouko の guide_table の lead に書いた
# パナソニック公式の計算式（1人あたり○L×人数＋常備品○～○L＋予備○L）で容量の目安を出し、目安の範囲に入る機種を総額の安い順に並べる
NINZU = "ninzu-reizouko.html"
NINZU_N = 2  # 初めに入れておく人数
NINZU_MAX = 6  # 選べる人数の上限（guide_table の目安一覧表が6人以上まで）
NINZU_ROWS = 5  # 表に出す機種の数。static/ninzu.js の ROWS と同じ
# 人数から洗濯機の容量を選ぶページ（static/ninzu_sentaku.js）：人数を選ぶと、genre.json の washer の guide_table の lead に書いた
# パナソニック公式の目安（1.5kg×人数＋1kg以上）で必要な容量を出し、その容量以上の機種を総額（電気代＋水道代）の安い順に並べる
NINZU_W = "ninzu-sentakuki.html"
NINZU_W_N = 4  # 初めに入れておく人数
NINZU_W_MAX = 6  # 選べる人数の上限
# 人数からエコキュートのタンク容量を選ぶページ（static/ninzu_eco.js）：人数を選ぶと、genre.json の ecocute の guide_table
# （三菱電機公式の家族の人数とタンク容量のめやす）の行から要るタンク容量（行のいちばん小さい容量）を出し、それ以上の機種を総額の安い順に
NINZU_E = "ninzu-ecocute.html"
NINZU_E_N = 4  # 初めに入れておく人数
NINZU_E_TOL = 0.97  # 表示の容量と登録の容量の差を見込む割合（180L の機種は登録177L）。static/ninzu_eco.js の TOL と同じ
# 部屋の広さから衣類乾燥除湿機を選ぶページ（static/heya_joshitsu.js）：畳数と木造・鉄筋を選ぶと、genre.json の dehumidifier の
# guide_table（パナソニック公式の部屋の広さと除湿能力のめやす）の行から要る除湿能力（行の下限 L/日）を出し、それ以上の機種を総額の安い順に
HEYA_J = "heya-joshitsuki.html"
HEYA_J_T = 8  # 初めに入れておく畳数
HEYA_J_KIND = 0  # 初めの建物（0＝木造・1＝鉄筋）
HEYA_J_JOU = (6, 8, 10, 12, 14, 16, 18, 20, 22)  # 選べる畳数（木造の表の上限23畳未満まで）
# 部屋の広さからシーリングライトを選ぶページ（static/heya_light.js）：畳数を選ぶと、genre.json の light の guide_table
# （日本照明工業会の畳数の表示と明るさの範囲）の行の明るさの下限以上の機種を総額の安い順に並べる
HEYA_L = "heya-shoumei.html"
HEYA_L_T = 8  # 初めに入れておく畳数
# 部屋ごとのエアコンと照明のページ（static/madori.js）：部屋ごとに畳数を選ぶと、部屋の広さからエアコン（heya_data）の足りる冷房能力の
# いちばん小さい帯の総額1位と、部屋の広さから照明（heya_l_data）の目安の明るさ以上の総額1位を部屋ごとに並べて合計する（2つのページと同じ
# データ・選び方）。照明の目安の表より広い部屋は照明を出さない。本体最安の機種だけで選んだ場合との差も
MADORI = "heya-matome.html"
MADORI_ROOMS = (12, 6, 6, 0, 0)  # 初めに入れておく部屋の畳数（0＝なし）。欄の数＝この数
MADORI_JOU = (4.5, 6, 8, 10, 12, 14, 16, 18, 20)  # 選べる畳数
# 人数から電子レンジの庫内容量を選ぶページ（static/ninzu_renji.js）：人数を選ぶと、genre.json の microwave の guide_table
# （アイリスオーヤマ公式の家族の人数と庫内容量のめやす）の行の容量の範囲に入る機種を総額の安い順に並べる
NINZU_R = "ninzu-denshirenji.html"
NINZU_R_N = 2  # 初めに入れておく人数
# お茶碗の杯数から炊飯器を選ぶページ（static/ninzu_rice.js）：1回に炊くお茶碗の杯数を選ぶと、genre.json の rice の guide_table の lead
# （パナソニック公式「0.5合がお茶碗約1杯分」）で合に直し、炊飯容量（L を RICE_GOU_L で1合として合に直した値）が足りる機種を総額の安い順に
NINZU_RICE = "ninzu-suihanki.html"
NINZU_RICE_HAI = 6  # 初めに入れておく杯数（3合）
NINZU_RICE_MAX = 20  # 選べる杯数の上限（10合＝1升）
RICE_GOU_L = 0.18  # 1合の容量 L（メーカーの仕様表の 0.54L＝3合・1.0L＝5.5合・1.8L＝1升）。合に直した値を JS に渡す
# 今の家電の電気代を型番で調べるページ（static/kata.js）：data/kata.json（scripts/make_kata.py が一括CSVの全掲載分から作る）の型番を
# 欄に触れたときに読み込み、見つかった機種の年間消費電力量と大きさを買い替えの計算欄（static/swap.js）に入れる
KATA = "kata-denkidai.html"
KATA_JSON = "kata.json"
KATA_FROM_N = 10  # 「○年〜」と書く掲載年：その年に掲載された機種がこの数以上ある最も古い年
SUNPOU_N = 20  # 表に出す機種の数（JS と同じ値）
SHIN_DAYS = 183  # ビルドの日からこの日数以内に省エネ型製品情報サイトに掲載された機種を「新しい機種」とする
SHIN_N = 5  # 区分ごとに載せる新しい機種の数（総額の安い順）
DORAMU_BANDS = (("7kg以下", 0, 7, "v7"), ("7.5〜9kg", 7.5, 9, "v9"), ("10kg以上", 10, 999, "v10"))
KEISAN_MIN = 10  # 載っている機種がこれ以上の区分だけ選べるようにする
# 本体価格の動きのページ：表示している最安値（店が替わったものも含む）を、UGOKI_DAYS 日前ごろ（UGOKI_DAYS〜2倍の日数前の最後の記録）と比べる。
# 最新の価格が全体で最も新しい日付から UGOKI_FRESH 日以内の機種だけ（期間をそろえるため）。UGOKI_RATE 以上の変化を「下がった・上がった」と数える
UGOKI = "kakaku-ugoki.html"
UGOKI_DAYS = 7
UGOKI_FRESH = 3
UGOKI_RATE = 0.03
UGOKI_MIN = 5  # 比べられた機種がこれ未満の区分は載せない
# 区分ごとの総額の差のページ：価格のある機種が HABA_MIN 以上の区分ごとに、総額1位と総額の中央値の差、1位の総額から HABA_NEAR 以内の機種の数
HABA = "sougaku-haba.html"
HABA_MIN = 5
HABA_NEAR = 0.1
# 元が取れる年数の計算のページ（static/motodori.js）：2機種の本体価格と年間消費電力量から、本体の差額を電気代の差で取り戻す年数。
# このサイトの機種（電気のジャンルで回数で決まらないもの。<ジャンル>/class/<区分>.json）からも選べる
MOTO = "motodori-keisan.html"
MOTO_YEARS = (1, 3, 5, 10, 15, 20)  # 総額の表に出す年数（家電の使用年数の初期値も足す）
# 解説・計算ツールの一覧のページ。メニュー（base.html）には解説・計算のページを1つずつ並べず、ここへの1項目だけにする
# （2026-12-23 ユーザーの指示。新しい解説・計算のページはメニューに足さず、ここ・トップの入口・関係するページからリンクする）
TOOLS = "kaisetsu.html"
# 一覧のページの「計算する」「データで見る」の入口の順（templates/_features.html のキー）
TOOL_CALC = ("keisan", "tanka", "kurabe", "mise", "sunpou", "heya", "ninzu", "ninzu_w", "ninzu_e", "ninzu_r", "ninzu_rice", "heya_j",
             "heya_l", "madori", "tv_size", "hoon", "tearai", "moto", "kata", "kaikae", "uchi", "hitori", "futari", "kazoku", "heating")
TOOL_DATA = ("reversal", "scatter", "nensu", "nenbetsu", "eco", "yosan", "souba", "haba", "kataochi", "shin", "hoshi", "kijun",
             "co2", "saizu", "ookisa", "reitou", "kaitashi", "ninki", "nesagari", "ugoki", "irekawari", "reibou", "teion",
             "eakon", "reizo_month", "tere", "suihan", "renji", "benza", "gasu", "led", "jumyou_led", "houshiki", "kinou",
             "apf", "kaden_month", "ikkai", "doramu", "setsuden", "cost_ranking")
# 解説・計算のページの下の「関係する計算・データ」：入口の数と、関係するジャンルがこれより多い入口は「全体の入口」とみなす
REL_TOOLS_N = 6
REL_TOOLS_BROAD = 4
REL_MARK = "<!--RELTOOLS-->"
GUIDE ="erabikata.html"  # ジャンルごとの選び方のページ（<ジャンル>/erabikata.html。文章は短く固定、数字は毎日のデータから）
GUIDE_MIN = 2  # 価格のある機種がこれ未満の区分は、選び方の表に載せない
KAIKAE_MIN_RATE = 0.05  # 買い替え：年間電気代の変化がこの割合未満なら「ほとんど変わらない」
HALF_MIN = 10  # 「安い半分と高い半分」の比較に使う区分の最小機種数
DEFAULT_RATE = 31  # 電気料金単価の初期値（円/kWh）
FLIP_RATES = (25, DEFAULT_RATE, 40)  # 逆転のページの「単価で1位は変わるか」で比べる電気料金単価（円/kWh）
MAKER_TOP_RANK = 10  # メーカー比較：区分ごとの総額の上位この順位までに入る機種の数を数える
MAKER_MIN = 5  # メーカー別のページ（<ジャンル>/maker/<メーカー>.html）：価格のある機種がこれ未満のメーカーは作らない
BRAND_MIN = 2  # ジャンルをまたいだメーカーのページ（maker/<メーカー>.html）：メーカー別のページがこの数のジャンル以上にあるメーカーだけ
VS_MAKERS = 3  # メーカーどうしの比較のページ（<ジャンル>/maker/<A>-vs-<B>.html）：価格のある機種の多い上位この数のメーカーの組だけ作る（ページを増やしすぎない）
MAKER_TOP_N = 20  # メーカー別のページ：区分ごとに載せる機種の数（総額の安い順。残りは区分ページで）
# メーカー別のページのURLに使う名前。英字のメーカー名は小文字にして記号をハイフンにする。
# ここにない日本語のメーカー名はページを作らない（ビルドのログに出るので、出たら足す）
MAKER_SLUGS = {
    "パナソニック": "panasonic", "東芝": "toshiba", "三菱電機": "mitsubishi", "シャープ": "sharp", "日立": "hitachi",
    "ハイセンス": "hisense", "ハイアール": "haier", "アイリスオーヤマ": "irisohyama", "ヤマダホールディングス": "yamada",
    "ニトリ": "nitori", "インタックSPS": "intac", "ツインバード": "twinbird", "ウィンコド": "wincod", "山善": "yamazen",
    "エスケイジャパン": "skjapan", "アズマ": "azuma", "ダイキン工業": "daikin", "ゼネラル": "fujitsu-general",
    "コロナ": "corona", "三菱重工": "mhi", "ソニー": "sony", "ユニテク": "unitech", "三ツ星貿易": "mitsuboshi",
    "日本ゼネラル・アプラィアンス": "nga", "タイガー魔法瓶": "tiger", "アサヒ衛陶": "asahi-eito", "ジャニス": "janis",
    "ドウシシャ": "doshisha", "ホタルクス": "hotalux", "オーデリック": "odelic", "大光電機": "daiko",
    "コイズミ": "koizumi-lighting", "ビックアイデア": "bigidea", "レインボー合同会社": "rainbow", "長府製作所": "chofu",
    "APEX、QUALL": "apex-quall", "セキスイ": "sekisui", "ハウステック": "housetec", "リンナイ": "rinnai", "パロマ": "paloma",
}

# メーカー別・シリーズ別・ジャンルをまたいだメーカーのページの title・見出しに出すメーカー名（URL名 → 名前）。
# 登録データの英字・社名より、検索で打たれる言い方にする（「ZOJIRUSHI」→「象印」、「ダイキン工業」→「ダイキン」）。
# ここにないメーカーは登録データの名前を全角・半角だけそろえて出す（「ＬＧ」→「LG」）
MAKER_LABELS = {
    "zojirushi": "象印", "haier": "ハイアール", "daikin": "ダイキン", "tiger": "タイガー", "takizumi": "瀧住",
    "ohm": "オーム電機", "maxzen": "maxzen", "yamada": "ヤマダ",
}


# メーカー別・メーカー×区分・メーカーどうしの比較・ジャンルをまたいだメーカーのページの title・h1・description で、
# メーカー名のあとに括弧で添える別の言い方（URL名 → 言い方）。英字のブランドは検索で打たれるカタカナの読み
# （「アクア 冷蔵庫」「マクスゼン テレビ」）、社名が変わったメーカーは旧社名（2026-01-01 に富士通ゼネラル→ゼネラル）。
# 読みは各社の社名・公式の表記で確かめたものだけ。機種ページの title には使わない（mlabel のまま）
MAKER_ALT = {
    "aqua": "アクア", "maxzen": "マクスゼン", "comfee": "コンフィー", "siroca": "シロカ", "lixil": "リクシル",
    "orion": "オリオン", "yazawa": "ヤザワ", "swan": "スワン", "haier": "Haier", "hisense": "Hisense",
    "fujitsu-general": "旧富士通ゼネラル",
}


def maker_full(mk):
    """メーカーのページの title・h1 に出す名前（「AQUA（アクア）」。MAKER_ALT にないメーカーは名前のまま）"""
    alt = MAKER_ALT.get(mk.get("slug") or "")
    return f"{mk['name']}（{alt}）" if alt else mk["name"]


def maker_label(name):
    """メーカー名 → ページの title・見出しに出す名前（MAKER_LABELS）"""
    return MAKER_LABELS.get(maker_slug(name) or "", maker_key(name))


def maker_key(name):
    """メーカー名の全角・半角の違いをなくした比較用の名前（「ＡＱＵＡ」と「AQUA」を同じにする）"""
    return unicodedata.normalize("NFKC", name).strip()


def maker_slug(name):
    """メーカー名 → URLに使う名前（作れなければ None）"""
    k = maker_key(name)
    if k in MAKER_SLUGS:
        return MAKER_SLUGS[k]
    if k.isascii():
        s = re.sub(r"[^a-z0-9]+", "-", k.lower()).strip("-")
        return s or None
    return None


def amazon_url(m, tag=""):
    """Amazon の検索リンク（メーカー名＋型番）。Amazon の価格は取得・記録・表示しない（アソシエイトの規約）"""
    q = {"k": f"{m['maker']} {(m.get('query') or m['model'])}"}
    if tag:
        q["tag"] = tag
    return "https://www.amazon.co.jp/s?" + urllib.parse.urlencode(q)


def yahoo_url(url, aff=""):
    """Yahoo!ショッピングの商品リンク。aff（環境変数 VC_AFFILIATE_ID。「…&vc_url=」で終わるURL）があれば、
    ID を設定する前に取得した普通のリンクも、API が返すものと同じ形のアフィリエイトリンクにする"""
    if url and aff.endswith("vc_url=") and urllib.parse.urlsplit(url).netloc == "store.shopping.yahoo.co.jp":
        return aff + urllib.parse.quote(url, safe="")
    return url


def rakuten_url(m, a_id=""):
    """楽天市場の検索リンク（メーカー名＋型番）。a_id があれば、もしもアフィリエイトの転送URLで包む。
    p_id・pc_id・pl_id は、もしもの楽天市場プロモーションの値（2026-12-15 に転送を確認）。
    もしもの規約は広告リンクの無断改変を禁じているため、URL の自動生成の許可を得るまで a_id は入れない。"""
    word = f"{m['maker']} {(m.get('query') or m['model'])}".replace("/", " ")
    url = f"https://search.rakuten.co.jp/search/mall/{urllib.parse.quote(word, safe='')}/"
    if not a_id:
        return url
    q = {"a_id": a_id, "p_id": "54", "pc_id": "54", "pl_id": "616", "url": url}
    return "https://af.moshimo.com/af/c/click?" + urllib.parse.urlencode(q)


def asset_version():
    h = hashlib.sha1()
    for f in sorted((ROOT / "static").glob("*")):
        h.update(f.read_bytes())
    return h.hexdigest()[:8]


def yen(n):
    return f"{int(round(n)):,}"


def cost_cmp(xs, ranked):
    """そのページの機種（xs）と区分の全機種（ranked）の年間の費用の中央値。
    2機種未満か、区分の全機種と同じ並び（比べる意味がない）なら None"""
    if len(xs) < 2 or len(xs) >= len(ranked):
        return None
    med = statistics.median(m["annual_cost"] for m in xs)
    allm = statistics.median(m["annual_cost"] for m in ranked)
    return {"n": len(xs), "med": med, "all": allm, "diff": round(allm) - round(med)}


def ey(v, d=0, a=0, inv=False, w=0, hs=False, nr=False):
    """単価に比例する金額（電気代）。static/saved_rate.js が保存した単価で書き換える。
    d は小数の桁（0＝「1,234」）。data-v は初期値の単価での丸める前の値。
    a は単価で変わらない足し算の分（本体価格など。表示は v＋a、書き換えは v×比＋a）、
    inv は単価に反比例する値（電気代の差で取り戻す年数・月数。書き換えは v÷比）、
    w は水道料金単価に比例する分（初期値の水道単価での水道代。書き換えは保存した kc:water との比。script の data-w が要る）
    hs は1日の使用時間に比例する値（ページの select.sr-h の時間÷初期値の時間を掛ける）、nr は単価で変わらない値（kWh など。hs と組で使う）"""
    from markupsafe import Markup
    x = v + a + w
    t = yen(x) if d == 0 else f"{x:.{d}f}"
    extra = (f' data-a="{a:.6g}"' if a else "") + (' data-i="1"' if inv else "") + (f' data-w="{w:.6g}"' if w else "") + (' data-hs="1"' if hs else "") + (' data-nr="1"' if nr else "")
    return Markup(f'<span class="sr-v" data-v="{v:.6g}" data-d="{d}"{extra}>{t}</span>')


def eyr(rate):
    """単価の表示（static/saved_rate.js が保存した単価に書き換える）"""
    from markupsafe import Markup
    return Markup(f'<span class="sr-r">{num(rate)}</span>')


def eyw(rate):
    """水道料金単価の表示（static/saved_rate.js が保存した kc:water に書き換える）"""
    from markupsafe import Markup
    return Markup(f'<span class="sr-rw">{num(rate)}</span>')


def ey_list(xs):
    """機種ごとの金額の並び（saved_rate.js が中央値・最小・最大を出し直す .sr-t の行の data-te・data-tw）"""
    return " ".join(f"{x:.4g}" for x in xs)


def sen(n):
    """1時間の電気代など1円前後の金額（0.93 → 0.93、1.55 → 1.6）。1円未満は小数2桁、それ以上は1桁"""
    return f"{n:.2f}" if n < 1 else f"{n:,.1f}"


def mhour(m, gid, rate, wh=None):
    """機種の1時間の電気代の文（機種ページの description。「型番 電気代 1時間」で来る人向け）。エアコンは冷房・暖房の期間の平均
    （eakon-1jikan.html と同じ JIS の期間）、テレビは年間÷基準の視聴時間（terebi-denkidai.html と同じ）、照明・LED電球は年間÷点灯時間"""
    try:
        if gid == "aircon":
            c, h = float(m.get("cool_kwh") or 0), float(m.get("heat_kwh") or 0)
            if c and h:
                return (f"冷房1時間約{c / EAKON_COOL_DAYS / EAKON_HOURS * rate:.1f}円・"
                        f"暖房1時間約{h / EAKON_HEAT_DAYS / EAKON_HOURS * rate:.1f}円")
        elif gid == "tv" and m.get("annual_kwh"):
            return f"1時間約{float(m['annual_kwh']) / TERE_HOURS * rate:.1f}円"
        elif wh and m.get("annual_kwh"):
            return f"点灯1時間約{sen(float(m['annual_kwh']) / wh * rate)}円"
    except (TypeError, ValueError):
        pass
    return ""


# 1日で費用を見せる、いつも電源の入っている家電（機種ページの年間の費用の下の「1日 約○円」）
PER_DAY = {"reizouko", "freezer", "ecocute", "toilet"}


def mper(m, gid, wh=None, usage=None):
    """機種ページの年間の費用の下に出す、短い単位の費用の並び [(言葉, 電力量kWh, 水量L)]。エアコンは冷房・暖房の1時間（mhour と同じ JIS の期間）、
    テレビは1時間（基準の視聴時間）、照明・LED電球は点灯1時間、回数のジャンルは1回（電気＋水道）、いつも電源の入っている家電は1日。
    金額は電力量×単価（＋水量×水道単価）で、入力した単価では recalc.js が .n-per を書き直す"""
    try:
        if gid == "aircon":
            c, h = float(m.get("cool_kwh") or 0), float(m.get("heat_kwh") or 0)
            if c and h:
                return [("冷房1時間", c / EAKON_COOL_DAYS / EAKON_HOURS, 0), ("暖房1時間", h / EAKON_HEAT_DAYS / EAKON_HOURS, 0)]
        elif gid == "tv" and m.get("annual_kwh"):
            return [("1時間", float(m["annual_kwh"]) / TERE_HOURS, 0)]
        elif wh and m.get("annual_kwh"):
            return [("点灯1時間", float(m["annual_kwh"]) / wh, 0)]
        elif usage and m.get("kwh_per_use") is not None:
            return [("1回", float(m["kwh_per_use"]), float(m.get("water_per_use") or 0))]
        elif gid in PER_DAY and m.get("annual_kwh"):
            return [("1日", float(m["annual_kwh"]) / 365, 0)]
    except (TypeError, ValueError):
        pass
    return []


def num(n):
    """整数なら小数点なしで表示（261.0 → 261）"""
    return f"{n:g}" if isinstance(n, float) else str(n)


GO_L = 0.18  # 1合＝180mL（炊飯器の「5.5合（1.0L）」「1升（1.8L）」の言い方）


def go_text(v):
    """炊飯容量の L を「5.5合」「1升」に。0.5合きざみに近くない値（0.6L・1.3L など）は None（L のまま出す）"""
    g = v / GO_L
    h = round(g * 2) / 2
    if not h or abs(g - h) > 0.07:
        return None
    return "1升" if h == 10 else f"{h:g}合"


def class_size(v, genre):
    """区分の値（数値）の表示。genre.json の class_go があれば L を合・升に（炊飯器）"""
    if not isinstance(v, (int, float)):
        return "" if v is None else str(v)
    if genre.get("class_go"):
        t = go_text(v)
        if t:
            return t
    return f"{num(v)}{genre.get('class_unit') or ''}"


def spec_rows(specs, models):
    """機種ページの「ほかの機種と比べる」用：仕様の見出し（単位つき）と、機種ごとの値。
    年間消費電力量（年間の費用として比べている）と備考、どの機種にも値がない項目は出さない。値がない機種は空文字"""
    has = lambda m, k: m.get(k) is not None and m.get(k) != ""
    use = [s for s in specs if s["key"] not in ("annual_kwh", "note") and any(has(m, s["key"]) for m in models)]
    return {"sp": [[s["label"], s.get("unit") or ""] for s in use],
            "sv": [[num(m[s["key"]]) if has(m, s["key"]) else "" for s in use] for m in models]}


def _md(d):
    """2026-12-08 → 12/8"""
    return f"{int(d[5:7])}/{int(d[8:10])}"


def price_chart_svg(history, w=400, h=170):
    """価格履歴から折れ線グラフ（SVG）を作る。2日分未満なら空文字。
    横軸は日付（取得していない日は間を空ける）、目盛りは最高値・最安値の点線と最初・最後の日付だけ。
    最安値（最後に付いた日）と最新値に点を打つ"""
    ents = [e for e in history if e.get("price")]
    pts = [(e["date"], e["price"]) for e in ents]
    if len(pts) < 2:
        return ""
    days = [dt.date.fromisoformat(d).toordinal() for d, _ in pts]
    prices = [p for _, p in pts]
    lo, hi = min(prices), max(prices)
    if lo == hi:
        h = 90  # 値が変わっていなければ低いグラフにする
    pad = (hi - lo) * 0.12 or max(hi * 0.05, 1)  # 値が同じなら真ん中に横線
    vlo, vhi = lo - pad, hi + pad
    L, R, T, B = 8, 12, 8, 26  # 余白（左・右・上・下）
    d0, dspan = days[0], (days[-1] - days[0]) or 1

    def x(i):
        return L + (w - L - R) * (days[i] - d0) / dspan

    def y(p):
        return T + (h - T - B) * (vhi - p) / (vhi - vlo)

    line = " ".join(f"{x(i):.1f},{y(p):.1f}" for i, p in enumerate(prices))
    i_lo = max(i for i, p in enumerate(prices) if p == lo)
    i_last = len(prices) - 1
    # 押す・指でなぞると、近い日の価格と店を出す（static/seen.js の chart。点の位置・日付・価格・店）
    hov = json.dumps([[round(x(i), 1), round(y(p), 1), _md(pts[i][0]), p, ents[i].get("shop") or ""]
                      for i, p in enumerate(prices)], ensure_ascii=False, separators=(",", ":"))
    out = [f'<svg viewBox="0 0 {w} {h}" class="chart" role="img" data-pts="{html_escape(hov)}" data-pb="{T},{h - B}" '
           f'aria-label="本体最安値の推移（{_md(pts[0][0])}〜{_md(pts[-1][0])}）。最安 {yen(lo)}円、最新 {yen(prices[-1])}円">']
    for v, cls in ((hi, "hi"), (lo, "lo")) if hi != lo else ((lo, "lo"),):
        yy = y(v)
        out.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{w - R}" y2="{yy:.1f}" class="grid"/>')
        ty = yy - 5 if cls == "hi" or hi == lo else yy + 15
        out.append(f'<text x="{L}" y="{ty:.1f}" class="lbl">{yen(v)}円</text>')
    out.append(f'<polyline points="{line}" class="line"/>')
    if i_lo != i_last:
        out.append(f'<circle cx="{x(i_lo):.1f}" cy="{y(lo):.1f}" r="4" class="dot lo"/>')
    out.append(f'<circle cx="{x(i_last):.1f}" cy="{y(prices[-1]):.1f}" r="4.5" class="dot last"/>')
    out.append(f'<text x="{L}" y="{h - 3}" class="lbl">{_md(pts[0][0])}</text>')
    out.append(f'<text x="{w - R}" y="{h - 3}" class="lbl" text-anchor="end">{_md(pts[-1][0])}</text>')
    out.append("</svg>")
    return "".join(out)


HEAT_BANDS = [{"id": "h30", "label": "〜3.0kW", "min": 0, "max": 3.0},
              {"id": "h40", "label": "3.1〜4.0kW", "min": 3.01, "max": 4.0},
              {"id": "h50", "label": "4.1〜5.0kW", "min": 4.01, "max": 5.0},
              {"id": "h99", "label": "5.1kW〜", "min": 5.01, "max": 999}]
HEAT_KINDS = [{"id": "aircon", "short": "エアコン", "name": "エアコン", "note": "暖房標準能力（外気7℃）のときの消費電力"},
              {"id": "oil", "short": "石油", "name": "石油ストーブ（ファンヒーターなど）", "note": "最大出力のときの灯油＋電気"},
              {"id": "citygas", "short": "都市ガス", "name": "ガスストーブ（都市ガス）", "note": "最大出力のときのガス＋電気"},
              {"id": "lpg", "short": "LPガス", "name": "ガスストーブ（LPガス）", "note": "最大出力のときのガス＋電気"}]


def _pct(xs, p):
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def heating_tables(d):
    """暖房の燃料代くらべ：初期の単価で、種類別の「熱1kWhあたり」と出力帯別の「1時間あたり」の中央値を出す
    （static/heating.js と同じ計算）"""
    P = {k: v["value"] for k, v in d["prices"].items()}

    def per_hour(kind, r):
        if kind == "aircon":
            return r[1] / 1000 * P["elec"]
        if kind == "oil":
            return r[1] * P["kerosene"] + r[2] / 1000 * P["elec"]
        hv = d["heat_value"]["lpg" if kind == "lpg" else "citygas"]
        return r[1] * 3.6 / hv * P["lpg" if kind == "lpg" else "citygas"] + r[2] / 1000 * P["elec"]

    def src(kind):
        return d["gas"] if kind in ("citygas", "lpg") else d[kind]

    rank = []
    for k in HEAT_KINDS:
        v = [per_hour(k["id"], r) / r[0] for r in src(k["id"])]
        rank.append({**k, "n": len(v), "med": statistics.median(v), "lo": _pct(v, 0.1), "hi": _pct(v, 0.9)})
    rank.sort(key=lambda x: x["med"])
    top = max(x["med"] for x in rank)
    for x in rank:
        x["x"] = x["med"] / rank[0]["med"]  # 1位の何倍（heating.js も同じ）
        x["w"] = round(x["med"] / top * 100, 1)  # 棒の長さ（最も高い種類＝100%）
    bands = []
    for b in HEAT_BANDS:
        cells = {}
        for k in HEAT_KINDS:
            v = [per_hour(k["id"], r) for r in src(k["id"]) if b["min"] <= r[0] <= b["max"]]
            cells[k["id"]] = statistics.median(v) if v else None
        have = [(m, kid) for kid, m in cells.items() if m is not None]
        # その出力でいちばん安い種類（2種類以上の値があるときだけ）
        bands.append({**b, "cells": cells, "low": min(have)[1] if len(have) >= 2 else None})
    return rank, bands


def page_url(base, path):
    """出力パス → 正規URL（index.html はフォルダのURLにする。サイトマップと同じ形）"""
    if path.endswith("index.html"):
        path = path[: -len("index.html")]
    return f"{base}/{path}"


def json_ld(data):
    """構造化データ（JSON-LD）を <script> に埋め込める文字列にする"""
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def breadcrumb_ld(base, crumbs):
    """crumbs: [(名前, 出力パス), ...]（トップから順に、最後は今のページ）"""
    return {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": page_url(base, path)}
            for i, (name, path) in enumerate(crumbs, 1)
        ],
    }


def website_ld(base, site):
    """トップページの WebSite（Google の検索結果のサイト名に「家電トータルコスト比較」を出すため。url はトップのURL）"""
    d = {"@context": "https://schema.org", "@type": "WebSite", "name": site["site_name"], "url": page_url(base, "")}
    if site.get("operator"):
        d["alternateName"] = site["operator"]  # 運営者名（kadencost＝ドメイン名と同じ）
    return d


def itemlist_ld(base, gid, models, name):
    """ランキング（総額の安い順）を ItemList にする"""
    return {
        "@context": "https://schema.org", "@type": "ItemList", "name": name,
        "itemListOrder": "https://schema.org/ItemListOrderAscending",
        "numberOfItems": len(models),
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": f"{m['maker']} {m['model']}",
             "url": page_url(base, f"{gid}/models/{m['slug']}.html")}
            for i, m in enumerate(models, 1)
        ],
    }


def product_ld(base, gid, m):
    """機種ページの Product（Google の「商品スニペット」の形）。
    offers は AggregateOffer（lowPrice＝ページに出している最新の最安値）。Offer にすると、自分で売るページ向けの
    「販売者のリスティング」として扱われ、image などがないと重大な問題になる（2026-12-20 Search Console の通知）。
    Google の説明では、販売者のリスティングは Offer だけ、商品スニペットは Offer か AggregateOffer に対応し、
    AggregateOffer の必須は lowPrice と priceCurrency（2026-12-20 公式で確認）。比較サイトにはこちらが合う。
    価格のない機種は出さない（offers が必須のため）。
    評価・レビュー（aggregateRating・review）は付けない（自分で調べた評価がなく、他サイトの評価は使えないため）。
    image も付けない：写真は Yahoo! の出品の画像を配信元から表示しているだけで、検索結果に使わせてよいかを
    確かめていないため（商品スニペットでは image は必須・推奨の項目でもない。2026-12-18 公式で確認）"""
    x = m["latest"]
    if not x:
        return None
    # latest は STALE_DAYS 日以内に取れた価格だけ（古ければ None）
    offer = {"@type": "AggregateOffer", "lowPrice": x["price"], "priceCurrency": "JPY"}
    return {
        "@context": "https://schema.org", "@type": "Product",
        "name": f"{m['maker']} {m['model']}", "brand": {"@type": "Brand", "name": m["maker"]},
        "model": m["model"], "url": page_url(base, f"{gid}/models/{m['slug']}.html"), "offers": offer,
    }


def priced_neighbors(classes, i):
    """i 番目の区分の前後で、価格のある機種がある区分（なければ None）"""
    return (next((x for x in reversed(classes[:i]) if x["ranked"]), None),
            next((x for x in classes[i + 1:] if x["ranked"]), None))


def price_drop(history, latest):
    """最新価格が、同じ出品の直前 DROP_DAYS 日の最高値より下がっていれば {prev, drop, rate} を返す（前回の最安値より上がったものは除く）。
    最安値の出品が別の店に替わっただけのものは数えない。照合ルールや相場外れの判定を直したときに、
    前は外していた安い出品や、前は拾っていた高い出品と入れ替わり、値下がりのように見えるため（2026-12-18 確認）"""
    if not latest or not latest.get("url"):
        return None
    end = dt.date.fromisoformat(latest["date"])
    start = end - dt.timedelta(days=DROP_DAYS)
    key = listing_key(latest["url"])
    prev = [e["price"] for e in history
            if e.get("price") and start <= dt.date.fromisoformat(e["date"]) < end and listing_key(e.get("url")) == key]
    if not prev:
        return None
    hi = max(prev)
    # 前回調べた最安値（店を問わない）より上がっていれば数えない。前回は別の店が安く、今回はそれより
    # 高いのに、同じ出品の前の高い価格と比べて「値下がり」と出ていたため
    # （GR-Y550FZ：12-21 は248,800円、12-24 は279,534円なのに「−117,219円」。2026-12-25）
    before = [e for e in history if e.get("price") and e["date"] < latest["date"]]
    if before and latest["price"] > before[-1]["price"]:
        return None
    drop = hi - latest["price"]
    if drop < DROP_MIN_YEN or drop < hi * DROP_MIN_RATE:
        return None
    return {"prev": hi, "drop": drop, "rate": drop / hi}


def is_reprice(drop, class_median):
    """値下がり（price_drop の結果）が、値下げではなく価格の付け直しに見えるもの：前の価格が同じ区分の本体価格の中央値より高く、
    1週間で DROP_REPRICE_RATE 以上下がったもの。ほかに出品のない間だけ相場の2〜3倍で出ていた出品が相場の価格に戻ると、
    トップの「最近値下がりした機種」に −68% などと出て不自然なため（AQUA AQA-AX406A2：417,359→134,950円、区分の中央値は約16万円。2026-12-25）。
    前の価格が相場以下からの大きな値下がりや、相場より高い機種の小さな値下がりは残す"""
    if not drop or not class_median:
        return False
    return drop["rate"] >= DROP_REPRICE_RATE and drop["prev"] > class_median


def reversal_data(per_genre, cr_cats):
    """解説ページ用：逆転している区分、価格の安い半分と高い半分の電気代、同じ区分の中の電気代の幅"""
    rows, halves, n_cmp = [], [], 0
    for g, classes in per_genre:
        years = g["default_years"]
        for c in classes:
            ins = c["insight"]
            if not ins:
                continue
            n_cmp += 1
            if not ins["same"]:
                a, b = ins["cheapest_body"], ins["best"]
                dp = b["latest"]["price"] - a["latest"]["price"]
                dc = a["annual_cost"] - b["annual_cost"]
                rows.append({"g": g, "c": c, "a": a, "b": b, "diff_price": dp, "diff_cost": dc,
                             "payback": dp / dc if dc > 0 else None, "saving": a["total"] - b["total"],
                             "years": years})
            ranked = c["ranked"]
            if len(ranked) >= HALF_MIN:
                by_price = sorted(ranked, key=lambda m: m["latest"]["price"])
                h = len(by_price) // 2
                cheap, dear = by_price[:h], by_price[-h:]
                halves.append({"g": g, "c": c, "n": len(ranked),
                               "cheap_price": statistics.median(m["latest"]["price"] for m in cheap),
                               "dear_price": statistics.median(m["latest"]["price"] for m in dear),
                               "cheap_cost": statistics.median(m["annual_cost"] for m in cheap),
                               "dear_cost": statistics.median(m["annual_cost"] for m in dear)})
                # 表を読み解かなくても分かるように：本体の差・電気代の差・取り戻す年数（使用年数の初期値と比べる）
                x = halves[-1]
                dp, dc = x["dear_price"] - x["cheap_price"], x["cheap_cost"] - x["dear_cost"]
                x.update({"dp": dp, "dc": dc, "years": years,
                          "payback": dp / dc if dc > 0 else None,
                          "gain": dc * years - dp})
    years_of = {g.id: g["default_years"] for g, _ in per_genre}
    spreads = []
    for cat in cr_cats or []:
        # 機種数が最も多いサイズ（「〜以上」の最後の区分は幅が広いので除く）
        cands = (cat.get("classes") or [])[:-1] or (cat.get("classes") or [])
        cls = max(cands, key=lambda x: x["n"], default=None)
        # 使う時間・回数を決めて計算した家電（照明・食洗機・洗濯機）は「同じ条件で測った値」ではないので除く
        if not cls or cat.get("assumed") or cat.get("genre") not in years_of:
            continue
        spreads.append({"cat": cat, "cls": cls, "years": years_of[cat["genre"]]})
    # 実例：「同じ能力」がはっきりしているエアコン（区分＝冷房能力）で、総額の差が最も大きいもの
    ac = [r for r in rows if r["g"].id == "aircon" and r["payback"]]
    example = max(ac, key=lambda r: r["saving"]) if ac else (rows[0] if rows else None)
    return {"rows": rows, "halves": halves, "n_cmp": n_cmp, "spreads": spreads, "example": example,
            "n_halves_rev": sum(1 for x in halves if x["cheap_cost"] > x["dear_cost"]),
            "n_halves_flip": sum(1 for x in halves if x["payback"] is not None and x["payback"] <= x["years"])}


def rate_flip_data(per_genre, rates=FLIP_RATES):
    """解説ページ用：電気料金単価を rates に変えたとき、区分ごとの総額1位（価格のある機種が2以上の区分）が入れ替わるか。
    総額＝本体最安値＋（年間消費電力量×単価＋水道代）×使用年数（年数・回数・水道単価は初期値）"""
    rows, n = [], 0
    for g, classes in per_genre:
        years = g["default_years"]
        for c in classes:
            r = c["ranked"]
            if len(r) < 2:
                continue
            n += 1
            tops = []
            for rate in rates:
                tot = lambda m: m["latest"]["price"] + (m["annual_kwh"] * rate + (m["annual_water_cost"] or 0)) * years
                b = min(r, key=tot)  # 同じ総額なら、初期値の単価での順位が上の機種
                tops.append({"rate": rate, "m": b, "total": tot(b)})
            if len({t["m"]["slug"] for t in tops}) > 1:
                rows.append({"g": g, "c": c, "tops": tops, "years": years})
    return {"rows": rows, "n": n, "rates": rates}


def guide_data(classes):
    """選び方のページ用：区分ごとの年間の費用の幅・中央値・本体最安値・総額1位と、表の上に出す3つの要点の数字"""
    rows = []
    for c in classes:
        r = c["ranked"]
        if len(r) < GUIDE_MIN:
            continue
        cs = sorted(m["annual_cost"] for m in r)
        rows.append({"c": c, "n": len(r), "lo": cs[0], "hi": cs[-1], "med": statistics.median(cs),
                     "pmin": min(m["latest"]["price"] for m in r), "best": r[0], "same": c["insight"]["same"]})
    if not rows:
        return None
    # 大きい区分のほうが費用の中央値が5%以上安い、となりどうしの区分（大きさの順に並ぶ区分＝min があり where が同じものだけ）
    inv = None
    for a, b in zip(rows, rows[1:]):
        ca, cb = a["c"], b["c"]
        if ("min" in ca and "min" in cb and ca.get("where") == cb.get("where") and cb["min"] > ca["min"]
                and b["med"] < a["med"] * 0.95 and (not inv or a["med"] - b["med"] > inv[0]["med"] - inv[1]["med"])):
            inv = (a, b)
    # 目安に使う区分：価格のある機種がいちばん多い区分。「〜以上」の上限のない区分は大きさの幅が広いので、ほかにあれば使わない
    capped = [x for x in rows if x["c"].get("max", 0) < 9999 and "以上" not in x["c"]["label"]] or rows
    return {"rows": rows, "top": max(capped, key=lambda x: x["n"]), "inv": inv, "n": sum(x["n"] for x in rows),
            "n_same": sum(1 for x in rows if x["same"]), "hi_all": max(x["hi"] for x in rows),
            "lo_all": min(x["lo"] for x in rows)}


def kaikae_data(d, rate, years_of):
    """買い替えページ用：data/kaikae.json に年間電気代の差（円、正＝最近の機種のほうが安い）を付ける"""
    cats = [c for c in d["categories"] if c["classes"]]
    flat = []
    for c in cats:
        for x in c["classes"]:
            x["diff"] = (x["old"]["median"] - x["new"]["median"]) * rate
            x["rate"] = x["new"]["median"] / x["old"]["median"] - 1
            x["spread"] = (x["new"]["p90"] - x["new"]["p10"]) * rate
            x["kind"] = ("down" if x["rate"] <= -KAIKAE_MIN_RATE else
                         "up" if x["rate"] >= KAIKAE_MIN_RATE else "flat")
            flat.append((c, x))
    # 表の棒：1の表は変化率（全区分で同じ目盛り、左右に50%ずつ）、2の表は時期の差と機種どうしの差（行の中で大きいほうを100%）
    top = max((abs(x["rate"]) for _, x in flat), default=0) or 1
    for _, x in flat:
        x["bar"] = round(abs(x["rate"]) / top * 50, 1) if abs(x["diff"]) >= 1 else 0
        dd, sp = abs(x["diff"]), x["spread"]
        m = max(dd, sp) or 1
        x["bar_d"], x["bar_s"] = round(dd / m * 100, 1), round(sp / m * 100, 1)
        t = sp / dd if dd >= 1 else None
        x["times"] = None if t is None else (f"{t:.0f}" if t >= 10 else f"{t:.1f}")
    count = {k: sum(1 for _, x in flat if x["kind"] == k) for k in ("down", "up", "flat")}
    cands = [(c, x) for c, x in flat if x["diff"] > 0 and c["genre"] in years_of]
    best = max(cands, key=lambda t: t[1]["diff"], default=None)
    return {"new": d["new"], "min_n": d["min_n"], "max_size_shift": d["max_size_shift"], "cats": cats,
            "all": d["categories"], "ids": {c["genre"] for c in cats}, "n_classes": len(flat),
            "n_down": count["down"], "n_up": count["up"], "n_flat": count["flat"],
            "min_rate": round(KAIKAE_MIN_RATE * 100),
            "n_spread": sum(1 for _, x in flat if x["spread"] > abs(x["diff"])),
            "aircon_old": next(("〜".join(map(str, c["old"])) for c in cats if c["id"] == "aircon"), ""),
            "oldest": min(c["old"][0] for c in cats), "downloaded": max(c["downloaded"] for c in cats),
            "best": {"cat": best[0], "cls": best[1], "years": years_of[best[0]["genre"]]} if best else None}


def ago_label(old, year):
    """掲載年の幅 [2016, 2017] が year 年から何年前か（「6〜7年前」）。古いほうが10・11年前なら「約10年前」。
    検索で使われる「10年前」が、年が明けたとたんに title から消えないように（2026-12-28）"""
    a, b = year - old[1], year - old[0]
    if b in (10, 11):
        return "約10年前"
    return f"{a}年前" if a == b else f"{a}〜{b}年前"


def kaikae_genre(g, classes, raw, rate):
    """ジャンル別の買い替えのページ用：data/kaikae.json のこのジャンルの区分（数年前と最近の掲載の年間消費電力量の中央値）に、
    年間電気代の差（正＝最近の機種のほうが安い）と、区分ページへのリンク用の区分を付ける。区分がなければ None"""
    cat = next((c for c in (raw or {}).get("categories", []) if c.get("genre") == g.id and c["classes"]), None)
    if not cat:
        return None
    by_id = {c["id"]: c for c in classes}
    rows = []
    for x in cat["classes"]:
        o, n = x["old"]["median"], x["new"]["median"]
        r = n / o - 1
        rows.append({"x": x, "c": by_id.get(x["id"]), "old": o * rate, "new": n * rate, "diff": (o - n) * rate, "rate": r,
                     "kind": "down" if r <= -KAIKAE_MIN_RATE else "up" if r >= KAIKAE_MIN_RATE else "flat",
                     "spread": (x["new"]["p90"] - x["new"]["p10"]) * rate})
    best = max((r for r in rows if r["diff"] > 0), key=lambda r: r["diff"], default=None)
    return {"cat": cat, "rows": rows, "best": best, "new": raw["new"], "min_n": raw["min_n"],
            "max_size_shift": raw["max_size_shift"], "min_rate": round(KAIKAE_MIN_RATE * 100),
            "n_down": sum(1 for r in rows if r["kind"] == "down"), "n_up": sum(1 for r in rows if r["kind"] == "up"),
            "spread": (min(r["spread"] for r in rows), max(r["spread"] for r in rows))}


def swap_data(per_genre):
    """買い替えページの計算欄（static/swap.js）用：区分ごとの、本体価格と年間消費電力量のどちらかで勝る機種だけ。
    総額が最も安い機種・電気代が最も安い機種は、単価や年数を変えても必ずこの中にある。
    今の家電の「年間消費電力量」を入れてもらうので、ガス・使用回数・消費電力(W)で計算するジャンルと、工事が前提のエコキュートは入れない"""
    out = []
    for g, classes in per_genre:
        if (energy_of(g)["gas"] or g.get("usage") or g.id == "ecocute"
                or (g.get("catalog_csv") or {}).get("annual_kwh_from_watts")):
            continue
        cs = []
        for c in classes:
            front = []
            for m in sorted(c["ranked"], key=lambda m: (m["latest"]["price"], m["annual_kwh"])):
                if not front or m["annual_kwh"] < front[-1][3]:
                    front.append([f'{m["maker"]} {m["model"]}', m["slug"], m["latest"]["price"], m["annual_kwh"]])
            if front:
                cs.append({"l": c["label"], "i": c.get("id"), "m": front})
        if cs:
            out.append({"id": g.id, "n": g["name"], "y": g["default_years"], "c": cs})
    return out


def set_candidates(r, usage):
    """単価・年数・回数を変えても総額1位・本体最安になりうる機種（本体価格・電力量・水量のどれかで勝る機種）だけを
    [メーカー, 型番, slug, 本体価格, 電力量（回数のジャンルは1回あたり）, 1回の水量] の形で（static/kaden_set.js・home_energy.js 用）"""
    def key(m):
        return (m["latest"]["price"], m["kwh_per_use"], m["water_per_use"] or 0) if usage else (m["latest"]["price"], m["annual_kwh"])
    ks = [key(m) for m in r]
    return [[m["maker"], m["model"], m["slug"], *k] for m, k in zip(r, ks)
            if not any(all(a <= b for a, b in zip(o, k)) and o != k for o in ks)]


def set_shop_urls(cands, r):
    """set_candidates の機種と同じ並びの、Yahoo!ショッピングの出品のリンク（yahoo_url で包んだもの。なければ空）"""
    by = {m["slug"]: m for m in r}
    aff = os.environ.get("VC_AFFILIATE_ID", "")
    return [yahoo_url(by[x[2]]["latest"].get("url") or "", aff) for x in cands]


def tool_shops(data, per_genre):
    """機種を選ぶ計算ツール（部屋の広さ・人数・寸法などから）の表に「Yahoo!で見る」を付けるための対応表（static/shop_link.js）。
    data["js"] の中の文字列と一致する slug の、価格のある機種の出品のリンクだけ。全部に共通する頭は yp に1回だけ書く。
    順位・選び方は変えない（リンクを足すだけ）"""
    try:
        parsed = json.loads(data["js"].replace("<\\/", "</"))
    except (KeyError, ValueError):
        return None
    strs = set()

    def walk(v):
        if isinstance(v, str):
            strs.add(v)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x)
    walk(parsed)
    aff = os.environ.get("VC_AFFILIATE_ID", "")
    links = {}
    for g, classes in per_genre:
        for c in classes:
            for m in c["ranked"]:
                u = (m.get("latest") or {}).get("url")
                if m["slug"] in strs and u:
                    links.setdefault(g.id, {})[m["slug"]] = yahoo_url(u, aff)
    urls = [u for d in links.values() for u in d.values()]
    if not urls:
        return None
    yp = os.path.commonprefix(urls) if len(urls) > 1 else ""
    js = {"yp": yp, "g": {gid: {s: u[len(yp):] for s, u in d.items()} for gid, d in links.items()}}
    return json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def best_shops(data, per_genre):
    """1回・1か月の電気代のページの「総額1位の機種」の欄に「Yahoo!で見る」を付ける対応表（tool_shops と同じ形）。
    data は ikkai_data・kaden_month_data の出力（ジャンルごとの rows の best）"""
    slugs = [r["best"]["slug"] for x in data for r in x["rows"] if r.get("best")]
    return tool_shops({"js": json.dumps(slugs)}, per_genre)


def home_energy_data(per_genre, rate):
    """家じゅうの電気代のページ（static/home_energy.js）用：電気のジャンルの、価格のある機種が GUIDE_MIN 以上の区分ごとに、
    年間電気代の中央値（価格のある機種）と、総額1位になりうる機種。初めに選んでおく区分は選び方の表の目安と同じ
    （価格のある機種が最も多い区分。上限のない区分はほかにあれば使わない）、台数は HOME_ENERGY_ON のジャンルだけ1台"""
    out = []
    for g, classes in per_genre:
        if energy_of(g)["gas"]:
            continue
        usage = g.get("usage")
        cs = []
        for c in classes:
            r = c["ranked"]
            if len(r) < GUIDE_MIN:
                continue
            # 電気代だけ（水道代は入れない）。回数のジャンルの年間消費電力量は、1回の電力量×初期値の回数
            cs.append({"c": c, "l": c["label"] + (f"（{c['fit']}）" if c.get("fit") else ""), "n": len(r),
                       "md": statistics.median(m["kwh_per_use"] if usage else m["annual_kwh"] for m in r),
                       "m": set_candidates(r, usage), "best": r[0]})
        if not cs:
            continue
        capped = [i for i, x in enumerate(cs) if x["c"].get("max", 0) < 9999 and "以上" not in x["c"]["label"]] or range(len(cs))
        d = max(capped, key=lambda i: cs[i]["n"])
        out.append({"g": g, "cs": cs, "d": d, "k": 1 if g.id in HOME_ENERGY_ON else 0})
    if len(out) < 2:
        return None
    js = [{"id": x["g"].id, "n": x["g"]["name"], "y": x["g"]["default_years"], "d": x["d"], "k": x["k"],
           **({"u": x["g"]["usage"]["default_uses"], "w": x["g"]["usage"].get("default_water_yen_per_m3")}
              if x["g"].get("usage") else {}),
           # x＝genre.json の classes の中の番号（型番の欄で選んだ機種の区分＝<ジャンル>/kata.json の区分の番号と合わせる）
           "c": [{"l": c["l"], "md": c["md"], "m": c["m"], "x": [k["id"] for k in x["g"]["classes"]].index(c["c"]["id"])}
                 for c in x["cs"]]} for x in out]
    for x in out:
        c = x["cs"][x["d"]]
        u = x["g"].get("usage")
        x["med"] = (c["md"] * u["default_uses"] if u else c["md"]) * rate * x["k"]  # 計算の順番は home_energy.js と同じ
        x["best"] = c["best"]["annual_kwh"] * rate * x["k"]
        # 買い替えで本体代を取り戻す年数：総額1位の本体最安値 ÷ 1台あたりの年間電気代の差（差がなければ None）
        sv = (c["md"] * u["default_uses"] if u else c["md"]) * rate - c["best"]["annual_kwh"] * rate
        x["price"] = c["best"]["latest"]["price"]
        x["pay"] = x["price"] / sv if sv > 0 else None
        x["sv"] = sv
    return {"rows": out, "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
            "sum_med": sum(x["med"] for x in out), "sum_best": sum(x["best"] for x in out),
            "uses": [x["g"] for x in out if x["g"].get("usage")]}


def scatter_data(per_genre):
    """本体価格と年間の費用の図のページ（static/scatter.js）用：ジャンルごとの、価格のある機種が SCATTER_MIN 以上の区分。
    機種の値は区分ごとの <ジャンル>/class/<区分>.json（機種ページの「ほかの機種と比べる」と共通）を読み込む。
    初めに選んでおく区分は選び方の表の目安と同じ（価格のある機種が最も多い区分。上限のない区分はほかにあれば使わない）"""
    out = []
    for g, classes in per_genre:
        cs = [c for c in classes if len(c["ranked"]) >= SCATTER_MIN]
        if not cs:
            continue
        en, usage = energy_of(g), g.get("usage")
        capped = [i for i, c in enumerate(cs) if c.get("max", 0) < 9999 and "以上" not in c["label"]] or range(len(cs))
        d = max(capped, key=lambda i: len(cs[i]["ranked"]))
        out.append({"g": g, "cs": cs, "d": d, "en": en,
                    "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")})
    if not out:
        return None
    js = [{"id": x["g"].id, "n": x["g"]["name"], "y": x["g"]["default_years"], "d": x["d"],
           "rk": x["en"]["key"], "r": x["en"]["price"], "ru": x["en"]["price_unit"], "cw": x["cw"],
           **({"u": x["g"]["usage"]["default_uses"], "w": x["g"]["usage"].get("default_water_yen_per_m3")}
              if x["g"].get("usage") else {}),
           "c": [{"id": c["id"], "l": c["label"] + (f"（{c['fit']}）" if c.get("fit") else ""), "n": len(c["ranked"])}
                 for c in x["cs"]]} for x in out]
    x = out[0]
    c = x["cs"][x["d"]]
    cheap = min(c["ranked"], key=lambda m: (m["latest"]["price"], m["annual_cost"]))
    return {"rows": out, "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
            "first": {"x": x, "c": c, "best": c["ranked"][0], "cheap": cheap}}


def sunpou_genre(g):
    """置き場所の寸法で探すページに載せるジャンルか（place_filter か sunpou_size）"""
    return bool(g.get("place_filter") or g.get("sunpou_size"))


def sunpou_data(per_genre):
    """置き場所の寸法で探すページ用：ジャンルごとの、大きさの分かる価格のある機種
    [slug, メーカーの番号, 型番, 区分の番号, 幅mm, 奥行mm, 高さmm(不明は null), 本体価格, 年間の量, (1回の電力量, 1回の水量)]。
    初めの表は最初のジャンルの、大きさの分かる機種が最も多い区分（上限のない区分はほかにあれば使わない）の総額の安い順"""
    out = []
    for g, classes in per_genre:
        if not sunpou_genre(g):
            continue
        usage = g.get("usage")
        wd = lambda m: m.get("wd") or size_mm(m.get("size"))
        cs = [c for c in classes if any(wd(m) for m in c["ranked"])]
        ms = [(i, m) for i, c in enumerate(cs) for m in c["ranked"] if wd(m)]
        if len(ms) < SUNPOU_MIN:
            continue
        en = energy_of(g)
        mks = sorted({m["maker"] for _, m in ms})
        num = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v
        rows = [[m["slug"], mks.index(m["maker"]), m["model"], i, *[num(v) if v is not None else None for v in wd(m)],
                 m["latest"]["price"], num(m["annual_kwh"])] + ([num(m["kwh_per_use"]), num(m["water_per_use"])] if usage else [])
                for i, m in ms]
        rows.sort(key=lambda r: r[7])
        sized = [[m for m in c["ranked"] if wd(m)] for c in cs]
        capped = [i for i, c in enumerate(cs) if c.get("max", 0) < 9999 and "以上" not in c["label"]] or range(len(cs))
        d = max(capped, key=lambda i: len(sized[i]))
        out.append({"g": g, "cs": cs, "d": d, "n": len(ms), "sized": sized, "en": en,
                    "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else ""),
                    "js": {"id": g.id, "n": g["name"], "y": g["default_years"], "d": d, "rk": en["key"], "r": en["price"],
                           "ru": en["price_unit"], "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else ""),
                           **({"u": usage["default_uses"], "w": usage.get("default_water_yen_per_m3")} if usage else {}),
                           "c": [c["label"] + (f"（{c['fit']}）" if c.get("fit") else "") for c in cs], "ci": [c["id"] for c in cs], "mk": mks, "m": rows,
                           **({"sn": g["sunpou_size"]} if g.get("sunpou_size") else {})}})
    if not out:
        return None
    x = out[0]
    first = {"x": x, "c": x["cs"][x["d"]], "ms": sorted(x["sized"][x["d"]], key=lambda m: m["total"])[:SUNPOU_N],
             "k": len(x["sized"][x["d"]])}
    return {"rows": out, "first": first, "nmax": SUNPOU_N,
            "js": json.dumps([r["js"] for r in out], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}


def tv_size_rows(ms, d, k):
    """視聴距離 d（m）・画質 k（0＝4K、1＝ハイビジョン）で近づいて見られる画面サイズを大きい順に TV_SIZE_ROWS まで、
    サイズごとの総額1位（初期値の単価・年数）。ms は tv_size_data の機種の行。static/tv_size.js の draw と同じ計算"""
    lim = d * 100 / (TV_SIZE_K[k] * TV_SIZE_H)
    by = collections.defaultdict(list)
    for m in ms:
        if m["k"] == k and m["v"] <= lim + 1e-9:
            by[m["v"]].append(m)
    out = []
    for v in sorted(by, reverse=True)[:TV_SIZE_ROWS]:
        xs = sorted(by[v], key=lambda m: m["m"]["total"])
        out.append({"v": v, "n": len(xs), "best": xs[0]["m"], "dist": v * TV_SIZE_H * TV_SIZE_K[k] / 100})
    return {"lim": int(lim + 1e-9), "rows": out}


def heya_tiers(g):
    """aircon の guide_table の行から [(冷房能力の上限 kW, 畳数, 表の文字)]。読めなければ None"""
    out = []
    for r in (g.get("guide_table") or {}).get("rows") or []:
        k, t = re.search(r"([\d.]+)\s*kW", r[0]), re.search(r"(\d+)", r[1])
        if not k or not t:
            return None
        out.append((float(k.group(1)), int(t.group(1)), r[0], k.group(1) + "kW"))
    return out if len(out) >= 3 and out == sorted(out) else None


def heya_tier(tiers, kw):
    """冷房能力 kw の帯の番号（表の行。最後の行より大きければ len(tiers)）"""
    return next((i for i, x in enumerate(tiers) if kw <= x[0] + 1e-9), len(tiers))


def heya_rows(ms, tiers, t, key="annual_kwh"):
    """t 畳に足りる帯（畳数が t 以上か、表より大きい帯）を小さい順に HEYA_ROWS まで、帯ごとの総額1位（初期値の単価・年数）。
    static/heya.js の draw と同じ選び方"""
    by = collections.defaultdict(list)
    for x in ms:
        i = x["i"]
        if i < len(tiers) and tiers[i][1] < t:
            continue
        by[i].append(x["m"])
    out = []
    for i in sorted(by)[:HEYA_ROWS]:
        xs = sorted(by[i], key=lambda m: m["total"])
        out.append({"i": i, "n": len(xs), "best": xs[0],
                    "label": tiers[i][2] if i < len(tiers) else tiers[-1][3] + "超",
                    "kw": tiers[i][3] if i < len(tiers) else tiers[-1][3] + "超",
                    "jou": tiers[i][1] if i < len(tiers) else None})
    return out


def lower_hull(pts):
    """(本体価格, 電力量, 値) の点のうち、本体価格＋電力量×c（c>0）を最小にしうる点（左下の凸包）だけ"""
    pts = sorted(pts, key=lambda p: (p[0], p[1]))
    par = []
    for p in pts:
        if not par or p[1] < par[-1][1]:
            par.append(p)
    hull = []
    for p in par:
        while len(hull) >= 2:
            (x1, y1, _), (x2, y2, _) = hull[-2], hull[-1]
            if (x2 - x1) * (p[1] - y1) - (y2 - y1) * (p[0] - x1) <= 0:
                hull.pop()
            else:
                break
        hull.append(p)
    return [p[2] for p in hull]


def heya_data(per_genre):
    """部屋の広さからエアコンを選ぶページ用。JS には帯ごとに、どの単価・年数でも総額1位になりうる機種（左下の凸包）だけを入れる
    [slug, メーカーの番号, 型番, 冷房能力 kW, 本体価格, 年間消費電力量, 冷房期間消費電力量（ないとき0）, 帯の番号]"""
    for g, classes in per_genre:
        if g.id != "aircon":
            continue
        tiers = heya_tiers(g)
        if not tiers:
            return None
        ms = []
        for c in classes:
            for m in c["ranked"]:
                try:
                    kw = float(m.get("cool_kw") or 0)
                except ValueError:
                    continue
                if kw > 0:
                    ms.append({"m": m, "kw": kw, "i": heya_tier(tiers, kw)})
        if not ms:
            return None
        cool = lambda m: float(m.get("cool_kwh") or 0)
        keep, cnt, cntc = set(), collections.Counter(), collections.Counter()
        for i in {x["i"] for x in ms}:
            xs = [x for x in ms if x["i"] == i]
            cnt[i] = len(xs)
            keep.update(lower_hull([(x["m"]["latest"]["price"], float(x["m"]["annual_kwh"]), x["m"]["slug"]) for x in xs]))
            xc = [x for x in xs if cool(x["m"]) > 0]
            cntc[i] = len(xc)
            keep.update(lower_hull([(x["m"]["latest"]["price"], cool(x["m"]), x["m"]["slug"]) for x in xc]))
        sel = [x for x in ms if x["m"]["slug"] in keep]
        mks = sorted({x["m"]["maker"] for x in sel})
        en = energy_of(g)
        num = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v
        rows = [[x["m"]["slug"], mks.index(x["m"]["maker"]), x["m"]["model"], num(x["kw"]), x["m"]["latest"]["price"],
                 num(float(x["m"]["annual_kwh"])), num(cool(x["m"])), x["i"]] for x in sel]
        n_t = len(tiers) + 1
        js = {"id": g.id, "y": g["default_years"], "rk": en["key"], "r": en["price"], "mk": mks, "m": rows,
              "t": [[x[2], x[1], x[3]] for x in tiers] + [[tiers[-1][3] + "超", None, tiers[-1][3] + "超"]],
              "n": [cnt[i] for i in range(n_t)], "nc": [cntc[i] for i in range(n_t)]}
        gt = g.get("guide_table") or {}
        first = heya_rows(ms, tiers, HEYA_T)
        return {"g": g, "n": len(ms), "t": HEYA_T, "tiers": tiers, "first": first, "src": gt.get("source"),
                "glead": gt.get("lead"), "alt": g.get("kwh_alt"),
                "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    return None


def ninzu_formula(g):
    """reizouko の guide_table の lead から (1人あたり L, 常備品の下限 L, 上限 L, 予備 L)。読めなければ None"""
    m = re.search(r"(\d+)L×人数＋常備品(\d+)[～〜~](\d+)L＋予備(\d+)L", (g.get("guide_table") or {}).get("lead") or "")
    return tuple(int(x) for x in m.groups()) if m else None


def ninzu_range(f, n):
    """n 人の容量の目安 (下限 L, 上限 L)。static/ninzu.js の range と同じ"""
    return f[0] * n + f[1] + f[3], f[0] * n + f[2] + f[3]


def ninzu_data(per_genre):
    """人数から冷蔵庫の容量を選ぶページ用：価格のある冷蔵庫のうち、1～NINZU_MAX 人のどれかの目安に入る容量の機種
    [slug, メーカーの番号, 型番, 定格内容積 L, 本体価格, 年間消費電力量]"""
    for g, classes in per_genre:
        if g.id != "reizouko":
            continue
        f = ninzu_formula(g)
        if not f:
            return None
        lo, hi = ninzu_range(f, 1)[0], ninzu_range(f, NINZU_MAX)[1]
        ms = []
        for c in classes:
            for m in c["ranked"]:
                try:
                    v = float(m.get(g["class_field"]) or 0)
                except ValueError:
                    continue
                if lo <= v <= hi:
                    ms.append({"m": m, "v": v})
        if not ms:
            return None
        mks = sorted({x["m"]["maker"] for x in ms})
        en = energy_of(g)
        num = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v
        rows = [[x["m"]["slug"], mks.index(x["m"]["maker"]), x["m"]["model"], num(x["v"]), x["m"]["latest"]["price"],
                 num(float(x["m"]["annual_kwh"]))] for x in ms]
        js = {"id": g.id, "y": g["default_years"], "rk": en["key"], "r": en["price"], "f": f, "max": NINZU_MAX,
              "mk": mks, "m": rows}
        r0 = ninzu_range(f, NINZU_N)
        xs = sorted((x for x in ms if r0[0] <= x["v"] <= r0[1]), key=lambda x: x["m"]["total"])
        gt = g.get("guide_table") or {}
        return {"g": g, "n": len(ms), "f": f, "n0": NINZU_N, "max": NINZU_MAX, "r0": r0, "cnt": len(xs),
                "first": [{"m": x["m"], "v": num(x["v"])} for x in xs[:NINZU_ROWS]],
                "table": [(k, ninzu_range(f, k)) for k in range(1, NINZU_MAX + 1)],
                "src": gt.get("source"), "unit": g.get("class_unit") or "L",
                "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    return None


def ninzu_w_formula(g):
    """washer の guide_table の lead から (1人あたり kg, 足す kg)。読めなければ None"""
    m = re.search(r"([\d.]+)kg×人数.*?＋([\d.]+)kg以上", (g.get("guide_table") or {}).get("lead") or "")
    return (float(m.group(1)), float(m.group(2))) if m else None


def ninzu_w_need(f, n):
    """n 人に要る容量 kg（小数1桁）。static/ninzu_sentaku.js の need と同じ"""
    return round(f[0] * n + f[1], 1)


def ninzu_w_data(per_genre):
    """人数から洗濯機の容量を選ぶページ用：価格のある洗濯機
    [slug, メーカーの番号, 型番, 洗濯容量 kg, 1＝ドラム式, 本体価格, 1回の電力量 kWh, 1回の水量 L]"""
    for g, classes in per_genre:
        if g.id != "washer":
            continue
        f, usage = ninzu_w_formula(g), g.get("usage") or {}
        if not f or not usage.get("default_uses"):
            return None
        ms = []
        for c in classes:
            for m in c["ranked"]:
                try:
                    v = float(m.get("capacity_kg") or 0)
                except ValueError:
                    continue
                if v > 0:
                    ms.append({"m": m, "v": v, "d": 1 if "ドラム" in (m.get(g["class_field"]) or "") else 0})
        if not ms:
            return None
        mks = sorted({x["m"]["maker"] for x in ms})
        num = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v
        rows = [[x["m"]["slug"], mks.index(x["m"]["maker"]), x["m"]["model"], num(x["v"]), x["d"],
                 x["m"]["latest"]["price"], num(x["m"]["kwh_per_use"]), num(x["m"].get("water_per_use") or 0)]
                for x in ms]
        js = {"id": g.id, "y": g["default_years"], "r": DEFAULT_RATE, "u": usage["default_uses"],
              "w": usage.get("default_water_yen_per_m3", 0), "f": f, "max": NINZU_W_MAX, "mk": mks, "m": rows}
        need = ninzu_w_need(f, NINZU_W_N)
        xs = sorted((x for x in ms if x["v"] >= need), key=lambda x: x["m"]["total"])
        gt = g.get("guide_table") or {}
        return {"g": g, "n": len(ms), "f": [num(f[0]), num(f[1])], "n0": NINZU_W_N, "need": num(need), "cnt": len(xs),
                "first": [{"m": x["m"], "v": num(x["v"]), "d": x["d"]} for x in xs[:NINZU_ROWS]],
                "table": [(k, num(ninzu_w_need(f, k))) for k in range(1, NINZU_W_MAX + 1)],
                "rows": gt.get("rows") or [], "head": gt.get("head") or [], "src": gt.get("source"),
                "uses": usage["default_uses"],
                "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    return None


def ninzu_e_rows(g):
    """ecocute の guide_table の行を [(人数の下限, 上限, 1日のお湯の量の文字, 要るタンク容量 L, タンク容量の文字)]。読めなければ None"""
    gt = g.get("guide_table") or {}
    out = []
    for r in gt.get("rows") or []:
        if len(r) < 3:
            return None
        ps, ts = [int(x) for x in re.findall(r"\d+", r[0])], [int(x) for x in re.findall(r"\d+", r[2])]
        if not ps or not ts:
            return None
        out.append((ps[0], ps[-1], r[1], min(ts), r[2]))
    return out or None


def ninzu_e_row(rows, n):
    """n 人の行の番号。人数の範囲に入る行のうち、上限がちょうど n の行（2つあれば後ろ＝湯量の多いほう）、なければ最初の行。
    static/ninzu_eco.js の pick と同じ"""
    cand = [i for i, r in enumerate(rows) if r[0] <= n <= r[1]]
    up = [i for i in cand if rows[i][1] == n]
    return up[-1] if up else (cand[0] if cand else None)


def ninzu_e_data(per_genre):
    """人数からエコキュートのタンク容量を選ぶページ用：価格のあるエコキュート
    [slug, メーカーの番号, 型番, タンク容量 L, 1＝寒冷地用, 1＝薄型（多缶式）, 本体価格, 年間消費電力量 kWh]"""
    for g, classes in per_genre:
        if g.id != "ecocute":
            continue
        rows = ninzu_e_rows(g)
        if not rows:
            return None
        ms = []
        for c in classes:
            for m in c["ranked"]:
                try:
                    v = float(m.get("tank_l") or 0)
                except ValueError:
                    continue
                if v > 0:
                    ms.append({"m": m, "v": int(v), "c": 1 if m.get("cold_region") == "寒冷地用" else 0,
                               "t": 1 if m.get("tank_type") == "多缶式" else 0})
        if not ms:
            return None
        mks = sorted({x["m"]["maker"] for x in ms})
        num = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v
        data = [[x["m"]["slug"], mks.index(x["m"]["maker"]), x["m"]["model"], x["v"], x["c"], x["t"],
                 x["m"]["latest"]["price"], num(float(x["m"]["annual_kwh"]))] for x in ms]
        hi = max(r[1] for r in rows)
        table = [(k, rows[ninzu_e_row(rows, k)]) for k in range(1, hi + 1)]
        js = {"id": g.id, "y": g["default_years"], "r": DEFAULT_RATE, "tol": NINZU_E_TOL, "mk": mks, "m": data,
              "rows": [[r[0], r[1], r[2], r[3], r[4]] for r in rows]}
        r0 = rows[ninzu_e_row(rows, NINZU_E_N)]
        xs = sorted((x for x in ms if not x["c"] and x["v"] >= r0[3] * NINZU_E_TOL), key=lambda x: x["m"]["total"])
        gt = g.get("guide_table") or {}
        return {"g": g, "n": len(ms), "n0": NINZU_E_N, "r0": r0, "cnt": len(xs), "table": table,
                "first": [{"m": x["m"], "v": x["v"], "t": x["t"]} for x in xs[:NINZU_ROWS]],
                "src": gt.get("source"), "lead": gt.get("lead"),
                "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    return None


def ninzu_r_rows(g):
    """microwave の guide_table の行を [(人数の下限, 上限（「以上」は None）, 容量の下限 L, 上限 L（「以上」は None）, 1＝上限を含まない（「未満」）, 容量の文字)]。
    読めなければ None。容量の範囲は static/ninzu_renji.js の inR と同じ"""
    out = []
    for r in (g.get("guide_table") or {}).get("rows") or []:
        if len(r) < 2:
            return None
        ps, vs = [int(x) for x in re.findall(r"\d+", r[0])], [float(x) for x in re.findall(r"[\d.]+", r[1])]
        if not ps or not vs:
            return None
        p_hi = None if "以上" in r[0] else ps[-1]
        if "未満" in r[1]:
            out.append((ps[0], p_hi, 0, vs[0], 1, r[1]))
        elif "以上" in r[1]:
            out.append((ps[0], p_hi, vs[0], None, 0, r[1]))
        elif len(vs) >= 2:
            out.append((ps[0], p_hi, vs[0], vs[1], 0, r[1]))
        else:
            return None
    ok = len(out) >= 2 and out[0][0] == 1 and all(out[i][1] is not None and out[i][1] + 1 == out[i + 1][0] for i in range(len(out) - 1))
    return out if ok else None


def ninzu_r_in(r, v):
    """容量 v L が行 r の範囲に入るか（static/ninzu_renji.js の inR と同じ）"""
    if v < r[2]:
        return False
    if r[3] is None:
        return True
    return v < r[3] if r[4] else v <= r[3]


def ninzu_r_data(per_genre):
    """人数から電子レンジの庫内容量を選ぶページ用：価格のある電子レンジ
    [slug, メーカーの番号, 型番, 総庫内容量 L, 1＝オーブンつき, 本体価格, 年間消費電力量 kWh]"""
    for g, classes in per_genre:
        if g.id != "microwave":
            continue
        rows = ninzu_r_rows(g)
        if not rows:
            return None
        ms = []
        for c in classes:
            for m in c["ranked"]:
                try:
                    v, ov = float(m.get("capacity_l") or 0), float(m.get("oven_kwh") or 0)
                except ValueError:
                    continue
                if v > 0:
                    ms.append({"m": m, "v": v, "o": 1 if ov > 0 else 0})
        if not ms:
            return None
        mks = sorted({x["m"]["maker"] for x in ms})
        num = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v
        data = [[x["m"]["slug"], mks.index(x["m"]["maker"]), x["m"]["model"], num(x["v"]), x["o"],
                 x["m"]["latest"]["price"], num(float(x["m"]["annual_kwh"]))] for x in ms]
        hi = rows[-1][0]  # 選べる人数の上限（最後の行の下限＝「○人以上」）
        pick = lambda n: next(r for r in rows if r[0] <= n and (r[1] is None or n <= r[1]))
        table = [(k, pick(k), sum(1 for x in ms if ninzu_r_in(pick(k), x["v"]))) for k in range(1, hi + 1)]
        js = {"id": g.id, "y": g["default_years"], "r": DEFAULT_RATE, "mk": mks, "m": data, "hi": hi,
              "rows": [list(r) for r in rows]}
        r0 = pick(NINZU_R_N)
        xs = sorted((x for x in ms if ninzu_r_in(r0, x["v"])), key=lambda x: x["m"]["total"])
        gt = g.get("guide_table") or {}
        return {"g": g, "n": len(ms), "n0": NINZU_R_N, "r0": r0, "cnt": len(xs), "table": table, "hi": hi,
                "first": [{"m": x["m"], "v": num(x["v"]), "o": x["o"]} for x in xs[:NINZU_ROWS]],
                "src": gt.get("source"), "lead": gt.get("lead"), "grows": gt.get("rows") or [],
                "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    return None


def rice_gou(v):
    """炊飯容量 v L を合に直す（0.5合単位で切り捨て）"""
    return math.floor(v / RICE_GOU_L * 2 + 1e-6) / 2


def ninzu_rice_data(per_genre):
    """お茶碗の杯数から炊飯器を選ぶページ用：価格のある炊飯器
    [slug, メーカーの番号, 型番, 炊ける合, 1＝IH式, 本体価格, 年間消費電力量 kWh]。guide_table の lead に「0.5合」がなければ作らない"""
    for g, classes in per_genre:
        if g.id != "rice":
            continue
        gt = g.get("guide_table") or {}
        if "0.5合" not in (gt.get("lead") or ""):
            return None
        ms = []
        for c in classes:
            for m in c["ranked"]:
                try:
                    v = float(m.get("capacity_l") or 0)
                except ValueError:
                    continue
                if v > 0:
                    ms.append({"m": m, "v": rice_gou(v), "ih": 1 if m.get("heating") == "IH式" else 0})
        if not ms:
            return None
        mks = sorted({x["m"]["maker"] for x in ms})
        num = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v
        data = [[x["m"]["slug"], mks.index(x["m"]["maker"]), x["m"]["model"], num(x["v"]), x["ih"],
                 x["m"]["latest"]["price"], num(float(x["m"]["annual_kwh"]))] for x in ms]
        top = max(x["v"] for x in ms)
        hai = [k for k in range(1, NINZU_RICE_MAX + 1) if k / 2 <= top]
        js = {"id": g.id, "y": g["default_years"], "r": DEFAULT_RATE, "mk": mks, "m": data}
        g0 = NINZU_RICE_HAI / 2
        xs = sorted((x for x in ms if x["v"] >= g0), key=lambda x: x["m"]["total"])
        return {"g": g, "n": len(ms), "h0": NINZU_RICE_HAI, "g0": num(g0), "cnt": len(xs), "hai": hai,
                "first": [{"m": x["m"], "v": num(x["v"]), "ih": x["ih"]} for x in xs[:NINZU_ROWS]],
                "src": gt.get("source"), "grows": gt.get("rows") or [],
                "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    return None


def heya_j_rows(g):
    """dehumidifier の guide_table の行から [(除湿能力の下限 L/日, (木造の下限, 上限), (鉄筋の下限, 上限), 表の能力の文字)]。読めなければ None"""
    out = []
    for r in (g.get("guide_table") or {}).get("rows") or []:
        if len(r) < 3:
            return None
        c = re.match(r"([\d.]+)", r[0])
        w, k = re.findall(r"\d+", r[1]), re.findall(r"\d+", r[2])
        if not c or len(w) < 2 or len(k) < 2:
            return None
        out.append((float(c.group(1)), (int(w[0]), int(w[1])), (int(k[0]), int(k[1])), r[0]))
    ok = len(out) >= 3 and all(out[i][0] < out[i + 1][0] and out[i][1][1] <= out[i + 1][1][1] and out[i][2][1] <= out[i + 1][2][1]
                               for i in range(len(out) - 1))
    return out if ok else None


def heya_j_need(rows, t, kind):
    """t 畳・建物 kind（0＝木造・1＝鉄筋）に要る行の番号。表の上限（「○畳未満」）より t が小さい最初の行。
    表のいちばん小さい行より狭い部屋はその行。広すぎるときは None。static/heya_joshitsu.js の need と同じ"""
    return next((i for i, r in enumerate(rows) if t < r[1 + kind][1]), None)


def heya_j_data(per_genre):
    """部屋の広さから衣類乾燥除湿機を選ぶページ用：価格のある除湿機
    [slug, メーカーの番号, 型番, 定格除湿能力 L/日（60Hz）, 除湿方式, 本体価格, 1回の電力量 kWh]"""
    for g, classes in per_genre:
        if g.id != "dehumidifier":
            continue
        rows, usage = heya_j_rows(g), g.get("usage") or {}
        if not rows or not usage.get("default_uses") or max(HEYA_J_JOU) >= rows[-1][1][1]:
            return None
        ms = []
        for c in classes:
            for m in c["ranked"]:
                try:
                    v = float(m.get("capacity_l") or 0)
                except ValueError:
                    continue
                if v > 0:
                    ms.append({"m": m, "v": v, "k": m.get("method") or ""})
        if not ms:
            return None
        mks = sorted({x["m"]["maker"] for x in ms})
        kinds = sorted({x["k"] for x in ms if x["k"]})
        num = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v
        data = [[x["m"]["slug"], mks.index(x["m"]["maker"]), x["m"]["model"], num(x["v"]), x["k"],
                 x["m"]["latest"]["price"], num(float(x["m"]["kwh_per_use"]))] for x in ms]
        js = {"id": g.id, "y": g["default_years"], "r": DEFAULT_RATE, "u": usage["default_uses"], "mk": mks, "m": data,
              "rows": [[num(r[0]), list(r[1]), list(r[2]), r[3]] for r in rows]}
        i = heya_j_need(rows, HEYA_J_T, HEYA_J_KIND)
        need = rows[i][0]
        xs = sorted((x for x in ms if x["v"] >= need - 1e-9), key=lambda x: x["m"]["total"])
        gt = g.get("guide_table") or {}
        return {"g": g, "n": len(ms), "t0": HEYA_J_T, "k0": HEYA_J_KIND, "jou": HEYA_J_JOU, "kinds": kinds,
                "need": num(need), "row": rows[i][3], "cnt": len(xs),
                "first": [{"m": x["m"], "v": num(x["v"]), "k": x["k"]} for x in xs[:NINZU_ROWS]],
                "head": gt.get("head") or [], "trows": gt.get("rows") or [], "src": gt.get("source"),
                "glead": gt.get("lead"), "uses": usage["default_uses"],
                "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    return None


def heya_l_rows(g):
    """light の guide_table の行から [(畳数, 明るさの下限 lm, 標準の明るさ lm, 表示の文字)]。読めなければ None"""
    out = []
    for r in (g.get("guide_table") or {}).get("rows") or []:
        if len(r) < 3:
            return None
        t = re.match(r"[〜～~]([\d.]+)畳", r[0])
        lo, st = re.match(r"([\d,]+)", r[1]), re.match(r"([\d,]+)", r[2])
        if not t or not lo or not st:
            return None
        num = lambda v: int(v) if v.is_integer() else v
        out.append((num(float(t.group(1))), int(lo.group(1).replace(",", "")), int(st.group(1).replace(",", "")),
                    r[0].split("（")[0]))
    ok = len(out) >= 3 and all(out[i][0] < out[i + 1][0] and out[i][1] < out[i + 1][1] for i in range(len(out) - 1))
    return out if ok else None


# 部屋の広さから照明：1日の点灯時間の選択肢（時間）。初期値は年間の点灯時間（genre.json）÷365 の選択肢として別に出す
HEYA_L_HOURS = (2, 3, 4, 8, 10, 12)


def heya_l_data(per_genre):
    """部屋の広さからシーリングライトを選ぶページ用：価格のあるシーリングライト
    [slug, メーカーの番号, 型番, 全光束 lm, 調色（1＝できる）, 本体価格, 年間消費電力量, 取り替えの目安]。
    単価・年数によらず、明るさ・調色・本体価格・電力量のすべてで同じか上の機種が NINZU_ROWS 機種以上ある機種は入れない"""
    for g, classes in per_genre:
        if g.id != "light":
            continue
        rows = heya_l_rows(g)
        if not rows or HEYA_L_T not in [r[0] for r in rows]:
            return None
        ms = []
        for c in classes:
            for m in c["ranked"]:
                try:
                    lm, kwh = int(float(m.get("lumen") or 0)), float(m["annual_kwh"])
                except (TypeError, ValueError):
                    continue
                if lm >= rows[0][1]:
                    ms.append({"m": m, "lm": lm, "tn": 1 if (m.get("toning") or "").strip() == "○" else 0, "kwh": kwh})
        if not ms:
            return None
        keep = []
        for x in ms:
            p = x["m"]["latest"]["price"]
            better = sum(1 for y in ms if y is not x and y["lm"] >= x["lm"] and y["tn"] >= x["tn"]
                         and y["m"]["latest"]["price"] <= p and y["kwh"] <= x["kwh"])
            if better < NINZU_ROWS:
                keep.append(x)
        mks = sorted({x["m"]["maker"] for x in keep})
        num = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v
        data = [[x["m"]["slug"], mks.index(x["m"]["maker"]), x["m"]["model"], x["lm"], x["tn"], x["m"]["latest"]["price"],
                 num(x["kwh"]), x["m"].get("tatami") or ""] for x in keep]
        # 年間消費電力量は W×年間の点灯時間（genre.json の annual_kwh_from_watts）。点灯時間の欄はこの時間との比で電力量を変える
        hours = ((g.get("catalog_csv") or {}).get("annual_kwh_from_watts") or {}).get("hours")
        js = {"id": g.id, "y": g["default_years"], "r": DEFAULT_RATE, "mk": mks, "m": data,
              "rows": [list(r) for r in rows], "h0": hours}
        r0 = next(r for r in rows if r[0] == HEYA_L_T)
        xs = sorted((x for x in ms if x["lm"] >= r0[1]), key=lambda x: x["m"]["total"])
        gt = g.get("guide_table") or {}
        return {"g": g, "n": len(ms), "t0": HEYA_L_T, "rows": rows, "need": r0[1], "std": r0[2], "cnt": len(xs),
                "first": [x for x in xs[:NINZU_ROWS]], "head": gt.get("head") or [], "trows": gt.get("rows") or [],
                "src": gt.get("source"), "h0": hours,
                "hopt": sorted([(h * 365, f"{h}時間") for h in HEYA_L_HOURS]
                               + [(hours, f"約{hours / 365:.1f}時間（年{hours:,}時間）")]) if hours else [],
                "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    return None


def madori_pick(A, L, t, rate, ya, yl, cheap=False):
    """t 畳の部屋のエアコンと照明（どちらもないときは None）。A・L は heya_data・heya_l_data の js の中身。
    総額1位（cheap なら本体最安、同じ価格は総額の安いほう）を {"m": 行, "a": 年間の電気代, "t": 総額}。static/madori.js の pick と同じ"""
    def best(xs):
        key = (lambda x: (x["m"][4 if x["k"] == "a" else 5], x["t"])) if cheap else (lambda x: x["t"])
        return min(xs, key=key) if xs else None
    ac = []
    for m in A["m"]:
        tier = A["t"][m[7]]
        if not m[5] or (tier[1] is not None and tier[1] < t):
            continue
        a = m[5] * rate
        ac.append({"k": "a", "m": m, "a": a, "t": m[4] + a * ya, "i": m[7]})
    if ac:
        i0 = min(x["i"] for x in ac)
        ac = [x for x in ac if x["i"] == i0]
    row = next((r for r in L["rows"] if r[0] == t), None)
    lt = []
    if row:
        for m in L["m"]:
            if m[3] >= row[1]:
                a = m[6] * rate
                lt.append({"k": "l", "m": m, "a": a, "t": m[5] + a * yl})
    return best(ac), best(lt)


def madori_data(hy, hl):
    """部屋ごとのエアコンと照明のページ用。hy・hl は heya_data・heya_l_data の結果（どちらかがなければ作らない）"""
    if not hy or not hl:
        return None
    A, L = (json.loads(x["js"].replace("<\\/", "</")) for x in (hy, hl))
    ga, gl = hy["g"], hl["g"]
    ya, yl = ga["default_years"], gl["default_years"]
    rate = DEFAULT_RATE
    rooms, sums = [], {"p": 0, "a": 0, "t": 0, "cp": 0, "ct": 0}
    for n, t in enumerate(MADORI_ROOMS):
        if not t:
            continue
        b, c = madori_pick(A, L, t, rate, ya, yl), madori_pick(A, L, t, rate, ya, yl, cheap=True)
        items = []
        for k, x, y in (("a", b[0], c[0]), ("l", b[1], c[1])):
            if not x:
                continue
            m = x["m"]
            if k == "a":
                it = {"k": k, "g": ga, "slug": m[0], "maker": A["mk"][m[1]], "model": m[2], "p": m[4],
                      "note": A["t"][m[7]][2] + (f"・{A['t'][m[7]][1]}畳の目安" if A["t"][m[7]][1] else "")}
                sums["cp"] += y["m"][4]
            else:
                it = {"k": k, "g": gl, "slug": m[0], "maker": L["mk"][m[1]], "model": m[2], "p": m[5],
                      "note": f"{m[3]:,}lm・{m[7]}"}
                sums["cp"] += y["m"][5]
            it.update(a=x["a"], t=x["t"], y=ya if k == "a" else yl)
            sums["p"] += it["p"]
            sums["a"] += x["a"]
            sums["t"] += x["t"]
            sums["ct"] += y["t"]
            items.append(it)
        rooms.append({"n": n + 1, "t": t, "items": items})
    if not rooms or not any(r["items"] for r in rooms):
        return None
    jou = [j for j in MADORI_JOU if any(r[0] == j for r in L["rows"]) or j > L["rows"][-1][0]]
    return {"ga": ga, "gl": gl, "rooms": rooms, "s": sums, "jou": jou, "def": MADORI_ROOMS, "ya": ya, "yl": yl,
            "lmax": L["rows"][-1][0], "asrc": hy.get("src"), "lsrc": hl.get("src"),
            "num": lambda v: int(v) if isinstance(v, float) and v.is_integer() else v,
            "ajs": hy["js"], "ljs": hl["js"]}


def tv_size_data(per_genre):
    """視聴距離からテレビのサイズを選ぶページ用：価格のあるテレビ（解像度が4K側・ハイビジョン側のどちらかの機種）
    [slug, メーカーの番号, 型番, 画面サイズ V型, 0＝4K・1＝ハイビジョン, 本体価格, 年間消費電力量, 区分の番号]"""
    for g, classes in per_genre:
        if g.id != "tv":
            continue
        ms = []
        for ci, c in enumerate(classes):
            for m in c["ranked"]:
                k = next((i for i, rs in enumerate(TV_SIZE_RES) if m.get("resolution") in rs), None)
                v = m.get(g["class_field"])
                if k is None or not v:
                    continue
                ms.append({"m": m, "k": k, "v": int(float(v)), "ci": ci})
        if not any(x["k"] == 0 for x in ms):
            return None
        mks = sorted({x["m"]["maker"] for x in ms})
        en = energy_of(g)
        num = lambda v: int(v) if isinstance(v, float) and v.is_integer() else v
        rows = [[x["m"]["slug"], mks.index(x["m"]["maker"]), x["m"]["model"], x["v"], x["k"], x["m"]["latest"]["price"],
                 num(x["m"]["annual_kwh"]), x["ci"]] for x in ms]
        js = {"id": g.id, "y": g["default_years"], "rk": en["key"], "r": en["price"], "c": [c["id"] for c in classes],
              "h": TV_SIZE_H, "mk": mks, "m": rows}
        gt = g.get("guide_table") or {}
        return {"g": g, "n": len(ms), "n4": sum(1 for x in ms if x["k"] == 0), "d": TV_SIZE_D, "k": TV_SIZE_K, "h": TV_SIZE_H,
                "first": tv_size_rows(ms, TV_SIZE_D, 0), "src": gt.get("source"),
                "sizes": [(v, v * TV_SIZE_H) for v in (32, 43, 50, 55, 65, 75)],
                "classes": {c["id"]: c for c in classes},
                "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}
    return None


def kata_data(per_genre, raw):
    """型番で調べるページ用：data/kata.json の機種を区分に振り分ける（区分は genre.json の classes の番号、どれにも入らなければ -1）。
    買い替えの計算欄（swap_data）と同じジャンルだけ。返り値は (ページの表の行, kata.json の中身)"""
    sw = {x["id"] for x in swap_data(per_genre)}
    rows, js = [], []
    for g, _ in per_genre:
        x = raw["genres"].get(g.id)
        if not x or g.id not in sw:
            continue
        cls = g["classes"]
        ids = [c["id"] for c in cls]
        ms = []
        for mi, model, kwh, size, y, *sf in x["models"]:  # sf＝まとめた色違いの末尾の記号（「-N -W」）
            c = class_of(g, {g["class_field"]: size})
            ms.append([mi, model, kwh, ids.index(c["id"]) if c else -1, y, *sf])
        years = collections.Counter(m[4] for m in ms if m[4])
        frm = min((y for y, n in years.items() if n >= KATA_FROM_N), default=None)
        rows.append({"g": g, "n": len(ms), "from": frm, "downloaded": x["downloaded"]})
        js.append({"id": g.id, "n": g["name"], "c": [c["label"] for c in cls], "ci": ids,
                   "mk": x["makers"], "m": ms})
    return rows, js


def kurabe_data(per_genre):
    """機種を選んで比べるページ（static/kurabe.js）用：ジャンルごとの、価格のある機種が2つ以上の区分。
    初めに選んでおく区分は本体価格と電気代の図と同じ（価格のある機種が最も多い区分。上限のない区分はほかにあれば使わない）。
    最初の家電の初めの区分だけ、総額1位・本体が最安（1位と同じなら2位）・残りで総額が最も安い機種の表をページに書いておく"""
    out = []
    for g, classes in per_genre:
        cs = [c for c in classes if len(c["ranked"]) >= 2]
        if not cs:
            continue
        en, usage = energy_of(g), g.get("usage")
        capped = [i for i, c in enumerate(cs) if c.get("max", 0) < 9999 and "以上" not in c["label"]] or range(len(cs))
        d = max(capped, key=lambda i: len(cs[i]["ranked"]))
        out.append({"g": g, "cs": cs, "d": d, "en": en,
                    "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")})
    if not out:
        return None
    js = [{"id": x["g"].id, "n": x["g"]["name"], "y": x["g"]["default_years"], "d": x["d"],
           "rk": x["en"]["key"], "r": x["en"]["price"], "ru": x["en"]["price_unit"], "cw": x["cw"],
           **({"u": x["g"]["usage"]["default_uses"], "w": x["g"]["usage"].get("default_water_yen_per_m3")}
              if x["g"].get("usage") else {}),
           "c": [{"id": c["id"], "l": c["label"] + (f"（{c['fit']}）" if c.get("fit") else ""), "n": len(c["ranked"])}
                 for c in x["cs"]]} for x in out]
    x = out[0]
    c = x["cs"][x["d"]]
    r = c["ranked"]
    cheap = min(r, key=lambda m: (m["latest"]["price"], m["annual_cost"]))
    picks = [r[0], cheap if cheap is not r[0] else r[1]]
    rest = [m for m in r if m not in picks]
    if rest:
        picks.append(rest[0])
    rank = {m["slug"]: i + 1 for i, m in enumerate(r)}
    lo = min(m["total"] for m in picks)
    sp = spec_rows(x["g"]["specs"], picks)
    specs = [{"l": s[0] + (f"（{s[1]}）" if s[1] else ""), "v": [v[i] for v in sp["sv"]],
              "diff": len({v[i] for v in sp["sv"]}) > 1} for i, s in enumerate(sp["sp"])]
    return {"rows": out, "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
            "first": {"x": x, "c": c, "n": len(r), "picks": [{"m": m, "rank": rank[m["slug"]], "diff": m["total"] - lo}
                                                             for m in picks], "specs": specs}}


def nensu_data(per_genre):
    """使用年数の目安のページ用：ジャンルごとに、目安の区分（選び方の表と同じ：価格のある機種が最も多い区分。上限のない区分は
    ほかにあれば使わない）の本体最安値の中央値・年間の費用の中央値（価格のある機種）と、使用年数の初期値の分の費用が本体の何倍か"""
    rows = []
    for g, classes in per_genre:
        cs = [c for c in classes if len(c["ranked"]) >= GUIDE_MIN]
        if not cs:
            continue
        capped = [c for c in cs if c.get("max", 0) < 9999 and "以上" not in c["label"]] or cs
        c = max(capped, key=lambda c: len(c["ranked"]))
        r = c["ranked"]
        en, usage = energy_of(g), g.get("usage")
        years = g["default_years"]
        price = statistics.median(m["latest"]["price"] for m in r)
        cost = statistics.median(m["annual_cost"] for m in r)
        rows.append({"g": g, "c": c, "n": len(r), "years": years, "price": price, "cost": cost, "life": cost * years,
                     "ratio": cost * years / price, "cross": price / cost if cost > 0 else None,
                     "sp": price / (price + cost * years) * 100,  # 本体＋目安の年数分の費用のうち本体の割合（%。表の割合の棒）
                     "best": r[0],  # その区分の総額1位（次に見る機種として名前の下に）
                     "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")})
    if len(rows) < 2:
        return None
    rows.sort(key=lambda x: -x["ratio"])
    return {"rows": rows, "n_over": sum(1 for x in rows if x["ratio"] >= 1)}


def eco_row(c):
    """区分の総額の上位 ECO_TOP 機種のうち年間の費用が最も安い機種と総額1位の比較（eco_data・eco_genre で共用）。
    同じ費用なら本体の安い機種。上位に限るのは、本体が何十万円も高い機種が区分の最安の電気代になることがあるため"""
    r = c["ranked"]
    best = r[0]
    rk, eco = min(enumerate(r[:ECO_TOP], 1), key=lambda t: (t[1]["annual_cost"], t[1]["latest"]["price"]))
    same = eco["slug"] == best["slug"]
    dp = eco["latest"]["price"] - best["latest"]["price"]
    dc = best["annual_cost"] - eco["annual_cost"]
    pay = dp / dc if not same and dc > 0 else None
    return {"c": c, "n": len(r), "best": best, "eco": eco, "rk": rk, "same": same, "dp": dp, "dc": dc, "pay": pay,
            "dt": eco["total"] - best["total"]}


ECO_LOW_N = 5  # ジャンル別の電気代が安い機種のページで、区分ごとに載せる機種の数
ECO_LOW_POOL = 30  # その機種を選ぶ範囲（総額の上位この数。業務用のような本体が何十万円も高い機種が並ぶのを避ける）


def eco_genre(g, classes, top_id=None):
    """ジャンル別の電気代が安い機種のページ用（<ジャンル>/denkidai-yasui.html。「冷蔵庫 電気代 安い」で来る人向け）：
    価格のある機種が GUIDE_MIN 以上の区分ごとに、総額の上位 ECO_LOW_POOL 機種から年間の費用（初期値）の安い順に ECO_LOW_N 機種
    （同じ費用なら本体の安い順）と、
    総額の上位から選んだ機種と総額1位の比較（eco_row）。載せる区分がなければ None"""
    rows = []
    for c in classes:
        r = c["ranked"]
        if len(r) < GUIDE_MIN:
            continue
        rank = {m["slug"]: i for i, m in enumerate(r, 1)}
        low = sorted(r[:ECO_LOW_POOL], key=lambda m: (m["annual_cost"], m["latest"]["price"]))[:ECO_LOW_N]
        row = eco_row(c)
        row["low"] = [{"m": m, "rk": rank[m["slug"]], "dc": m["annual_cost"] - low[0]["annual_cost"]} for m in low]
        row["lo"] = min(m["annual_cost"] for m in r)  # 区分の価格のある全機種の年間の費用の幅（見出しに1行で）
        row["hi"] = max(m["annual_cost"] for m in r)
        rows.append(row)
    if not rows:
        return None
    en, usage = energy_of(g), g.get("usage")
    main = next((x for x in rows if x["c"]["id"] == top_id), None) or max(rows, key=lambda x: x["n"])
    return {"g": g, "rows": rows, "years": g["default_years"], "main": main, "far": ECO_FAR, "top": ECO_TOP, "pool": ECO_LOW_POOL,
            "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")}


ECO_R_LO, ECO_R_HI = 5, 80  # 電気が安い機種のページの単価の欄の範囲（円/kWh。欄の値は0.1円単位に丸める＝static/eco.js と同じ）


def eco_cands(ranked, years):
    """電気代が安い機種のページの単価の欄（static/eco.js）用：ECO_R_LO〜ECO_R_HI 円/kWh の0.1円ごとのどれかの単価で、
    総額の上位 ECO_TOP に入る機種（初期値の総額の順）。欄の値も0.1円単位なので、この機種だけで上位 ECO_TOP と総額1位を出し直せる。
    総額は Python と JS で同じ順の計算（本体＋（年間消費電力量×単価＋水道代）×年数）、同じ総額なら初期値の順位が上の機種"""
    xs = [(m["latest"]["price"], m["annual_kwh"], m["annual_water_cost"] or 0) for m in ranked]
    keep = []
    for i, (p, k, w) in enumerate(xs):  # 本体・電力量・水道代のどれも負けていない機種が ECO_TOP 以上あれば、どの単価でも上位に入らない
        beat = sum(1 for j, (p2, k2, w2) in enumerate(xs)
                   if j != i and p2 <= p and k2 <= k and w2 <= w and (j < i or (p2, k2, w2) != (p, k, w)))
        if beat < ECO_TOP:
            keep.append(i)
    if len(keep) <= ECO_TOP:
        return keep
    got = set()
    for t in range(ECO_R_LO * 10, ECO_R_HI * 10 + 1):
        r = t / 10
        got.update(sorted(keep, key=lambda i: (xs[i][0] + (xs[i][1] * r + xs[i][2]) * years, i))[:ECO_TOP])
    return sorted(got)


def eco_data(per_genre):
    """電気代が最も安い機種のページ用：価格のある機種が GUIDE_MIN 以上の区分ごとに、総額（初期値の年数）の上位 ECO_TOP 機種のうち
    年間の費用（電気代・ガス代＋水道代。初期値）が最も安い機種と総額1位を比べ、本体の差額を年間の費用の差で取り戻す年数（eco_row）。
    js は単価の欄で出し直すための機種（eco_cands。ガスのジャンルは電気料金単価で変わらないので入れない）"""
    out, n, n_same, pays, js = [], 0, 0, [], []
    fx_same, fx_pays = 0, []  # 単価の欄で出し直さない区分（ガスのジャンル）の「1位と同じ」の数と取り戻す年数（リードの数に足す）
    for g, classes in per_genre:
        en, usage = energy_of(g), g.get("usage")
        years = g["default_years"]
        rows, jcs = [], []
        for c in classes:
            r = c["ranked"]
            if len(r) < GUIDE_MIN:
                continue
            n += 1
            row = eco_row(c)
            if row["same"]:
                n_same += 1
                fx_same += en["gas"]
            elif row["pay"] is not None:
                pays.append(row["pay"])
                if en["gas"]:
                    fx_pays.append(row["pay"])
            rows.append(row)
            if not en["gas"]:
                jcs.append({"id": c["id"], "l": c["label"] + (f"（{c['fit']}）" if c.get("fit") else ""), "n": len(r),
                            "m": [[r[i]["slug"], r[i]["model"], r[i]["maker"], r[i]["latest"]["price"], r[i]["annual_kwh"],
                                   r[i]["annual_water_cost"] or 0] for i in eco_cands(r, years)]})
        if rows:
            out.append({"g": g, "rows": rows, "years": years,
                        "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")})
            if jcs:
                js.append({"g": g.id, "y": years, "cw": out[-1]["cw"], "c": jcs})
    if len(out) < 2:
        return None
    # 総額1位でない区分は、取り戻す年数がいつも使用年数の目安より長い（短ければ総額でも1位になる）
    return {"genres": out, "n": n, "n_same": n_same, "far": ECO_FAR, "top": ECO_TOP,
            "med_pay": statistics.median(pays) if pays else None, "js": js, "rlo": ECO_R_LO, "rhi": ECO_R_HI,
            "fx_same": fx_same, "fx_pays": " ".join(repr(x) for x in fx_pays)}


YOSAN_LADDER = sorted(int(d * 10 ** k) for k in range(2, 7) for d in (1, 1.5, 2, 3, 5, 7))  # 予算の区切り（100円〜700万円の1・1.5・2・3・5・7）


def yosan_steps(r):
    """本体の安い順に見て、それまでのどの機種より総額（初期値の年数）が安い機種だけ（最後が区分の総額1位）。同じ本体価格なら総額の安いほう"""
    steps, low = [], None
    for m in sorted(r, key=lambda m: (m["latest"]["price"], m["total"])):
        if low is None or m["total"] < low:
            steps.append(m)
            low = m["total"]
    return steps


def budget_label(b):
    return f"{b / 10000:g}万円" if b >= 10000 else f"{b:,}円"


def yosan_genre(g, classes, top_id=None):
    """ジャンル別の予算のページ用（<ジャンル>/yosan.html。「冷蔵庫 5万円以下」で来る人向け）：価格のある機種が GUIDE_MIN 以上の区分ごとに、
    区切りのよい予算（YOSAN_LADDER）で「○円以下なら総額1位はどれか」。総額1位の機種が替わる予算だけを並べる。載せる区分がなければ None"""
    rows = []
    for c in classes:
        r = c["ranked"]
        if len(r) < GUIDE_MIN:
            continue
        rank = {m["slug"]: i for i, m in enumerate(r, 1)}
        steps = yosan_steps(r)
        top = steps[-1]
        prices = sorted(m["latest"]["price"] for m in r)
        out = []
        for i, m in enumerate(steps):
            lo = m["latest"]["price"]
            hi = steps[i + 1]["latest"]["price"] if i + 1 < len(steps) else None
            b = next((b for b in YOSAN_LADDER if b >= lo and (hi is None or b < hi)), None)
            if b is None:  # 次の機種までの間に区切りの予算がない（すぐ上の予算では次の機種が1位）
                continue
            out.append({"b": b, "label": budget_label(b), "m": m, "rk": rank[m["slug"]], "dt": m["total"] - top["total"],
                        "n": sum(1 for p in prices if p <= b)})
        if out:
            rows.append({"c": c, "n": len(r), "steps": out})
    if not rows:
        return None
    en, usage = energy_of(g), g.get("usage")
    # title・description の例：選び方の目安の区分（top_id。なければ価格のある機種が最も多い区分）の予算に、
    # ほかの区分で多い予算を足して3つまで（安い順）
    main = next((x for x in rows if x["c"]["id"] == top_id), None) or max(rows, key=lambda x: x["n"])
    bs = [s["b"] for s in main["steps"]][:3]
    freq = collections.Counter(s["b"] for x in rows for s in x["steps"])
    for b, _ in freq.most_common():
        if len(bs) >= 3:
            break
        if b not in bs:
            bs.append(b)
    eg = [budget_label(b) + "以下" for b in sorted(bs)]
    return {"g": g, "rows": rows, "years": g["default_years"], "main": main, "eg": eg,
            "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")}


def yosan_data(per_genre):
    """予算別のページ用：価格のある機種が GUIDE_MIN 以上の区分ごとに、本体の安い順に見て、それまでのどの機種より総額（初期値の年数）が
    安い機種だけを並べる（＝本体をその価格までに抑えたときの総額1位。最後が区分の総額1位）。同じ本体価格なら総額の安いほう"""
    out, n, steps_n, saves = [], 0, [], []
    for g, classes in per_genre:
        rows = []
        for c in classes:
            r = c["ranked"]
            if len(r) < GUIDE_MIN:
                continue
            n += 1
            rank = {m["slug"]: i for i, m in enumerate(r, 1)}
            steps = yosan_steps(r)
            top = steps[-1]
            steps_n.append(len(steps))
            if len(steps) > 1:
                # いちばん安い本体の機種から総額1位に替えると、本体はいくら高く、総額はいくら安くなるか
                saves.append(steps[0]["total"] - top["total"])
            rows.append({"c": c, "n": len(r), "steps": [
                {"m": m, "rk": rank[m["slug"]], "dt": m["total"] - top["total"]} for m in steps]})
        if rows:
            en, usage = energy_of(g), g.get("usage")
            out.append({"g": g, "rows": rows, "years": g["default_years"],
                        "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")})
    if len(out) < 2:
        return None
    return {"genres": out, "n": n, "n_one": sum(1 for x in steps_n if x == 1),
            "med_save": statistics.median(saves) if saves else None}


def nesagari_data(pairs):
    """値下がりのページ用：home_drops（(ジャンル, 機種) の組）をジャンルの並びのまま、ジャンルごとに下落率の大きい順に。
    値下がりした機種が2ジャンル以上にあるときだけ"""
    by = {}
    for g, m in pairs:
        by.setdefault(g.id, (g, []))[1].append(m)
    out = []
    for g, ms in by.values():
        ms.sort(key=lambda m: -m["drop"]["rate"])
        out.append({"g": g, "rows": ms, "years": g["default_years"]})
    if len(out) < 2:
        return None
    allm = [m for x in out for m in x["rows"]]
    return {"genres": out, "n": len(allm), "n_top": sum(1 for m in allm if m["rank"] and m["rank"] <= NESAGARI_TOP),
            "max_rate": max(m["drop"]["rate"] for m in allm)}


def ugoki_data(per_genre, days=UGOKI_DAYS, fresh=UGOKI_FRESH, min_n=UGOKI_MIN):
    """本体価格の動きのページ用：区分ごとに、最安値が days 日前ごろより UGOKI_RATE 以上下がった・上がった機種の数。
    多くの機種は価格が変わらず中央値は0%になるため、中央値は出さない。比べられた機種が min_n 以上の区分だけ、2区分以上あるときだけ"""
    lates = [dt.date.fromisoformat(m["latest"]["date"]) for _, cs in per_genre for c in cs for m in c["ranked"]]
    if not lates:
        return None
    newest = max(lates)

    def move(m):
        end = dt.date.fromisoformat(m["latest"]["date"])
        if (newest - end).days > fresh:
            return None
        prev = [e for e in m["history"] if e.get("price")
                and end - dt.timedelta(days=2 * days) <= dt.date.fromisoformat(e["date"]) <= end - dt.timedelta(days=days)]
        return (m["latest"]["price"] - prev[-1]["price"]) / prev[-1]["price"] if prev else None

    def summary(rs):
        return {"n": len(rs), "down": sum(1 for r in rs if r <= -UGOKI_RATE), "up": sum(1 for r in rs if r >= UGOKI_RATE)}

    out, allr = [], []
    for g, classes in per_genre:
        rows, grs = [], []
        for c in classes:
            rs = [r for r in (move(m) for m in c["ranked"]) if r is not None]
            grs += rs
            if len(rs) >= min_n:
                rows.append({"c": c, **summary(rs)})
        if rows:
            out.append({"g": g, "rows": rows, **summary(grs)})
            allr += grs
    if sum(len(x["rows"]) for x in out) < 2:
        return None
    return {"genres": out, "days": days, "newest": newest, **summary(allr)}


def ninki_genre(g, classes, top_id=None):
    """ジャンル別の人気のページ用（<ジャンル>/ninki.html。「冷蔵庫 人気ランキング」で来る人向け）：区分ごとに人気の上位 POPULAR_N 機種
    （区分ページと同じ c["popular"]）の総額の順位と総額1位との差。人気の機種がある区分がなければ None"""
    rows = [{"c": c, "best": c["ranked"][0], "ms": c["popular"]} for c in classes if c.get("popular")]
    if not rows:
        return None
    en, usage = energy_of(g), g.get("usage")
    main = next((x for x in rows if x["c"]["id"] == top_id), None) or max(rows, key=lambda x: len(x["c"]["ranked"]))
    return {"g": g, "rows": rows, "years": g["default_years"], "main": main,
            "n_same": sum(1 for r in rows if r["ms"][0]["rank"] == 1),
            "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")}


def gekkan_genre(g, classes, top_id=None):
    """ジャンル別の「1ヶ月の電気代」のページ用（<ジャンル>/denkidai.html。「冷蔵庫 電気代 1ヶ月」で来る人向け）：
    区分ごとに、載っている全機種（価格のない機種も。電気代は価格に関係しないため）の年間の費用の少ない1割・中央値・多い1割を月額で、
    総額の上位 ECO_LOW_POOL 機種（電気代が安い機種のページと同じ。全体の最少だと本体が数十万円の機種になるため）で費用が最も少ない機種。機種が GEKKAN_MIN 以上の区分だけ。載せる区分がなければ None"""
    def q(xs, p):
        return xs[round(p * (len(xs) - 1))]
    rows = []
    for c in classes:
        ms = c["ranked"] + c["unpriced"]
        if len(ms) < GEKKAN_MIN:
            continue
        cs = sorted(m["annual_cost"] for m in ms)
        low = min(c["ranked"][:ECO_LOW_POOL], key=lambda m: (m["annual_cost"], m["total"])) if c["ranked"] else None
        rows.append({"c": c, "n": len(ms), "lo": q(cs, 0.1), "med": statistics.median(cs), "hi": q(cs, 0.9),
                     "min": cs[0], "max": cs[-1], "low": low})
    if not rows:
        return None
    en, usage = energy_of(g), g.get("usage")
    main = next((x for x in rows if x["c"]["id"] == top_id), None) or max(rows, key=lambda x: x["n"])
    return {"g": g, "rows": rows, "main": main, "n": sum(x["n"] for x in rows), "en": en, "pool": ECO_LOW_POOL,
            "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else ""),
            "date": max((r["low"]["latest"]["date"] for r in rows if r["low"]), default=None)}


def jumyou_genre(g, classes, top_id=None):
    """ジャンル別の使用年数の目安のページ用（<ジャンル>/nensu.html）：価格のある機種が JUMYOU_MIN 以上の区分ごとに、
    本体最安値の中央値・年間の費用の中央値（全ジャンルの nensu_data と同じ求め方）、使用年数の初期値の分の費用と本体の何倍か、
    費用が本体を超えるまでの年数、総額1位の機種。載せる区分がなければ None"""
    years = g["default_years"]
    rows = []
    for c in classes:
        r = c["ranked"]
        if len(r) < JUMYOU_MIN:
            continue
        price = statistics.median(m["latest"]["price"] for m in r)
        cost = statistics.median(m["annual_cost"] for m in r)
        rows.append({"c": c, "n": len(r), "price": price, "cost": cost, "life": cost * years,
                     "ratio": cost * years / price, "cross": price / cost if cost > 0 else None, "best": r[0]})
    if not rows:
        return None
    en, usage = energy_of(g), g.get("usage")
    main = next((x for x in rows if x["c"]["id"] == top_id), None) or max(rows, key=lambda x: x["n"])
    return {"g": g, "rows": rows, "main": main, "years": years, "en": en,
            "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else ""),
            "date": max(x["best"]["latest"]["date"] for x in rows)}


def ninki_data(per_genre, pop_dates):
    """人気の機種と総額のページ用：区分ごとに人気の上位 NINKI_N 機種の、同じ区分の総額の順位と総額1位との差。
    人気の機種がある区分が2つ以上あるときだけ。要約は人気1位の機種が総額1位・NESAGARI_TOP 位以内の区分の数"""
    out, firsts = [], []
    for g, classes in per_genre:
        rows = [{"c": c, "best": c["ranked"][0], "ms": c["popular"][:NINKI_N]}
                for c in classes if c.get("popular")]
        if not rows:
            continue
        firsts += [r["ms"][0] for r in rows]
        out.append({"g": g, "rows": rows, "years": g["default_years"], "date": pop_dates.get(g.id),
                    "n": sum(len(r["ms"]) for r in rows)})
    if len(firsts) < 2:
        return None
    return {"genres": out, "n_cls": len(firsts), "n_same": sum(1 for m in firsts if m["rank"] == 1),
            "n_top": sum(1 for m in firsts if m["rank"] <= NESAGARI_TOP),
            "med_over": statistics.median(m["over_best"] for m in firsts),
            "date": max((x["date"] for x in out if x["date"]), default=None, key=lambda d: d[1])}


GAP_MIN = 3  # 型落ち・星の答えの1行で比べる組の機種数の下限（中央値を比べるので少なすぎる組は使わない）


def _gap(c, a, b, a_name, b_name):
    """答えの1行用：組 a（新しい・星の多い）と組 b（型落ち・星の少ない）の本体と年間の費用の中央値の差（b − a）"""
    if len(a) < GAP_MIN or len(b) < GAP_MIN:
        return None
    med = lambda xs, k: statistics.median(k(m) for _, m in xs)
    return {"c": c, "a": a_name, "b": b_name, "na": len(a), "nb": len(b),
            "dp": round(med(b, lambda m: m["latest"]["price"]) - med(a, lambda m: m["latest"]["price"])),
            "dc": round(med(b, lambda m: m["annual_cost"]) - med(a, lambda m: m["annual_cost"]))}


def _main_gap(gaps, top_id):
    """答えの1行に使う区分：選び方の目安の区分（top_id）、なければ比べる機種の最も多い区分"""
    gaps = [x for x in gaps if x]
    if not gaps:
        return None
    # 目安の区分がないときは、上限のない「〜以上」の区分（大きさの違う機種が混ざる）を避けて機種の最も多い区分
    bounded = [x for x in gaps if "以上" not in x["c"]["label"].split("（")[0]] or gaps
    return next((x for x in gaps if x["c"]["id"] == top_id), None) or max(bounded, key=lambda x: x["na"] + x["nb"])


def _grp_row(c, n, win, names, grp, years):
    """型落ち・省エネの星のページの1区分の行：組ごとの機種数・本体と年間の費用の中央値・総額の中央値（tot）と、
    総額の中央値の棒（tw＝区分の中で最も高い組に対する長さ%、sp＝本体の中央値の割合%）、最も安い組との差（dt）。
    総額の中央値が最も安い組は lo（組が1つだけなら比べないので None）"""
    med = statistics.median
    out = []
    for k, x in enumerate(grp):
        s = {"name": names[k], "n": len(x), "best": x[0][1] if x else None, "rk": x[0][0] if x else None,
             "price": med(m["latest"]["price"] for _, m in x) if x else None,
             "cost": med(m["annual_cost"] for _, m in x) if x else None,
             "tot": med(m["total"] for _, m in x) if x else None}
        if x:
            run = s["cost"] * years
            s["sp"] = 100 * s["price"] / (s["price"] + run) if s["price"] + run > 0 else 100
        out.append(s)
    have = [s for s in out if s["n"]]
    hi, lo = max(s["tot"] for s in have), min(have, key=lambda s: s["tot"])
    for s in have:
        s["tw"] = 100 * s["tot"] / hi if hi > 0 else 0
        s["dt"] = round(s["tot"] - lo["tot"])
    return {"c": c, "n": n, "win": win, "grp": out, "lo": out.index(lo) if len(have) >= 2 else None}


def kataochi_genre(g, classes, top_id=None):
    """型落ちのページ用（1ジャンル分）：価格のある機種が GUIDE_MIN 以上の区分ごとに、掲載年（listed_on の年）で
    ジャンルの最新の年・その1年前・それより前の3つに分け、機種数・本体と年間の費用の中央値・総額（初期値の年数）が最も上位の機種。
    2つ以上の組に機種がある区分だけ。掲載日は省エネ型製品情報サイトへの掲載日で、発売年とは限らない。
    掲載日のデータがないジャンルは "missing"、載せる区分がなければ None"""
    ys = [int(m["listed_on"][:4]) for c in classes for m in c["ranked"] if m.get("listed_on")]
    if not ys:
        return "missing" if any(c["ranked"] for c in classes) else None
    y0 = max(ys)
    names = [f"{y0}年", f"{y0 - 1}年", f"{y0 - 2}年以前"]
    rows, wins, gaps = [], [0, 0, 0], []
    for c in classes:
        r = c["ranked"]
        if len(r) < GUIDE_MIN:
            continue
        grp = [[], [], []]
        for i, m in enumerate(r, 1):
            if m.get("listed_on"):
                grp[min(y0 - int(m["listed_on"][:4]), 2)].append((i, m))
        if sum(1 for x in grp if x) < 2:
            continue
        gaps.append(_gap(c, grp[0], grp[1] + grp[2], names[0], f"{y0 - 1}年以前" if grp[2] else names[1]))
        win = next((k for k, x in enumerate(grp) if x and x[0][0] == 1), None)
        if win is not None:
            wins[win] += 1
        rows.append(_grp_row(c, len(r), win, names, grp, g["default_years"]))
    if not rows:
        return None
    en, usage = energy_of(g), g.get("usage")
    return {"g": g, "rows": rows, "years": g["default_years"], "y0": y0, "names": names, "wins": wins,
            "gap": _main_gap(gaps, top_id), "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")}


def kataochi_data(per_genre):
    """型落ちのページ（全ジャンル）用：kataochi_genre をジャンルごとにまとめる"""
    out, missing = [], []
    for g, classes in per_genre:
        x = kataochi_genre(g, classes)
        if x == "missing":
            missing.append(g["name"])
        elif x:
            out.append(x)
    if len(out) < 2:
        return None
    return {"genres": out, "n": sum(len(x["rows"]) for x in out),
            "wins": [sum(x["wins"][k] for x in out) for k in range(3)], "missing": missing}


def _stars(m):
    try:
        return float(m.get("stars") or "")
    except ValueError:
        return None


def hoshi_genre(g, classes, top_id=None):
    """省エネの星と総額のページ用（1ジャンル分）：価格のある機種が GUIDE_MIN 以上の区分ごとに、星（多段階評価点）で HOSHI_GROUPS に分け、
    機種数・本体と年間の費用の中央値・総額（初期値の年数）が最も上位の機種。2つ以上の組に機種がある区分だけ。
    星のデータがないジャンルは "missing"、載せる区分がなければ None"""
    if not any(_stars(m) is not None for c in classes for m in c["ranked"]):
        return "missing" if any(c["ranked"] for c in classes) else None
    rows, gaps = [], []
    wins = [0] * len(HOSHI_GROUPS)
    for c in classes:
        r = c["ranked"]
        if len(r) < GUIDE_MIN:
            continue
        grp = [[] for _ in HOSHI_GROUPS]
        for i, m in enumerate(r, 1):
            st = _stars(m)
            if st is not None:
                k = max(j for j, (lo, _) in enumerate(HOSHI_GROUPS) if st >= lo or j == 0)
                grp[k].append((i, m))
        if sum(1 for x in grp if x) < 2:
            continue
        ok = [k for k, x in enumerate(grp) if len(x) >= GAP_MIN]
        if len(ok) >= 2:
            gaps.append(_gap(c, grp[ok[-1]], grp[ok[0]], HOSHI_GROUPS[ok[-1]][1], HOSHI_GROUPS[ok[0]][1]))
        win = next((k for k, x in enumerate(grp) if x and x[0][0] == 1), None)
        if win is not None:
            wins[win] += 1
        rows.append(_grp_row(c, len(r), win, [HOSHI_GROUPS[k][1] for k in range(len(grp))], grp, g["default_years"]))
    if not rows:
        return None
    en, usage = energy_of(g), g.get("usage")
    return {"g": g, "rows": rows, "years": g["default_years"], "wins": wins, "names": [n for _, n in HOSHI_GROUPS],
            "gap": _main_gap(gaps, top_id),
            "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")}


def hoshi_data(per_genre):
    """省エネの星と総額のページ（全ジャンル）用：hoshi_genre をジャンルごとにまとめる。星の列があるジャンルが2つ以上あるときだけ"""
    out, missing = [], []
    for g, classes in per_genre:
        x = hoshi_genre(g, classes)
        if x == "missing":
            missing.append(g["name"])
        elif x:
            out.append(x)
    if len(out) < 2:
        return None
    return {"genres": out, "n": sum(len(x["rows"]) for x in out),
            "wins": [sum(x["wins"][k] for x in out) for k in range(len(HOSHI_GROUPS))],
            "names": [n for _, n in HOSHI_GROUPS], "missing": missing}


def saizu_genre(g, classes):
    """サイズと総額のページ用（1ジャンル分）：大きさの順に並ぶ区分（min のある区分を where ごとに min の順、または SAIZU_ORDER）の
    総額1位（価格のある機種が GUIDE_MIN 以上の区分だけ）と、すぐ小さい区分の1位との総額・年間の費用の差。
    「すぐ小さい区分」が表にない（価格のある機種が少ない）ときは差を出さない。2区分以上が並ぶ組がなければ None"""
    if g.id in SAIZU_ORDER:
        by_id = {c["id"]: c for c in classes}
        chains = [[by_id[i] for i in SAIZU_ORDER[g.id] if i in by_id]]
    else:
        groups = {}
        for c in classes:
            if isinstance(c.get("min"), (int, float)) and "value" not in c:
                groups.setdefault(json.dumps(c.get("where"), sort_keys=True, ensure_ascii=False), []).append(c)
        chains = [sorted(v, key=lambda c: c["min"]) for v in groups.values()]
    tables, steps = [], []
    for chain in chains:
        rows, prev, st = [], None, []
        for c in chain:
            r = c["ranked"]
            if len(r) < GUIDE_MIN:
                prev = None
                continue
            b = r[0]
            row = {"c": c, "n": len(r), "best": b, "d_total": None, "d_cost": None}
            if prev:
                row["d_total"] = b["total"] - prev["total"]
                row["d_cost"] = b["annual_cost"] - prev["annual_cost"]
                st.append(row["d_total"])
            rows.append(row)
            prev = b
        if len(rows) >= 2:
            tables.append(rows)
            steps += st
    if not tables:
        return None
    en, usage = energy_of(g), g.get("usage")
    return {"g": g, "tables": tables, "years": g["default_years"], "steps": steps,
            "n_steps": len(steps), "n_down": sum(1 for d in steps if d < 0),
            "median": statistics.median(steps) if steps else None,
            "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")}


def saizu_data(per_genre):
    """サイズと総額のページ（全ジャンル）用：saizu_genre をジャンルごとにまとめる。2区分以上が並ぶ組が2つ以上あるときだけ"""
    out = [x for x in (saizu_genre(g, classes) for g, classes in per_genre) if x]
    steps = [d for x in out for d in x["steps"]]
    if sum(len(x["tables"]) for x in out) < 2 or not steps:
        return None
    return {"genres": out, "n_steps": len(steps), "n_down": sum(1 for d in steps if d < 0),
            "median": statistics.median(steps)}


def souba_genre(g, classes, top_id=None, min_n=SOUBA_MIN):
    """本体価格の相場のページ用（1ジャンル分）：価格のある機種が min_n 以上の区分ごとに、本体最安値の第1四分位・中央値・第3四分位
    （statistics.quantiles の inclusive）と、総額1位の機種の本体が安いほうから何位か（同じ価格は上の順位）。
    top は選び方の目安の区分（top_id）の行、なければ機種数の最も多い区分の行。載せる区分がなければ None"""
    rows = []
    for c in classes:
        r = c["ranked"]
        if len(r) < min_n:
            continue
        prices = sorted(m["latest"]["price"] for m in r)
        q1, med, q3 = statistics.quantiles(prices, n=4, method="inclusive")
        b = r[0]
        bp = b["latest"]["price"]
        rows.append({"c": c, "n": len(r), "lo": prices[0], "q1": q1, "med": med, "q3": q3, "hi": prices[-1],
                     "best": b, "body_rank": 1 + sum(1 for x in prices if x < bp), "below": bp < med})
    if not rows:
        return None
    top = next((r for r in rows if r["c"]["id"] == top_id), None) or max(rows, key=lambda r: r["n"])
    return {"g": g, "rows": rows, "years": g["default_years"], "top": top,
            "n_below": sum(1 for r in rows if r["below"]), "n_cheapest": sum(1 for r in rows if r["body_rank"] == 1)}


def haba_data(per_genre, min_n=HABA_MIN, near=HABA_NEAR):
    """総額の差のページ用：価格のある機種が min_n 以上の区分ごとに、総額1位・総額の中央値・最高と、中央値−1位の差（月あたりも）、
    1位の総額の (1+near) 倍以内の機種の数。2区分以上あるときだけ。要約は差の中央値と、差が最も大きい区分"""
    out, diffs = [], []
    for g, classes in per_genre:
        years = g["default_years"]
        rows = []
        for c in classes:
            r = c["ranked"]
            if len(r) < min_n:
                continue
            ts = [m["total"] for m in r]
            best, med = ts[0], statistics.median(ts)
            d = med - best
            rows.append({"c": c, "n": len(r), "best": r[0], "med": med, "hi": max(ts), "diff": d,
                         "month": d / (years * 12), "near": sum(1 for t in ts if t <= best * (1 + near))})
        if rows:
            out.append({"g": g, "rows": rows, "years": years})
            diffs += [(x["diff"], g, x) for x in rows]
    if len(diffs) < 2:
        return None
    top = max(diffs, key=lambda t: t[0])
    return {"genres": out, "n": len(diffs), "median": statistics.median(d for d, _, _ in diffs),
            "top_g": top[1], "top": top[2], "near_pct": round(near * 100)}


def souba_data(per_genre, min_n=SOUBA_MIN):
    """本体価格の相場のページ（全ジャンル）用：souba_genre をジャンルごとにまとめる。2区分以上あるときだけ"""
    out = [x for x in (souba_genre(g, classes, min_n=min_n) for g, classes in per_genre) if x]
    n = sum(len(x["rows"]) for x in out)
    if n < 2:
        return None
    return {"genres": out, "n": n, "n_below": sum(x["n_below"] for x in out),
            "n_cheapest": sum(x["n_cheapest"] for x in out)}


def nenbetsu_data(per_genre, max_years=NENBETSU_MAX):
    """使う年数別の総額1位のページ用：価格のある機種が GUIDE_MIN 以上の区分ごとに、使う年数 1〜max_years 年それぞれの
    総額（本体最安値＋年間の費用×年数）が最も安い機種を求め、同じ機種が続く年数をまとめる（同じ総額なら初期値の順位が上の機種）。
    1位が入れ替わる区分だけを載せる"""
    out, more, n, n_change, js = [], [], 0, 0, []
    for g, classes in per_genre:
        rows, jcs = [], []
        gas = energy_of(g)["gas"]
        for c in classes:
            r = c["ranked"]
            if len(r) < GUIDE_MIN:
                continue
            n += 1
            # 電気料金単価の欄（static/nenbetsu.js）で1位を出し直すための機種：単価に比例する分 e（電気代）と変わらない分 f
            # （水道代・ガス代）で、本体・e・f のどれも負けている機種は、どの単価・年数でも1位にならないので省く
            cand = [] if gas else nenbetsu_cands(r)
            if len(cand) >= 2:
                jcs.append({"id": c["id"], "l": c["label"] + (f"（{c['fit']}）" if c.get("fit") else ""), "n": len(r),
                            "m": [[m["slug"], m["model"], m["latest"]["price"], round(e, 4), round(f, 4)] for m, e, f in cand]})
            segs = []
            for y in range(1, max_years + 1):
                i, b = min(enumerate(r), key=lambda t: (t[1]["latest"]["price"] + t[1]["annual_cost"] * y, t[0]))
                if segs and segs[-1]["m"] is b:
                    segs[-1]["to"] = y
                else:
                    segs.append({"m": b, "fr": y, "to": y})
            if len(segs) < 2:
                continue
            n_change += 1
            years = g["default_years"]
            for sg in segs:
                sg["now"] = sg["fr"] <= years <= sg["to"]
                sg["tot"] = sg["m"]["latest"]["price"] + sg["m"]["annual_cost"] * sg["fr"]
            rows.append({"c": c, "n": len(r), "segs": segs})
        if rows or jcs:
            en, usage = energy_of(g), g.get("usage")
            # 初期値の単価で1位が変わらないジャンルは、節を隠して置く（単価を変えると入れ替わることがある。リンクの # には使わない）
            (out if rows else more).append({"g": g, "rows": rows, "years": g["default_years"],
                                            "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")})
            if jcs:
                js.append({"g": g.id, "y": g["default_years"], "c": jcs})
    if not n_change:
        return None
    return {"genres": out, "more": more, "n": n, "n_change": n_change, "max": max_years, "js": js}


def nenbetsu_cands(ranked):
    """使う年数別の総額1位のページの単価の欄用：区分の価格のある機種（初期値の総額の順）のうち、ほかの機種に本体・電気代・
    変わらない分（水道代）のどれでも負けていない機種と、その e・f（ガスのジャンルは電気料金単価で変わらないので使わない）。
    同じ値どうしは順位が上の機種だけを残す（同じ総額なら順位が上の機種を1位にするのと同じ）"""
    xs = []
    for m in ranked:
        e = m["annual_elec"]
        f = m["annual_cost"] - e
        xs.append((m, m["latest"]["price"], e, f))
    out = []
    for i, (m, p, e, f) in enumerate(xs):
        if any(p2 <= p and e2 <= e and f2 <= f and (j < i or (p2, e2, f2) != (p, e, f))
               for j, (_, p2, e2, f2) in enumerate(xs) if j != i):
            continue
        out.append((m, e, f))
    return out


# ジャンルだけの解説ページ（「エアコン 電気代 1時間」などで来る人向け）。ジャンルのトップ・区分ページ・選び方の「解説・データ」からリンクする
# （base_ctx のキー, ジャンル, リンクの文字）。ページを作らなかったとき（キーが None）は出さない
GENRE_EXPLAIN = (
    ("heya", "aircon", "部屋の広さからエアコンを選ぶ｜畳数を入れると、足りる冷房能力ごとの総額1位"),
    ("eakon", "aircon", "エアコンの電気代は1時間いくら？｜冷房・暖房の1時間・1か月（畳数別）"),
    ("reibou", "aircon", "冷房と暖房はどっちが高い？｜畳数別の年間の電気代"),
    ("teion", "aircon", "寒い日の暖房能力で選ぶ｜外気2℃の暖房能力別の電気代"),
    ("heating", "aircon", "暖房はエアコンと石油・ガスファンヒーターのどれが安い？｜1時間あたりの燃料代"),
    ("ninzu", "reizouko", "家族の人数から冷蔵庫の容量を選ぶ｜何人なら何L？その容量の総額の安い順"),
    ("ninzu_w", "washer", "家族の人数から洗濯機の容量を選ぶ｜何人なら何kg？その容量以上の総額の安い順"),
    ("ninzu_e", "ecocute", "家族の人数からエコキュートのタンク容量を選ぶ｜何人なら何L？その容量以上の総額の安い順"),
    ("heya_j", "dehumidifier", "部屋の広さから除湿機を選ぶ｜何畳なら何L/日？その能力以上の総額の安い順"),
    ("heya_l", "light", "部屋の広さからシーリングライトを選ぶ｜何畳なら何lm？その明るさ以上の総額の安い順"),
    ("ninzu_r", "microwave", "家族の人数から電子レンジの容量を選ぶ｜何人なら何L？その容量の総額の安い順"),
    ("ninzu_rice", "rice", "お茶碗の杯数から炊飯器を選ぶ｜何杯なら何合炊き？足りる炊飯器の総額の安い順"),
    ("reizo_month", "reizouko", "冷蔵庫の電気代は1か月いくら？｜容量別の1か月・1日・1年"),
    ("reitou", "reizouko", "冷凍室が大きい冷蔵庫の電気代は高い？｜冷凍室の容量別"),
    ("kaitashi", "reizouko", "冷凍庫を足す？大きい冷蔵庫にする？｜2台と1台の総額"),
    ("kaitashi", "freezer", "冷凍庫を足す？大きい冷蔵庫にする？｜2台と1台の総額"),
    ("tv_size", "tv", "視聴距離からテレビのサイズを選ぶ｜4K・ハイビジョンで何V型まで？"),
    ("tere", "tv", "テレビの電気代は1時間いくら？｜画面サイズ別の1時間・1か月・1年"),
    ("renji", "microwave", "電子レンジの電気代は1回いくら？｜あたため1回・オーブン1回"),
    ("suihan", "rice", "炊飯器の電気代は1回いくら？｜炊飯1回・保温1時間"),
    ("hoon", "rice", "ごはんは保温とレンジのあたため直し、どっちが安い？｜何時間で逆転するか"),
    ("hoon", "microwave", "ごはんは保温とレンジのあたため直し、どっちが安い？｜何時間で逆転するか"),
    ("tearai", "dishwasher", "食洗機と手洗い、水道代・電気代はどっちが安い？｜本体代を何年で取り戻せるか"),
    ("benza", "toilet", "温水洗浄便座の電気代は1か月いくら？｜貯湯式と瞬間式・節電機能"),
    ("led", "bulb", "LED電球に替えると電気代はいくら下がる？｜白熱電球と比べる"),
    ("jumyou_led", "bulb", "LED電球の寿命で費用はいくら変わる？｜定格寿命別の電気代と本体"),
    ("gasu", "gasstove", "ガスコンロのガス代は1か月いくら？｜都市ガスとプロパン（LPガス）"),
    ("doramu", "washer", "ドラム式と縦型、電気代・水道代はいくら違う？｜容量別"),
)


# 家電をまたいだ解説ページのうち、ジャンルごとの節（アンカー）があるもの：(base_ctx のキー, ジャンル id, アンカー, 文字)。
# 節はデータが足りないと出ないので、今の出力で節のあるジャンルだけ書く（check_site.py のアンカーの点検で確かめる）
GENRE_CROSS = (
    ("houshiki", "reizouko", "reizouko", "直冷式と間冷式、冷蔵庫の電気代はいくら違う？｜容量帯別"),
    ("houshiki", "freezer", "freezer", "直冷式と間冷式、冷凍庫の電気代はいくら違う？｜容量帯別"),
    ("houshiki", "aircon", "aircon", "100Vと200V、エアコンの電気代はいくら違う？｜畳数別"),
    ("houshiki", "tv", "tv", "有機ELと液晶、テレビの電気代はいくら違う？｜画面サイズ別"),
    ("houshiki", "rice", "rice", "IHとマイコン式、炊飯器の電気代はいくら違う？｜炊飯容量別"),
    ("houshiki", "microwave", "microwave", "オーブンレンジと単機能レンジ、電気代はいくら違う？｜庫内容量別"),
    ("houshiki", "dehumidifier", "dehumidifier", "コンプレッサー式とデシカント式、除湿機の電気代の違い｜除湿能力別"),
    ("houshiki", "ecocute", "ecocute", "一缶式と薄型（多缶式）、エコキュートの電気代の違い｜タンク容量別"),
    ("houshiki", "bulb", "bulb", "電球色と昼白色で、LED電球の電気代は変わる？｜光の色別"),
    ("kinou", "reizouko", "reizouko-ice", "自動製氷・観音開きの冷蔵庫は電気代が高い？｜容量帯別"),
    ("kinou", "tv", "tv-resolution", "4Kと2K・倍速で、テレビの電気代はいくら違う？｜画面サイズ別"),
    ("kinou", "freezer", "freezer-inverter", "インバーターの冷凍庫は電気代が安い？｜容量帯別"),
    ("kinou", "rice", "rice-pressure", "圧力IHの炊飯器は電気代が高い？｜炊飯容量別"),
    ("kinou", "microwave", "microwave-inverter", "インバーターの電子レンジは電気代が安い？｜庫内容量別"),
    ("kinou", "toilet", "toilet-dryer", "温風乾燥・ふたの自動開閉・脱臭で、便座の電気代はいくら違う？"),
    ("kinou", "ecocute", "ecocute-bath", "フルオートとオート・給湯専用、エコキュートの電気代はいくら違う？｜タンク容量別"),
    ("setsuden", "aircon", "aircon", "エアコンの節電、設定温度1℃・フィルター掃除で電気代は年いくら下がる？"),
    ("setsuden", "reizouko", "reizouko", "冷蔵庫の節電、設定温度・置き方で電気代は年いくら下がる？"),
    ("setsuden", "toilet", "toilet", "温水洗浄便座の節電、ふたを閉める・温度を下げると年いくら下がる？"),
    ("apf", "aircon", "aircon", "APFが高いエアコンは電気代がいくら安い？｜APF別"),
    ("apf", "ecocute", "ecocute", "年間給湯保温効率で、エコキュートの電気代はいくら違う？｜効率別"),
    ("apf", "light", "light", "効率（lm/W）の高いシーリングライトは電気代がいくら安い？"),
    ("apf", "bulb", "bulb", "効率（lm/W）の高いLED電球は電気代がいくら安い？"),
    *(("kijun", gid, gid, f"省エネ基準を満たす{name}は電気代がいくら安い？｜達成率100%以上と未満")
      for gid, name in (("aircon", "エアコン"), ("tv", "テレビ"), ("reizouko", "冷蔵庫"), ("freezer", "冷凍庫"),
                        ("ecocute", "エコキュート"), ("light", "シーリングライト"), ("bulb", "LED電球"), ("rice", "炊飯器"))),
)


def feature_genres(genres, base_ctx):
    """解説・計算ツールの一覧の「家電の種類で絞る」用：入口のキー → 関係するジャンルの id を空白でつないだ文字。
    ここにないキーは全ジャンルにかかわる入口（どの家電を選んでも出す）。GENRE_EXPLAIN・GENRE_CROSS と、ジャンルの節を持つページから作る"""
    ids = [g.id for g in genres]
    fg = {}
    for k, gid, *_ in (*GENRE_EXPLAIN, *GENRE_CROSS):
        fg.setdefault(k, set()).add(gid)
    for s in SET_PAGES:  # 一人暮らし・二人暮らし・4人家族の家電4点
        fg[s["key"]] = {gid for gid, _ in s["pairs"]}
    fg["sunpou"] = {g.id for g in genres if sunpou_genre(g)}
    fg["ikkai"] = {g.id for g in genres if g.get("usage")}
    fg["ookisa"] = {gid for gid, _ in OOKISA_GENRES}
    fg["heating"] = {"aircon"}
    fg["madori"] = {"aircon", "light"}
    fg["setsuden"] = {gid for gid, *_ in SETSUDEN_TIPS if gid}
    fg["kaden_month"] = {i for i in ids if i not in KADEN_MONTH_SKIP}
    fg["co2"] = fg["uchi"] = {g.id for g in genres if not energy_of(g).get("gas")}
    fg["cost_ranking"] = set(_data_genres("cost_ranking.json"))
    fg["kata"] = set(_data_genres("kata.json"))
    fg["kaikae"] = set(_data_genres("kaikae.json")) | fg["kata"]
    return {k: " ".join(i for i in ids if i in v) for k, v in fg.items() if base_ctx.get(k) and v}


def related_tools(key, keys, fg, genres):
    """解説・計算のページの下の「関係する計算・データ」：(入口のキーの並び, 一覧へのリンクの (#ジャンル, ジャンル名, 件数))。
    keys＝作られた入口（一覧の順）、fg＝feature_genres の結果。関係するジャンルの重なりが大きい入口から REL_TOOLS_N まで。
    ジャンルが REL_TOOLS_BROAD より多い（か、ない）ページは、同じく全体にかかわる入口を一覧の順に"""
    gs = {k: set(v.split()) for k, v in fg.items()}
    broad = [j for j in keys if j != key and (j not in gs or len(gs[j]) > REL_TOOLS_BROAD)]
    mine = gs.get(key)
    if not mine or len(mine) > REL_TOOLS_BROAD:
        return broad[:REL_TOOLS_N], ("", None, len(keys))
    # 1：ジャンルの少ない入口で重なりの大きい順、2：このジャンルを含む全体の入口、3：ジャンルのない入口（どれも同じ点なら一覧の順）。
    # ジャンルがあってこのページのジャンルと重ならない入口（LED電球のページの「置き場所の寸法」など）は出さない
    scored = []
    for i, j in enumerate(keys):
        if j == key:
            continue
        if j not in gs:
            scored.append((2, 0, i, j))
            continue
        n = len(mine & gs[j])
        if n:
            scored.append((1, 0, i, j) if len(gs[j]) > REL_TOOLS_BROAD else (0, -(n / len(gs[j]) + n / len(mine)), i, j))
    pick = [j for *_, j in sorted(scored)][:REL_TOOLS_N]
    if len(mine) == 1:
        gid = next(iter(mine))
        name = next((g["name"] for g in genres if g.id == gid), gid)
        # 一覧の「家電の種類で絞る」と同じ数え方（ジャンルのない入口はいつも出る）
        return pick, (gid, name, sum(1 for j in keys if j not in gs or gid in gs[j]))
    return pick, ("", None, len(keys))


def genre_explain(g, base_ctx):
    """ジャンルのトップ・区分ページ・選び方に出す、そのジャンルだけの解説ページと、家電をまたいだ解説ページのそのジャンルの節への
    リンク（URL, 文字）の並び"""
    out = ([(base_ctx[k], t) for k, gid, t in GENRE_EXPLAIN if gid == g.id and base_ctx.get(k)]
           + [(f"{base_ctx[k]}#{a}", t) for k, gid, a, t in GENRE_CROSS if gid == g.id and base_ctx.get(k)])
    # 置き場所の寸法で探す（#<ジャンル> で sunpou.js がそのジャンルを選ぶ）と、明細から単価を出す計算（ガスは #gas の節）
    if base_ctx.get("sunpou") and sunpou_genre(g):
        out.append((f"{base_ctx['sunpou']}#{g.id}", f"置き場所の寸法から{g['name']}を探す｜幅・奥行・高さ（cm）に入る機種を総額順に"))
    if base_ctx.get("tanka"):
        en = energy_of(g)
        out.append((f"{base_ctx['tanka']}#{'gas' if en.get('gas') else 'denki'}",
                    f"自分の{en['price_label']}を明細から計算する｜請求額と使用量から1{en['unit']}あたりの単価"))
    # 電気代がかかる家電ランキングのそのジャンルの節（#<ジャンル>）と、今の機種の電気代を型番で調べるページ（data/kata.json にあるジャンル）。
    # どちらも解説の一覧とトップからしかたどれず、被リンクが少なかった（2026-12-24）
    if base_ctx.get("cost_ranking") and g.id in _data_genres("cost_ranking.json"):
        out.append((f"{base_ctx['cost_ranking']}#{g.id}", f"電気代がかかる家電ランキング｜{g['name']}はほかの家電と比べて何位？"))
    if base_ctx.get("kata") and g.id in _data_genres("kata.json"):
        out.append((base_ctx["kata"], f"今使っている{g['name']}の電気代を型番で調べる｜買い替えるといくら下がる？"))
    # 解説・計算ツールの一覧を、このジャンルで絞った状態で開く（tools.html の「家電の種類で絞る」）
    if base_ctx.get("tools"):
        out.append((f"{base_ctx['tools']}#{g.id}", f"{g['name']}に関係する解説・計算ツールをすべて見る"))
    return out


def genre_late_links(g, classes, base_ctx, early):
    """家電をまたいだデータのページ（ジャンルのループのあとに書く）のうち、そのジャンルの節があるものへのリンク。
    戻り値は (ジャンルのトップ・選び方用の [(URL, 文字)], 区分 id → 区分ページ用の [(URL, 文字)])。
    early はジャンルのループの前に求めた各ページのデータ（節のないジャンル・区分にはリンクしない）。被リンクが1〜2だったため（2026-12-24）"""
    name, gid = g["name"], g.id

    def rows_of(key):
        d = early.get(key)
        if not d or not base_ctx.get(key):
            return None
        x = next((x for x in d["genres"] if x["g"].id == gid), None)
        return {r["c"]["id"] for r in x["rows"]} if x else None

    gl, cl = [], {}
    sd = (early.get("shin") or {}).get("days", 0)
    sdays = "この半年" if 180 <= sd <= 184 else f"最近{sd}日"
    co, ug, ik, sn, hb = (rows_of(k) for k in ("co2", "ugoki", "irekawari", "shin", "haba"))
    if ug is not None:
        gl.append((f"{base_ctx['ugoki']}#{gid}", f"{name}の本体価格は下がっている？｜この{early['ugoki']['days']}日間に値下がり・値上がりした機種の数"))
    if ik is not None:
        gl.append((f"{base_ctx['irekawari']}#{gid}", f"{name}の総額1位はこの{early['irekawari']['days']}日で入れ替わった？｜大きさ別の1位の移り変わり"))
    if sn is not None:
        gl.append((f"{base_ctx['shin']}#{gid}", f"新しく出た{name}は電気代込みの総額で何位？｜{sdays}に掲載された機種"))
    if hb is not None:
        gl.append((f"{base_ctx['haba']}#{gid}", f"選び方で{name}の総額はいくら変わる？｜総額1位と中央値の差"))
    if co is not None:
        gl.append((f"{base_ctx['co2']}#{gid}", f"{name}のCO2排出量は年何kg？｜大きさ別の中央値と総額1位"))
    ue = early.get("uchi")
    if ue and base_ctx.get("uchi") and any(x["g"].id == gid for x in ue["rows"]):
        gl.append((base_ctx["uchi"], f"家じゅうの家電の電気代を合計する｜{name}も含めて年いくら？"))
    # 家電をまたいだページで、ジャンルの節（#<ジャンル>）があるもの。解説の一覧からしかたどれず、被リンクが3〜4だった（2026-12-24）
    def has(key):
        return bool(base_ctx.get(key)) and gid in (early.get(key) or ())
    if has("kaden_month"):
        gl.append((f"{base_ctx['kaden_month']}#{gid}", f"家電の電気代は1か月いくら？｜{name}とほかの家電を大きさ別に並べて"))
    if has("ikkai"):
        gl.append((f"{base_ctx['ikkai']}#{gid}", f"{name}の1回の電気代・水道代はいくら？｜大きさ別の中央値"))
    if has("nenbetsu"):
        gl.append((f"{base_ctx['nenbetsu']}#{gid}", f"何年使うかで{name}の総額1位は変わる？｜使う年数1〜{NENBETSU_MAX}年の1位"))
    if has("nesagari"):
        gl.append((f"{base_ctx['nesagari']}#{gid}", f"値下がりした{name}｜直近{DROP_DAYS}日・電気代込みの総額の順位つき"))
    if has("kurabe"):
        gl.append((f"{base_ctx['kurabe']}#{gid}", f"{name}を3機種まで選んで比べる｜本体・電気代・総額と仕様の比較表"))
    if has("moto"):
        gl.append((base_ctx["moto"], f"省エネの{name}は何年で元が取れる？｜本体の差額と電気代の差から計算"))
    for c in classes:
        cid, lab = c["id"], c["label"]
        out = []
        if ik is not None:
            out.append((f"{base_ctx['irekawari']}#{gid}-{cid}", f"{lab}の{name}の総額1位はこの{early['irekawari']['days']}日で入れ替わった？") if cid in ik
                       else gl[[u for u, _ in gl].index(f"{base_ctx['irekawari']}#{gid}")])
        if sn is not None and cid in sn:
            out.append((f"{base_ctx['shin']}#{gid}-{cid}", f"新しく出た{lab}の{name}は総額で何位？｜{sdays}に掲載された機種"))
        if ug is not None:
            out.append(gl[[u for u, _ in gl].index(f"{base_ctx['ugoki']}#{gid}")])
        if co is not None and cid in co:
            out.append((f"{base_ctx['co2']}#{gid}-{cid}", f"{lab}の{name}のCO2排出量は年何kg？｜中央値と総額1位"))
        # 区分ページからは、家電の1か月・1回の電気代（ジャンルの節）と、この区分を選んだ状態の比べるページ（#<ジャンル>/<区分>。kurabe.js）
        out += [x for x in gl if x[0].startswith((f"{base_ctx.get('kaden_month')}#", f"{base_ctx.get('ikkai')}#"))]
        if has("kurabe") and len(c["ranked"]) >= 2:
            out.append((f"{base_ctx['kurabe']}#{gid}/{cid}", f"{lab}の{name}を3機種まで選んで比べる｜本体・電気代・総額と仕様"))
        cl[cid] = out
    return gl, cl


_DATA_GENRES = {}


def _data_genres(name):
    """data/<name> に節のあるジャンルの id（cost_ranking.json は categories の id、kata.json は genres のキー）"""
    if name not in _DATA_GENRES:
        p = ROOT / "data" / name
        ids = set()
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            ids = {c["id"] for c in d["categories"]} if "categories" in d else set(d.get("genres") or ())
        _DATA_GENRES[name] = ids
    return _DATA_GENRES[name]


def reibou_data(per_genre):
    """エアコンの冷房と暖房のページ用：載っている機種（価格のない機種も）で冷房・暖房の内訳がある機種が KEISAN_MIN 以上の区分ごとに、
    冷房・暖房の期間消費電力量の中央値と、暖房÷冷房の中央値。価格のある機種が GUIDE_MIN 以上なら、総額1位と
    冷房だけに使うときの総額1位（同じ総額なら初期値の順位が上の機種）"""
    for g, classes in per_genre:
        if g.id != "aircon":
            continue
        rate, years = energy_of(g)["price"], g["default_years"]
        rows, ratios = [], []
        for c in classes:
            ms = [m for m in c["ranked"] + c["unpriced"] if m.get("cool_kwh") and m.get("heat_kwh")]
            if len(ms) < KEISAN_MIN:
                continue
            rs = [m["heat_kwh"] / m["cool_kwh"] for m in ms]
            ratios += rs
            row = {"c": c, "n": len(ms), "cool": statistics.median(m["cool_kwh"] for m in ms) * rate,
                   "heat": statistics.median(m["heat_kwh"] for m in ms) * rate, "ratio": statistics.median(rs),
                   "best": None, "cbest": None}
            r = [m for m in c["ranked"] if m.get("cool_kwh")]
            if len(c["ranked"]) >= GUIDE_MIN and r:
                row["best"] = c["ranked"][0]
                _, cb = min(enumerate(r), key=lambda t: (t[1]["latest"]["price"] + t[1]["cool_kwh"] * rate * years, t[0]))
                row["cbest"] = cb
                row["same"] = cb is row["best"]
                row["ctot"] = cb["latest"]["price"] + cb["cool_kwh"] * rate * years
                row["btot_c"] = (row["best"]["latest"]["price"] + row["best"]["cool_kwh"] * rate * years
                                 if row["best"].get("cool_kwh") else None)
            rows.append(row)
        if len(rows) < 2:
            return None
        top = max(x["cool"] + x["heat"] for x in rows)
        for x in rows:  # 冷房＋暖房の棒：長さは最も高い区分に対して、中は冷房と暖房の割合（単価を変えても変わらない）
            t = x["cool"] + x["heat"]
            x["w"] = round(t / top * 100, 1)
            x["hp"] = round(x["heat"] / t * 100, 1)
        return {"g": g, "rows": rows, "years": years, "ratio": statistics.median(ratios), "n": len(ratios),
                "n_diff": sum(1 for x in rows if x["cbest"] and not x["same"]),
                "n_best": sum(1 for x in rows if x["cbest"])}
    return None


def eakon_data(per_genre):
    """エアコンの1時間・1か月の電気代のページ用：内訳のある載っている機種（価格のない機種も）が KEISAN_MIN 以上の区分ごとに、
    冷房・暖房の期間の平均の1時間・1か月（30日）の電気代の中央値。価格のある機種が GUIDE_MIN 以上なら総額1位の1時間の電気代も"""
    for g, classes in per_genre:
        if g.id != "aircon":
            continue
        rate = energy_of(g)["price"]

        def per(kwh, days):
            return {"h": kwh / days / EAKON_HOURS * rate, "m": kwh / days * 30 * rate}
        rows = []
        for c in classes:
            ms = [m for m in c["ranked"] + c["unpriced"] if m.get("cool_kwh") and m.get("heat_kwh")]
            if len(ms) < KEISAN_MIN:
                continue
            row = {"c": c, "n": len(ms),
                   "cool": per(statistics.median(m["cool_kwh"] for m in ms), EAKON_COOL_DAYS),
                   "heat": per(statistics.median(m["heat_kwh"] for m in ms), EAKON_HEAT_DAYS),
                   "cmin": per(min(m["cool_kwh"] for m in ms), EAKON_COOL_DAYS),
                   "hmin": per(min(m["heat_kwh"] for m in ms), EAKON_HEAT_DAYS), "best": None}
            b = c["ranked"][0] if len(c["ranked"]) >= GUIDE_MIN else None
            if b and b.get("cool_kwh") and b.get("heat_kwh"):
                row["best"] = b
                row["bcool"] = per(b["cool_kwh"], EAKON_COOL_DAYS)
                row["bheat"] = per(b["heat_kwh"], EAKON_HEAT_DAYS)
            rows.append(row)
        if len(rows) < 2:
            return None
        return {"g": g, "rows": rows, "rate": rate, "n": sum(r["n"] for r in rows),
                "cd": EAKON_COOL_DAYS, "hd": EAKON_HEAT_DAYS, "hours": EAKON_HOURS, "src": EAKON_SRC}
    return None


def reizo_month_data(per_genre, kaikae=None):
    """冷蔵庫の1か月の電気代のページ用：載っている機種（価格のない機種も）が KEISAN_MIN 以上の容量の区分ごとに、
    年間消費電力量の中央値・最も少ない機種の1日・1か月（年÷12）・1年の電気代。価格のある機種が GUIDE_MIN 以上なら総額1位も。
    data/kaikae.json に古い時期の中央値がある区分は、その1か月の電気代も"""
    for g, classes in per_genre:
        if g.id != "reizouko":
            continue
        rate = energy_of(g)["price"]
        old = {}
        old_years = None
        for cat in (kaikae or {}).get("categories", []):
            if cat.get("genre") == "reizouko":
                old_years = cat.get("old")
                old = {c["id"]: c["old"]["median"] for c in cat.get("classes", []) if c.get("old")}

        def per(kwh):
            return {"d": kwh / 365 * rate, "m": kwh / 12 * rate, "y": kwh * rate, "kwh": kwh}
        rows = []
        for c in classes:
            ms = [m for m in c["ranked"] + c["unpriced"] if m.get("annual_kwh")]
            if len(ms) < KEISAN_MIN:
                continue
            row = {"c": c, "n": len(ms), "md": per(statistics.median(m["annual_kwh"] for m in ms)),
                   "mn": per(min(m["annual_kwh"] for m in ms)), "best": None,
                   "old": per(old[c["id"]]) if c["id"] in old else None}
            if len(c["ranked"]) >= GUIDE_MIN:
                row["best"] = c["ranked"][0]
                row["bb"] = per(c["ranked"][0]["annual_kwh"])
            rows.append(row)
        if len(rows) < 2:
            return None
        return {"g": g, "rows": rows, "rate": rate, "n": sum(r["n"] for r in rows),
                "old_years": old_years if any(r["old"] for r in rows) else None}
    return None


def tere_data(per_genre):
    """テレビの1時間・1か月の電気代のページ用：載っている機種（価格のない機種も）が KEISAN_MIN 以上の画面サイズの区分ごとに、
    年間消費電力量の中央値・最も少ない機種の1時間（年÷視聴時間 TERE_HOURS。待機の分も含む目安）・1日・1か月（÷12）・1年の電気代。
    有機ELが3機種以上ある区分は液晶・有機ELそれぞれの中央値の1か月、価格のある機種が GUIDE_MIN 以上なら総額1位も"""
    for g, classes in per_genre:
        if g.id != "tv":
            continue
        rate = energy_of(g)["price"]

        def per(kwh):
            return {"h": kwh / TERE_HOURS * rate, "d": kwh / 365 * rate, "m": kwh / 12 * rate, "y": kwh * rate, "kwh": kwh}
        rows = []
        for c in classes:
            ms = [m for m in c["ranked"] + c["unpriced"] if m.get("annual_kwh")]
            if len(ms) < KEISAN_MIN:
                continue
            oled = [m["annual_kwh"] for m in ms if m.get("oled")]
            lcd = [m["annual_kwh"] for m in ms if not m.get("oled")]
            row = {"c": c, "n": len(ms), "md": per(statistics.median(m["annual_kwh"] for m in ms)),
                   "mn": per(min(m["annual_kwh"] for m in ms)), "best": None, "oled": None}
            if len(oled) >= 3 and len(lcd) >= 3:
                row["oled"] = {"n": len(oled), "o": per(statistics.median(oled)), "l": per(statistics.median(lcd))}
            if len(c["ranked"]) >= GUIDE_MIN:
                row["best"] = c["ranked"][0]
                row["bb"] = per(c["ranked"][0]["annual_kwh"])
            rows.append(row)
        if len(rows) < 2:
            return None
        return {"g": g, "rows": rows, "rate": rate, "n": sum(r["n"] for r in rows),
                "hours": TERE_HOURS, "src": TERE_SRC}
    return None


def suihan_data(per_genre):
    """炊飯器の炊飯1回・保温1時間の電気代のページ用：載っている機種（価格のない機種も）が KEISAN_MIN 以上の区分ごとに、
    登録データの炊飯時（Wh/回）・保温時（Wh/h）の消費電力量の中央値・最も少ない機種の電気代と、
    保温が炊飯1回分の電気代に届く時間（炊飯の中央値÷保温の中央値）。IH式・それ以外がそれぞれ3機種以上なら両方の中央値、
    価格のある機種が GUIDE_MIN 以上なら総額1位も"""
    for g, classes in per_genre:
        if g.id != "rice":
            continue
        rate = energy_of(g)["price"]
        rows = []
        for c in classes:
            ms = [m for m in c["ranked"] + c["unpriced"] if m.get("cook_wh") and m.get("keep_wh")]
            if len(ms) < KEISAN_MIN:
                continue
            ck = statistics.median(m["cook_wh"] for m in ms)
            kp = statistics.median(m["keep_wh"] for m in ms)
            row = {"c": c, "n": len(ms), "ck": ck / 1000 * rate, "kp": kp / 1000 * rate, "hours": ck / kp,
                   "ck_min": min(m["cook_wh"] for m in ms) / 1000 * rate,
                   "kp_min": min(m["keep_wh"] for m in ms) / 1000 * rate,
                   "ck_wh": ck, "kp_wh": kp, "heat": None, "best": None}
            cap = statistics.mode(float(m.get("capacity_l") or 0) for m in ms)
            na, hb = next((a, b) for lo, hi, a, b in RICE_USE if lo <= cap < hi)
            row.update({"cap": cap, "na": na, "hb": hb, "m": (ck * na + kp * hb) / 12 / 1000 * rate})
            ih = [m for m in ms if m.get("heating") == "IH式"]
            mc = [m for m in ms if m.get("heating") and m.get("heating") != "IH式"]
            if len(ih) >= 3 and len(mc) >= 3:
                row["heat"] = [{"name": name, "short": short, "n": len(xs),
                                "ck": statistics.median(m["cook_wh"] for m in xs) / 1000 * rate,
                                "kp": statistics.median(m["keep_wh"] for m in xs) / 1000 * rate}
                               for name, short, xs in (("IH式", "IH式", ih), ("マイコン式など", "マイコン等", mc))]
            ranked = [m for m in c["ranked"] if m.get("cook_wh") and m.get("keep_wh")]
            if len(c["ranked"]) >= GUIDE_MIN and ranked and ranked[0] is c["ranked"][0]:
                b = ranked[0]
                row["best"] = b
                row["bb"] = {"ck": b["cook_wh"] / 1000 * rate, "kp": b["keep_wh"] / 1000 * rate,
                             "m": (b["cook_wh"] * na + b["keep_wh"] * hb) / 12 / 1000 * rate}
            rows.append(row)
        if len(rows) < 2:
            return None
        return {"g": g, "rows": rows, "rate": rate, "n": sum(r["n"] for r in rows), "use_src": RICE_USE_SRC}
    return None


def renji_parts(m):
    """電子レンジ1機種のレンジ部・オーブン部・待機の年間消費電力量（kWh/年）を「,」でつないだ文字。
    待機＝年間消費電力量−レンジ部−オーブン部（省エネ法の年間消費電力量はこの3つの合計。待機時消費電力ゼロの機種は0）"""
    def f(k):
        try:
            return float(m.get(k) or 0)
        except (TypeError, ValueError):
            return 0.0
    rg, ov = f("range_kwh"), f("oven_kwh")
    sb = round(float(m["annual_kwh"]) - rg - ov, 2) or 0.0  # 丸めの差で -0.1 などになることがある（合計を年間消費電力量に合わせるためそのまま）
    return f"{rg:.6g},{ov:.6g},{sb:.6g}"


def renji_data(per_genre):
    """電子レンジの1回の電気代のページ用：載っている機種（価格のない機種も）が KEISAN_MIN 以上の区分ごとに、
    レンジ部の年間消費電力量÷RENJI_USES（レンジ1回の平均）、オーブンつき（オーブン部が0より大きい）が3機種以上なら
    オーブン部÷RENJI_OVEN（オーブン1回の平均）の中央値・最少、年間消費電力量の中央値の1か月、価格のある機種が GUIDE_MIN 以上なら総額1位も"""
    def num(m, k):
        try:
            return float(m.get(k) or 0)
        except (TypeError, ValueError):
            return 0.0
    for g, classes in per_genre:
        if g.id != "microwave":
            continue
        rate = energy_of(g)["price"]
        rows = []
        for c in classes:
            ms = [m for m in c["ranked"] + c["unpriced"] if num(m, "range_kwh") > 0]
            if len(ms) < KEISAN_MIN:
                continue
            rg = [num(m, "range_kwh") / RENJI_USES * rate for m in ms]
            ov = [num(m, "oven_kwh") / RENJI_OVEN * rate for m in ms if num(m, "oven_kwh") > 0]
            row = {"c": c, "n": len(ms), "rg": statistics.median(rg), "rg_min": min(rg),
                   "rg_wh": statistics.median(num(m, "range_kwh") for m in ms) / RENJI_USES * 1000,
                   "ov": statistics.median(ov) if len(ov) >= 3 else None, "ov_min": min(ov) if len(ov) >= 3 else None,
                   "n_ov": len(ov), "m": statistics.median(m["annual_kwh"] for m in ms) / 12 * rate, "best": None,
                   # 機種ごとのレンジ部・オーブン部・待機（年間−レンジ−オーブン）の kWh/年（static/renji.js が回数を変えて1か月を出し直す）
                   "ms": ";".join(renji_parts(m) for m in ms)}
            if len(c["ranked"]) >= GUIDE_MIN and num(c["ranked"][0], "range_kwh") > 0:
                b = c["ranked"][0]
                row["best"] = b
                row["bb"] = {"rg": num(b, "range_kwh") / RENJI_USES * rate, "ms": renji_parts(b),
                             "m": b["annual_kwh"] / 12 * rate,
                             "ov": num(b, "oven_kwh") / RENJI_OVEN * rate if num(b, "oven_kwh") > 0 else None}
            rows.append(row)
        if len(rows) < 2:
            return None
        lead = max(rows, key=lambda r: r["n"])
        return {"g": g, "rows": rows, "rate": rate, "n": sum(r["n"] for r in rows), "lead": lead,
                "uses": RENJI_USES, "oven": RENJI_OVEN, "src": RENJI_SRC}
    return None


def hoon_data(per_genre):
    """ごはんの保温と電子レンジのあたため直しのページ用：炊飯器・電子レンジとも載っている機種（価格のない機種も）が KEISAN_MIN 以上の区分ごとの
    保温時 Wh/h・炊飯時 Wh/回、あたため1回の Wh（suihan_data・renji_data と同じ値）の中央値。初めの表は電子レンジの機種が最も多い区分のあたため1回で"""
    gs = {g.id: (g, classes) for g, classes in per_genre}
    if "rice" not in gs or "microwave" not in gs:
        return None
    def num(m, k):
        try:
            return float(m.get(k) or 0)
        except (TypeError, ValueError):
            return 0.0
    g, classes = gs["rice"]
    rate = energy_of(g)["price"]
    rice = []
    for c in classes:
        ms = [m for m in c["ranked"] + c["unpriced"] if num(m, "cook_wh") > 0 and num(m, "keep_wh") > 0]
        if len(ms) < KEISAN_MIN:
            continue
        rice.append({"c": c, "n": len(ms), "ck": statistics.median(num(m, "cook_wh") for m in ms),
                     "kp": statistics.median(num(m, "keep_wh") for m in ms),
                     "best": c["ranked"][0] if len(c["ranked"]) >= GUIDE_MIN else None})
    gm, mclasses = gs["microwave"]
    mw = []
    for c in mclasses:
        ms = [m for m in c["ranked"] + c["unpriced"] if num(m, "range_kwh") > 0]
        if len(ms) < KEISAN_MIN:
            continue
        mw.append({"c": c, "n": len(ms), "wh": statistics.median(num(m, "range_kwh") for m in ms) / RENJI_USES * 1000,
                   "best": c["ranked"][0] if len(c["ranked"]) >= GUIDE_MIN else None})
    if len(rice) < 2 or not mw:
        return None
    lead = max(mw, key=lambda r: r["n"])
    r0 = next((r for r in rice if r["c"]["id"] == "go55"), rice[0])
    yen = lambda wh: wh / 1000 * rate
    for r in rice:
        r.update({"kp_y": yen(r["kp"]), "ck_y": yen(r["ck"]), "kph_y": yen(r["kp"] * HOON_H),
                  "even": lead["wh"] / r["kp"]})
    for r in mw:
        r["y"] = yen(r["wh"])
    rd = lambda v: round(v, 1)
    js = {"r": rate, "h": HOON_H, "n": HOON_N,
          "rice": [[r["c"]["id"], r["c"]["label"], rd(r["kp"]), rd(r["ck"])] for r in rice],
          "mw": [[r["c"]["id"], r["c"]["label"], rd(r["wh"])] for r in mw]}
    return {"g": g, "gm": gm, "rice": rice, "mw": mw, "lead": lead, "r0": r0, "rate": rate, "h": HOON_H, "nn": HOON_N,
            "keep0": yen(r0["kp"] * HOON_H), "mw0": yen(lead["wh"] * HOON_N),
            "n": sum(r["n"] for r in rice) + sum(r["n"] for r in mw), "uses": RENJI_USES, "src": RENJI_SRC,
            "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}


def tearai_data(per_genre):
    """食洗機と手洗いのページ用：TEARAI_HAND の点数ごとに、その標準食器点数の価格のある機種（GUIDE_MIN 以上の点数だけ）の
    1回の電気代＋水道代、手洗い（水道代だけ）との1年の差、本体最安値を差で取り戻す年数。並びは取り戻す年数の短い順（取り戻せない機種は後ろ）。
    初めに出す点数は機種が最も多い点数"""
    gs = {g.id: (g, classes) for g, classes in per_genre}
    if "dishwasher" not in gs:
        return None
    g, classes = gs["dishwasher"]
    usage = g.get("usage") or {}
    rate = energy_of(g)["price"]
    wrate = usage.get("default_water_yen_per_m3", 0)
    uses = usage.get("default_uses", 365)
    if not wrate:
        return None
    # ガス単価はガステーブルの初期値（ないときは試算の単価）。保存した値は tearai.js が kc:gas から読む
    gprice = energy_of(gs["gasstove"][0])["price"] if "gasstove" in gs else TEARAI_PG

    def pts(m):
        try:
            return int(float(m.get(g["class_field"]) or 0))
        except (TypeError, ValueError):
            return 0
    guide = {}
    for row in (g.get("guide_table") or {}).get("rows", []):
        mt = re.match(r"約(\d+)点", row[0])
        if mt:
            guide[int(mt.group(1))] = row[1]
    groups = []
    for n, label, hand_l, cost, det in TEARAI_HAND:
        ranked = [m for c in classes for m in c["ranked"] if pts(m) == n and m.get("water_per_use") is not None]
        unpriced = sum(1 for c in classes for m in c["unpriced"] if pts(m) == n)
        if len(ranked) < GUIDE_MIN:
            continue
        gas_m3 = (cost - hand_l / 1000 * TEARAI_PW - det * TEARAI_DET) / TEARAI_PG
        hand = hand_l / 1000 * wrate + gas_m3 * gprice
        rows = []
        for m in ranked:
            e, w = m["kwh_per_use"] * rate, m["water_per_use"] / 1000 * wrate
            diff = (hand - e - w) * uses
            price = m["latest"]["price"]
            yrs = price / diff if diff > 0 else None
            rows.append({"m": m, "price": price, "one": e + w, "e": e, "w": w, "diff": diff,
                         "yrs": yrs, "far": yrs is None or yrs >= TEARAI_FAR})
        rows.sort(key=lambda r: (r["yrs"] is None, r["yrs"] or 0, r["price"]))
        ones = [r["one"] for r in rows]
        groups.append({"n": n, "label": label, "guide": guide.get(n), "hand_l": hand_l, "hand": hand, "gas": gas_m3,
                       "hand_w": hand_l / 1000 * wrate, "rows": rows,
                       "unpriced": unpriced, "med": statistics.median(ones),
                       "save": statistics.median(r["diff"] for r in rows), "best": rows[0]})
    if not groups:
        return None
    first = max(groups, key=lambda x: len(x["rows"]))
    js = {"r": rate, "w": wrate, "gp": gprice, "u": uses, "far": TEARAI_FAR, "g": g.id,
          "p": [[x["n"], x["hand_l"], round(x["gas"], 4), [[r["m"]["slug"], r["m"]["maker"], r["m"]["model"], r["price"],
                                         r["m"]["kwh_per_use"], r["m"]["water_per_use"]] for r in x["rows"]]] for x in groups]}
    return {"g": g, "groups": groups, "first": first, "rate": rate, "wrate": wrate, "gprice": gprice, "uses": uses, "far": TEARAI_FAR,
            "src": TEARAI_SRC, "n": sum(len(x["rows"]) for x in groups),
            "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}


def setsuden_data(per_genre):
    """節電の工夫で下がる電気代のページ用：SETSUDEN_TIPS の工夫ごとの年間の電気代（＋水道代）を、ジャンルの初期値の単価で。
    ジャンルの節は、そのジャンルがあるときだけ。指定の区分に価格のある機種が GUIDE_MIN 以上あれば、年間の費用（電気代＋水道代）の
    中央値と総額1位の機種の差（買い替えた場合。総額1位のほうが高ければ出さない）も。工夫は金額の大きい順"""
    gs = {g.id: (g, classes) for g, classes in per_genre}
    elec = [g for g, _ in per_genre if not energy_of(g).get("gas")]
    if not elec:
        return None
    rate = energy_of(elec[0])["price"]
    wg = next((g for g in elec if (g.get("usage") or {}).get("default_water_yen_per_m3")), None)
    wrate = wg["usage"]["default_water_yen_per_m3"] if wg else 0
    secs = []
    for gid, name, cid, tips in SETSUDEN_TIPS:
        g = None
        if gid:
            if gid not in gs:
                continue
            g, classes = gs[gid]
        rows = [{"t": t, "cond": cond, "kwh": kwh, "m3": m3, "e": kwh * rate, "w": m3 * wrate if wrate else 0}
                for t, cond, kwh, m3 in tips if not m3 or wrate]
        if not rows:
            continue
        rows.sort(key=lambda r: -(r["e"] + r["w"]))
        swap = None
        if g:
            c = next((c for c in classes if c["id"] == cid), None)
            ms = [m for m in (c["ranked"] if c else []) if m.get("annual_elec") is not None]
            if len(ms) >= GUIDE_MIN:
                lo = ms[0]  # 総額1位（本体＋年間の費用×使用年数の初期値）
                me = statistics.median(m["annual_elec"] for m in ms)
                mw = statistics.median((m.get("annual_water_cost") or 0) for m in ms)
                de, dw = me - lo["annual_elec"], mw - (lo.get("annual_water_cost") or 0)
                if de + dw > 0:
                    swap = {"c": c, "n": len(ms), "m": lo, "e": de, "w": dw, "kwh": de / rate if rate else 0}
        secs.append({"id": gid or "other", "g": g, "name": name, "rows": rows, "swap": swap})
    if not secs:
        return None
    # 初めの1行は、このサイトのジャンルの工夫の中で電気代（水道代は除く）が最も下がるもの（ジャンルの節がないときは全部の中で）
    top = max(({**r, "name": s["name"]} for s in secs if s["g"] or len(secs) == 1 for r in s["rows"]),
              key=lambda r: r["e"])
    return {"secs": secs, "rate": rate, "wrate": wrate, "top": top, "src": SETSUDEN_SRC,
            "n": sum(len(s["rows"]) for s in secs), "gids": [s["g"].id for s in secs if s["g"]]}


def gasu_data(per_genre):
    """ガスコンロのガス代のページ用：ガスのジャンル（ガステーブル）の、載っている機種（価格のない機種も）が GASU_MIN 以上の区分ごとに、
    年間ガス消費量の中央値・最も少ない機種の都市ガス・LPガスの1か月・1年・使用年数分のガス代。
    価格のある機種があれば都市ガスでの総額1位と、LPガスの単価で計算し直したときの総額1位（違う機種なら両方）"""
    hp = ROOT / "data" / "heating.json"
    if not hp.exists():
        return None
    d = json.loads(hp.read_text(encoding="utf-8"))
    pr, hv = d.get("prices") or {}, d.get("heat_value") or {}
    if not (pr.get("lpg") and hv.get("citygas") and hv.get("lpg")):
        return None
    lp_rate = pr["lpg"]["value"]
    ratio = hv["citygas"] / hv["lpg"]
    for g, classes in per_genre:
        en = energy_of(g)
        if not en.get("gas"):
            continue
        rate, years = en["price"], g["default_years"]

        def cost(m3):
            lp = m3 * ratio
            return {"m3": m3, "lp3": lp, "cy": m3 * rate, "cm": m3 * rate / 12, "ly": lp * lp_rate, "lm": lp * lp_rate / 12}
        rows = []
        for c in classes:
            ms = [m for m in c["ranked"] + c["unpriced"] if m.get("annual_kwh")]
            if len(ms) < GASU_MIN:
                continue
            row = {"c": c, "n": len(ms), "md": cost(statistics.median(m["annual_kwh"] for m in ms)),
                   "mn": cost(min(m["annual_kwh"] for m in ms)), "best": None, "lpbest": None}
            if c["ranked"]:
                def lp_total(m):
                    return m["latest"]["price"] + m["annual_kwh"] * ratio * lp_rate * years
                # 単価の欄で総額1位を選び直す用（static/gasu.js）：順位の順に [slug, 型番, 本体, 年間ガス消費量 m³]
                row["ms"] = [[m["slug"], m["model"], m["latest"]["price"], m["annual_kwh"]] for m in c["ranked"]]
                b = c["ranked"][0]
                lb = min(c["ranked"], key=lambda m: (lp_total(m), m["rank"]))
                row["best"] = b
                row["bb"] = cost(b["annual_kwh"])
                row["blt"] = lp_total(b)
                if lb is not b:
                    row["lpbest"] = lb
                    row["lbt"] = lp_total(lb)
            rows.append(row)
        if len(rows) < 2:
            return None
        return {"g": g, "rows": rows, "rate": rate, "lp_rate": lp_rate, "years": years, "ratio": ratio,
                "hv": hv, "lp_src": pr["lpg"]["source"], "n": sum(r["n"] for r in rows)}
    return None


# LED電球のページの「1日の点灯時間」の選択肢（時間。初期値の年間点灯時間÷365 も足す。saved_rate.js が金額を時間の比で書き換える）
LED_HOURS = (1, 2, 3, 4, 8, 12, 24)


def led_data(per_genre):
    """白熱電球からLED電球に替えたときの電気代のページ用：LED_INC の区分ごとに、白熱電球の年間電気代（W×点灯時間×単価）と、
    載っている機種（価格のない機種も）の年間電気代の中央値・最も少ない機種、その差（1年・1か月）。
    価格のある機種があれば総額1位の本体価格と、差額で本体代を取り戻す月数・使用年数の目安で浮く額"""
    for g, classes in per_genre:
        if g.id != "bulb":
            continue
        rate = energy_of(g)["price"]
        hours = ((g.get("catalog_csv") or {}).get("annual_kwh_from_watts") or {}).get("hours")
        years = g["default_years"]
        if not hours:
            return None
        rows = []
        for c in classes:
            if c["id"] not in LED_INC:
                continue
            ms = [m for m in c["ranked"] + c["unpriced"] if m.get("annual_kwh") and m.get("watt")]
            if len(ms) < KEISAN_MIN:
                continue
            w, inc_name = LED_INC[c["id"]]
            iy = w * hours / 1000 * rate
            md = statistics.median(m["annual_kwh"] for m in ms) * rate
            lo = min(ms, key=lambda m: m["annual_kwh"])
            row = {"c": c, "n": len(ms), "w": w, "inc": inc_name, "iy": iy,
                   "mw": statistics.median(m["watt"] for m in ms), "md": md,
                   "lo": lo, "ly": lo["annual_kwh"] * rate, "save": iy - md, "best": None}
            if c["ranked"]:
                b = c["ranked"][0]
                by = b["annual_kwh"] * rate
                gain = iy - by
                row["best"] = b
                row["bb"] = {"price": b["latest"]["price"], "y": by, "gain": gain,
                             "months": b["latest"]["price"] / gain * 12 if gain > 0 else None,
                             "net": gain * years - b["latest"]["price"]}
            rows.append(row)
        if len(rows) < 2:
            return None
        hopt = sorted([(h * 365, f"{h}時間") for h in LED_HOURS]
                      + [(hours, f"約{hours / 365:.1f}時間（初期値）")])
        return {"g": g, "rows": rows, "rate": rate, "hours": hours, "years": years, "hopt": hopt,
                "n": sum(r["n"] for r in rows), "src": LED_SRC}
    return None



def led_jumyou_data(per_genre):
    """LED電球の寿命と費用のページ用：区分ごとに定格寿命の帯（JUMYOU_BANDS）で、載っている機種（価格のない機種も）の数・
    寿命の中央値と年数（÷年間の点灯時間）・年間電気代の中央値、価格のある機種の本体最安値の中央値と1年あたりの本体代（本体÷寿命の年数）、
    帯の中の総額1位（区分の順位、区分の総額1位との差）"""
    for g, classes in per_genre:
        if g.id != "bulb":
            continue
        rate = energy_of(g)["price"]
        hours = ((g.get("catalog_csv") or {}).get("annual_kwh_from_watts") or {}).get("hours")
        if not hours:
            return None
        edges = (0,) + JUMYOU_BANDS + (10 ** 9,)
        groups = []
        for c in classes:
            ms_all = [m for m in c["ranked"] + c["unpriced"] if m.get("life_h") and m.get("annual_kwh")]
            rows = []
            for lo, hi in zip(edges, edges[1:]):
                ms = [m for m in ms_all if lo <= float(m["life_h"]) < hi]
                if len(ms) < JUMYOU_MIN:
                    continue
                slugs = {m["slug"] for m in ms}
                pr = [m for m in c["ranked"] if m["slug"] in slugs]
                lives = [float(m["life_h"]) for m in ms]
                life = statistics.median(lives)
                price = statistics.median(m["latest"]["price"] for m in pr) if len(pr) >= JUMYOU_MIN else None
                best = pr[0] if pr else None
                a, b = min(lives) / 10000, max(lives) / 10000
                label = f"{a:g}万時間" if a == b else f"{a:g}万〜{b:g}万時間"
                rows.append({"label": label, "n": len(ms), "life": life, "lmin": min(lives), "lmax": max(lives),
                             "years": life / hours,
                             "y": statistics.median(float(m["annual_kwh"]) for m in ms) * rate,
                             "price": price, "np": len(pr),
                             "py": price / (life / hours) if price else None,
                             "best": best, "rank": c["ranked"].index(best) + 1 if best else None,
                             "plus": best["total"] - c["ranked"][0]["total"] if best else None})
            if len(rows) >= 2:
                groups.append({"c": c, "rows": rows, "n": sum(r["n"] for r in rows)})
        if not groups:
            return None
        top = max(groups, key=lambda x: x["n"])
        # 要約：機種が最も多い区分の、いちばん短い帯と機種が最も多い帯
        top["short"], top["main"] = top["rows"][0], max(top["rows"], key=lambda r: r["n"])
        return {"g": g, "groups": groups, "rate": rate, "hours": hours, "years": g["default_years"], "top": top,
                "min": JUMYOU_MIN, "n": sum(x["n"] for x in groups)}
    return None

def benza_data(per_genre):
    """温水洗浄便座の電気代のページ用：方式（区分）ごとに、載っている機種（価格のない機種も）の年間消費電力量の
    節電機能を使わない場合・使う場合の中央値と最も少ない機種の1か月・1年の電気代、節電で減る額、
    価格のある機種の本体最安値の中央値と総額1位。2つの方式の中央値どうしで、本体の差額を電気代の差で取り戻す年数"""
    for g, classes in per_genre:
        if g.id != "toilet":
            continue
        rate = energy_of(g)["price"]
        years = g["default_years"]
        rows = []
        for c in classes:
            ms = [m for m in c["ranked"] + c["unpriced"] if m.get("annual_kwh") and m.get("saving_kwh")]
            if len(ms) < KEISAN_MIN:
                continue
            a = statistics.median(float(m["annual_kwh"]) for m in ms)
            b = statistics.median(float(m["saving_kwh"]) for m in ms)
            lo = min(ms, key=lambda m: float(m["annual_kwh"]))
            ps = [m["latest"]["price"] for m in c["ranked"]]
            row = {"c": c, "n": len(ms), "kwh": a, "skwh": b, "y": a * rate, "sy": b * rate,
                   "lo": lo, "ly": float(lo["annual_kwh"]) * rate, "save": (a - b) * rate,
                   "price": statistics.median(ps) if len(ps) >= SOUBA_MIN else None, "np": len(ps), "best": None}
            if len(c["ranked"]) >= GUIDE_MIN:
                bm = c["ranked"][0]
                row["best"] = bm
                row["bb"] = {"price": bm["latest"]["price"], "y": bm["annual_cost"], "total": bm["total"],
                             "sy": float(bm["saving_kwh"]) * rate if bm.get("saving_kwh") else None}
            rows.append(row)
        if len(rows) < 2:
            return None
        hi, lo_ = max(rows, key=lambda r: r["y"]), min(rows, key=lambda r: r["y"])
        cmp_ = None
        if hi is not lo_ and hi["price"] and lo_["price"]:
            dy = hi["y"] - lo_["y"]
            dp = lo_["price"] - hi["price"]
            cmp_ = {"hi": hi, "lo": lo_, "dy": dy, "dp": dp,
                    "years": dp / dy if dp > 0 and dy > 0 else None}
        return {"g": g, "rows": rows, "rate": rate, "years": years, "cmp": cmp_,
                "n": sum(r["n"] for r in rows)}
    return None


def method_groups(g, classes, label_of, labels):
    """方式・機能で変わる電気代のページ用：区分ごとに、label_of(m) の値（labels の順）ごとの載っている機種（価格のない機種も）の
    年間の費用の中央値・最も少ない機種、価格のある機種の本体最安値の中央値、その中の総額1位（区分の中の順位も）。
    HOUSHIKI_MIN 機種以上の値が2つ以上そろう区分だけ。同じ区分で最も安い値との電気代の差"""
    rate = energy_of(g)["price"]
    uses = (g.get("usage") or {}).get("default_uses")
    groups = []
    for c in classes:
        rows = []
        for label in labels:
            ms = [m for m in c["ranked"] + c["unpriced"] if label_of(m) == label and m.get("annual_kwh")]
            if len(ms) < HOUSHIKI_MIN:
                continue
            kwh = statistics.median(float(m["annual_kwh"]) for m in ms)
            lo = min(ms, key=lambda m: float(m["annual_kwh"]))
            pr = [m for m in c["ranked"] if label_of(m) == label]
            ps = [m["latest"]["price"] for m in pr]
            rows.append({"label": label, "n": len(ms), "kwh": kwh, "y": kwh * rate,
                         "lo": lo, "ly": float(lo["annual_kwh"]) * rate,
                         "u": kwh * rate / uses if uses else None,
                         "price": statistics.median(ps) if len(ps) >= HOUSHIKI_MIN else None, "np": len(ps),
                         "best": pr[0] if pr else None,
                         "rank": c["ranked"].index(pr[0]) + 1 if pr else None})
        if len(rows) < 2:
            continue
        low = min(rows, key=lambda r: r["y"])
        for r in rows:
            r["diff"] = r["y"] - low["y"]
        groups.append({"c": c, "rows": rows, "low": low, "high": max(rows, key=lambda r: r["y"])})
    if not groups:
        return None
    # 最初の1行には、2方式の機種が最も多い区分を使う
    top = max(groups, key=lambda x: sum(r["n"] for r in x["rows"]))
    # 答えの1行（節の見出しの下・description）：機種の最も多い区分で、電気代が最も高い値と最も安い値の差と本体の中央値の差
    hi, lo = top["high"], top["low"]
    if hi is lo:  # 電気代が同じ（max と min が同じ行を返す）ときは、もう一方の値と比べる
        hi = next(r for r in top["rows"] if r is not lo)
    ans = {"c": top["c"], "cl": top["c"]["label"].split("（")[0], "hi": hi["label"], "lo": lo["label"],
           "d": hi["diff"], "dp": hi["price"] - lo["price"] if hi["price"] and lo["price"] else None}
    return {"g": g, "groups": groups, "rate": rate, "uses": uses, "years": g["default_years"],
            "top": top, "ans": ans, "min": HOUSHIKI_MIN, "n": sum(r["n"] for x in groups for r in x["rows"])}


# 方式・機能で変わる電気代のページの description に答えを並べる順（検索の多い問いから。ないものは後ろ）
METHOD_DESC_ORDER = ("tv", "reizouko", "rice", "aircon", "reizouko-ice", "tv-resolution", "rice-pressure", "toilet-dryer",
                     "freezer", "microwave", "tv-speed", "freezer-inverter", "microwave-inverter", "reizouko-french")


def method_desc(hs, tail, limit=160):
    """方式・機能で変わる電気代のページの description：区分ごとの答え（「テレビ（55V型）は有機ELが液晶より年1,234円高い」）を
    検索の多い順に、tail と合わせて limit 字に収まるだけ並べる。差が年100円未満は「ほぼ同じ」"""
    key = lambda x: x.get("id") or x["g"].id
    order = sorted(hs, key=lambda x: METHOD_DESC_ORDER.index(key(x)) if key(x) in METHOD_DESC_ORDER else 99)
    parts = []
    for x in order:
        a = x["ans"]
        if a["d"] < 100:
            t = f"{x['g']['name']}（{a['cl']}）の{x['name']}は電気代がほぼ同じ"
        else:
            t = f"{x['g']['name']}（{a['cl']}）は{a['hi']}が{a['lo']}より年{yen(a['d'])}円高い"
        head = "同じ大きさの中央値で、" + "、".join(parts + [t]) + "。"
        if len(head) + len(tail) > limit:
            break
        parts.append(t)
    return ("同じ大きさの中央値で、" + "、".join(parts) + "。" if parts else "") + tail


def houshiki_data(per_genre):
    """方式で変わる電気代のページ用：HOUSHIKI_FIELDS のジャンルの、genre.json の filters の方式（冷却方式・除湿方式など）ごと"""
    fields = dict(HOUSHIKI_FIELDS)
    cols = {c[0]: c[1:] for c in HOUSHIKI_COLS}
    out = []
    for g, classes in per_genre:
        if g.id in cols:
            col, name, vals = cols[g.id]
            x = method_groups(g, classes, lambda m, col=col, vals=vals: vals.get(m.get(col) or ""), list(dict.fromkeys(vals.values())))
            if x:
                x["name"] = name
                out.append(x)
            continue
        key = fields.get(g.id)
        if not key:
            continue
        fi = next((i for i, f in enumerate(g.get("filters") or []) if f["key"] == key), None)
        if fi is None:
            continue
        flt = g["filters"][fi]
        # 選択肢は表示名でまとめる（電子レンジの「オーブンつき」のような other も1つの方式として）
        labels = [x for x in dict.fromkeys([*flt["options"].values(), flt.get("other")]) if x]
        x = method_groups(g, classes, lambda m: m["flt"][fi], labels)
        if x:
            x["name"] = flt["all"].replace("全", "")
            out.append(x)
    return out


def kinou_data(per_genre):
    """機能で変わる電気代のページ用：KINOU_FIELDS の（ジャンル, models.csv の列, 名前, 値→表示名）ごとに method_groups。
    登録データに「あり・なし」が両方書かれている列だけを使う（空欄は数えない）"""
    by = dict((g.id, (g, classes)) for g, classes in per_genre)
    out = []
    for gid, col, name, vals in KINOU_FIELDS:
        if gid not in by:
            continue
        g, classes = by[gid]
        x = method_groups(g, classes, lambda m, col=col, vals=vals: vals.get(m.get(col) or ""), list(dict.fromkeys(vals.values())))
        if x:
            x.update(name=name, id=f"{gid}-{col}")
            out.append(x)
    return out


def apf_bands(cuts):
    """APF_FIELDS の区切りから帯の名前（低い順）と、値→帯の名前の関数。値は小数1桁に丸めて分ける。
    区切りが整数（照明の lm/W）なら「100〜120未満」の形"""
    if all(isinstance(c, int) for c in cuts):
        names = [f"{cuts[0]}未満"] + [f"{a}〜{b}未満" for a, b in zip(cuts, cuts[1:])] + [f"{cuts[-1]}以上"]
    else:
        names = [f"{cuts[0]:.1f}未満"] + [f"{a:.1f}〜{b - 0.1:.1f}" for a, b in zip(cuts, cuts[1:])] + [f"{cuts[-1]:.1f}以上"]

    def band(v):
        try:
            t = round(float(v) * 10)
        except (TypeError, ValueError):
            return None
        return names[sum(1 for c in cuts if t >= round(c * 10))]
    return names, band


def apf_data(per_genre):
    """効率（APF）で変わる電気代のページ用：APF_FIELDS のジャンルごとに、効率の帯で method_groups。
    帯ごとに、電気代が最も高い帯（ふつうは効率が最も低い帯）との電気代の差と、本体の中央値の差を取り戻す年数"""
    by = dict((g.id, (g, classes)) for g, classes in per_genre)
    out = []
    for gid, col, name, cuts, *unit in APF_FIELDS:
        if gid not in by:
            continue
        g, classes = by[gid]
        names, band = apf_bands(cuts)
        # 上限のない区分（6.3kW以上など）は大きさの違う機種が混ざり、効率の差より大きさの差が出るので使わない
        classes = [c for c in classes if "以上" not in c["label"].split("（")[0]]
        x = method_groups(g, classes, lambda m, col=col, band=band: band(m.get(col)), names)
        if not x:
            continue
        for grp in x["groups"]:
            hi = grp["high"]
            for r in grp["rows"]:
                r["save"] = hi["y"] - r["y"]
                r["dp"] = r["price"] - hi["price"] if r["price"] and hi["price"] else None
                r["pay"] = r["dp"] / r["save"] if r["dp"] and r["dp"] > 0 and r["save"] > 0 else None
        # 最初の1行：機種の最も多い区分の、効率が最も高い帯と最も低い帯
        t = x["top"]
        x.update(name=name, col=col, unit=unit[0] if unit else "", lo_band=t["rows"][0], hi_band=t["rows"][-1])
        out.append(x)
    return out


def teion_data(per_genre):
    """寒い日の暖房能力のページ用：エアコンの区分ごとに、低温暖房能力（外気2℃）の1kWごとの幅で、
    載っている機種の年間の電気代・暖房期間の電気代の中央値、寒冷地仕様の数、価格のある機種の本体最安値の中央値と
    幅の中の総額1位（区分の順位、区分の総額1位との差）。要約は下の hi"""
    for g, classes in per_genre:
        if g.id != "aircon":
            continue
        rate = energy_of(g)["price"]
        groups = []
        for c in classes:
            if "以上" in c["label"].split("（")[0]:
                continue
            bins = {}
            for m in c["ranked"] + c["unpriced"]:
                if m.get("heat_low_kw") and m.get("annual_kwh"):
                    bins.setdefault(round(float(m["heat_low_kw"]) * 10) // 10, []).append(m)
            rows = []
            for k in sorted(bins):
                ms = bins[k]
                if len(ms) < TEION_MIN:
                    continue
                slugs = {m["slug"] for m in ms}
                pr = [m for m in c["ranked"] if m["slug"] in slugs]
                hk = [float(m["heat_kwh"]) for m in ms if m.get("heat_kwh")]
                best = pr[0] if pr else None
                rows.append({"k": k, "label": f"{k}.0〜{k}.9kW", "n": len(ms),
                             "y": statistics.median(float(m["annual_kwh"]) for m in ms) * rate,
                             "hy": statistics.median(hk) * rate if len(hk) >= TEION_MIN else None,
                             "cold": sum(1 for m in ms if m.get("cold_region")),
                             "price": statistics.median(m["latest"]["price"] for m in pr) if len(pr) >= TEION_MIN else None,
                             "np": len(pr), "best": best,
                             "rank": c["ranked"].index(best) + 1 if best else None,
                             "plus": best["total"] - c["ranked"][0]["total"] if best else None})
            if len(rows) < 2:
                continue
            heat = [float(m["heat_kw"]) for ms in bins.values() for m in ms if m.get("heat_kw")]
            groups.append({"c": c, "rows": rows, "n": sum(len(v) for v in bins.values()),
                           "low_md": statistics.median(float(m["heat_low_kw"]) for ms in bins.values() for m in ms),
                           "heat_md": statistics.median(heat) if heat else None})
        if not groups:
            return None
        top = max(groups, key=lambda x: x["n"])
        # 要約：機種が最も多い区分で、総額の上位10位（ジャンルのトップに出る数）に入る機種がある、いちばん能力の大きい幅
        hi = next((r for r in reversed(top["rows"]) if r["best"] and 1 < r["rank"] <= 10), None)
        return {"g": g, "groups": groups, "rate": rate, "years": g["default_years"], "top": top, "hi": hi,
                "min": TEION_MIN, "n": sum(x["n"] for x in groups)}
    return None


def ookisa_data(per_genre):
    """大きいほど電気代は安い？のページ用：OOKISA_GENRES のジャンルごとに、容量（class_field の L）を幅 step で分け、
    載っている機種（価格のない機種も）の年間電気代の中央値・最少の機種・100Lあたり（中央値の電力量÷中央値の容量）、
    ひとつ小さい幅との中央値の差、価格のある機種が GUIDE_MIN 以上なら本体最安値の中央値と幅の中の総額1位（区分の順位も）。
    要約は、中央値が最も少ない幅（150L以上）と、それより小さい幅で中央値が最も多い幅"""
    by = dict((g.id, (g, classes)) for g, classes in per_genre)
    out = []
    for gid, step in OOKISA_GENRES:
        if gid not in by:
            continue
        g, classes = by[gid]
        f = g["class_field"]
        rate = energy_of(g)["price"]
        rank = {}
        for c in classes:
            for i, m in enumerate(c["ranked"]):
                rank[m["slug"]] = (c, i + 1)
        bins = {}
        for c in classes:
            for m in c["ranked"] + c["unpriced"]:
                v = m.get(f)
                if v is None or not m.get("annual_kwh"):
                    continue
                bins.setdefault(int(v // step) * step, []).append(m)
        rows = []
        for lo in sorted(bins):
            ms = bins[lo]
            if len(ms) < OOKISA_MIN:
                continue
            kwh = statistics.median(m["annual_kwh"] for m in ms)
            cap = statistics.median(m[f] for m in ms)
            mn = min(ms, key=lambda m: (m["annual_kwh"], m["model"]))
            priced = [m for m in ms if m["slug"] in rank]
            best = min(priced, key=lambda m: m["total"]) if len(priced) >= GUIDE_MIN else None
            rows.append({"lo": lo, "hi": lo + step - 1, "n": len(ms), "kwh": kwh, "y": kwh * rate, "m": kwh * rate / 12,
                         "per100": kwh / cap * 100 * rate if cap else None, "mn": mn, "mn_y": mn["annual_kwh"] * rate,
                         "mn_link": mn["slug"] in rank,
                         "n_direct": sum(1 for m in ms if m.get("cooling") == "直冷式"),
                         "price": statistics.median(m["latest"]["price"] for m in priced) if len(priced) >= GUIDE_MIN else None,
                         "best": best, "best_rank": rank[best["slug"]] if best else None})
        if len(rows) < 3:
            continue
        for a, b in zip(rows, rows[1:]):
            b["d"] = b["y"] - a["y"]
        rows[0]["d"] = None
        big = [r for r in rows if r["lo"] >= 150]
        low = min(big, key=lambda r: r["y"]) if big else None
        small = [r for r in rows if r["lo"] < low["lo"]] if low else []
        high = max(small, key=lambda r: r["y"]) if small else None
        out.append({"g": g, "rows": rows, "rate": rate, "step": step, "n": sum(r["n"] for r in rows), "years": g["default_years"],
                    "low": low, "high": high if high and high["y"] > low["y"] else None,
                    "n_down": sum(1 for r in rows if r["d"] is not None and r["d"] < 0)})
    return out or None


def kaitashi_data(per_genre):
    """冷蔵庫＋冷凍庫の2台と大きい冷蔵庫1台のページ用：冷蔵庫の区分（上限のあるもの）で容量が中央値以上の機種の総額1位 A と、
    冷凍庫の区分（上限のあるもの）の同じ選び方の B を組み合わせ、容量 A+B 以上・A+B+KAITASHI_SLACK 以下の価格のある冷蔵庫のうち総額の最も安い機種 C と比べる。
    年数はどちらも冷蔵庫の使用年数（冷凍庫の総額も冷蔵庫の年数で計算し直す）"""
    by = dict((g.id, (g, classes)) for g, classes in per_genre)
    if "reizouko" not in by or "freezer" not in by:
        return None
    rg, rcs = by["reizouko"]
    fg, fcs = by["freezer"]
    f_r, f_f = rg["class_field"], fg["class_field"]
    rate = energy_of(rg)["price"]
    years = rg["default_years"]

    def capped(cs):
        return [c for c in cs if c["ranked"] and c.get("max", 0) < 9999 and "以上" not in c["label"].split("（")[0]
                and "～" not in c["label"].split("（")[0][-1:]]

    rank = {}
    for c in rcs:
        for i, m in enumerate(c["ranked"]):
            rank[m["slug"]] = (c, i + 1)
    fridges = [m for c in rcs for m in c["ranked"] if m.get(f_r)]
    def typical(c, f):
        # 区分の中で容量が中央値（価格のある機種）以上の機種の総額1位。区分の下のほうの小さすぎる機種を組み合わせに使わない
        mid = statistics.median(m[f] for m in c["ranked"] if m.get(f))
        return next(m for m in c["ranked"] if m.get(f) and m[f] >= mid)

    rows = []
    for rc in capped(rcs):
        a = typical(rc, f_r)
        for fc in capped(fcs):
            b = typical(fc, f_f)
            need = a[f_r] + b[f_f]
            cand = [m for m in fridges if need <= m[f_r] <= need + KAITASHI_SLACK]
            if not cand:
                continue
            cm = min(cand, key=lambda m: (m["total"], m["model"]))
            ay, by_, cy = a["annual_kwh"] * rate, b["annual_kwh"] * rate, cm["annual_kwh"] * rate
            two_p = a["latest"]["price"] + b["latest"]["price"]
            two_t = two_p + (ay + by_) * years
            rows.append({"rc": rc, "fc": fc, "a": a, "b": b, "c": cm, "c_rank": rank[cm["slug"]],
                         "two_p": two_p, "two_y": ay + by_, "two_t": two_t, "need": need,
                         "c_p": cm["latest"]["price"], "c_y": cy, "c_t": cm["total"], "d": two_t - cm["total"]})
    if len(rows) < 2:
        return None
    return {"rows": rows, "rg": rg, "fg": fg, "rate": rate, "years": years, "fyears": fg["default_years"],
            "slack": KAITASHI_SLACK, "n_one": sum(1 for r in rows if r["d"] > 0),
            "top": max(rows, key=lambda r: r["d"])}


def reitou_data(per_genre):
    """冷凍室の大きさと電気代のページ用：冷蔵庫の区分ごとに、冷凍室の容量（freezer_l）を REITOU_STEP L ごとの幅に分け、
    載っている機種（価格のない機種も）の年間電気代の中央値・冷凍室の容量の中央値・いちばん小さい幅との差、
    価格のある機種が GUIDE_MIN 以上なら本体最安値の中央値と幅の中の総額1位（区分の順位も）。
    区分ごとに、価格のある機種で冷凍室が最も大きい機種（同じなら総額の安い順）も"""
    def fz(m):
        try:
            return float(m.get("freezer_l") or 0) or None
        except (TypeError, ValueError):
            return None

    for g, classes in per_genre:
        if g.id != "reizouko":
            continue
        rate = energy_of(g)["price"]
        groups = []
        for c in classes:
            rank = dict((m["slug"], i + 1) for i, m in enumerate(c["ranked"]))
            bins = {}
            for m in c["ranked"] + c["unpriced"]:
                v = fz(m)
                if v is None or not m.get("annual_kwh"):
                    continue
                bins.setdefault(int(v // REITOU_STEP) * REITOU_STEP, []).append(m)
            rows = []
            for lo in sorted(bins):
                ms = bins[lo]
                if len(ms) < REITOU_MIN:
                    continue
                priced = [m for m in ms if m["slug"] in rank]
                best = min(priced, key=lambda m: m["total"]) if len(priced) >= GUIDE_MIN else None
                rows.append({"lo": lo, "hi": lo + REITOU_STEP - 1, "n": len(ms), "np": len(priced),
                             "y": statistics.median(m["annual_kwh"] for m in ms) * rate,
                             "fz": statistics.median(fz(m) for m in ms),
                             "share": statistics.median(fz(m) / m[g["class_field"]] for m in ms if m.get(g["class_field"])),
                             "price": statistics.median(m["latest"]["price"] for m in priced) if best else None,
                             "best": best, "best_rank": rank[best["slug"]] if best else None})
            if len(rows) < 2:
                continue
            for r in rows:
                r["d"] = r["y"] - rows[0]["y"]
            rows[0]["d"] = None
            pr = [m for m in c["ranked"] if fz(m)]
            big = max(pr, key=lambda m: (fz(m), -m["total"])) if pr else None
            groups.append({"c": c, "rows": rows, "n": sum(r["n"] for r in rows),
                           "big": big, "big_rank": rank[big["slug"]] if big else None, "big_fz": fz(big) if big else None,
                           "dd": rows[-1]["y"] - rows[0]["y"]})
        if not groups:
            return None
        return {"g": g, "groups": groups, "rate": rate, "step": REITOU_STEP, "min": REITOU_MIN, "years": g["default_years"],
                "top": max(groups, key=lambda x: x["n"]),
                "n": sum(x["n"] for x in groups), "n_cheaper": sum(1 for x in groups if x["dd"] < 0)}
    return None


def kijun_data(per_genre):
    """省エネ基準を満たす機種と満たさない機種のページ用：achieve の列があるジャンル（KIJUN_YEAR）の区分ごとに、
    載っている機種（価格のない機種も）を達成率100%以上・未満に分け、年間の費用の中央値（初期値の単価）、
    価格のある機種が GUIDE_MIN 以上なら本体最安値の中央値とその中の総額1位（区分の順位も）。両方に KIJUN_MIN 以上ある区分だけ"""
    def ach(m):
        try:
            return float(m.get("achieve"))
        except (TypeError, ValueError):
            return None

    out = []
    for g, classes in per_genre:
        if g.id not in KIJUN_YEAR or g.get("usage"):
            continue
        rate = energy_of(g)["price"]
        rows = []
        for c in classes:
            rank = dict((m["slug"], i + 1) for i, m in enumerate(c["ranked"]))
            ms = [m for m in c["ranked"] + c["unpriced"] if ach(m) is not None and m.get("annual_kwh")]
            grp = [[m for m in ms if ach(m) >= 100], [m for m in ms if ach(m) < 100]]
            if min(len(x) for x in grp) < KIJUN_MIN:
                continue
            parts = []
            for x in grp:
                priced = [m for m in x if m["slug"] in rank]
                ok = len(priced) >= GUIDE_MIN
                best = min(priced, key=lambda m: m["total"]) if ok else None
                parts.append({"n": len(x), "np": len(priced), "y": statistics.median(m["annual_kwh"] for m in x) * rate,
                              "price": statistics.median(m["latest"]["price"] for m in priced) if ok else None,
                              "best": best, "rk": rank[best["slug"]] if best else None,
                              "ach": statistics.median(ach(m) for m in x)})
            top = c["ranked"][0] if c["ranked"] else None
            name = c["label"] if "地用" in c["label"] else c["label"].split("（")[0]  # エコキュートは一般地用・寒冷地用を残す
            rows.append({"c": c, "name": name, "ok": parts[0], "ng": parts[1], "d": parts[1]["y"] - parts[0]["y"],
                         "top": top, "top_ok": top is not None and (ach(top) or 0) >= 100,
                         "dp": parts[0]["price"] - parts[1]["price"] if parts[0]["price"] and parts[1]["price"] else None})
        if not rows:
            continue
        # 要約は機種の多い区分（上限のない「〜以上」の区分は使わない）
        lead = max([r for r in rows if "以上" not in r["c"]["label"]] or rows, key=lambda r: r["ok"]["n"] + r["ng"]["n"])
        out.append({"g": g, "rows": rows, "rate": rate, "year": KIJUN_YEAR[g.id], "years": g["default_years"], "lead": lead,
                    "n_top": sum(1 for r in rows if r["top"]), "n_top_ok": sum(1 for r in rows if r["top_ok"]),
                    "n_ok": sum(r["ok"]["n"] for r in rows), "n_ng": sum(r["ng"]["n"] for r in rows),
                    "cw": energy_of(g)["cost"], "unit": energy_of(g)["price_unit"]})
    if not out:
        return None
    order = list(KIJUN_YEAR)
    out.sort(key=lambda x: order.index(x["g"].id))
    return {"genres": out, "n_top": sum(x["n_top"] for x in out), "n_top_ok": sum(x["n_top_ok"] for x in out),
            "n": sum(x["n_ok"] + x["n_ng"] for x in out), "min": KIJUN_MIN}


def co2_data(per_genre):
    """家電のCO2排出量のページ用：電気のジャンル（energy にガスのないもの）の区分ごとに、載っている機種（価格のない機種も）の
    年間消費電力量の中央値×CO2_KG、総額1位とCO2が最も少ない価格のある機種の年間CO2（中央値との差）"""
    out = []
    for g, classes in per_genre:
        if energy_of(g).get("gas"):
            continue
        rows = []
        for c in classes:
            ms = [m for m in c["ranked"] + c["unpriced"] if m.get("annual_kwh")]
            if len(ms) < CO2_MIN:
                continue
            med_k = statistics.median(m["annual_kwh"] for m in ms)
            med = med_k * CO2_KG
            pr = [m for m in c["ranked"] if m.get("annual_kwh")]
            top = pr[0] if pr else None
            low = min(pr, key=lambda m: (m["annual_kwh"], m["total"])) if pr else None
            rank = dict((m["slug"], i + 1) for i, m in enumerate(c["ranked"]))
            name = c["label"] if "地用" in c["label"] else c["label"].split("（")[0]
            rows.append({"c": c, "name": name, "n": len(ms), "y": med, "life": med * g["default_years"],
                         "kw": med_k, "top_k": top["annual_kwh"] if top else None,
                         "low_k": low["annual_kwh"] if low else None,
                         "top": top, "top_y": top["annual_kwh"] * CO2_KG if top else None,
                         "low": low, "low_y": low["annual_kwh"] * CO2_KG if low else None,
                         "low_rank": rank[low["slug"]] if low else None})
        if not rows:
            continue
        lead = max([r for r in rows if "以上" not in r["c"]["label"]] or rows, key=lambda r: r["n"])
        out.append({"g": g, "rows": rows, "years": g["default_years"], "lead": lead, "usage": bool(g.get("usage")),
                    "n": sum(r["n"] for r in rows)})
    if len(out) < 2:
        return None
    first = next((x for x in out if x["g"].id == "reizouko"), out[0])
    return {"genres": out, "first": first, "kg": CO2_KG, "src": CO2_SRC, "src_url": CO2_SRC_URL, "min": CO2_MIN,
            "n": sum(x["n"] for x in out)}


def shin_data(per_genre, today):
    """新しく出た機種のページ用：掲載日（listed_on）のあるジャンルの区分ごとに、ビルドの日から SHIN_DAYS 日以内に掲載された
    価格のある機種を総額の安い順に SHIN_N まで（区分の中の順位・1位との差）。価格のない新しい機種は数だけ。
    掲載日は省エネ型製品情報サイトへの掲載日で、発売日とは限らない"""
    since = (today - dt.timedelta(days=SHIN_DAYS)).isoformat()
    out, missing = [], []
    for g, classes in per_genre:
        if not any(m.get("listed_on") for c in classes for m in c["ranked"] + c["unpriced"]):
            if any(c["ranked"] for c in classes):
                missing.append(g["name"])
            continue
        rows = []
        for c in classes:
            r = c["ranked"]
            new = [(i, m) for i, m in enumerate(r, 1) if (m.get("listed_on") or "") >= since]
            if not new:
                continue
            nu = sum(1 for m in c["unpriced"] if (m.get("listed_on") or "") >= since)
            rows.append({"c": c, "n": len(r), "k": len(new), "nu": nu, "top": r[0], "top_new": new[0][0] == 1,
                         "ms": [{"m": m, "rk": i, "d": m["total"] - r[0]["total"]} for i, m in new[:SHIN_N]]})
        if not rows:
            continue
        en, usage = energy_of(g), g.get("usage")
        out.append({"g": g, "rows": rows, "years": g["default_years"],
                    "k": sum(x["k"] for x in rows), "nu": sum(x["nu"] for x in rows),
                    "wins": sum(1 for x in rows if x["top_new"]),
                    "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")})
    if len(out) < 2:
        return None
    out.sort(key=lambda x: -x["k"])
    return {"genres": out, "since": since, "days": SHIN_DAYS, "n": SHIN_N, "missing": missing,
            "k": sum(x["k"] for x in out), "nu": sum(x["nu"] for x in out),
            "n_cls": sum(len(x["rows"]) for x in out), "wins": sum(x["wins"] for x in out)}


def irekawari_data(per_genre, today, days=IREKAWARI_DAYS):
    """総額1位の入れ替わりのページ用：区分ごとに、直近 days 日の各日の総額1位を、価格履歴から求める（その日までの最後の価格、
    STALE_DAYS 日より古い価格は使わない。年間の費用・年数は初期値）。1位が続いた期間の並び、今の1位が何日続いているか、
    今の2位との差。今日の1位はランキング（c["ranked"][0]）と同じ。価格のある区分が2つ未満なら None"""
    dates = [today - dt.timedelta(days=i) for i in range(days - 1, -1, -1)]
    out = []
    for g, classes in per_genre:
        years = g["default_years"]
        rows = []
        for c in classes:
            if not c["ranked"]:
                continue
            ms = c["ranked"] + c["unpriced"]
            hs = [(m, [(dt.date.fromisoformat(e["date"]), e["price"]) for e in m["history"] if e.get("price")]) for m in ms]
            seq = []
            for d in dates:
                best = None
                for m, h in hs:
                    e = next(((dd, pr) for dd, pr in reversed(h) if dd <= d), None)
                    if e is None or (d - e[0]).days > STALE_DAYS:
                        continue
                    t = e[1] + m["annual_cost"] * years
                    if best is None or t < best[1]:
                        best = (m, t)
                seq.append(best[0] if best else None)
            seq[-1] = c["ranked"][0]
            segs = []
            for d, m in zip(dates, seq):
                if m is None:
                    continue
                if segs and segs[-1]["m"] is m:
                    segs[-1]["end"], segs[-1]["n"] = d, segs[-1]["n"] + 1
                else:
                    segs.append({"m": m, "start": d, "end": d, "n": 1})
            if not segs:
                continue
            top = c["ranked"][0]
            second = c["ranked"][1] if len(c["ranked"]) > 1 else None
            prev = segs[-2]["m"] if len(segs) > 1 else None
            rows.append({"c": c, "top": top, "segs": segs, "k": len(segs) - 1, "streak": segs[-1]["n"],
                         "first": segs[0]["start"], "gap": (second["total"] - top["total"]) if second else None,
                         "second": second, "prev": prev,
                         "prev_rank": prev["rank"] if prev and prev.get("rank") else None,
                         "prev_gap": (prev["total"] - top["total"]) if prev and prev.get("total") is not None else None})
        if rows:
            out.append({"g": g, "rows": rows, "years": g["default_years"],
                        "changed": sum(1 for r in rows if r["k"])})
    if sum(len(x["rows"]) for x in out) < 2:
        return None
    allr = [r for x in out for r in x["rows"]]
    return {"genres": out, "days": days, "start": dates[0], "end": dates[-1], "n": len(allr), "stale": STALE_DAYS,
            "changed": sum(1 for r in allr if r["k"]), "k": sum(r["k"] for r in allr),
            "close": sum(1 for r in allr if r["gap"] is not None and r["gap"] < 1000)}


def doramu_data(per_genre):
    """ドラム式と縦型の洗濯機のページ用：DORAMU_BANDS の容量の幅ごとに、縦型・ドラム式それぞれの載っている機種（価格のない機種も）の
    1回の電気代・水道代（初期値の単価）の中央値、年間（初期値の回数）、乾燥まで使う1回の電気代の中央値（公表のある機種）、
    価格のある機種の本体最安値の中央値と総額1位（区分の順位も）。中央値どうしで、本体の差額を年間の費用の差で取り戻す年数。
    乾燥方式（ヒートポンプ・ヒートポンプなし）ごとの洗濯乾燥1回の電気代も"""
    for g, classes in per_genre:
        if g.id != "washer":
            continue
        usage = g["usage"]
        rate = energy_of(g)["price"]
        wrate = usage.get("default_water_yen_per_m3", 0)
        uses = usage["default_uses"]
        years = g["default_years"]
        fi = next((i for i, f in enumerate(g.get("filters") or []) if f["key"] == "dry_method"), None)

        def kind(c):
            return "ドラム式" if c["id"] == "drum" else "縦型"

        def dry(m):
            try:
                return float(m.get("dry_kwh_per_use") or 0) or None
            except ValueError:
                return None

        def one(m):
            return m["kwh_per_use"] * rate, (m["water_per_use"] or 0) / 1000 * wrate

        allm = [(kind(c), c, m, m in c["ranked"]) for c in classes for m in c["ranked"] + c["unpriced"]
                if m.get("kwh_per_use")]
        bands = []
        for label, lo, hi, cid in DORAMU_BANDS:
            rows = []
            for k in ("縦型", "ドラム式"):
                xs = [(c, m, pr) for kk, c, m, pr in allm if kk == k and lo <= float(m.get("capacity_kg") or 0) <= hi]
                if len(xs) < HOUSHIKI_MIN:
                    break
                ms = [m for _, m, _ in xs]
                ps = sorted((m for c, m, pr in xs if pr), key=lambda m: m["total"])
                ds = [dry(m) * rate for m in ms if dry(m)]
                t = statistics.median(sum(one(m)) for m in ms)
                row = {"k": k, "n": len(ms), "e": statistics.median(one(m)[0] for m in ms),
                       "w": statistics.median(one(m)[1] for m in ms),
                       "wl": statistics.median(m["water_per_use"] for m in ms if m["water_per_use"] is not None),
                       "t": t, "y": t * uses, "te": ey_list(one(m)[0] for m in ms), "tw": ey_list(one(m)[1] for m in ms),
                       "d": statistics.median(ds) if len(ds) >= HOUSHIKI_MIN else None, "nd": len(ds),
                       "price": statistics.median(m["latest"]["price"] for m in ps) if len(ps) >= HOUSHIKI_MIN else None,
                       "np": len(ps), "best": ps[0] if ps else None}
                if ps:
                    bc = next(c for c, m, _ in xs if m is ps[0])
                    row["bc"], row["rank"] = bc, bc["ranked"].index(ps[0]) + 1
                    # 総額1位の電気代・水道代の使用年数分（保存した単価で総額を書き換えるため。本体＋この2つ＝total）
                    row["be"] = ps[0]["annual_kwh"] * rate * years
                    row["bw"] = (ps[0].get("annual_water_l") or 0) / 1000 * wrate * years
                rows.append(row)
            if len(rows) < 2:
                continue
            ta, dr = rows
            cmp_ = {"dy": ta["y"] - dr["y"], "dt": ta["t"] - dr["t"], "dp": None, "years": None}
            if ta["price"] and dr["price"]:
                cmp_["dp"] = dr["price"] - ta["price"]
                if cmp_["dp"] > 0 and cmp_["dy"] > 0:
                    cmp_["years"] = cmp_["dp"] / cmp_["dy"]
            cls = next((c for c in classes if c["id"] == cid), None)
            bands.append({"label": label, "cls": cls, "rows": rows, "cmp": cmp_, "n": ta["n"] + dr["n"]})
        if not bands:
            return None
        drys = []
        if fi is not None:
            flt = g["filters"][fi]
            for k in ("ドラム式", "縦型"):
                for lab in dict.fromkeys(flt["options"].values()):
                    ms = [m for kk, c, m, _ in allm if kk == k and m["flt"][fi] == lab and dry(m)]
                    if len(ms) < HOUSHIKI_MIN:
                        continue
                    v = sorted(dry(m) for m in ms)
                    drys.append({"k": k, "label": lab, "n": len(ms), "d": statistics.median(v) * rate,
                                 "dmin": v[0] * rate, "dmax": v[-1] * rate, "kwh": statistics.median(v)})
        return {"g": g, "bands": bands, "lead": max(bands, key=lambda b: b["n"]), "drys": drys, "rate": rate,
                "wrate": wrate, "uses": uses, "years": years, "n": sum(b["n"] for b in bands)}
    return None


def kaden_month_data(per_genre):
    """ほかの家電の1か月の費用のページ用：ジャンルごとに、載っている機種（価格のない機種も）が KEISAN_MIN 以上の区分の
    年間の費用の中央値・最も少ない機種の1か月（÷12）・1日（÷365）・1年。照明・電球は1時間（÷点灯時間）、
    回数で決まるジャンルは1回（電気＋水道。回数は初期値）、ガスのジャンルはガス代で。
    価格のある機種が GUIDE_MIN 以上なら総額1位の1か月も。区分が2つ未満のジャンルは載せない"""
    out = []
    for g, classes in per_genre:
        if g.id in KADEN_MONTH_SKIP:
            continue
        e = energy_of(g)
        rate = e["price"]
        usage = g.get("usage") or {}
        uses = usage.get("default_uses")
        wrate = usage.get("default_water_yen_per_m3", 0) if usage.get("water_field") else 0
        hours = ((g.get("catalog_csv") or {}).get("annual_kwh_from_watts") or {}).get("hours")

        def water(m):
            return (m.get("annual_water_l") or 0) / 1000 * wrate

        def cost(m):
            return m["annual_kwh"] * rate + water(m)

        def per(y, qty, w=0):
            return {"h": qty / hours * rate if hours else None, "u": y / uses if uses else None,
                    "d": y / 365, "m": y / 12, "y": y, "kwh": qty, "w": w}
        rows = []
        for c in classes:
            ms = [m for m in c["ranked"] + c["unpriced"] if m.get("annual_kwh")]
            if len(ms) < KEISAN_MIN:
                continue
            lo = min(ms, key=cost)
            row = {"c": c, "n": len(ms),
                   "md": per(statistics.median(cost(m) for m in ms), statistics.median(m["annual_kwh"] for m in ms),
                             statistics.median(water(m) for m in ms)),
                   "mn": per(cost(lo), lo["annual_kwh"]), "best": None}
            if len(c["ranked"]) >= GUIDE_MIN:
                row["best"] = c["ranked"][0]
                row["bb"] = per(cost(c["ranked"][0]), c["ranked"][0]["annual_kwh"])
            rows.append(row)
        if len(rows) >= 2:
            out.append({"g": g, "rows": rows, "rate": rate, "hours": hours, "n": sum(r["n"] for r in rows),
                        "e": e, "uses": uses, "water": bool(wrate), "wrate": wrate})
    return out


def ikkai_data(per_genre):
    """1回あたりの電気代・水道代のページ用（単価は初期値）。ジャンルごとに区分の行。洗濯機は洗濯乾燥1回の電気代（公表のある機種）も"""
    out = []
    for g, classes in per_genre:
        usage = g.get("usage")
        if not usage:
            continue
        rate = energy_of(g)["price"]
        wrate = usage.get("default_water_yen_per_m3", 0) if usage.get("water_field") else 0
        df = usage.get("dry_field")

        def dry(m):
            v = m.get(df) if df else None
            try:
                return float(v) if v not in (None, "") else None
            except ValueError:
                return None

        def one(m):
            e = m["kwh_per_use"] * rate
            w = (m["water_per_use"] or 0) / 1000 * wrate
            return e, w
        rows = []
        for c in classes:
            ms = [m for m in c["ranked"] + c["unpriced"] if m.get("kwh_per_use")]
            if len(ms) < IKKAI_MIN:
                continue
            es = sorted(one(m)[0] for m in ms)
            ws = sorted(one(m)[1] for m in ms if m["water_per_use"] is not None)
            ts = sorted(sum(one(m)) for m in ms)
            ds = sorted(dry(m) * rate for m in ms if dry(m))
            mins = [int(m["minutes"]) for m in ms if str(m.get("minutes") or "").isdigit()]
            row = {"c": c, "n": len(ms), "e": statistics.median(es), "emin": es[0], "emax": es[-1],
                   "w": statistics.median(ws) if ws else None, "t": statistics.median(ts), "tmin": ts[0], "tmax": ts[-1],
                   "d": statistics.median(ds) if len(ds) >= IKKAI_MIN else None, "nd": len(ds),
                   "min": statistics.median(mins) if mins else None, "best": None}
            if len(c["ranked"]) >= GUIDE_MIN:
                b = c["ranked"][0]
                row["best"] = b
                row["be"], row["bw"] = one(b)
                row["bd"] = dry(b) * rate if dry(b) else None
            ew = [one(m) for m in ms]
            row["te"], row["tw"] = ey_list(e for e, _ in ew), ey_list(w for _, w in ew)
            rows.append(row)
        if rows:
            out.append({"g": g, "rows": rows, "rate": rate, "wrate": wrate, "water": bool(wrate),
                        "dry": any(r["d"] for r in rows), "uses": usage["default_uses"]})
    return out


def _quantile(xs, p):
    """並べ替え済みの xs の p（0〜1）の分位点（直線で補う。static/denkidai_calc.js がこの21点から何%かを出す）"""
    i = p * (len(xs) - 1)
    lo = int(i)
    return xs[lo] if lo + 1 >= len(xs) else xs[lo] + (xs[lo + 1] - xs[lo]) * (i - lo)


def moto_years(y):
    """元が取れる年数の計算のページの表の年数（motodori.js の years と同じ）"""
    return sorted(set(MOTO_YEARS) | {y})


def moto_data(per_genre, rate):
    """元が取れる年数の計算のページ用：電気のジャンル（回数で決まるジャンルとガスを除く）の、価格のある機種が2以上の区分。
    初めの例は最初のジャンルの目安の区分（価格のある機種が最も多い区分。上限のない区分はほかにあれば使わない）の
    本体最安（A）と総額1位（B。同じ機種なら総額の上位 ECO_TOP 機種で電気代が最も安い機種）"""
    out = []
    for g, classes in per_genre:
        if energy_of(g)["gas"] or g.get("usage"):
            continue
        cs = [c for c in classes if len(c["ranked"]) >= 2]
        if not cs:
            continue
        capped = [i for i, c in enumerate(cs) if c.get("max", 0) < 9999 and "以上" not in c["label"]] or range(len(cs))
        d = max(capped, key=lambda i: len(cs[i]["ranked"]))
        out.append({"g": g, "cs": cs, "d": d})
    if len(out) < 2:
        return None
    js = [{"id": x["g"].id, "n": x["g"]["name"], "y": x["g"]["default_years"], "d": x["d"],
           "c": [{"id": c["id"], "l": c["label"] + (f"（{c['fit']}）" if c.get("fit") else ""), "n": len(c["ranked"])}
                 for c in x["cs"]]} for x in out]
    x = out[0]
    c = x["cs"][x["d"]]
    r = c["ranked"]
    a = min(r, key=lambda m: (m["latest"]["price"], m["annual_kwh"]))
    b = r[0] if r[0]["slug"] != a["slug"] else eco_row(c)["eco"]
    if b["slug"] == a["slug"]:
        b = r[1]
    if b["latest"]["price"] < a["latest"]["price"]:
        a, b = b, a
    pa, pb, ka, kb = a["latest"]["price"], b["latest"]["price"], a["annual_kwh"], b["annual_kwh"]
    dp, dc = pb - pa, (ka - kb) * rate
    years = x["g"]["default_years"]
    rows = [{"y": y, "ta": pa + ka * rate * y, "tb": pb + kb * rate * y} for y in moto_years(years)]
    for t in rows:
        t["d"] = round(t["tb"]) - round(t["ta"])  # 差は丸めた総額どうしで（motodori.js と同じ）
    return {"rows": out, "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
            "x": x, "c": c, "a": a, "b": b, "dp": dp, "dc": dc, "pay": dp / dc if dp > 0 and dc > 0 else None,
            "years": years, "trs": rows}


def keisan_data(per_genre):
    """電気代の計算のページ用：回数で決まるジャンルとガスのジャンルを除き、載っている機種が KEISAN_MIN 以上の区分ごとに、
    年間消費電力量の5%きざみの分位点（21点）。初めに選んでおく区分は家じゅうの電気代と同じ（価格のある機種が最も多い区分）"""
    out = []
    for g, classes in per_genre:
        if energy_of(g)["gas"] or g.get("usage"):
            continue
        cs = []
        for c in classes:
            ks = sorted(m["annual_kwh"] for m in c["ranked"] + c["unpriced"] if m.get("annual_kwh"))
            if len(ks) < KEISAN_MIN:
                continue
            cs.append({"id": c["id"], "l": c["label"] + (f"（{c['fit']}）" if c.get("fit") else ""), "n": len(ks),
                       "p": len(c["ranked"]), "q": [round(_quantile(ks, i / 20), 1) for i in range(21)],
                       "u": f"{g.id}/class/{c['id']}.html" if c["ranked"] else None,
                       "cap": c.get("max", 0) < 9999 and "以上" not in c["label"]})
        if not cs:
            continue
        capped = [i for i, x in enumerate(cs) if x["cap"]] or range(len(cs))
        d = max(capped, key=lambda i: (cs[i]["p"], cs[i]["n"]))
        out.append({"id": g.id, "n": g["name"], "k": g.get("kwh_label") or "年間消費電力量", "d": d,
                    "c": [{k: v for k, v in x.items() if k not in ("cap", "p")} for x in cs]})
    if len(out) < 2:
        return None
    first = out[0]["c"][out[0]["d"]]
    return {"genres": out, "first": out[0], "fc": first, "n_models": sum(x["n"] for g in out for x in g["c"]),
            "js": json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}


def tanka_data(per_genre):
    """電気料金単価の計算のページ用：ジャンルごとに、価格のある機種が最も多い区分（上限のある区分を優先）の総額1位の
    年間の電力量（ガスは m³）。電気（e）とガス（g）に分ける"""
    out = {"e": [], "g": []}
    for g, classes in per_genre:
        cs = [c for c in classes if c["ranked"]]
        if not cs:
            continue
        capped = [c for c in cs if c.get("max", 0) < 9999 and "以上" not in c["label"]] or cs
        c = max(capped, key=lambda c: len(c["ranked"]))
        b = c["ranked"][0]
        if not b.get("annual_kwh"):
            continue
        en = energy_of(g)
        out["g" if en["gas"] else "e"].append({
            "gid": g.id, "n": g["name"], "c": c["label"] + (f"（{c['fit']}）" if c.get("fit") else ""),
            "cu": f"{g.id}/class/{c['id']}.html", "mk": b["maker"], "md": b["model"], "slug": b["slug"],
            "k": b["annual_kwh"], "y": g["default_years"], "u": en["unit"], "p0": en["price"],
            "usage": bool(g.get("usage"))})
    if len(out["e"]) < 2:
        return None
    js = {k: [{"k": r["k"], "y": r["y"]} for r in v] for k, v in out.items()}
    js["p0e"] = out["e"][0]["p0"]
    if out["g"]:
        js["p0g"] = out["g"][0]["p0"]
    return {**out, "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")),
            "gas": out["g"][0] if out["g"] else None}


def set_frontier(r):
    """本体価格の安い順に、それより安い機種のどれよりも総額が安い機種だけ（予算の中で選ぶときの候補。static/kaden_set.js の front と同じ）"""
    out = []
    for m in sorted(r, key=lambda m: (m["latest"]["price"], m["total"])):
        if not out or m["total"] < out[-1]["total"]:
            out.append(m)
    return out


def set_budget(lists, budget):
    """家電ごとの候補 lists（set_frontier）から1機種ずつ、本体の合計が budget 以下で総額の合計が最も安い組み合わせ
    （同じなら本体の合計が安いほう）。予算が足りなければ None。static/kaden_set.js の combo と同じ"""
    rest = [0] * (len(lists) + 1)
    for i in range(len(lists) - 1, -1, -1):
        rest[i] = rest[i + 1] + lists[i][0]["latest"]["price"]
    best = [None]

    def go(i, p, t, pick):
        if i == len(lists):
            if best[0] is None or (t, p) < (best[0][0], best[0][1]):
                best[0] = (t, p, pick)
            return
        for m in lists[i]:
            q = p + m["latest"]["price"]
            if q + rest[i + 1] > budget:
                break
            go(i + 1, q, t + m["total"], pick + [m])

    go(0, 0, 0, [])
    return best[0]


def set_data(per_genre, pairs):
    """一人暮らしの家電4点のページ（static/kaden_set.js）用：ジャンルごとの全区分の、単価・年数・回数を変えても
    総額1位・本体最安になりうる機種（本体価格・電力量・水量のどれかで勝る機種）だけ。初期値で計算した総額1位・本体最安も付ける"""
    gs = {g.id: (g, classes) for g, classes in per_genre}
    out = []
    for gid, default in pairs:
        if gid not in gs:
            continue
        g, classes = gs[gid]
        usage = g.get("usage")
        cs = []
        for c in classes:
            r = c["ranked"]
            if not r:
                continue
            cheap = min(r, key=lambda m: (m["latest"]["price"], m["annual_cost"]))
            cand = set_candidates(r, usage)
            cs.append({"id": c["id"], "l": c["label"] + (f"（{c['fit']}）" if c.get("fit") else ""),
                       "m": cand, "u": set_shop_urls(cand, r), "best": r[0], "cheap": cheap})
        if not cs:
            continue
        d = next((i for i, c in enumerate(cs) if c["id"] == default), 0)
        out.append({"g": g, "cs": cs, "d": d, "years": g["default_years"]})
    if len(out) < 2:
        return None
    # 店へのリンクは、ページの全部のリンクに共通する頭（アフィリエイトの転送URLなど）を1回だけ書く（kaden_set.js が付け直す）
    urls = [u for x in out for c in x["cs"] for u in c["u"] if u]
    yp = os.path.commonprefix(urls) if len(urls) > 1 else ""
    js = [{"id": x["g"].id, "n": x["g"]["name"], "y": x["years"], "d": x["d"],
           **({"u": x["g"]["usage"]["default_uses"], "w": x["g"]["usage"].get("default_water_yen_per_m3")}
              if x["g"].get("usage") else {}),
           "c": [{"l": c["l"], "m": c["m"], "s": [u[len(yp):] if u else "" for u in c["u"]]} for c in x["cs"]]} for x in out]
    js = {"yp": yp, "g": js}
    sel = [x["cs"][x["d"]] for x in out]
    # 本体の予算（4点の合計）の初期値：本体の安さで選んだ合計と総額で選んだ合計のまん中を1万円単位に（本体最安の合計より少なくしない）
    body_best = sum(c["best"]["latest"]["price"] for c in sel)
    body_cheap = sum(c["cheap"]["latest"]["price"] for c in sel)
    step = SET_BUDGET_STEP
    b0 = max(-(-body_cheap // step) * step, round((body_cheap + body_best) / 2 / step) * step)
    bud = set_budget([set_frontier(next(cc for cc in classes if cc["id"] == c["id"])["ranked"])
                      for c, (g, classes) in zip(sel, (gs[x["g"].id] for x in out))], b0)
    return {"rows": out, "b0": b0, "step": step,
            "bud": {"t": bud[0], "p": bud[1], "ms": bud[2]} if bud else None, "js": json.dumps(js, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
            "sum_best": sum(c["best"]["total"] for c in sel), "sum_cheap": sum(c["cheap"]["total"] for c in sel),
            "body_best": body_best, "body_cheap": body_cheap}


def price_since(hist):
    """今の最安値になった日（サイトマップの lastmod 用）。価格を取った日を lastmod にすると、毎日ほぼ全ページを
    「更新した」と伝えることになり、本当に変わったページ（1日に約500）が検索エンジンに伝わらないため（2026-12-28）"""
    d = hist[-1]["date"]
    for e in reversed(hist):
        if e["price"] != hist[-1]["price"]:
            break
        d = e["date"]
    return d


def prepare_genre(genre, today, models_path=None):
    """1ジャンル分の機種に価格・電気代・総額を付け、容量帯ごとのランキングを作る"""
    rate = energy_of(genre)["price"]
    years = genre["default_years"]
    usage = genre.get("usage")
    water_rate = usage.get("default_water_yen_per_m3", 0) if usage else 0
    models = load_models(genre, models_path)
    for m in models:
        # 登録データの全角のメーカー名（「ＬＩＸＩＬ」「ＬＧ」「ＡＱＵＡ」）を半角に。見出し・表で1文字ずつ離れて見えていた
        m["maker"] = maker_key(m["maker"])
        hist = load_history(m["slug"], genre.prices_dir)
        m["history"] = hist
        latest = hist[-1] if hist else None
        fresh = latest and (today - dt.date.fromisoformat(latest["date"])).days <= STALE_DAYS
        m["latest"] = latest if fresh else None
        m["changed"] = max(price_since(hist), PAGES_SINCE) if fresh else None
        m["annual_elec"] = m["annual_kwh"] * rate
        # 水道代（genre.json の usage に water_field があるジャンルだけ）：年間の水量(L) ÷ 1000 × 水道単価(円/m³)
        m["annual_water_cost"] = (m["annual_water_l"] / 1000 * water_rate
                                  if usage and m.get("annual_water_l") is not None else None)
        m["annual_cost"] = m["annual_elec"] + (m["annual_water_cost"] or 0)
        m["total"] = (latest["price"] + m["annual_cost"] * years) if fresh else None
        ld = dt.date.fromisoformat(latest["date"]) if fresh else None
        m["pold"] = f"{ld.month}/{ld.day}" if ld and (today - ld).days >= OLD_DAYS else None
        # 直近30日（日付で数える。間引きの日があるので記録の数では数えない）の価格の幅
        since = (today - dt.timedelta(days=30)).isoformat()
        recent = [e["price"] for e in hist if e.get("price") and e["date"] >= since]
        m["low30"] = min(recent) if recent else None
        m["high30"] = max(recent) if recent else None
        # 記録が30日に満たないとき（取得を始めたばかり・新しく足した機種）は「30日」と書かず「12/15から」にする。
        # 最初の記録が30日の範囲の始まりから3日より後なら、その日付を出す（記録が1日だけなら幅を出さない）
        rdates = [e["date"] for e in hist if e.get("price") and e["date"] >= since]
        m["p30"] = None
        if rdates and min(rdates) > (today - dt.timedelta(days=27)).isoformat():
            fd = dt.date.fromisoformat(min(rdates))
            m["p30"] = f"{fd.month}/{fd.day}から"
            if min(rdates) == max(rdates):
                m["low30"] = m["high30"] = None
        m["cls"] = class_of(genre, m)
        m["flt"] = [filter_label(f, m) for f in genre.get("filters", [])]
        m["wd"] = size_mm(m.get("size")) if genre.get("place_filter") else None
        m["szv"], m["szl"] = size_label(genre, m)
        m["vs"] = None
        m["near"] = []
        m["alt"] = []
        m["alt_rng"] = None
        m["cmed"] = None
        m["rank"] = None
        m["drop"] = price_drop(hist, m["latest"])
        # 価格が古くなった機種：最後に取れた価格（機種ページに「最後に取れた価格」として出す）
        m["last_seen"] = None if fresh else next((e for e in reversed(hist) if e.get("price")), None)

    classes = []
    for c in genre["classes"]:
        items = [m for m in models if m["cls"] and m["cls"]["id"] == c["id"]]
        priced = sorted([m for m in items if m["total"] is not None], key=lambda m: m["total"])
        unpriced = [m for m in items if m["total"] is None]
        insight = None
        # 年間の費用（初期値）の区分の中央値。機種ページの3つの数字に「中央値より年○円安い・高い」を出す
        cmed = statistics.median(m["annual_cost"] for m in priced) if len(priced) >= MED_MIN else None
        for m in items:
            m["cmed"] = cmed
        if priced:
            base = min(priced, key=lambda m: m["latest"]["price"])  # 本体最安モデル
            if len(priced) >= 2:
                costs = [m["annual_cost"] for m in priced]
                insight = {"best": priced[0], "cheapest_body": base, "same": priced[0] is base,
                           "gap": max(costs) - min(costs)}
            for m in priced:  # 本体最安モデルとの比較（元が取れる年数）
                if m is base:
                    continue
                diff_price = m["latest"]["price"] - base["latest"]["price"]
                diff_cost = base["annual_cost"] - m["annual_cost"]
                m["vs"] = {"base": base, "diff_price": diff_price, "diff_cost": diff_cost,
                           "payback": diff_price / diff_cost if diff_cost > 0 else None}
        for i, m in enumerate(priced):  # 総額の順位が近い機種（この機種を真ん中に NEAR_N 機種。上位・下位の端では、その側に寄せて数をそろえる）
            m["rank"] = i + 1
            m["rank_of"] = len(priced)
            m["best1"] = priced[0]  # 最初の画面の「総額1位の○○なら○円安い」（model.html の a.m1st、recalc.js）
            start = max(0, min(i - NEAR_N // 2, len(priced) - NEAR_N))
            # 上位から離れた機種では、総額1位も先頭に足す（あいだは「⋮」の行。model.html・recalc.js）
            m["near"] = ([priced[0]] if start > 0 else []) + priced[start: start + NEAR_N]
        for m in priced:  # 電気代（ガス代）の少なさの順位。年間の使用量の順なので、単価・年数・回数を変えても変わらない（同じ量は同じ順位）
            m["kwh_rank"] = 1 + sum(1 for x in priced if x["annual_kwh"] < m["annual_kwh"])
        for m in priced:  # 本体も年間の費用もこの機種より安い機種（機種ページの「上回る機種」。単価・年数・回数では変わらない比べ方）
            m["dom"] = dominators(m, priced)
        for m in unpriced:  # 価格が取れない機種のページに出す、同じ区分のいま買える機種（総額の安い順）
            m["alt"], m["alt_rng"] = alt_models(genre, m, priced)
        classes.append({**c, "ranked": priced, "unpriced": unpriced, "insight": insight})
        # 価格の付け直し（相場より高い前の価格からの大きな下げ）は値下がりに数えない
        pmed = statistics.median(m["latest"]["price"] for m in priced) if priced else None
        for m in items:
            if is_reprice(m["drop"], pmed):
                m["drop"] = None
    size_siblings(genre, models)
    model_neighbors(models)
    same_conditions(genre, classes)
    row_tags(genre, classes)
    for m in models:
        m["brief"] = model_brief(genre, m)
    drops = sorted([m for m in models if m["drop"] and m["cls"]], key=lambda m: -m["drop"]["rate"])
    return models, classes, drops


DOM_N = 3  # 機種ページの「本体も電気代もこの機種より安い機種」に並べる数（総額の安い順。数は全部数える）


def dominators(m, priced):
    """同じ区分で、本体価格も年間の電力量（ガス量）もこの機種より少ない機種（総額の安い順）。
    回数のジャンルは1回の電力量で比べ、水量も同じか少ない機種だけ（単価・回数・水道料金を変えても年間の費用が安いまま）。
    左右開き・色違いで本体価格・電力量が同じ機種は1つと数える。{"n": 数, "rows": 上から DOM_N 機種} か None"""
    def kw(x):
        return x.get("kwh_per_use") if x.get("kwh_per_use") is not None else x["annual_kwh"]

    p, k, w = m["latest"]["price"], kw(m), m.get("water_per_use")
    out, seen = [], set()
    for x in priced:
        if x is m or x["latest"]["price"] >= p or kw(x) >= k:
            continue
        if w is not None and (x.get("water_per_use") is None or x["water_per_use"] > w):
            continue
        key = (x["maker"], x["latest"]["price"], kw(x), x.get("water_per_use"))
        if key in seen:
            continue
        seen.add(key)
        out.append(x)
    return {"n": len(out), "rows": out[:DOM_N]} if out else None


ALT_RATIOS = (1.05, 1.25, 1.5)  # 価格のない機種の「いま買える機種」：大きさがこの倍率の範囲の機種から選ぶ（狭いほうで足りなければ広いほう。まず±5%＝ほぼ同じ大きさ。43V型のテレビに40V型ばかり、170Lの冷蔵庫に140Lばかり並ばないように）


def alt_models(genre, m, priced):
    """価格のない機種のページの「いま買える同じ区分の機種」（総額の安い順に NEAR_N 機種）と、絞った大きさの範囲（なければ None）。
    区分の幅が広い（冷蔵庫〜200L に46Lと133Lが入る）ので、大きさ（class_field の数値）が近い機種を先に選ぶ。
    近い機種が3つに満たなければ区分の全体から。左右開き・色違いで本体価格・電力量・大きさが同じ機種は1つにまとめる。"""
    def key(x):
        return (x["maker"], x["latest"]["price"], x["annual_kwh"], x.get(genre["class_field"]))

    def pick(xs):
        out, seen = [], set()
        for x in xs:
            if key(x) in seen:
                continue
            seen.add(key(x))
            out.append(x)
            if len(out) >= NEAR_N:
                break
        return out

    f = genre.get("size_field") or genre["class_field"]  # 区分が文字の値のジャンル（洗濯機）は size_field（洗濯容量）
    v = m.get(f)
    if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
        for r in ALT_RATIOS:
            lo, hi = v / r, v * r
            near = [x for x in priced if isinstance(x.get(f), (int, float)) and lo <= x[f] <= hi]
            vals = [x[f] for x in near]
            if len(pick(near)) >= 3:
                if len(near) == len(priced):  # 区分の全機種が範囲に入る（エアコンなど）なら絞っていない
                    break
                return pick(near), (min(vals), max(vals))
    return pick(priced), None


def size_siblings(genre, models):
    """機種ページの「○○が違う機種」：同じメーカーで型番の数字だけが違い、区分（大きさ）が違う機種を、区分ごとに1機種ずつ
    （価格のある機種だけ。候補が複数なら、型番の後ろ・前がより長く同じもの＝同じ年式のことが多い、次に総額の順位が上のもの）。
    区分が大きさでないジャンル（便座の方式・ガステーブルのグリル）は genre.json の size_siblings: false で出さない"""
    for m in models:
        m["sibs"] = []
    if genre.get("size_siblings") is False:
        return
    order = {c["id"]: i for i, c in enumerate(genre["classes"])}
    groups = collections.defaultdict(list)
    for m in models:
        if m["cls"] and re.search(r"\d", m["model"]):
            groups[(m["maker"], re.sub(r"\d+", "#", m["model"]))].append(m)

    def same(a, b):  # 前から・後ろから同じ文字の数
        n = 0
        while n < min(len(a), len(b)) and a[n] == b[n]:
            n += 1
        return n
    for xs in groups.values():
        if len(xs) < 2:
            continue
        for m in xs:
            best = {}
            for x in xs:
                if x is m or x["total"] is None or x["cls"]["id"] == m["cls"]["id"]:
                    continue
                k = (same(m["model"][::-1], x["model"][::-1]), same(m["model"], x["model"]), -x["rank"])
                c = x["cls"]["id"]
                if c not in best or k > best[c][0]:
                    best[c] = (k, x)
            if best:
                m["sibs"] = sorted([x for _, x in best.values()] + [m], key=lambda x: order[x["cls"]["id"]])


def model_neighbors(models, n=GEN_N):
    """機種ページの「型番が近い機種」：同じメーカー・同じ区分で、型番が同じ長さで英数字1文字だけ違う、価格のある機種
    （年式違い・左右違い・仕様違いのことが多い）。n 機種まで（総額の安い順に選び、表は型番の順。この機種も入れる）"""
    groups = collections.defaultdict(list)
    for m in models:
        m["gens"] = []
        m["gen_pick"] = None
        if m["cls"]:
            groups[(m["maker"], m["cls"]["id"], len(m["model"]))].append(m)
    for xs in groups.values():
        if len(xs) < 2:
            continue
        for m in xs:
            a = m["model"].upper()
            hit = []
            for x in xs:
                if x is m or x["total"] is None:
                    continue
                d = [(p, q) for p, q in zip(a, x["model"].upper()) if p != q]
                if len(d) == 1 and d[0][0].isalnum() and d[0][1].isalnum():
                    hit.append(x)
            if hit:
                m["gens"] = sorted(sorted(hit, key=lambda x: x["total"])[:n] + [m], key=lambda x: x["model"].upper())
                if m["total"] is None:  # 価格のない機種：最初の画面に1機種（あとから掲載された機種があれば最も新しいもの、なければ総額が最も安いもの）
                    lo = m.get("listed_on") or ""
                    newer = [x for x in hit if lo and (x.get("listed_on") or "") > lo]
                    m["gen_pick"] = (max(newer, key=lambda x: (x["listed_on"], -x["total"])) if newer
                                     else min(hit, key=lambda x: x["total"]))


def same_conditions(genre, classes):
    """機種ページの「同じ条件で総額が安い機種」：同じ区分で、絞り込み（genre.json の filters）の値がこの機種と同じ機種を総額の安い順に。
    条件は、この機種に値があり、区分の価格のある機種の SAME_MAX 以下に当たる項目（観音開き・自動製氷・有機EL など）。
    当たる機種がこの機種のほかに2つ未満なら、後ろの条件から外して数をそろえる。
    表は上から NEAR_N 機種（この機種が入らなければ NEAR_N-1 機種とこの機種）。「総額が近い機種」と同じ機種だけなら出さない"""
    for c in classes:
        priced = c["ranked"]
        for m in priced + c["unpriced"]:
            m["same"] = None
        if len(priced) < 3:
            continue
        idx = [i for i in range(len(genre.get("filters", []))) if len({x["flt"][i] for x in priced}) > 1]
        share = {(i, x["flt"][i]): sum(1 for y in priced if y["flt"][i] == x["flt"][i]) for i in idx for x in priced}
        for m in priced:
            # 1つで区分の8割より多くに当たる条件（2.2kW のエアコンの「100V」など）は、絞り込みにならないので使わない
            conds = [i for i in idx if m["flt"][i] and share[(i, m["flt"][i])] <= len(priced) * SAME_MAX]
            while conds:
                hit = [x for x in priced if all(x["flt"][i] == m["flt"][i] for i in conds)]
                if len(hit) >= 3:
                    break
                conds.pop()
            if not conds or len(hit) > len(priced) * SAME_MAX:
                continue
            rows = hit[:NEAR_N] if m in hit[:NEAR_N] else hit[:NEAR_N - 1] + [m]
            if all(x in m["near"] for x in rows):
                continue
            m["same"] = {"conds": [m["flt"][i] for i in conds], "rows": rows, "n": len(hit), "rank": hit.index(m) + 1}


def row_tags(genre, classes):
    """ランキングの行（機種名の下）に出す仕様の札 m["tags"]：絞り込み（genre.json の filters）の値のうち、
    同じ区分の価格のある機種の TAG_MAX 以下にしか当たらない値（2.2kW のエアコンの「200V」、テレビの「有機EL」など）。
    多数派の値（冷蔵庫の「間冷式」など）は出さないので、表を見ただけで仕様の違う機種が分かる"""
    for c in classes:
        priced = c["ranked"]
        for m in priced + c["unpriced"]:
            m["tags"] = []
        n = len(priced)
        if n < 3:
            continue
        cnt = collections.Counter((i, x) for m in priced for i, x in enumerate(m["flt"]) if x)
        skip = [set(f.get("tag_skip", [])) for f in genre.get("filters", [])]  # 札だけでは意味が分からない値（テレビの表示速度「ノーマル」）
        for m in priced:
            m["tags"] = list(dict.fromkeys(x for i, x in enumerate(m["flt"])
                                           if x and x not in skip[i] and cnt[(i, x)] <= n * TAG_MAX))[:TAG_N]


def model_brief(genre, m):
    """機種ページの見出しのすぐ下の1行（大きさ・絞り込みの仕様・本体の寸法）の部品のリスト。
    スペックの表はページの下のほうにあり、最初の画面で「何L・何ドア・幅何cm」か分からなかったため"""
    out = []
    v = m.get(genre["class_field"])
    sf = genre.get("size_field")
    if isinstance(v, str):  # 文字の区分（洗濯機の「縦型 7kg以下」、便座の「瞬間式」など）は最初の語だけ
        w = v.split()[0] if v.split() else ""
        if w and w != "そのほか" and not (sf and re.search(r"\d", w)):
            out.append(w)
    elif m.get("cls") and m["cls"].get("short"):
        out.append(m["cls"]["short"])
    elif isinstance(v, (int, float)) and genre.get("class_unit"):
        t = class_size(v, genre)
        t = t + "炊き" if t.endswith(("合", "升")) else t
        # 区分の名前の括弧の中が範囲でなければ添える（エアコン「2.2kW（おもに6畳用）」、エコキュート「370L（一般地用）」、冷蔵庫「408L（2～3人）」）
        q = re.search(r"（([^）]+)）", m["cls"]["label"]) if m.get("cls") else None
        if q and genre["class_unit"] not in q[1]:
            t += f"（{q[1]}）"
        out.append(t)
    if sf and isinstance(m.get(sf), (int, float)):
        out.append(f"{m[sf]:g}{genre.get('size_unit', '')}")
    skip = [set(f.get("tag_skip", [])) for f in genre.get("filters", [])]
    for i, x in enumerate(m.get("flt") or []):
        if x and x not in skip[i] and x not in out:
            out.append(x)
    d = size_mm(m.get("size"))
    if d and d[2]:
        t = "幅{:g}×奥行{:g}×高さ{:g}cm".format(*(round(x / 10, 1) for x in d))
        q = re.search(r"（([^。）]+)", m["size"])
        if q and len(q[1]) <= 8:
            t += f"（{q[1]}）"
        out.append(t)
    return out


MODEL_TITLE_MAX = 60  # 機種ページの title の長さの上限（check_site.py の TITLE_MAX と同じ）


def model_title_size(genre, m):
    """機種ページの title の括弧に入れる大きさの言い方（「6畳用」「300L」「5.5合炊き」「E26 60W形相当」「縦型 10kg」）。
    title に家電の名前も大きさもなく、「AC-22TFC 何畳」「型番 エアコン」で探す人に中身が伝わらなかったため"""
    c = m.get("cls")
    if not c:
        return ""
    head = re.sub(r"（.*", "", c["label"]).strip()
    q = re.search(r"（([^）]+)）", c["label"])
    v = m.get(genre["class_field"])
    if isinstance(v, str):  # 文字の区分：洗濯機は種類＋洗濯容量、ほかは区分の名前（括弧の前）
        sf = genre.get("size_field")
        if sf and isinstance(m.get(sf), (int, float)):
            return f"{v.split()[0]} {m[sf]:g}{genre.get('size_unit', '')}"
        return "" if head.startswith("そのほか") else head
    if c.get("short"):  # LED電球：口金＋明るさ
        w = (c.get("where") or {}).get("value")
        return f"{w} {c['short']}" if isinstance(w, str) else c["short"]
    if not isinstance(v, (int, float)) or not genre.get("class_unit"):
        return ""
    if q and "畳" in q[1] and "以上" not in q[1]:  # エアコン：畳数の目安
        return q[1].replace("おもに", "")
    if q and genre["class_unit"] in q[1] and not genre.get("class_go"):  # 区分の括弧が範囲（除湿機「小型（〜8L/日）」・食洗機）なら区分の名前
        return head
    t = class_size(v, genre)
    return t + "炊き" if t.endswith(("合", "升")) else t


def model_title(genre, m, cw, years, site_name):
    """機種ページの title。「メーカー 型番（6畳用エアコン）の価格・最安値と電気代（年○円）・○年総額｜サイト名」。
    検索で来る人の言葉がほぼ全部「型番」か「型番 価格」だったので、価格を先に出す（2026-12-28 サーチコンソール）。
    MODEL_TITLE_MAX を超えるときは「○年総額」、大きさ、家電の名前の順に外す。価格のない機種は電気代だけ"""
    base = f"{maker_label(m['maker'])} {m['model']}"
    cost = f"{cw}（年{yen(m['annual_cost'])}円）"
    if m["latest"]:
        tails = [f"の価格・最安値と{cost}・{years}年総額｜{site_name}", f"の価格・最安値と{cost}｜{site_name}"]
    else:
        tails = [f"の{cost}と{years}年の費用｜{site_name}", f"の{cost}｜{site_name}"]
    noun = genre.get("name_alt") or genre["name"]
    sz = model_title_size(genre, m)
    for head in ([f"{base}（{sz}{noun}）"] if sz else []) + [f"{base}（{noun}）", base]:
        for tail in tails:
            if len(head + tail) <= MODEL_TITLE_MAX:
                return head + tail
    return base + tails[-1]


def model_h1_sub(genre, m):
    """機種ページの h1 の型番の後ろに小さく添える言葉（「霧ヶ峰・6畳用エアコン」「E26 60W形相当LED電球」）。
    h1 が「メーカー 型番」だけで、title にある大きさ・家電の名前・シリーズ名（愛称）が見出しになかったため（2026-12-25）。
    シリーズは当たるもののうち名前のいちばん長いもの（「ウォシュレット アプリコット」）で、頭のメーカー名は外す"""
    noun = genre.get("name_alt") or genre["name"]
    sz = model_title_size(genre, m)
    out = f"{sz}{noun}" if sz and not sz.endswith(noun) else (sz or noun)
    ss = sorted(m.get("series") or [], key=lambda s: -len(s["name"]))
    if ss:
        lab = maker_label(m["maker"])
        nm = re.sub(rf"^({re.escape(lab)}|{re.escape(m['maker'])})\s*", "", ss[0]["name"]).strip()
        if nm:
            out = f"{nm}・{out}"
    return out


def filter_label(f, m):
    """genre.json の filters の1項目について、その機種に当たる選択肢の名前（なければ空文字）"""
    if f.get("from") == "width_cm":
        # 本体の幅（models.csv の size。メーカー公式の寸法）の cm の整数部分（ガステーブルの「幅56cm」「幅59cm」）
        d = size_mm(m.get(f["key"]))
        v = str(int(d[0] // 10)) if d else ""
    else:
        v = m.get(f["key"])
        v = "" if v is None else f"{v:g}" if isinstance(v, (int, float)) else str(v)
    hit = f["options"].get(v) or (f.get("other", "") if v else "")
    # 欄が空でも、登録データの愛称に書かれていれば当たりとする（照明の「調色」など）
    return hit or next((x for w, x in f.get("nickname", {}).items() if w in (m.get("nickname") or "")), "")


def size_mm(s):
    """「幅600×奥行450×高さ913mm（…）」から (幅, 奥行, 高さ) の mm。幅・奥行が読めなければ None、高さだけ読めなければ高さは None
    （ランキングの「置き場所」の絞り込みと、幅・奥行き・高さで選ぶページ用）"""
    x = re.match(r"幅([\d,.]+)(?:（[^）]*）)?×奥行([\d,.]+)", s or "")
    if not x:
        return None
    h = re.search(r"高さ([\d,.]+)", s)
    return (float(x[1].replace(",", "")), float(x[2].replace(",", "")), float(h[1].replace(",", "")) if h else None)


def page_place(genre, models):
    """そのページで「置き場所の幅・奥行」の絞り込みを出すか（genre.json の place_filter、大きさの分かる機種が5つ以上）"""
    return bool(genre.get("place_filter")) and sum(1 for m in models if m.get("wd")) >= PLACE_MIN


SIZE_MAX = 8  # 区分ページの「大きさ」の絞り込み：区分の中の大きさがこの数以下（2つ以上）のときだけ出す


def size_label(genre, m):
    """区分ページの「大きさ」の絞り込み用：(並べる数値, 表示「43V型」「6kg」「5.5合」)。
    洗濯機は genre.json の size_field（洗濯容量）、ほかは区分の数値。区分に short のあるジャンル（電球の lm）と、数値でない区分は出さない"""
    f, unit = (genre["size_field"], genre.get("size_unit")) if genre.get("size_field") else (genre["class_field"], genre.get("class_unit"))
    v = m.get(f)
    if not unit or not isinstance(v, (int, float)) or any(c.get("short") for c in genre["classes"]):
        return None, ""
    return v, (f"{num(v)}{unit}" if genre.get("size_field") else class_size(v, genre))


SIZE_STEPS = (10, 20, 25, 50, 100)  # 大きさが SIZE_MAX より多い区分は、この幅のどれかで区切って選ばせる（区切りが SIZE_BINS 以下になる最も細かい幅）
SIZE_BINS = 5


def page_sizes(models, cls=None, genre=None):
    """区分ページで選べる大きさ（小さい順）。各機種の行の data-sz の値を m["szf"] に入れる。
    2つ以上 SIZE_MAX 以下ならその値（「43V型」「6kg」）。それより多い区分（冷蔵庫・冷凍庫の容量など）は、
    「201～250L」のような幅で区切る（区分の上下限で切る。区切りが1つになるなら出さない）"""
    d = {}
    for m in models:
        m["szf"] = m["szl"]
        if m["szl"]:
            d.setdefault(m["szl"], m["szv"])
    if 2 <= len(d) <= SIZE_MAX:
        return sorted(d, key=d.get)
    if len(d) <= SIZE_MAX or not cls or not genre or genre.get("size_field") or genre.get("class_go"):
        return []
    vs = [v for v in d.values() if isinstance(v, (int, float))]
    unit = genre.get("class_unit") or ""
    lo_c = cls.get("min", 0)
    hi_c = cls.get("max")
    for step in SIZE_STEPS:
        keys = sorted({math.ceil(v / step) for v in vs})
        if len(keys) <= SIZE_BINS:
            break
    if len(keys) < 2:
        return []
    labels = {}
    for k in keys:
        lo, hi = max((k - 1) * step + 1, lo_c), (k * step if hi_c is None else min(k * step, hi_c))
        labels[k] = f"～{num(hi)}{unit}" if lo <= 1 else f"{num(lo)}{unit}" if lo >= hi else f"{num(lo)}～{num(hi)}{unit}"
    for m in models:
        if isinstance(m["szv"], (int, float)) and m["szl"]:
            m["szf"] = labels[math.ceil(m["szv"] / step)]
    return [labels[k] for k in keys]


def page_filters(genre, models):
    """そのページで選べる絞り込み [(番号, 指定なしの名前, [選択肢])]。全機種が同じ値で、選んでも変わらない項目は出さない"""
    out = []
    for i, f in enumerate(genre.get("filters", [])):
        has = [m["flt"][i] for m in models]
        opts = [x for x in dict.fromkeys([*f["options"].values(), f.get("other")]) if x and 0 < has.count(x) < len(has)]
        if opts:
            out.append((i, f["all"], opts))
    return out


FIND_UNITS = {"capacity_l": "L", "tank_l": "L", "cool_kw": "KW", "size_v": "V"}  # 型番で探す：数値で区分を選べる大きさの単位（find_data）


def find_data(genre, models):
    """トップの「型番で探す」（static/search.js）用の1ジャンル分。
    機種は [メーカーの番号, 型番, 区分の番号, 本体最安値（なければ0）, 年間の費用（初期値の単価で計算、円）,
    区分の中の総額の順位（なければ0）, slug, 色違いなどの型番]。
    slug は型番から同じものを作れないときだけ、色違いは型番の後ろに記号を足しただけでないものだけ入れる"""
    mks = sorted({m["maker"] for m in models})
    cids = [c["id"] for c in genre["classes"]]
    rows = []
    for m in models:
        row = [mks.index(m["maker"]), m["model"], cids.index(m["cls"]["id"]) if m["cls"] else -1,
               m["latest"]["price"] if m["latest"] else 0, round(m["annual_cost"]), m["rank"] or 0]
        simple = re.sub(r"[^a-z0-9]+", "-", m["model"].lower()).strip("-") if m["model"].isascii() else None
        slug = "" if m["slug"] == simple else m["slug"]
        vs = [v for v in (m.get("variants") or "").split() if not normalize(v).startswith(normalize(m["model"]))]
        rows.append(row + ([slug, vs] if vs else [slug] if slug else []))
    usage = genre.get("usage")
    cw = energy_of(genre)["cost"] + ("＋水道代" if usage and usage.get("water_field") else "")
    # 「冷蔵庫 300L」「エアコン 6畳」のように家電の名前と大きさで探した人を区分のランキングへ案内する（search.js の guide）。
    # cu＝区分のid（価格のある機種がない区分は空＝noindex のページへは案内しない）、u・b＝数値で比べられる単位と区分の範囲
    priced = {m["cls"]["id"] for m in models if m["cls"] and m["latest"]}
    unit = FIND_UNITS.get(genre["class_field"])
    out = {"id": genre.id, "name": genre["name"], "cw": cw, "mk": mks, "c": [re.sub("（.*?人.*?）", "", c["label"]) for c in genre["classes"]],
           "cu": [c["id"] if c["id"] in priced else "" for c in genre["classes"]], "m": rows}
    if unit and all(c.get("min") is not None for c in genre["classes"]):
        out["u"], out["b"] = unit, [[c["min"], c["max"]] for c in genre["classes"]]
    return out


def home_top_drops(pairs, n=HOME_DROPS, per_genre=HOME_DROPS_PER_GENRE):
    """トップページの「値下がりした機種」：全ジャンルの値下がり（price_drop）を下落率の大きい順に。
    1つのジャンルで埋まらないよう、ジャンルごとに per_genre 機種まで"""
    out, cnt = [], {}
    for g, m in sorted(pairs, key=lambda t: -t[1]["drop"]["rate"]):
        if cnt.get(g.id, 0) < per_genre:
            cnt[g.id] = cnt.get(g.id, 0) + 1
            out.append((g, m))
    return out[:n]


def contenders(genre, ranked, n):
    """総額の上位n機種のほかに、単価・年数・使用回数・水道単価（・kwh_alt の電力量）を変えると上位nに入りうる機種（総額の安い順）。
    本体価格・電力量・水量のどれも同じか良く、どれかは良い機種が n 以上ある機種は、どう変えても入らないので外す"""
    def key(m):
        if genre.get("usage"):
            return m["latest"]["price"], m["kwh_per_use"], m["water_per_use"] or 0
        alt = genre.get("kwh_alt")  # 「冷房だけ」で計算したときに上位に入りうる機種も入れる（値のない機種は最も不利に）
        if alt:
            return m["latest"]["price"], m["annual_kwh"], m.get(alt["key"]) or float("inf")
        return m["latest"]["price"], m["annual_kwh"]

    keys = [key(m) for m in ranked]
    return [m for m, k in zip(ranked[n:], keys[n:])
            if sum(1 for o in keys if o != k and all(a <= b for a, b in zip(o, k))) < n]


def maker_groups(classes, warn=None):
    """メーカー別のページの中身。価格のある機種が MAKER_MIN 以上のメーカーだけ、価格のある機種の多い順。
    同じURL名になるメーカー名（「maxzen」と「MAXZEN」など）は1つにまとめる。
    各メーカーの区分ごとの機種は、区分ページの総額の安い順（順位は全メーカーの中での順位 m["rank"]）のまま"""
    by = {}
    for c in classes:
        for m in c["ranked"]:
            by.setdefault(maker_slug(m["maker"]) or "?" + maker_key(m["maker"]), []).append(m)
    out = []
    for slug, ms in by.items():
        if len(ms) < MAKER_MIN:
            continue
        if slug.startswith("?"):
            if warn is not None:
                warn.append(slug[1:])
            continue
        mine = {id(m) for m in ms}
        groups = [(c, [m for m in c["ranked"] if id(m) in mine]) for c in classes]
        out.append({"name": maker_label(ms[0]["maker"]), "slug": slug, "n": len(ms), "classes": [(c, xs) for c, xs in groups if xs]})
    out.sort(key=lambda x: (-x["n"], x["name"]))
    return out


def series_groups(g, classes):
    """シリーズ別のページ（<ジャンル>/series/<id>.html。「白くまくん 電気代」で来る人向け）の中身。genre.json の series
    （id・name・maker・match）ごとに、メーカーが同じで、登録データの愛称（nickname）に match のどれかを含む機種。
    価格のある機種が MAKER_MIN 以上のシリーズだけ。区分ごとの機種は区分ページの総額の安い順（順位は全メーカーの中での順位）"""
    out = []
    for s in g.get("series", []):
        mk, words = maker_key(s["maker"]), [maker_key(w) for w in s["match"]]
        # prefix: 愛称が match のどれかで始まる機種だけ（「Xシリーズ」が「CXシリーズ」「AXシリーズ」に当たらないように）
        def hit(m, mk=mk, words=words, pre=bool(s.get("prefix"))):  # 既定値で、このシリーズの mk・words を固定する（あとで機種ページの判定にも使う）
            nk = maker_key(m.get("nickname") or "")
            return maker_key(m["maker"]) == mk and any(nk.startswith(w) if pre else w in nk for w in words)
        groups = [(c, [m for m in c["ranked"] if hit(m)]) for c in classes]
        n = sum(len(xs) for _, xs in groups)
        if n < MAKER_MIN:
            continue
        out.append({**s, "maker": maker_label(s["maker"]), "n": n, "hit": hit, "mslug": maker_slug(s["maker"]), "classes": [(c, xs) for c, xs in groups if xs]})
    return out


def line_groups(g, models, series):
    """型番のシリーズのページ（<ジャンル>/line/<メーカー>-<記号>.html。「レグザ Z890S 電気代」「ブラビア X81L 55と65」で来る人向け）。
    genre.json の line_pages（min＝価格のある機種がこの数以上）があるジャンルだけ。型番の中の大きさの数字（class_field の値。
    55Z890S の 55）だけが違う同じメーカーの価格のある機種を、大きさの順に1つの表で並べる。
    field・scale・name・unit を書くと、class_field の代わりに models.csv の field の値×scale を型番の中で探す
    （エアコンは冷房能力×10＝AC-22TFC の 22、洗濯機は洗濯容量＝NA-FA10K6 の 10）。そのときページの名前は
    「最初の型番〜最後の型番」（実際の型番で検索されるため）、並びの札は「AC-○TFC」"""
    lp = g.get("line_pages")
    if not lp:
        return []
    f = lp.get("field", g["class_field"])
    scale = float(lp.get("scale", 1))
    rng_name = "field" in lp
    dim, unit = lp.get("name", g["class_name"]), lp.get("unit", g.get("class_unit", ""))
    groups = collections.defaultdict(list)
    for m in models:
        if m["total"] is None or not m["cls"]:
            continue
        try:
            v = str(int(round(float(m[f]) * scale)))
        except (TypeError, ValueError, KeyError):
            continue
        k = re.sub(rf"(?<!\d){v}(?!\d)", "#", m["model"], count=1)
        if k != m["model"]:
            groups[(m["maker"], k)].append(m)
    out, used = [], set()
    for (mk, k), xs in groups.items():
        if len(xs) < lp["min"] or len({x[f] for x in xs}) < len(xs):
            continue
        pre, rest = k.split("#", 1)
        xs = sorted(xs, key=lambda x: float(x[f]))
        label = maker_label(mk)
        if rng_name:
            code = f"{pre}○{rest}"
            name = f"{label} {xs[0]['model']}〜{xs[-1]['model']}"
            # 全機種が同じシリーズ（愛称）なら、見出し・説明・title（60字に収まるとき）にシリーズ名も出す（「霧ヶ峰 MSZ-FZ 電気代」で来る人向け）
            ser = next((s for s in series if all(s["hit"](x) for x in xs)), None)
        else:
            # 「4T-C」「KJ-」のような区切りのある頭は外し、「OLED」「RGB」のような語の頭は残す（「OLED C5PJA」）
            code = rest if ("-" in pre or not pre) else f"{pre} {rest}"
            ser = next((s for s in series if s["hit"](xs[0])), None)
            name = f"{label} {ser['name']} {code}" if ser else f"{label} {code}"
        slug = re.sub(r"[^a-z0-9]+", "-", f"{maker_slug(mk)}-{code}".lower()).strip("-")
        if slug in used:
            continue
        used.add(slug)
        full = name
        if ser and rng_name:
            full = f"{ser['name']} {xs[0]['model']}〜{xs[-1]['model']}" if ser["name"].startswith(label) else f"{label} {ser['name']} {xs[0]['model']}〜{xs[-1]['model']}"
        out.append({"slug": slug, "code": code, "name": name, "full": full, "maker": label, "mslug": maker_slug(mk), "ser": ser, "xs": xs,
                    "lo": f"{float(xs[0][f]):g}", "hi": f"{float(xs[-1][f]):g}", "dim": dim, "unit": unit,
                    "date": max(x["latest"]["date"] for x in xs)})
        for x in xs:
            x["line"] = out[-1]
    out.sort(key=lambda t: (t["maker"], t["code"]))
    return out


def ranked_lines(xs):
    """総額の安い順の機種の並び xs から、機種を含む型番のシリーズ（line_groups）を、いちばん上位の機種の順に重複なく"""
    out, seen = [], set()
    for m in xs:
        ln = m.get("line")
        if ln and ln["slug"] not in seen:
            seen.add(ln["slug"])
            out.append(ln)
    return out


def haba_groups(g, classes, dim=DIM_W):
    """幅で選ぶページ（<ジャンル>/haba/<id>.html）の中身。genre.json の width_pages（本体の幅の上限 mm の並び）ごとに、
    models.csv の size（メーカー公式で確かめた本体の寸法）の幅が上限以下の機種を、区分ごとに総額の安い順（順位は区分の全機種の中での順位）。
    価格のある機種が MAKER_MIN 以上の幅だけ"""
    out = []
    k = dim["idx"]
    for mx in g.get(dim["key"], []):
        groups = [(c, [m for m in c["ranked"] if m.get("wd") and m["wd"][k] is not None and m["wd"][k] <= mx]) for c in classes]
        groups = [(c, xs) for c, xs in groups if xs]
        n = sum(len(xs) for _, xs in groups)
        if n < MAKER_MIN:
            continue
        cm = f"{mx / 10:g}"
        # この大きさ以下でいちばん大きい機種（「冷蔵庫 幅60cm 最大容量」で来る人向け。容量が同じなら総額の安いほう。大きさの値のない区分〔電球など〕は None）
        sized = [m for _, xs in groups for m in xs if isinstance(m.get("szv"), (int, float)) and m.get("szl")]
        big = min(sized, key=lambda m: (-m["szv"], m["total"])) if sized else None
        out.append({"id": cm.replace(".", "_"), "cm": cm, "label": f"{dim['name']}{cm}cm以下", "n": n, "classes": groups, "big": big,
                    "date": max(m["latest"]["date"] for _, xs in groups for m in xs)})
    return out


def spec_groups(g, classes):
    """仕様で選ぶページ（<ジャンル>/spec/<id>.html。「有機ELテレビ 電気代」「IH炊飯器 電気代」で来る人向け）の中身。
    genre.json の spec_pages（id・name・filter＝filters の key・value＝その選択肢の名前。または field＝models.csv の列・eq＝その値か min＝その値以上〔max＝その値以下も〕か text＝その文字。suffix＝variants に型番＋その末尾があるもの。classes＝区分の id の並びで、その区分だけに限る。field・suffix と filter・value を両方書くと両方に当たる機種だけ）ごとに、
    絞り込みと同じ判定（m["flt"]）か列の値がちょうど eq の機種を、
    区分ごとに総額の安い順（順位は区分の全機種の中での順位）。価格のある機種が MAKER_MIN 以上で、全機種ではない仕様だけ"""
    keys = [f["key"] for f in g.get("filters", [])]
    ser_sets = [{m["slug"] for _, xs in x["classes"] for m in xs} for x in series_groups(g, classes)]
    total = sum(len(c["ranked"]) for c in classes)
    out = []
    for sp in g.get("spec_pages", []):
        if "suffix" in sp:
            # 型番の末尾が違う型番（variants）があるページ（「左開きが選べる冷蔵庫」。左開きは型番の末尾に L。色コードは - の後ろ）
            def hit(m, sfx=sp["suffix"]):
                base = m["model"].upper()
                pat = re.compile(re.escape(sfx) + r"(-[A-Z0-9]+)?")
                return any(v.upper().startswith(base) and pat.fullmatch(v.upper()[len(base):])
                           for v in (m.get("variants") or "").split())
        elif "field" in sp and "text" in sp:
            # 列の値（文字）がちょうど text のページ（「ミニクリプトン形のLED電球」。絞り込みの選択肢にない形など）
            def hit(m, f=sp["field"], t=sp["text"]):
                return str(m.get(f) or "") == t
        elif "field" in sp and "min" in sp:
            # 列の値が min 以上（max があれば max 以下も）のページ（「冷凍室150L以上の冷蔵庫」「400L台の冷蔵庫」で来る人向け）
            def hit(m, f=sp["field"], lo=float(sp["min"]), hi=float(sp.get("max", "inf"))):
                try:
                    return lo <= float(str(m.get(f))) <= hi
                except ValueError:
                    return False
        elif "field" in sp:
            # 大きさちょうどのページ（field＝models.csv の列、eq＝その値。「43型 テレビ 電気代」「洗濯機 8kg」で来る人向け）
            def hit(m, f=sp["field"], eq=float(sp["eq"])):
                try:
                    return float(str(m.get(f))) == eq
                except ValueError:
                    return False
        elif sp["filter"] in keys:
            def hit(m, i=keys.index(sp["filter"]), v=sp["value"]):
                return bool(m.get("flt")) and m["flt"][i] == v
        else:
            continue
        if "filter" in sp and ("field" in sp or "suffix" in sp):
            # 列の値と絞り込みを組み合わせるページ（「43V型の4Kテレビ」。filter・value も書く）
            if sp["filter"] not in keys:
                continue
            def hit(m, h=hit, i=keys.index(sp["filter"]), v=sp["value"]):
                return bool(m.get("flt")) and m["flt"][i] == v and h(m)
        if sp.get("maker"):
            # メーカーを限るページ（「ダイキンの寒冷地エアコン」「象印の圧力IH炊飯器」で来る人向け。maker＝登録データのメーカー名）
            def hit(m, h=hit, mk=maker_key(sp["maker"])):
                return maker_key(m["maker"]) == mk and h(m)
        if sp.get("classes"):
            # 区分を限るページ（「縦型の洗濯乾燥機」「55V型前後の有機ELテレビ」。classes＝区分の id の並び）
            def hit(m, h=hit, ids=frozenset(sp["classes"])):
                return bool(m.get("cls")) and m["cls"]["id"] in ids and h(m)
        groups = [(c, [m for m in c["ranked"] if hit(m)]) for c in classes]
        groups = [(c, xs) for c, xs in groups if xs]
        n = sum(len(xs) for _, xs in groups)
        if n < MAKER_MIN or n >= total:
            continue
        if len(groups) == 1 and len(groups[0][1]) == len(groups[0][0]["ranked"]):
            continue  # 区分ページと同じ機種の並びになる（32V型＝「32V型前後」など）ページは作らない
        if sp.get("maker") and n >= sum(1 for c in classes for m in c["ranked"] if maker_key(m["maker"]) == maker_key(sp["maker"])):
            continue  # メーカー別のページと同じ機種の並びになるページは作らない
        if sp.get("maker") and {m["slug"] for _, xs in groups for m in xs} in ser_sets:
            continue  # シリーズ別のページと同じ機種の並びになるページ（日立のオーブンレンジ＝ヘルシーシェフなど）は作らない
        # 区分ページの絞り込みで同じ条件にできるページ（filter・value と maker だけ）は、区分ページを絞り込んで開く # を作る（recalc.js が読む）
        fhash = None
        if "filter" in sp and not ("field" in sp or "suffix" in sp):
            parts = ([("mk", groups[0][1][0]["maker"])] if sp.get("maker") else []) + [(f"f{keys.index(sp['filter'])}", sp["value"])]
            fhash = "#" + "&".join(f"{k}={urllib.parse.quote(str(v), safe='')}" for k, v in parts)
        out.append({**sp, "hit": hit, "n": n, "classes": groups, "limited": bool(sp.get("classes")), "fhash": fhash,
                    "mslug": maker_slug(sp["maker"]) if sp.get("maker") else None, "mname": maker_label(sp["maker"]) if sp.get("maker") else None,
                    "date": max(m["latest"]["date"] for _, xs in groups for m in xs)})
    return out


_SPEC_KEYS = ("filter", "value", "field", "eq", "min", "max", "text", "suffix", "maker")


def spec_superseded(h, cid, specs_p):
    """区分を限らない仕様のページ h が、区分 cid では区分を限ったページ（「E26 60W形相当の電球色のLED電球」）と同じ機種になるとき True。
    区分ページの「仕様で選ぶ」と機種ページの「同じ仕様で選ぶ」で、同じ機種を指すリンクを2本並べないため"""
    if h.get("limited"):
        return False
    key = tuple(h.get(k) for k in _SPEC_KEYS)
    return any(o.get("limited") and tuple(o.get(k) for k in _SPEC_KEYS) == key
               and any(cc["id"] == cid for cc, _ in o["classes"]) for o in specs_p)


def spec_related(h, specs_p):
    """仕様のページ h の「ほかの仕様」に並べるページ。区分を限らないページは全部、区分を限ったページ（「E26 60W形相当の電球色」）は
    h と同じ区分のものか、h が区分を限らないページなら同じ仕様のものだけ（全部並べるとスマホで表が下に押し出されるため）"""
    ids = {cc["id"] for cc, _ in h["classes"]}
    key = tuple(h.get(k) for k in _SPEC_KEYS)
    # メーカーを限ったページ（「ダイキンの寒冷地エアコン」）は、同じメーカーのページか、同じ仕様でメーカーを限らないページにだけ並べる
    fv = (h.get("filter"), h.get("value"))
    specs_p = [x for x in specs_p if x is h or not x.get("maker") or x["maker"] == h.get("maker")
               or (not h.get("maker") and not h.get("limited") and (x.get("filter"), x.get("value")) == fv)]
    return [x for x in specs_p if x is h or not x.get("limited")
            or (h.get("limited") and ids & {cc["id"] for cc, _ in x["classes"]})
            or (not h.get("limited") and tuple(x.get(k) for k in _SPEC_KEYS) == key)]


def _mkey(model):
    """型番の違いのページ用：英数字だけを大文字で"""
    return re.sub(r"[^0-9A-Z]", "", unicodedata.normalize("NFKC", model).upper())


def best_ranks(ranked, days=CHIGAI_STICKY):
    """区分の価格のある機種（ranked）ごとに、直近 days 日のどの日かでの区分の総額の最も高い順位（slug → 順位）。
    各日の価格は、その日までの最後の記録（STALE_DAYS 日以内）。電気代などの分（総額−今の本体価格）は日によらない"""
    best = {m["slug"]: m["rank"] for m in ranked}
    dates = sorted({m["latest"]["date"] for m in ranked if m.get("latest")})
    if not dates:
        return best
    end = dt.date.fromisoformat(dates[-1])
    for i in range(1, days):
        d = end - dt.timedelta(days=i)
        lo, ds = (d - dt.timedelta(days=STALE_DAYS)).isoformat(), d.isoformat()
        tot = []
        for m in ranked:
            e = next((e for e in reversed(m.get("history") or []) if e.get("price") and e["date"] <= ds), None)
            if e and e["date"] >= lo:
                tot.append((m["total"] - m["latest"]["price"] + e["price"], m["slug"]))
        for n, (_, sl) in enumerate(sorted(tot), 1):
            if n < best[sl]:
                best[sl] = n
    return best


def chigai_pairs(classes, sticky=True):
    """型番の違いのページ（「NR-F48HV1 NR-F48HX1 違い」で来る人向け）の組。同じメーカー・同じ区分の価格のある機種で、
    型番（英数字だけ）の長さが同じで1文字だけ違うもの（年式・色・容量の違いが多い）。1機種が載る組は CHIGAI_MAX まで
    （直近 CHIGAI_STICKY 日の最も高い順位の高い相手から）。どちらかが直近 CHIGAI_STICKY 日のどの日かで区分の総額の上位 CHIGAI_TOP 位
    以内か、人気の上位の組だけ。a は今日の総額の安いほう。ページの名前（id）は型番の slug の文字の順で、総額の順が入れ替わっても変わらない"""
    if sticky:
        # ページの数は今日の順位だけで選んだときと同じにする（直近の日で選ぶと組が約2倍になり、ページを増やしすぎるため）。
        # 並びは直近の最も高い順位なので、毎日の価格の上下では入れ替わりにくい
        return _chigai_pick(classes, True)[:len(_chigai_pick(classes, False))]
    return _chigai_pick(classes, False)


def _chigai_pick(classes, sticky):
    pairs = []
    for c in classes:
        r = c["ranked"]
        best = best_ranks(r) if sticky else {m["slug"]: m["rank"] for m in r}
        keys = [(_mkey(m["model"]), m) for m in r]
        for i, (ka, a) in enumerate(keys):
            for kb, b in keys[i + 1:]:
                if a["maker"] != b["maker"] or len(ka) != len(kb) or ka == kb or len(ka) < 4:
                    continue
                ra, rb = best[a["slug"]], best[b["slug"]]
                if not (min(ra, rb) <= CHIGAI_TOP or a.get("pop_rank") or b.get("pop_rank")):
                    continue
                if sum(1 for x, y in zip(ka, kb) if x != y) == 1:
                    pairs.append(((a, b) if (a["total"], a["rank"]) <= (b["total"], b["rank"]) else (b, a))
                                 + (c, (min(ra, rb), max(ra, rb))))
    pairs.sort(key=lambda p: (p[3], min(p[0]["slug"], p[1]["slug"])))
    used, out = {}, []
    for a, b, c, _ in pairs:
        if used.get(a["slug"], 0) >= CHIGAI_MAX or used.get(b["slug"], 0) >= CHIGAI_MAX:
            continue
        used[a["slug"]] = used.get(a["slug"], 0) + 1
        used[b["slug"]] = used.get(b["slug"], 0) + 1
        out.append({"a": a, "b": b, "id": "-".join(sorted((a["slug"], b["slug"]))), "c": c,
                    "date": max(a["latest"]["date"], b["latest"]["date"])})
    return out


def chigai_diffs(g, a, b):
    """型番の違いのページの「違うのは」：2機種とも値があって違う仕様の名前（括弧の補足は、外すと同じ名前になるとき以外は外す）と、掲載年の違い。
    年間の電力量は電気代の行で分かるが、検索した人が知りたい「何が違うか」なので仕様の名前として残す"""
    out = []
    short = lambda lb: re.sub(r"（.*?）", "", lb).replace("うち", "")
    n = collections.Counter(short(sp["label"]) for sp in g.get("specs", []))
    for sp in g.get("specs", []):
        k = sp["key"]
        if k == "note":
            continue
        x, y = a.get(k), b.get(k)
        if x is None or x == "" or y is None or y == "":
            continue
        if str(x).strip() != str(y).strip():
            out.append(short(sp["label"]) if n[short(sp["label"])] == 1 else sp["label"])  # 暖房能力（標準）と（外気2℃）は補足を残す
    ya, yb = (a.get("listed_on") or "")[:4], (b.get("listed_on") or "")[:4]
    if ya and yb and ya != yb:
        out.append(f"登録年（{ya}年と{yb}年）")
    return out


def maker_cost_pct(mk):
    """メーカー比較の表の「年間の費用（全メーカーとの差）」。そのメーカーの機種が2つ以上ある区分ごとに、年間の費用の中央値を
    区分の全メーカーの中央値と比べた差の割合を、そのメーカーの機種の数で平均した値（％、負＝安い）。cost_cmp と同じく、
    区分の全機種がそのメーカーの区分は比べない。比べられる区分がなければ None"""
    s = w = 0
    for c, xs in mk["classes"]:
        r = cost_cmp(xs, c["ranked"])
        if not r or not r["all"]:
            continue
        s += (r["med"] / r["all"] - 1) * r["n"]
        w += r["n"]
    if not w:
        return None
    return {"pct": round(s / w * 100), "ncls": sum(1 for c, xs in mk["classes"] if cost_cmp(xs, c["ranked"]))}


def maker_summary(makers):
    """メーカー比較の表の行。総額の上位 MAKER_TOP_RANK 位（同じ区分の全メーカーの中で）に入る機種の数の多い順、
    同じなら価格のある機種の多い順。best＝そのメーカーでいちばん順位の高い機種（同じ順位なら総額の安いほう）"""
    rows = []
    for mk in makers:
        ms = [m for _, xs in mk["classes"] for m in xs]
        rows.append({"mk": mk, "top": sum(1 for m in ms if m["rank"] <= MAKER_TOP_RANK),
                     "best": min(ms, key=lambda m: (m["rank"], m["total"])),
                     "ncls": len(mk["classes"]), "cp": maker_cost_pct(mk)})
    rows.sort(key=lambda r: (-r["top"], -r["mk"]["n"], r["mk"]["name"]))
    return rows


def vs_pairs(mk_rows, n=VS_MAKERS):
    """メーカーどうしの比較のページ（「ダイキン パナソニック エアコン 比較」で来る人向け）の中身。価格のある機種の多い上位 n 社
    （検索で比べられることの多い大手。総額の上位の数で選ぶと安い機種の多いメーカーばかりになる）の組ごとに、
    両方に価格のある機種がある区分で、それぞれの総額がいちばん上位の機種と、年間の費用の中央値。共通の区分がない組は作らない。
    a は価格のある機種の多いほう。wa・wb＝区分の総額1番手がそのメーカーのほうが安い区分の数"""
    out = []
    top = sorted(mk_rows, key=lambda r: (-r["mk"]["n"], r["mk"]["name"]))[:n]
    for i, ra in enumerate(top):
        for rb in top[i + 1:]:
            a, b = ra["mk"], rb["mk"]
            bc = {id(c): xs for c, xs in b["classes"]}
            rows = []
            for c, xa in a["classes"]:
                xb = bc.get(id(c))
                if not xb:
                    continue
                rows.append({"c": c, "a": xa[0], "b": xb[0], "na": len(xa), "nb": len(xb),
                             "ma": round(statistics.median(m["annual_cost"] for m in xa)),
                             "mb": round(statistics.median(m["annual_cost"] for m in xb))})
            if not rows:
                continue
            # 年間の費用の中央値の差：区分ごとの a÷b−1 を平均した％（負なら a のほうが安い）。ea・eb＝中央値が安い区分の数
            pct = round(statistics.mean(r["ma"] / r["mb"] - 1 for r in rows if r["mb"]) * 100) \
                if any(r["mb"] for r in rows) else None
            out.append({"a": ra, "b": rb, "rows": rows, "id": f"{a['slug']}-vs-{b['slug']}",
                        "ea": sum(1 for r in rows if r["ma"] < r["mb"]),
                        "eb": sum(1 for r in rows if r["mb"] < r["ma"]), "pct": pct,
                        "wa": sum(1 for r in rows if r["a"]["total"] < r["b"]["total"]),
                        "wb": sum(1 for r in rows if r["b"]["total"] < r["a"]["total"]),
                        "date": max(m["latest"]["date"] for r in rows for m in (r["a"], r["b"]))})
    return out


def popular_models(genre, models, classes, today):
    """人気順（popular.json）のうち、価格が取れている機種を人気順に並べ、同じ区分の総額1位との差 over_best を付ける。
    同じ出品を指す二重の機種（色違いの型番など）は1つにする"""
    data = load_popular(genre)
    if not data or (today - dt.date.fromisoformat(data["fetched"])).days > POPULAR_DAYS:
        return None
    by = {m["slug"]: m for m in models}
    best = {c["id"]: c["ranked"][0]["total"] for c in classes if c["ranked"]}
    items, urls = [], set()
    for x in data["items"]:
        m = by.get(x["slug"])
        if not m or m["total"] is None or not m["cls"]:
            continue
        url = m["latest"].get("url")
        if url and url in urls:
            continue
        urls.add(url)
        m["over_best"] = m["total"] - best[m["cls"]["id"]]
        items.append(m)
    d = dt.date.fromisoformat(data["ranking_date"])
    return {"items": items, "date_jp": f"{d.year}年{d.month}月{d.day}日", "date": d}



def git_date(path):
    """ファイルの最終コミット日（YYYY-MM-DD）。浅い clone・git なしのときは None"""
    try:
        sh = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT,
                            capture_output=True, text=True, timeout=30).stdout.strip()
        if sh != "false":
            return None
        r = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path], cwd=ROOT,
                           capture_output=True, text=True, timeout=30)
        return r.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def sitemap_xml(base, urls, lastmod, default):
    """lastmod は実際に中身が変わった日（なければ default）"""
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"  <url><loc>{base}/{u}</loc><lastmod>{lastmod.get(u, default)}</lastmod></url>\n" for u in urls)
            + "</urlset>\n")


# サイトマップはページの種類ごとに分け、sitemap.xml はその一覧（サイトマップインデックス）にする（2026-12-25）。
# Search Console の「ページのインデックス登録」をサイトマップごとに絞り込めるので、種類ごとに
# 登録された割合・検索から来ているかを見て、伸びない種類を見直せる。名前と順番は SITEMAP_GROUPS
SITEMAP_GROUPS = (("genre", "ジャンルのトップ・選び方など"), ("class", "区分"), ("models", "機種"),
                  ("maker", "メーカー別"), ("series", "シリーズ別"), ("line", "型番のシリーズ"),
                  ("spec", "仕様で選ぶ"), ("size", "幅・奥行き・高さ"), ("chigai", "型番の違い"),
                  ("guide", "解説・計算ツール"))
SITEMAP_SIZE_DIRS = ("haba", "okuyuki", "takasa")


def sitemap_models(gid, classes, pop):
    """サイトマップに載せる機種の slug。価格のある機種を全部（約6,100）載せると、新しいサイトでは Google がほとんどを登録せず、
    一度登録したページも外した（2026-12-28 サーチコンソール：登録済み約400→83、「検出 - インデックス未登録」4,138）。
    探す人のいる機種から先に見てもらうため、人気順に出ている機種・区分の総額 SITEMAP_TOP 位まで・
    検索に出たことのある機種（data/search_seen.json）に絞る。ほかの機種ページも noindex にはしない（リンクからは見つかる）"""
    p = ROOT / "data" / "search_seen.json"
    seen = json.loads(p.read_text(encoding="utf-8")).get(gid, []) if p.exists() else []
    return ({m["slug"] for c in classes for m in c["ranked"][:SITEMAP_TOP]}
            | {m["slug"] for m in (pop["items"] if pop else [])} | set(seen))


def sitemap_group(u):
    """サイトマップの URL（base からのパス）→ SITEMAP_GROUPS のどれか"""
    parts = u.split("/")
    if parts[0] == "maker":  # ジャンルをまたいだメーカーのページ
        return "maker"
    if len(parts) == 1:  # トップ・解説・計算ツール・計算方法など
        return "guide"
    if len(parts) == 2:  # <ジャンル>/ と <ジャンル>/erabikata.html など
        return "genre"
    d = parts[1]
    if d in SITEMAP_SIZE_DIRS:
        return "size"
    return d if d in dict(SITEMAP_GROUPS) else "genre"


def sitemap_files(base, urls, lastmod, default):
    """{ファイル名: 中身}。sitemap.xml は種類ごとのサイトマップの一覧（lastmod はその中の最新）"""
    groups = {}
    for u in urls:
        groups.setdefault(sitemap_group(u), []).append(u)
    files, index = {}, []
    for key, _ in SITEMAP_GROUPS:
        us = groups.get(key)
        if not us:
            continue
        name = f"sitemap-{key}.xml"
        files[name] = sitemap_xml(base, us, lastmod, default)
        index.append((name, max(lastmod.get(u, default) for u in us)))
    files["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                            '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                            + "".join(f"  <sitemap><loc>{base}/{n}</loc><lastmod>{d}</lastmod></sitemap>\n"
                                      for n, d in index)
                            + "</sitemapindex>\n")
    return files


def write_moved(out, base):
    """古いURLに、今の機種ページへすぐ移すだけのページを置く（GitHub Pages では 301 を返せないため。Google は待ち時間0の
    meta refresh を恒久的な転送として扱う）。今の機種ページがないとき・古いURLに今もページがあるときは置かない"""
    p = ROOT / "data" / "moved.json"
    n = 0
    for gid, mv in (json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}).items():
        d = out / gid / "models"
        for old, new in mv.items():
            if not (d / f"{new}.html").exists() or (d / f"{old}.html").exists():
                continue
            u = f"{base}/{gid}/models/{new}.html"
            (d / f"{old}.html").write_text(
                f'<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8"><title>ページが移りました</title>'
                f'<meta http-equiv="refresh" content="0; url={new}.html"><link rel="canonical" href="{u}"></head>'
                f'<body><p><a href="{new}.html">この機種の今のページへ</a></p></body></html>\n', encoding="utf-8")
            n += 1
    return n


def build(genres_dir=None, out=None, only=None):
    site = load_site()
    today = dt.datetime.now(JST).date()
    out = Path(out or ROOT / "public")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape())
    env.filters["yen"] = yen
    env.filters["num"] = num
    env.filters["sen"] = sen  # 1時間の電気代（照明・LED電球の 0.93円）
    env.filters["mhour"] = mhour  # 機種の1時間の電気代の文
    env.filters["mper"] = mper  # 機種ページの「冷房1時間 約○円」「1日 約○円」など
    env.filters["ey"] = ey  # 保存した電気料金単価で書き換える金額（_saved_rate.html を読み込むページだけ）
    env.filters["eyr"] = eyr
    env.filters["eyw"] = eyw
    env.filters["median"] = lambda xs: statistics.median(list(xs) or [0])  # 仕様のページの title の1ヶ月の費用（中央値）
    env.filters["csize"] = class_size  # 区分の値の表示（炊飯器は「5.5合」「1升」）
    env.filters["ago"] = ago_label  # 買い替えのページの「約10年前」「6〜7年前」
    env.filters["mkfull"] = maker_full  # メーカーのページの title・h1 のメーカー名（「AQUA（アクア）」）
    env.filters["mlabel"] = maker_label  # 機種ページの title・description のメーカー名（「ZOJIRUSHI」→「象印」、「ＬＧ」→「LG」）
    env.globals["dup_n"] = DUP_N
    env.globals["model_h1_sub"] = model_h1_sub  # 機種ページの h1 に添えるシリーズ名・大きさ・家電の名前
    env.globals["model_title"] = model_title  # 機種ページの title（大きさと家電の名前を括弧で）
    env.globals["cost_cmp"] = cost_cmp  # メーカー別・シリーズ別・仕様のページの区分ごとの「年間の費用の中央値と全メーカーの中央値」（_ccmp.html）
    env.globals["maker_cost_pct"] = maker_cost_pct  # メーカー別・シリーズ別・仕様のページの答えの1行（_ccmp.html の pans）
    # title の候補のうち60字以内の最初のもの（どれも超えるときは最後＝今までの形）
    env.globals["fit60"] = lambda *cs: next((c for c in cs if len(c) <= 60), cs[-1])
    env.globals["drop_days"] = DROP_DAYS  # 値下がりの印（_rows.html の pdn）
    env.globals["drop_reprice_rate"] = DROP_REPRICE_RATE  # 値下がりの説明（genre.html・nesagari.html）
    # 表の小さい写真は146px（APIの image.medium と同じ大きさ）、機種ページは300px（exImage）
    env.filters["thumb"] = lambda u: u.replace("item-shopping.c.yimg.jp/i/j/", "item-shopping.c.yimg.jp/i/g/")
    env.filters["amazon"] = lambda m: amazon_url(m, site.get("amazon_tag", ""))
    env.filters["yahoo"] = lambda url: yahoo_url(url, os.environ.get("VC_AFFILIATE_ID", ""))
    env.filters["rakuten"] = lambda m: rakuten_url(m, site.get("moshimo_rakuten_id", ""))
    genres = list_genres(genres_dir, only)
    base = site["base_url"].rstrip("/")
    base_ctx = {"site": site, "genres": genres, "updated": today.isoformat(), "base": base,
                # ランキング・人気・相場などの title の「【2026年12月】」（「冷蔵庫 ランキング 2026」で来る人向け。価格は毎日の最安値）
                "ym": f"{today.year}年{today.month}月",
                "cost_ranking": COST_RANKING if (ROOT / "data" / "cost_ranking.json").exists() else None,
                "heating": HEATING if (ROOT / "data" / "heating.json").exists() else None,
                "reversal": REVERSAL,
                "kaikae": KAIKAE if (ROOT / "data" / "kaikae.json").exists() else None,
                # 一人暮らしの家電4点のページ（ジャンルが2つ以上あるときだけ作る。メニューにはジャンルの有無だけで出す）
                "uchi": UCHI if sum(1 for g in genres if not energy_of(g)["gas"]) >= 2 else None,
                # 本体価格と電気代の図（価格のある区分がないときは、ビルドの最後で None に戻す）
                "scatter": SCATTER if genres else None,
                "nensu": NENSU if genres else None,
                "eco": ECO if genres else None,
                "yosan": YOSAN if genres else None,
                "kataochi": KATAOCHI if genres else None,
                "nesagari": NESAGARI if genres else None,
                "ninki": NINKI if genres else None,
                "hoshi": HOSHI if genres else None,
                "saizu": SAIZU if genres else None,
                "souba": SOUBA if genres else None,
                "haba": HABA if genres else None,
                "nenbetsu": NENBETSU if genres else None,
                "keisan": KEISAN if genres else None,
                "reibou": REIBOU if any(g.id == "aircon" for g in genres) else None,
                "eakon": EAKON if any(g.id == "aircon" for g in genres) else None,
                "reizo_month": REIZOUKO_MONTH if any(g.id == "reizouko" for g in genres) else None,
                "tere": TERE if any(g.id == "tv" for g in genres) else None,
                "suihan": SUIHAN if any(g.id == "rice" for g in genres) else None,
                "renji": RENJI if any(g.id == "microwave" for g in genres) else None,
                "hoon": HOON if {"rice", "microwave"} <= {g.id for g in genres} else None,
                "tearai": TEARAI if any(g.id == "dishwasher" for g in genres) else None,
                "setsuden": SETSUDEN if genres else None,
                "benza": BENZA if any(g.id == "toilet" for g in genres) else None,
                "kaden_month": KADEN_MONTH if genres else None,
                "led": LED if any(g.id == "bulb" for g in genres) else None,
                "jumyou_led": LED_JUMYOU if any(g.id == "bulb" for g in genres) else None,
                "gasu": GASU if any(energy_of(g).get("gas") for g in genres) else None,
                "houshiki": HOUSHIKI if any(g.id in dict(HOUSHIKI_FIELDS) or g.id in {c[0] for c in HOUSHIKI_COLS} for g in genres) else None,
                "kinou": KINOU if any(g.id in {f[0] for f in KINOU_FIELDS} for g in genres) else None,
                "ikkai": IKKAI if any(g.get("usage") for g in genres) else None,
                "doramu": DORAMU if any(g.id == "washer" for g in genres) else None,
                "apf": APF if any(g.id in {f[0] for f in APF_FIELDS} for g in genres) else None,
                "ookisa": OOKISA if any(g.id in dict(OOKISA_GENRES) for g in genres) else None,
                "teion": TEION if any(g.id == "aircon" for g in genres) else None,
                "reitou": REITOU if any(g.id == "reizouko" for g in genres) else None,
                "kaitashi": KAITASHI if {"reizouko", "freezer"} <= {g.id for g in genres} else None,
                "kijun": KIJUN if any(g.id in KIJUN_YEAR for g in genres) else None,
                "co2": CO2 if genres else None,
                "shin": SHIN if genres else None,
                "irekawari": IREKAWARI if genres else None,
                "kurabe": KURABE if genres else None,
                "mise": MISE if genres else None,
                "sunpou": SUNPOU if any(sunpou_genre(g) for g in genres) else None,
                "tv_size": TV_SIZE if any(g.id == "tv" for g in genres) else None,
                "heya": HEYA if any(g.id == "aircon" for g in genres) else None,
                "ninzu": NINZU if any(g.id == "reizouko" for g in genres) else None,
                "ninzu_w": NINZU_W if any(g.id == "washer" for g in genres) else None,
                "heya_j": HEYA_J if any(g.id == "dehumidifier" for g in genres) else None,
                "heya_l": HEYA_L if any(g.id == "light" for g in genres) else None,
                "madori": MADORI if {"aircon", "light"} <= {g.id for g in genres} else None,
                "ninzu_e": NINZU_E if any(g.id == "ecocute" for g in genres) else None,
                "ninzu_r": NINZU_R if any(g.id == "microwave" for g in genres) else None,
                "ninzu_rice": NINZU_RICE if any(g.id == "rice" for g in genres) else None,
                "tanka": TANKA if genres else None,
                "kata": KATA if (ROOT / "data" / "kata.json").exists() else None,
                "ugoki": UGOKI if genres else None,
                "moto": MOTO if genres else None,
                **{sp["key"]: sp["file"] if sum(1 for g in genres if g.id in dict(sp["pairs"])) >= 2 else None
                   for sp in SET_PAGES},
                "tools": TOOLS,
                # CSS・JS を変えたときにブラウザの古いキャッシュを使わせないための版番号（static/ の中身から作る）
                "asset_v": asset_version()}

    def write(path, tpl, ld=(), canonical=True, **ctx):
        p = out / path
        p.parent.mkdir(parents=True, exist_ok=True)
        # canonical に文字列（サイトの中のパス）を渡すと、そのページを canonical にする（同じ問いのページへまとめるとき）
        ctx["canonical"] = page_url(base, canonical if isinstance(canonical, str) else path) if canonical else None
        ctx["ld"] = [json_ld(x) for x in ld]
        # 解説・計算のページには「関係する計算・データ」の場所の印（ビルドの最後に、作られたページがそろってから中身に置き換える）
        ctx.setdefault("rel_slot", path in {base_ctx.get(k) for k in (*TOOL_CALC, *TOOL_DATA)} - {None})
        p.write_text(env.get_template(tpl).render(**base_ctx, **ctx), encoding="utf-8")

    urls = ["", "about.html", "privacy.html", "operator.html"]
    lastmod = {}
    # 価格のある機種がある区分（"ジャンル/区分"）。ない区分のページは noindex なので、ほかのページからリンクしない
    priced_cls = base_ctx["priced_cls"] = set()
    gl_by_g = {}  # ジャンルごとの「くわしく」の並び（メーカー別のページはジャンルの処理の後に書くため）
    gekkan_ids = {}  # 1ヶ月の電気代のページがあるジャンル → サイトのトップからのパス（<ジャンル>/denkidai.html か、まとめ先の GEKKAN_SAME のページ）
    jumyou_ids = set()  # 使用年数の目安のページ（<ジャンル>/nensu.html）があるジャンル
    summary = []  # トップページ用：ジャンルごとの概要
    home_drops = []  # トップページ用：全ジャンルの値下がりした機種
    per_genre = []  # 解説ページ用
    pop_dates = {}  # 人気の機種と総額のページ用：ジャンル → (人気順の日付の表示, 日付)
    find = []  # トップページの「型番で探す」用
    maker_warn = []  # メーカー別のページを作れなかったメーカー名（MAKER_SLUGS にない日本語の名前）
    mk_pages = []  # ジャンルごとのメーカー別のページ（ジャンルのループのあとに書く）
    brands = {}  # メーカーのURL名 → ジャンルごとのメーカー別のページの要約（ジャンルをまたいだメーカーのページ用）
    mdl_pages = []  # 機種ページ（ジャンルのループのあとに書く）
    kk_raw = json.loads((ROOT / "data" / "kaikae.json").read_text(encoding="utf-8")) if base_ctx.get("kaikae") else None
    kaikae_ids = base_ctx["kaikae_ids"] = set()  # ジャンル別の買い替えのページ（<ジャンル>/kaikae.html）があるジャンル
    prepared = [(g, *prepare_genre(g, today)) for g in genres]
    # フッターの「価格は○○時点」：ビルドした日ではなく、いちばん新しい価格の日付（定期取得が失敗した日は前の日のまま）
    base_ctx["price_date"] = max((m["latest"]["date"] for _, ms, _, _ in prepared for m in ms if m.get("latest")),
                                 default=today.isoformat())
    # 家電をまたいだデータのページのうち、ジャンル・区分の節へリンクするもの（ジャンルのループのあとに書くが、節の有無はここで求める）
    pg0 = [(g, cs) for g, _, cs, _ in prepared]
    early = {"co2": co2_data(pg0), "ugoki": ugoki_data(pg0), "irekawari": irekawari_data(pg0, today),
             "shin": shin_data(pg0, today), "haba": haba_data(pg0), "uchi": home_energy_data(pg0, DEFAULT_RATE)}
    # 節（#<ジャンル>）のあるジャンルの id だけを使うページ（関数の戻り値は、並び・{"genres": 並び}・{"rows": 並び} のどれか）
    def gids(d):
        xs = d if isinstance(d, list) else (d or {}).get("genres") or (d or {}).get("rows") or ()
        return {x["g"].id for x in xs}
    early.update(kaden_month=gids(kaden_month_data(pg0)), ikkai=gids(ikkai_data(pg0)), kurabe=gids(kurabe_data(pg0)),
                 nenbetsu=gids(nenbetsu_data(pg0)), moto=gids(moto_data(pg0, DEFAULT_RATE)))
    early["nesagari"] = ({g.id for g, _, _, d in prepared if d}
                         if sum(1 for *_, d in prepared if d) >= 2 else set())
    for g, models, classes, drops in prepared:
        per_genre.append((g, classes))
        kl, kcl = genre_late_links(g, classes, base_ctx, early)
        find.append(find_data(g, models))
        usage = g.get("usage")
        en = energy_of(g)
        gd = guide_data(classes)
        gctx = {"g": g, "en": en, "rate": en["price"], "years": g["default_years"], "guide": bool(gd), "gd": gd,
                # 大きさと電気代のページ（ookisa-denkidai.html#<ジャンル>）。冷蔵庫・冷凍庫のトップ・選び方・区分ページの「解説・データ」から
                "oo_url": f"{OOKISA}#{g.id}" if g.id in dict(OOKISA_GENRES) else None,
                "kx": genre_explain(g, base_ctx),
                "kl": kl, "kcl": kcl,
                "cw": en["cost"] + ("＋水道代" if usage and usage.get("water_field") else ""),
                # 年間消費電力量を W×年の点灯時間 で作るジャンル（照明・LED電球）の時間。1時間の電気代＝年間の費用÷この時間
                # （「シーリングライト 電気代 1時間」で来る人向けに、1ヶ月の電気代のページと、そこへのリンクの言葉に1時間も出す）
                "wh": (g.get("catalog_csv") or {}).get("annual_kwh_from_watts", {}).get("hours"),
                "usage": usage, "drop_days": DROP_DAYS, "drop_min_rate": DROP_MIN_RATE, "drop_min_yen": DROP_MIN_YEN}
        # ブラウザ側で単価・年数（使用回数・水道単価）を変えて再計算するためのデータ
        # k2＝計算式の欄で選べる、もう1つの電力量（エアコンの「冷房だけ」。genre.json の kwh_alt）
        alt = g.get("kwh_alt")
        js_rows = [
            {"slug": m["slug"], "kwh": m["annual_kwh"], "price": m["latest"]["price"] if m["latest"] else None,
             "c": m["cls"]["id"] if m["cls"] else None,
             **({"kpu": m["kwh_per_use"], "wpu": m["water_per_use"]} if usage else {}),
             **({"k2": m.get(alt["key"])} if alt else {})}
            for m in models if m["latest"]
        ]
        js_data = json.dumps(js_rows)
        pop = popular_models(g, models, classes, today)

        for c in classes:  # 人気の機種は区分ごとに分ける（大きさの違う機種を並べても選べないため）
            xs = [m for m in pop["items"] if m["cls"]["id"] == c["id"]][:POPULAR_N] if pop else []
            c["popular"] = xs if len(xs) >= 2 else []  # 1機種だけでは比較にならない
            for i, m in enumerate(c["popular"]):
                m["pop_rank"] = i + 1  # 総額の表でも「人気も安さも上位」を出す
        pop_date = pop["date_jp"] if pop else None
        if pop:
            pop_dates[g.id] = (pop_date, pop["date"])
        gid = g.id
        top = ("トップ", "index.html")
        gcrumb = (g["name"], f"{gid}/index.html")
        priced = sum(1 for m in models if m["latest"])
        top_n = g.get("index_top_n", 10)
        for c in classes:  # 年数などを変えたときに recalc.js が入れ替える、隠しておく行
            c["more"] = contenders(g, c["ranked"], top_n)
        # メーカー別のページ（価格のある機種が MAKER_MIN 以上のメーカーだけ）。機種ページのメーカー名からもリンクする
        makers = maker_groups(classes, maker_warn)
        mk_slugs = {x["slug"] for x in makers}
        # 「型番で探す」で「パナソニック 冷蔵庫」と入れた人をメーカー別のページへ（search.js の guide。ページのないメーカーは空）
        find[-1]["mp"] = [maker_slug(n) if maker_slug(n) in mk_slugs else "" for n in find[-1]["mk"]]
        find[-1]["ml"] = [maker_label(n) if p_ and maker_label(n) != n else "" for n, p_ in zip(find[-1]["mk"], find[-1]["mp"])]  # 「象印」など、ページの見出しの名前
        mk_cls = {(x["slug"], c["id"]): len(xs) for x in makers for c, xs in x["classes"]}  # メーカー×区分の機種数
        # メーカー×区分のページ（<ジャンル>/maker/<メーカー>-<区分>.html。「ダイキン 6畳 エアコン」で来る人向け）。
        # genre.json の maker_class_min 以上の価格のある機種があり、区分の全機種ではない組だけ（ないジャンルは作らない）
        mc_min = g.get("maker_class_min")
        for x in makers:
            x["mc"] = {c["id"]: f"{x['slug']}-{c['id']}.html" for c, xs in x["classes"]
                       if mc_min and mc_min <= len(xs) < len(c["ranked"])}
        mc_of = {x["slug"]: x["mc"] for x in makers}
        for m in models:
            s_ = maker_slug(m["maker"])
            m["maker_page"] = f"maker/{s_}.html" if s_ in mk_slugs else None
            # 機種ページから「このメーカーの同じ区分の機種」へ（メーカー×区分のページ、なければメーカー別のページの区分の見出し #区分）
            n_ = mk_cls.get((s_, m["cls"]["id"])) if m["cls"] else None
            m["maker_cls_n"] = n_ if n_ and n_ > 1 else None
            if m["maker_cls_n"]:
                f_ = mc_of.get(s_, {}).get(m["cls"]["id"])
                m["maker_cls_href"] = f"maker/{f_}" if f_ else f"{m['maker_page']}#{m['cls']['id']}"
        # シリーズ別のページ（genre.json の series）。機種ページ・メーカー別のページ・ジャンルのトップからリンクする
        series = series_groups(g, classes)
        for m in models:
            # 当たるシリーズを全部（「ウォシュレット」と、その中の「ウォシュレット アプリコット」のように重なるときも両方へリンクする）
            m["series"] = [s for s in series if s["hit"](m)]
        for mk in makers:
            mk["series"] = [s for s in series if s["mslug"] == mk["slug"]]
        # 機種の並びがほかのページとまったく同じページ（三菱電機のエアコン＝霧ヶ峰、レグザ＝東芝のテレビなど）は、canonical を
        # 先にあるページ（メーカー別 → メーカー×区分 → 仕様の順）へ向けてサイトマップから外す。同じ中身の2ページが検索で食い合い、
        # 量産ページに見えるのを防ぐため。メーカー別のページの見出しにはシリーズ名を出す（2026-12-25）
        same_of = {}  # 機種の slug の集合 → 先にあるページのパス
        for x in makers:
            same_of.setdefault(frozenset(m["slug"] for _, xs in x["classes"] for m in xs), f"{gid}/maker/{x['slug']}.html")
        for x in makers:
            for c, xs in x["classes"]:
                if x["mc"].get(c["id"]):
                    same_of.setdefault(frozenset(m["slug"] for m in xs), f"{gid}/maker/{x['mc'][c['id']]}")
        for s in series:
            s["same"] = same_of.get(frozenset(m["slug"] for _, xs in s["classes"] for m in xs))
        for mk in makers:
            mk["alias"] = next((s["name"] for s in mk["series"] if s["same"] == f"{gid}/maker/{mk['slug']}.html"), None)
        # 「型番で探す」で「霧ヶ峰」「ビストロ」のように愛称で探した人をシリーズのページへ（search.js の guide）。
        # [ページの名前（メーカー名を含まなければ前に付ける）, id, 機種数, 探す語（match と name）, 1＝語で始まるときだけ（prefix）]
        find[-1]["sr"] = [[s["name"] if s["name"].startswith(s["maker"]) else f"{s['maker']} {s['name']}", s["id"], s["n"],
                           sorted({*s["match"], s["name"]}), 1 if s.get("prefix") else 0] for s in series]
        # メーカーどうしの比較のページ（下で作る maker/<A>-vs-<B>.html）への入口。「ダイキン 三菱 エアコン 比較」で来る人向けのページが
        # メーカー比較の一覧からしかたどれなかったため、ジャンルのトップ・区分ページ（その区分の行がある組）・機種ページ（そのメーカーの組）から
        vs_links = [{"id": p["id"], "a": p["a"]["mk"], "b": p["b"]["mk"], "cls": {r["c"]["id"] for r in p["rows"]}}
                    for p in vs_pairs(maker_summary(makers))] if makers else []
        for m in models:
            s_ = maker_slug(m["maker"])
            m["mkvs"] = [(v["id"], v["b"] if v["a"]["slug"] == s_ else v["a"]) for v in vs_links if s_ in (v["a"]["slug"], v["b"]["slug"])]
        # 型番のシリーズのページ（genre.json の line_pages。大きさの数字だけ違う機種）。機種ページ・メーカー別・シリーズ別のページからリンクする
        for m in models:
            m["line"] = None
        lines = line_groups(g, models, series)
        for mk in makers:
            mk["lines"] = [x for x in lines if x["mslug"] == mk["slug"]]
        for s in series:
            s["lines"] = [x for x in lines if x["ser"] is s]
        # 幅で選ぶページ（genre.json の width_pages。大きさを確かめた機種だけ）
        habas = haba_groups(g, classes)
        hb_url = WIDTH if habas else None
        okus = haba_groups(g, classes, DIM_D)
        ok_url = DEPTH if okus else None
        takas = haba_groups(g, classes, DIM_H)
        tk_url = TAKASA if takas else None
        # 仕様で選ぶページ（genre.json の spec_pages。絞り込みと同じ判定）
        specs_p = spec_groups(g, classes)
        sp_url = SPEC if specs_p else None
        # メーカーを限った仕様のページは、そのメーカー別のページから（「仕様で選ぶ」の並び）
        for h in specs_p:
            h["maker_page"] = f"maker/{h['mslug']}.html" if h.get("mslug") in mk_slugs else None
        for mk in makers:
            mk["specs"] = [h for h in specs_p if h.get("mslug") == mk["slug"]]
        # ジャンルのトップ・選び方の「仕様で選ぶ」の並び：メーカー・区分を限らない、1つの条件だけのページ（「有機ELテレビ」「2ドア冷蔵庫」「43V型」）。
        # 仕様のページへは区分ページ・機種ページ・仕様の一覧からしか入れず、ジャンルで最も強いページから直接たどれなかったため（2026-12-25）
        spec_top = [h for h in specs_p if not h.get("maker") and not h.get("limited")
                    and not ("filter" in h and ("field" in h or "suffix" in h))]
        # 機種ページのスペックの表から、当てはまる仕様で選ぶページと、入るいちばん狭い幅のページへ（「有機ELテレビ 電気代」などの入口への内部リンク）
        for m in models:
            m["spec_links"] = [h for h in specs_p if h["hit"](m) and not (m.get("cls") and spec_superseded(h, m["cls"]["id"], specs_p))]
            m["haba_link"] = min((h for h in habas if m.get("wd") and m["wd"][0] <= float(h["cm"]) * 10), key=lambda h: float(h["cm"]), default=None)
            m["oku_link"] = min((h for h in okus if m.get("wd") and m["wd"][1] <= float(h["cm"]) * 10), key=lambda h: float(h["cm"]), default=None)
            m["taka_link"] = min((h for h in takas if m.get("wd") and m["wd"][2] is not None and m["wd"][2] <= float(h["cm"]) * 10), key=lambda h: float(h["cm"]), default=None)
        # 型番の違いのページ（同じメーカー・同じ区分で型番が1文字だけ違う価格のある機種の組）。機種ページのスペックの表からリンク
        chigai = sorted(chigai_pairs(classes), key=lambda p: (min(p["a"]["rank"], p["b"]["rank"]), max(p["a"]["rank"], p["b"]["rank"])))
        for m in models:
            m["chigai"] = []
        for pr in chigai:
            pr["a"]["chigai"].append((pr, pr["b"]))
            pr["b"]["chigai"].append((pr, pr["a"]))
        print(f"  型番の違いのページ {len(chigai)}")
        # 区分ページ・メーカー別のページの区分の見出しの下からも、型番の違いのページへ（総額の順位の高い組から）
        for x in makers:
            x["chigai"] = {}
        mk_by = {x["slug"]: x for x in makers}
        for pr in chigai:
            x = mk_by.get(maker_slug(pr["a"]["maker"]))
            if x is not None:
                x["chigai"].setdefault(pr["c"]["id"], []).append(pr)
        # 関係の深いジャンル（genre.json の related。ないジャンルは無視）
        related = [x for r in g.get("related", []) for x in genres if x.id == r]
        # 本体価格と電気代の図（SCATTER）へのリンク。図に出る区分（価格のある機種が SCATTER_MIN 以上）だけ、#ジャンル/区分 で開く
        sc_cls = {c["id"] for c in classes if len(c["ranked"]) >= SCATTER_MIN} if base_ctx.get("scatter") else set()
        sc_genre = f"{SCATTER}#{gid}" if sc_cls else None
        # ジャンル別のページ（型落ち・星・サイズ・相場・予算・電気代が安い・人気・1ヶ月・年数）は、どのページがあるか分かってから書く
        # （各ページの下部に、同じジャンルのほかのページへの「くわしく」の並びを出すため）
        gpending = []

        def gdefer(*a, **k):
            gpending.append((a, k))
        # ジャンル別の型落ちと新しい機種（<ジャンル>/kataochi.html。「エアコン 型落ち」で来る人向け）
        ko_g = kataochi_genre(g, classes, gd["top"]["c"]["id"] if gd and gd.get("top") else None) if base_ctx.get("kataochi") else None
        ko_url = None
        if isinstance(ko_g, dict):
            ko_url = KATAOCHI
            kpath = f"{gid}/{KATAOCHI}"
            gdefer(kpath, "kataochi_genre.html", **gctx, x=ko_g, root="../", groot="",
                  ld=[breadcrumb_ld(base, [top, gcrumb, ("型落ちと新しい機種", kpath)])])
            urls.append(kpath)
            lastmod[kpath] = max(s_["best"]["changed"] for r in ko_g["rows"] for s_ in r["grp"] if s_["best"])
        # ジャンル別の省エネの星と総額（<ジャンル>/hoshi.html。「エアコン 省エネ 星」で来る人向け）
        hs_g = hoshi_genre(g, classes, gd["top"]["c"]["id"] if gd and gd.get("top") else None) if base_ctx.get("hoshi") else None
        hs_url = None
        if isinstance(hs_g, dict):
            hs_url = HOSHI_G
            hpath = f"{gid}/{HOSHI_G}"
            gdefer(hpath, "hoshi_genre.html", **gctx, x=hs_g, root="../", groot="",
                  ld=[breadcrumb_ld(base, [top, gcrumb, ("省エネの星と総額", hpath)])])
            urls.append(hpath)
            lastmod[hpath] = max(s_["best"]["changed"] for r in hs_g["rows"] for s_ in r["grp"] if s_["best"])
        # ジャンル別のサイズと総額（<ジャンル>/saizu.html。「冷蔵庫 大きいサイズ 電気代」で来る人向け）
        sz_g = saizu_genre(g, classes) if base_ctx.get("saizu") else None
        sz_url = None
        if sz_g and sz_g["n_steps"]:
            sz_url = SAIZU_G
            zpath = f"{gid}/{SAIZU_G}"
            gdefer(zpath, "saizu_genre.html", **gctx, x=sz_g, root="../", groot="",
                  ld=[breadcrumb_ld(base, [top, gcrumb, ("サイズと総額", zpath)])])
            urls.append(zpath)
            lastmod[zpath] = max(r["best"]["changed"] for rows in sz_g["tables"] for r in rows)
        # ジャンル別の本体価格の相場（<ジャンル>/souba.html。「冷蔵庫 値段 相場」で来る人向け）
        sb_g = souba_genre(g, classes, gd["top"]["c"]["id"] if gd and gd.get("top") else None) if base_ctx.get("souba") else None
        sb_url = None
        if sb_g:
            sb_url = SOUBA_G
            bpath = f"{gid}/{SOUBA_G}"
            gdefer(bpath, "souba_genre.html", **gctx, x=sb_g, smin=SOUBA_MIN, root="../", groot="",
                  ld=[breadcrumb_ld(base, [top, gcrumb, (f"{g['name']}の値段の相場", bpath)])])
            urls.append(bpath)
            lastmod[bpath] = max(m["changed"] for c in classes for m in c["ranked"])
        # ジャンル別の予算のページ（<ジャンル>/yosan.html。「冷蔵庫 5万円以下」で来る人向け）
        ys_g = yosan_genre(g, classes, gd["top"]["c"]["id"] if gd and gd.get("top") else None) if base_ctx.get("yosan") else None
        ys_url = None
        if ys_g:
            ys_url = YOSAN_G
            ypath = f"{gid}/{YOSAN_G}"
            gdefer(ypath, "yosan_genre.html", **gctx, x=ys_g, root="../", groot="",
                  ld=[breadcrumb_ld(base, [top, gcrumb, ("予算別の総額1位", ypath)])])
            urls.append(ypath)
            lastmod[ypath] = max(s_["m"]["changed"] for r in ys_g["rows"] for s_ in r["steps"])
        # ジャンル別の電気代が安い機種のページ（<ジャンル>/denkidai-yasui.html。「冷蔵庫 電気代 安い」で来る人向け）
        ec_g = eco_genre(g, classes, gd["top"]["c"]["id"] if gd and gd.get("top") else None) if base_ctx.get("eco") else None
        ec_url = None
        if ec_g:
            ec_url = ECO_G
            epath = f"{gid}/{ECO_G}"
            gdefer(epath, "eco_genre.html", **gctx, x=ec_g, root="../", groot="",
                  ld=[breadcrumb_ld(base, [top, gcrumb, (f"{ec_g['cw']}が安い{g['name']}", epath)])])
            urls.append(epath)
            lastmod[epath] = max(m["changed"] for r in ec_g["rows"] for m in [r["best"], r["eco"]] + [s_["m"] for s_ in r["low"]])
        # ジャンル別の人気のページ（<ジャンル>/ninki.html。「冷蔵庫 人気ランキング」で来る人向け）
        nk_g = ninki_genre(g, classes, gd["top"]["c"]["id"] if gd and gd.get("top") else None) if base_ctx.get("ninki") else None
        nk_url = None
        if nk_g:
            nk_url = NINKI_G
            npath = f"{gid}/{NINKI_G}"
            gdefer(npath, "ninki_genre.html", **gctx, x=nk_g, pop_date=pop_date, ntop=NESAGARI_TOP, root="../", groot="",
                  ld=[breadcrumb_ld(base, [top, gcrumb, (f"{g['name']}の人気ランキング", npath)])])
            urls.append(npath)
            lastmod[npath] = max(m["changed"] for r in nk_g["rows"] for m in r["ms"])
        # ジャンル別の1ヶ月の電気代（<ジャンル>/denkidai.html。「冷蔵庫 電気代 1ヶ月」で来る人向け）
        gk_g = gekkan_genre(g, classes, gd["top"]["c"]["id"] if gd and gd.get("top") else None) if priced else None
        gk_url = None
        if gk_g:
            gk_same = base_ctx.get(GEKKAN_SAME.get(gid, ""))  # まとめ先の全体のページ（あれば）
            gk_url = f"../{gk_same}" if gk_same else GEKKAN
            kpath_ = f"{gid}/{GEKKAN}"
            gekkan_ids[gid] = gk_same or kpath_
            gdefer(kpath_, "gekkan_genre.html", **gctx, x=gk_g, root="../", groot="",
                  **({"canonical": gk_same} if gk_same else {}),
                  ld=[breadcrumb_ld(base, [top, gcrumb, (f"{g['name']}の{gk_g['cw']}は{'1時間・' if gctx['wh'] else ''}1ヶ月いくら", kpath_)])])
            if not gk_same:
                urls.append(kpath_)
                if gk_g["date"]:
                    lastmod[kpath_] = gk_g["date"]
        # ジャンル別の使用年数の目安とその間の電気代（<ジャンル>/nensu.html。「冷蔵庫 何年使う」で来る人向け）
        jm_g = jumyou_genre(g, classes, gd["top"]["c"]["id"] if gd and gd.get("top") else None) if priced else None
        jm_url = None
        if jm_g:
            jm_url = JUMYOU
            jumyou_ids.add(gid)
            jpath = f"{gid}/{JUMYOU}"
            gdefer(jpath, "jumyou_genre.html", **gctx, x=jm_g, root="../", groot="",
                  ld=[breadcrumb_ld(base, [top, gcrumb, (f"{g['name']}は何年使う", jpath)])])
            urls.append(jpath)
            lastmod[jpath] = jm_g["date"]
        # ジャンル別の買い替えの電気代（<ジャンル>/kaikae.html。「冷蔵庫 買い替え 電気代」で来る人向け）
        kk_g = kaikae_genre(g, classes, kk_raw, en["price"]) if priced and not en["gas"] else None
        kk_url = kk_ago = None
        if kk_g:
            kk_url = KAIKAE_G
            # 「10年前の冷蔵庫 電気代」で来る人向けに、比べた古い掲載年が今年から何年前か（リンクの言葉に使う）
            kk_ago = ago_label(kk_g["cat"]["old"], today.year)
            kaikae_ids.add(gid)
            kkpath = f"{gid}/{KAIKAE_G}"
            sw = swap_data([(g, classes)])
            sw_js = json.dumps(sw, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") if sw else None
            gdefer(kkpath, "kaikae_genre.html", **gctx, x=kk_g, root="../", groot="",
                   js_swap=sw_js, shop=tool_shops({"js": sw_js}, [(g, classes)]) if sw_js else None,
                   ld=[breadcrumb_ld(base, [top, gcrumb, (f"{g['name']}の買い替えで電気代はいくら変わるか", kkpath)])])
            urls.append(kkpath)
            lastmod[kkpath] = max(m["changed"] for c in classes for m in c["ranked"]) if sw else kk_g["cat"]["downloaded"]
        # 「くわしく」の並び（ジャンルのトップの見出しの下と同じ順。自分のページは出さない）
        gl_all = [(gk_url, f"1ヶ月の{en['cost']}"), (sb_url, "値段の相場"), (nk_url, "人気ランキング"),
                  (ys_url, "予算で選ぶ"), (ec_url, f"{en['cost']}が安い機種"), (jm_url, "何年使う？"),
                  (ko_url, "型落ちと新型"), (kk_url, "買い替えの" + en["cost"]), (hs_url, "省エネの星"), (sz_url, "サイズと総額"), (hb_url, "幅で選ぶ"), (ok_url, "奥行きで選ぶ"), (tk_url, "高さで選ぶ"), (sp_url, "仕様で選ぶ"),
                  (GUIDE if gd else None, "選び方"), ("maker/index.html" if makers else None, "メーカー比較")]
        gl_all = [(u, t) for u, t in gl_all if u]
        # 下の階層のページ（メーカー別・仕様・シリーズ・型番のシリーズ・幅・型番の違いなど）の下部にも同じ並び。選び方へのリンクがあるページには選び方を出さない
        gl_by_g[gid] = gl_all
        gl_sub = [(u, t) for u, t in gl_all if u != GUIDE]
        # 幅・奥行きで選ぶ：一覧（<ジャンル>/haba.html・okuyuki.html）と大きさごとのページ（<ジャンル>/haba/<id>.html・okuyuki/<id>.html）
        for dim, habas_ in ((DIM_W, habas), (DIM_D, okus), (DIM_H, takas)):
            if not habas_:
                continue
            dlist = dim["list"]
            hbcrumb = (f"{g['name']}を{dim['name']}で選ぶ", f"{gid}/{dlist}")
            gdefer(f"{gid}/{dlist}", "width_list.html", **gctx, habas=habas_, dim=dim, root="../", groot="",
                   classes_w=[c for c in classes if any(cc is c for h in habas_ for cc, _ in h["classes"])],
                   ld=[breadcrumb_ld(base, [top, gcrumb, hbcrumb]),
                       {"@context": "https://schema.org", "@type": "ItemList", "name": hbcrumb[0], "numberOfItems": len(habas_),
                        "itemListElement": [{"@type": "ListItem", "position": i, "name": f"{h['label']}の{g['name']}",
                                             "url": page_url(base, f"{gid}/{dim['dir']}/{h['id']}.html")} for i, h in enumerate(habas_, 1)]}])
            urls.append(f"{gid}/{dlist}")
            lastmod[f"{gid}/{dlist}"] = max(h["date"] for h in habas_)
            for i, h in enumerate(habas_):
                hpath_ = f"{gid}/{dim['dir']}/{h['id']}.html"
                write(hpath_, "width.html", **gctx, glinks=gl_sub, h=h, habas=habas_, dim=dim, top_n=MAKER_TOP_N, root="../../", groot="../",
                      ld=[breadcrumb_ld(base, [top, gcrumb, hbcrumb, (f"{h['label']}の{g['name']}", hpath_)])]
                      + [itemlist_ld(base, gid, xs[:MAKER_TOP_N], f"{h['label']}の{c['label']}の{g['name']} 総額の安い順") for c, xs in h["classes"]])
                urls.append(hpath_)
                lastmod[hpath_] = h["date"]
        # 仕様で選ぶ：一覧（<ジャンル>/shiyou.html）と仕様ごとのページ（<ジャンル>/spec/<id>.html）
        if specs_p:
            spcrumb = (f"{g['name']}を仕様で選ぶ", f"{gid}/{SPEC}")
            gdefer(f"{gid}/{SPEC}", "spec_list.html", **gctx, specs_p=specs_p, root="../", groot="",
                   classes_w=[c for c in classes if any(cc is c for h in specs_p for cc, _ in h["classes"])],
                   ld=[breadcrumb_ld(base, [top, gcrumb, spcrumb]),
                       {"@context": "https://schema.org", "@type": "ItemList", "name": spcrumb[0], "numberOfItems": len(specs_p),
                        "itemListElement": [{"@type": "ListItem", "position": i, "name": h["name"],
                                             "url": page_url(base, f"{gid}/spec/{h['id']}.html")} for i, h in enumerate(specs_p, 1)]}])
            urls.append(f"{gid}/{SPEC}")
            lastmod[f"{gid}/{SPEC}"] = max(h["date"] for h in specs_p)
            # 仕様のページどうしで同じ機種の並びなら、条件の少ないページ（「48V型」と「48〜52V型の有機EL」なら48V型）を残す
            for h in sorted(specs_p, key=lambda h: sum(k in h for k in ("filter", "field", "maker", "suffix", "text")) + h["limited"]):
                same_of.setdefault(frozenset(m["slug"] for _, xs in h["classes"] for m in xs), f"{gid}/spec/{h['id']}.html")
            for h in specs_p:
                spath_ = f"{gid}/spec/{h['id']}.html"
                h_same = same_of[frozenset(m["slug"] for _, xs in h["classes"] for m in xs)]
                write(spath_, "spec.html", **gctx, canonical=h_same, glinks=gl_sub, h=h, specs_p=spec_related(h, specs_p), top_n=MAKER_TOP_N, root="../../", groot="../",
                      ld=[breadcrumb_ld(base, [top, gcrumb, spcrumb, (h["name"], spath_)])]
                      + [itemlist_ld(base, gid, xs[:MAKER_TOP_N], f"{c['label']}の{h['name']} 総額の安い順") for c, xs in h["classes"]])
                if h_same == spath_:
                    urls.append(spath_)
                    lastmod[spath_] = h["date"]
        ch_by_c = {}
        for pr in chigai:
            ch_by_c.setdefault(pr["c"]["id"], []).append(pr)
        for pr in chigai:
            cpath_ = f"{gid}/chigai/{pr['id']}.html"
            a_, b_ = pr["a"], pr["b"]
            # 下部の「同じ区分のほかの型番の違い」：同じ機種を含む組を先に、あとは総額の順位の高い組から CHIGAI_MAKER_N+2 まで
            same = {a_["slug"], b_["slug"]}
            others = sorted((x for x in ch_by_c[pr["c"]["id"]] if x is not pr),
                            key=lambda x: not ({x["a"]["slug"], x["b"]["slug"]} & same))[:CHIGAI_MAKER_N + 2]
            write(cpath_, "chigai.html", **gctx, glinks=gl_all, pr=pr, a=a_, b=b_, c=pr["c"], others=others, diffs=chigai_diffs(g, a_, b_), root="../../", groot="../",
                  ld=[breadcrumb_ld(base, [top, gcrumb, (a_["cls"]["label"], f"{gid}/class/{a_['cls']['id']}.html"),
                                           (f"{a_['model']}と{b_['model']}の違い", cpath_)])])
            # 検索には出さない（chigai.html の noindex）ので、サイトマップにも載せない（2026-12-28 ユーザーの決定）
        # 区分ページを書く前に、このジャンルの価格のある区分を入れておく（1ヶ月の電気代・買い替えの表の区分名から区分ページへリンクするため）
        priced_cls.update(f"{gid}/{c['id']}" for c in classes if c["ranked"])
        for a_, k_ in gpending:
            me = a_[0].rsplit("/", 1)[-1]
            write(*a_, glinks=[(u, t) for u, t in gl_all if u != me], **k_)
        # 年数・単価を変えたときだけ要る隠しの行は別のファイルにする（ジャンルのトップを軽くするため。recalc.js が読み込む）
        has_more = any(c["ranked"] and c["more"] for c in classes)
        if has_more:
            write(f"{gid}/more.html", "rank_more.html", canonical=False, **gctx, classes=classes, top_n=top_n,
                  root="../", groot="")
        # 各区分の「容量で見る」：上位10機種の下に入らない大きさの機種もあるとき、区分ページを大きさで絞り込んで開くリンク（区分ページの絞り込みの大きさと同じ区切り。
        # 〜200L の冷蔵庫の上位が46Lの小さい機種ばかりで、100L台を探す人が区分ページへ移って絞り込み直す必要があったため）
        for c in classes:
            c["szlinks"] = []
            if len(c["ranked"]) > top_n:
                labs = page_sizes(c["ranked"], c, g)
                cnt = collections.Counter(m.get("szf") for m in c["ranked"])
                xs = [(x, cnt[x]) for x in labs if cnt[x] >= 3]  # 1〜2機種だけの大きさは並べない（「0.6L」「177L」のような端の値で行が長くなるため）
                c["szlinks"] = xs if len(xs) >= 2 else []
        write(f"{gid}/index.html", "genre.html", **gctx, classes=classes, js_data=js_data, drops=drops[:10],
              more_url="more.html" if has_more else None,
              filters=page_filters(g, [m for c in classes for m in c["ranked"]]),
              place=page_place(g, [m for c in classes for m in c["ranked"][:top_n]]),
              related=related, makers=makers, vs_links=vs_links, series=series, sc_url=sc_genre, ko_url=ko_url, hs_url=hs_url, sz_url=sz_url, sb_url=sb_url, ys_url=ys_url, ec_url=ec_url, nk_url=nk_url, gk_url=gk_url, jm_url=jm_url, hb_url=hb_url, ok_url=ok_url, tk_url=tk_url, sp_url=sp_url, spec_top=spec_top, kk_url=kk_url, kk_ago=kk_ago,
              noindex=not priced, pop_date=pop_date,
              root="../", groot="", top_n=top_n, full=False,
              # 各区分の総額の安い順（ページに出している上位 top_n 機種）
              ld=[breadcrumb_ld(base, [top, gcrumb])]
              + [itemlist_ld(base, gid, c["ranked"][:top_n], f"{c['label']}の{g['name']} トータルコスト上位")
                 for c in classes if c["ranked"]])
        if gd:  # 選び方のページ（価格のある機種が2機種以上の区分がないジャンルは作らない）
            gpath = f"{gid}/{GUIDE}"
            # 選び方の目安の区分（gd.top）の、本体価格と電気代の図へ
            write(gpath, "guide.html", **gctx, root="../", groot="", spec_top=spec_top, kk_url=kk_url, kk_ago=kk_ago, ko_url=ko_url, hs_url=hs_url, sz_url=sz_url, sb_url=sb_url, ys_url=ys_url, ec_url=ec_url, nk_url=nk_url, gk_url=gk_url, jm_url=jm_url, hb_url=hb_url, ok_url=ok_url, tk_url=tk_url, sp_url=sp_url,
                  sc_url=f"{SCATTER}#{gid}/{gd['top']['c']['id']}" if gd["top"]["c"]["id"] in sc_cls else None,
                  ld=[breadcrumb_ld(base, [top, gcrumb, (f"{g['name']}の選び方", gpath)])])
        hr_by_c = {}
        if gid == "aircon":
            for r in (eakon_data([(g, classes)]) or {}).get("rows", []):
                hr_by_c[r["c"]["id"]] = {"t": f"冷房1時間 約{r['cool']['h']:.1f}円・暖房1時間 約{r['heat']['h']:.1f}円",
                                         "n": f"1時間は冷房{EAKON_COOL_DAYS}日・暖房{EAKON_HEAT_DAYS}日、1日{EAKON_HOURS}時間の平均"}
        elif gid == "tv":
            for r in (tere_data([(g, classes)]) or {}).get("rows", []):
                hr_by_c[r["c"]["id"]] = {"t": f"1時間 約{r['md']['h']:.1f}円",
                                         "n": f"1時間は年間を1日{TERE_HOURS / 365:.1f}時間の視聴で割った目安"}
        for i, c in enumerate(classes):
            cpath = f"{gid}/class/{c['id']}.html"
            ld = [breadcrumb_ld(base, [top, gcrumb, (c["label"], cpath)])]
            if c["ranked"]:
                ld.append(itemlist_ld(base, gid, c["ranked"], f"{c['label']}の{g['name']} 総額ランキング"))
            if c["ranked"]:
                priced_cls.add(f"{gid}/{c['id']}")
            # となりの区分（genre.json の classes の並び順で前後）へのリンク。価格のある機種がない区分は飛ばす（空のページに案内しない）
            prev_c, next_c = priced_neighbors(classes, i)
            # 区分ページの再計算に要るのはこの区分の機種だけ（ページを軽くするため。となりの区分の分も残す）
            near_ids = {x["id"] for x in (c, prev_c, next_c) if x}
            # 区分ページの下部の「メーカー別」（この区分に価格のある機種があるメーカーのページの、この区分の見出しへ）
            c_makers = sorted(((x, len(xs)) for x in makers for cc, xs in x["classes"] if cc is c), key=lambda t: -t[1])
            # その下の「シリーズ別」（この区分に機種があるシリーズのページの、この区分の見出しへ）
            c_series = sorted(((x, len(xs)) for x in series for cc, xs in x["classes"] if cc is c), key=lambda t: -t[1])
            # 幅で選ぶページのうち、この区分の機種があるもの（区分ページの「解説・データ」から）
            c_habas = [(h, len(xs)) for h in habas for cc, xs in h["classes"] if cc is c]
            c_okus = [(h, len(xs)) for h in okus for cc, xs in h["classes"] if cc is c]
            c_takas = [(h, len(xs)) for h in takas for cc, xs in h["classes"] if cc is c]
            # 仕様で選ぶページのうち、この区分の機種が2つ以上あるもの
            c_specs = [(h, len(xs)) for h in specs_p for cc, xs in h["classes"] if cc is c and len(xs) > 1 and not h.get("maker") and not spec_superseded(h, c["id"], specs_p)]
            # この区分の型番の違いのページ（総額の順位の高い組から CHIGAI_CLASS_N まで）
            c_chigai = [pr for pr in chigai if pr["c"] is c][:CHIGAI_CLASS_N]
            # この区分の機種を含む型番のシリーズのページ（この区分での総額の順位の高い機種のシリーズから LINE_CLASS_N まで）
            c_lines = ranked_lines(c["ranked"])[:LINE_CLASS_N]
            # エアコン・テレビの区分の1時間の電気代（エアコン・テレビの1時間の電気代のページと同じ求め方の中央値。答えの1行と description に）
            c_hr = hr_by_c.get(c["id"])
            write(cpath, "class.html", **gctx, c=c, classes=[c],
                  # 人数別の家電4点のページ（一人暮らし・二人暮らし・4人家族）のうち、この区分を使うもの
                  c_sets=[(base_ctx[sp["key"]], sp["name"]) for sp in SET_PAGES if base_ctx.get(sp["key"]) and (g.id, c["id"]) in sp["pairs"]],
                  c_hr=c_hr, c_makers=c_makers, c_vs=[v for v in vs_links if c["id"] in v["cls"]], c_series=c_series, c_habas=c_habas, c_okus=c_okus, c_takas=c_takas, c_specs=c_specs, c_chigai=c_chigai, c_lines=c_lines, ec_url=ec_url, nk_url=nk_url,
                  # 1ヶ月の電気代のページのこの区分の行（description の月額と、ページへのリンクに使う）
                  gk_url=gk_url, gk_row=next((r for r in gk_g["rows"] if r["c"] is c), None) if gk_g else None,
                  # 本体価格の相場のページのこの区分の行（中央値をリンクの文に添える）
                  sb_url=sb_url, sb_row=next((r for r in sb_g["rows"] if r["c"] is c), None) if sb_g else None,
                  # 使用年数の目安のページのこの区分の行（目安の年数分の費用をリンクの文に添える）
                  jm_url=jm_url, jm_row=next((r for r in jm_g["rows"] if r["c"] is c), None) if jm_g else None,
                  # 買い替えのページのこの区分の行（数年前の機種との年間電気代の差をリンクの文に添える）
                  kk_url=kk_url, kk_ago=kk_ago, kk_row=next((r for r in kk_g["rows"] if r["c"] is c), None) if kk_g else None,
                  sc_url=f"{SCATTER}#{gid}/{c['id']}" if c["id"] in sc_cls else None,
                  js_data=json.dumps([r for r in js_rows if r["c"] in near_ids]),
                  pop_date=pop_date, prev_c=prev_c, next_c=next_c, filters=page_filters(g, c["ranked"]), place=page_place(g, c["ranked"]),
                  sizes=page_sizes(c["ranked"], c, g), root="../../", groot="../", top_n=10**6, full=True, ld=ld)
        # メーカー比較（<ジャンル>/maker/index.html）：メーカー別のページの一覧。総額の上位10位に入る機種の数と、いちばん上位の機種
        mkcrumb = (f"{g['name']}のメーカー比較", f"{gid}/maker/index.html")
        mk_rows = maker_summary(makers)
        if makers:
            write(f"{gid}/maker/index.html", "makers.html", **gctx, mk_rows=mk_rows, series=series, vs=vs_pairs(mk_rows), top_rank=MAKER_TOP_RANK, min_n=MAKER_MIN,
                  n_all=len({maker_key(m["maker"]) for c in classes for m in c["ranked"]}),
                  root="../../", groot="../",
                  ld=[breadcrumb_ld(base, [top, gcrumb, mkcrumb]),
                      {"@context": "https://schema.org", "@type": "ItemList", "name": mkcrumb[0],
                       "numberOfItems": len(mk_rows),
                       "itemListElement": [{"@type": "ListItem", "position": i, "name": r["mk"]["name"],
                                            "url": page_url(base, f"{gid}/maker/{r['mk']['slug']}.html")}
                                           for i, r in enumerate(mk_rows, 1)]}])
        # メーカーどうしの比較（<ジャンル>/maker/<A>-vs-<B>.html）。メーカー比較の上位 VS_MAKERS 社の組だけ
        vs = vs_pairs(mk_rows)
        for r in mk_rows:
            r["mk"]["vs"] = [(p, p["b"]["mk"] if p["a"] is r else p["a"]["mk"]) for p in vs if r in (p["a"], p["b"])]
        for p in vs:
            vpath = f"{gid}/maker/{p['id']}.html"
            vname = f"{p['a']['mk']['name']}と{p['b']['mk']['name']}の{g['name']}の比較"
            write(vpath, "maker_vs.html", **gctx, glinks=gl_all, p=p, vs=vs, top_rank=MAKER_TOP_RANK, root="../../", groot="../",
                  ld=[breadcrumb_ld(base, [top, gcrumb, mkcrumb, (vname, vpath)])])
            urls.append(vpath)
            lastmod[vpath] = p["date"]
        if vs:
            print(f"  メーカーどうしの比較のページ {len(vs)}")
        # メーカー×区分のページ（<ジャンル>/maker/<メーカー>-<区分>.html。genre.json の maker_class_min）
        n_mc = 0
        for x in makers:
            for c, xs in x["classes"]:
                fn = x["mc"].get(c["id"])
                if not fn:
                    continue
                mcpath = f"{gid}/maker/{fn}"
                # 同じ区分のほかのメーカー（ページがあればそこへ、なければメーカー別のページの #区分）と、同じメーカーのほかの区分
                o_mk = sorted(((o, len(oxs), o["mc"].get(c["id"]) or f"{o['slug']}.html#{c['id']}")
                               for o in makers if o is not x for cc, oxs in o["classes"] if cc is c), key=lambda t: -t[1])
                # 区分の名前。LED電球のように label が長く where（口金）と short のある区分は「E26 60W形相当」に
                def cname(cc):
                    return f"{cc['where']['value']} {cc['short']}" if cc.get("short") and (cc.get("where") or {}).get("value") else cc["label"]
                o_cls = [(cc, len(cxs), x["mc"].get(cc["id"]) or f"{x['slug']}.html#{cc['id']}", cname(cc)) for cc, cxs in x["classes"]]
                cl = cname(c)
                mcname = f"{x['name']}の{cl}の{g['name']}"
                mc_same = f"{gid}/maker/{x['slug']}.html" if len(x["classes"]) == 1 else mcpath  # メーカーの機種がこの区分だけ＝メーカー別のページと同じ
                write(mcpath, "maker_class.html", **gctx, canonical=mc_same, glinks=gl_sub, mk=x, c=c, cl=cl, xs=xs, o_mk=o_mk, o_cls=o_cls, mc_lines=ranked_lines(xs), root="../../", groot="../",
                      ld=[breadcrumb_ld(base, [top, gcrumb, mkcrumb, (f"{x['name']}の{g['name']}", f"{gid}/maker/{x['slug']}.html"),
                                               (mcname, mcpath)]),
                          itemlist_ld(base, gid, xs[:MAKER_TOP_N], f"{mcname} 総額の安い順")])
                if mc_same == mcpath:
                    urls.append(mcpath)
                    lastmod[mcpath] = max(m["changed"] for m in xs)
                n_mc += 1
        if n_mc:
            print(f"  メーカー×{g['class_name']}のページ {n_mc}")
        for r in mk_rows:
            mk = r["mk"]
            mkpath = f"{gid}/maker/{mk['slug']}.html"
            # 書くのはジャンルのループのあと（ジャンルをまたいだメーカーのページがあるかが決まってから）
            mk_pages.append((mkpath, gctx, mk, [top, gcrumb, mkcrumb, (f"{mk['name']}の{g['name']}", mkpath)]))
            brands.setdefault(mk["slug"], []).append({"g": g, "mk": mk, "top": r["top"], "best": r["best"],
                                                      "years": gctx["years"], "cw": gctx["cw"], "gas": en["gas"],
                                                      "date": max(m["latest"]["date"] for _, xs in mk["classes"] for m in xs)})
        # シリーズ別のページ（<ジャンル>/series/<id>.html）。パンくずはメーカー比較 › メーカー（ページがあるとき） › シリーズ
        mk_slugs_ = {x["slug"] for x in makers}
        for s in series:
            spath = f"{gid}/series/{s['id']}.html"
            mkc = [(f"{s['maker']}の{g['name']}", f"{gid}/maker/{s['mslug']}.html")] if s["mslug"] in mk_slugs_ else []
            crumbs = [top, gcrumb] + ([mkcrumb] if makers else []) + mkc + [(f"{s['name']}（{s['maker']}の{g['name']}）", spath)]
            write(spath, "series.html", **gctx, canonical=s["same"] or True, glinks=gl_sub, s=s, mk_page=bool(mkc), top_n=MAKER_TOP_N, root="../../", groot="../",
                  ld=[breadcrumb_ld(base, crumbs)]
                  + [itemlist_ld(base, gid, xs[:MAKER_TOP_N], f"{s['name']}の{c['label']} 総額の安い順") for c, xs in s["classes"]])
            if not s["same"]:
                urls.append(spath)
                lastmod[spath] = max(m["changed"] for _, xs in s["classes"] for m in xs)
        # 型番のシリーズのページ（<ジャンル>/line/<id>.html）。パンくずはメーカー比較 › メーカー › シリーズ別（あるとき） › 型番のシリーズ
        # 区分ごとの価格のある機種の数（m["cls"] は genre.json の区分で ranked を持たないため）
        ccount = {c["id"]: len(c["ranked"]) for c in classes}
        for ln in lines:
            lpath = f"{gid}/line/{ln['slug']}.html"
            mkc = [(f"{ln['maker']}の{g['name']}", f"{gid}/maker/{ln['mslug']}.html")] if ln["mslug"] in mk_slugs_ else []
            sc = [(ln["ser"]["name"], f"{gid}/series/{ln['ser']['id']}.html")] if ln["ser"] else []
            crumbs = [top, gcrumb] + ([mkcrumb] if makers else []) + mkc + sc + [(ln["name"], lpath)]
            sib = [x for x in lines if x is not ln and x["mslug"] == ln["mslug"]]
            write(lpath, "line.html", **gctx, glinks=gl_sub, ln=ln, mk_page=bool(mkc), sib=sib, ccount=ccount, root="../../", groot="../",
                  ld=[breadcrumb_ld(base, crumbs), itemlist_ld(base, gid, ln["xs"], f"{ln['name']} {ln['dim']}別の総額")])
            urls.append(lpath)
            lastmod[lpath] = ln["date"]
        if lines:
            print(f"  型番のシリーズのページ {len(lines)}")
        # 機種ページの下部から、ジャンル別のページ（電気代が安い機種・予算・型落ち・省エネの星）のこの区分へ（区分の見出しがあるページだけ #区分）
        g_links = {"eco": {r["c"]["id"] for r in ec_g["rows"]} if ec_g else set(),
                   "ys": {r["c"]["id"] for r in ys_g["rows"]} if ys_g else set(),
                   "hs": {r["c"]["id"] for r in hs_g["rows"]} if hs_url else set(),
                   "sb": {r["c"]["id"] for r in sb_g["rows"]} if sb_url else set(),
                   "sz": {r["c"]["id"] for rows in sz_g["tables"] for r in rows} if sz_url else set(),
                   # まとめ先の全体のページ（GEKKAN_SAME）は下の q で同じページへリンクするので、ここでは出さない
                   "gk": {r["c"]["id"] for r in gk_g["rows"]} if gk_url == GEKKAN else set(),
                   "jm": {r["c"]["id"] for r in jm_g["rows"]} if jm_url else set(),
                   "ec_url": ec_url, "ys_url": ys_url, "ko_url": ko_url, "hs_url": hs_url, "sb_url": sb_url, "sz_url": sz_url,
                   "gk_url": gk_url, "jm_url": jm_url, "cost": en["cost"],
                   "ec_cw": ec_g["cw"] if ec_g else None,
                   # 「電気代は1時間・1か月・1回いくら？」のページ（このジャンルだけのページ → 1回の電気代 → 家電の1か月の電気代の順に1つ）。
                   # 検索の多い問いに答えるページなのに被リンクが7〜20だったため、機種ページの下部から（2026-12-24）
                   "q": next((x for pre in (*MODEL_Q_PAGES, f"{IKKAI}#", f"{KADEN_MONTH}#")
                              for x in (*gctx["kx"], *kl) if x[0] == pre or (pre.endswith("#") and x[0].startswith(pre))), None),
                   "s": next(((base_ctx[k], t) for k, i, t in GENRE_EXPLAIN
                              if i == gid and k in MODEL_SIZE_KEYS and base_ctx.get(k)), None),
                   "t": [(base_ctx[k], t) for k in MODEL_TOPIC_KEYS.get(gid, ()) for k2, i, t in GENRE_EXPLAIN
                         if k2 == k and i == gid and base_ctx.get(k)],
                   # 区分ごとの家電4点のページ（一人暮らし・二人暮らし・4人家族。区分ページと同じ組）。被リンクが7〜8だった（2026-12-24）
                   "sets": {c["id"]: [(base_ctx[sp["key"]], sp["name"]) for sp in SET_PAGES
                                      if base_ctx.get(sp["key"]) and (gid, c["id"]) in sp["pairs"]] for c in classes}}
        # 機種ページ：保存した単価・年数で総額・順位を計算し直すためのデータ（同じ区分の価格のある全機種の本体価格と電力量）
        kalt = g.get("kwh_alt")

        def cost_key(x):
            k = [x["latest"]["price"], x["annual_kwh"]] + ([x["kwh_per_use"], x["water_per_use"]] if usage else [])
            if kalt and not usage:  # 5番目＝もう1つの電力量（エアコンの「冷房だけ」。genre.json の kwh_alt）
                k += [None, None, x.get(kalt["key"])]
            return [int(v) if isinstance(v, float) and v.is_integer() else v for v in k]
        cls_keys = {c["id"]: [cost_key(x) for x in c["ranked"]] for c in classes}
        mdef = {"g": gid, "rate": gctx["rate"], "rk": en["key"], "rmax": en["rmax"], "cw": en["cost"],
                "years": gctx["years"], "ymax": g.get("max_years") or 20,
                **({"ka": kalt["key"]} if kalt and not usage else {}),
                **({"uses": usage["default_uses"], "water": usage.get("default_water_yen_per_m3")} if usage else {})}

        # 機種ページの「ほかの機種と比べる」用：区分ごとの機種名と計算用の値（総額の安い順）。機種ページが必要になったときに読み込む
        for c in classes:
            if c["ranked"]:
                mks = sorted({x["maker"] for x in c["ranked"]})
                p = out / gid / "class" / f"{c['id']}.json"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps({"mk": mks, "m": [[x["slug"], mks.index(x["maker"]), x["model"]] + cost_key(x)
                                                          for x in c["ranked"]],
                                         **spec_rows(g["specs"], c["ranked"])},
                                        ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

        def model_js(m):
            if not m["rank"]:
                # 価格のない機種：入力した単価・年数で、年間の費用と「いま買える同じ区分の機種」を計算し直す（recalc.js の noPrice）
                if not (m.get("alt") and m["cls"]):
                    return None
                return json.dumps({**mdef, "np": 1, "me": m["slug"],
                                   "m": {**{x["slug"]: cost_key(x) for x in m["alt"]}, m["slug"]: cost_key({**m, "latest": {"price": 0}})},
                                   "cls": cls_keys[m["cls"]["id"]],
                                   **({"dry": m[usage["dry_field"]]} if usage and usage.get("dry_field") and m.get(usage["dry_field"]) else {})},
                                  separators=(",", ":"))
            xs = list(m["near"]) + ([m["vs"]["base"]] if m["vs"] else []) + (m["same"]["rows"] if m["same"] else []) + [m["best1"]] \
                + (m["dom"]["rows"] if m.get("dom") else [])
            return json.dumps({**mdef, "me": m["slug"], "c": m["cls"]["id"], "base": m["vs"]["base"]["slug"] if m["vs"] else None,
                               "m": {x["slug"]: cost_key(x) for x in xs + [m]}, "cls": cls_keys[m["cls"]["id"]],
                               **({"dry": m[usage["dry_field"]]} if usage and usage.get("dry_field") and m.get(usage["dry_field"]) else {})},
                              separators=(",", ":"))

        for m in models:
            mpath = f"{gid}/models/{m['slug']}.html"
            crumbs = [top, gcrumb] + ([(m["cls"]["label"], f"{gid}/class/{m['cls']['id']}.html")] if m["cls"] else []) \
                + [(m["model"], mpath)]
            ld = [breadcrumb_ld(base, crumbs)]
            if m["latest"]:
                ld.append(product_ld(base, gid, m))
            # 書くのはジャンルのループのあと（ジャンルをまたいだメーカーのページがあるかが決まってから）
            mdl_pages.append((mpath, m, dict(**gctx, m=m, mjs=model_js(m), chart=price_chart_svg(m["history"]),
                                             g_links=g_links, nk_url=nk_url, root="../../", groot="../", ld=ld,
                                             mt=(g_links["t"][zlib.crc32(m["slug"].encode()) % len(g_links["t"])]
                                                 if g_links["t"] else None))))
        # 価格が取れている機種のうち、sitemap_models の機種だけをサイトマップに載せる（価格なしのページはnoindex）
        sm_models = sitemap_models(gid, classes, pop)
        urls += ([f"{gid}/"] if priced else []) + ([f"{gid}/{GUIDE}"] if gd else []) \
            + [f"{gid}/class/{c['id']}.html" for c in classes if c["ranked"]] \
            + [f"{gid}/models/{m['slug']}.html" for m in models if m["latest"] and m["slug"] in sm_models]
        urls += ([f"{gid}/maker/"] if makers else []) + [f"{gid}/maker/{mk['slug']}.html" for mk in makers]
        if makers:
            lastmod[f"{gid}/maker/"] = max(m["changed"] for mk in makers for _, xs in mk["classes"] for m in xs)
        for mk in makers:
            lastmod[f"{gid}/maker/{mk['slug']}.html"] = max(m["changed"] for _, xs in mk["classes"] for m in xs)
        # サイトマップの lastmod：機種＝今の最安値になった日（price_since）、区分・ジャンル＝その中の最大
        for m in models:
            if m["latest"]:
                lastmod[f"{gid}/models/{m['slug']}.html"] = m["changed"]
        for c in classes:
            if c["ranked"]:
                lastmod[f"{gid}/class/{c['id']}.html"] = max(m["changed"] for m in c["ranked"])
        gdates = [m["changed"] for m in models if m["latest"]]
        if gdates:
            lastmod[f"{gid}/"] = lastmod[f"{gid}/{GUIDE}"] = max(gdates)
        tops = [(c, c["ranked"][0]) for c in classes if c["ranked"]]
        # トップページでは1つの区分の1位だけを見せ、ほかは折りたたむ。見せるのは人気順の上位10機種に
        # いちばん多く入っている区分（人気順がなければ、価格のある機種がいちばん多い区分）
        pop_cls = [m["cls"]["id"] for m in (pop["items"][:10] if pop else [])]
        main_c = max(tops, key=lambda t: (pop_cls.count(t[0]["id"]), len(t[0]["ranked"])), default=None)
        summary.append({"g": g, "count": len(models), "priced": priced, "tops": tops, "gd": gd, "cw": gctx["cw"],
                        "main": main_c, "rest": [t for t in tops if t is not main_c], "mk": bool(makers),
                        "gk": gekkan_ids.get(gid) if gk_url else None, "sb": sb_url, "ecost": en["cost"]})
        home_drops += [(g, m) for m in drops]
        print(f"[{gid}] {len(models)} 機種（価格あり {priced}）")

    # ジャンルをまたいだメーカーのページ（maker/<名前>.html）：メーカー別のページが BRAND_MIN ジャンル以上あるメーカーだけ
    bl = []
    for slug, xs in brands.items():
        if len(xs) < BRAND_MIN:
            continue
        xs.sort(key=lambda x: (-x["top"], -x["mk"]["n"]))
        bl.append({"slug": slug, "name": max(xs, key=lambda x: x["mk"]["n"])["mk"]["name"], "items": xs,
                   # title・description に出す家電の名前は、メニューと同じジャンルの順（冷蔵庫・エアコン…）
                   "gnames": [gg["name"] for gg in genres if any(x["g"] is gg for x in xs)],
                   "n": sum(x["mk"]["n"] for x in xs), "top": sum(x["top"] for x in xs),
                   "gas": any(x["gas"] for x in xs), "date": max(x["date"] for x in xs)})
    bl.sort(key=lambda b: (-len(b["items"]), -b["top"], -b["n"], b["name"]))
    base_ctx["brands"] = bl
    bmap = {b["slug"]: b for b in bl}
    # 今の家電の型番の一覧（data/kata.json）。機種ページの「今の○○から買い替えると」の型番の欄が、そのジャンルの分（<ジャンル>/kata.json）だけを読む
    kt = kata_data(per_genre, json.loads((ROOT / "data" / "kata.json").read_text(encoding="utf-8"))) if base_ctx.get("kata") else ([], [])
    kata_src = {}
    for x in kt[1]:
        kb = json.dumps({"c": x["c"], "mk": x["mk"], "m": x["m"]}, ensure_ascii=False, separators=(",", ":")).encode()
        (out / x["id"]).mkdir(parents=True, exist_ok=True)
        (out / x["id"] / KATA_JSON).write_bytes(kb)
        kata_src[x["id"]] = (f"{KATA_JSON}?v={hashlib.sha1(kb).hexdigest()[:8]}", len(x["m"]))
    for mpath, m, kw in mdl_pages:
        write(mpath, "model.html", **kw, brand=bmap.get(maker_slug(m["maker"])), kata_src=kata_src.get(kw["g"].id))
    for mkpath, gctx_, mk, crumbs in mk_pages:
        g_ = gctx_["g"]
        write(mkpath, "maker.html", **gctx_, glinks=[(u, t) for u, t in gl_by_g.get(g_.id, []) if u != GUIDE], mk=mk, top_n=MAKER_TOP_N, chigai_n=CHIGAI_MAKER_N, root="../../", groot="../", brand=bmap.get(mk["slug"]),
              ld=[breadcrumb_ld(base, crumbs)]
              + [itemlist_ld(base, g_.id, xs[:MAKER_TOP_N], f"{mk['name']}の{c['label']}の{g_['name']} 総額の安い順")
                 for c, xs in mk["classes"]])
    if bl:
        bcrumb = ("メーカー別", "maker/index.html")
        write("maker/index.html", "brands.html", root="../", bl=bl, top_rank=MAKER_TOP_RANK, brand_min=BRAND_MIN,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), bcrumb]),
                  {"@context": "https://schema.org", "@type": "ItemList", "name": "家電メーカー別の電気代比較",
                   "numberOfItems": len(bl),
                   "itemListElement": [{"@type": "ListItem", "position": i, "name": b["name"],
                                        "url": page_url(base, f"maker/{b['slug']}.html")} for i, b in enumerate(bl, 1)]}])
        urls.append("maker/")
        lastmod["maker/"] = max(b["date"] for b in bl)
        for b in bl:
            bpath = f"maker/{b['slug']}.html"
            write(bpath, "brand.html", root="../", b=b, top_rank=MAKER_TOP_RANK,
                  ld=[breadcrumb_ld(base, [("トップ", "index.html"), bcrumb, (f"{b['name']}の家電", bpath)])])
            urls.append(bpath)
            lastmod[bpath] = b["date"]

    # 電気代がかかる家電ランキング（data/cost_ranking.json は scripts/make_cost_ranking.py で作る）
    cr_path = ROOT / "data" / "cost_ranking.json"
    has_cr = cr_path.exists()
    cats = None
    years_of = {g.id: g["default_years"] for g in genres}
    if has_cr:
        cr = json.loads(cr_path.read_text(encoding="utf-8"))
        cats = cr["categories"]
        y, mo, d = cr["since"].split("-")
        write(COST_RANKING, "cost_ranking.html", root="", cats=cats, gekkan_ids=gekkan_ids, rate=DEFAULT_RATE, years_of=years_of,
              total=sum(c["n"] for c in cats), max_median=max(c["median"] for c in cats), max_p90=max(c["p90"] for c in cats),
              since_jp=f"{int(y)}年{int(mo)}月", downloaded=max(c["downloaded"] for c in cats if c["downloaded"]),
              n_listed=sum(c["n"] for c in cats if c.get("source") != "models"),
              genre_ids={g.id for g in genres},
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("電気代がかかる家電ランキング", COST_RANKING)])])
        urls.append(COST_RANKING)
    # 暖房の燃料代くらべ（data/heating.json は scripts/make_heating.py で作る）
    hp = ROOT / "data" / "heating.json"
    if hp.exists():
        hd = json.loads(hp.read_text(encoding="utf-8"))
        rank, bands = heating_tables(hd)
        js = json.dumps({"aircon": hd["aircon"], "oil": hd["oil"], "gas": hd["gas"], "heat_value": hd["heat_value"],
                         "bands": HEAT_BANDS, "kinds": [{"id": k["id"]} for k in HEAT_KINDS]},
                        ensure_ascii=False, separators=(",", ":"))
        write(HEATING, "heating.html", root="", hd=hd, rank=rank, bands=bands, kinds=HEAT_KINDS,
              hours=8, days=30, js_heating=js.replace("</", "<\\/"),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("暖房の燃料代くらべ", HEATING)])])
        urls.append(HEATING)
    # 本体が安いのにトータルで高くつく理由（解説。数字はすべてこのサイトのデータから）
    # 電気代の解説なので、ガス代で計算するジャンル（energy のあるもの）は入れない
    rv = reversal_data([t for t in per_genre if not energy_of(t[0])["gas"]], cats)
    rf = rate_flip_data([t for t in per_genre if not energy_of(t[0])["gas"]])
    write(REVERSAL, "reversal.html", root="", rv=rv, rf=rf, rate=DEFAULT_RATE,
          ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("トータルコストが逆転する理由", REVERSAL)])])
    urls.append(REVERSAL)
    # 買い替えると電気代はいくら変わるか（data/kaikae.json は scripts/make_kaikae.py で作る）
    kp = ROOT / "data" / "kaikae.json"
    if kp.exists():
        kk = kaikae_data(json.loads(kp.read_text(encoding="utf-8")), DEFAULT_RATE, years_of)
        sw_all = json.dumps(swap_data(per_genre), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        write(KAIKAE, "kaikae.html", root="", kk=kk, rate=DEFAULT_RATE, genre_ids={g.id for g in genres},
              js_swap=sw_all, shop=tool_shops({"js": sw_all}, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("買い替えると電気代はいくら変わるか", KAIKAE)])])
        urls.append(KAIKAE)
    # 今の家電の電気代を型番で調べる（data/kata.json は scripts/make_kata.py で作る）
    if kt[0]:
        kj_ = json.dumps(kt[1], ensure_ascii=False, separators=(",", ":")).encode()
        (out / KATA_JSON).write_bytes(kj_)
        sw_all = json.dumps(swap_data(per_genre), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        write(KATA, "kata.html", root="", kt=kt[0], rate=DEFAULT_RATE, kata_json=KATA_JSON, kata_v=hashlib.sha1(kj_).hexdigest()[:8],
              js_swap=sw_all, shop=tool_shops({"js": sw_all}, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("今の家電の電気代を型番で調べる", KATA)])])
        urls.append(KATA)
        lastmod[KATA] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["kata"] = None
    # 一人暮らしの家電4点の総額（価格のある区分が2ジャンル以上そろうときだけ）
    # 人数別（一人暮らし・二人暮らし・4人家族）の家電4点の総額（価格のある区分が2ジャンル以上そろうときだけ）
    sets = [(sp, set_data(per_genre, sp["pairs"])) for sp in SET_PAGES]
    made = [sp for sp, hs in sets if hs]
    for sp, hs in sets:
        if not hs:
            base_ctx[sp["key"]] = None
            continue
        write(sp["file"], "hitori.html", root="", hs=hs, sp=sp, others=[o for o in made if o is not sp], rate=DEFAULT_RATE,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), (f"{sp['name']}の家電4点の総額", sp["file"])])])
        urls.append(sp["file"])
        lastmod[sp["file"]] = max(lastmod.values(), default=today.isoformat())
    # 家じゅうの電気代（電気のジャンルが2つ以上あるときだけ）
    ue = early["uchi"]
    if ue:
        write(UCHI, "uchi.html", root="", ue=ue, rate=DEFAULT_RATE, ksrc=kata_src, shop=tool_shops(ue, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("家じゅうの電気代", UCHI)])])
        urls.append(UCHI)
        lastmod[UCHI] = max(lastmod.values(), default=today.isoformat())
    # 本体価格と年間の費用の図（価格のある機種が SCATTER_MIN 以上の区分があるときだけ）
    sc = scatter_data(per_genre)
    if sc:
        write(SCATTER, "scatter.html", root="", sc=sc,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("本体価格と電気代の図", SCATTER)])])
        urls.append(SCATTER)
        lastmod[SCATTER] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["scatter"] = None
    # 使用年数の目安と、その間の電気代（価格のある区分が2ジャンル以上あるときだけ）
    ny = nensu_data(per_genre)
    if ny:
        write(NENSU, "nensu.html", root="", ny=ny, rate=DEFAULT_RATE, jumyou_ids=jumyou_ids, jumyou=JUMYOU,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("使用年数と電気代", NENSU)])])
        urls.append(NENSU)
        lastmod[NENSU] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["nensu"] = None
    # 電気代が最も安い機種と総額1位の差（価格のある区分が2ジャンル以上あるときだけ）
    ec = eco_data(per_genre)
    if ec:
        write(ECO, "eco.html", root="", ec=ec, rate=DEFAULT_RATE,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("電気代が安い機種", ECO)])])
        urls.append(ECO)
        lastmod[ECO] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["eco"] = None
    # 予算別の総額1位（価格のある区分が2ジャンル以上あるときだけ）
    ys = yosan_data(per_genre)
    if ys:
        write(YOSAN, "yosan.html", root="", ys=ys, rate=DEFAULT_RATE,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("予算別の総額1位", YOSAN)])])
        urls.append(YOSAN)
        lastmod[YOSAN] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["yosan"] = None
    # 型落ちと新しい機種の総額くらべ（掲載日のあるジャンルが2つ以上あるときだけ）
    ko = kataochi_data(per_genre)
    if ko:
        write(KATAOCHI, "kataochi.html", root="", ko=ko, rate=DEFAULT_RATE,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("型落ちと新しい機種", KATAOCHI)])])
        urls.append(KATAOCHI)
        lastmod[KATAOCHI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["kataochi"] = None
    # 値下がりした機種（2ジャンル以上で値下がりがあるときだけ。毎日変わるので lastmod は全体の最新の日付）
    ns = nesagari_data(home_drops)
    if ns:
        write(NESAGARI, "nesagari.html", root="", ns=ns, ntop=NESAGARI_TOP,
              drop_days=DROP_DAYS, drop_min_rate=DROP_MIN_RATE, drop_min_yen=DROP_MIN_YEN,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("値下がりした家電", NESAGARI)])])
        urls.append(NESAGARI)
        lastmod[NESAGARI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["nesagari"] = None
    # 人気の機種と総額の順位（人気の機種がある区分が2つ以上あるときだけ。人気順は毎日変わる）
    nk = ninki_data(per_genre, pop_dates)
    if nk:
        write(NINKI, "ninki.html", root="", nk=nk, ntop=NESAGARI_TOP, nn=NINKI_N,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("人気の機種と総額", NINKI)])])
        urls.append(NINKI)
        lastmod[NINKI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["ninki"] = None
    # 省エネの星と総額（星のデータのあるジャンルが2つ以上あるときだけ）
    hs_ = hoshi_data(per_genre)
    if hs_:
        write(HOSHI, "hoshi.html", root="", hs=hs_, rate=DEFAULT_RATE, hoshi_g=HOSHI_G,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("省エネの星と総額", HOSHI)])])
        urls.append(HOSHI)
        lastmod[HOSHI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["hoshi"] = None
    # サイズと総額（大きさの順に並ぶ区分の組が2つ以上あるときだけ）
    sz = saizu_data(per_genre)
    if sz:
        write(SAIZU, "saizu.html", root="", sz=sz, rate=DEFAULT_RATE, saizu_g=SAIZU_G,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("サイズと総額", SAIZU)])])
        urls.append(SAIZU)
        lastmod[SAIZU] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["saizu"] = None
    # 本体価格の相場（価格のある機種が SOUBA_MIN 以上の区分が2つ以上あるときだけ）
    sb = souba_data(per_genre)
    if sb:
        write(SOUBA, "souba.html", root="", sb=sb, rate=DEFAULT_RATE, smin=SOUBA_MIN, souba_g=SOUBA_G,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("本体価格の相場", SOUBA)])])
        urls.append(SOUBA)
        lastmod[SOUBA] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["souba"] = None
    # 区分ごとの総額の差（価格のある機種が HABA_MIN 以上の区分が2つ以上あるときだけ）
    hb = early["haba"]
    if hb:
        write(HABA, "haba.html", root="", hb=hb, rate=DEFAULT_RATE, hmin=HABA_MIN,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("選び方で変わる総額", HABA)])])
        urls.append(HABA)
        lastmod[HABA] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["haba"] = None
    # 使う年数別の総額1位（年数で1位が入れ替わる区分があるときだけ）
    nb = nenbetsu_data(per_genre)
    if nb:
        write(NENBETSU, "nenbetsu.html", root="", nb=nb, rate=DEFAULT_RATE,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("使う年数別の総額1位", NENBETSU)])])
        urls.append(NENBETSU)
        lastmod[NENBETSU] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["nenbetsu"] = None
    # 電気代の計算（W×時間はいつも出せるが、年間消費電力量の区分が2ジャンル以上あるときだけ作る）
    ks = keisan_data(per_genre)
    if ks:
        write(KEISAN, "keisan.html", root="", ks=ks, rate=DEFAULT_RATE,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("電気代の計算", KEISAN)])])
        urls.append(KEISAN)
        lastmod[KEISAN] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["keisan"] = None
    # エアコンの冷房と暖房の電気代（エアコンのジャンルがあり、内訳のある区分が2つ以上のときだけ）
    rb = reibou_data(per_genre)
    if rb:
        write(REIBOU, "reibou.html", root="", rb=rb, rate=DEFAULT_RATE,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("エアコンの冷房と暖房の電気代", REIBOU)])])
        urls.append(REIBOU)
        lastmod[REIBOU] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["reibou"] = None
    # エアコンの1時間・1か月の電気代
    ek = eakon_data(per_genre)
    if ek:
        write(EAKON, "eakon.html", root="", ek=ek,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("エアコンの1時間の電気代", EAKON)])])
        urls.append(EAKON)
        lastmod[EAKON] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["eakon"] = None
    # 冷蔵庫の1か月の電気代
    kkp = ROOT / "data" / "kaikae.json"
    rm = reizo_month_data(per_genre, json.loads(kkp.read_text(encoding="utf-8")) if kkp.exists() else None)
    if rm:
        write(REIZOUKO_MONTH, "reizo_month.html", root="", rm=rm,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("冷蔵庫の1か月の電気代", REIZOUKO_MONTH)])])
        urls.append(REIZOUKO_MONTH)
        lastmod[REIZOUKO_MONTH] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["reizo_month"] = None
    # テレビの1時間・1か月の電気代
    tr = tere_data(per_genre)
    if tr:
        write(TERE, "tere.html", root="", tr=tr,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("テレビの1時間の電気代", TERE)])])
        urls.append(TERE)
        lastmod[TERE] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["tere"] = None
    # 炊飯器の炊飯1回・保温1時間の電気代
    sh = suihan_data(per_genre)
    if sh:
        write(SUIHAN, "suihan.html", root="", sh=sh,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("炊飯器の電気代", SUIHAN)])])
        urls.append(SUIHAN)
        lastmod[SUIHAN] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["suihan"] = None
    # 電子レンジの1回の電気代
    rj = renji_data(per_genre)
    if rj:
        write(RENJI, "renji.html", root="", rj=rj,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("電子レンジの電気代", RENJI)])])
        urls.append(RENJI)
        lastmod[RENJI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["renji"] = None
    # ごはんの保温と電子レンジのあたため直し（炊飯器・電子レンジの両方の区分が足りるときだけ）
    ho = hoon_data(per_genre)
    if ho:
        write(HOON, "hoon.html", root="", ho=ho,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("ごはんの保温とレンジのあたため直し", HOON)])])
        urls.append(HOON)
        lastmod[HOON] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["hoon"] = None
    # 食洗機と手洗いの水道代・電気代（食洗機の点数のうち、手洗いの水量の公表がある点数の価格のある機種が足りるときだけ）
    ta = tearai_data(per_genre)
    if ta:
        write(TEARAI, "tearai.html", root="", ta=ta, shop=tool_shops(ta, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("食洗機と手洗い", TEARAI)])])
        urls.append(TEARAI)
        lastmod[TEARAI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["tearai"] = None
    # 節電の工夫で下がる電気代（東京都の家庭の省エネハンドブックの数値と、同じ大きさで電気代の安い機種に替えた場合）
    sd = setsuden_data(per_genre)
    if sd:
        write(SETSUDEN, "setsuden.html", root="", sd=sd,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("節電の工夫で下がる電気代", SETSUDEN)])])
        urls.append(SETSUDEN)
        lastmod[SETSUDEN] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["setsuden"] = None
    # 温水洗浄便座の電気代（貯湯式・瞬間式、節電機能）
    bz = benza_data(per_genre)
    if bz:
        write(BENZA, "benza.html", root="", bz=bz,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("温水洗浄便座の電気代", BENZA)])])
        urls.append(BENZA)
        lastmod[BENZA] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["benza"] = None
    # 白熱電球からLED電球に替えたときの電気代
    ld_ = led_data(per_genre)
    if ld_:
        write(LED, "led.html", root="", le=ld_,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("LED電球に替えると", LED)])])
        urls.append(LED)
        lastmod[LED] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["led"] = None
    # LED電球の寿命と費用
    lj = led_jumyou_data(per_genre)
    if lj:
        write(LED_JUMYOU, "led_jumyou.html", root="", lj=lj,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("LED電球の寿命と費用", LED_JUMYOU)])])
        urls.append(LED_JUMYOU)
        lastmod[LED_JUMYOU] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["jumyou_led"] = None
    # ガスコンロのガス代（都市ガスとLPガス）
    gu = gasu_data(per_genre)
    if gu:
        write(GASU, "gasu.html", root="", gu=gu,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("ガスコンロのガス代", GASU)])])
        urls.append(GASU)
        lastmod[GASU] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["gasu"] = None
    # 方式で変わる電気代（冷却方式・除湿方式）
    hs = houshiki_data(per_genre)
    if hs:
        write(HOUSHIKI, "houshiki.html", root="", hs=hs, names="・".join(x["g"]["name"] for x in hs),
              desc=method_desc(hs, f"冷却方式・有機ELと液晶・IHとマイコンなどの方式別に、電気代・本体価格・総額1位を比較（{today.isoformat()}時点）。"),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("方式で変わる電気代", HOUSHIKI)])])
        urls.append(HOUSHIKI)
        lastmod[HOUSHIKI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["houshiki"] = None
    # 機能で変わる電気代（自動製氷・解像度・温風乾燥など）
    kn = kinou_data(per_genre)
    if kn:
        write(KINOU, "kinou.html", root="", hs=kn, names="・".join(dict.fromkeys(x["g"]["name"] for x in kn)),
              desc=method_desc(kn, f"自動製氷・4Kと2K・圧力IH・温風乾燥・エコキュートのフルオートなどのあり・なしで、電気代・本体価格・総額1位を比較（{today.isoformat()}時点）。"),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("機能で変わる電気代", KINOU)])])
        urls.append(KINOU)
        lastmod[KINOU] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["kinou"] = None
    # ほかの家電の1か月の電気代
    km = kaden_month_data(per_genre)
    if km:
        write(KADEN_MONTH, "kaden_month.html", root="", km=km, names="・".join(x["g"]["name"] for x in km),
              shop=best_shops(km, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("家電の1か月の電気代", KADEN_MONTH)])])
        urls.append(KADEN_MONTH)
        lastmod[KADEN_MONTH] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["kaden_month"] = None
    # 1回あたりの電気代・水道代（回数で決まるジャンルがあるときだけ）
    ik = ikkai_data(per_genre)
    if ik:
        write(IKKAI, "ikkai.html", root="", ik=ik, names="・".join(x["g"]["name"] for x in ik), shop=best_shops(ik, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("1回あたりの電気代・水道代", IKKAI)])])
        urls.append(IKKAI)
        lastmod[IKKAI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["ikkai"] = None
    # ドラム式と縦型の洗濯機の電気代・水道代
    dm = doramu_data(per_genre)
    if dm:
        write(DORAMU, "doramu.html", root="", dm=dm,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("ドラム式と縦型の電気代・水道代", DORAMU)])])
        urls.append(DORAMU)
        lastmod[DORAMU] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["doramu"] = None
    # 効率（APF）で変わる電気代（エアコンの APF・エコキュートの年間給湯保温効率）
    ap = apf_data(per_genre)
    if ap:
        write(APF, "apf.html", root="", ap=ap, far=ECO_FAR,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("APFで変わる電気代", APF)])])
        urls.append(APF)
        lastmod[APF] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["apf"] = None
    # 寒い日（外気2℃）の暖房能力で選ぶエアコン
    tn = teion_data(per_genre)
    if tn:
        write(TEION, "teion.html", root="", tn=tn,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("寒い日の暖房能力", TEION)])])
        urls.append(TEION)
        lastmod[TEION] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["teion"] = None
    # 大きいほど電気代は安い？（冷蔵庫・冷凍庫の容量の幅ごとの電気代）
    oo = ookisa_data(per_genre)
    if oo:
        write(OOKISA, "ookisa.html", root="", oo=oo, omin=OOKISA_MIN,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("大きさと電気代", OOKISA)])])
        urls.append(OOKISA)
        lastmod[OOKISA] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["ookisa"] = None
    # 冷凍室の大きさと電気代（冷蔵庫の区分ごと、冷凍室の容量の幅別）
    rt = reitou_data(per_genre)
    if rt:
        write(REITOU, "reitou.html", root="", rt=rt,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("冷凍室の大きさと電気代", REITOU)])])
        urls.append(REITOU)
        lastmod[REITOU] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["reitou"] = None
    # 冷蔵庫＋冷凍庫の2台と、大きい冷蔵庫1台の総額
    ka = kaitashi_data(per_genre)
    if ka:
        write(KAITASHI, "kaitashi.html", root="", ka=ka,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("冷凍庫の買い足しと大きい冷蔵庫", KAITASHI)])])
        urls.append(KAITASHI)
        lastmod[KAITASHI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["kaitashi"] = None
    # 省エネ基準を満たす機種と満たさない機種（達成率100%以上・未満の区分ごとの電気代と総額1位）
    # 新しく出た機種（直近 SHIN_DAYS 日に掲載）の総額の順位
    sn = early["shin"]
    if sn:
        write(SHIN, "shin.html", root="", sn=sn,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("新しく出た機種の総額", SHIN)])])
        urls.append(SHIN)
        lastmod[SHIN] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["shin"] = None
    # 総額1位の入れ替わり（直近 IREKAWARI_DAYS 日の各日の総額1位）
    ik = early["irekawari"]
    if ik:
        write(IREKAWARI, "irekawari.html", root="", ik=ik,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("総額1位の入れ替わり", IREKAWARI)])])
        urls.append(IREKAWARI)
        lastmod[IREKAWARI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["irekawari"] = None
    # 機種を選んで比べる（価格のある機種が2つ以上の区分があるときだけ）
    kb = kurabe_data(per_genre)
    if kb:
        write(KURABE, "kurabe.html", root="", kb=kb,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("機種を選んで比べる", KURABE)])])
        urls.append(KURABE)
        lastmod[KURABE] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["kurabe"] = None
    # 店で見つけた価格で総額の順位（機種を選んで比べるページと同じ家電・区分のデータ）
    if kb:
        fv = hashlib.sha1(json.dumps(find, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()[:8]
        ex = kb["first"]["picks"][1]["m"]
        write(MISE, "mise.html", root="", kb=kb, find_v=fv, ex=ex, tops=MISE_TOPS,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("店で見つけた価格で総額の順位", MISE)])])
        urls.append(MISE)
        lastmod[MISE] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["mise"] = None
    # 置き場所の寸法で探す（place_filter のジャンルに大きさの分かる価格のある機種があるときだけ）
    sz = sunpou_data(per_genre)
    if sz:
        write(SUNPOU, "sunpou.html", root="", sz=sz, shop=tool_shops(sz, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("置き場所の寸法で探す", SUNPOU)])])
        urls.append(SUNPOU)
        lastmod[SUNPOU] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["sunpou"] = None
    # 視聴距離からテレビのサイズ（価格のある4Kのテレビがあるときだけ）
    tz = tv_size_data(per_genre)
    if tz:
        write(TV_SIZE, "tv_size.html", root="", tz=tz, shop=tool_shops(tz, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("視聴距離からテレビのサイズ", TV_SIZE)])])
        urls.append(TV_SIZE)
        lastmod[TV_SIZE] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["tv_size"] = None
    # 部屋の広さからエアコン（aircon の guide_table が読めて、価格のあるエアコンがあるときだけ）
    hy = heya_data(per_genre)
    if hy:
        write(HEYA, "heya.html", root="", hy=hy, shop=tool_shops(hy, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("部屋の広さからエアコン", HEYA)])])
        urls.append(HEYA)
        lastmod[HEYA] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["heya"] = None
    # 人数から冷蔵庫の容量（reizouko の guide_table の計算式が読めて、価格のある冷蔵庫があるときだけ）
    nz = ninzu_data(per_genre)
    if nz:
        write(NINZU, "ninzu.html", root="", nz=nz, shop=tool_shops(nz, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("人数から冷蔵庫の容量", NINZU)])])
        urls.append(NINZU)
        lastmod[NINZU] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["ninzu"] = None
    # 人数から洗濯機の容量（washer の guide_table の目安が読めて、価格のある洗濯機があるときだけ）
    nw = ninzu_w_data(per_genre)
    if nw:
        write(NINZU_W, "ninzu_sentaku.html", root="", nw=nw, shop=tool_shops(nw, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("人数から洗濯機の容量", NINZU_W)])])
        urls.append(NINZU_W)
        lastmod[NINZU_W] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["ninzu_w"] = None
    # 人数からエコキュートのタンク容量（ecocute の guide_table の目安が読めて、価格のあるエコキュートがあるときだけ）
    ne = ninzu_e_data(per_genre)
    if ne:
        write(NINZU_E, "ninzu_eco.html", root="", ne=ne, shop=tool_shops(ne, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("人数からエコキュートの容量", NINZU_E)])])
        urls.append(NINZU_E)
        lastmod[NINZU_E] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["ninzu_e"] = None
    # 人数から電子レンジの庫内容量（microwave の guide_table の目安が読めて、価格のある電子レンジがあるときだけ）
    nr = ninzu_r_data(per_genre)
    if nr:
        write(NINZU_R, "ninzu_renji.html", root="", nr=nr, shop=tool_shops(nr, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("人数から電子レンジの容量", NINZU_R)])])
        urls.append(NINZU_R)
        lastmod[NINZU_R] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["ninzu_r"] = None
    # お茶碗の杯数から炊飯器（rice の guide_table の lead に 0.5合＝お茶碗約1杯があり、価格のある炊飯器があるときだけ）
    nrc = ninzu_rice_data(per_genre)
    if nrc:
        write(NINZU_RICE, "ninzu_rice.html", root="", nrc=nrc, shop=tool_shops(nrc, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("お茶碗の杯数から炊飯器", NINZU_RICE)])])
        urls.append(NINZU_RICE)
        lastmod[NINZU_RICE] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["ninzu_rice"] = None
    # 部屋の広さから除湿機（dehumidifier の guide_table の目安が読めて、価格のある除湿機があるときだけ）
    hj = heya_j_data(per_genre)
    if hj:
        write(HEYA_J, "heya_joshitsu.html", root="", hj=hj, shop=tool_shops(hj, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("部屋の広さから除湿機", HEYA_J)])])
        urls.append(HEYA_J)
        lastmod[HEYA_J] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["heya_j"] = None
    # 部屋の広さからシーリングライト（light の guide_table の目安が読めて、価格のある照明があるときだけ）
    hl = heya_l_data(per_genre)
    if hl:
        write(HEYA_L, "heya_light.html", root="", hl=hl, shop=tool_shops(hl, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("部屋の広さからシーリングライト", HEYA_L)])])
        urls.append(HEYA_L)
        lastmod[HEYA_L] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["heya_l"] = None
    # 部屋ごとのエアコンと照明（部屋の広さからエアコン・照明の2つのページを作ったときだけ。同じデータ）
    md = madori_data(hy, hl)
    if md:
        write(MADORI, "madori.html", root="", md=md,
              shop=tool_shops({"js": "[" + md["ajs"] + "," + md["ljs"] + "]"}, per_genre),
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("部屋ごとのエアコンと照明", MADORI)])])
        urls.append(MADORI)
        lastmod[MADORI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["madori"] = None
    # 電気料金単価の計算（電気のジャンルが2つ以上あるときだけ）
    tk = tanka_data(per_genre)
    if tk:
        write(TANKA, "tanka.html", root="", tk=tk, rate=DEFAULT_RATE,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("電気料金単価の計算", TANKA)])])
        urls.append(TANKA)
        lastmod[TANKA] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["tanka"] = None
    kj = kijun_data(per_genre)
    if kj:
        write(KIJUN, "kijun.html", root="", kj=kj,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("省エネ基準と電気代", KIJUN)])])
        urls.append(KIJUN)
        lastmod[KIJUN] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["kijun"] = None
    # 家電のCO2排出量（電気のジャンルが2つ以上あるときだけ）
    co = early["co2"]
    if co:
        write(CO2, "co2.html", root="", co=co,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("家電のCO2排出量", CO2)])])
        urls.append(CO2)
        lastmod[CO2] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["co2"] = None
    # 元が取れる年数の計算（選べる電気のジャンルが2つ以上あるときだけ）
    mt = moto_data(per_genre, DEFAULT_RATE)
    if mt:
        write(MOTO, "motodori.html", root="", mt=mt, rate=DEFAULT_RATE, far=ECO_FAR,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("元が取れる年数の計算", MOTO)])])
        urls.append(MOTO)
        lastmod[MOTO] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["moto"] = None
    # 本体価格の動き（比べられる区分が2つ以上あるときだけ）
    ug = early["ugoki"]
    if ug:
        write(UGOKI, "ugoki.html", root="", ug=ug, urate=UGOKI_RATE, umin=UGOKI_MIN, ufresh=UGOKI_FRESH,
              ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("本体価格の動き", UGOKI)])])
        urls.append(UGOKI)
        lastmod[UGOKI] = max(lastmod.values(), default=today.isoformat())
    else:
        base_ctx["ugoki"] = None
    # 解説・計算ツールの一覧（作られたページだけを出す。逆転の解説はいつも作るので、空にはならない）
    fg_all = feature_genres([g for g, _ in per_genre], base_ctx)
    write(TOOLS, "tools.html", root="", tl=True, fg=fg_all, tool_calc=TOOL_CALC, tool_data=TOOL_DATA,
          ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("解説・計算ツール", TOOLS)])])
    # 解説・計算のページの下に「関係する計算・データ」（作られた入口だけ。write の印を置き換える）
    made = [k for k in (*TOOL_CALC, *TOOL_DATA) if base_ctx.get(k) and (out / base_ctx[k]).exists()]
    rel_tpl = env.get_template("_reltools.html")
    for k in made:
        p = out / base_ctx[k]
        html = p.read_text(encoding="utf-8")
        if REL_MARK in html:
            pick, (gid, gname, n) = related_tools(k, made, fg_all, [g for g, _ in per_genre])
            p.write_text(html.replace(REL_MARK, rel_tpl.render(**base_ctx, root="", rel=pick, rgid=gid, rgname=gname, rn=n)),
                         encoding="utf-8")
    urls.append(TOOLS)
    lastmod[TOOLS] = max(lastmod.values(), default=today.isoformat())
    # トップの「逆転する例」は解説ページの実例と同じ（同じ冷房能力のエアコンで総額の差が最大のもの）
    fj = json.dumps(find, ensure_ascii=False, separators=(",", ":")).encode()
    (out / "models.json").write_bytes(fj)
    write("index.html", "home.html", find_v=hashlib.sha1(fj).hexdigest()[:8], summary=summary, root="", drops=home_top_drops(home_drops), ex=rv["example"],
          drop_days=DROP_DAYS, drop_min_rate=DROP_MIN_RATE, drop_min_yen=DROP_MIN_YEN, ld=[website_ld(base, site)])
    write("about.html", "about.html", root="",
          ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("計算方法・出典", "about.html")])])
    write("privacy.html", "privacy.html", root="",
          ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("プライバシーポリシー", "privacy.html")])])
    write("operator.html", "operator.html", root="",
          ld=[breadcrumb_ld(base, [("トップ", "index.html"), ("運営者情報", "operator.html")])])
    # 404 はどの階層のURLでも表示されるため、リンクは base_url からの絶対パスにする
    write("404.html", "404.html", root=f"{base}/", canonical=False)
    shutil.copytree(ROOT / "static", out / "static")
    # なくなった機種ページ（色違いをまとめたもの）から、今の機種ページへ送る（data/moved.json は scripts/make_moved.py で作る）
    n_mv = write_moved(out, base)
    if n_mv:
        print(f"なくなった機種ページから今のページへ送るURL {n_mv}")
    # 価格で中身が変わるページ（トップ・逆転の解説）＝全機種の最新の価格の日付。
    # data/*.json から作るページ＝そのファイルの最終コミット日、計算方法＝テンプレートの最終コミット日
    newest = max(lastmod.values(), default=today.isoformat())
    lastmod.setdefault("", newest)
    lastmod.setdefault(REVERSAL, newest)
    for u, f in ((COST_RANKING, "data/cost_ranking.json"), (HEATING, "data/heating.json"),
                 (KAIKAE, "data/kaikae.json"), ("about.html", "templates/about.html"),
                 ("privacy.html", "templates/privacy.html"), ("operator.html", "templates/operator.html")):
        lastmod.setdefault(u, git_date(f) or newest)
    for name, text in sitemap_files(base, urls, lastmod, today.isoformat()).items():
        (out / name).write_text(text, encoding="utf-8")
    if site.get("adsense_client"):  # Google AdSense の販売者の申告（ca-pub-… の pub-… の部分）
        pub = site["adsense_client"].removeprefix("ca-")
        (out / "ads.txt").write_text(f"google.com, {pub}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    if maker_warn:
        print("メーカー別のページを作れなかったメーカー（MAKER_SLUGS に足す）:", "、".join(sorted(set(maker_warn))))
    print(f"ビルド完了 → {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--genres", help="ジャンルのフォルダ（既定: genres/）")
    ap.add_argument("--genre", nargs="+", help="ビルドするジャンル（省略で全部）")
    ap.add_argument("--out")
    a = ap.parse_args()
    build(a.genres, a.out, a.genre)
