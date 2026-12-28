"""型番照合と最安選択のテスト（架空の商品名）  python tests/test_match.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from fetch_prices import pick_cheapest  # noqa: E402

EX = ["中古", "アウトレット"]
ACC = ["棚", "交換"]
hits = [
    {"name": "【中古】サンプル電機 SMP-F41C 411L", "price": 50000, "inStock": True},
    {"name": "SMP-F41C用 交換 棚", "price": 3000, "inStock": True},
    {"name": "サンプル電機 冷蔵庫 SMP－F41C 411L 5ドア", "price": 99800, "inStock": True},
    {"name": "サンプル電機 冷蔵庫 smp-f41c 411L", "price": 97000, "inStock": False},
    {"name": "サンプル電機 冷蔵庫 SMP F41C（ホワイト）", "price": 98500, "inStock": True},
    {"name": "サンプル電機 冷蔵庫 SMP-F41CX 別機種", "price": 90000, "inStock": True},
    {"name": "サンプル電機 冷蔵庫 SMP-F41C-W 色コード付き", "price": 98000, "inStock": True},
]
best = pick_cheapest(hits, "SMP-F41C", EX, ACC, 15000, 5000)
print("選ばれた商品:", best["name"], best["price"])
# 中古・棚・在庫なし・別機種(F41CX)を除き、色コード付き(F41C-W)の98,000円が最安になるはず
assert best["price"] == 98000, best
assert pick_cheapest(hits[:2], "SMP-F41C", EX, ACC, 15000, 5000) is None
print("OK")

# 色コードを除いた基本型番で、括弧付き・ハイフン付きの色コード表記どちらにも一致するか
hits2 = [
    {"name": "東芝 冷蔵庫 GR-R510FZ(XK) 508L", "price": 300000, "inStock": True},
    {"name": "東芝 GR-R510FZ-XK フロストグレージュ", "price": 290000, "inStock": True},
    {"name": "東芝 GR-R510FZS 別機種", "price": 100000, "inStock": True},
]
assert pick_cheapest(hits2, "GR-R510FZ", EX)["price"] == 290000
assert pick_cheapest(hits2, "GR-R510FZ(XK)", EX)["price"] == 290000
print("OK2")

# 本体の商品名に「棚」が入っていても除外しない（付属品とは価格で区別）
hits3 = [
    {"name": "SMP-F41C 対応 交換用ドアポケット", "price": 4800, "inStock": True},
    {"name": "SMP-F41C用 棚", "price": 6000, "inStock": True},
    {"name": "サンプル電機 SMP-F41C 強化ガラス棚 家電リサイクル対応", "price": 95000, "inStock": True},
]
assert pick_cheapest(hits3, "SMP-F41C", EX, ACC, 15000, 5000)["price"] == 95000
print("OK3")

# 中古店の「○年製」「店頭併売品」は除外語で落とす（genre.json の search.exclude_words）
import json
cfg = json.loads((Path(__file__).resolve().parent.parent / "genres" / "reizouko" / "genre.json")
                 .read_text(encoding="utf-8"))["search"]
hits4 = [
    {"name": "冷蔵庫 GR-V41GK 411L 2022年製 店頭併売品", "price": 68090, "inStock": True},
    {"name": "東芝 GR-V41GK 411L 新品", "price": 120000, "inStock": True},
]
assert pick_cheapest(hits4, "GR-V41GK", cfg["exclude_words"], cfg["accessory_words"],
                     cfg["accessory_price_max"], cfg["min_price"])["price"] == 120000
print("OK4")

# 新品のみ・中古店の除外・容量あたりの下限価格
from fetch_prices import pick_for_genre, min_price_for  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from common import list_genres  # noqa: E402
g = list_genres(only=["reizouko"])[0]
m = {"model": "R-VW57V", "capacity_l": 570}
assert min_price_for(m, g) == 57000
hits5 = [
    {"name": "日立 R-VW57V 用 製氷皿", "price": 15279, "inStock": True, "seller": {"name": "生活雑貨店"}},
    {"name": "日立 冷蔵庫 R-VW57V 570L", "price": 98000, "inStock": True, "seller": {"name": "学生リサイクルショップ"}},
    {"name": "日立 冷蔵庫 R-VW57V 570L", "price": 99000, "inStock": True, "condition": "used", "seller": {"name": "A店"}},
    {"name": "日立 冷蔵庫 R-VW57V 570L", "price": 180000, "inStock": True, "condition": "new", "seller": {"name": "B店"}},
]
assert pick_for_genre(hits5, m, g)["price"] == 180000
print("OK5")

# 「-003」のような数字の枝番は部品の品番なので除外、英字の色コードは採用
hits6 = [
    {"name": "日立 パーツ 【R-VW57V-173】 ドア(フリ-ザシタ)N", "price": 69500, "inStock": True},
    {"name": "日立 冷蔵庫 R-VW57V-W 570L", "price": 160000, "inStock": True},
]
assert pick_cheapest(hits6, "R-VW57V", [])["price"] == 160000
print("OK6")

# 相場から大きく外れる最安（他の候補の中央値×outlier_ratio 未満）は採用しない
hits7 = [
    {"name": "アイリス 冷蔵庫 AF156-WE ゴルフ店", "price": 17800, "inStock": True},
    {"name": "アイリス 冷蔵庫 AF156-WE", "price": 31800, "inStock": True},
    {"name": "アイリス 冷蔵庫 AF156", "price": 33000, "inStock": True},
    {"name": "アイリス 冷蔵庫 AF156 156L", "price": 34800, "inStock": True},
]
assert pick_cheapest(hits7, "AF156", [], outlier_ratio=0.7)["price"] == 31800
assert pick_cheapest(hits7, "AF156", [])["price"] == 17800  # 無効なら従来どおり
assert pick_cheapest(hits7[:2], "AF156", [], outlier_ratio=0.7)["price"] == 17800  # 候補が少なければ判定しない
print("OK7")

# ハイフンなしの色コード：基本型番だけでは一致しないので、variants の型番でも照合する
from fetch_prices import model_names  # noqa: E402
m8 = {"model": "JR121HM01", "variants": "JR121HM01GR JR121HM01WH"}
hits8 = [
    {"name": "マクスゼン 冷蔵庫 JR121HM01GR グレー", "price": 29980, "inStock": True},
    {"name": "マクスゼン 冷蔵庫 JR121HM01XX 別機種", "price": 20000, "inStock": True},
]
assert pick_cheapest(hits8, "JR121HM01", []) is None
assert pick_cheapest(hits8, model_names(m8), [])["price"] == 29980
print("OK8")

# 取り込み：末尾の英字2文字だけ違い性能が同じ型番が2つ以上あればまとめる。1つだけなら残す
from import_catalog import merge_nohyphen_colors  # noqa: E402
rows9 = [dict(maker="maxzen", model=x, capacity_l=121, annual_kwh=290, stars=1.4, variants=x)
         for x in ("JR121HM01GR", "JR121HM01WH", "JR139HM01WH")]
got = {r["model"]: r["variants"] for r in merge_nohyphen_colors(rows9)}
assert got == {"JR121HM01": "JR121HM01GR JR121HM01WH", "JR139HM01WH": "JR139HM01WH"}, got
print("OK9")

# 価格取得の間引き：最近価格が取れた機種は毎日、取れていない機種は ROTATE_DAYS 日に1回
import datetime as _dt  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

from common import save_history  # noqa: E402
from fetch_prices import ROTATE_DAYS, due_today  # noqa: E402


class _G:
    prices_dir = Path(tempfile.mkdtemp())


save_history("priced", [{"date": "2026-12-10", "price": 50000}], _G.prices_dir)
save_history("old", [{"date": "2026-10-01", "price": 50000}], _G.prices_dir)
assert due_today({"slug": "priced"}, _G, "2026-12-15")
days = [(_dt.date(2026, 12, 15) + _dt.timedelta(d)).isoformat() for d in range(ROTATE_DAYS * 2)]
for slug in ("old", "never"):
    assert sum(due_today({"slug": slug}, _G, d) for d in days) == 2, slug  # 2週間で2回
# 調べる機種が多い日（thin）は、価格が取れている機種も1日おき。当番の日は必ず調べる
save_history("recent", [{"date": "2026-12-14", "price": 50000}], _G.prices_dir)
two = ["2026-12-15", "2026-12-16"]
assert sum(due_today({"slug": "recent"}, _G, d) for d in two) == 2
assert sum(due_today({"slug": "recent"}, _G, d, thin=True) for d in two) >= 1
# それでも多い日（thin=3）は2日おき：3日のうち1回（当番の日が重なれば2回）
three = ["2026-12-15", "2026-12-16", "2026-12-17"]
for slug in ("recent",):
    assert 1 <= sum(due_today({"slug": slug}, _G, d, thin=3) for d in three) <= 2
for slug in ("old", "never"):
    assert sum(due_today({"slug": slug}, _G, d, thin=True) for d in days) == 2, slug
# 順番の日の取得が抜けて価格が古くなった機種は、間引きの日でも毎日調べる（2日おきなら6日以上前の価格）
late = ["2026-12-20", "2026-12-21", "2026-12-22"]
assert sum(due_today({"slug": "recent"}, _G, d, thin=3) for d in late) == 3
assert sum(due_today({"slug": "recent"}, _G, d, thin=True) for d in ["2026-12-19", "2026-12-20"]) == 2
print("OK10")

# 一括CSVの取り込み：色コードはまとめ、エアコンの販路記号（AAS/ARS）はまとめない
from import_csv import build_models  # noqa: E402


class _GC(dict):
    pass


gc = _GC(catalog_csv={"fields": {"cool_kw": "", "annual_kwh": ""}}, class_field="cool_kw")
rows11 = [dict(maker="M", model=x, cool_kw=2.2, annual_kwh=600, listed_on="2026-01-01")
          for x in ("AN227AAS", "AN227ARS", "XY22-W", "XY22-B", "CCN20BK", "CCN20WH")]
got, _ = build_models(gc, rows11)
assert sorted(r["model"] for r in got) == ["AN227AAS", "AN227ARS", "CCN20", "XY22"], [r["model"] for r in got]
# 「-F」を除いた行（JM17MD01BK-F → JM17MD01BK）も、ハイフンなしの色違いとまとめる。strict_suffix のジャンル（照明）ではまとめない
rows11b = [dict(maker="M", model=x, cool_kw=1.7, annual_kwh=60, listed_on="2026-01-01")
           for x in ("JM17MD01BK-F", "JM17MD01WH-F")]
got, _ = build_models(gc, rows11b)
assert [(r["model"], r["variants"]) for r in got] == [("JM17MD01", "JM17MD01BK-F JM17MD01WH-F")], got
got, _ = build_models(_GC(gc, search={"strict_suffix": True}), rows11b)
assert sorted(r["model"] for r in got) == ["JM17MD01BK", "JM17MD01WH"], got
# genre.json の color_groups に書いた組（タイガーの KO・WO など）は、値が同じときだけ1機種にまとめる
rows11c = [dict(maker="T", model=x, cool_kw=1.0, annual_kwh=kwh, listed_on="2026-01-01", nickname=n)
           for x, kwh, n in (("JPV-X100KO", 93.5, "黒"), ("JPV-X100WO", 93.5, "白"), ("JRI-G100KO", 90.7, ""), ("JRI-G100WO", 91.0, ""))]
_cg = _GC(gc, catalog_csv=dict(gc["catalog_csv"], color_groups={"JPV-X100": ["JPV-X100KO", "JPV-X100WO"],
                                                              "JRI-G100": ["JRI-G100KO", "JRI-G100WO"]}))
got, _ = build_models(_cg, rows11c)
assert sorted((r["model"], r["variants"], r.get("nickname")) for r in got) == [
    ("JPV-X100", "JPV-X100KO JPV-X100WO", "黒／白"), ("JRI-G100KO", "JRI-G100KO", ""), ("JRI-G100WO", "JRI-G100WO", "")], got
print("OK11")

# 「旧型番の同等品・後継品」と書かれた別機種の商品は、旧型番の商品として採用しない
from fetch_prices import mentions_model, model_pattern  # noqa: E402

for model, name, want in [
    ("JW-U45B", "ハイアール JW-HS45C-W 全自動洗濯機 JW-U45B同等品", False),
    ("JW-HS45C", "ハイアール JW-HS45C-W 全自動洗濯機 JW-U45B同等品", True),
    ("S635ATCP", "ダイキン S636ATCP-W エアコン (S635ATCP-W 後継品)", False),
    ("AS-CH225S", "ゼネラル AS-CH226T エアコン (AS-CH225S の後継品)", False),
    ("AS-CH226T", "ゼネラル AS-CH226T エアコン (AS-CH225S の後継品)", True),
    ("RAS-MJ2225S", "6畳用 RAS-MJ2225S(W) 後継品番:RAS-MJ2226S(W)", True),
    ("RAS-MJ2226S", "6畳用 RAS-MJ2225S(W) 後継品番:RAS-MJ2226S(W)", False),
    ("NP-TH4", "NP-TH4-W 食洗機 NP-TH4の後継機ではありません NP-TH4", True),
]:
    assert mentions_model(model_pattern(model), name) == want, (model, name)
print("OK12")

# search.query_variants のジャンルでは variants の型番（右開きなど）も検索し、重なった商品は1つにまとめる
from fetch_prices import merge_hits, pick_for_genre, query_names  # noqa: E402

drum = {"model": "SMP-D12L", "variants": "SMP-D12L SMP-D12R"}
assert query_names(drum, {"search": {}}) == ["SMP-D12L"]
assert query_names(drum, {"search": {"query_variants": True}}) == ["SMP-D12L", "SMP-D12R"]
assert query_names({"model": "SMP-V7", "variants": ""}, {"search": {"query_variants": True}}) == ["SMP-V7"]
hits13 = merge_hits([{"name": "SMP-D12L-W", "price": 200000, "url": "a"}, {"name": "SMP-D12L/SMP-D12R", "price": 210000, "url": "b"},
                     {"name": "SMP-D12L/SMP-D12R", "price": 210000, "url": "b"}, {"name": "SMP-D12R-W", "price": 190000, "url": "c"}])
assert [h["url"] for h in hits13] == ["a", "b", "c"]
assert pick_for_genre(hits13, drum, {"search": {}, "class_field": "type_size"})["url"] == "c"
print("OK13")

# 短い型番が無関係の商品に一致する場合と、型番入りの付属品・セット品（いずれも 2026-12-14 の実データ）
from common import GENRES, Genre, slugify  # noqa: E402

for gid, model, maker, size, price, name, want in [
    ("reizouko", "AF156", "アイリスオーヤマ", 156, 27980, "並行輸入品 ALFA AF156 LU フロントウィンドウレギュレーター 96-07", False),
    ("reizouko", "AF156", "アイリスオーヤマ", 156, 27980, "冷蔵庫 156L 2ドア AF156-W", True),
    ("reizouko", "MR-P15M", "三菱電機", 146, 39799, "三菱電機 MR-P15M-B [マットサンドブラック]", True),  # メーカー名だけでもよい
    ("reizouko", "JR-F15KS", "Haier", 150, 66383, "Haier 冷蔵庫 JR-F15KS(K) JW-U61MK(K) 家電3点セット", False),
    ("reizouko", "MR-CX37M", "三菱電機", 365, 107600, "三菱 冷蔵庫　MR-CX37K-H 365L　※MR-CX37M-H の前機種", False),
    ("reizouko", "MR-WZ50M", "三菱電機", 495, 182000, "前モデル特価 三菱 冷蔵庫 MR-WZ50M-W 前モデル特価", True),
    ("freezer", "ZC100", "SAMKYO", 100, 11000, "贅沢ドリップコーヒー からす麦クッキーギフト(ZC-100)", False),
    ("tv", "65U85", "iFFALCON", 65, 25282, "TCL iFFALCON 65U85 [65インチ] 互換品 液晶テレビ保護パネル 65型", False),
    ("tv", "4T-C43GJ1", "シャープ", 43, 18600, "シャープ テレビ用 リモコン 4T-C43GJ1、4T-C43GJ2 対応", False),
    ("tv", "32WX1", "WIS", 32, 20000, "SWISS 32WX1 腕時計", False),
]:
    g14 = Genre(GENRES / gid)
    m14 = {"model": model, "maker": maker, "variants": "", g14["class_field"]: size}
    got = pick_for_genre([{"name": name, "price": price, "url": "x"}], m14, g14)
    assert (got is not None) == want, (model, name)
assert slugify("センサ-60D") != slugify("60D") == "60d"
print("OK14")

# 交換部品の商品名にある「適応機種（型番）」「（型番）用」は、その型番の本体ではない（先頭の1件は 2026-12-15 の実データをもとにしたもの）
for model, name, want in [
    ("TCF8GM44", "TCM7944 #NW1 (ホワイト) TOTOウォシュレット 便ふた組品 フタ 適応機種 TCF8GM34、TCF8GM44", False),
    ("TCF8GM44", "TOTO ウォシュレット 便ふた 適応機種:TCF8GM44", False),
    ("TCF8GM44", "TOTO ウォシュレット TCF8GM44 #NW1 ホワイト", True),
    ("SMP-7S1", "洗濯機 糸くずフィルター 対応機種 SMP-7S1", False),
    ("SMP-7S1", "WI-FI対応機種 SMP-7S1 ドラム式洗濯機", True),
    ("SMP-7S1", "SMP-7S1-W用 給水ホース", False),
    ("SMP-7S1", "SMP-7S1 専用 架台", False),
    ("SMP-8DL", "SMP-8DL 8畳用 シーリングライト", True),
]:
    assert mentions_model(model_pattern(model), name) == want, (model, name)
print("OK15")

# 制限時間を過ぎたら、APIを呼ばずに残りの機種をやめる
import types  # noqa: E402
from unittest import mock  # noqa: E402

import fetch_prices  # noqa: E402

args16 = types.SimpleNamespace(popular=False, model=None, limit=2, all=True, dry_run=True)
# 人気順に出ている機種は再検索で呼び出しが増えるので、ここでは再検索の対象を空にする（2026-12-25）
with mock.patch.object(fetch_prices, "search", return_value={"hits": []}) as s16, mock.patch.object(fetch_prices.time, "sleep"), \
        mock.patch.object(fetch_prices, "retry_slugs", return_value=set()):
    fetch_prices.fetch_genre(Genre(GENRES / "reizouko"), "x", None, args16, "2026-12-16", deadline=0)
    assert s16.call_count == 0
    fetch_prices.fetch_genre(Genre(GENRES / "reizouko"), "x", None, args16, "2026-12-16")
    assert s16.call_count == 2
print("OK16")

# 新機種の説明にある旧品番、仕様違いの元になった型番、部品の対象の型番（2026-12-15 の定期取得の実データ）
for model, name, want in [
    ("MSZ-R2225", "三菱 ルームエアコン【MSZ-R2226 W】ピュアホワイト 2026年 (旧品番 MSZ-R2225 W)", False),
    ("MSZ-R2226", "三菱 ルームエアコン【MSZ-R2226 W】ピュアホワイト 2026年 (旧品番 MSZ-R2225 W)", True),
    ("MR-CX37N", "三菱 冷蔵庫 MR-CX37K-H(マットアンバーグレー) ※MR-CX37N-H の旧型", False),
    ("MR-CX37K", "三菱 冷蔵庫 MR-CX37K-H(マットアンバーグレー) ※MR-CX37N-H の旧型", True),
    ("CS-226DJR", "CS-226DJ-W セット エアコン 6畳用 (CS-226DJRの兄弟機種)", False),
    ("MSZ-ZW5626S", "エアコン 18畳 MSZ-ZXV5626S-W MSZ-ZW5626Sと同等機種", False),
    ("LEDH8200A01W", "LEDH8207A02W-LD LEDシーリングライト LEDH8200A01W-LDの後継", False),
    ("TW-137XH6R", "東芝 TW-137XE6R(W) ルナホワイト TW-137XH6R(W)ベースのオリジナルモデル", False),
    ("75C6K", "TCL 75V型 液晶テレビ 75C69K 送料無料75C6Kをベースに仕様変更したオリジナルモデル", False),
    ("HH-SF0052N", "HH-SF0052N ベースライト 昼白色", True),
    ("SR-CR10B", "ARE50-N97 内釜 炊飯器用【SR-CR10B/SR-CR10Z1用】", False),
    ("LEC-AH69PCS", "照明【LEC-AH69PCS、LEC-AH89PCS】用リモコン【IR-C02HR】", False),
    ("CL12DL", "リモコン RL-C1≪CL8DL-C1・CL12DL-FE2・CL12DL-C1・CL14DL-C1専用≫", False),
    ("SMP-8DL", "【SMP-8DL】 8畳用 シーリングライト", True),
    ("SMP-8DL", "SMP-8DL/8畳用 シーリングライト", True),
    ("SMP-8DL", "SMP-8DL 後継品番:SMP-9DL", True),
]:
    assert mentions_model(model_pattern(model), name) == want, (model, name)
print("OK17")

# 「（型番）の流通違いモデル」は別型番の商品の説明
for model, name, want in [
    ("OLS32WD20", "ORION オリオン OLS32WD20C 32V型 液晶テレビ 【OLS32WD20の流通違いモデル】32インチ", False),
    ("OLS32WD20", "ORION オリオン OLS32WD20 32V型 ハイビジョン 液晶テレビ", True),
    # 「（型番）の追加電球」はリモコン付きセットに足す別型番の電球
    ("LDA7-GDCS5", "OHM オーム電機 リモコン式LED電球【LDA7-G DCS5の追加電球】60形相当 無段階調光 LDA7-G DCT5", False),
    ("LDA7-GDCT5", "OHM オーム電機 リモコン式LED電球【LDA7-G DCS5の追加電球】60形相当 無段階調光 LDA7-G DCT5", True),
    # 「（旧型番） 推奨」は旧型番の代わりにすすめる新型番の商品
    ("LGC31134K", "LGC31234 パナソニック シーリングライト 模様入り LED 調色 調光 ～8畳 (LGC31134K 推奨)", False),
    ("LGC31234", "LGC31234 パナソニック シーリングライト 模様入り LED 調色 調光 ～8畳 (LGC31134K 推奨)", True),
    # 「（型番）に仕様変更・追加したオリジナルモデル」は元の型番の説明
    ("NLEH12002E", "東芝 -12畳用 LEDシーリングライト オリジナル NLEH1239E-LC-E4 (納期目安1-2週間) NLEH1239ELCE4(NLEH12002E-LC) に仕様変更・追加したオリジナルモデル!", False),
    ("NLEH12002E-LC", "東芝 -12畳用 LEDシーリングライト オリジナル NLEH1239E-LC-E4 (納期目安1-2週間) NLEH1239ELCE4(NLEH12002E-LC) に仕様変更・追加したオリジナルモデル!", False),
    ("NLEH1239E-LC-E4", "東芝 -12畳用 LEDシーリングライト オリジナル NLEH1239E-LC-E4 (納期目安1-2週間) NLEH1239ELCE4(NLEH12002E-LC) に仕様変更・追加したオリジナルモデル!", True),
]:
    assert mentions_model(model_pattern(model), name) == want, (model, name)
# 「（型番）対応」で終わる交換用リモコンは部品。「4K対応」など型番の後ろでないものは本体のまま
for model, name, want in [
    ("LEC-AH802PM", "AVTVA IR-B05H Hitachi 日立 用の  LEDシーリングライトリモコン LEC-AH602FM LEC-AH602PM LEC-AH802FM LEC-AH802PM対応", False),
    ("LEC-AH802PM", "日立 LEC-AH802PM LEDシーリングライト 8畳 Bluetooth対応", True),
]:
    assert mentions_model(model_pattern(model), name.upper()) == want, (model, name)
print("OK18")

# 古い掲載分に値の違う同じ型番があれば、listed_since で絞った後でも除外する
import tempfile
from import_csv import COMMON, drop_old_conflicts, read_rows
_g = {"class_field": "cap", "specs": [], "catalog_csv": {"listed_since": "2023-01-01", "fields": {"cap": "容量", "annual_kwh": "電力"}}}
_cols = [COMMON["maker"], COMMON["model"], COMMON["listed_on"], "容量", "電力"]
_lines = [_cols, ["A", "X-1", "2024年04月24日", "231", "295"], ["A", "X-1", "2020年01月10日", "231", "326"],
          ["A", "X-2", "2024年04月24日", "200", "300"], ["A", "X-2", "2020年01月10日", "200", "300"]]
with tempfile.TemporaryDirectory() as _d:
    _p = Path(_d) / "x.csv"
    _p.write_bytes("\n".join(",".join(x) for x in _lines).encode("cp932"))
    _rows, _dropped = drop_old_conflicts(_g, _p, read_rows(_g, _p)[0])
assert [r["model"] for r in _rows] == ["X-2"] and len(_dropped) == 1
assert _g["catalog_csv"]["listed_since"] == "2023-01-01"
print("OK19")

# 個人が買えない出品と、開封品・外箱不良品（2026-12-15 の定期取得の実データ）
from fetch_prices import is_restricted
for name, want in [
    ("LGC45120 シーリングライト 〜10畳 法人様限定販売", True),
    ("ハイセンス 32A4S 32型 液晶テレビ メーカー直送 法人限定 代引不可", True),
    ("MSZ-GV5626S-W 18畳 三菱電機 エアコン【法人・店舗限定】", True),
    ("AY-U28DM シャープ 直送 旧品番AY-T28DM 法人届限定価格", True),
    ("★当日出荷 事業者様限定★ 三菱『 MSZ-KXV2526-W 』エアコン", True),
    ("【事業者様宛 送料無料】三菱電機MSZ-GV4025S-W", True),
    ("アイリスオーヤマ 【別途送料】【個人宅不可】 冷凍冷蔵庫 401L IRSN-40A-S", True),
    ("【法人または西濃運輸引き取り】三菱 エアコン 8畳 MSZ-KXV2526-W", True),
    ("【法人様・西濃運輸支店引取限定】HITACHI エアコン RAS-AJ4026D 14畳 単相200V", True),
    ("あすつく対応 【レビュー特典付き】 【法人様・西濃運輸支店引き取り】 三菱 エアコン 霧ヶ峰 MSZ-KXV2225", True),
    ("法人・個人OK 送料無料 エアコン", False),
    ("【関東指定エリア 送料/基本設置/引取りも無料】アクア AQR-V43A-S 4ドア 冷蔵庫", False),
    ("個人宅配送可 MSZ-AXV3625-W ルームエアコン 12畳用", False),
    ("ソニー 55V型 法人向けブラビア FW-55BT31K【3年保証・オンサイト修理対応(法人限定)】", False),
    ("LG 有機ELテレビ OLED55C6PJA【外箱不良品】", True),
    ("【新品(開封のみ・箱きず・やぶれ)】 炊飯器 SR-N310E-W", True),
    ("新品・未開封・展示モデル 電子レンジ NE-BS9D-WJ", True),
    ("新品未開封品 電子レンジ NE-BS9D-WJ", False),
    ("冷凍ごみ箱 におわんぽい 20L CCN-FTB20", False),
]:
    assert is_restricted(name) == want, name
assert pick_cheapest([{"name": "SMP-F41C 冷蔵庫 法人様限定販売", "price": 80000},
                      {"name": "SMP-F41C 冷蔵庫", "price": 90000}], "SMP-F41C", EX)["price"] == 90000
print("OK20")

# 小型機だけ検索の下限価格を下げる（2026-12-16 の dry-run の実データ。47Lの冷蔵庫と小型の照明）
from fetch_prices import search_for
_gs = {x.id: x for x in list_genres()}
_f, _l = _gs["reizouko"], _gs["light"]
_m47 = {"maker": "maxzen", "model": "JR047HM01", "capacity_l": 47, "variants": "JR047HM01BK"}
_hit = [{"name": "冷蔵庫 一人暮らし 47L MAXZEN 小型 1ドア 左右付け替え対応 JR047HM01BK ブラック", "price": 9980}]
assert search_for(_m47, _f)["price_from"] == 8000
assert pick_for_genre(_hit, _m47, _f)["price"] == 9980
assert search_for(dict(_m47, capacity_l=121), _f)["price_from"] == 15000
assert pick_for_genre(_hit, dict(_m47, capacity_l=121), _f) is None
_sm = {"maker": "アイリスオーヤマ", "model": "SCL6L-H", "annual_kwh": 7.8, "variants": ""}
_hit = [{"name": "アイリスオーヤマ SCL6L-H 小型シーリングライト 高効率 電球色", "price": 1590},
        {"name": "SCL6L-H 用 交換 カバー シーリングライト", "price": 1200}]
assert pick_for_genre(_hit, _sm, _l)["price"] == 1590
assert pick_for_genre(_hit, dict(_sm, annual_kwh=74), _l) is None
assert search_for(_sm, _gs["tv"]) is _gs["tv"]["search"]  # small のないジャンルはそのまま
print("OK21")

# 英字のメーカー名だけの商品名も、メーカー名ありとみなす（2026-12-17 「PANASONIC NP-TCR5-W [ホワイト]」）
from fetch_prices import maker_names, mentions_maker  # noqa: E402

for maker, name, want in [("パナソニック", "PANASONIC NP-TCR5-W [ホワイト]", True), ("ハイアール", "Haier JW-U61C-W", True),
                          ("パナソニック", "TOSHIBA NP-TCR5-W", False), ("シャープ", "SHARPEN ES-GE5J", False)]:
    assert mentions_maker(name, maker_names({"maker": maker})) == want, (maker, name)
print("OK21b")

# 人気順：ランキングの商品から収録機種を拾う（部品・型番なしは飛ばし、同じ機種は最初の順位、二重の型番は長いほう）
from fetch_popular import popular_items  # noqa: E402


def _row(rank, name, price):
    return {"rank": rank, "seller": {"name": "架空ストア"},
            "item_information": {"name": name, "regular_price": price, "bargain_price": None}}


_g = {"class_field": "capacity_l", "search": {"exclude_words": ["中古"], "accessory_words": ["マット"],
      "accessory_price_max": 15000, "min_price": 5000, "require_words": ["冷蔵"]}}
_ms = [{"slug": s.lower(), "maker": "サンプル電機", "model": s, "capacity_l": 160} for s in ("SMP-D16F", "SMP-D16FB", "SMP-F41C")]
_rows = [_row(1, "冷蔵庫マット SMP-F41C 対応", 2980), _row(2, "冷蔵庫 一人暮らし 87L", 21800),
         _row(3, "冷蔵庫 162L SMP-D16FB ブラック", 34800), _row(4, "サンプル電機 冷蔵庫 SMP-F41C-W", 98000),
         _row(5, "サンプル電機 冷蔵庫 SMP-F41C", 97000), _row(6, "冷蔵庫 SMP-D16F", 33000)]
assert [(x["slug"], x["rank"]) for x in popular_items(_rows, _ms, _g)] == [("smp-d16fb", 3), ("smp-f41c", 4), ("smp-d16f", 6)]
print("OK22")

# 大きさ違いの型番を並べた選択式の商品は、どちらの価格か分からないので使わない
from fetch_prices import lists_sibling  # noqa: E402
assert lists_sibling("象印 炊飯器 5.5合 一升 NW-VJ10 NW-VJ18 極め炊き", ["NW-VJ18"])
assert lists_sibling("象印 炊飯器 NW-VJ10-BA/NW-VJ18-BA", ["NW-VJ10"])
assert not lists_sibling("日立 RAS-AJ2226S(W)(RAS-AJ2226S-W+RAC-AJ2226S)", ["RAS-AJ2226S"])
assert not lists_sibling("東芝 ER-S6C-W 単機能レンジ （前機種：ER-S6B）", ["ER-S6C"])
assert not lists_sibling("アクア AQR-J14A-K 「AQR-14A」 のJoshinオリジナルモデル", ["AQR-J14A"])
assert not lists_sibling("タイガー JRI-G100KO JRI-G100 圧力IH", ["JRI-G100KO"])
print("OK23")

# 商品名は旧型、URLは翌年の後継機の出品は、どちらの価格か分からないので使わない（2026-12-17 の実データ）
from fetch_prices import url_is_successor  # noqa: E402
_y = "https://store.shopping.yahoo.co.jp/shop/"
assert url_is_successor(_y + "msz-axv3626-w.html", ["MSZ-AXV3625"])
assert url_is_successor(_y + "msz-axv2826s-w.html", ["MSZ-AXV2825S"])
assert url_is_successor("https://ck.jp.ap.valuecommerce.com/servlet/referral?vc_url=https%3A%2F%2Fstore.shopping.yahoo.co.jp%2Fshop%2Fmsz-axv3626-w.html", ["MSZ-AXV3625"])
assert not url_is_successor(_y + "msz-axv3625-w.html", ["MSZ-AXV3625"])
assert not url_is_successor(_y + "msz-axv3625-w.html", ["MSZ-AXV3626"])  # 古いURLの使い回しは正しい出品のことがある
assert not url_is_successor(_y + "panasonic-cs-j567d2-w.html", ["CS-F227D"])
assert not url_is_successor(_y + "22243917.html", ["60D"]) and not url_is_successor(None, ["MSZ-AXV3625"])
assert not pick_cheapest([{"name": "三菱電機 MSZ-AXV3625(W) ルームエアコン", "price": 172172, "url": _y + "msz-axv3626-w.html"}], "MSZ-AXV3625", [])
print("OK23b")

# 区分の追加条件（where）：登録データの「〜8畳」に混ざる小型の照明を、明るさで分ける
from common import class_of  # noqa: E402
_gl = {"class_field": "tatami", "classes": [
    {"id": "j8", "value": "～8畳", "where": {"field": "lumen", "min": 2700}},
    {"id": "small", "value": "～8畳", "where": {"field": "lumen", "max": 2699}}]}
assert class_of(_gl, {"tatami": "～8畳", "lumen": 2700})["id"] == "j8"
assert class_of(_gl, {"tatami": "～8畳", "lumen": 600})["id"] == "small"
assert class_of(_gl, {"tatami": "～8畳", "lumen": None}) is None
print("OK24")

# 定期取得の要約：分母を分けて数え、前回からの取得率の急落と価格の急変を拾う
import json as _json  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402
from common import Genre, save_history  # noqa: E402
from price_report import load_runs, write_report  # noqa: E402
with tempfile.TemporaryDirectory() as _tmp:
    _d = Path(_tmp) / "sample"
    _d.mkdir()
    (_d / "genre.json").write_text(_json.dumps({"name": "架空家電", "class_field": "size", "classes": [
        {"id": "s", "label": "小", "min": 0, "max": 10}, {"id": "l", "label": "大", "min": 11, "max": 99}]}), encoding="utf-8")
    _gr, _out = Genre(_d), Path(_tmp) / "report.md"
    _mm = [{"slug": f"m{i}", "model": f"M{i}", "maker": "架空A" if i < 30 else "架空B", "size": 5 if i < 20 else 50} for i in range(40)]
    for _m in _mm[:30]:
        save_history(_m["slug"], [{"date": "2026-01-01", "price": 10000, "name": "x"}], _gr.prices_dir)
    write_report([(_gr, _mm, {m["slug"]: {"status": "ok", "recent": True} for m in _mm[:30]})], "2026-01-01", 10.4, 2, path=_out)
    _t = _out.read_text(encoding="utf-8")
    assert "今日取れた：30/30（100%）" in _t and "価格あり：30/40（75%）" in _t and "前回の記録がない" in _t
    # 9日後：10機種だけ取れ、うち1機種は半額。残りは7日を過ぎて「価格あり」から外れる
    for _i, _m in enumerate(_mm[:10]):
        save_history(_m["slug"], [{"date": "2026-01-01", "price": 10000}, {"date": "2026-01-10", "price": 5000 if _i == 0 else 9900,
                                  "name": "a|b <!-- x -->"}], _gr.prices_dir)
    _ck = {m["slug"]: {"status": "ok" if i < 10 else "none", "recent": True} for i, m in enumerate(_mm[:30])}
    _ck["m35"] = {"status": "error", "recent": False}
    for _ in range(2):  # 同じ日に2回動いても、その日の記録は1つ
        write_report([(_gr, _mm, _ck)], "2026-01-10", 120, 0, True, path=_out)
    _t = _out.read_text(encoding="utf-8")
    assert "75% → 25%" in _t and "100% → 33%" in _t and "途中で取得を終えた" in _t
    assert "価格の急変（直前の価格から30%以上）：1機種" in _t and "-50% | a／b ＜!-- x --＞ |" in _t
    assert "エラーで調べられなかった機種：1" in _t and "| 架空家電 | 小 | 10/20（50%）" in _t
    assert [r["date"] for r in load_runs(_out)] == ["2026-01-10", "2026-01-01"]
print("OK25")

# 写真：公式ショップ → 宣伝文字の少ない写真 → 最安値の店、の順に選ぶ
import io as _io  # noqa: E402
import types  # noqa: E402
import photos as _ph  # noqa: E402
from PIL import Image as _Im, ImageDraw as _Dr  # noqa: E402


def _png(banner):
    im = _Im.new("RGB", (146, 146), "white")
    d = _Dr.Draw(im)
    d.rectangle((50, 20, 96, 126), fill=(60, 60, 60))
    if banner:
        d.rectangle((0, 0, 146, 30), fill=(220, 0, 0))
        d.rectangle((0, 116, 146, 146), fill=(0, 60, 220))
    b = _io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def _hit(i, price, shop):
    return {"exImage": {"url": f"https://item-shopping.c.yimg.jp/i/j/{i}"}, "price": price, "seller": {"name": shop}}


_calls = []
_body = {"a": _png(True), "b": _png(False), "c": _png(False), "x": _png(True) + b"x"}
def _get(u, timeout):
    _calls.append(u)
    k = u.rsplit("/", 1)[1]
    return types.SimpleNamespace(status_code=200 if k in _body else 404, content=_body.get(k, b""))


_u = "https://item-shopping.c.yimg.jp/i/j/"
assert _ph.clutter(_body["b"]) < .2 < 1 < _ph.clutter(_body["a"])
_a, _b, _c = _hit("a", 100, "店A"), _hit("b", 200, "店B"), _hit("c", 300, "シャープ公式ストア")
assert _ph.choose_photo([_a, _b], _a, "シャープ", get=_get) == (_u + "b", "店B")  # 文字の少ない写真
assert _ph.choose_photo([_a, _b, _c], _a, "シャープ", get=_get)[1] == "シャープ公式ストア"  # 公式が優先
assert _ph.choose_photo([_a, _b, _c], _a, "日立", get=_get)[1] == "店B"  # ほかのメーカーの公式は優先しない
assert _ph.choose_photo([_b, _c], _b, "日立", get=_get)[1] == "店B"  # 同じくらいなら最安値の店
_x = _hit("x", 300, "シャープ公式ストア")
assert _ph.choose_photo([_a, _b, _x], _a, "シャープ", get=_get)[1] == "店B"  # 宣伝文字だらけの公式写真は優先しない
_calls.clear()
_prev = {"image": _u + "b", "image_shop": "店B"}
assert _ph.choose_photo([_a, _b], _a, "シャープ", _prev, recheck=False, get=_get)[1] == "店B" and not _calls  # 選び直さない
assert _ph.choose_photo([_a], _a, "シャープ", _prev, recheck=False, get=_get)[1] == "店A"  # 出品が消えたら選び直す
assert _ph.choose_photo([_hit("z", 1, "店")], _hit("z", 1, "店"), "シャープ", get=_get) == (None, None)  # 画像がない
_ph.NOT_PHOTO.add(_ph.hashlib.md5(_body["b"]).hexdigest())
assert _ph.choose_photo([_a, _b], _a, "シャープ", get=_get)[1] == "店A"  # 登録済みの「写真ではない画像」は使わない
assert not _ph.is_official("パナソニックショップ山田", "パナソニック") and _ph.is_official("アイリスプラザ Yahoo!店", "アイリスオーヤマ")
assert _ph.is_official("パナソニック ストア プラス Yahoo!店", "パナソニック") and _ph.is_official("Life on Products", "Life on products")
assert not _ph.is_official("パナソニック ストア プラス Yahoo!店", "シャープ")
print("OK26")

# 2026-12-16 の定期取得で見つかった誤り：品番の後ろの「#NW1」、「（新型番）の前品番」、「相当品 （別の型番）」
for model, name, want in [
    ("TCF8CM57", "在庫あり[TCF8CKM01#NW1]TOTO ウォシュレット 〈TCF8CM57#NW1の後継品〉", False),
    ("TCF8CKM01", "在庫あり[TCF8CKM01#NW1]TOTO ウォシュレット 〈TCF8CM57#NW1の後継品〉", True),
    ("TCF8FK57", "TOTO 温水洗浄便座 ウォシュレット TCF8FK57#SC1 返品種別B", True),
    ("AS-AH566T2", "富士通ゼネラル AS-AH565S2(W) ルームエアコン【AS-AH566T2 の前品番】", False),
    ("LGB52604LE1", "LSEB2080KLE1 シーリングライト FHC20形 相当品 LGB52604LE1", False),
    ("LSEB2080KLE1", "LSEB2080KLE1 シーリングライト FHC20形 相当品 LGB52604LE1", True),
    ("LGB51455LE1", "LGB51455LE1 パナソニック 60形電球相当 拡散", True),
]:
    assert mentions_model(model_pattern(model), name) == want, (model, name)
for name, want in [("法人様直送 アップライトフリーザー 161L 法人様倉庫納めのみ可", True), ("象印 [箱難ありB]豪熱大火力 NW-YD10", True),
                   ("三菱 MSZ-R2826 メーカー直送", False)]:
    assert is_restricted(name) == want, name
print("OK27")

# 同じ業者が複数の店に出した同じ商品（商品名も価格も同じ）は、相場の計算では1件と数える（2026-12-16 S716ATAV）
hits28 = [
    {"name": "エアコン 23畳用 ダイキン 2026年モデル S716ATAV-W", "price": 279800, "inStock": True},
    {"name": "ダイキン ルームエアコン S716ATAV-W(-C) 23畳程度", "price": 403414, "inStock": True},
    {"name": "ダイキン ルームエアコン S716ATAV-W(-C) 23畳程度", "price": 403414, "inStock": True},
]
assert pick_cheapest(hits28, "S716ATAV", [], outlier_ratio=0.7)["price"] == 279800
# 同じ価格でも商品名が違えば別の店の出品なので、相場として数える
hits28b = [hits28[0], hits28[1], {"name": "DAIKIN S716ATAV-W エアコン", "price": 403414, "inStock": True}]
assert pick_cheapest(hits28b, "S716ATAV", [], outlier_ratio=0.7)["price"] == 403414
# 商品名が同じで価格だけ違う出品も1件と数える（CS-406DUX2 の実例。同じ業者の2店。2026-12-19）
_n28 = "エアコン 14畳 CS-406DUX2-W パナソニック エオリア クリスタルホワイト UXシリーズ 2026年モデル (取り寄せ品)"
hits28c = [{"name": "パナソニック CS-406DUX2-W エアコン 14畳 寒冷地", "price": 276290, "inStock": True},
           {"name": _n28, "price": 614612, "inStock": True}, {"name": _n28, "price": 635684, "inStock": True}]
assert pick_cheapest(hits28c, "CS-406DUX2", [], outlier_ratio=0.7)["price"] == 276290
print("OK28")

# 掲載日が listed_since より前でも、older_models に書いた機種だけは取り込む（2026-12-17）
import tempfile
from import_csv import build_models, older_models, read_rows
_cols = ["メーカーまたはブランド", "機種名(型番)", "製品愛称", "多段階評価点", "本サイト掲載日", "代表機種識別フラグ", "L", "kWh"]
_rows = [["A社", "NEW-100-W", "", "3.0", "2025年01月10日", "", "100", "200"], ["A社", "OLD-90-W", "", "3.0", "2020年03月01日", "", "90", "210"],
         ["A社", "OLD-90-B", "", "3.0", "2020年03月01日", "", "90", "210"], ["A社", "OLD-80", "", "3.0", "2020年03月01日", "", "80", "220"],
         ["A社", "BAD-70", "", "3.0", "2019年03月01日", "", "70", "230"], ["A社", "BAD-70", "", "3.0", "2020年03月01日", "", "70", "260"]]
with tempfile.TemporaryDirectory() as _d:
    _p = Path(_d) / "x.csv"
    _p.write_bytes("\r\n".join(",".join(r) for r in [_cols] + _rows).encode("cp932"))
    _g = {"catalog_csv": {"listed_since": "2024-01-01", "fields": {"capacity_l": "L", "annual_kwh": "kWh"}},
          "specs": [{"key": "capacity_l", "type": "float"}], "class_field": "capacity_l"}
    _new, _ = build_models(_g, read_rows(_g, _p)[0])
    assert [m["model"] for m in _new] == ["NEW-100"]
    _old = older_models(_g, _p, _new, {"OLD-90", "BAD-70", "NEW-100"})
    assert [(m["model"], m["variants"]) for m in _old] == [("OLD-90", "OLD-90-B OLD-90-W")]
print("OK29")

# 本体の商品名にも付属品の言葉が入るジャンルは、body_pattern（庫内容量・畳数）に当たれば本体とみなす（2026-12-17）
_genres = {g.id: g for g in list_genres()}
for gid, model, name, price, want in [
    ("microwave", "IMB-T178", "アイリスオーヤマ 電子レンジ 単機能 一人暮らし 17L 小型 ターンテーブル IMB-T178-W ホワイト", 9300, True),
    ("microwave", "MRO-FA4001", "MRO-FA4001 日立 電子レンジ 丸皿 ターンテーブル HITACHI", 6220, False),
    ("light", "CEA8DL-7.0", "アイリスオーヤマ シーリングライト 8畳 調光調色 リモコン付き CEA8DL-7.0", 2980, True),
    ("light", "HH-CM0834A", "パナソニック HH-CM0834A シーリングライト リモコン 純正品", 2750, False),
]:
    s = _genres[gid]["search"]
    got = pick_cheapest([{"name": name, "price": price, "inStock": True}], model, s["exclude_words"], s["accessory_words"],
                        s["accessory_price_max"], s["min_price"], body_pattern=s["body_pattern"])
    assert bool(got) == want, name
print("OK30")

# 写真の点検：違うメーカーで同じ画像、3機種以上で同じ画像、白くない部分が少ない画像だけを怪しいとする（2026-12-17）
from check_photos import suspicious
_r = lambda md5, maker, ink=.5: {"md5": md5, "maker": maker, "genre": "g", "ink": ink}
assert suspicious([_r("a", "A社"), _r("a", "A社"), _r("b", "B社")]) == []  # 同じシリーズの2機種は正常
assert [(t, len(x)) for t, x in suspicious([_r("a", "A社"), _r("a", "B社"), _r("c", "C社"), _r("c", "C社"), _r("c", "C社"),
                                            _r("d", "D社", .02)])] == [("同じ画像", 2), ("同じ画像", 3), ("白くない部分が少ない", 1)]
print("OK31")

# 定期取得が日付をまたいで抜けても、抜けた日の当番の機種を次の回で調べる（2026-12-17）
from fetch_prices import rotation_dates
assert rotation_dates(None, "2026-12-18") == ["2026-12-18"]  # 記録なし
assert rotation_dates("2026-12-17", "2026-12-18") == ["2026-12-18"]  # 毎日動いているとき
assert rotation_dates("2026-12-18", "2026-12-18") == ["2026-12-18"]  # 同じ日の2回目
assert rotation_dates("2026-12-16", "2026-12-18") == ["2026-12-17", "2026-12-18"]  # 1日抜けた
assert rotation_dates("2026-12-15", "2026-12-18") == ["2026-12-16", "2026-12-17"]  # 2日抜けたら2回に分けて追いつく
assert rotation_dates("2026-12-17", "2026-12-19") == ["2026-12-18", "2026-12-19"]
assert rotation_dates("2026-11-01", "2026-12-18") == ["2026-12-12", "2026-12-13"]  # 長く止まっていたら1周分だけ
with tempfile.TemporaryDirectory() as _d:
    _g32 = types.SimpleNamespace(prices_dir=Path(_d))
    _m32 = [{"slug": f"m{i}"} for i in range(200)]
    _due = lambda days: {m["slug"] for m in _m32 if due_today(m, _g32, "2026-12-18", days)}
    assert _due(["2026-12-17", "2026-12-18"]) == _due(["2026-12-17"]) | _due(["2026-12-18"]) > _due(["2026-12-18"])
    _rep = Path(_d) / "r.md"
    write_report([], "2026-12-18", 1, 0, path=_rep, rotated="2026-12-17")
    assert load_runs(_rep)[0]["rotated"] == "2026-12-17"
print("OK32")

# 次の API までの待ち：直前の応答から INTERVAL 秒。写真選びなどにかかった時間は差し引き、過ぎていれば待たない
for spent, want in [(0, 2.0), (1.5, .5), (5, 0)]:
    with mock.patch.object(fetch_prices, "INTERVAL", 2.0), mock.patch.dict(fetch_prices.LAST, response=100.0), \
            mock.patch.object(fetch_prices.time, "monotonic", return_value=100.0 + spent), \
            mock.patch.object(fetch_prices.time, "sleep") as _s33:
        fetch_prices.pause()
        assert abs(_s33.call_args.args[0] - want) < 1e-9, spent
print("OK33")

# 小型の照明は店ごとの価格差が大きいので、相場外れの基準をゆるめる（LT-YS08-L の実際の価格。2026-12-17）
_light = Genre(GENRES / "light")
_hits34 = [{"name": f"オーム電機 LT-YS08-L LEDミニシーリングライト {i}", "price": p, "inStock": True}
           for i, p in enumerate([1490, 1728, 1796, 1854, 1904, 1906, 1918, 2063, 2071, 2244, 2251, 2400, 2468, 2470, 2508, 2570, 2932, 7040, 7240, 7520])]
_m34 = {"model": "LT-YS08-L", "maker": "オーム電機", "annual_kwh": 12}
assert fetch_prices.pick_for_genre(_hits34, _m34, _light)["price"] == 1490
assert pick_cheapest(_hits34, "LT-YS08-L", [], outlier_ratio=.7)["price"] == 1728  # 共通の0.7だと、正しい最安値を捨てる
print("OK34")

# 定期取得の点検で見つけた誤り（実際の商品名。2026-12-17）
for name, model, url, want in [
    ("三菱 MSZ-GE3625-W エアコン 12畳 MSZ-GE3626-Wの前型番 ☆2", "MSZ-GE3626", "", False),
    ("三菱 MSZ-GE3625-W エアコン 12畳 MSZ-GE3626-Wの前型番 ☆2", "MSZ-GE3625", "", True),
    ("[RAS-VJ2826S (W)/(C)]日立 ルームエアコン 10畳程度〈RAS-VJ2825S(W)/(C)の後継品〉", "RAS-VJ2825S", "", False),
    ("[RAS-VJ2826S (W)/(C)]日立 ルームエアコン 10畳程度〈RAS-VJ2825S(W)/(C)の後継品〉", "RAS-VJ2826S", "", True),
    ("ダイキン エアコン S365ATES 単100V S365ATEV 単200V 直結 12畳", "S365ATEV", "", False),
    ("ダイキン エアコン S365ATEV 単相200V 12畳 (単相100Vでは使えません)", "S365ATEV", "", True),
    ("冷蔵庫 GR-W41GK-WU 【生産完了品】", "GR-W41GK", "https://store.shopping.yahoo.co.jp/y-sofmap/2000523424022.html", False),
    ("家電セット 2点 冷蔵庫 162L 洗濯機 4.5kg HR-D16F HW-K45L ハイセンス", "HW-K45L", "", False),
    ("冷蔵庫 GR-W41GK-WU", "GR-W41GK", "https://store.shopping.yahoo.co.jp/y-sofmap/4904530139086.html", True),
]:
    got = pick_cheapest([{"name": name, "price": 100000, "inStock": True, "url": url}], model, [])
    assert bool(got) == want, (name, model)
print("OK35")

# 相場より安くても、別の業者が近い価格で売っていれば正しい価格とみなす（DLBN821 の実例。2026-12-17）
def _h36(name, price, shop):
    return {"name": name + " DLBN821", "price": price, "inStock": True, "seller": {"name": shop}}


_high36 = [_h36(f"温水洗浄便座 {i}", p, f"店{i}") for i, p in enumerate([29980, 29980, 30580, 31000, 32000])]
_a36, _b36 = _h36("アサヒ衛陶 便座", 20950, "A店"), _h36("サンウォッシュ", 21259, "B店")
_pick36 = lambda low: pick_cheapest(low + _high36, "DLBN821", [], outlier_ratio=.7)["price"]
assert _pick36([_a36, _b36]) == 20950
assert _pick36([_a36]) == 29980  # 1件だけなら相場外れ
assert _pick36([_a36, dict(_a36, seller={"name": "A店 2号店"})]) == 29980  # 商品名が同じ＝同じ業者の別の店
assert _pick36([_a36, dict(_b36, price=20900, seller={"name": "A店"})]) == 29980  # 同じ店の別の出品
assert _pick36([_h36("便座", 17000, "A店"), _b36]) == 21259  # 価格が離れている17,000円は捨てる
assert _pick36([_h36("便座", 9000, "A店"), _h36("洗浄便座", 9100, "B店")]) == 29980  # 中央値の半分未満は認めない
print("OK36")

# API のエラー文に Client ID（URL の appid）を出さない。公開の Actions のログに残るため（2026-12-17）
import fetch_prices as _fp37
import requests as _rq37


class _Bad37:
    status_code, ok = 400, False


def _fail37(*a, **k):
    raise _rq37.ConnectionError("https://example.test/?appid=SECRET")


_get37 = _rq37.get
for _fake in (lambda *a, **k: _Bad37(), _fail37):
    _rq37.get = _fake
    try:
        _fp37.search({"appid": "SECRET"})
        raise AssertionError("例外になるはず")
    except RuntimeError as e:
        assert "SECRET" not in str(e)
    finally:
        _rq37.get = _get37
print("OK37")

# Yahoo!のリンク：VC の ID があれば API が返すものと同じ形で包む。包み済み・ほかのサイトはそのまま（2026-12-17）
from build_site import yahoo_url as _yu38

_aff38 = "https://ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=2&vc_url="
_u38 = "https://store.shopping.yahoo.co.jp/shop/fr-51w.html"
_w38 = _aff38 + "https%3A%2F%2Fstore.shopping.yahoo.co.jp%2Fshop%2Ffr-51w.html"
assert _yu38(_u38, _aff38) == _w38
assert _yu38(_w38, _aff38) == _w38
assert _yu38(_u38, "") == _u38
assert _yu38("https://example.com/", _aff38) == "https://example.com/"
assert _yu38(None, _aff38) is None
print("OK38")

# 冷蔵庫：商品名の容量が登録の1.8倍以上なら別の機種の出品（2026-12-17 ニトリ GZ2G01）
from fetch_prices import is_much_larger as _ml39

assert _ml39("冷蔵庫 371L 4ドア ファン式 冷凍冷蔵庫 (GZ2G01 ホワイト)", 160, 1.8)
assert not _ml39("冷蔵庫 160L 2ドア GZ2G01", 160, 1.8)
assert not _ml39("三菱 冷蔵庫(201〜599L) MR-CX27N-H", 272, 1.8)
assert not _ml39("アクア 冷凍庫(〜150L) AQF-SFA8R-K ファン式冷凍庫 76L", 76, 1.8)
assert not _ml39("冷凍庫(～150L) AQF-SFA8R-K", 76, 1.8)
assert not _ml39("大容量 冷凍室97L 冷蔵庫 HM2G01", 371, 1.8)
assert not _ml39("アクア AQR-S26A-DS 3ドア 冷蔵庫 362 L", 262, 1.8)
# 小さいほうの食い違い（2026-12-26 GZ2G01 の型番で46L・1ドアの出品）。部屋ごとの容量だけの商品名は残す
from fetch_prices import is_much_smaller as _ms39

assert _ms39("46L 直冷式 1ドア冷蔵庫(GZ2G01  ホワイト)(リサイクル回収あり) ニトリ", 160, 1.8)
assert not _ms39("冷蔵庫 160L 2ドア GZ2G01", 160, 1.8)
assert not _ms39("大容量 冷凍室97L 冷蔵庫 HM2G01", 371, 1.8)
assert not _ms39("ハイセンス 冷凍冷蔵庫 162L 冷蔵室113L 冷凍室49L HR-D16FB", 162, 1.8)
assert not _ms39("冷蔵庫(〜150L) GZ2G01", 371, 1.8)
assert not _ms39("ニトリ 2ドア冷蔵庫 GZ2G01", 160, 1.8)
print("OK39")

# 型番に3桁の枝番を付けた部品の品番と、型番だけを並べた部品の出品（2026-12-18 日立の炊飯器の蒸気口）と、外箱破損
from fetch_prices import is_part_listing as _pl40, is_restricted as _ir40

assert _pl40("【●在庫あり!】 【〇】 RZ-V100DM-002 RZ-V100DM 日立 炊飯器 クチクミ(ジョウキコウR) 002 【純正品・新品】", ["RZ-V100DM"])
assert _pl40("(在庫あり)RZ-W100DM RZ-W100DM-003 日立 炊飯器 クチクミ(ジョウキコウ) 003", ["RZ-W100DM"])
assert not _pl40("日立 炊飯器 RZ-V100DM-K 5.5合", ["RZ-V100DM"])
assert not _pl40("杉半 瞬間式 HY-003S 温水洗浄便座", ["HY-003S"])
assert _ir40("【外箱破損/在庫あり】SHARP 過熱水蒸気オーブンレンジ RE-WF232-B")
print("OK40")

# 照明の「補修用セード」は部品なので使わない（2026-12-18。商品名に畳数があり、本体とみなされていた）
from fetch_prices import matching_for_genre as _mg41

_h41 = lambda name: [{"name": name, "price": 5500, "url": "https://example.com/x", "seller": {"name": "店"}}]
_m41 = {"maker": "ホタルクス", "model": "HLDZ12203", "variants": "HLDZ12203", "tatami": "～12畳", "annual_kwh": 90.0, "lumen": 5000}
assert not _mg41(_h41("ホタルクス LEDシーリングライト 12畳 HLDZ12203(補修用セード)メーカー純正保守用セード"), _m41, _gs["light"])
assert _mg41(_h41("ホタルクス LEDシーリングライト 12畳 HLDZ12203 調光 リモコン付き"), _m41, _gs["light"])
print("OK41")

# エコキュート：型番の後ろの英字の枝番（-BS＝耐塩害、-K＝寒冷地用）は別機種。工事費込み・法人向け・地域限定の出品は使わない（2026-12-18）
from common import in_where as _iw42

_h42 = lambda name, price=263800: [{"name": name, "price": price, "url": "https://example.com/x", "seller": {"name": "店"}}]
_m42 = {"maker": "三菱電機", "model": "SRT-S377U", "variants": "SRT-S377U", "tank_l": 370, "cold_region": "一般地用", "annual_kwh": 1280.0}
_e42 = _gs["ecocute"]
assert _mg41(_h42("【SRT-S377U】三菱 エコキュート370L フルオートタイプ ※リモコン別売本体のみ ※全国取付工事相談可（旧品番:SRT-S376U）"), _m42, _e42)
assert _mg41(_h42("三菱 SRT-S377U+RMCB-F6SE エコキュート 370L リモコンセット"), _m42, _e42)
assert not _mg41(_h42("三菱 エコキュート 商品・製品のみ SRT-S377U-BS 370L フルオートタイプ 塩害地仕様 家庭用"), _m42, _e42)
assert _mg41(_h42("三菱 エコキュート 商品・製品のみ SRT-S377U-BS 370L フルオートタイプ 塩害地仕様 家庭用"),
             dict(_m42, model="SRT-S377U-BS", variants="SRT-S377U-BS"), _e42)
for _n in ("【交換工事費込み】三菱電機 SRT-S377U エコキュート 撤去費込み ※補助金適用後の金額", "【法人名必須】【SRT-S377U】三菱 エコキュート",
           "【近畿2府4県限定!SRT-S377U】三菱エコキュート", "エコキュート SRT-S377U 本体のみ ●ない場合は後継品にて対応"):
    assert not _mg41(_h42(_n), _m42, _e42), _n
_c42 = {"where": {"field": "cold_region", "value": "寒冷地用"}}
assert _iw42(_c42, {"cold_region": "寒冷地用"}.get) and not _iw42(_c42, _m42.get)
print("OK42")

# まとめ売りの出品は、1個の価格で比べる LED電球では使わない（2026-12-18）
from fetch_prices import is_multi_pack as _mp43, query_names as _qn43

for _n in ("LED電球 2個セット LDA7N-G-6T6", "10個セット NVC LDA4L-G-E17/K40AR", "LED電球 E17 2個パック", "OHM LDA4L-G AG58 2P", "LDA7L-G/K60V1 ×10"):
    assert _mp43(_n), _n
for _n in ("東芝 LED電球 LDA7L-G/K60V1 (1個)", "LDA7N-G-6T6 E26 60形 810lm", "LDA7D-G/K6 2個以上で送料無料", "NVC A形 40W相当 2700K E17 LDA4L-G-E17/K40AR",
           "パナソニック LDA7D-G/K6 7.0W 60形 LDA7DGK6"):
    assert not _mp43(_n), _n
assert _qn43({"model": "LDA4L-GAG58", "query": "LDA4L-G AG58"}, {"search": {}}) == ["LDA4L-G AG58"]
assert _qn43({"model": "SRT-S377U"}, {"search": {}}) == ["SRT-S377U"]
print("OK43")

# 「未使用/パネル付き」（転売店の未使用品）・「箱悪特価」・「配送/設置エリア 東京23区 限定」（設置料込み）の出品は使わない（2026-12-18）
from fetch_prices import is_restricted as _ir44

assert _ir44("【未使用/パネル付き】DAIKIN/ダイキン ルームエアコン S226ATSS-F(F226ATSSW + R226ASS + BCF403A-F) 主に6畳用")
assert _ir44("【箱悪特価】【新品未使用・メーカー保証あり】CS-226DJ-W Panasonic ルームエアコン")
assert _ir44("[配送/設置エリア 東京23区 限定]パナソニック NA-LX129DL-W 洗濯乾燥機 左開き[標準設置料込]")
assert not _ir44("【新品未使用・メーカー保証あり】CS-226DJ-W Panasonic ルームエアコン")
assert not _ir44("【東京23区限定 送料/基本設置/引取りも無料】アクア AQF-DFA15B-W 冷凍庫 145L【全国配送】")
assert not _ir44("待機電力 未使用時 0.5W 冷蔵庫")
print("OK44")

# 機種ページの価格推移の折れ線グラフ（SVG）。2日分未満なら出さない（2026-12-18）
from build_site import price_chart_svg as _pc45

assert _pc45([]) == "" and _pc45([{"date": "2026-12-01", "price": 50000}, {"date": "2026-12-02", "price": None}]) == ""
_s45 = _pc45([{"date": "2026-12-01", "price": 52000}, {"date": "2026-12-02", "price": 49800},
              {"date": "2026-12-05", "price": 51000}])
assert _s45.startswith("<svg") and _s45.endswith("</svg>") and "<polyline" in _s45
assert "52,000円" in _s45 and "49,800円" in _s45 and "12/1" in _s45 and "12/5" in _s45
assert _s45.count("<circle") == 2  # 最安値と最新値
_pts45 = [tuple(map(float, p.split(","))) for p in _s45.split('points="')[1].split('"')[0].split()]
assert _pts45[1][1] > _pts45[0][1] and _pts45[2][0] - _pts45[1][0] > (_pts45[1][0] - _pts45[0][0]) * 2.9  # 安いほど下、取得のない日は間を空ける
assert _pc45([{"date": "2026-12-01", "price": 30000}, {"date": "2026-12-02", "price": 30000}]).count("<circle") == 1
print("OK45")

# 機種ページの構造化データ（Product＋AggregateOffer）：lowPrice は最新の最安値。Offer だと「販売者のリスティング」扱いになる
# ため AggregateOffer にした（2026-12-20）。価格のない機種は出さない。評価・画像は付けない（2026-12-18）
from build_site import product_ld as _pl46

_m46 = {"maker": "アイリスオーヤマ", "model": "AF162", "slug": "af162",
        "latest": {"price": 38280, "date": "2026-12-18", "shop": "店",
                   "url": "https://ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=2&vc_url=https%3A%2F%2Fstore.shopping.yahoo.co.jp%2Fshop%2F1.html"}}
_p46 = _pl46("https://example.com", "reizouko", _m46)
assert _p46["@type"] == "Product" and _p46["name"] == "アイリスオーヤマ AF162" and "aggregateRating" not in _p46 and "review" not in _p46
assert _p46["url"] == "https://example.com/reizouko/models/af162.html"
_o46 = _p46["offers"]
assert _o46 == {"@type": "AggregateOffer", "lowPrice": 38280, "priceCurrency": "JPY"}
assert "image" not in _p46
assert _pl46("https://example.com", "reizouko", dict(_m46, latest=None)) is None
print("OK46")

# サイトの点検（check_site.py）：h1 は1つ、見出しの段を飛ばさない、img には alt（飾りは alt=""）（2026-12-18）
from check_site import check_page as _cp47, strip_code as _sc47

assert _cp47('<h1>a</h1><h2>b</h2><h3>c</h3><h2>d</h2><img src="x" alt="">') == []
assert _cp47('<h2>b</h2>') == ["h1 が0個"]
assert _cp47('<h1>a</h1><h1>b</h1>') == ["h1 が2個"]
assert _cp47('<h1>a</h1><h3>c</h3>') == ["見出しが h1 から h3 に飛ぶ"]
assert _cp47('<h1>a</h1><img src="x">') == ["alt のない img"]
assert _cp47(_sc47('<h1>a</h1><script>const s = "<h1>";</script><!-- <h1> -->')) == []
print("OK47")

# トップページの値下がり：下落率の大きい順に、1ジャンル HOME_DROPS_PER_GENRE 機種まで（2026-12-18）
from build_site import home_top_drops as _htd48


class _G48:
    def __init__(self, i):
        self.id = i


_a48, _b48 = _G48("a"), _G48("b")
_p48 = [(_a48, {"n": 1, "drop": {"rate": 0.3}}), (_a48, {"n": 2, "drop": {"rate": 0.2}}), (_a48, {"n": 3, "drop": {"rate": 0.25}}),
        (_b48, {"n": 4, "drop": {"rate": 0.05}})]
assert [m["n"] for _, m in _htd48(_p48, n=6, per_genre=2)] == [1, 3, 4]
assert [m["n"] for _, m in _htd48(_p48, n=2, per_genre=2)] == [1, 3] and _htd48([], 6, 2) == []
print("OK48")

# 買い替えの比較：エコキュートは少人数仕様を除き、寒冷地用かどうかで区分を分ける。電球は W×2,000時間（2026-12-18）
import make_kaikae as _mk49

_d49 = Path(tempfile.mkdtemp())
_h49 = ["メーカーまたはブランド", "機種名(型番)", "省エネラベリング制度・目標年度", "給湯(保温)モード消費電力量(kWh)", "貯湯容量(L)",
        "少人数仕様", "寒冷地仕様", "本サイト掲載日"]
_r49 = [["A", "X1", "2025", "1,450", "370", "-", "-", "2021年05月01日"], ["A", "X2", "2025", "1,900", "370", "-", "○", "2022年05月01日"],
        ["A", "X3", "2025", "1,000", "370", "○", "-", "2021年05月01日"], ["A", "X4", "2025", "1,389", "370", "-", "-", "2026年01月10日"]]
(_d49 / "ecocute.csv").write_bytes(("\n".join(",".join(f'"{v}"' for v in r) for r in [_h49] + _r49) + "\n").encode("cp932"))
_mk49.CSV_DIR = _d49
_cat49 = next(c for c in _mk49.CATEGORIES if c["id"] == "ecocute")
_rows49, _t49, _ = _mk49.load_rows(_cat49)
assert _t49 == "2025" and sorted(k for k, *_ in _rows49["old"]) == [1450.0, 1900.0] and [k for k, *_ in _rows49["new"]] == [1389.0]
assert {k: w["cold_region"] for k, s, w in _rows49["old"]} == {1450.0: "一般地用", 1900.0: "寒冷地用"}
print("OK49")

# となりの区分へのリンクは、価格のある機種がある区分だけ（空の区分ページに案内しない。2026-12-18）
from build_site import priced_neighbors as _pn50

_cs50 = [{"id": "a", "ranked": [1]}, {"id": "b", "ranked": []}, {"id": "c", "ranked": [1]}, {"id": "d", "ranked": []}]
assert [x and x["id"] for x in _pn50(_cs50, 0)] == [None, "c"]
assert [x and x["id"] for x in _pn50(_cs50, 1)] == ["a", "c"]
assert [x and x["id"] for x in _pn50(_cs50, 2)] == ["a", None]
assert [x and x["id"] for x in _pn50(_cs50, 3)] == ["c", None]
print("OK50")

# 値下がりは同じ出品（URL。報酬付きリンクは中の商品URL）の価格だけで比べる。最安値の店が替わっただけでは数えない（2026-12-18）
from build_site import price_drop as _pd51

_v51 = "https://ck.jp.ap.valuecommerce.com/servlet/referral?sid=1&pid=2&vc_url=https%3A%2F%2Fstore.shopping.yahoo.co.jp%2Fa%2Fx.html"
_h51 = [{"date": "2026-12-15", "price": 30000, "url": "https://store.shopping.yahoo.co.jp/b/x.html"},
        {"date": "2026-12-16", "price": 25000, "url": "https://store.shopping.yahoo.co.jp/a/x.html"},
        {"date": "2026-12-17", "price": 24000, "url": "https://store.shopping.yahoo.co.jp/a/x.html"}]
_l51 = {"date": "2026-12-18", "price": 20000, "url": _v51}
_d51 = _pd51(_h51 + [_l51], _l51)
assert _d51 and _d51["prev"] == 25000 and _d51["drop"] == 5000  # 別の店の30,000円とは比べない
_l51b = {"date": "2026-12-18", "price": 20000, "url": "https://store.shopping.yahoo.co.jp/c/x.html"}
assert _pd51(_h51 + [_l51b], _l51b) is None  # 店が替わっただけ
assert _pd51(_h51, {"date": "2026-12-18", "price": 20000}) is None  # URL がない
print("OK51")

# サイトマップの lastmod は実際に中身が変わった日（機種＝最新の価格の日付）。なければ既定値（2026-12-18）
from build_site import sitemap_xml as _sx52

_x52 = _sx52("https://e.com", ["", "a/models/x.html"], {"a/models/x.html": "2026-12-10"}, "2026-12-18")
assert "<loc>https://e.com/a/models/x.html</loc><lastmod>2026-12-10</lastmod>" in _x52
assert "<loc>https://e.com/</loc><lastmod>2026-12-18</lastmod>" in _x52
print("OK52")

# サイトマップは種類ごとに分け、sitemap.xml はその一覧（lastmod は中の最新。2026-12-25）
from build_site import sitemap_files as _sf52, sitemap_group as _sg52

assert [_sg52(u) for u in ("", "about.html", "aircon/", "aircon/erabikata.html", "aircon/class/k22.html",
                           "aircon/models/x.html", "aircon/maker/daikin.html", "maker/", "maker/panasonic.html",
                           "reizouko/haba/60.html", "tv/line/a.html", "tv/chigai/a-b.html", "tv/spec/oled.html",
                           "tv/unknown/x.html")] == [
    "guide", "guide", "genre", "genre", "class", "models", "maker", "maker", "maker", "size", "line",
    "chigai", "spec", "genre"]
_f52 = _sf52("https://e.com", ["", "a/models/x.html", "a/models/y.html"],
             {"a/models/x.html": "2026-12-10", "a/models/y.html": "2026-12-12"}, "2026-12-18")
assert set(_f52) == {"sitemap.xml", "sitemap-guide.xml", "sitemap-models.xml"}
assert "<sitemapindex" in _f52["sitemap.xml"]
assert "<loc>https://e.com/sitemap-models.xml</loc><lastmod>2026-12-12</lastmod>" in _f52["sitemap.xml"]
assert "<loc>https://e.com/a/models/y.html</loc>" in _f52["sitemap-models.xml"]
assert "a/models" not in _f52["sitemap-guide.xml"]
print("サイトマップの分割 OK")

import unicodedata  # noqa: E402
from fetch_prices import is_restricted  # noqa: E402

# 「関東地域限定送付」（届け先が一部の地域だけ）の出品は使わない。「地域限定送料無料」は送料の話なので使う（2026-12-19）
assert is_restricted(unicodedata.normalize("NFKC", "【関東地域限定送付】在庫あり！三菱電機「MSZ-GV5625S-W」18畳エアコン2025年型"))
assert not is_restricted(unicodedata.normalize("NFKC", "[取寄品][地域限定送料無料]富士通ゼネラル■AS-C405S-W■ホワイト"))
assert not is_restricted(unicodedata.normalize("NFKC", "【関東指定エリア 基本設置/引取りも無料】シャープ ES-GE6K-W"))
assert not is_restricted(unicodedata.normalize("NFKC", "三菱 冷蔵庫 3ドア 272L MR-CX27M[W]マットホワイト[Aエリア限定配送]"))
print("地域限定送付 OK")

# これまで続けて最安値だった出品は、ほかの安い店が消えて中央値が上がっても相場外れとして捨てない（65Z770R。2026-12-21）
from fetch_prices import known_listings, matching  # noqa: E402

_u54 = "https://store.shopping.yahoo.co.jp/a/x.html"
_e54 = [{"date": d, "price": 179060, "url": _v51} for d in ("2026-12-19", "2026-12-20")]
_h54 = [{"name": f"レグザ 65Z770R {i}", "price": p, "url": u, "inStock": True}
        for i, (p, u) in enumerate([(179060, _u54), (275000, "b"), (290000, "c")])]
_low54 = lambda hits, hist, day="2026-12-21": min(h["price"] for h in matching(
    hits, "65Z770R", [], outlier_ratio=.7, known=known_listings(hist, day)))
assert _low54(_h54, []) == 275000  # 記録がなければ今までどおり捨てる
assert _low54(_h54, _e54[:1]) == 275000  # 1日だけの記録では残さない
assert _low54(_h54, _e54) == 179060
assert _low54([dict(_h54[0], price=150000)] + _h54[1:], _e54) == 275000  # 急に安くなったら残さない
assert _low54(_h54, _e54, "2027-01-20") == 275000  # 古い記録は使わない
print("OK54")

# 届け先が関東だけの出品・本体に傷みのある出品は使わない。「首都圏限定送料無料」は送料の話なので使う（2026-12-21）
for _n, _want in [("Panasonic 【関東限定】【標準配送設置無料】NR-F65WX1-X冷凍冷蔵庫", True), ("Haier 冷凍庫 JF-NU82B[W]ホワイト[関東1都3県限定]", True),
                  ("【底板破損あり】Panasonic NE-UBS10C-W-D3 スチームオーブンレンジ", True),
                  ("[取寄品][首都圏限定送料無料]東芝■RAS-2515TM-W■", False),
                  # 本体の凹み品・キズありも使わない。「タキズミ」「傷がつきにくい」は使う（2026-12-25 冷凍庫 MF-U12K）
                  ("【凹み品】三菱電機 冷凍庫 1ドア MF-U12K-W 右開き", True), ("本体キズあり パナソニック NR-FZ120D", True),
                  ("○[即納在庫有り] GD12283 タキズミ 瀧住 TAKIZUMI LEDシーリングライト", False), ("傷がつきにくいガラス トップ AW-10GM3", False)]:
    assert is_restricted(unicodedata.normalize("NFKC", _n)) is _want, _n
# 「（SCS-T160S の先代モデル）… SCS-T160」は旧型の出品
_t55 = [{"name": "( SCS-T160S の先代モデル)温水洗浄便座 SCS-T160 東芝", "price": 19855, "url": "x", "inStock": True}]
assert not matching(_t55, "SCS-T160S", []) and matching(_t55, "SCS-T160", [])
print("OK55")

# 最近の最安値以上の出品は、高い転売の出品で中央値が上がっても相場外れとして捨てない（JB-SS51A。2026-12-22）
from fetch_prices import recent_low_price  # noqa: E402

_h56 = [{"name": f"Haier JB-SS51A 温水洗浄便座 {i}", "price": p, "url": str(i), "inStock": True}
        for i, p in enumerate([29220, 48421, 54670])]
_e56 = [{"date": "2026-12-20", "price": 17279, "url": "z"}]
_low56 = lambda hist, hits=_h56, day="2026-12-22": min(h["price"] for h in matching(
    hits, "JB-SS51A", [], outlier_ratio=.7, recent_low=recent_low_price(hist, day)))
assert recent_low_price(_e56, "2026-12-22") == 17279 and recent_low_price(_e56, "2027-01-20") is None
assert _low56([]) == 48421  # 記録がなければ今までどおり捨てる
assert _low56(_e56) == 29220
assert _low56([dict(_e56[0], price=30000)]) == 48421  # 前より安い出品は今までどおり判定する
assert _low56(_e56, [dict(_h56[0], price=20000)] + _h56[1:]) == 48421  # 中央値の半分未満は認めない
assert _low56(_e56, day="2027-01-20") == 48421  # 古い記録は使わない
print("OK56")

# 括弧で終わる型番は「(SL)A」（後継機）に一致させない。「-13A」は都市ガス用の印で、部品の枝番ではない（2026-12-21）
_m56 = lambda name, model: bool(matching([{"name": name, "price": 20000, "url": "x", "inStock": True}], model, []))
assert not _m56("都市ガス(12A/13A) リンナイ【RTS-336-2FTS(SL)A-R】ガステーブルコンロ", "RTS-336-2FTS(SL)")
assert _m56("都市ガス(12A/13A) リンナイ【RTS-336-2FTS(SL)A-R】ガステーブルコンロ", "RTS-336-2FTS(SL)A")
assert _m56("リンナイ テーブルコンロ RTS-336-2FTS(SL)-L-13A 2口コンロ", "RTS-336-2FTS(SL)")
assert _m56("リンナイ 据え置きガスコンロ KG67BER-13A", "KG67BER") and _m56("リンナイ KG64-2HSL-12A13A", "KG64-2HSL")
assert not _m56("日立 冷蔵庫 R-VW57V-003 棚", "R-VW57V") and not _m56("リンナイ KG67BER-130", "KG67BER")
assert not _m56("法人配送限定品 KG67BKR-13A 都市ガス用 右強火力 リンナイ ガスコンロ", "KG67BKR")
print("OK56")

# メーカー公式ショップの出品は、転売店の高い価格で相場が上がっていても捨てない。ほかの店・ほかのメーカーなら捨てる（2026-12-21）
def _pick57(shop, price, makers):
    low = [{"name": "アイリスオーヤマ 炊飯器 RC-IF50-B", "price": price, "url": "x", "inStock": True, "seller": {"name": shop}}]
    high = [{"name": f"炊飯器 RC-IF50-B {i}", "price": p, "url": f"y{i}", "inStock": True, "seller": {"name": f"店{i}"}}
            for i, p in enumerate((40000, 45236, 49800, 49800, 49800))]
    return pick_cheapest(low + high, "RC-IF50", [], outlier_ratio=.7, makers=makers)["price"]
assert _pick57("アイリスプラザ Yahoo!店", 19800, ["アイリスオーヤマ"]) == 19800
assert _pick57("別の店", 19800, ["アイリスオーヤマ"]) == 40000
assert _pick57("アイリスプラザ Yahoo!店", 19800, ["シャープ"]) == 40000
assert _pick57("アイリスプラザ Yahoo!店", 9000, ["アイリスオーヤマ"]) == 40000  # 部品の価格
print("OK57")

# 買い替えの計算欄：本体価格と消費電力量のどちらかで勝る機種だけを残す。ガス・使用回数・W換算のジャンルは入れない（2026-12-21）
from build_site import swap_data as _sw58
class _G58(dict):  # 電気のジャンル
    id = "x"
    def __init__(self, **k): super().__init__(default_unit_price_yen_per_kwh=31, **k)
_m58 = [dict(maker="A", model=n, slug=n, latest={"price": p}, annual_kwh=k)
        for n, p, k in (("a", 100, 300), ("b", 200, 310), ("c", 200, 250), ("d", 300, 250), ("e", 400, 200))]
_c58 = [{"label": "小", "ranked": _m58}, {"label": "大", "ranked": []}]
_r58 = _sw58([(_G58(name="冷蔵庫", default_years=13), _c58)])
assert [x[1] for x in _r58[0]["c"][0]["m"]] == ["a", "c", "e"] and len(_r58[0]["c"]) == 1, _r58
assert _sw58([(_G58(name="食洗機", default_years=6, usage={"kwh_field": "k"}), _c58)]) == []
assert _sw58([(_G58(name="照明", default_years=10, catalog_csv={"annual_kwh_from_watts": 2000}), _c58)]) == []
print("OK58")

# 仕様での絞り込み：値のない機種・数値・それ以外の値の名前と、選んでも変わらない項目を出さないこと（2026-12-22）
from build_site import filter_label as _fl59, page_filters as _pf59
_f59 = {"filters": [{"key": "oven", "all": "全部", "options": {"0": "レンジのみ"}, "other": "オーブンつき"},
                    {"key": "oled", "all": "液晶・有機EL", "options": {"": "液晶", "有機EL": "有機EL"}},
                    {"key": "sealed", "all": "指定なし", "options": {"対応": "密閉器具対応"}}]}
_m59 = [{"oven": 0.0, "oled": "", "sealed": "対応"}, {"oven": 14.0, "oled": "", "sealed": ""}, {"oven": None, "oled": "", "sealed": ""}]
for m in _m59:
    m["flt"] = [_fl59(f, m) for f in _f59["filters"]]
assert [m["flt"] for m in _m59] == [["レンジのみ", "液晶", "密閉器具対応"], ["オーブンつき", "液晶", ""], ["", "液晶", ""]], _m59
assert _pf59(_f59, _m59) == [(0, "全部", ["レンジのみ", "オーブンつき"]), (2, "指定なし", ["密閉器具対応"])]
assert _pf59({}, _m59) == [] and _pf59(_f59, []) == []
print("OK59")
_t59 = {"key": "toning", "all": "", "options": {"○": "調色できる"}, "nickname": {"調色": "調色できる"}}
assert _fl59(_t59, {"toning": "", "nickname": "シーリング 調光調色"}) == "調色できる" and _fl59(_t59, {"toning": "", "nickname": None}) == ""

# 冷蔵庫の仕様の記入：大きさと電力量が同じ登録だけを使い、食い違い・ドア1枚の観音開きは空欄、ほかの列は変えない（2026-12-22）
import csv as _csv60, tempfile as _tf60, pathlib as _pl60
from import_csv import fill_specs as _fs60
class _G60(dict):
    id = "t"
    cfg = property(lambda s: dict(s))
_d60 = _pl60.Path(_tf60.mkdtemp())
_h60 = ["メーカーまたはブランド", "製品愛称", "機種名(型番)", "多段階評価点", "本サイト掲載日", "L", "kWh", "ドア", "氷", "観音"]
_r60 = [["A", "", "AA-1-W", "", "2020年1月1日", "400", "300", "6", "○", "○"], ["A", "", "AA-1-W", "", "2020年1月1日", "300", "300", "2", "-", "-"],
        ["A", "", "BB-1", "", "2020年1月1日", "50", "100", "1", "-", "○"],
        ["A", "", "CC-1-W", "", "2020年1月1日", "200", "250", "3", "○", "-"], ["A", "", "CC-1-H", "", "2020年1月1日", "200", "250", "3", "-", "-"]]
with open(_d60 / "a.csv", "w", encoding="cp932", newline="") as f:
    _csv60.writer(f).writerows([_h60] + _r60)
(_d60 / "models.csv").write_text("maker,model,capacity_l,annual_kwh,doors,checked_on,variants\nA,AA-1,400,300,,x,AA-1-W\nA,BB-1,50,100,,x,\n"
                                 "A,CC-1,200,250,,x,CC-1-W CC-1-H\nA,ZZ-9,100,100,2,x,\n", encoding="utf-8")
_g60 = _G60(class_field="capacity_l", specs=[{"key": "capacity_l", "type": "int"}, {"key": "doors", "type": "int"}], catalog_csv={
    "fields": {"capacity_l": "L", "annual_kwh": "kWh"}, "fill_fields": {"doors": "ドア", "ice": "氷", "french": "観音"},
    "value_map": {k: {"○": "あり", "-": "なし"} for k in ("ice", "french")}})
_g60.models_csv = _d60 / "models.csv"
_fs60(_g60, _d60 / "a.csv")
_o60 = [(r["model"], r["doors"], r["ice"], r["french"], r["checked_on"]) for r in _csv60.DictReader(open(_g60.models_csv, encoding="utf-8"))]
assert _o60 == [("AA-1", "6", "あり", "あり", "x"), ("BB-1", "1", "なし", "", "x"), ("CC-1", "3", "", "なし", "x"), ("ZZ-9", "2", "", "", "x")], _o60
print("OK60")

# 機種ページの比べる欄の仕様：年間消費電力量・備考・どの機種にも値がない項目は出さず、値がない機種は空文字（2026-12-22）
from build_site import spec_rows as _sr61
_s61 = [{"key": "capacity_l", "label": "容量", "unit": "L"}, {"key": "annual_kwh", "label": "年間", "unit": "kWh"},
        {"key": "ice", "label": "自動製氷"}, {"key": "stars", "label": "評価点"}, {"key": "note", "label": "備考"}]
_r61 = _sr61(_s61, [{"capacity_l": 365.0, "annual_kwh": 300.0, "ice": "あり", "stars": None, "note": "x"}, {"capacity_l": 0.0, "annual_kwh": 1.0, "ice": ""}])
assert _r61 == {"sp": [["容量", "L"], ["自動製氷", ""]], "sv": [["365", "あり"], ["0", ""]]}, _r61
print("OK61")

# 炊飯器：「炊飯器部品、アクセサリー」のカテゴリ（26269）の出品は、2万円を超える内釜でも本体の価格にしない（2026-12-23。NW-JY18 に内釜 B580-6B が一致した）
_h62 = lambda name, cat, price=21498: [{"name": name, "price": price, "url": "https://example.com/x", "seller": {"name": "店"},
                                         "genreCategory": {"id": cat, "name": "x"}}]
_m62 = {"maker": "ZOJIRUSHI", "model": "NW-JY18", "variants": "NW-JY18", "capacity_l": 1.8, "annual_kwh": 120.5}
assert not _mg41(_h62("象印 炊飯器用 1升用 NW-JW18 NW-JX18 NW-JY18 なべ B580-6B", 26269), _m62, _gs["rice"])
assert _mg41(_h62("象印 炊飯器 圧力IH 1升 NW-JY18-BA", 2000), _m62, _gs["rice"])
print("OK62")

# 照明：取り込みで「-LC」「-HL」などの2文字の枝番を除いた型番は、別の枝番（-DLD・-U2）の出品に使わない（2026-12-23。
# NLEH10002E（登録は調光・調色の -LC）に調光だけの NLEH10002E-DLD、SCL20N（-HL）に別の機種 SCL20N-U2 の価格が付いていた）
_m63 = {"maker": "東芝", "model": "NLEH10002E", "variants": "NLEH10002E-LC", "tatami": "～10畳", "annual_kwh": 69.8}
assert not _mg41(_h42("東芝 LEDシーリングライト 10畳用 調光 NLEH10002E-DLD 1個", 11308), _m63, _gs["light"])
assert _mg41(_h42("東芝 LEDシーリングライト 10畳用 調光・調色 NLEH10002E-LC", 12800), _m63, _gs["light"])
assert _mg41(_h42("東芝 LEDシーリングライト 10畳用 調光 NLEH10002E-DLD 1個", 11308),
             dict(_m63, model="NLEH10002E-DLD", variants="NLEH10002E-DLD"), _gs["light"])
_m63b = {"maker": "アイリスオーヤマ", "model": "SCL20N", "variants": "SCL20N-HL", "tatami": "～8畳", "annual_kwh": 32.2}
assert not _mg41(_h42("IRIS OHYAMA アイリスオーヤマ SCL20N-U2 LED小型シーリングライト 薄形タイプ 2000lm 昼白色", 3135), _m63b, _gs["light"])
print("OK63")

# 型番だけの検索が別の商品で埋まったときの再検索の語と、型番ごとの検索語（2026-12-23。50C55S は工具、NW-WA10 は部品、AI0312J は出品名が「AI03 12J」）
from fetch_prices import maker_query as _mq64, query_names as _qn64
assert _mq64({"maker": "ZOJIRUSHI", "model": "NW-WA10"}) == "象印 NW-WA10"
assert _mq64({"maker": "ハイセンス", "model": "50C55S"}) == "ハイセンス 50C55S"
assert _mq64({"maker": "APEX、QUALL", "model": "X-1"}) == "APEX X-1"
assert _mq64({"maker": "", "model": "X-1"}) is None
assert _qn64({"model": "AI0312J"}, _gs["light"]) == ["AI03 12J"]
assert _qn64({"model": "AI0312"}, _gs["light"]) == ["AI0312"]
print("OK64")

# 「広島・山口県配送限定」のように届け先が一部の県だけの出品は使わない。「ご自宅配送限定」「Aエリア限定配送」は使う（2026-12-23。エコキュート HE-S37LQS）
from fetch_prices import is_restricted as _ir65
for _n, _want in [("ダイキン [直送3]エコキュート Sシリーズ フルオート 370L HE-S37LQS アイボリー リモコン・脚部カバー付き【広島・山口県配送限定】【配送時間指定不可】", True),
                  ("アイリスオーヤマ 炊飯器 RC-MGA30-WH 【メーカー直送】【ご自宅配送限定】", False),
                  ("三菱 冷蔵庫 3ドア 272L MR-CX27M[W]マットホワイト[Aエリア限定配送]", False)]:
    assert _ir65(unicodedata.normalize("NFKC", _n)) is _want, _n
print("OK65")

# 同じシリーズの型番が3つ以上並ぶ選択式の商品も、並びの中に大きさ違いがあれば使わない（2026-12-23。5.5合と1升の JRI-H100K・JRI-H180K）
_n66 = unicodedata.normalize("NFKC", "タイガー 炊飯器 圧力IH 5合 一升 IH 5合炊き 土鍋 5.5合 一升炊き タイガー魔法瓶 一人暮らし JRI-H100K JRI-H100TP JRI-H180K").upper()
assert lists_sibling(_n66, ["JRI-H100K"])
assert lists_sibling(_n66, ["JRI-H180K"])
assert not lists_sibling("タイガー魔法瓶 圧力IH炊飯器 5.5合炊き JRI-H100K JRI-H100TP 炊飯機", ["JRI-H100K"])
assert not lists_sibling("タイガー魔法瓶 圧力IH炊飯器 5.5合炊き JRI-H100K JRI-H100TP 炊飯機", ["JRI-H100TP"])
print("OK66")

# 「在庫なし時後継品での出荷対応」の出品は、届くのが後継機のことがあるので使わない。「（旧型番）の後継品」は商品の説明なので使う（2026-12-23。便座 CW-KA21）
from fetch_prices import is_restricted as _ir67
for _n, _want in [("CW-KA21-BW1 INAX 温水洗浄便座 便座交換・温水便座（納期については下記 納期・配送をご確認ください）（在庫なし時後継品での出荷対応）", True),
                  ("コロナ エコキュート CHP-37AY5 ※在庫がない場合は後継品にて対応", True),
                  ("シャープ AC-22TFE エアコン 6畳 ルームエアコン FEシリーズ 単相100V (AC-22SFEの後継品)", False),
                  ("【凍結洗浄】2025年モデル【白くまくんMJ】6畳用 RAS-MJ2225S(W) 後継品番:RAS-MJ2226S(W)", False)]:
    assert _ir67(unicodedata.normalize("NFKC", _n)) is _want, _n
print("OK67")

# 「（現行品 （別の型番） でお届け）」の出品は、届くのが別の型番なので使わない（2026-12-25。便座 TCF4713R）
for _n, _want in [("TOTO ウォシュレットアプリコットF1 TCF4713R (現行品 TCF4714 でお届け)", True),
                  ("TOTO ウォシュレット TCF4713R #NW1 現行品", False),
                  ("TOTO 温水洗浄便座 アプリコット F1 TCF4713R #SC1 パステルアイボリー", False)]:
    assert _ir67(unicodedata.normalize("NFKC", _n)) is _want, _n
print("OK67b")

# 機種ページの h1 に添えるシリーズ名・大きさ・家電の名前（build_site.py の model_h1_sub）
from build_site import model_h1_sub as _h1s68  # noqa: E402
_g68 = {"name": "エアコン", "class_field": "cool_kw", "class_unit": "kW"}
_c68 = {"id": "k22", "label": "2.2kW（おもに6畳用）"}
assert _h1s68(_g68, {"maker": "三菱電機", "model": "X", "cool_kw": 2.2, "cls": _c68, "series": [{"name": "霧ヶ峰"}]}) == "霧ヶ峰・6畳用エアコン"
assert _h1s68(_g68, {"maker": "ダイキン工業", "model": "X", "cool_kw": 2.2, "cls": _c68,
                     "series": [{"name": "ダイキン CXシリーズ"}]}) == "CXシリーズ・6畳用エアコン"
assert _h1s68(_g68, {"maker": "TOTO", "model": "X", "cool_kw": 2.2, "cls": None,
                     "series": [{"name": "ウォシュレット"}, {"name": "ウォシュレット アプリコット"}]}) == "ウォシュレット アプリコット・エアコン"
print("OK68")

# 値下がり：前の価格が区分の相場（本体価格の中央値）より高く、1週間で4割以上下がったものは価格の付け直しとみなして載せない（2026-12-25。
# アサヒデンキの AQUA AQA-AX406A2 417,359→134,950円＝−68%、区分の中央値は約16万円）。正しい値下がりは残す
from build_site import is_reprice as _ir69
assert _ir69({"prev": 417359, "drop": 282409, "rate": 0.68}, 161000)  # 相場の2.6倍から
assert _ir69({"prev": 357506, "drop": 181556, "rate": 0.51}, 290000)  # 相場より少し高い前の価格から半値近く
assert not _ir69({"prev": 251630, "drop": 76980, "rate": 0.31}, 154000)  # 相場より高いが下げは3割（4T-C55HV1）
assert not _ir69({"prev": 94265, "drop": 3201, "rate": 0.03}, 12800)  # 高い機種の小さな値下がり（NW-UT07）
assert not _ir69({"prev": 8216, "drop": 4108, "rate": 0.5}, 9800)  # 相場以下からの大きな値下がり
assert not _ir69(None, 10000) and not _ir69({"prev": 1, "drop": 1, "rate": 0.9}, None)
print("OK69")

# 型番の違いのページ：上位に入ったかは直近 CHIGAI_STICKY 日のどの日かで見る（今日だけ31位でも昨日30位以内なら残す）。
# ページの名前は slug の文字の順で、総額の順が入れ替わっても変わらない（2026-12-25。4日で約830組のうち193組のページが消えていた）
from build_site import best_ranks as _br70, chigai_pairs as _cp70, _chigai_pick as _pk70, CHIGAI_TOP as _ct70
def _m70(slug, model, rank, price, hist):
    return {"slug": slug, "model": model, "maker": "M", "rank": rank, "total": price + 1000,
            "latest": {"date": "2026-12-25", "price": price}, "history": hist}
_fill70 = [dict(_m70(f"f{i}", f"F{i:04d}ZZ", i, 100 + i, [{"date": "2026-12-25", "price": 100 + i}]), maker=f"N{i}") for i in range(1, _ct70 + 1)]
_a70 = _m70("xx-200b", "XX-200B", _ct70 + 1, 500, [{"date": "2026-12-24", "price": 50}, {"date": "2026-12-25", "price": 500}])
_b70 = _m70("xx-200a", "XX-200A", _ct70 + 2, 600, [{"date": "2026-12-25", "price": 600}])
_r70 = _fill70 + [_a70, _b70]
assert _br70(_r70)["xx-200b"] == 1 and _br70(_r70)["xx-200a"] == _ct70 + 2  # 昨日は50円で1位
_p70 = _pk70([{"id": "c", "ranked": _r70}], True)
assert [p["id"] for p in _p70] == ["xx-200a-xx-200b"] and _p70[0]["a"] is _a70  # 名前は文字の順、表は総額の安い順
assert _pk70([{"id": "c", "ranked": _r70}], False) == [] and _cp70([{"id": "c", "ranked": _r70}]) == []  # ページの数は今日の順位で選ぶときと同じ
print("OK70")

# 届け先が1つの市だけの「京都市内限定販売」は使わない。送料・設置の無料の範囲の話なら使う（2026-12-27。冷凍庫 JF254ML01WH）
from fetch_prices import is_restricted as _ir71  # noqa: E402
for _n, _want in [("【京都市内限定販売 標準設置費無料】 冷凍庫 MAXZEN 254L 上開き JF254ML01WH/srm", True),
                  ("【大阪府内限定】冷凍庫 JF254ML01WH", True),
                  ("【京都市内限定 送料無料】冷凍庫 JF254ML01WH", False),
                  ("冷凍庫 家庭用 スリム 大容量 254L MAXZEN JF254ML01WH", False)]:
    assert _ir71(_n) is _want, _n
print("OK71")

# 型番だけの検索が別の商品で埋まったときの再検索は、人気順にない機種でも行う（1回の取得で RETRY_MAX 機種まで。2026-12-27）
_m72 = {"slug": "x-1", "maker": "TCL", "model": "X-1"}
with mock.patch.dict(fetch_prices.COUNTS, {"retry": 0}):
    assert fetch_prices.should_retry(_m72, set(), 270, 50)
    assert not fetch_prices.should_retry(_m72, set(), 30, 30)  # 全部見えているので探し直さない
    assert not fetch_prices.should_retry(dict(_m72, maker=""), set(), 270, 50)
    fetch_prices.COUNTS["retry"] = fetch_prices.RETRY_MAX
    assert not fetch_prices.should_retry(_m72, set(), 270, 50)
    assert fetch_prices.should_retry(_m72, {"x-1"}, 270, 50)  # 人気順に出ている機種は上限に関係なく探す
# 1回目は別の商品だけ、再検索で本体が出る場合に価格が取れ、数が残る
_calls72 = []
def _search72(params, *a, **k):
    _calls72.append(params["query"])
    if len(_calls72) == 1:
        return {"hits": [{"name": "平歯車 SSA3-32J32", "price": 80000, "url": "u1"}], "totalResultsAvailable": 270}
    return {"hits": [{"name": params["query"] + " 冷蔵庫 本体", "price": 90000, "url": "u2", "seller": {"name": "店"}}]}
_args72 = types.SimpleNamespace(popular=False, model=None, limit=1, all=True, dry_run=True)
with mock.patch.object(fetch_prices, "search", side_effect=_search72), mock.patch.object(fetch_prices.time, "sleep"), \
        mock.patch.object(fetch_prices, "retry_slugs", return_value=set()), \
        mock.patch.object(fetch_prices, "choose_photo", return_value=(None, None)), \
        mock.patch.dict(fetch_prices.COUNTS, {"retry": 0, "retry_ok": 0}):
    _, _checks72, _ = fetch_prices.fetch_genre(Genre(GENRES / "reizouko"), "x", None, _args72, "2026-12-27")
    assert len(_calls72) == 2 and _calls72[1].endswith(_calls72[0]), _calls72
    assert [c["status"] for c in _checks72.values()] == ["ok"], _checks72
    assert (fetch_prices.COUNTS["retry"], fetch_prices.COUNTS["retry_ok"]) == (1, 1)
print("OK72")

# 買い替えのページの「○年前」：年が明けても「約10年前」のまま（検索で使われる言葉が title から消えないように。2026-12-28）
from build_site import ago_label  # noqa: E402

assert [ago_label([2016, 2017], y) for y in (2026, 2027, 2028)] == ["約10年前", "約10年前", "11〜12年前"]
assert ago_label([2019, 2020], 2026) == "6〜7年前" and ago_label([2016, 2016], 2027) == "約10年前"
print("OK73")

# 定期取得のあとの点検（daily_check.py）：その日に初めて価格が入った機種と、写真が変わった機種だけを拾う（2026-12-28）
from daily_check import pick  # noqa: E402

_h74 = lambda d, img: {"date": d, "price": 100, "name": "n", "image": img}  # noqa: E731
_new74, _photos74 = pick([
    ("tv", "NEW", [_h74("2026-12-28", "a")]),
    ("tv", "SAME", [_h74("2026-12-27", "a"), _h74("2026-12-28", "a")]),
    ("tv", "PHOTO", [_h74("2026-12-27", "a"), _h74("2026-12-28", "b")]),
    ("tv", "OLD", [_h74("2026-12-27", "a")]),
    ("tv", "NONE", []),
], "2026-12-28")
assert [r[1] for r in _new74] == ["NEW"] and [r[1] for r in _photos74] == ["NEW", "PHOTO"]
print("OK74")
